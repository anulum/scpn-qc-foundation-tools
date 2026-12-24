# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Executable examples

"""Run trusted text examples, rejecting empty or failing documents."""

import argparse
import doctest
from pathlib import Path


def main() -> int:
    """Run each named document independently and report an empty test set."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--doctest", type=Path, required=True, nargs="+", metavar="FILE")
    failed = False
    for path in parser.parse_args().doctest:
        result = doctest.testfile(str(path), module_relative=False, encoding="utf-8")
        if not result.attempted:
            print(f"{path}: no examples found")
            failed = True
        elif result.failed:
            failed = True
        else:
            print(f"{path}: {result.attempted} examples passed")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
