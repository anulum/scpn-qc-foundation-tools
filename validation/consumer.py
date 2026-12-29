# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Exercise adoption in a disposable consumer
"""Run the release checks that require only the distributed files and repository facts."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE = Path(__file__).resolve().parents[1]


def prepare(root: Path) -> None:
    """Write the project-owned inputs in an empty temporary directory."""
    tools = root / "tools"
    tools.mkdir()
    (root / "tests").mkdir()
    workflows = root / ".github/workflows"
    workflows.mkdir(parents=True)
    (workflows / "scorecard.yml").write_text("schedule:\n  - cron: '13 4 * * 1'\n")
    receipt = b"{}\n"
    (root / "native-tool-provenance.json").write_bytes(receipt)
    (tools / "foundation.toml").write_text(f"""[repository]
name = "EXAMPLE"
scope = "local_scaffold"
code_paths = ["tools", "tests"]

[schedule]
scorecard_cron = "13 4 * * 1"

[pins]
"native-tool-provenance.json" = "{hashlib.sha256(receipt).hexdigest()}"

[sizes]
"native-tool-provenance.json" = {len(receipt)}
""")


def exercise(root: Path) -> None:
    """Install the reachable templates and exercise the receiving project's checks."""
    prepare(root)
    tools = root / "tools"
    python = [sys.executable, "-B", "-W", "error"]
    local = tools / "preflight.py"
    original = b'"""Consumer preflight."""\n'
    local.write_bytes(original)
    facts = (tools / "foundation.toml").read_bytes()
    subprocess.run(
        [
            *python,
            "-I",
            SOURCE / "adopt.py",
            root,
            "--release",
            "0.3.1",
            "--revision",
            "e8bf98bdbbdbbdb2cc0c33c4fe1d8dc47eda4ac4",
        ],
        cwd=root,
        check=True,
        timeout=60,
    )
    check_installation(root, facts, original)
    verify = [*python, "tools/check_shared_tools.py", "--json"]
    subprocess.run(verify, cwd=root, check=True, timeout=60)
    subprocess.run(
        [
            *python,
            "-m",
            "pytest",
            "-W",
            "error",
            "-o",
            "pythonpath=tools",
            "-p",
            "no:cacheprovider",
            "-q",
            "tests/test_check_shared_tools.py",
            "tests/test_foundation_facts.py",
        ],
        cwd=root,
        check=True,
        timeout=60,
    )
    with (tools / "foundation_facts.py").open("a") as stream:
        stream.write("\n# Local change\n")
    result = subprocess.run(
        verify, cwd=root, check=False, capture_output=True, text=True, timeout=60
    )
    check_refusal(result)
    print("Modified release refused")


def check_refusal(result: subprocess.CompletedProcess[str]) -> None:
    """Require the expected path and reason as well as a refusal exit code."""
    expected = {
        "path": "tools/foundation_facts.py",
        "code": "shared_file_differs_from_release",
    }
    if result.returncode != 2 or expected not in json.loads(result.stdout)["reasons"]:
        raise RuntimeError("Modified release was not rejected as expected")


def check_installation(root: Path, facts: bytes, original: bytes) -> None:
    """Check the installed receipt and both files owned by the receiving project."""
    tools = root / "tools"
    local = tools / "preflight.py"
    manifest = json.loads((tools / "shared-tools.json").read_text(encoding="utf-8"))
    if manifest["release"] != "0.3.1" or len(manifest["files"]) != 10:
        raise RuntimeError("Expected the ten-template 0.3.1 receipt")
    if (tools / "foundation.toml").read_bytes() != facts:
        raise RuntimeError("Adoption must preserve the consumer facts")
    if local.read_bytes() != original or "tools/preflight.py" in manifest["files"]:
        raise RuntimeError("Adoption must preserve the consumer preflight")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        exercise(Path(directory))
