# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Commit subject validation

"""Check the first line of Git's commit message without rewriting it."""

import re
import sys
from pathlib import Path

TYPES = {
    "build", "chore", "ci", "docs", "feat", "fix", "perf", "refactor",
    "revert", "security", "style", "test",
}
SUBJECT = re.compile(r"([a-z]+)(?:\([a-z0-9._/-]+\))?!?: \S.*")


def check_subject(subject: str) -> None:
    """Require a supported type, optional scope and a nonblank description."""
    match = SUBJECT.fullmatch(subject)
    if not match:
        raise ValueError("Expected type(scope): description or type: description")
    if match[1] not in TYPES:
        raise ValueError("Choose a commit type from " + ", ".join(sorted(TYPES)))


def main(args: list[str]) -> int:
    """Return a nonzero status when the message is unreadable or malformed."""
    if len(args) != 1:
        print("Expected one commit message file", file=sys.stderr)
        return 2
    try:
        with Path(args[0]).open(encoding="utf-8") as message:
            check_subject(message.readline().rstrip("\n"))
    except (OSError, UnicodeError):
        print("Cannot read the UTF-8 commit message", file=sys.stderr)
        return 2
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
