"""Classify exact-name SBOM/graph agreement without turning unknown into safe."""

import csv
from collections import defaultdict
from pathlib import Path

from packaging.version import InvalidVersion, Version

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "processed" / "sbom_coverage.csv"
OUTPUT = ROOT / "data" / "processed" / "evidence_audit.csv"


def classify(ecosystem, graph_versions, sbom_versions):
    """Compare version sets for one ecosystem/package name in one root."""
    if graph_versions == sbom_versions:
        return "exact_agreement"
    if not graph_versions:
        return "sbom_only_name"
    if not sbom_versions:
        return "graph_only_name"
    if ecosystem == "PYPI":
        try:
            if {Version(version) for version in graph_versions} == {Version(version) for version in sbom_versions}:
                return "equivalent_pypi_versions"
        except InvalidVersion:
            pass
    return "version_disagreement"


def main():
    groups = defaultdict(lambda: {"graph": set(), "sbom": set()})
    with INPUT.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            group = groups[(row["project"], row["ecosystem"], row["package"])]
            if row["in_depsdev"] == "True":
                group["graph"].add(row["version"])
            if row["in_syft"] == "True":
                group["sbom"].add(row["version"])
    rows = []
    for (project, ecosystem, name), versions in sorted(groups.items()):
        rows.append({"project": project, "ecosystem": ecosystem, "package": name,
                     "graph_versions": ";".join(sorted(versions["graph"])),
                     "sbom_versions": ";".join(sorted(versions["sbom"])),
                     "agreement": classify(ecosystem, versions["graph"], versions["sbom"])})
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for project in ("requests", "flask", "axios", "express"):
        counts = {status: sum(row["project"] == project and row["agreement"] == status for row in rows)
                  for status in ("exact_agreement", "equivalent_pypi_versions", "version_disagreement", "graph_only_name", "sbom_only_name")}
        print(project, counts)


if __name__ == "__main__":
    main()
