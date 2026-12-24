# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Local preflight

"""Run the repository's locked local checks and build its documentation."""

import argparse
import os
import shutil
import sys
import tomllib
from pathlib import Path


def main() -> int:
    """Validate the local task graph before handing control to Pixi."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="use the populated Pixi cache")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    pixi = shutil.which("pixi")
    if not pixi:
        print("Install Pixi and put it on PATH.", file=sys.stderr)
        return 127
    executable = os.path.abspath(pixi)
    try:
        with (root / "pixi.toml").open("rb") as stream:
            tasks = tomllib.load(stream)["tasks"]
        if not (root / "pixi.lock").is_file():
            raise ValueError("missing pixi.lock")
        gates = ["test-preflight", "check", "docs"]
        if tasks["preflight"] != {"depends-on": gates} or not all(tasks.get(g) for g in gates):
            raise ValueError("expected test-preflight, check and docs tasks")
        os.chdir(root)
        command = [executable, "run", "--locked"]
        if args.offline:
            command.append("--offline")
        os.execv(executable, [*command, "preflight"])
    except (OSError, KeyError, TypeError, ValueError) as error:
        print(f"Cannot run preflight: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
