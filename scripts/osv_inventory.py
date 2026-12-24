# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Python advisory inventory
"""Export locked Python distributions and verify the complete OSV result."""

import argparse
import json
import re
import sysconfig
from importlib.metadata import distributions
from pathlib import Path


def canonical(name: str) -> str:
    """Normalise Python package names for comparison with PyPI results."""
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?", name):
        raise ValueError("Invalid package name")
    return re.sub(r"[-_.]+", "-", name).lower()


def inventory() -> dict[str, str]:
    """Read installed metadata directly, without loading project or user packages."""
    paths = {sysconfig.get_path(key) for key in ("purelib", "platlib")}
    packages: dict[str, str] = {}
    for dist in distributions(path=sorted(paths)):
        name = canonical(dist.metadata["Name"])
        version = dist.version
        if name in packages or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9.+_-]*", version
        ):
            raise ValueError("Duplicate package or invalid version for " + name)
        packages[name] = version
    if not packages:
        raise ValueError("No Python distributions found")
    return packages


def verify(path: Path, expected: dict[str, str]) -> None:
    """Require a single PyPI result covering every name and version exactly once."""
    (result,) = json.loads(path.read_bytes())["results"]
    observed: dict[str, str] = {}
    for entry in result["packages"]:
        package = entry["package"]
        name = canonical(package["name"])
        if package["ecosystem"] != "PyPI" or name in observed:
            raise ValueError("Unexpected ecosystem or duplicate result for " + name)
        if entry.get("vulnerabilities") or entry.get("groups"):
            raise ValueError("Advisory reported for " + name)
        observed[name] = package["version"]
    if observed != expected:
        raise ValueError("OSV inventory differs from the installed environment")


def main() -> None:
    """Write exact pins or check a scanner report against the current environment."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    packages = inventory()
    if args.verify:
        verify(args.verify, packages)
        print(f"Verified OSV coverage of {len(packages)} Python distributions")
    else:
        for name, version in sorted(packages.items()):
            print(f"{name}=={version}")


if __name__ == "__main__":
    main()
