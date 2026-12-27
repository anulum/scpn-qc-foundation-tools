<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Components and evidence flow
-->

# Components and evidence flow

SCPN-QC-FOUNDATION-TOOLS distributes Python checks and tests for Quantum
Computing Systems repositories. Adoption writes into a receiving checkout.

## Adoption and verification

`adopt.py` reads the receiving project’s existing `tools/foundation.toml`.
It reads templates from a pinned Git commit and checks the SHA-256 of
the sorted, compact JSON file map against the producer's version table.
It renders the project name in the seventh header line and records
the source, version and template digests in `tools/shared-tools.json`.
The distribution excludes `tools/preflight.py`. The consumer keeps its
own entry point.

## Producer inventory

The producer records the SHA-256 digest of each shared Python template
in [shared-files.toml](../shared-files.toml). The check compares this
list with the files under `tests/` and `tools/` before exporting the map.
It omits the local `tools/preflight.py`, even if the producer uses one.
The verification fails if the inventory claims that path.

Review the map and the templates at the same signed revision. A map
identifies content. Adopting a release also requires the version and full
revision from the installer's pin table. The check leaves the receiving
repositories untouched.

## Consumer checks

The installed `tools/check_shared_tools.py` compares local files with the
local manifest. Independent verification needs a trusted producer map.
For an upgrade, the installer also checks the old map against the producer
table and verifies the installed bytes before replacing files.
The release rehearsal in `validation/consumer.py` also checks that adoption
preserves the consumer preflight. The receiving project supplies its own
`command_runner` for pin maintenance tests.

## Reviewing a change

A reviewer can capture the committed repository root with ARCHITECTURA.
FABRICA can combine that map with a RIGOR audit for the same revision
and the profile used for that audit. Keep the checkout name consistent
with the audit. Local edits require a fresh capture after commit.

Use the resulting list of possible consumers to select additional tests.
Review unmapped files directly, including documentation and configuration.
Neither the map nor the audit runs the receiving project’s tests.

[Repository boundary](adr/0001-repository-boundary.md) · [Validation](../VALIDATION.md)
