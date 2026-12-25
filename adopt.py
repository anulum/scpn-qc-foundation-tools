# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Quantum Computing Systems — adopt a release of the shared foundation tools in one repository
"""Write one release of the shared foundation tools into a repository checkout.

Usage: python3 -I adopt.py CHECKOUT --release VERSION --revision COMMIT

Prepare tools/foundation.toml in the checkout before installation. The consumer
owns its facts and preflight. Only files from a recognised Git snapshot are
installed. Run the consumer's own pin tool and checks afterwards.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import tarfile
import tomllib
from pathlib import Path
from typing import BinaryIO, cast

SOURCE = Path(__file__).resolve().parent
PINS = {
    "0.2.0": (
        "a563e2fbf2a88bb5b8f38080167e93f30673ad8c",
        "a79892f29e1f45f28c4225230df746de49050cc3a3899da61ccf45021e99faac",
    ),
    "0.2.1": (
        "84443ab306fbc33545dc62491f43647b878714f6",
        "b55a7ad1d35d26ccfc20d14a6b5c5a61b2e00bb91ef89e04ce4873dba14f9a05",
    ),
    "0.2.2": (
        "9f516e7967cff47fed0e4dc8f6832a269e72f52b",
        "a9e3d19944f21fb48048eea2abdc20bdcc6f32667e6aeb64b96d6d4bcdd89a48",
    ),
}
ORIGIN = "anulum/scpn-qc-foundation-tools"
MANIFEST = "tools/shared-tools.json"
FACTS = "tools/foundation.toml"
EXTRA = "tests/test_release_rules.py"


def _digest(files: dict[str, str]) -> str:
    """Bind names and template digests independently of JSON layout.

    Parameters
    ----------
    files : dict[str, str]
        Template paths mapped to their SHA-256 digests.

    Returns
    -------
    str
        SHA-256 digest of the canonical inventory.
    """
    data = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def _templates(source: Path, release: str, revision: str) -> dict[str, bytes]:
    """Read the pinned Git tree without executing its installer.

    Parameters
    ----------
    source : Path
        Local Git repository containing the release.
    release : str
        Version listed in the pin table.
    revision : str
        Full commit identifier paired with the version.

    Returns
    -------
    dict[str, bytes]
        Python files under tools and tests, keyed by relative path.

    Raises
    ------
    ValueError
        The release and revision do not form a known pair.
    """
    if release not in PINS or PINS[release][0] != revision:
        raise ValueError("unknown release or incorrect source revision")
    data = subprocess.check_output(
        [
            "git",
            "-C",
            str(source),
            "archive",
            "--format=tar",
            revision,
            "tools",
            "tests",
        ],
        timeout=60,
    )
    files: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        for item in archive:
            if item.isfile() and item.name.endswith(".py"):
                with cast(BinaryIO, archive.extractfile(item)) as stream:
                    files[item.name] = stream.read()
    return files


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject a manifest with competing values for one key.

    Parameters
    ----------
    pairs : list[tuple[str, object]]
        Key and value pairs from one JSON object.

    Returns
    -------
    dict[str, object]
        The decoded object.

    Raises
    ------
    ValueError
        A key occurs more than once.
    """
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate manifest key")
    return result


def _installed(root: Path, name: str, release: str) -> set[str]:
    """Verify the previous inventory and rendered files before any replacement.

    Parameters
    ----------
    root : Path
        Consumer checkout containing the manifest.
    name : str
        Repository name used in file headers.
    release : str
        Requested version to compare with the installed version.

    Returns
    -------
    set[str]
        Relative paths managed by the installed release.

    Raises
    ------
    ValueError
        The manifest or files differ from the pins, or the request is a downgrade.
    """
    doc = json.loads((root / MANIFEST).read_bytes(), object_pairs_hook=_unique)
    if not isinstance(doc, dict) or set(doc) != {"source", "release", "files"}:
        raise ValueError("invalid release manifest")
    current = doc["release"]
    if doc["source"] != ORIGIN or not isinstance(current, str) or current not in PINS:
        raise ValueError("unknown installed source or version")
    if tuple(PINS).index(current) > tuple(PINS).index(release):
        raise ValueError("refusing a downgrade")
    files = doc["files"]
    if not isinstance(files, dict) or _digest(files) != PINS[current][1]:
        raise ValueError("unrecognised installed inventory")
    for key, expected in files.items():
        path = root / key
        lines = path.read_bytes().split(b"\n")
        prefix = f"# {name} — ".encode()
        if len(lines) < 7 or not lines[6].startswith(prefix):
            raise ValueError("unexpected header in " + key)
        lines[6] = "# {REPOSITORY_NAME} — ".encode() + lines[6][len(prefix) :]
        if hashlib.sha256(b"\n".join(lines)).hexdigest() != expected:
            raise ValueError("local changes in " + key)
    return set(files)


def _guard(root: Path, keys: set[str]) -> None:
    """Require real directories and ordinary, unshared destination files.

    Parameters
    ----------
    root : Path
        Consumer checkout.
    keys : set[str]
        Relative paths to check before writing.

    Raises
    ------
    ValueError
        A destination uses a link, a missing directory or an unexpected file type.
    """
    for folder in (root / "tools", root / "tests"):
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("unsafe target directory")
    for key in keys:
        path = root / key
        if path.is_symlink() or (
            path.exists() and (not path.is_file() or path.stat().st_nlink != 1)
        ):
            raise ValueError("unsafe target " + key)


def adopt(root: Path, release: str, revision: str, source: Path = SOURCE) -> list[str]:
    """Apply a verified snapshot and leave consumer-owned files intact.

    Parameters
    ----------
    root : Path
        Consumer checkout with tools/foundation.toml and a tests directory.
    release : str
        Version to install.
    revision : str
        Full commit identifier pinned to the requested version.
    source : Path
        Local Git repository containing the release. Defaults to the script directory.

    Returns
    -------
    list[str]
        Planned paths including the manifest and any unchanged files.

    Raises
    ------
    ValueError
        A pin, repository name, destination or installed file fails verification.

    Notes
    -----
    Git and file errors propagate to the caller. Writes are sequential.
    An interrupted write can leave the checkout partially updated.
    """
    if root.is_symlink():
        raise ValueError("root link")
    templates = _templates(source, release, revision)
    files = {key: hashlib.sha256(data).hexdigest() for key, data in templates.items()}
    if _digest(files) != PINS[release][1]:
        raise ValueError("source inventory differs from pin")
    _guard(root, set(files) | {MANIFEST, FACTS, EXTRA})
    facts = tomllib.loads((root / FACTS).read_text(encoding="utf-8"))
    repository = facts.get("repository")
    name = repository.get("name") if isinstance(repository, dict) else None
    if not isinstance(name, str) or not re.fullmatch(
        r"[A-Z][A-Z0-9]*(-[A-Z0-9]+)*", name
    ):
        raise ValueError("invalid repository name")
    existing = _installed(root, name, release) if (root / MANIFEST).exists() else set()
    for key in (set(files) | {EXTRA}) - existing:
        if (root / key).exists():
            raise ValueError("unmanaged destination " + key)
    planned = {
        key: data.replace(b"{REPOSITORY_NAME}", name.encode(), 1)
        for key, data in templates.items()
    }
    manifest = {"release": release, "source": ORIGIN, "files": files}
    planned[MANIFEST] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    for key, content in planned.items():
        path = root / key
        if not path.exists() or path.read_bytes() != content:
            path.write_bytes(content)
    return list(planned)


def main() -> None:
    """Require both the destination release and its full source commit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument(
        "--source", type=Path, default=SOURCE, required=bool(__package__)
    )
    parser.add_argument("--release", required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    try:
        written = adopt(
            args.checkout.absolute(), args.release, args.revision, args.source
        )
    except (
        ValueError,
        OSError,
        subprocess.SubprocessError,
        tarfile.TarError,
        KeyError,
    ) as error:
        parser.error(str(error))
    for line in written:
        print(line)


if __name__ == "__main__":
    main()
