<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Repository overview
-->

# SCPN-QC-FOUNDATION-TOOLS

SCPN-QC-FOUNDATION-TOOLS distributes Python checks and tests for Quantum
Computing Systems repositories. Adoption writes into a receiving checkout.

[Build and test the standalone installer](INSTALL.md)

## Rehearse the next receipt

Use a trusted, full Git clone of the default branch with Python 3.11 or
later and Git on PATH. From the repository root, run this example in a
Python session. It installs the 0.3.1 candidate in a temporary directory,
checks the ten managed files and removes the temporary directory on exit.

```pycon
>>> import json
>>> import subprocess
>>> import sys
>>> from pathlib import Path
>>> from tempfile import TemporaryDirectory
>>> revision = "e8bf98bdbbdbbdb2cc0c33c4fe1d8dc47eda4ac4"
>>> with TemporaryDirectory() as folder:
...     consumer = Path(folder)
...     (consumer / "tools").mkdir()
...     (consumer / "tests").mkdir()
...     facts = consumer / "tools/foundation.toml"
...     _ = facts.write_text('[repository]\nname = "EXAMPLE"\n', encoding="utf-8")
...     command = [
...         sys.executable, "-I", "adopt.py", folder,
...         "--release", "0.3.1", "--revision", revision,
...     ]
...     paths = subprocess.check_output(command, text=True, timeout=60)
...     result = subprocess.check_output(command + ["--verify-only"], timeout=60)
...     print(len(paths.splitlines()), json.loads(result)["verified"])
11 10

```

The installer reports eleven paths including `tools/shared-tools.json`.
Each project keeps its own `tools/foundation.toml` and `tools/preflight.py`.
The 0.3.1 candidate replaces the 0.3.0 draft. Three tools have new digests
after formatting. The installer can still verify an existing 0.3.0 receipt
and refuses to install that draft. A successful check establishes file
integrity. Adoption and release approval are separate decisions.

## Check an existing installation

Use `--verify-only` with the expected release and its full source commit.
For an existing 0.2.5 installation, set `consumer` to the receiving project
and run the following command from the producer checkout.

```sh
python3 -I adopt.py "$consumer" --verify-only --release 0.2.5 \
    --revision 533c248e3d9f12653a9aed279df77bb92b30135f
```

The command prints `{"verified": 10}` for a matching 0.2.5 receipt.
It checks the pinned inventory without Git or writes. A different version,
missing file or local edit causes the command to fail. For a machine
without the producer checkout, use the [installed command](INSTALL.md#check-installed-files-without-git).

## Install a pinned snapshot

Use a disposable receiving project with a real directory for each of
`tools/` and `tests/`. Set the repository name in `tools/foundation.toml`.
Review the source revision before installation. A clone of the public
history cannot install versions 0.2.0 through 0.2.5. Reinstallation needs
the exact original Git commit. Use `--source "$producer"` to select a
trusted local repository that contains the commit.

The installer checks the requested pin and the existing receipt before
reading the source. It refuses downgrades, local changes to managed files
and collisions with unmanaged paths. A missing template stops installation.
An interrupted write can leave a partial update. Inspect the changes and
run the receiving project's own checks before adoption.

The [validation guide](VALIDATION.md) covers the clean checkout and the
separate compatibility check with archived releases.

[Architecture](ARCHITECTURE.md) · [Checks](CHECKS.md) · [Security](SECURITY.md)
· [Licence](LICENSE) · [Notice](NOTICE.md)

## Text and data mining reservation

The rightsholder, Miroslav Šotek (ANULUM), expressly reserves the use of the
works in this repository for text and data mining, including the collection of
this content for, and its use in, training, fine-tuning or evaluating machine
learning and artificial intelligence models, in accordance with Article 4(3) of
Directive (EU) 2019/790 and the national provisions transposing it.

No permission for such use has been granted beyond what the licence in
`LICENSE` grants. This reservation does not change that licence: uses the
licence permits remain permitted on its terms, including its attribution and
share-alike conditions.

Reservation made on 2026-12-30. Requests for permission: contact the
rightsholder through the contact listed in this repository.
