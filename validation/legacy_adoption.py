# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Compatibility checks with the original release source
"""Exercise the six original releases from an explicit local Git source."""

from __future__ import annotations

import argparse
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from adopt import FACTS, PINS, adopt, verify
from validation import RELEASES

CURRENT = "0.3.1"
Image = dict[Path, tuple[bytes, int, int]]


def consumer(folder: str) -> Path:
    """Create a receiver with independently owned repository metadata."""
    root = Path(folder)
    (root / "tools").mkdir()
    (root / "tests").mkdir()
    (root / FACTS).write_text('[repository]\nname = "EXAMPLE"\n', encoding="utf-8")
    return root


def snapshot(root: Path) -> Image:
    """Record file contents, modes and write times relative to the receiver."""
    return {
        p.relative_to(root): (p.read_bytes(), p.stat().st_mode, p.stat().st_mtime_ns)
        for p in root.rglob("*")
        if p.is_file()
    }


class ArchivedAdoption(unittest.TestCase):
    """Compare direct and sequential installations from one original Git source."""

    def __init__(self, source: Path) -> None:
        """Keep the archive explicit for both the test runner and the CLI."""
        super().__init__("runTest")
        self.source = source

    def check(self, root: Path, release: str, count: int) -> Image:
        """Require a read-only verification against the original release pin."""
        installed = snapshot(root)
        self.assertEqual(verify(root, release, PINS[release][0]), count, release)
        self.assertEqual(snapshot(root), installed, f"Verification changed {release}")
        return installed

    def repeat(self, root: Path, release: str, count: int) -> None:
        """Repeat a pinned installation and check refusal after each upgrade."""
        revision = PINS[release][0]
        adopt(root, release, revision, self.source)
        before = self.check(root, release, count)
        adopt(root, release, revision, self.source)
        self.assertEqual(snapshot(root), before, f"Reinstallation changed {release}")
        if release == "0.2.1":
            self.assertIn(
                b"def check_release_workflow(",
                (root / "tools/workflow_rules.py").read_bytes(),
            )
        earliest = RELEASES[0][0]
        if release != earliest:
            with self.assertRaisesRegex(ValueError, "^refusing a downgrade$"):
                adopt(root, earliest, PINS[earliest][0], self.source)
            self.assertEqual(snapshot(root), before, f"Downgrade changed {release}")

    def upgrade(self, root: Path) -> dict[Path, bytes]:
        """Install the current pin and return its complete verified contents."""
        adopt(root, CURRENT, PINS[CURRENT][0])
        return {key: entry[0] for key, entry in self.check(root, CURRENT, 10).items()}

    def runTest(self) -> None:
        """Compare each upgrade with a clean installation and report the exact pin."""
        with TemporaryDirectory() as folder:
            reference = self.upgrade(consumer(folder))
        with TemporaryDirectory() as folder:
            chain = consumer(folder)
            for release, count in RELEASES:
                self.repeat(chain, release, count)
                with TemporaryDirectory() as separate:
                    direct = consumer(separate)
                    adopt(direct, release, PINS[release][0], self.source)
                    self.check(direct, release, count)
                    self.assertEqual(self.upgrade(direct), reference, release)
                print(f"{release} {PINS[release][0]} {count} verified")
            self.assertEqual(self.upgrade(chain), reference, "sequential upgrade")
            print(f"{CURRENT} {PINS[CURRENT][0]} 10 verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        required=True,
        help="local Git repository containing all six 0.2 release commits",
    )
    trial = ArchivedAdoption(parser.parse_args().source.resolve(strict=True))
    outcome = unittest.TextTestRunner().run(trial)
    raise SystemExit(int(not outcome.wasSuccessful()))
