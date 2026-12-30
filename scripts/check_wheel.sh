#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Installed command and source parity

# Run from the checkout root with the Python under test on PATH.
set -euo pipefail
root=$(git rev-parse --show-toplevel)
cd "$root"
revision=$(git rev-parse HEAD)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

case "$#:${1-}" in
    0:) requirements="requirements-build.txt" ;;
    1:--minimum|2:--minimum) requirements="requirements-minimum.txt" ;;
    *) echo "Usage: $0 [--minimum [WHEEL_DIR]]" >&2; exit 2 ;;
esac
python -Im venv "$work/build"
build="$work/build/bin"
"$build/python" -Im pip install --disable-pip-version-check --only-binary=:all: \
    --require-hashes -r "$requirements"
"$build/python" -Im pip check
"$build/validate-pyproject" pyproject.toml
"$build/python" -IB - <<'PY'
import tomllib
from packaging.requirements import Requirement
from pathlib import Path

project = tomllib.loads(Path("pyproject.toml").read_text())
lock = tomllib.loads(Path("pylock.build.toml").read_text())
groups = project["dependency-groups"]
if project["build-system"]["requires"] != groups["build"]:
    raise SystemExit("Build requirements differ from the build group")
if project["project"]["requires-python"] != lock["requires-python"]:
    raise SystemExit("Python requirements differ")
locked = {p["name"]: p["version"] for p in lock["packages"]}
for group in ("build", "assurance"):
    if not groups[group]:
        raise SystemExit(f"Empty dependency group {group}")
    for spec in groups[group]:
        dep = Requirement(spec)
        if dep.name not in locked or not dep.specifier.contains(locked[dep.name]):
            raise SystemExit(f"Build lock does not satisfy {spec}")
lines = [
    line for line in Path("requirements-build.txt").read_text().splitlines()
    if line and not line.startswith("#")
]
pins = []
for package in lock["packages"]:
    wheel, = package["wheels"]
    pins.append(
        f"{package['name']}=={package['version']} --hash=sha256:{wheel['hashes']['sha256']}"
    )
if not pins or sorted(pins) != sorted(lines):
    raise SystemExit("Build profiles differ")
PY
"$build/python" -IB -m hatchling build -d "$work/dist"
python -Im venv "$work/runtime"
bin="$work/runtime/bin"
"$bin/python" -Im pip install --no-index --no-deps "$work"/dist/*.whl
"$bin/python" -Im pip check

cli="$bin/scpn-qc-foundation-tools"
cd "$work"
"$cli" --help >help
grep -q -- '--source' help
grep -q -- '--verify-only' help
"$bin/python" -IB -W error - "$root" <<'PY'
import sys
from importlib.util import find_spec
from pathlib import Path

from scpn_qc_foundation_tools import __main__ as installer

file = Path(installer.__file__)
if not file.is_relative_to(sys.prefix) or find_spec("adopt") is not None:
    raise SystemExit("Unexpected import path")
if file.read_bytes() != (Path(sys.argv[1]) / "adopt.py").read_bytes():
    raise SystemExit("Installer differs from the checkout")
PY

mkdir -p consumer/tools consumer/tests
printf '[repository]\nname="LOCAL-TRIAL"\n' >consumer/tools/foundation.toml
rc=0
"$cli" consumer --release 0.2.0 --revision "$revision" >denied 2>reason || rc=$?
test "$rc" = 2
test ! -s denied
# Python words and orders this refusal differently between releases.
for word in --source --verify-only required; do
    grep -q -- "error:.*$word" reason
done
rc=0
"$bin/python" -IB -m scpn_qc_foundation_tools consumer --source "$root" \
    --release 0.2.0 --revision "$revision" >denied 2>reason || rc=$?
test "$rc" = 2
test ! -s denied
test "$(find consumer -type f)" = consumer/tools/foundation.toml
echo "Installed command requires an explicit source and refuses an incorrect pin"

rc=0
"$cli" consumer --verify-only --release 0.2.5 \
    --revision 533c248e3d9f12653a9aed279df77bb92b30135f >denied 2>reason || rc=$?
test "$rc" = 2
test ! -s denied
grep -q 'shared-tools.json' reason
test "$(find consumer -type f)" = consumer/tools/foundation.toml
echo "Verification refuses a missing receipt without creating one"

rc=0
"$cli" consumer --verify-only --release 0.3.0 \
    --revision 4ed736b23ae74d15dcb579e2a3b8c5a8e1753e76 >denied 2>reason || rc=$?
test "$rc" = 2
test ! -s denied
grep -q 'shared-tools.json' reason
test "$(find consumer -type f)" = consumer/tools/foundation.toml
echo "The superseded receipt can still be checked without installing files"

rc=0
"$cli" consumer --source "$root" --release 0.3.0 \
    --revision 4ed736b23ae74d15dcb579e2a3b8c5a8e1753e76 >denied 2>reason || rc=$?
test "$rc" = 2
test ! -s denied
grep -q 'superseded template candidate' reason
test "$(find consumer -type f)" = consumer/tools/foundation.toml

rc=0
"$cli" consumer --verify-only --release 0.3.1 \
    --revision e8bf98bdbbdbbdb2cc0c33c4fe1d8dc47eda4ac4 >denied 2>reason || rc=$?
test "$rc" = 2
test ! -s denied
grep -q 'shared-tools.json' reason
test "$(find consumer -type f)" = consumer/tools/foundation.toml
echo "Only the new candidate remains available for rehearsal"

if [[ $# == 2 ]]; then
    cd "$root"
    mkdir -- "$2"
    cp -- "$work"/dist/*.whl "$2/"
fi
