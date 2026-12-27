# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Verify and export the producer's shared file inventory
"""Check the signed tree's file map without installing or importing its templates."""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

INVENTORY = "shared-files.toml"
LOCAL = "tools/preflight.py"
MEMBER = re.compile(r"(?:tests|tools)/[a-z0-9_]+\.py")


def _read(path: Path) -> bytes:
    """Read an ordinary file within a checked directory."""
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected a regular file at {path.name}")
    return path.read_bytes()


def _paths(root: Path, folder: str) -> list[str]:
    """Find the complete, flat set of templates under one producer directory."""
    base = root / folder
    if base.is_symlink() or not base.is_dir():
        raise ValueError(f"expected a real {folder} directory")
    paths = []
    for path in sorted(base.iterdir()):
        name = f"{folder}/{path.name}"
        if path.is_symlink() or (path.is_dir() and path.name != "__pycache__"):
            raise ValueError(f"unexpected directory or link at {name}")
        if path.suffix == ".py" and name != LOCAL:
            if not MEMBER.fullmatch(name):
                raise ValueError(f"unexpected template name {name}")
            paths.append(name)
    if not paths:
        raise ValueError(f"no templates in {folder}")
    return paths


def canonical_map(root: Path) -> bytes:
    """Export the verified file map in the installer's canonical JSON format.

    Parameters
    ----------
    root : Path
        Trusted producer checkout containing shared-files.toml.

    Returns
    -------
    bytes
        Sorted compact JSON mapping template paths to SHA-256 digests.

    Raises
    ------
    ValueError
        The inventory, template set, header or file contents differ.
    """
    if root.is_symlink():
        raise ValueError("expected a real checkout")
    document = tomllib.loads(_read(root / INVENTORY).decode("utf-8"))
    files = document.get("files")
    if set(document) != {"files"} or not isinstance(files, dict):
        raise ValueError("invalid template inventory")
    names = _paths(root, "tools") + _paths(root, "tests")
    if set(files) != set(names):
        raise ValueError("template membership differs from the inventory")
    for name in names:
        data = _read(root / name)
        header = data.split(b"\n", 7)
        if len(header) < 7 or not header[6].startswith(
            "# {REPOSITORY_NAME} — ".encode()
        ):
            raise ValueError(f"invalid template header in {name}")
        if hashlib.sha256(data).hexdigest() != files[name]:
            raise ValueError(f"template digest differs for {name}")
    return json.dumps(files, sort_keys=True, separators=(",", ":")).encode()


def main(root: Path) -> int:
    """Write a verified map or diagnose the refusal on standard error.

    Parameters
    ----------
    root : Path
        Producer checkout to inspect.

    Returns
    -------
    int
        Zero for a verified map or two for an unreadable or inconsistent tree.
    """
    try:
        sys.stdout.buffer.write(canonical_map(root))
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(__file__).resolve().parents[1]))
