"""Compare saved deps.dev graphs with edges in the pinned lock targets.

This is an offline measurement audit. It neither queries OSV nor assesses risk.
"""

import csv
import json
import re
import tomllib
from collections import defaultdict, deque
from pathlib import Path

from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "data" / "processed" / "graph_source_summary.csv"
DETAIL = ROOT / "data" / "processed" / "graph_edge_comparison.csv"


def identity(system, name, version):
    return (system, name, version)


def comparison_key(item):
    system, name, version = item
    if system == "PYPI":
        return (system, re.sub(r"[-_.]+", "-", name).lower(), Version(version))
    return (system, name, version)


def graph_from_depsdev(data, root):
    if data.get("error") or any(node.get("errors") for node in data["nodes"]):
        raise ValueError("saved deps.dev graph reports an error")
    nodes = [identity(node["versionKey"]["system"], node["versionKey"]["name"],
                      node["versionKey"]["version"])
             for node in data["nodes"]]
    if not nodes or comparison_key(nodes[0]) != comparison_key(root):
        raise ValueError("deps.dev root does not match the selected release")
    children = defaultdict(list)
    for edge in data["edges"]:
        source, target = edge["fromNode"], edge["toNode"]
        if not (0 <= source < len(nodes) and 0 <= target < len(nodes)):
            raise ValueError("deps.dev edge points outside graph nodes")
        children[source].append(target)
    seen = {0}
    pending = deque([0])
    result = {}
    while pending:
        source = pending.popleft()
        for target in children[source]:
            result[(comparison_key(nodes[source]), comparison_key(nodes[target]))] = (nodes[source], nodes[target])
            if target not in seen:
                seen.add(target)
                pending.append(target)
    return {comparison_key(nodes[index]): nodes[index] for index in seen}, result


def npm_package_name(path):
    if "node_modules/" not in path:
        raise ValueError(f"not an installed package path: {path}")
    return path.rsplit("node_modules/", 1)[1]


def resolve_npm_dependency(packages, source_path, name):
    """Follow Node's nearest node_modules lookup among lockfile paths."""
    prefix = source_path
    while True:
        candidate = f"{prefix}/node_modules/{name}" if prefix else f"node_modules/{name}"
        if candidate in packages:
            return candidate
        if "/node_modules/" in prefix:
            prefix = prefix.rsplit("/node_modules/", 1)[0]
        elif prefix:
            prefix = ""
        else:
            raise ValueError(f"unresolved npm lock dependency {source_path} -> {name}")


def graph_from_npm_lock(data, root):
    if data.get("lockfileVersion") != 3:
        raise ValueError("only npm lockfile version 3 is supported")
    packages = data["packages"]
    root_path = f"node_modules/{root[1]}"
    if root_path not in packages or packages[root_path]["version"] != root[2]:
        raise ValueError("npm lock root does not match the selected release")
    seen = {root_path}
    pending = deque([root_path])
    nodes = {}
    edges = {}
    while pending:
        path = pending.popleft()
        package = packages[path]
        if package.get("link") or package.get("peerDependencies") or package.get("optionalDependencies"):
            raise ValueError(f"unsupported npm lock relationship at {path}")
        source = identity("NPM", npm_package_name(path), package["version"])
        nodes[comparison_key(source)] = source
        for name in package.get("dependencies", {}):
            target_path = resolve_npm_dependency(packages, path, name)
            target_package = packages[target_path]
            target = identity("NPM", npm_package_name(target_path), target_package["version"])
            edges[(comparison_key(source), comparison_key(target))] = (source, target)
            if target_path not in seen:
                seen.add(target_path)
                pending.append(target_path)
    return nodes, edges


def graph_from_uv_lock(data, root):
    packages = data["package"]
    by_name = defaultdict(list)
    for package in packages:
        by_name[package["name"]].append(package)
    root_options = [p for p in by_name[root[1]] if p["version"] == root[2]]
    if len(root_options) != 1:
        raise ValueError("uv lock root does not match the selected release")
    seen = set()
    pending = deque(root_options)
    nodes = {}
    edges = {}
    while pending:
        package = pending.popleft()
        if package.get("resolution-markers") or package.get("fork-markers"):
            raise ValueError(f"conditional uv package needs environment evaluation: {package['name']}")
        source = identity("PYPI", package["name"], package["version"])
        source_key = comparison_key(source)
        if source_key in seen:
            continue
        seen.add(source_key)
        nodes[source_key] = source
        for dependency in package.get("dependencies", []):
            if "marker" in dependency or "extra" in dependency:
                raise ValueError(f"conditional uv dependency needs environment evaluation: {dependency}")
            options = by_name[dependency["name"]]
            if "version" in dependency:
                options = [p for p in options if p["version"] == dependency["version"]]
            if len(options) != 1:
                raise ValueError(f"ambiguous uv dependency: {package['name']} -> {dependency['name']}")
            target_package = options[0]
            target = identity("PYPI", target_package["name"], target_package["version"])
            edges[(source_key, comparison_key(target))] = (source, target)
            pending.append(target_package)
    return nodes, edges


def compare(project, root, depsdev, locked):
    graph_nodes, graph_edges = graph_from_depsdev(depsdev, root)
    if root[0] == "NPM":
        lock_nodes, lock_edges = graph_from_npm_lock(locked, root)
    else:
        lock_nodes, lock_edges = graph_from_uv_lock(locked, root)
    graph_node_keys = set(graph_nodes) - {comparison_key(root)}
    lock_node_keys = set(lock_nodes) - {comparison_key(root)}
    common_edges = graph_edges.keys() & lock_edges.keys()
    graph_name_edges = {(source[:2], target[:2]) for source, target in graph_edges}
    lock_name_edges = {(source[:2], target[:2]) for source, target in lock_edges}
    summary = {
        "project": project,
        "depsdev_nodes": len(graph_node_keys),
        "lock_nodes": len(lock_node_keys),
        "shared_nodes": len(graph_node_keys & lock_node_keys),
        "equivalent_spelling_nodes": sum(graph_nodes[key] != lock_nodes[key] for key in graph_node_keys & lock_node_keys),
        "depsdev_edges": len(graph_edges),
        "lock_edges": len(lock_edges),
        "shared_edges": len(common_edges),
        "depsdev_only_edges": len(graph_edges.keys() - lock_edges.keys()),
        "lock_only_edges": len(lock_edges.keys() - graph_edges.keys()),
        "shared_name_edges": len(graph_name_edges & lock_name_edges),
        "depsdev_only_name_edges": len(graph_name_edges - lock_name_edges),
        "lock_only_name_edges": len(lock_name_edges - graph_name_edges),
    }
    details = []
    for key in graph_edges.keys() | lock_edges.keys():
        graph = graph_edges.get(key)
        lock = lock_edges.get(key)
        source = graph or lock
        details.append({
            "project": project,
            "status": "both" if graph and lock else "depsdev_only" if graph else "lock_only",
            "from_package": source[0][1],
            "to_package": source[1][1],
            "depsdev_from_version": graph[0][2] if graph else "",
            "lock_from_version": lock[0][2] if lock else "",
            "depsdev_to_version": graph[1][2] if graph else "",
            "lock_to_version": lock[1][2] if lock else "",
        })
    details.sort(key=lambda row: (row["project"], row["from_package"], row["to_package"],
                                  row["depsdev_from_version"], row["lock_from_version"],
                                  row["depsdev_to_version"], row["lock_to_version"]))
    return summary, details


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    samples = json.loads((ROOT / "data" / "sample.json").read_text(encoding="utf-8"))
    summaries = []
    details = []
    for sample in samples:
        project = sample["id"]
        system = "NPM" if sample["ecosystem"] == "npm" else "PYPI"
        root = identity(system, sample["package"], sample["version"])
        depsdev = json.loads((ROOT / "data" / "raw" / "depsdev" / f"{project}.json").read_text(encoding="utf-8"))
        lock_path = ROOT / "data" / "targets" / project / ("package-lock.json" if system == "NPM" else "uv.lock")
        locked = json.loads(lock_path.read_text(encoding="utf-8")) if system == "NPM" else tomllib.loads(lock_path.read_text(encoding="utf-8"))
        summary, rows = compare(project, root, depsdev, locked)
        summaries.append(summary)
        details.extend(rows)
        print(project, summary)
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    write_csv(SUMMARY, summaries)
    write_csv(DETAIL, details)


if __name__ == "__main__":
    main()
