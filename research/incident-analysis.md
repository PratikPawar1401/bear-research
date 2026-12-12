# Incident notes and measurement boundaries

Checked against primary project accounts on 2026-12-12. These incidents are context, not observations from our four-release dataset.

## Axios npm compromise

The [Axios maintainer's postmortem](https://github.com/axios/axios/issues/10636) says malicious versions `1.14.1` and `0.30.4` were published on 2026-03-31 through a compromised maintainer account and introduced `plain-crypto-js@4.2.1`. We do **not** download, install, or execute those releases. A lockfile or SBOM from an affected installation could reveal the added dependency, but a repository Scorecard scan of clean source code would not necessarily expose a compromised npm account or malicious publication. OSV only reports what its public records cover at query time. Our sample uses the separately pinned `axios@1.22.0`; its empty OSV result says nothing about the malicious releases.

## PyTorch nightly dependency confusion

The [PyTorch Foundation account](https://pytorch.org/blog/compromised-nightly-dependency/) describes `torchtriton` from PyPI taking precedence over PyTorch's package index for some Linux nightly installations in December 2022. This is an example where package **name and distribution source** matter. A name-only SBOM can hide the distinction; provenance, index URLs and package hashes are relevant evidence. Scorecard practices and an OSV version query alone cannot reconstruct the installer's index choice.

These examples illustrate why package identity, release channel, dependency evidence and repository practices must remain separate in the pilot. They are not proof of exposure in the sampled current releases.
