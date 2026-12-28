# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Dependency timing tests

"""Check timing units, sampling and the public dependency reader."""

import hashlib
import math
import statistics
import unittest
from pathlib import Path

from benchmarks import report, stats
from review_dependencies import actions, git, packages


class LockTimings(unittest.TestCase):
    """Verify the actual committed inventories with short measurement runs."""

    def test_measurement(self) -> None:
        """Check the source identity, sample count and reported timing units."""
        result = report(warmup=1, repeats=3)
        self.assertEqual(result["commit"], git("rev-parse", "HEAD").strip())
        self.assertEqual(result["tree"], git("rev-parse", "HEAD^{tree}").strip())
        self.assertEqual(
            result["lock_sha256"],
            hashlib.sha256(Path("pixi.lock").read_bytes()).hexdigest(),
        )
        self.assertEqual(result["parameters"], dict(iterations=1, warmup=1, repeats=3))
        expected = {"packages": len(packages("HEAD")), "actions": len(actions("HEAD"))}
        self.assertEqual([entry["name"] for entry in result["results"]], list(expected))
        for entry in result["results"]:
            self.assertEqual(entry["references"], expected[entry["name"]])
            samples = entry["samples_ns"]
            self.assertEqual(len(samples), 3)
            self.assertGreater(min(samples), 0)
            self.assertAlmostEqual(entry["stats"]["throughput_khz"], 3e6 / sum(samples))
            self.assertAlmostEqual(
                entry["stats"]["uncertainty_type_a_us"],
                statistics.stdev(samples) / math.sqrt(3) / 1000,
            )

    def test_nearest_rank(self) -> None:
        """Use a descending sample to verify nearest-rank percentiles."""
        summary = stats(list(range(100000, 0, -1000)))
        for percentile in (50, 95, 99):
            self.assertEqual(summary[f"p{percentile}_us"], percentile)
        self.assertEqual(summary["mean_us"], 50.5)

    def test_invalid_sampling(self) -> None:
        """Reject missing, nonpositive or insufficient timing samples."""
        for values in ([], [1], [0, 2], [-1, 1]):
            with self.assertRaises(ValueError):
                stats(values)
        for warmup, repeats in [(0, 3), (2, 1)]:
            with self.assertRaises(ValueError):
                report(warmup, repeats)
