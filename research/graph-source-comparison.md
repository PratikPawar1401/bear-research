# Saved graph and lockfile comparison

This offline audit compares the **12 December 2026** deps.dev graph snapshots with edges reconstructed from the four pinned npm and `uv` lock targets. Run `.venv/bin/python scripts/compare_graph_sources.py` to regenerate [the summary](../data/processed/graph_source_summary.csv) and [the edge-level table](../data/processed/graph_edge_comparison.csv). The script makes no network requests and does not install packages.

## Why this matters now

The [deps.dev team announced](https://blog.deps.dev/graph-deprecation/) that it stopped generating new resolved dependency graphs for newly published versions on **14 December 2026**. Previously generated graphs remain available through its API until **20 May 2027**, and direct package requirements remain supported. Our archived responses preserve this pilot, but a larger study cannot assume that `GetDependencies` will supply graphs for future releases. The team's recommended alternatives include project lockfiles, SBOMs and build records, or native resolvers paired with direct requirements.

## Method

- The selected package release is the root. Synthetic `bear-research-*-snapshot` target packages are excluded.
- For deps.dev, the script follows saved `fromNode`/`toNode` edges from node zero and rejects graph or node errors.
- For npm lockfile version 3, it reads each installed package's `dependencies` and resolves a name to the nearest matching `node_modules` path. For `uv.lock`, it follows the locked `dependencies` entries. Missing or ambiguous targets raise an error. The current targets have no peer, optional or conditional relationships; the script rejects these rather than silently deciding their meaning.
- Edges connect **versioned package identities**. Equivalent PyPI name spelling and release versions use Python Packaging rules (`packaging==26.4`); npm versions remain exact strings. The output retains both original version spellings. Duplicate physical paths with the same versioned identity collapse to one edge.
- A second, name-only edge count helps diagnose whether a mismatch comes from a different version or a different package relationship. **Name-only agreement must not be used for OSV matching.**

The lock targets were resolved with npm 11.19.1 and uv 0.12.22 for Python 3.13. deps.dev's saved graphs represent its generic Linux resolution. Source and collection metadata are in [`data/raw/depsdev/`](../data/raw/depsdev/) and [`data/raw/syft/`](../data/raw/syft/); the pinned targets are in [`data/targets/`](../data/targets/).

## Results

| Root | deps.dev nodes / lock nodes | Shared versioned edges | deps.dev-only / lock-only versioned edges | Shared name-only edges | deps.dev-only / lock-only name edges |
| --- | ---: | ---: | ---: | ---: | ---: |
| Requests 2.34.2 | 4 / 4 | 4 | 0 / 0 | 4 | 0 / 0 |
| Flask 3.1.3 | 6 / 6 | 8 | 0 / 0 | 8 | 0 / 0 |
| Express 5.3.0 | 67 / 64 | 111 | 16 / 13 | 124 | 3 / 0 |
| Axios 1.22.0 | 28 / 25 | 27 | 14 / 11 | 38 | 3 / 0 |

Requests' `idna` node is written `3.22.0` in deps.dev and `3.22` in the `uv` lock. These are equivalent PyPI versions, so its edge matches. In each npm target, the lockfile resolves `get-intrinsic@1.3.0`, while deps.dev reports `1.3.1`. Every edge touching that version appears separately in the versioned comparison. The remaining three deps.dev-only name edges in each npm graph lead from `get-intrinsic@1.3.1` to `async-function`, `async-generator-function` and `generator-function`; these names are absent from the lock targets. There are no lock-only name edges in this sample.

The result is a narrow, reviewable finding about **these four saved resolutions**. It does not show that either resolver is incorrect, that Syft missed a component, or that a dependency is vulnerable. Resolver time, operating system, Python version, package manager settings and the synthetic target manifests can change the result. A larger study should choose a graph source and environment in advance, keep its lock/build evidence, and report missing graph data separately from zero dependencies.
