<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Local checks
-->

# Local checks

From the checkout root on Linux x86-64 with Pixi 0.87.0 run

```sh
pixi run --locked check
pixi run --locked docs
```

The first command checks licences and spelling and runs the project tests.
The second rebuilds this guide under `site/`. Open `site/index.html` directly.
The first installation requires conda-forge or a populated cache. For a cached
build use `pixi run --locked --offline docs`.

## Reviewing a change

Review the changed sources and locked packages together. Check both pages at
narrow and wide widths. The repository's `DEVELOPMENT.md` describes browser
checks. For private reports follow `SECURITY.md` in the checkout.
Read `LICENSE` and `NOTICE.md` before redistributing any material.
