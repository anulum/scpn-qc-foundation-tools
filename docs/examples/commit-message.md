<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Executable examples
-->

# Check a commit message before committing

Run `pixi run --locked test-examples` from the repository root to try these
examples. They use the same command as the Git hook. Each run reads a
temporary file and leaves the index and history untouched.

## Try a scoped subject

Start with the type, an optional scope in parentheses and a short description.
Only the first line sets the subject. The blank line separates the body.

```pycon
>>> import subprocess
>>> import sys
>>> from pathlib import Path
>>> from tempfile import TemporaryDirectory
>>> def check(message):
...     with TemporaryDirectory() as directory:
...         path = Path(directory) / "commit message"
...         if message is not None:
...             _ = path.write_text(message, encoding="utf-8")
...         return subprocess.run(
...             [sys.executable, "-I", "-B", "scripts/check_commit_message.py", str(path)],
...             capture_output=True, text=True, check=False, timeout=10,
...         )
>>> result = check("docs(guide): explain local checks\n\nAdd a worked example.")
>>> result.returncode, result.stdout, result.stderr
(0, '', '')

```

## Correct the first line

A valid second line cannot repair a malformed subject. Move the type to the
first line and run the check again.

```pycon
>>> result = check("Update guide\n\ndocs: explain local checks")
>>> result.returncode, result.stderr.strip()
(1, 'Expected type(scope): description or type: description')
>>> check("docs: explain local checks").returncode
0

```

## Distinguish an unreadable file

If the command exits with code 2, check the file path and UTF-8 encoding.
Here `None` tells the example to leave the file absent.

```pycon
>>> result = check(None)
>>> result.returncode, result.stderr.strip()
(2, 'Cannot read the UTF-8 commit message')

```
