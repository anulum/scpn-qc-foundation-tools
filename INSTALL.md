<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Offline installation
-->

# Install the Quantum adopter

This development wheel checks installed files and installs pinned releases.
Both operations require Python 3.11 or later. Installation also needs Git
on the executable search path and a local repository containing the chosen
commit. Test installation with a disposable copy of the receiving checkout.

## Build and install

Use an authorised, clean checkout. On Linux, run these commands from its
root. The build needs the wheels listed in `requirements-build.txt`. For
an offline build, set `PIP_NO_INDEX=1` and point `PIP_FIND_LINKS` at a
directory containing those wheels. Keep the resulting wheel with its
source revision and approved digest.

```sh
set -eu
work=$(mktemp -d)
python3.15 -m venv "$work/build"
"$work/build/bin/python" -m pip install --only-binary=:all: --require-hashes -r requirements-build.txt
"$work/build/bin/python" -m hatchling build -d "$work/dist"
sha256sum "$work"/dist/*
python3.15 -m venv "$work/tools"
"$work/tools/bin/python" -m pip install --no-index --no-deps "$work"/dist/*.whl
"$work/tools/bin/scpn-qc-foundation-tools" --help
```

## Check installed files without Git

Set `checkout` to the receiving project. Use the expected version and
its full source commit. The following command checks version 0.2.5.

```sh
"$work/tools/bin/scpn-qc-foundation-tools" "$checkout" --verify-only \
    --release 0.2.5 --revision 533c248e3d9f12653a9aed279df77bb92b30135f
```

The command reads the repository name from `tools/foundation.toml`.
It compares `tools/shared-tools.json` with the pinned inventory, then
checks each file with its repository header. It prints the number of
verified files as JSON. An error returns status 2 and leaves the files
untouched. The check accepts versions 0.2.0 through 0.2.5. The development
wheel also supports the [0.3.1 rehearsal](README.md#rehearse-the-next-receipt).
It can check a 0.3.0 receipt but refuses to install that superseded draft.
The package version identifies the installer. The receipt identifies the
selected set of templates independently.

## Supply the pinned source

Set `checkout` to a disposable receiving project prepared according to
the validation guide. Set `source` to a trusted repository containing the
original release objects. Use an approved version and its full revision.
A new Git history with identical files cannot supply an absent commit.

```sh
"$work/tools/bin/scpn-qc-foundation-tools" "$checkout" --source "$source" \
    --release "$version" --revision "$revision"
```

The installed module also accepts these arguments through
`python -m scpn_qc_foundation_tools`. Both installed forms require
`--source` for installation. The checkout command `python3 -I adopt.py` continues
to default to the directory of the script. Verify the receiving project's
own pins and preflight after each adoption.

## Python support

The runtime requires CPython 3.11 or newer. We retain compatibility with
3.11 and 3.12 for existing consumers beyond the [SPEC 0](https://scientific-python.org/specs/spec-0000/)
window. Check each minor version through 3.15 and test the 3.16 preview
separately. A preview result does not establish stable release support.

Use CPython 3.15 to reproduce the source archive. Older interpreters may
compress identical tar contents differently. The build and assurance
groups in `pyproject.toml` share the wheel hashes in
`requirements-build.txt` and `pylock.build.toml`. Update both files together.
