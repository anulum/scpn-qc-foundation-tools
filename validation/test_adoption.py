# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Pinned adoption regression tests
"""Exercise adoption with real pinned Git snapshots and temporary receivers."""

import hashlib
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from adopt import FACTS, MANIFEST, PINS, adopt


class Adoption(unittest.TestCase):
    """A refusal must leave the receiver unchanged."""

    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "tools").mkdir()
        (self.root / "tests").mkdir()
        (self.root / FACTS).write_text('[repository]\nname = "EXAMPLE"\n')
        self.manifest = self.root / MANIFEST
        self.tool = self.root / "tools/workflow_rules.py"

    def snapshot(self) -> dict[Path, bytes]:
        """Compare all bytes, including consumer-owned paths."""
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def install(self, release: str = "0.2.0") -> None:
        """Install the requested snapshot from the producer history."""
        adopt(self.root, release, PINS[release][0])

    def refuse(self, reason: str) -> None:
        """Check both the failure and absence of writes."""
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, reason):
            self.install()
        self.assertEqual(self.snapshot(), before)

    def test_upgrade_repeat_and_downgrade(self) -> None:
        """A newer release must remain intact on rollback attempts."""
        self.install()
        self.install("0.2.1")
        self.assertIn(b"def check_release_workflow(", self.tool.read_bytes())
        before = self.snapshot()
        self.install("0.2.1")
        self.assertEqual(self.snapshot(), before)
        self.refuse("downgrade")

    def test_archive_omission(self) -> None:
        """Reject an incomplete archive even when Git resolves the pinned commit."""
        with TemporaryDirectory() as tmp:
            source = Path(tmp)
            revision = PINS["0.2.0"][0]
            git = shutil.which("git")
            if git is None:
                self.fail("Git is required for the source archive")
            subprocess.run([git, "init", "-q", "--bare", tmp], check=True, timeout=60)
            subprocess.run(
                [git, "fetch", "-q", "--no-tags", str(Path.cwd()), revision],
                cwd=source,
                timeout=60,
                check=True,
            )
            (source / "info").mkdir(exist_ok=True)
            (source / "info/attributes").write_text("tools/workflow_rules.py export-ignore\n")
            before = self.snapshot()
            with self.assertRaisesRegex(ValueError, "source inventory differs"):
                adopt(self.root, "0.2.0", revision, source)
            self.assertEqual(self.snapshot(), before)

    def test_cli_written_paths(self) -> None:
        """The command reports exactly the pinned members and their receipt."""
        result = subprocess.run(
            [
                sys.executable, "-IB", "adopt.py", str(self.root),
                "--release", "0.2.0", "--revision", PINS["0.2.0"][0],
            ],
            check=True, capture_output=True, text=True, timeout=60,
        )
        files = json.loads(self.manifest.read_bytes())["files"]
        self.assertEqual(len(files), 9)
        self.assertCountEqual(result.stdout.splitlines(), [*files, MANIFEST])
        self.assertTrue(all((self.root / key).is_file() for key in files))

    def test_linked_root(self) -> None:
        """Refuse a linked checkout before the first write, via both public entry points."""
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        before = self.snapshot()
        revision = PINS["0.2.0"][0]
        with self.subTest(entry="api"), self.assertRaisesRegex(ValueError, "root link"):
            adopt(alias, "0.2.0", revision)
        command = [
            sys.executable, "-IB", "adopt.py", str(alias),
            "--release", "0.2.0", "--revision", revision,
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 2)
        self.assertIn("root link", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_wrong_revision(self) -> None:
        """A different commit cannot stand in for the selected version."""
        before = self.snapshot()
        for version in ("0.2.0", "unknown"):
            with self.assertRaisesRegex(ValueError, "source revision"):
                adopt(self.root, version, PINS["0.2.1"][0])
        self.assertEqual(self.snapshot(), before)

    def test_provenance(self) -> None:
        """Reject self-consistent local edits as well as incomplete inventories."""
        self.install()
        original = self.manifest.read_bytes()
        for field, value in (
            ("source", "other"),
            ("release", "0.2.1"),
            ("release", "unknown"),
        ):
            doc = json.loads(original)
            doc[field] = value
            self.manifest.write_text(json.dumps(doc))
            self.refuse("source|downgrade")
        doc = json.loads(original)
        del doc["files"]["tools/workflow_rules.py"]
        self.manifest.write_text(json.dumps(doc))
        self.refuse("inventory")
        self.manifest.write_bytes(original)
        with self.tool.open("ab") as file:
            file.write(b"# local change\n")
        self.refuse("local changes")
        doc = json.loads(original)
        doc["files"]["tools/workflow_rules.py"] = hashlib.sha256(
            self.tool.read_bytes().replace(b"EXAMPLE", b"{REPOSITORY_NAME}", 1)
        ).hexdigest()
        self.manifest.write_text(json.dumps(doc))
        self.refuse("inventory")

    def test_ownership(self) -> None:
        """Refuse unknown files and links without removing them."""
        self.tool.write_bytes(b"local")
        self.refuse("unmanaged")
        self.tool.unlink()
        self.tool.symlink_to(self.root / FACTS)
        self.refuse("unsafe target")
        self.assertTrue(self.tool.is_symlink())
        self.tool.unlink()
        (self.root / "tests/test_release_rules.py").write_bytes(b"local")
        self.refuse("unmanaged")

    def test_malformed_inputs(self) -> None:
        """Reject duplicate fields, bad headers and ambiguous repository names."""
        facts = self.root / FACTS
        original = facts.read_bytes()
        facts.write_text('[repository]\nname = "../other"\n')
        self.refuse("invalid repository")
        facts.write_bytes(original)
        self.install()
        self.tool.write_bytes(b"short")
        self.refuse("unexpected header")
        self.manifest.write_text("{}")
        self.refuse("invalid release manifest")
        self.manifest.write_text('{"release":1,"release":2}')
        self.refuse("duplicate manifest")
        self.manifest.unlink()
        self.tool.unlink()
        (self.root / "tools").rename(self.root / "other")
        (self.root / "tools").symlink_to(self.root / "other")
        self.refuse("unsafe target directory")
