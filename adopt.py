# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Quantum Computing Systems — adopt a release of the shared foundation tools in one repository
"""Install a pinned release or check an existing installation without writing.

Usage: python3 -I adopt.py CHECKOUT --release VERSION --revision COMMIT
       [--source REPOSITORY | --verify-only]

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
    "0.2.3": (
        "cce529b1df5ce5115bf3aecd6e632c5b9f135b40",
        "41375be3a9aa968781b9e63d8f9ff9a24dc29972d8dc997550d5814801c588cb",
    ),
    "0.2.4": (
        "b451197ee66dc784dd8781be570074ded3619159",
        "9fb0275df6152863d91eb6e463a0328ac50764527182ca39c79ee03cbd389371",
    ),
    "0.2.5": (
        "533c248e3d9f12653a9aed279df77bb92b30135f",
        "eaf5ab4fe9a97f2504cc02817eef8ef024ce2be40d238e975b81eb715e26b8de",
    ),
    "0.3.0": (
        "4ed736b23ae74d15dcb579e2a3b8c5a8e1753e76",
        "3c6b4738d0a564b859cdf8dac70689515b04b9c1156f60a79f21b4d9c18c9129",
    ),
    "0.3.1": (
        "e8bf98bdbbdbbdb2cc0c33c4fe1d8dc47eda4ac4",
        "c799450c1bc2a67adaad0915349d646e719ccbd74d2f6b3cd84bbdc33de5de06",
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


def _check_pin(release: str, revision: str) -> None:
    """Require an exact version and commit pair before accessing a checkout.

    Parameters
    ----------
    release : str
        Version listed in the pin table.
    revision : str
        Full commit identifier paired with the version.

    Raises
    ------
    ValueError
        The release and revision do not form a known pair.
    """
    if release not in PINS or PINS[release][0] != revision:
        raise ValueError("unknown release or incorrect source revision")


def _templates(source: Path, revision: str, release: str) -> dict[str, bytes]:
    """Read the pinned Git tree without executing its installer.

    Parameters
    ----------
    source : Path
        Local Git repository containing the release.
    revision : str
        Full commit identifier checked against the pin table.
    release : str
        Version paired with that revision. The 0.2 series predates the inventory.

    Returns
    -------
    dict[str, bytes]
        Shared Python templates, excluding the local preflight.

    Raises
    ------
    ValueError
        The archive lacks a file listed in the template inventory.
    """
    legacy = release.startswith("0.2.")
    data = subprocess.check_output(
        [
            "git",
            "--no-replace-objects",
            "-C",
            str(source),
            "archive",
            "--format=tar",
            revision,
            "tools",
            "tests",
            *([] if legacy else ["shared-files.toml"]),
        ],
        timeout=60,
    )
    files: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        if legacy:
            members = [
                item for item in archive if item.isfile() and item.name.endswith(".py")
            ]
        else:
            with cast(BinaryIO, archive.extractfile("shared-files.toml")) as stream:
                inventory = tomllib.load(stream)["files"]
            try:
                members = [archive.getmember(name) for name in inventory]
            except KeyError as error:
                raise ValueError("source inventory differs from pin") from error
        for item in members:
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


def _installed(root: Path, name: str) -> tuple[str, set[str]]:
    """Verify the installed inventory and every rendered file.

    Parameters
    ----------
    root : Path
        Consumer checkout containing the manifest.
    name : str
        Repository name used in file headers.

    Returns
    -------
    tuple[str, set[str]]
        Installed release and its managed relative paths.

    Raises
    ------
    ValueError
        The manifest or files differ from the pins.
    """
    doc = json.loads((root / MANIFEST).read_bytes(), object_pairs_hook=_unique)
    if not isinstance(doc, dict) or set(doc) != {"source", "release", "files"}:
        raise ValueError("invalid release manifest")
    current = doc["release"]
    if doc["source"] != ORIGIN or not isinstance(current, str) or current not in PINS:
        raise ValueError("unknown installed source or version")
    files = doc["files"]
    if not isinstance(files, dict) or _digest(files) != PINS[current][1]:
        raise ValueError("unrecognised installed inventory")
    _guard(root, set(files))
    for key, expected in files.items():
        path = root / key
        lines = path.read_bytes().split(b"\n")
        prefix = f"# {name} — ".encode()
        if len(lines) < 7 or not lines[6].startswith(prefix):
            raise ValueError("unexpected header in " + key)
        lines[6] = "# {REPOSITORY_NAME} — ".encode() + lines[6][len(prefix) :]
        if hashlib.sha256(b"\n".join(lines)).hexdigest() != expected:
            raise ValueError("local changes in " + key)
    return current, set(files)


def _guard(root: Path, keys: set[str]) -> None:
    """Require real directories and ordinary, unshared destination files.

    Parameters
    ----------
    root : Path
        Consumer checkout.
    keys : set[str]
        Relative paths to check before reading or writing.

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


def _consumer_name(root: Path) -> str:
    """Read the consumer name used to render each managed header.

    Parameters
    ----------
    root : Path
        Consumer checkout with tools/foundation.toml.

    Returns
    -------
    str
        Checked repository name.

    Raises
    ------
    ValueError
        The checkout uses a link or the name is invalid.
    """
    if root.is_symlink():
        raise ValueError("root link")
    _guard(root, {MANIFEST, FACTS})
    facts = tomllib.loads((root / FACTS).read_text(encoding="utf-8"))
    repository = facts.get("repository")
    name = repository.get("name") if isinstance(repository, dict) else None
    if not isinstance(name, str) or not re.fullmatch(
        r"[A-Z][A-Z0-9]*(-[A-Z0-9]+)*", name
    ):
        raise ValueError("invalid repository name")
    return name


def verify(root: Path, release: str, revision: str) -> int:
    """Check a receipt and its rendered files without Git or writes.

    Parameters
    ----------
    root : Path
        Consumer checkout with an existing receipt.
    release : str
        Expected installed version.
    revision : str
        Full source commit pinned to this version.

    Returns
    -------
    int
        Number of verified files, excluding the receipt.

    Raises
    ------
    ValueError
        The pin, receipt, name or managed files fail verification.

    Notes
    -----
    File read errors propagate to the caller.
    """
    _check_pin(release, revision)
    current, files = _installed(root, _consumer_name(root))
    if current != release:
        raise ValueError("installed release differs from the requested release")
    return len(files)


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
        The candidate was superseded or a pin, repository name, destination
        or installed file fails verification.

    Notes
    -----
    Git and file errors propagate to the caller. Writes are sequential.
    An interrupted write can leave the checkout partially updated.
    """
    _check_pin(release, revision)
    if release == "0.3.0":
        raise ValueError("superseded template candidate 0.3.0")
    name = _consumer_name(root)
    existing: set[str] = set()
    if (root / MANIFEST).exists():
        current, existing = _installed(root, name)
        if tuple(PINS).index(current) > tuple(PINS).index(release):
            raise ValueError("refusing a downgrade")
    templates = _templates(source, revision, release)
    files = {key: hashlib.sha256(data).hexdigest() for key, data in templates.items()}
    if _digest(files) != PINS[release][1]:
        raise ValueError("source inventory differs from pin")
    _guard(root, set(files) | {EXTRA})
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
    mode = parser.add_mutually_exclusive_group(required=bool(__package__))
    mode.add_argument("--source", type=Path, default=SOURCE)
    mode.add_argument(
        "--verify-only",
        action="store_true",
        help="check installed files without Git or writes",
    )
    parser.add_argument("--release", required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    root = args.checkout.absolute()
    try:
        if args.verify_only:
            count = verify(root, args.release, args.revision)
            print(json.dumps({"verified": count}))
            return
        written = adopt(root, args.release, args.revision, args.source)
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
