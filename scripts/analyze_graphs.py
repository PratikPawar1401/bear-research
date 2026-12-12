"""Apply dependency exposure and limited reverse reach to saved deps.dev graphs.

Inspired by Zimmermann et al., USENIX Security 2019, Definitions 3.4 and 3.5.
Our nodes are versioned, and reach is bounded to four sampled roots.
"""

import csv
import json
from collections import defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def shortest_distances(node_count, edges):
    """Return minimum edge distance from root node 0 to reachable nodes."""
    neighbors = defaultdict(list)
    for edge in edges:
        source, target = edge["fromNode"], edge["toNode"]
        if not (0 <= source < node_count and 0 <= target < node_count):
            raise ValueError("dependency edge points outside graph nodes")
        neighbors[source].append(target)
    distance = {0: 0}
    pending = deque([0])
    while pending:
        source = pending.popleft()
        for target in neighbors[source]:
            if target not in distance:
                distance[target] = distance[source] + 1
                pending.append(target)
    return distance


def rows_for_project(project, graph):
    nodes = graph["nodes"]
    distances = shortest_distances(len(nodes), graph.get("edges", []))
    identities = {}
    for index, depth in distances.items():
        if index == 0:
            continue
        key = nodes[index]["versionKey"]
        identity = (key["system"], key["name"], key["version"])
        identities[identity] = min(depth, identities.get(identity, depth))
    return [{"project": project, "ecosystem": key[0], "package": key[1],
             "version": key[2], "min_depth": depth}
            for key, depth in sorted(identities.items())]


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    sample = json.loads((ROOT / "data" / "sample.json").read_text())
    all_rows = []
    reverse = defaultdict(set)
    for item in sample:
        project = item["id"]
        graph = json.loads((ROOT / "data" / "raw" / "depsdev" / f"{project}.json").read_text())
        rows = rows_for_project(project, graph)
        all_rows.extend(rows)
        for row in rows:
            reverse[(row["ecosystem"], row["package"], row["version"])].add(project)
        print(project, len(rows), "distinct reachable dependency versions")
    out = ROOT / "data" / "processed"
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "dependency_depths.csv", ["project", "ecosystem", "package", "version", "min_depth"], all_rows)
    reach_rows = [{"ecosystem": key[0], "package": key[1], "version": key[2],
                   "sample_root_reach": len(owners), "sample_roots": ";".join(sorted(owners))}
                  for key, owners in sorted(reverse.items())]
    write_csv(out / "sample_reach.csv", ["ecosystem", "package", "version", "sample_root_reach", "sample_roots"], reach_rows)
    print("Shared by multiple sampled roots:", sum(row["sample_root_reach"] > 1 for row in reach_rows))


if __name__ == "__main__":
    main()
