# Pilot findings — 12 December 2026

This independent, exploratory pilot compares four pinned package releases. It does not estimate risk across npm or PyPI, or establish that a downstream application is safe or exploitable. See [the technical plan](research/framework-plan.md) and the saved raw responses under `data/raw/`.

| Package release | Source repository | Scorecard | Resolved dependencies (direct / indirect only) | Public OSV matches / queried dependencies |
| --- | --- | ---: | ---: | ---: |
| PyPI requests 2.34.2 | psf/requests | 7.7 | 4 (4 / 0) | 0 / 4 |
| PyPI Flask 3.1.3 | pallets/flask | 7.1 | 6 (6 / 0) | 0 / 6 |
| npm express 5.3.0 | expressjs/express | 8.9 | 67 (28 / 39) | 0 / 67 |
| npm axios 1.22.0 | axios/axios | 7.4 | 28 (3 / 25) | 0 / 28 |

These values are derived from `data/processed/project_summary.csv`. The underlying Scorecard responses are dated 2026-11-30 for Requests, Flask and Axios, and 2026-12-07 for Express. The dependency and OSV data were retrieved on 2026-12-12. The four graph responses reported no graph or node errors. The 105 project-dependency rows contain 88 unique ecosystem/name/version identities. All 88 received a successful OSV batch response with no public advisory IDs. A separate **control query**, PyPI Jinja2 2.4.1, returned 18 advisory IDs, confirming that this query path can return matches; it is excluded from the sample.

The [paper-inspired graph analysis](research/paper-replication.md) adds path depth and limited reverse reach to these descriptive counts.

![Dependency depth by sampled root](figures/dependency-depth.png)

![Shortest paths to shared npm versions](figures/shared-package-depth.png)

## Observations

1. The four releases have different dependency footprints. Express has the largest resolved graph in this sample. These counts are descriptive, not comparable ecosystem rates.
2. Axios and Express share 17 exact npm dependency versions in the deps.dev graphs. No queried shared version matched a public OSV advisory in this snapshot. Four PyPI dependencies appear in Requests and six in Flask; none overlap by exact identity in this sample.
3. Syft and deps.dev do not return identical component sets for every target. Exact-string overlap is 3 of 4 graph dependencies for Requests, 6 of 6 for Flask, 63 of 67 for Express, and 24 of 28 for Axios. An [ecosystem-aware evidence audit](research/evidence-audit.md) shows that Requests' `idna` spellings (`3.22.0` and `3.22`) are equivalent under Python version rules. The npm lock targets resolve `get-intrinsic` to 1.3.0, while deps.dev reports 1.3.1, and deps.dev includes three additional function-related packages in each npm graph. These are **resolution or representation differences**, not proven Syft detection failures. The exact rows are in `data/processed/evidence_audit.csv`.
4. This sample cannot test the claim that a high Scorecard score hides vulnerable dependencies, because no sampled dependency matched OSV. It does show why these are separate measurements and why honest null results matter.
5. The Scorecard responses have unequal check coverage: Express returned 18 checks, while the other three returned 14. `Branch-Protection` and `Signed-Releases` are unavailable in some responses. Check-level comparisons require aligned check names and explicit unavailable values; the four overall scores should not be treated as identically measured instruments.
6. Of 17 exact npm versions shared in the deps.dev graphs, 13 also appear at that version in both separate Syft inventories. Four are affected by the source differences above. This changes the observed shared set; it does not establish a security issue in those packages.
7. An [offline edge comparison](research/graph-source-comparison.md) reconstructs relationships from the pinned lockfiles. Both PyPI roots have full edge agreement with deps.dev after version normalization. All npm lockfile edges agree with deps.dev by package name, but versioned edges differ around `get-intrinsic@1.3.0` versus `1.3.1`, and each deps.dev graph has three additional name edges. The row-level evidence is in `data/processed/graph_edge_comparison.csv`.
8. The [extended EDA](research/extended-eda.md) makes measurement coverage explicit: across four roots and 18 distinct Scorecard checks, 56 cells are scored, 4 returned as unavailable and 12 are absent from their responses. A direct-only depth limit sees 3 of 28 Axios and 28 of 67 Express versions in the saved deps.dev graphs. The 17 exact npm versions shared by Axios and Express under deps.dev become 14 under the separate lockfile resolutions, with 13 exact versions shared under both sources. These are sample-specific sensitivity results.

## Interpretation limits

- The four projects were selected for a manageable, two-ecosystem pilot. They were not randomly sampled. Axios was a candidate before OSV lookup; we did not select it to create a vulnerability result.
- deps.dev models a generic 64-bit Linux resolution. The PyPI lock targets use Python 3.13 and no extras; npm targets include only pinned production dependencies. Syft scans these synthetic lock targets, not the projects' own release artifacts or a deployed application. Their inventories need not agree.
- Package versions, dependency resolution, Scorecard scans and OSV queries represent different times. Current Scorecard practices may postdate a package release. The API results here have different check sets; weekly Scorecard scans omit some checks. A negative check score is unavailable, not zero.
- A successful empty OSV result means no known public match at query time. It does not establish absence of vulnerabilities, malicious releases, exploitability, or safe deployment.
- We do not compute a correlation, high/low threshold, composite risk score, or ecosystem-wide exposure rate from four projects.

## Next questions

- How much of the Syft/deps.dev difference remains after ecosystem-specific version normalization and identical resolver settings?
- Would an explicitly chosen historical release cohort change the observed public OSV match rate, without selecting versions based on desired outcomes?
- Which shared dependencies recur across a larger, systematically sampled set of projects?
