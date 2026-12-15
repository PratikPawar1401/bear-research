# Research progress

## Snapshot collected 2026-12-12

- Selected four pinned releases in `data/sample.json`: Requests 2.34.2, Flask 3.1.3, Express 5.3.0, and Axios 1.22.0. Registry metadata supports the package-to-repository mappings.
- Saved raw registry, Scorecard, deps.dev, OSV and Syft records with collection metadata. The four dependency graphs reported no graph or node errors.
- Built processed tables for Scorecard checks, dependency identities, graph depth, sample-limited reverse reach, OSV matches and cross-source evidence agreement.
- Queried 88 distinct dependency versions successfully through OSV; none returned a public advisory ID. A separate older Jinja2 control query returned advisory IDs and is excluded from the sample.
- Adapted dependency exposure and reverse reach measures from Zimmermann et al. (USENIX Security 2019) to the four selected releases. The bounded method and its limits are in `research/paper-replication.md`.
- Compared Syft inventories with deps.dev graphs. The audit identifies equivalent PyPI version spelling separately from npm version disagreements and graph-only names.
- Generated the dependency-depth and shared-package figures from `notebooks/03_paper_replication.ipynb`. Focused graph and evidence-audit tests pass.

## Next research steps

1. Reconcile the remaining npm resolution differences under a matched resolver environment; the offline lockfile-edge comparison is in `research/graph-source-comparison.md`.
2. Choose and document a future graph source now that deps.dev has stopped generating new resolved graphs for newly published versions.
3. Extend the sample only with a prespecified selection method and archived provenance.
4. Add historical snapshots before studying trends or comparing public advisory exposure over time.
5. Read the remaining related papers in full before using detailed claims from them.

## Update 2026-12-15

- Added an offline comparison of archived deps.dev edges with dependency edges reconstructed from pinned npm and `uv` lockfiles. It writes `data/processed/graph_source_summary.csv` and `data/processed/graph_edge_comparison.csv`.
- Both PyPI roots have full edge agreement after version normalization. In each npm root, all lockfile edges agree by package name; versioned differences center on `get-intrinsic`, plus three deps.dev-only package-name edges. These are source differences, not security findings.
- Added focused parser and comparison tests.
- Added extended EDA tables for Scorecard check availability, depth-limited visibility under both graph sources, and npm shared-dependency sensitivity. Notebook 04 generates four figures from the checked-in CSVs; the interpretation is in `research/extended-eda.md`.
- Ten focused tests pass in total. The sample remains four selected releases, with zero public OSV matches; no ecosystem-level conclusion or Scorecard/OSV relationship is claimed.
