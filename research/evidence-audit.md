# Evidence agreement audit

The four-project graph analysis depends on package identities from more than one source. Before interpreting an absent component as a gap, this audit compares the saved deps.dev graph identities with Syft's inventory from separate pinned lock targets. It is a **measurement check**, not a security score.

## Method

`scripts/audit_evidence.py` groups `data/processed/sbom_coverage.csv` by project, ecosystem and package name. It compares the sets of versions reported by each source and assigns one category: exact agreement, equivalent PyPI version spelling, different versions, graph-only name, or SBOM-only name. PyPI version equality uses the [Python Packaging version specification](https://packaging.python.org/en/latest/specifications/version-specifiers/#version-matching) through pinned `packaging==26.4`; it does not apply Python version rules to npm. The original strings remain in `data/processed/evidence_audit.csv` for review.

| Release | Exact version agreement | Equivalent PyPI spelling | Different version | Graph-only names | SBOM-only names |
| --- | ---: | ---: | ---: | ---: | ---: |
| Requests 2.34.2 | 3 | 1 | 0 | 0 | 0 |
| Flask 3.1.3 | 6 | 0 | 0 | 0 | 0 |
| Axios 1.22.0 | 24 | 0 | 1 | 3 | 0 |
| Express 5.3.0 | 63 | 0 | 1 | 3 | 0 |

Requests' `idna` appears as `3.22.0` in deps.dev and `3.22` in Syft. Python's version rules treat these as equivalent release identifiers. Both npm targets have `get-intrinsic@1.3.1` in deps.dev and `1.3.0` in their Syft-scanned lock targets. Both also have three function-related names in deps.dev that are absent from the lock target inventory. These findings require resolver and target investigation; they are not evidence that either tool is wrong.

Of the 17 exact npm versions shared by Axios and Express in deps.dev, 13 also appear with the same version in **both** Syft inventories. Four do not match both lock-target inventories (three absent names and the `get-intrinsic` version difference). Thus “shared by two projects” depends on the resolution source. The graph-based reach results continue to use deps.dev consistently, while this audit shows how the shared set changes with another collection method.

## Value for the mentorship

The proposed mentorship combines Scorecard, SBOMs, GUAC and OSV across ecosystems. This pilot shows a concrete integration hazard: package identity, version syntax, target environment and resolution time can alter which graph nodes are joined to SBOM components and queried in OSV. A future larger pipeline should keep per-source identities, normalize only under the correct ecosystem rules, preserve disagreements as reviewable records, and include query/graph failures in coverage reporting. Doing so prevents a missing join from silently becoming “no vulnerability found.”

This audit does not validate the completeness of either source or determine which npm resolution is preferable. It is a reproducible diagnostic using the four saved snapshots.
