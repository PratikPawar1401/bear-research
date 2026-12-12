"""Derive auditable CSV tables from saved pilot API responses."""

import csv
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
SAMPLE = json.loads((ROOT / "data" / "sample.json").read_text())


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(name, fields, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def identity(key):
    return key["system"], key["name"], key["version"]


def purl(key):
    eco, name, version = identity(key)
    return f"pkg:{eco.lower()}/{quote(name, safe='/')}@{quote(version, safe='')}"


def main():
    checks = []
    deps = []
    summaries = []
    all_identities = set()
    per_project = {}
    for item in SAMPLE:
        ident = item["id"]
        registry = read(RAW / "registry" / f"{ident}.json")
        scorecard = read(RAW / "scorecard" / f"{ident}.json")
        graph = read(RAW / "depsdev" / f"{ident}.json")
        metadata = registry.get("info", registry)
        source = metadata.get("project_urls", {}).get("Source") or metadata.get("repository", {})
        source = source.get("url", "") if isinstance(source, dict) else source
        normalized_source = source.lower().removeprefix("git+").removesuffix(".git").rstrip("/")
        expected_source = "https://" + item["repository"].lower()
        if normalized_source != expected_source:
            raise ValueError(f"registry repository mapping mismatch for {ident}: {source}")
        if metadata["version"] != item["version"] or scorecard["repo"]["name"] != item["repository"]:
            raise ValueError(f"source identity mismatch for {ident}")
        if (not graph.get("nodes") or graph["nodes"][0]["versionKey"]["version"] != item["version"]
                or graph["nodes"][0]["versionKey"]["name"].lower() != item["package"].lower()):
            raise ValueError(f"graph root mismatch for {ident}")
        graph_error = bool(graph.get("error")) or any(node.get("errors") for node in graph["nodes"])
        for check in scorecard.get("checks", []):
            score = check.get("score")
            checks.append({"project": ident, "scan_date": scorecard.get("date", ""), "check": check["name"],
                           "score": score if score is not None else "", "status": "scored" if isinstance(score, (int, float)) and score >= 0 else "unavailable",
                           "reason": check.get("reason", "")})
        grouped = defaultdict(set)
        for node in graph["nodes"][1:]:
            key = node.get("versionKey") or {}
            if key.get("system") not in ("NPM", "PYPI") or not key.get("name") or not key.get("version"):
                continue
            grouped[identity(key)].add(node.get("relation", "UNKNOWN"))
        per_project[ident] = set(grouped)
        all_identities.update(grouped)
        for key, relations in sorted(grouped.items()):
            eco, name, version = key
            deps.append({"project": ident, "ecosystem": eco, "package": name, "version": version,
                         "purl": purl({"system": eco, "name": name, "version": version}),
                         "relation": "DIRECT" if "DIRECT" in relations else "INDIRECT" if "INDIRECT" in relations else "UNKNOWN"})
        summaries.append({"project": ident, "ecosystem": item["ecosystem"], "package_version": item["version"],
                          "repository": item["repository"], "scorecard_score": scorecard["score"],
                          "scorecard_scan_date": scorecard.get("date", ""), "graph_nodes": len(graph["nodes"]),
                          "graph_edges": len(graph.get("edges", [])), "graph_error": graph_error,
                          "unique_dependencies": len(grouped), "direct_dependencies": sum("DIRECT" in r for r in grouped.values()),
                          "indirect_only_dependencies": sum("INDIRECT" in r and "DIRECT" not in r for r in grouped.values())})

    ordered = sorted(all_identities)
    outcomes = {}
    matches = []
    for batch_index, start in enumerate(range(0, len(ordered), 100)):
        batch = ordered[start:start + 100]
        base = RAW / "osv" / f"batch-{batch_index:02d}"
        request = read(base.with_suffix(".request.json"))
        response = read(base.with_suffix(".response.json"))
        if len(request["queries"]) != len(batch) or len(response["results"]) != len(batch):
            raise ValueError("OSV batch length mismatch")
        for key, query, result in zip(batch, request["queries"], response["results"]):
            if (query["package"]["ecosystem"].upper(), query["package"]["name"], query["version"]) != key:
                raise ValueError("OSV input identity mismatch")
            if result.get("next_page_token"):
                raise ValueError("OSV response has uncollected pages")
            ids = {v["id"] for v in result.get("vulns", [])}
            outcomes[key] = ids
            for advisory in sorted(ids):
                matches.append({"ecosystem": key[0], "package": key[1], "version": key[2], "advisory_id": advisory})
    for summary in summaries:
        ids = per_project[summary["project"]]
        summary["osv_queried_dependencies"] = sum(key in outcomes for key in ids)
        summary["osv_matched_dependencies"] = sum(bool(outcomes.get(key)) for key in ids)
        summary["osv_unique_advisories"] = len(set().union(*(outcomes.get(key, set()) for key in ids)))
        summary["osv_unknown_dependencies"] = sum(key not in outcomes for key in ids)
    coverage = []
    for item in SAMPLE:
        ident = item["id"]
        syft = read(RAW / "syft" / f"{ident}.json")
        syft_keys = set()
        for artifact in syft.get("artifacts", []):
            name, version = artifact.get("name"), artifact.get("version")
            if not name or not version or name.startswith("bear-research-"):
                continue
            if name.lower() == item["package"].lower() and version == item["version"]:
                continue
            syft_keys.add((item["ecosystem"].upper(), name, version))
        graph_keys = per_project[ident]
        for key in sorted(graph_keys | syft_keys):
            coverage.append({"project": ident, "ecosystem": key[0], "package": key[1], "version": key[2],
                             "in_depsdev": key in graph_keys, "in_syft": key in syft_keys})
    write("scorecard_checks.csv", ["project", "scan_date", "check", "score", "status", "reason"], checks)
    write("dependencies.csv", ["project", "ecosystem", "package", "version", "purl", "relation"], deps)
    write("osv_matches.csv", ["ecosystem", "package", "version", "advisory_id"], matches)
    write("sbom_coverage.csv", ["project", "ecosystem", "package", "version", "in_depsdev", "in_syft"], coverage)
    write("project_summary.csv", list(summaries[0]), summaries)
    print(f"Built {len(summaries)} project summaries, {len(deps)} project-dependency rows, {len(matches)} OSV matches")


if __name__ == "__main__":
    main()
