<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Threat model and safeguards
-->

# Threats and safeguards for SCPN-QC-FOUNDATION-TOOLS

Adoption can replace files in the target. Review the source revision and
the proposed target before running it. Use a disposable checkout without
credentials and compare the resulting changes with the release file list.
The manifest comes from the installer, so a matching digest alone cannot
authenticate its producer.

Reject unexpected changes to project facts or the local preflight.
Discard a failed rehearsal and start from the previously trusted revision.

## Evidence handling

Treat repository maps and audit outputs as private review material.
Keep them outside the handbook and release archives. Check the producer,
revision and scope before relying on a report. If these checks fail,
regenerate the report from a trusted checkout.

[Report a concern privately](../SECURITY.md).
