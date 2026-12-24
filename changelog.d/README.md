<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Change fragments
-->

# Pending changes

Add one plain text file per user-visible change. Name it
`+short-description.added.txt` with a unique description. Use `changed`,
`fixed` or `removed` instead of `added` when appropriate. Write one
complete sentence without a bullet, date, author or internal identifier.
The repository's REUSE metadata covers these files.

From the repository root run `pixi run --locked changes`. Review the
grouped Markdown and confirm that each change appears once. The preview
leaves files and the Git index intact.

## Maintaining the changelog

Only during an approved release, start from a clean branch and review
the draft with the agreed date. Set `version` to the approved version
and `day` to its ISO date (YYYY-MM-DD).

```sh
pixi run --locked towncrier build --draft --version "$version" --date "$day"
```

For the final build replace `--draft` with `--yes`. Towncrier inserts
the dated entry in `CHANGELOG.md`, removes the included fragments and
stages the result. Review the staged diff before committing. Combine
changes for a given date into one entry. Keep this guide in the directory.
