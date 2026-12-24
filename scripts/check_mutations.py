# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Commit message mutation tests

"""Check that the commit message tests detect specific regressions."""

import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
MUTATIONS = (
    ("unknown type", "match[1] not in TYPES", "match[1] == ''"),
    ("missing scope name", r"[a-z0-9._/-]+", r"[a-z0-9._/-]*"),
    ("blank description", r"\S.*", ".*"),
    ("leading space", "fullmatch(subject)", "fullmatch(subject.lstrip())"),
    ("whole message", "message.readline()", "message.read()"),
    ("unreadable input", "return 2\n    except ValueError", "return 0\n    except ValueError"),
    ("invalid subject", "return 1", "return 0"),
    ("valid subject", "return 0", "return 1"),
)


def run_suite(source: str, tests: str) -> tuple[int, int]:
    """Return the test and assertion failure counts, rejecting execution errors."""
    with TemporaryDirectory() as directory:
        path = Path(directory)
        (path / "check_commit_message.py").write_text(source, encoding="utf-8")
        (path / "test_commit_message.py").write_text(tests, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-W", "error", "-m", "unittest", "discover",
             "-s", ".", "-p", "test_commit_message.py"],
            cwd=path, capture_output=True, text=True, timeout=60, check=False,
        )
    count = re.search(r"^Ran ([1-9][0-9]*) tests? in ", result.stderr, re.MULTILINE)
    failures = len(re.findall(r"^FAIL: ", result.stderr, re.MULTILINE))
    if not count or result.returncode != int(bool(failures)) or "ERROR:" in result.stderr:
        raise RuntimeError(f"Invalid test run:\n{result.stderr}")
    return int(count[1]), failures


def main() -> int:
    """Run each mutation independently against the same passing test suite."""
    source = (ROOT / "check_commit_message.py").read_text(encoding="utf-8")
    tests = (ROOT / "test_commit_message.py").read_text(encoding="utf-8")
    count, failures = run_suite(source, tests)
    if failures:
        raise RuntimeError("The original test suite must pass before mutation testing")
    for name, old, new in MUTATIONS:
        if source.count(old) != 1:
            raise RuntimeError(f"Expected one mutation site for {name}")
        attempted, failures = run_suite(source.replace(old, new), tests)
        if attempted != count or failures == 0:
            raise RuntimeError(f"Tests failed to detect mutation: {name}")
        print(f"Detected {name} ({failures} assertion failures)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
