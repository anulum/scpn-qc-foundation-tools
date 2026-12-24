# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Bandit verification

"""Scan every tracked Python source and compare low findings with reviewed statements."""

import hashlib
import json
import subprocess
import sys
import tomllib
from collections import Counter
from pathlib import Path
from typing import TypedDict

ROOT = Path(__file__).resolve().parents[1]


class Finding(TypedDict):
    """Bandit fields used to match a finding against a reviewed statement."""

    filename: str
    line_range: list[int]
    line_number: int
    test_id: str
    issue_severity: str


def scan() -> tuple[list[str], list[Finding]]:
    """Run Bandit and require a complete report for tracked Python files."""
    raw = subprocess.check_output(["git", "ls-files", "-z", "--", "*.py"], cwd=ROOT)
    files = [name.decode() for name in raw.split(b"\0") if name]
    if not files or any((ROOT / name).is_symlink() or not (ROOT / name).is_file() for name in files):
        raise ValueError("Expected tracked regular Python files")
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-m", "bandit", "--ignore-nosec", "-q",
         "-f", "json", "--", *("./" + name for name in files)],
        cwd=ROOT, stdout=subprocess.PIPE, check=False,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError("Bandit could not complete")
    report = json.loads(result.stdout)
    scanned = {str(Path(name)) for name in report["metrics"] if name != "_totals"}
    if report["errors"] or scanned != set(files) or bool(report["results"]) != bool(result.returncode):
        raise ValueError("Incomplete or inconsistent Bandit report")
    return files, report["results"]


def fingerprint(item: Finding) -> tuple[str, str]:
    """Identify a reviewed statement by rule and source text."""
    name = str(Path(item["filename"]))
    lines = (ROOT / name).read_text(encoding="utf-8").splitlines()
    span = item["line_range"]
    text = "\n".join(lines[i - 1] for i in span)
    digest = hashlib.sha256(text.encode()).hexdigest()
    return name, f"{item['test_id']}:{digest}"


def main() -> int:
    """Reject new findings and stale review entries."""
    files, findings = scan()
    ledger = tomllib.loads((ROOT / "bandit-review.toml").read_text())["review"]
    remaining = Counter((name, key) for name, keys in ledger.items() for key in keys)
    failures = 0
    for item in findings:
        name, key = fingerprint(item)
        severity = item["issue_severity"]
        if severity == "LOW" and remaining[name, key] > 0:
            remaining[name, key] -= 1
        else:
            print(f"Review {name!r} line {item['line_number']} {severity} {key}")
            failures += 1
    for (name, key), count in remaining.items():
        if count:
            print(f"Remove stale review {name!r} {key} ({count})")
            failures += count
    print(f"Bandit scanned {len(files)} files, {len(findings)} findings, {failures} discrepancies")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
