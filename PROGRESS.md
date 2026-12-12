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

1. Investigate the npm resolver and target differences recorded in `research/evidence-audit.md`.
2. Extend the sample only with a prespecified selection method and archived provenance.
3. Add historical snapshots before studying trends or comparing public advisory exposure over time.
4. Read the remaining related papers in full before using detailed claims from them.
