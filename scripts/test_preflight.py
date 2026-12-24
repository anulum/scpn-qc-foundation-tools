# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Preflight command tests

"""Exercise the public preflight command outside the checkout root."""

import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "tools/preflight.py"


class PreflightTests(unittest.TestCase):
    """Check failure paths without running the aggregate task recursively."""

    def test_missing_pixi(self) -> None:
        """A missing executable must fail before any task starts."""
        with TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, "-I", "-B", ENTRY],
                cwd=directory,
                env={**os.environ, "PATH": directory},
                capture_output=True,
                text=True,
            )
        self.assertEqual(result.returncode, 127)
        self.assertIn("Install Pixi", result.stderr)

    def test_incomplete_checkout(self) -> None:
        """Reject missing locks and omitted documentation checks."""
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            entry = root / "tools/preflight.py"
            shutil.copyfile(ENTRY, entry)
            manifest = (ROOT / "pixi.toml").read_text(encoding="utf-8")
            (root / "pixi.toml").write_text(manifest, encoding="utf-8")
            for error in ("missing pixi.lock", "expected test-preflight"):
                if error == "expected test-preflight":
                    shutil.copyfile(ROOT / "pixi.lock", root / "pixi.lock")
                    reduced = manifest.replace('docs = "mkdocs build --strict"', "")
                    self.assertNotEqual(manifest, reduced)
                    (root / "pixi.toml").write_text(reduced, encoding="utf-8")
                with self.subTest(error=error):
                    result = subprocess.run(
                        [sys.executable, "-I", "-B", entry, "--offline"],
                        cwd=root.parent,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn(error, result.stderr)
