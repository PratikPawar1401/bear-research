# bear-research

**An exploratory study of inherited software supply chain risk.**

**Question:** Does a high repository-level security score necessarily imply low exposure to publicly known vulnerabilities in dependencies?

Four pinned npm and PyPI releases provide a small, reproducible pilot. The answer remains open: none of the 88 distinct dependency versions in this snapshot matched a public OSV advisory, and four projects cannot establish a general relationship. [Findings and limitations](findings.md) explain what we can say.

## How the evidence fits together

```mermaid
flowchart LR
    Registry[Registry release metadata] --> Mapping[Package-to-repository mapping]
    Mapping --> Scorecard[Scorecard: repository practices]
    Mapping --> Graph[deps.dev: resolved dependency graph]
    Mapping --> Locks[Pinned npm and uv lock targets]
    Locks --> Syft[Syft: SBOM inventory]
    Graph --> OSV[OSV: public version matches]
    Scorecard --> Analysis[EDA notebooks and findings]
    Syft --> Analysis
    OSV --> Analysis
```

Scorecard measures observable repository practices. The saved deps.dev responses supply versioned dependency nodes and relationships. Syft catalogs components in an explicit scan target. OSV matches exact package versions to public advisories. A flat SBOM cannot prove dependency edges; an OSV query with no match cannot prove a package is safe. [Technical research plan](research/framework-plan.md) details each tool and its limits.

## Pilot snapshot

| Release | Repository Scorecard | Unique resolved dependencies | OSV matches / queried dependencies |
| --- | ---: | ---: | ---: |
| PyPI requests 2.34.2 | 7.7 | 4 | 0 / 4 |
| PyPI Flask 3.1.3 | 7.1 | 6 | 0 / 6 |
| npm express 5.3.0 | 8.9 | 67 | 0 / 67 |
| npm axios 1.22.0 | 7.4 | 28 | 0 / 28 |

Collected on 2026-12-12. Scorecard scan dates differ; inspect [project_summary.csv](data/processed/project_summary.csv) and raw metadata for each source. The four graphs contain 105 project-dependency rows, representing 88 distinct ecosystem/name/version identities. Axios and Express share 17 exact dependency versions. Syft and deps.dev also show a few resolution or version-format differences; see [findings.md](findings.md). No causality, prevalence estimate or exploitability claim follows from this snapshot.

## Paper-inspired graph analysis

We adapted the *implicitly trusted packages* and *package reach* ideas in [Zimmermann et al., USENIX Security 2019](https://www.usenix.org/system/files/sec19-zimmermann.pdf) to our four saved graphs. Our counts concern versioned dependencies and reverse reach **within these four roots**; they are not a replication of the paper's ecosystem-wide estimates. The [method and findings](research/paper-replication.md) explain the mapping.

![Dependency depth by sampled root](figures/dependency-depth.png)

![Shortest paths to shared npm versions](figures/shared-package-depth.png)

## Extended exploratory analysis

The [fourth notebook](notebooks/04_evidence_sensitivity_eda.ipynb) examines Scorecard check availability, dependency depth, graph-source agreement and shared-package sensitivity. Its [short report](research/extended-eda.md) links the derived tables and all four figures. These are descriptive analyses of the four selected releases, with unavailable and absent evidence kept separate from actual zero scores.

![Scorecard check coverage](figures/scorecard-check-coverage.png)

![Versioned and name-level edge agreement](figures/edge-source-agreement.png)

## Reproduce locally

Requirements: Python 3.13+, `uv`, Node/npm, and Syft 1.57.2. The collectors use Python's standard library. Lock targets were generated with npm 11.19.1 and uv 0.12.22; these versions and scan settings matter when comparing inventories. Nothing requires credentials. Do not install or execute historically compromised releases.

```sh
python3 scripts/collect_pilot.py
python3 scripts/generate_sboms.py
python3 scripts/build_dataset.py
python3 scripts/analyze_graphs.py
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements-notebook.txt
.venv/bin/python scripts/audit_evidence.py
.venv/bin/python scripts/compare_graph_sources.py
.venv/bin/python -m scripts.extended_eda
```

Open [the Scorecard notebook](notebooks/01_scorecard_eda.ipynb), [four-project EDA notebook](notebooks/02_pilot_eda.ipynb), [paper replication notebook](notebooks/03_paper_replication.ipynb), and [extended EDA notebook](notebooks/04_evidence_sensitivity_eda.ipynb) in VS Code using `.venv/bin/python` as the kernel. The third and fourth notebooks save their displayed charts to `figures/`; the figures were generated from the checked-in processed CSVs. If re-resolving the pinned lock targets, use `npm install --package-lock-only --ignore-scripts --omit=dev --no-audit --no-fund` for each npm target and `uv lock --no-build --python 3.13` for each PyPI target. These commands collect metadata without executing package code.

`data/sample.json` records package versions, repository mappings and selection reasons. `data/raw/` preserves API responses and Syft output with timestamps and lockfile hashes. `data/targets/` holds the pinned lock targets. `data/processed/` contains derived CSVs. The [collector](scripts/collect_pilot.py), [SBOM generator](scripts/generate_sboms.py), and [dataset builder](scripts/build_dataset.py) show how each layer was produced. The OSV control query for an older Jinja2 version is kept separate from the research sample. The [offline graph-source comparison](research/graph-source-comparison.md) reconstructs edges from the pinned lockfiles and audits them against the archived deps.dev graphs.

## Research context and next steps

The [related-work notes](research/related-work.md) verify four relevant paper records and explain their relationship to this small pilot. The [evidence agreement audit](research/evidence-audit.md) adds an ecosystem-aware check of graph/SBOM identity joins: it distinguishes equivalent PyPI version spelling from actual npm resolution differences. The [incident notes](research/incident-analysis.md) use primary Axios and PyTorch accounts to show what the measurement pipeline can and cannot observe. These are educational context, not additional sample data.

deps.dev [stopped generating new resolved graphs for newly published versions on 14 December 2026](https://blog.deps.dev/graph-deprecation/). The saved responses still reproduce this pilot; future samples need a documented graph source such as project lockfiles or build records. Next, inspect the remaining resolution differences under matched environments. A larger, prespecified sample and historical release cohorts would be needed to investigate whether repository practices relate to inherited vulnerability exposure. GUAC could connect the records into a queryable graph after the smaller analysis is stable; it is not used to produce these findings.
