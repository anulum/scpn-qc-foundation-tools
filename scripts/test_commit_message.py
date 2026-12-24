# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Commit subject tests

"""Check accepted subjects and failures at the message-file boundary."""

import io
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

from check_commit_message import main


class CommitMessageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.path = Path(self.enterContext(TemporaryDirectory())) / "commit message"
        self.enterContext(redirect_stderr(io.StringIO()))

    def verify(self, data: bytes, expected: int) -> None:
        self.path.write_bytes(data)
        self.assertEqual(main([str(self.path)]), expected)
        self.assertEqual(self.path.read_bytes(), data)

    def test_supported_types(self) -> None:
        for kind in "build chore ci docs feat fix perf refactor revert security style test".split():
            with self.subTest(kind=kind):
                self.verify(f"{kind}: update the guide".encode(), 0)

    def test_scope_breaking_change_and_trailers(self) -> None:
        self.verify("feat(api/v2)!: zmeň názov\r\n\r\nDetails\r\n\r\nSeat: abc\r\n".encode(), 0)
        self.verify(b"fix!: reject unsigned data\n\nBREAKING CHANGE: require a signature", 0)

    def test_first_line_cannot_be_replaced_by_body(self) -> None:
        self.verify(b"\nfix: valid second line", 1)
        self.verify(b"plain text\n\nfeat: valid body", 1)

    def test_malformed_subjects(self) -> None:
        for text in ("", "unknown: text", "FIX: text", "feat(): text", "fix(no spaces): text",
                     "docs:text", "ci: ", "ci:   ", "fix!!: text", " chore: text"):
            with self.subTest(text=text):
                self.verify(text.encode(), 1)

    def test_invalid_input(self) -> None:
        self.assertEqual(main([]), 2)
        self.assertEqual(main(["one", "two"]), 2)
        self.assertEqual(main([str(self.path)]), 2)
        self.verify(b"fix: \xff", 2)
