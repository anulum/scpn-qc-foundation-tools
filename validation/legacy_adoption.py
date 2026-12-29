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
from pathlib import Path
from tempfile import TemporaryDirectory

from adopt import FACTS, PINS, adopt, verify

RELEASES = (
    ("0.2.0", 9),
    ("0.2.1", 9),
    ("0.2.2", 10),
    ("0.2.3", 10),
    ("0.2.4", 10),
    ("0.2.5", 10),
)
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


def check(root: Path, release: str, count: int) -> Image:
    """Require a read-only verification against the original release pin."""
    installed = snapshot(root)
    if verify(root, release, PINS[release][0]) != count or snapshot(root) != installed:
        raise AssertionError(
            f"Verification failed or changed the receiver for {release}"
        )
    return installed


def repeat(root: Path, source: Path, release: str, count: int) -> None:
    """Reinstall a pinned release and refuse the earliest version after each upgrade."""
    revision = PINS[release][0]
    adopt(root, release, revision, source)
    before = check(root, release, count)
    adopt(root, release, revision, source)
    if snapshot(root) != before:
        raise AssertionError(f"Installing {release} twice changed the receiver")
    if (
        release == "0.2.1"
        and b"def check_release_workflow("
        not in (root / "tools/workflow_rules.py").read_bytes()
    ):
        raise AssertionError("The 0.2.1 workflow check is missing")
    earliest = RELEASES[0][0]
    if release != earliest:
        try:
            adopt(root, earliest, PINS[earliest][0], source)
        except ValueError as error:
            if str(error) != "refusing a downgrade":
                raise
        else:
            raise AssertionError(f"Accepted a downgrade from {release}")
        if snapshot(root) != before:
            raise AssertionError(f"A downgrade attempt changed {release}")


def upgrade(root: Path) -> dict[Path, bytes]:
    """Install the current pin and return its complete verified contents."""
    adopt(root, CURRENT, PINS[CURRENT][0])
    return {key: entry[0] for key, entry in check(root, CURRENT, 10).items()}


def replay(source: Path) -> None:
    """Compare direct and sequential upgrades with a clean installation."""
    with TemporaryDirectory() as folder:
        reference = upgrade(consumer(folder))
    with TemporaryDirectory() as folder:
        chain = consumer(folder)
        for release, count in RELEASES:
            repeat(chain, source, release, count)
            with TemporaryDirectory() as separate:
                direct = consumer(separate)
                adopt(direct, release, PINS[release][0], source)
                check(direct, release, count)
                if upgrade(direct) != reference:
                    raise AssertionError(f"The upgrade from {release} differs")
            print(f"{release} {PINS[release][0]} {count} verified")
        if upgrade(chain) != reference:
            raise AssertionError("The sequential upgrade differs")
        print(f"{CURRENT} {PINS[CURRENT][0]} 10 verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        required=True,
        help="local Git repository containing all six 0.2 release commits",
    )
    replay(parser.parse_args().source.resolve(strict=True))
