# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Commit message properties

"""Exercise the commit grammar with generated subjects and message bodies."""

import string
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from hypothesis import given, settings
from hypothesis import strategies as st
from typeguard import TypeCheckError

from check_commit_message import check_subject, main

SCOPE = st.text(string.ascii_lowercase + string.digits + "._/-", min_size=1, max_size=48)
TEXT = st.text(st.characters(categories=("L", "N")), min_size=1, max_size=80)


class SubjectProperties(unittest.TestCase):
    """Check independently generated valid subjects and malformed variants."""

    def test_runtime_type_check_is_active(self) -> None:
        self.assertRaises(TypeCheckError, check_subject, 42)

    @given(scope=SCOPE, description=TEXT, marker=st.sampled_from(("", "!")))
    def test_scoped_subject(self, scope: str, description: str, marker: str) -> None:
        check_subject(f"fix({scope}){marker}: {description}")

    @given(scope=SCOPE, description=TEXT)
    def test_spaces_in_scope_are_refused(self, scope: str, description: str) -> None:
        with self.assertRaises(ValueError):
            check_subject(f"docs({scope} extra): {description}")

    @given(space=st.text(" \t", max_size=32))
    def test_empty_description_is_refused(self, space: str) -> None:
        with self.assertRaises(ValueError):
            check_subject(f"feat: {space}")

    @settings(deadline=None)
    @given(body=st.text(max_size=512), newline=st.sampled_from(("\n", "\r\n")))
    def test_body_is_preserved(self, body: str, newline: str) -> None:
        data = f"test: cover message bodies{newline}{newline}{body}".encode()
        with TemporaryDirectory() as directory:
            file = Path(directory) / "commit message"
            file.write_bytes(data)
            self.assertEqual(main([str(file)]), 0)
            self.assertEqual(file.read_bytes(), data)
