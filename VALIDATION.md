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

Use a trusted, full clone of the default branch on Linux x86-64 with
Python 3.11 or later, Git and Pixi 0.87.0 on PATH. Run the following
commands from the repository root. A shallow clone or a source archive
can lack the commits required for these checks.

```sh
set -eu
git cat-file -e 'e8bf98bdbbdbbdb2cc0c33c4fe1d8dc47eda4ac4^{commit}'
git cat-file -e '4ed736b23ae74d15dcb579e2a3b8c5a8e1753e76^{commit}'
pixi run --locked test-adoption
pixi run --locked test
pixi run --locked test-adoption-protocol
pixi run --locked python -IB -W error scripts/check_examples.py --doctest README.md
```

The [README example](README.md#rehearse-the-next-receipt) installs the
0.3.1 candidate before verifying it. The installed command can
[verify existing files](INSTALL.md#check-installed-files-without-git)
without a Git checkout.

### Check archived releases

A clone of the public history cannot install 0.2.0 through 0.2.5. Keep
the six original commits in a separate trusted Git repository. To test
compatibility, set `source` to its absolute path and run the command below
from the new checkout. It uses the original commits only as input.

```sh
python3 -B -W error -m validation.legacy_adoption --source "${source:?Set the archive path}"
```

The command verifies each installation and repeat, refuses downgrades
and compares six direct upgrades and one sequential upgrade with a clean
0.3.1 installation. It prints a verified line for each of the seven
versions. A missing original revision stops the run. Keep the archived
objects separate from the new checkout.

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

The `test-adoption` task covers installation, upgrades, offline verification
and refusal cases. The `test` task installs 0.3.1 in a temporary project.
It checks the receipt, preserves the project facts and local preflight,
runs the shared checks and changes one file to confirm rejection.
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
`command_runner` and release tests with `workflow_yaml` when present. Check each project's
configuration and provenance receipts separately.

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
