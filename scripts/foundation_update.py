# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2027 Miroslav Šotek. All rights reserved.
# © Code 2020–2027 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Offline application and recovery
"""Apply or restore an independently approved FABRICA packet in a quiet checkout."""

from __future__ import annotations

import argparse
import base64
import fcntl
import hashlib
import json
import os
import re
import stat
import tempfile
import tomllib
from pathlib import Path
from typing import Any

GROUP = "SCPN-QC"
FACTS = "tools/foundation.toml"
RECEIPT = "tools/foundation-release.json"
State = tuple[bytes, int] | None
Entry = tuple[Path, State, State]


def _require(ok: object, reason: str) -> None:
    """Stop before substituting an unexpected state."""
    if not ok:
        raise ValueError(reason)


def _path(root: Path, key: str) -> Path:
    """Resolve a portable path without following links."""
    for part in key.split("/"):
        _require(
            re.fullmatch(r"[A-Za-z0-9_.-]+", part)
            and part.lower() not in {".", "..", ".git"},
            "unsafe member path",
        )
        root = root / part
        _require(not root.is_symlink(), "symbolic link")
    return root


def _read(path: Path) -> State:
    """Capture exact contents and permission bits of one private file."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    _require(
        stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "unsafe file " + str(path)
    )
    return path.read_bytes(), stat.S_IMODE(info.st_mode)


def _state(value: Any) -> State:
    """Decode a packet member without accepting special permission bits."""
    if value is None:
        return None
    data, mode = value
    _require(type(mode) is int and 0 <= mode <= 777, "invalid permissions")
    return base64.b64decode(data, validate=True), int(str(mode), 8)


def _entries(root: Path, raw: bytes, approved: str) -> list[Entry]:
    """Check the external digest and order the receipt after all payloads."""
    _require(hashlib.sha256(raw).hexdigest() == approved, "unapproved packet")
    doc = json.loads(raw)
    _require(doc["schema"] == "fabrica.transfer.v1", "unsupported packet")
    files = doc["files"]
    _require(FACTS in files and RECEIPT in files, "missing control files")
    result = []
    for key in sorted(files, key=lambda k: (k == RECEIPT, k == FACTS, k)):
        _require(
            key.startswith(("foundation/", "tests/", "tools/"))
            and key.lower() not in {"tools/preflight.py", "tools/shared-tools.json"},
            "reserved destination",
        )
        before, after = files[key]
        result.append((_path(root, key), _state(before), _state(after)))
    return result


def _recipient(root: Path, files: list[Entry], project: str) -> None:
    """Bind the checkout to the local group and recheck external dependencies."""
    facts = tomllib.loads((root / FACTS).read_text(encoding="utf-8"))
    repo = facts["repository"]
    _require(repo["group"] == GROUP and repo["id"] == project, "wrong recipient")
    managed = {path for path, _, _ in files}
    for key, pin in facts["pins"].items():
        path = _path(root, key)
        if path not in managed:
            _require(
                hashlib.sha256(path.read_bytes()).hexdigest() == pin,
                "stale project pin",
            )


def _progress(files: list[Entry]) -> tuple[list[Entry], int]:
    """Accept only a prefix of completed replacements and an untouched suffix."""
    changes: list[Entry] = []
    done = 0
    for path, before, after in files:
        current = _read(path)
        if before == after:
            _require(current == before, "unchanged file drift " + str(path))
            continue
        if current == after:
            _require(done == len(changes), "out-of-order changes")
            done += 1
        else:
            _require(current == before, "local changes " + str(path))
        changes.append((path, before, after))
    return changes, done


def _replace(path: Path, expected: State, target: State) -> None:
    """Publish one complete file or remove a verified old member."""
    _require(_read(path) == expected, "concurrent change " + str(path))
    if target is None:
        path.unlink()
        return
    data, mode = target
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(dir=path.parent)
    try:
        try:
            with os.fdopen(descriptor, "wb", closefd=False) as stream:
                stream.write(data)
            os.fchmod(descriptor, mode)
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def transfer(root: Path, project: str, raw: bytes, approved: str, action: str) -> int:
    """Return the number of pending changes or completed replacements."""
    _require(action in {"check", "apply", "resume", "restore"}, "unknown action")
    _require(not root.is_symlink(), "linked checkout")
    lock = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        files = _entries(root, raw, approved)
        changes, done = _progress(files)
        _recipient(root, files, project)
        if action == "check":
            return len(changes) - done
        if action == "restore":
            for path, before, after in reversed(changes[:done]):
                _replace(path, after, before)
            return done
        _require(
            action == "resume" or done in (0, len(changes)),
            "partial update requires resume or restore",
        )
        for path, before, after in changes[done:]:
            _replace(path, before, after)
        return len(changes) - done
    finally:
        os.close(lock)


def main() -> None:
    """Require a separate packet digest and the expected recipient ID."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "apply", "resume", "restore"])
    parser.add_argument("root", type=Path)
    parser.add_argument("project")
    parser.add_argument("packet", type=Path)
    parser.add_argument("sha256")
    args = parser.parse_args()
    try:
        count = transfer(
            args.root, args.project, args.packet.read_bytes(), args.sha256, args.action
        )
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps({"action": args.action, "count": count}))


if __name__ == "__main__":
    main()
