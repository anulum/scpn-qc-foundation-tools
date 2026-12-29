<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Governance
-->

# Governance

The scope of SCPN-QC-FOUNDATION-TOOLS covers the adoption script, repository
facts and shared Quantum checks.

## Decisions

Miroslav Šotek retains final authority over the project scope, licensing,
publication and releases. The [maintainer record](MAINTAINERS.md) identifies
the contact and the procedure when the maintainer is unavailable. A review
request does not delegate release authority.

## Changes and disagreements

Describe the affected consumers, compatibility implications and verification
evidence in the change request. Check clean and mismatched receipts in a
disposable consumer. Record the affected release and any header transformation.
Request independent review and record unresolved objections before merging.
Keep the existing behaviour while a compatibility dispute remains open. Send a
decision request or appeal with the competing options and evidence to
<protoscience@anulum.li>. Keep sensitive information private.

Follow [CONTRIBUTING.md](CONTRIBUTING.md) and the [code of
conduct](CODE_OF_CONDUCT.md). Report security concerns through
[SECURITY.md](SECURITY.md).

## Applicability of the repository standard

Five criteria fall outside the current scope of these local tools.

- **Container services (C16).** The commands run on demand. There is no
  service to operate.
- **Physical units (C31).** The tools do not convert physical quantities.
- **Model and dataset cards (C44).** The distribution contains no trained
  models or research datasets.
- **Large validation data (C45).** The checks need no large reference dataset.
- **Scientific computing (C49).** The tools check local files and receipts.
  They perform no scientific calculations.

Reassess each criterion before adding a feature that changes its scope.

Decision record for this scope: sha256:78b6d2c0f33a8b9de0ea8f9fb357f1d3037a7b78ae94944f200a03aacf634517
