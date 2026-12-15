"""Build offline tables for coverage and graph-source sensitivity analysis."""

import csv
import json
import tomllib
from collections import Counter, defaultdict, deque
from pathlib import Path

from scripts.compare_graph_sources import (
    comparison_key,
    graph_from_depsdev,
    graph_from_npm_lock,
    graph_from_uv_lock,
    identity,
    write_csv,
)

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def read_csv(name):
    with (PROCESSED / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def scorecard_matrix(samples, checks):
    if not checks:
        raise ValueError("no Scorecard check rows were supplied")
    names = sorted({row["check"] for row in checks})
    lookup = {(row["project"], row["check"]): row for row in checks}
    if len(lookup) != len(checks):
        raise ValueError("duplicate Scorecard check rows")
    for sample in samples:
        if not any(row["project"] == sample["id"] for row in checks):
            raise ValueError(f"missing Scorecard response for {sample['id']}")
    rows = []
    for sample in samples:
        for name in names:
            row = lookup.get((sample["id"], name))
            state = row["status"] if row else "absent"
            if state not in ("scored", "unavailable", "absent"):
                raise ValueError(f"unexpected Scorecard status: {state}")
            rows.append({
                "project": sample["id"], "ecosystem": sample["ecosystem"],
                "scan_date": row["scan_date"] if row else "",
                "check": name, "state": state,
                "score": row["score"] if state == "scored" else "",
            })
    return rows


def shortest_depths(root, edges):
    children = defaultdict(set)
    for source, target in edges:
        children[source].add(target)
    distances = {root: 0}
    queue = deque([root])
    while queue:
        source = queue.popleft()
        for target in children[source]:
            if target not in distances:
                distances[target] = distances[source] + 1
                queue.append(target)
    return distances


def depth_profile(project, source, root, nodes, edges):
    distances = shortest_depths(comparison_key(root), edges)
    if set(distances) != set(nodes):
        raise ValueError(f"unreachable nodes in {project} {source} graph")
    counts = Counter(depth for node, depth in distances.items() if depth > 0)
    total = sum(counts.values())
    if not total:
        return [{"project": project, "source": source, "depth_limit": 0,
                 "at_depth": 0, "cumulative": 0, "total_reachable": 0,
                 "cumulative_fraction": ""}]
    rows = []
    cumulative = 0
    for depth in range(1, max(counts) + 1):
        cumulative += counts[depth]
        rows.append({"project": project, "source": source, "depth_limit": depth,
                     "at_depth": counts[depth], "cumulative": cumulative,
                     "total_reachable": total,
                     "cumulative_fraction": f"{cumulative / total:.6f}"})
    return rows


def shared_npm_rows(graphs):
    """Compare versions shared by Axios and Express under each graph source."""
    projects = ("axios", "express")
    by_source = {}
    for source in ("depsdev", "lock"):
        by_source[source] = {}
        for project in projects:
            by_name = defaultdict(set)
            root = graphs[project]["root"]
            for node in graphs[project][source][0].values():
                if comparison_key(node) != comparison_key(root):
                    by_name[node[1]].add(node[2])
            by_source[source][project] = by_name
    names = set()
    for source in by_source:
        names |= set(by_source[source]["axios"]) & set(by_source[source]["express"])
    rows = []
    for name in sorted(names):
        graph_a = by_source["depsdev"]["axios"].get(name, set())
        graph_e = by_source["depsdev"]["express"].get(name, set())
        lock_a = by_source["lock"]["axios"].get(name, set())
        lock_e = by_source["lock"]["express"].get(name, set())
        rows.append({"package": name,
                     "depsdev_axios_versions": ";".join(sorted(graph_a)),
                     "depsdev_express_versions": ";".join(sorted(graph_e)),
                     "lock_axios_versions": ";".join(sorted(lock_a)),
                     "lock_express_versions": ";".join(sorted(lock_e)),
                     "shared_exact_depsdev": bool(graph_a & graph_e),
                     "shared_exact_lock": bool(lock_a & lock_e)})
    return rows


def load_graphs(samples):
    graphs = {}
    for sample in samples:
        project = sample["id"]
        system = "NPM" if sample["ecosystem"] == "npm" else "PYPI"
        root = identity(system, sample["package"], sample["version"])
        graph_path = ROOT / "data" / "raw" / "depsdev" / f"{project}.json"
        graph = graph_from_depsdev(json.loads(graph_path.read_text(encoding="utf-8")), root)
        lock_path = ROOT / "data" / "targets" / project / ("package-lock.json" if system == "NPM" else "uv.lock")
        lock_data = json.loads(lock_path.read_text(encoding="utf-8")) if system == "NPM" else tomllib.loads(lock_path.read_text(encoding="utf-8"))
        lock = graph_from_npm_lock(lock_data, root) if system == "NPM" else graph_from_uv_lock(lock_data, root)
        graphs[project] = {"root": root, "depsdev": graph, "lock": lock}
    return graphs


def main():
    samples = json.loads((ROOT / "data" / "sample.json").read_text(encoding="utf-8"))
    matrix = scorecard_matrix(samples, read_csv("scorecard_checks.csv"))
    graphs = load_graphs(samples)
    depths = []
    for sample in samples:
        project = sample["id"]
        for source in ("depsdev", "lock"):
            nodes, edges = graphs[project][source]
            depths.extend(depth_profile(project, source, graphs[project]["root"], nodes, edges))
    shared = shared_npm_rows(graphs)
    write_csv(PROCESSED / "scorecard_check_matrix.csv", matrix)
    write_csv(PROCESSED / "depth_source_profile.csv", depths)
    write_csv(PROCESSED / "shared_dependency_comparison.csv", shared)
    print("Scorecard cells:", len(matrix), Counter(row["state"] for row in matrix))
    print("Depth profile rows:", len(depths))
    print("Shared npm package names:", len(shared))
    print("Shared exact versions: deps.dev", sum(row["shared_exact_depsdev"] for row in shared),
          "lock", sum(row["shared_exact_lock"] for row in shared))


if __name__ == "__main__":
    main()
