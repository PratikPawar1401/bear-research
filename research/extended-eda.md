# Extended exploratory analysis of the four-release pilot

This analysis uses the **saved 12 December 2026 snapshot** and the pinned lock targets. It asks whether measurement coverage, dependency depth and graph source change the *descriptive quantities* in this pilot. [Notebook 04](../notebooks/04_evidence_sensitivity_eda.ipynb) contains the figures and their code. Run `.venv/bin/python -m scripts.extended_eda` to rebuild the three supporting tables without network access or package execution.

## Scorecard availability is part of the result

The four Scorecard responses contain 18 distinct check names. A complete four-by-eighteen matrix has 72 cells: **56 scored, 4 returned as unavailable, and 12 absent from the response**. There are 10 actual zero scores among the 56 scored cells. Only 12 checks have scored values for all four roots; 7 of those vary across the roots. Express returns 18 checks, while each other root returns 14. The scan dates also differ, so comparing overall scores as though the check sets and observation times were identical would be misleading.

![Scorecard check coverage](../figures/scorecard-check-coverage.png)

The machine-readable [matrix](../data/processed/scorecard_check_matrix.csv) retains `scored`, `unavailable` and `absent` as separate states. A zero Scorecard check score describes the check's observed repository practice; it is not a package vulnerability or exploitability finding.

## Depth limits change what a graph reveals

The [depth profiles](../data/processed/depth_source_profile.csv) use shortest paths through real edges. Depth one includes all four Requests dependencies and all six Flask dependencies in both graph sources. For Axios, depth one includes **3 of 28** deps.dev versions (11%) or **3 of 25** lockfile versions (12%). For Express, it includes **28 of 67** deps.dev versions (42%) or **28 of 64** lockfile versions (44%). Each percentage uses that source's own total, and a different sample could have a different shape.

![Depth and source sensitivity](../figures/depth-source-sensitivity.png)

## Graph source changes versioned edge agreement

For each root, edge overlap is the number of shared edges divided by the union of edges seen in the saved deps.dev graph and pinned lockfile graph. The PyPI roots have full overlap after ecosystem-aware version normalization. For Axios, **27 of 52 (52%)** versioned edges in the union agree, compared with **38 of 41 (93%)** package-name edges. For Express, the corresponding figures are **111 of 140 (79%)** and **124 of 127 (98%)**. Name-level agreement is a diagnostic of similar structure; it cannot substitute for exact version identity when matching public advisories.

![Edge source agreement](../figures/edge-source-agreement.png)

The lower versioned agreement in npm is concentrated around `get-intrinsic@1.3.0` in the lockfiles versus `1.3.1` in deps.dev and three additional deps.dev-only name edges in each root. The [edge-level audit](../data/processed/graph_edge_comparison.csv) and [source-comparison method](graph-source-comparison.md) preserve those differences rather than merging them into a single graph.

## Shared packages are source-sensitive

Axios and Express have **19 package names** in common in at least one source. The deps.dev graphs contain **17 shared exact versions** and two names that resolve to different versions between roots. The lockfile graphs contain **14 shared exact versions**, two different-version names, and three names absent from both lock targets. Of the shared exact versions, **13 are identical across both graph sources**. `get-intrinsic` remains shared within each source but shifts from `1.3.1` in deps.dev to `1.3.0` in the lockfiles. The row-level [shared-dependency comparison](../data/processed/shared_dependency_comparison.csv) keeps each root and source's version strings visible.

![Shared dependency sensitivity](../figures/shared-source-sensitivity.png)

## Public advisory outcome and limits

The saved OSV batch successfully queried **88 distinct dependency versions** from the deps.dev graphs and returned **zero public advisory IDs**. The four per-root summaries record zero unknown OSV queries. A separate historical Jinja2 control returned advisory IDs but is excluded from the sample. With no matched dependency in these four selected roots, this snapshot cannot test whether a high Scorecard score relates to inherited public advisory exposure.

These analyses deepen the audit of a deliberately small, nonrandom pilot. They do not estimate ecosystem prevalence, rank maintainers, compare npm with PyPI statistically, or establish cause. The two graph sources reflect different resolver environments and times. The notebook uses no inferential test because four selected releases and zero sample OSV matches would not support one. Future research needs a prespecified sampling frame, compatible graph environments, aligned observation times and explicit missing-data denominators.
