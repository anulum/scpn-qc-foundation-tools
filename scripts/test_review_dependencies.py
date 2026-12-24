# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Dependency review tests

"""Exercise the dependency review against real Git trees in a disposable repository."""

import io
import re
import subprocess
import tempfile
import unittest
from contextlib import chdir, redirect_stdout
from pathlib import Path

from review_dependencies import review

ROOT = Path(__file__).resolve().parents[1]


class DependencyReview(unittest.TestCase):
    def setUp(self) -> None:
        self.lock = (ROOT / "pixi.lock").read_text()
        self.workflow = (ROOT / ".github/workflows/dependency-review.yml").read_text()
        self.enterContext(chdir(self.enterContext(tempfile.TemporaryDirectory())))
        subprocess.run(["git", "init", "-q"], check=True)
        self.path = Path(".github/workflows/dependency-review.yml")
        self.path.parent.mkdir(parents=True)
        self.base = self.tree(self.lock, self.workflow)

    def tree(self, lock: str, workflow: str) -> str:
        Path("pixi.lock").write_text(lock)
        self.path.write_text(workflow)
        subprocess.run(["git", "add", "--", "pixi.lock", self.path], check=True)
        return subprocess.check_output(["git", "write-tree"], text=True).strip()

    def test_same_archive_changed_digest(self) -> None:
        changed = re.sub(r"sha256: [a-f0-9]{64}", "sha256: " + "a" * 64, self.lock, count=1)
        with self.assertRaisesRegex(ValueError, "SHA-256 changed"):
            review(self.base, self.tree(changed, self.workflow))

    def test_unknown_source(self) -> None:
        changed = self.lock.replace("conda.anaconda.org", "invalid.example")
        with self.assertRaisesRegex(ValueError, "channel"):
            review(self.base, self.tree(changed, self.workflow))

    def test_reordered_references(self) -> None:
        refs = re.findall(r"^      - conda: .*\n", self.lock, flags=re.M)
        self.assertGreater(len(refs), 1)
        changed = self.lock.replace("".join(refs), "".join(reversed(refs)), 1)
        self.assertNotEqual(changed, self.lock)
        with redirect_stdout(io.StringIO()):
            review(self.base, self.tree(changed, self.workflow))

    def test_repeated_reference_at_same_length(self) -> None:
        refs = re.findall(r"^      - conda: .*\n", self.lock, flags=re.M)
        changed = self.lock.replace(refs[1], refs[0], 1)
        with self.assertRaisesRegex(ValueError, "Package references differ"):
            review(self.base, self.tree(changed, self.workflow))

    def test_extra_reference_with_same_set(self) -> None:
        first = re.findall(r"^      - conda: .*\n", self.lock, flags=re.M)[0]
        changed = self.lock.replace(first, first + first, 1)
        with self.assertRaisesRegex(ValueError, "complete Conda"):
            review(self.base, self.tree(changed, self.workflow))

    def test_repeated_record_url(self) -> None:
        records = re.findall(r"^- conda: .*\n", self.lock, flags=re.M)
        changed = re.sub(r"^" + re.escape(records[1]), records[0], self.lock, count=1, flags=re.M)
        with self.assertRaisesRegex(ValueError, "Duplicate package URL"):
            review(self.base, self.tree(changed, self.workflow))

    def test_missing_record(self) -> None:
        changed = re.sub(r"^      - conda: .*\n", "", self.lock, count=1, flags=re.M)
        with self.assertRaisesRegex(ValueError, "complete Conda"):
            review(self.base, self.tree(changed, self.workflow))

    def test_unpinned_action(self) -> None:
        changed = re.sub(r"@[a-f0-9]{40}", "@main", self.workflow, count=1)
        with self.assertRaisesRegex(ValueError, "Unpinned"):
            review(self.base, self.tree(self.lock, changed))

    def test_pinned_action_update(self) -> None:
        changed = re.sub(r"@[a-f0-9]{40}", "@" + "b" * 40, self.workflow)
        output = io.StringIO()
        with redirect_stdout(output):
            review(self.base, self.tree(self.lock, changed))
        self.assertIn("Removed actions/checkout@", output.getvalue())
        self.assertIn("Added actions/checkout@" + "b" * 40, output.getvalue())
