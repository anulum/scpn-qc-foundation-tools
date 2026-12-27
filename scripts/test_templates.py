# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Exercise the public template inventory on complete and damaged source trees
"""Exercise the signed map using the producer's real files."""

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from check_templates import INVENTORY, LOCAL, canonical_map

SOURCE = Path(__file__).resolve().parents[1]


class Templates(unittest.TestCase):
    """Check that only reviewed shared files enter the exported map."""

    def setUp(self) -> None:
        """Copy real producer inputs without the checkout or its environments."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ("tools", "tests"):
            shutil.copytree(
                SOURCE / name,
                self.root / name,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        self.inventory = self.root / INVENTORY
        shutil.copyfile(SOURCE / INVENTORY, self.inventory)
        self.tool = self.root / "tools/workflow_rules.py"

    def test_consumer_boundary(self) -> None:
        """The consumer's entry point and facts have no influence on the signed map."""
        original = canonical_map(SOURCE)
        self.assertEqual(canonical_map(self.root), original)
        (self.root / LOCAL).write_text('"""Consumer preflight."""\n')
        (self.root / "tools/foundation.toml").write_text(
            '[repository]\nname = "LOCAL"\n'
        )
        (self.root / "tools/__pycache__").mkdir()
        data = canonical_map(self.root)
        self.assertEqual(data, original)
        files = json.loads(data)
        self.assertEqual(len(files), 10)
        self.assertNotIn(LOCAL, files)
        self.assertNotIn("tools/foundation.toml", files)
        for member, digest in files.items():
            self.assertEqual(
                hashlib.sha256((SOURCE / member).read_bytes()).hexdigest(), digest
            )
        self.assertEqual(
            data, json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
        )

    def test_foreign_table(self) -> None:
        """An extra table invalidates an otherwise complete inventory."""
        self.assertEqual(len(json.loads(canonical_map(self.root))), 10)
        with self.inventory.open("a") as stream:
            stream.write("\n[other]\n")
        with self.assertRaisesRegex(ValueError, "invalid template inventory"):
            canonical_map(self.root)

    def test_local_file_claim(self) -> None:
        """A matching digest cannot transfer ownership of the local preflight."""
        digest = hashlib.sha256((self.root / LOCAL).read_bytes()).hexdigest()
        with self.inventory.open("a") as stream:
            stream.write(f'"{LOCAL}" = "{digest}"\n')
        with self.assertRaisesRegex(ValueError, "membership"):
            canonical_map(self.root)

    def test_membership(self) -> None:
        """Reject extra and missing template files independently."""
        extra = self.root / "tests/extra.py"
        extra.write_bytes(self.tool.read_bytes())
        with self.assertRaisesRegex(ValueError, "membership"):
            canonical_map(self.root)
        extra.unlink()
        self.tool.unlink()
        with self.assertRaisesRegex(ValueError, "membership"):
            canonical_map(self.root)

    def test_contents(self) -> None:
        """Check the template body as well as the replaceable header."""
        data = self.tool.read_bytes()
        for replacement, reason in (
            (data + b"# edit\n", "digest"),
            (data.replace(b"{REPOSITORY_NAME}", b"EXAMPLE"), "header"),
            (b"short", "header"),
        ):
            with self.subTest(reason=reason):
                self.tool.write_bytes(replacement)
                with self.assertRaisesRegex(ValueError, reason):
                    canonical_map(self.root)
                self.assertEqual(self.tool.read_bytes(), replacement)

    def test_inventory(self) -> None:
        """Reject missing tables, ambiguous types and duplicate definitions."""
        for body in ("", "files = []", "[files]\n[other]", "[files]\n[files]"):
            with self.subTest(body=body):
                self.inventory.write_text(body)
                with self.assertRaises(ValueError):
                    canonical_map(self.root)
        self.inventory.unlink()
        self.inventory.symlink_to(SOURCE / INVENTORY)
        with self.assertRaisesRegex(ValueError, "regular file"):
            canonical_map(self.root)

    def test_layout(self) -> None:
        """Keep the map flat and refuse links, even to the original source files."""
        alias = self.root / "alias"
        alias.symlink_to(self.root)
        with self.assertRaisesRegex(ValueError, "real checkout"):
            canonical_map(alias)
        folder = self.root / "tests"
        invalid = folder / "unmanaged-file.py"
        invalid.touch()
        with self.assertRaisesRegex(ValueError, "template name"):
            canonical_map(self.root)
        invalid.unlink()
        nested = folder / "nested"
        nested.mkdir()
        with self.assertRaisesRegex(ValueError, "directory or link"):
            canonical_map(self.root)
        shutil.rmtree(folder)
        with self.assertRaisesRegex(ValueError, "real tests directory"):
            canonical_map(self.root)
        folder.mkdir()
        with self.assertRaisesRegex(ValueError, "no templates"):
            canonical_map(self.root)
        (folder / "test.py").symlink_to(self.tool)
        with self.assertRaisesRegex(ValueError, "directory or link"):
            canonical_map(self.root)
