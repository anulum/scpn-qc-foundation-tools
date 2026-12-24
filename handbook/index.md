<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Overview
-->

# SCPN-QC-FOUNDATION-TOOLS

This repository distributes the SCPN Quantum Computing Systems tool templates.
An adopting project supplies repository facts, provenance receipts and a Scorecard schedule.

## Rehearse adoption

Run `pixi run --locked test` here. The test creates a temporary consumer and
runs the release installer. It checks the installed files against their manifest,
runs the facts and shared tool tests and edits a file to verify refusal.

The installer writes to its target. Use a disposable checkout for a manual rehearsal.
The pin maintenance tests need the receiving project's own `command_runner` module.
Run those tests there before accepting a release.
