<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Development instructions
-->

# Development environment

Use Pixi 0.87.0 on Linux x86-64. From this checkout run the following
command to install the locked tools and check licensing and spelling and
run the test suite.

```sh
pixi run --locked check
```

Run individual tasks with `pixi run --locked licenses` or
`pixi run --locked spelling`. Run the suite with `pixi run --locked test`.

The first run needs access to conda-forge or a populated Pixi cache.
For cached runs use `pixi run --locked --offline check`. The local
environment lives under `.pixi/` by default. No sibling checkout is
required. See [repository checks](CHECKS.md) for separate hook and CI
tools including Gitleaks.

To extend this repository, edit the dependencies and tasks in
`pixi.toml`, run `pixi lock` and review the package sources and hashes.
Run the locked checks before committing both files together. Keep
generated package records intact and licensing in `pixi.lock.license`.

## Consumer tests

The test task runs the release installer in a temporary checkout, verifies
the resulting manifest, runs the shared tool and repository facts tests
there and checks rejection of a modified file. The files under `tests/`
are consumer templates. Pin maintenance tests additionally require the
consumer's own `command_runner` module and repository layout. Run them in
the adopting project. The distributor does not supply those inputs.

## Offline documentation

Run `pixi run --locked docs` and open `site/index.html`. The build replaces
`site/`. Keep only publishable material in `handbook/`. Add new pages to
`mkdocs.yml` and the relative links in `handbook/llms.txt`.

The locked environment includes Playwright. Set `axe_js` to the local path
of `axe.min.js` from axe-core 4.14.1 and `chromium` to the path of the
Chromium executable. The audit verifies the script digest before loading it.

```sh
pixi run --locked python scripts/check_site.py "$axe_js" "$chromium"
```

The audit checks navigation, horizontal overflow and automated accessibility
findings offline at 320 and 1280 pixels. Also check keyboard navigation
and the reading order manually before publication.
