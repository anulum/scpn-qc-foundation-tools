# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Application and recovery tests
"""Exercise the group installer with temporary receiver files."""

import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from foundation_update import FACTS, GROUP, RECEIPT, transfer


def image(data: bytes, mode: int = 644) -> list[object]:
    """Encode file contents and the portable mode."""
    return [base64.b64encode(data).decode(), mode]


class Recovery(unittest.TestCase):
    """Verify complete and interrupted transitions with actual disk writes."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "tools").mkdir()
        self.local = self.root / "tools/preflight.py"
        self.local.write_bytes(b"local")
        self.pin = hashlib.sha256(b"local").hexdigest()
        facts = (
            f'schema_version=1\n[repository]\ngroup="{GROUP}"\nid="sample"\n'
            f'[pins]\n"tools/preflight.py"="{self.pin}"\n'
            f'"tools/c"="{hashlib.sha256(b"stable").hexdigest()}"\n[sizes]\n'
        ).encode()
        self.first = self.root / "tools/a"
        self.second = self.root / "tools/b"
        self.stable = self.root / "tools/c"
        self.receipt = self.root / RECEIPT
        for file, data in [
            (self.root / FACTS, facts),
            (self.second, b"old"),
            (self.stable, b"stable"),
        ]:
            file.write_bytes(data)
            file.chmod(0o644)
        self.files: dict[str, Any] = {
            "tools/a": [None, image(b"new", 755)],
            "tools/b": [image(b"old"), None],
            "tools/c": [image(b"stable")] * 2,
            FACTS: [image(facts), image(facts + b"# revision\n")],
            RECEIPT: [None, image(b"receipt")],
        }

    def run_action(self, action: str, project: str = "sample") -> int:
        """Invoke the public installer with an external digest."""
        raw = json.dumps(
            dict(
                schema="fabrica.transfer.v1", decision_sha256=self.pin, files=self.files
            )
        ).encode()
        return transfer(
            self.root, project, raw, hashlib.sha256(raw).hexdigest(), action
        )

    def test_replay_and_recovery(self) -> None:
        """The receipt commits last and reversed writes restore bytes and modes."""
        self.assertEqual(self.run_action("check"), 4)
        self.assertFalse(self.first.exists())
        self.assertEqual(self.run_action("apply"), 4)
        self.assertEqual(self.first.stat().st_mode & 0o777, 0o755)
        self.assertFalse(self.second.exists())
        self.assertEqual(self.run_action("apply"), 0)
        self.assertEqual(self.run_action("restore"), 4)
        self.assertEqual(self.second.read_bytes(), b"old")
        self.assertEqual(self.run_action("restore"), 0)
        self.first.write_bytes(b"new")
        self.first.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "partial"):
            self.run_action("apply")
        self.assertEqual(self.run_action("resume"), 3)
        self.receipt.unlink()
        self.assertEqual(self.run_action("restore"), 3)
        self.assertFalse(self.first.exists())
        self.assertEqual(self.local.read_bytes(), b"local")

    def test_drift(self) -> None:
        """Local edits, including changes after installation, block all writes."""
        self.local.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "stale project pin"):
            self.run_action("apply")
        self.local.write_bytes(b"local")
        self.second.unlink()
        with self.assertRaisesRegex(ValueError, "out-of-order"):
            self.run_action("resume")
        self.second.write_bytes(b"old")
        self.second.chmod(0o644)
        self.stable.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "unchanged file drift"):
            self.run_action("apply")
        self.assertFalse(self.first.exists())
        self.stable.write_bytes(b"stable")
        self.run_action("apply")
        self.first.write_bytes(b"local fix")
        with self.assertRaisesRegex(ValueError, "local changes"):
            self.run_action("restore")
        self.assertEqual(self.receipt.read_bytes(), b"receipt")

    def test_boundaries(self) -> None:
        """Do not follow links or touch consumer-owned paths."""
        with self.assertRaisesRegex(ValueError, "wrong recipient"):
            self.run_action("apply", "other")
        with self.assertRaisesRegex(ValueError, "unapproved"):
            transfer(self.root, "sample", b"{}", "0" * 64, "apply")
        self.first.symlink_to(self.local)
        with self.assertRaisesRegex(ValueError, "symbolic"):
            self.run_action("apply")
        self.first.unlink()
        self.first.hardlink_to(self.local)
        with self.assertRaisesRegex(ValueError, "unsafe file"):
            self.run_action("apply")
        self.first.unlink()
        for key in (
            "tools/../outside",
            "tools/preflight.py",
            "scripts/install.py",
            "tools/shared-tools.json",
        ):
            self.files[key] = [None, image(b"bad")]
            with self.assertRaises(ValueError):
                self.run_action("apply")
            del self.files[key]
        self.assertEqual(self.local.read_bytes(), b"local")
        self.assertFalse(self.first.exists())
