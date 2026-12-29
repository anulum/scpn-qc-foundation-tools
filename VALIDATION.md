<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Validation guide
-->

# Validating SCPN-QC-FOUNDATION-TOOLS

## Local checks

Run from a trusted checkout on Linux x86-64 with Python 3.11 or later
and Pixi 0.86.0 available on PATH. Adoption tests need the original Git
objects for releases 0.2.0 through 0.2.5 and the 0.3.1 template source
`e8bf98bdbbdbbdb2cc0c33c4fe1d8dc47eda4ac4`. A source archive lacks those
objects. If a separate trusted repository holds them, make its object
directory available to the test process before starting the checks.

```sh
export GIT_ALTERNATE_OBJECT_DIRECTORIES="$(git -C "$source" rev-parse --path-format=absolute --git-path objects)"
```

The installed command can [verify existing files](INSTALL.md#check-installed-files-without-git)
without these objects.

```sh
python3 tools/preflight.py
```

With a populated cache, add `--offline`. A successful run returns 0
and builds `site/index.html` from `handbook/`. The architecture documents
under `docs/` are repository references. Review their links separately.
A missing lockfile or failed task must stop the run. A site left by an
earlier build cannot establish success.

## Verify the producer inventory

Set `work` to a writable directory outside the checkout. From a trusted
producer checkout, run these commands before selecting templates for a
release.

```sh
set -eu
test -d "${work:?Choose an output directory}"
python3 -ISB -W error -m unittest discover -s scripts -p test_templates.py
python3 -ISB -W error scripts/check_templates.py > "$work/templates.json"
sha256sum "$work/templates.json"
```

The check emits the sorted, compact JSON map without a trailing newline.
Check the exit status before using that file. A changed digest, missing template, extra
Python file, nested directory or linked input stops the check. Review
changes to [shared-files.toml](shared-files.toml) with the corresponding
templates. Leave the receiving project's facts and preflight in place.

## What the result covers

Run `pixi run --locked test-adoption` for installation, upgrades,
offline verification and refusal cases. Run `pixi run --locked test` to exercise the 0.2.0
snapshot in a temporary project.
The rehearsal checks the manifest, preserves the consumer preflight,
runs the shared checks and changes a managed file to confirm rejection.
A successful run ends with `Modified release refused`.

Run `pixi run --locked test-adoption-protocol` from a checkout with full Git
history. The task runs the state machine, the receipt comparison and the
upgrade from 0.2.5 in temporary directories. The 0.3.0 case uses the
installer from the 0.3.1 template revision to read the superseded draft.
The reference file under `validation/__snapshots__` is reviewed input.

### Reproducing the issued installation

The receipt in `validation/fixtures/0.2.5/tools/shared-tools.json` is the
one installed at CONFORMANCE-WITNESS revision
`3406761dd909c9ab191a511972d872bc8adc0653`. Four templates differ from
0.3.1. Their files ending in `.py.txt` hold the original bytes from
`533c248e3d9f12653a9aed279df77bb92b30135f`. The other six come from
`e8bf98bdbbdbbdb2cc0c33c4fe1d8dc47eda4ac4`. The test checks every digest
against the issued receipt before rendering a disposable project. These
fixtures serve only to reconstruct that example. Keep the original source
for each issued revision if you need to reinstall it.

The installer writes four changed templates followed by the new receipt.
The test reconstructs the four states between writes and five states with
an incomplete file. Each must fail verification for both versions and
refuse a retry without further edits. In a disposable trial, discard the
incomplete copy and restore a verified backup before retrying. Check the
receipt again. The test models file contents after interruptions. It
establishes neither atomic writes nor automatic recovery from power loss.

The consumer still needs to run its own pin maintenance tests with
`command_runner` and release tests with `workflow_yaml` when present. A successful rehearsal cannot establish that an existing
project’s configuration or provenance receipts are correct.

Run the separate [scanner and hook checks](CHECKS.md) as applicable.
Record the commit and command with each result. The [architecture](ARCHITECTURE.md)
describes what remains under project control.

## Rehearse a project update

Use Python 3.11 or later on Linux in an idle, backed-up checkout. Use
only a trusted FABRICA packet with an independently approved packet
SHA-256. A digest alone cannot authenticate its author. Store the packet
privately outside the checkout because it includes both versions and
local project facts.

```sh
pixi run test-update
python3 -I -B scripts/foundation_update.py check "$root" "$project_id" "$packet" "$packet_sha256"
python3 -I -B scripts/foundation_update.py apply "$root" "$project_id" "$packet" "$packet_sha256"
```

Check reports remaining files. Apply writes the receipt last. A repeated
apply after completion writes zero files. After interruption, inspect the
checkout and use the same arguments with `resume` to finish or `restore`
to undo the completed prefix in reverse order. Exit 2 requires inspection.
Unexpected edits or out-of-order changes block recovery.

The directory lock coordinates cooperating writers. Each replacement
is atomic, but a crash can leave a partial update, temporary files or
empty directories. Keep other writers and readers out until verification.
Recovery restores managed contents and permission bits only.

## Strict Python checks

Run `pixi run --locked typecheck` at the repository root. The locked
mypy checks source and tests against Python 3.11. Both the local
`check` task and the assurance workflow run this check.

The declarations in `stubs/` describe the receiving project's child
process and workflow reader interfaces. Verify the implementations in
the receiver before adoption. The declarations supply no runtime code.
