# Technical research plan

Reviewed 2026-12-12 for the independent `bear-research` pilot. This document records the method; the measured snapshot and limits are in [findings.md](../findings.md).

```mermaid
flowchart LR
    Registry[Registry metadata] --> Mapping[Package release and repository mapping]
    Mapping --> Scorecard[Scorecard result]
    Mapping --> Graph[deps.dev resolved graph]
    Mapping --> SBOM[Syft SBOM]
    Graph --> Identity[Versioned package identities]
    SBOM --> Coverage[Inventory coverage check]
    Identity --> OSV[OSV exact-version queries]
    Scorecard --> EDA[Exploratory notebooks]
    Coverage --> EDA
    OSV --> EDA
```

## The measurement chain

| Layer | Tool or source | What it answers | Output to preserve |
| --- | --- | --- | --- |
| Repository practices | OpenSSF Scorecard public API | What security practices were observed for a source repository at a scan date? | Raw JSON, scan date, repository commit, per-check scores, retrieval time |
| Package identity and graph | Package registry metadata and deps.dev | Which exact package release maps to the repository, and which resolved package versions are direct or indirect dependencies? | Registry metadata, resolved nodes and edges, graph errors, collection time |
| Component inventory | Syft | What components can be catalogued from a specific scan target or lockfile? | Raw SBOM, Syft version, target type and hash, catalogers used |
| Public advisories | OSV API | Which public advisories match an exact ecosystem, package and version? | Request and response, query status, advisory IDs, collection time |
| Connected graph, optional | GUAC | Can SBOM, package, Scorecard and OSV facts be linked and queried together? | Input documents, GUAC version/configuration, query and result |

These layers answer different questions. The Scorecard aggregate is a set of repository-practice heuristics, and its own documentation cautions against treating it as a definitive report. Its public weekly API omits `CI-Tests`, `Contributors`, and `Dependency-Update-Tool`. Preserve all returned checks and keep negative/unavailable scores separate from zero. The current local Requests response is dated 2026-11-30; later package and OSV queries will have different dates. [Scorecard documentation](https://github.com/ossf/scorecard#scorecard-rest-api).

### Why deps.dev is useful for the graph

The [deps.dev GetDependencies API](https://docs.deps.dev/api/v3/index.html#3-getdependencies) documents resolved graphs for npm and PyPI. It returns a root node, versioned nodes, edges, `SELF`/`DIRECT`/`INDIRECT` relations, and graph or node errors. A node can be both direct and indirect, with the API labeling it direct. It may also contain multiple nodes for the same package version, so count unique identities for package metrics while retaining the original graph for path analysis. Its graph models resolution on a generic 64-bit Linux system; the exact meaning differs by ecosystem. Record that environment assumption, and do not call it an observed installation on this Mac.

For this pilot, use deps.dev as the *resolved graph source* and Syft as a *separately documented component inventory*. Compare their package sets as a coverage check, not as interchangeable graph evidence. PyPI names are normalized under PEP 503 by deps.dev. Use ecosystem-aware package identities, preferably [Package URLs](https://github.com/package-url/purl-spec#why-use-purl), so npm and PyPI names cannot be conflated.

### What Syft adds and where it stops

[Syft catalogers](https://oss.anchore.com/docs/guides/sbom/catalogers/) distinguish declared dependencies from installed packages; directory and image scans have different defaults. A manifest with version ranges is not proof of installed exact versions. Syft's [Python capability table](https://oss.anchore.com/docs/capabilities/python/) lists different graph coverage for `requirements.txt`, lockfiles, and installed metadata. Its [JavaScript table](https://oss.anchore.com/docs/capabilities/javascript/) lists `package.json` as direct and `package-lock.json` as transitive evidence. Therefore, choose a pinned artifact or lockfile, explicitly set the target and dependency scope, and inspect the SBOM's cataloger metadata and any actual relationship records before claiming depth. The [Syft JSON guide](https://oss.anchore.com/docs/guides/sbom/json/) shows where `artifactRelationships` appear, but an SBOM's flat component inventory alone cannot establish graph edges.

### OSV matching rules

Use OSV's [version-specific query](https://google.github.io/osv.dev/post-v1-query/) or [batch query](https://google.github.io/osv.dev/post-v1-querybatch/) with the package ecosystem and exact version. A versioned purl and a separate `version` field must not be sent together. Batch results follow input order and return advisory IDs; preserve the input-to-output index and follow pagination tokens where present. A successful empty result means **no known OSV match at query time**. A failed query, missing version, unsupported identity, or incomplete graph is **unknown**. Count packages with at least one public advisory separately from the number of unique advisory IDs. OSV matching is not a claim that the downstream application is exploitable.

### GUAC decision

[GUAC](https://docs.guac.sh/guac/) can ingest SPDX and CycloneDX SBOMs, connect package relationships and certifications, and query them through [GraphQL](https://docs.guac.sh/guac/guac-graphql/). Its [OSV certifier](https://docs.guac.sh/guac/osv-certifier/) and [Scorecard certifier](https://docs.guac.sh/guac/scorecard-certifier/) show how those sources could join a graph. A local demo requires a running service; the in-memory GraphQL demo loses its graph on restart. Add GUAC only after the raw data and small analysis are reproducible. A documented data mapping and one meaningful query would be a useful extension; an unvalidated service setup would add little research value.

## Sample and scope

Selected sample: PyPI `requests` 2.34.2 and `Flask` 3.1.3; npm `express` 5.3.0 and `axios` 1.22.0. Registry metadata linked them to `psf/requests`, `pallets/flask`, `expressjs/express`, and `axios/axios`, respectively. The raw metadata and selection reasons are saved under `data/`. This is a balanced, manageable convenience sample, not a statistical sample. Axios was already a candidate in the project brief; its incident history did not determine inclusion based on OSV outcomes. No historically compromised release was executed. [PyPI Requests](https://pypi.org/project/requests/), [PyPI Flask](https://pypi.org/project/Flask/), [npm Express metadata](https://registry.npmjs.org/express/latest), [npm Axios metadata](https://registry.npmjs.org/axios/latest).

Use one resolved dependency snapshot for each pinned release. Exclude the root package from dependency counts. Define whether optional, peer, development, and platform-specific dependencies are in scope before querying. For PyPI, Python version, extras and environment markers matter. For npm, development and optional dependencies matter. Start with default runtime dependencies, record where the source cannot separate scope reliably, and avoid forcing a misleading comparison. With four projects, compare descriptions and counts, not ecosystem rates or correlations. Do not invent a high/low Scorecard threshold for this tiny sample.

## Data model and notebooks

Keep raw responses immutable and produce small derived tables with provenance keys:

- `projects`: ecosystem, package name, pinned version, repository, mapping evidence, inclusion reason.
- `scorecard_checks`: repository, scan date and commit, check, score, status, reason.
- `dependency_nodes` and `dependency_edges`: project, graph node ID, ecosystem, name, version, purl, relation, parent/child IDs, graph errors. Retain nodes even when multiple paths reach them.
- `sbom_components`: project, target and Syft version, cataloger, purl, version, match to graph identity and any coverage difference.
- `osv_queries` and `osv_matches`: package identity, exact version, query time, outcome (`match`, `no_match`, `failed`, `unqueryable`), advisory ID. This prevents unknown values being counted as safe.

Three notebooks are implemented. Version normalization is a possible extension:

1. `01_scorecard_eda.ipynb`: describe the first collected Scorecard result.
2. `02_pilot_eda.ipynb`: four-project checks, dependency counts, OSV query coverage, SBOM comparison and shared identities.
3. `03_paper_replication.ipynb`: applies graph reach and shortest depth measures inspired by Zimmermann et al. to the saved four-project sample.
4. A future version-normalization notebook could investigate exact-string mismatches before claiming inventory gaps.

The figures now show dependency depth by root and minimum path lengths to shared exact versions. Every notebook reads saved data and recomputes its tables; prose findings cite the exact snapshot and collection dates.

## Collection completed on 2026-12-12

1. Saved registry metadata and verified package-to-repository mappings for all four projects.
2. Pinned exact releases and recorded selection rationale before looking at OSV outcomes.
3. Collected and validated all four Scorecard responses.
4. Collected deps.dev graphs, resolved metadata-only lock targets, scanned them with Syft, queried OSV and built the analysis tables and figures.

The [findings](../findings.md) describe the resulting null OSV match and cross-source inventory differences without implying broad conclusions.
