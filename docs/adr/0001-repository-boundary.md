<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Repository boundary decision
-->

# Repository boundary for SCPN-QC-FOUNDATION-TOOLS

## Context

SCPN-QC-FOUNDATION-TOOLS distributes Python checks and tests for Quantum
Computing Systems repositories. Adoption writes into a receiving checkout.

## Decision

Distribute the shared checks and their tests while preserving the receiving
project’s preflight command and repository facts.

## Consequences

Each consumer has its own build and pin maintenance commands. Replacing its
preflight could remove checks that the shared package cannot reproduce.

A reviewer must check the [validation limits](../../VALIDATION.md) when
changing the boundary. A dependency map cannot authorise a release.
