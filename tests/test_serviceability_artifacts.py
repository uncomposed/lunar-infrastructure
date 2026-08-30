from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path

from lunar_trade.reproducibility import source_tree_sha256


REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS = REPO_ROOT / "results"


class ServiceabilityArtifactTests(unittest.TestCase):
    def test_generated_artifact_set_exists(self) -> None:
        expected = (
            "dare_serviceability_orbits.csv",
            "dare_serviceability_opportunities.csv",
            "dare_serviceability_lower_transfers.csv",
            "dare_serviceability_upper_approaches.csv",
            "dare_serviceability_attitude_control.csv",
            "dare_serviceability_schedules.csv",
            "dare_serviceability_scheduled_events.csv",
            "dare_serviceability_local_dispersion.csv",
            "dare_serviceability_report.md",
            "dare_serviceability_manifest.json",
        )
        for name in expected:
            self.assertTrue((RESULTS / name).is_file(), name)

    def test_upper_geometry_never_receives_transfer_or_clean_miss_credit(self) -> None:
        with (RESULTS / "dare_serviceability_upper_approaches.csv").open(
            encoding="utf-8"
        ) as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(rows)
        self.assertTrue(all(row["transfer_verified"] == "False" for row in rows))
        self.assertTrue(all(row["clean_miss_verified"] == "False" for row in rows))

    def test_conditional_upper_events_cannot_promote_schedule(self) -> None:
        with (RESULTS / "dare_serviceability_schedules.csv").open(
            encoding="utf-8"
        ) as handle:
            rows = list(csv.DictReader(handle))
        matched = [
            row
            for row in rows
            if row["sequence_id"] == "matched_40t_10t_lower_terminal"
        ]
        self.assertTrue(matched)
        self.assertTrue(all(row["promotion_pass"] == "False" for row in matched))

    def test_location_fixture_is_not_hard_coded_to_one_site(self) -> None:
        with (RESULTS / "dare_serviceability_opportunities.csv").open(
            encoding="utf-8"
        ) as handle:
            sites = {row["site_id"] for row in csv.DictReader(handle)}
        self.assertIn("farside_180", sites)
        self.assertIn("farside_160_offset", sites)

    def test_manifest_preserves_evidence_and_reproducibility_boundaries(self) -> None:
        manifest = json.loads(
            (RESULTS / "dare_serviceability_manifest.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertIn("upper_port", manifest["evidence_boundary"])
        self.assertIn("source_tree_sha256", manifest["reproducibility"])
        self.assertEqual(
            manifest["reproducibility"]["source_tree_sha256"],
            source_tree_sha256(REPO_ROOT),
        )
        self.assertTrue(manifest["files"])

    def test_orbit_rows_do_not_claim_exact_dare_state(self) -> None:
        with (RESULTS / "dare_serviceability_orbits.csv").open(
            encoding="utf-8"
        ) as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(rows)
        self.assertTrue(all(row["exact_published_dare_state"] == "False" for row in rows))

    def test_impacted_control_is_truncated_for_service_scheduling(self) -> None:
        with (RESULTS / "dare_serviceability_orbits.csv").open(
            encoding="utf-8"
        ) as handle:
            orbit_rows = list(csv.DictReader(handle))
        impacted = [row for row in orbit_rows if row["impacted"] == "True"]
        if not impacted:
            self.skipTest("Configured artifact set has no impacted control")
        with (RESULTS / "dare_serviceability_schedules.csv").open(
            encoding="utf-8"
        ) as handle:
            schedule_rows = list(csv.DictReader(handle))
        impacted_by_id = {row["orbit_id"]: row for row in impacted}
        for row in schedule_rows:
            orbit = impacted_by_id.get(row["orbit_id"])
            if orbit is None:
                continue
            impact_days = float(orbit["first_sampled_impact_time_days"])
            self.assertLessEqual(float(row["valid_service_horizon_days"]), impact_days)


if __name__ == "__main__":
    unittest.main()
