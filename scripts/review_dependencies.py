# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Review locked dependencies

"""Compare two Git trees without installing packages from the proposed lock."""

import re
import subprocess
import sys

import yaml

CHANNEL = "https://conda.anaconda.org/conda-forge/"
PACKAGE = re.compile(re.escape(CHANNEL) + r"(?:linux-64|noarch)/[A-Za-z0-9_.+-]+\.(?:conda|tar\.bz2)")
ACTION = re.compile(r"[A-Za-z0-9_./-]+@[a-f0-9]{40}")
IMAGE = re.compile(r"docker://[a-z0-9_./-]+@sha256:[a-f0-9]{64}")


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True)


def packages(tree: str) -> dict[str, str]:
    lock = yaml.safe_load(git("show", f"{tree}:pixi.lock"))
    if lock["version"] != 7 or set(lock["environments"]) != {"default"}:
        raise ValueError("Review the lock format or environment policy")
    env = lock["environments"]["default"]
    if env["channels"] != [{"url": CHANNEL}] or set(env["packages"]) != {"linux-64"}:
        raise ValueError("Unexpected channel or platform")
    result = {}
    for item in lock["packages"]:
        url = item["conda"]
        digest = item["sha256"]
        if not PACKAGE.fullmatch(url) or not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError("Unexpected package origin, filename or SHA-256")
        if url in result:
            raise ValueError("Duplicate package URL")
        result[url] = digest
    refs = env["packages"]["linux-64"]
    if not result or len(refs) != len(result) or any(set(ref) != {"conda"} for ref in refs):
        raise ValueError("Expected a complete Conda package list")
    if {ref["conda"] for ref in refs} != set(result):
        raise ValueError("Package references differ from the locked records")
    return result


def actions(tree: str) -> set[str]:
    pins = set()
    paths = git("ls-tree", "-r", "--name-only", tree, "--", ".github/workflows")
    for path in paths.splitlines():
        if not path.endswith((".yml", ".yaml")):
            continue
        workflow = yaml.safe_load(git("show", f"{tree}:{path}"))
        for job in workflow["jobs"].values():
            for entry in [job, *job.get("steps", [])]:
                if "uses" not in entry:
                    continue
                ref = entry["uses"]
                if ref.startswith("./"):
                    continue
                if not (ACTION.fullmatch(ref) or IMAGE.fullmatch(ref)):
                    raise ValueError(f"Unpinned external action or image in {path}")
                pins.add(ref)
    return pins


def review(base: str, head: str) -> None:
    before, after = (
        git("rev-parse", "--verify", "--end-of-options", ref + "^{tree}").strip()
        for ref in (base, head)
    )
    old, new = packages(before), packages(after)
    if any(old[url] != new[url] for url in old.keys() & new.keys()):
        raise ValueError("SHA-256 changed for an existing package URL")
    for label, left, right in (
        ("Conda", set(old), set(new)),
        ("Actions", actions(before), actions(after)),
    ):
        print(f"{label}: {len(right)} references, +{len(right-left)} -{len(left-right)}")
        for item in sorted(left - right):
            print("Removed", item)
        for item in sorted(right - left):
            print("Added", item)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: review_dependencies.py BASE HEAD")
    review(sys.argv[1], sys.argv[2])
