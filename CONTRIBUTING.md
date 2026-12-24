<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Contributing
-->

# Contributing

Read [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md). Retain attribution and
identify the origin and licence of any external material.

Follow the [code of conduct](CODE_OF_CONDUCT.md). Discuss changes affecting the
contract with the [maintainer](MAINTAINERS.md) before implementation. For
authorised changes, include the motivation, affected revisions, compatibility
assessment, tests and updated documentation.

Run the affected checks using a disposable repository and verify both accepted
inputs and expected refusals. Keep project-specific facts out of shared logic.
Check clean and mismatched receipts in a disposable consumer. Record the
affected release and any header transformation. Report limitations and failures
alongside successful results. Use [SECURITY.md](SECURITY.md) for sensitive
reports.

## Documenting changes

For each user-visible change add a [change fragment](changelog.d/README.md)
and run `pixi run --locked changes` from the repository root. Keep pending
changes separate from the [dated changelog](CHANGELOG.md).
