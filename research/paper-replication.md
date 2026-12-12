# A bounded replication of a dependency-graph method

**Reference:** Markus Zimmermann, Cristian-Alexandru Staicu, Cam Tenny, and Michael Pradel. [“Small World with High Risks: A Study of Security Threats in the npm Ecosystem”](https://www.usenix.org/system/files/sec19-zimmermann.pdf), *28th USENIX Security Symposium*, 2019, pp. 995–1010. This note is based on the paper's full text, especially §§3.1–3.2 and 4.1.

## Research question adapted here

The paper studies how dependency structure creates implicit exposure and how widely individual packages can affect dependents. We ask a deliberately smaller question: **How many distinct package versions are reachable from each of our four pinned releases, at what minimum depth, and which exact versions occur under more than one sampled root?** This directly supports the BEAR project's interest in inherited and shared dependency exposure. It does not establish a vulnerable or weak package.

## Method mapping

| Paper concept | This pilot's operational measure | Difference |
| --- | --- | --- |
| Dependency graph (G_t) with edges from dependent to dependency (§3.1) | Saved [deps.dev](https://docs.deps.dev/api/v3/index.html) nodes and edges for four pinned releases | Four resolved versioned graphs at one collection date, not the historical npm ecosystem graph |
| Implicitly trusted packages, ITP(p), all packages reachable from a package (§3.2, Definition 3.5) | Distinct ecosystem/name/version identities reachable from each root, excluding the root | Version identities rather than package names; no observed code execution |
| Package reach, PR(p), packages that transitively depend on a package (§3.2, Definition 3.4) | Number of **sampled roots** whose saved graphs include the same exact version | Maximum is four; cannot be interpreted as npm popularity or ecosystem impact |
| Direct and transitive growth (Figure 3, §4.1.1) | Shortest edge depth from each root; group depth 1, 2, and 3+ | One snapshot, so there is no growth trend or temporal inference |

`scripts/analyze_graphs.py` traverses actual graph edges from root node 0 using breadth-first search. It records the shortest path to each node, collapses repeated nodes with the same ecosystem/name/version to the minimum depth, and counts each identity once per root. It rejects out-of-range edge indices. The two small tests cover a cycle, multiple paths and a repeated identity. Its outputs are `data/processed/dependency_depths.csv` and `sample_reach.csv`. [Notebook 03](../notebooks/03_paper_replication.ipynb) reads those saved tables and generates the figures.

## Observations in this snapshot

| Root release | Depth 1 | Depth 2 | Depth 3+ | Total distinct reachable versions | Maximum minimum depth |
| --- | ---: | ---: | ---: | ---: | ---: |
| Requests 2.34.2 | 4 | 0 | 0 | 4 | 1 |
| Flask 3.1.3 | 6 | 0 | 0 | 6 | 1 |
| Axios 1.22.0 | 3 | 7 | 18 | 28 | 5 |
| Express 5.3.0 | 28 | 18 | 21 | 67 | 6 |

Axios and Express share 17 exact npm dependency versions. Sixteen are indirect from **both** roots; `debug@4.4.3` is direct for Express and at depth 2 for Axios. The deepest shared version, `dunder-proto@1.0.1`, is at depth 5 for Axios and 6 for Express. These depths come from saved graph edges, not a flat SBOM component list. A shared version is a common dependency, not evidence that it is vulnerable or malicious. None of the four roots' resolved dependency versions returned a public OSV match in the 2026-12-12 snapshot.

![Dependency depth by root](../figures/dependency-depth.png)

![Shared npm version depths](../figures/shared-package-depth.png)

## Why this helps the mentorship project

The method adds a **graph-level explanation** to a list of packages: two projects can depend on the same version at different depths, and a root's direct dependency count can hide a much larger reachable set. The [evidence agreement audit](evidence-audit.md) adds a source-comparison step beyond the paper's graph measures, showing how graph/SBOM joins can change the shared set. Together, these give a concrete basis for studying shared weak points once vulnerability and package-posture data are available. A larger study could prespecify a sample, harmonize resolver environments, examine historical snapshots, add maintainer identities with careful provenance, and then ask whether public advisories or low Scorecard check scores concentrate in high-reach components.

## Boundaries

- The paper covered a large historical npm ecosystem and included maintainers and public vulnerabilities. This pilot covers two npm and two PyPI releases, one resolution snapshot, and no maintainer-reach analysis.
- deps.dev's graph represents a generic Linux resolution; the separate Syft lock targets can resolve different versions. We do not combine their edges or pretend they describe one installation.
- Reverse reach is only among selected roots. It is sensitive to sample choice, so ranking packages by this value would not identify ecosystem-wide weak points.
- The zero OSV matches do not reproduce the paper's vulnerability prevalence results, and no statistical comparison with the paper is valid.
