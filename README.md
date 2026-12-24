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

## Verify before adoption

Run `python3 tools/preflight.py` in a trusted checkout with Python 3.11
or later and Pixi 0.86.0. The [validation guide](VALIDATION.md) explains
the disposable consumer rehearsal. Use a clean, disposable target for
any manual run of `adopt.py`. Supply the exact version and full commit
from an independently reviewed source. Review the changes before accepting them.

## Install a pinned snapshot

Start with a trusted Git checkout of the producer containing the selected
commit. Prepare the consumer's `tools/foundation.toml` and the `tests/`
directory. Pass the actual consumer directory. Both the command and the
Python API reject a symbolic link as the destination root.

Before adopting a release or backing up its source, check that the source
contains the exact pinned commit. A clone of the default branch alone
may omit earlier releases. After restoring a backup, repeat the check
in the restored repository. The following example selects version 0.2.1.

```sh
python3 -I adopt.py "$consumer" --release 0.2.1 --revision 84443ab306fbc33545dc62491f43647b878714f6
```

Use `--source "$producer"` if the source commit lives in another local
Git repository. An unavailable commit stops installation. The installer
checks the selected file map and any existing installation before writing.
It refuses older versions, edits to managed files and collisions with
unmanaged paths. It preserves the consumer's facts and local preflight.
Use a disposable copy because an interrupted write can leave a partial
installation. Inspect the diff and run the consumer's checks before use.

[Architecture](ARCHITECTURE.md) · [Checks](CHECKS.md) · [Security](SECURITY.md)
· [Licence](LICENSE) · [Notice](NOTICE.md)
