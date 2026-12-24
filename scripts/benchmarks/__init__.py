# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Dependency inventory timings

"""Time complete dependency reads from a clean, committed checkout."""

import hashlib
import math
import platform
import statistics
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def stats(samples: list[int]) -> dict[str, float]:
    """Convert clock readings to microseconds and nearest-rank percentiles."""
    if len(samples) < 2 or min(samples) <= 0:
        raise ValueError("need at least two positive timings")
    ordered = sorted(samples)
    size = len(samples)
    mean = statistics.fmean(samples) / 1000
    deviation = statistics.stdev(samples) / 1000
    return {
        "min_us": ordered[0] / 1000,
        "max_us": ordered[-1] / 1000,
        "mean_us": mean,
        "stdev_us": deviation,
        "uncertainty_type_a_us": deviation / math.sqrt(size),
        "throughput_khz": 1000 / mean,
        **{f"p{p}_us": ordered[(p * size - 1) // 100] / 1000 for p in (50, 95, 99)},
    }


def measure(
    name: str,
    read: Callable[[str], dict[str, str] | set[str]],
    tree: str,
    warmup: int,
    repeats: int,
) -> dict[str, Any]:
    """Include Git and parsing costs in every interval. Compare after timing."""
    reference = read(tree)
    if not reference:
        raise ValueError("empty dependency inventory")
    samples = []
    for index in range(warmup + repeats):
        start = time.perf_counter_ns()
        current = read(tree)
        elapsed = time.perf_counter_ns() - start
        if current != reference:
            raise ValueError("dependency inventory changed")
        if index >= warmup:
            samples.append(elapsed)
    return {
        "name": name,
        "status": "measured",
        "backend": platform.python_implementation(),
        "references": len(reference),
        "samples_ns": samples,
        "stats": stats(samples),
    }


def report(warmup: int = 5, repeats: int = 101) -> dict[str, Any]:
    """Check the execution root and tie both series to the same Git tree."""
    # Test discovery must work without the YAML reader installed.
    from review_dependencies import actions, git, packages

    if warmup < 1 or repeats < 2:
        raise ValueError("invalid sampling plan")
    if Path.cwd() != Path(__file__).resolve().parents[2]:
        raise ValueError("run at the repository root")
    if git("status", "--porcelain"):
        raise ValueError("clean checkout required")
    revision = git("rev-parse", "HEAD").strip()
    tree = git("rev-parse", revision + "^{tree}").strip()
    results = [
        measure("packages", packages, tree, warmup, repeats),
        measure("actions", actions, tree, warmup, repeats),
    ]
    if git("rev-parse", "HEAD").strip() != revision or git("status", "--porcelain"):
        raise ValueError("checkout changed during measurement")
    cpu = next(
        (
            line.partition(":")[2].strip()
            for line in Path("/proc/cpuinfo").read_text().splitlines()
            if line.startswith("model name")
        ),
        platform.processor() or platform.machine(),
    )
    return {
        "schema": "foundation.dependency-review.v1",
        "commit": revision,
        "tree": tree,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "lock_sha256": hashlib.sha256(Path("pixi.lock").read_bytes()).hexdigest(),
        "platform": {
            "cpu_model": cpu,
            "machine": platform.machine(),
            "platform": platform.platform(),
            "python": platform.python_version(),
        },
        "parameters": {"iterations": 1, "warmup": warmup, "repeats": repeats},
        "results": results,
    }
