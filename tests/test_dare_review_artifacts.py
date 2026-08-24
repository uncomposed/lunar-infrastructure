import csv
import json
from pathlib import Path
import re
import unittest

from lunar_trade.reproducibility import sha256_file


REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS = REPO_ROOT / "results"


class DareReviewArtifactTests(unittest.TestCase):
    def test_review_package_contains_every_declared_artifact(self) -> None:
        expected = (
            REPO_ROOT / "DARE_REVIEW_GUIDE.md",
            RESULTS / "dare_shuttle_architecture.md",
            RESULTS / "dare_shuttle_port_geometry.csv",
            RESULTS / "dare_shuttle_rescue_orbits.csv",
            RESULTS / "dare_shuttle_trade_manifest.json",
            RESULTS / "dare_shuttle_utilization.csv",
            RESULTS / "dare_tether_arm_propellant_trade.csv",
            RESULTS / "dare_modular_cycle_closure.csv",
            RESULTS / "dare_operational_state_machine.csv",
            RESULTS / "dare_tether_packetized_structure.csv",
            RESULTS / "dare_tether_partial_retraction.csv",
            RESULTS / "dare_tether_structural_safety.csv",
            RESULTS / "dare_upper_balance_transition.csv",
            RESULTS / "dare_coupled_balance_power_trade.csv",
            RESULTS / "dare_balance_state_envelope.csv",
            RESULTS / "dare_capture_load_envelope.csv",
            RESULTS / "lunar_tether_operating_concept.md",
        )
        for path in expected:
            with self.subTest(path=path.name):
                self.assertTrue(path.is_file())
                self.assertGreater(path.stat().st_size, 0)

    def test_manifest_and_structural_csv_share_the_modular_reference(self) -> None:
        manifest = json.loads(
            (RESULTS / "dare_shuttle_trade_manifest.json").read_text(
                encoding="utf-8"
            )
        )
        reference = manifest["reference_structure"]
        with (RESULTS / "dare_tether_structural_safety.csv").open(
            newline="", encoding="utf-8"
        ) as handle:
            rows = list(csv.DictReader(handle))
        row = next(
            item for item in rows if float(item["material_safety_factor"]) == 3.5
        )
        self.assertAlmostEqual(float(row["upper_handled_mass_with_grapple_t"]), 44.0)
        self.assertAlmostEqual(float(row["lower_handled_mass_with_grapple_t"]), 11.0)
        self.assertAlmostEqual(
            float(row["total_tapered_fiber_mass_t"]),
            reference["total_tapered_fiber_mass_t"],
        )
        self.assertAlmostEqual(
            float(row["total_rotating_mass_excluding_hub_t"]),
            reference["total_rotating_mass_excluding_hub_t"],
        )
        boundary = manifest["architecture_boundary"]
        self.assertEqual(boundary["modular_upper_event_all_up_mass_t"], 40.0)
        self.assertEqual(boundary["modular_lower_terminal_handled_mass_t"], 10.0)
        self.assertEqual(boundary["loaded_shuttle_departure_mode"], "propulsive_or_separate_hybrid")
        self.assertEqual(boundary["upper_port_events_per_shuttle_cycle"], 1)
        self.assertEqual(boundary["lower_pickup_events_per_shuttle_cycle"], 2)
        self.assertFalse(boundary["full_chemical_capture_contingency_required"])
        self.assertEqual(boundary["safety_retraction_mode"], "partial_clearance_reel_only")
        self.assertEqual(boundary["window_constrained_endpoints"], 1)

    def test_manifest_hashes_every_generated_review_artifact(self) -> None:
        manifest = json.loads(
            (RESULTS / "dare_shuttle_trade_manifest.json").read_text(
                encoding="utf-8"
            )
        )
        hashes = manifest["generated_artifact_sha256"]
        self.assertEqual(len(hashes), 14)
        for relative, expected_hash in hashes.items():
            with self.subTest(path=relative):
                self.assertEqual(sha256_file(REPO_ROOT / relative), expected_hash)

    def test_manifest_describes_ideal_taper_without_claiming_flexible_structure(self) -> None:
        manifest = json.loads(
            (RESULTS / "dare_shuttle_trade_manifest.json").read_text(
                encoding="utf-8"
            )
        )
        limits = " ".join(manifest["model_limits"])
        self.assertIn("ideal continuous structural taper", limits)
        self.assertIn("no stepwise manufacture", limits)
        self.assertNotIn("no flexible tether, capture covariance, or structural taper", limits)

    def test_utilization_artifact_uses_modular_event_boundary(self) -> None:
        with (RESULTS / "dare_shuttle_utilization.csv").open(
            newline="", encoding="utf-8"
        ) as handle:
            rows = list(csv.DictReader(handle))
        first = rows[0]
        events = float(first["annual_upper_port_events"])
        cycles = float(first["annual_port_limited_cycles"])
        handled = float(first["port_limited_handled_mass_t_per_year"])
        self.assertAlmostEqual(events, cycles)
        self.assertAlmostEqual(handled, 40.0 * cycles)

    def test_modular_closure_artifact_uses_net_surface_pickup(self) -> None:
        with (RESULTS / "dare_modular_cycle_closure.csv").open(
            newline="", encoding="utf-8"
        ) as handle:
            row = next(csv.DictReader(handle))
        self.assertAlmostEqual(float(row["net_surface_pickup_mass_t"]), 19.6135, delta=0.001)
        self.assertEqual(int(row["lower_pickup_events_per_upper_capture"]), 2)
        self.assertAlmostEqual(float(row["angular_momentum_residual_t_km2_s"]), 0.0)
        self.assertGreater(float(row["residual_energy_to_remove_gj"]), 0.0)

    def test_partial_retraction_and_balance_artifacts_are_explicit(self) -> None:
        with (RESULTS / "dare_tether_partial_retraction.csv").open(
            newline="", encoding="utf-8"
        ) as handle:
            retraction = next(csv.DictReader(handle))
        with (RESULTS / "dare_upper_balance_transition.csv").open(
            newline="", encoding="utf-8"
        ) as handle:
            balance = next(csv.DictReader(handle))
        self.assertAlmostEqual(float(retraction["lower_retraction_stroke_km"]), 10.78)
        self.assertAlmostEqual(float(retraction["upper_retraction_stroke_km"]), 0.0)
        self.assertIn("climbing hub", balance["preferred_transition"])
        self.assertIn("same-mass dummy", balance["alternate_balance_actuators"])

    def test_operational_state_machine_contains_nominal_and_failure_branches(self) -> None:
        with (RESULTS / "dare_operational_state_machine.csv").open(
            newline="", encoding="utf-8"
        ) as handle:
            rows = list(csv.DictReader(handle))
        by_id = {row["state_id"]: row for row in rows}
        self.assertIn("clean_miss", by_id)
        self.assertIn("partial_capture_containment", by_id)
        self.assertEqual(
            by_id["soft_capture_load_acquisition"]["cumulative_energy_in_tether_gj"],
            "",
        )
        self.assertAlmostEqual(
            float(by_id["lower_pickup_2_at_hub"]["cumulative_angular_momentum_t_km2_s"]),
            0.0,
        )

    def test_coupled_trade_closes_nine_cells_and_exposes_assumptions(self) -> None:
        manifest = json.loads(
            (RESULTS / "dare_shuttle_trade_manifest.json").read_text(
                encoding="utf-8"
            )
        )
        assumptions = manifest["coupled_trade_assumptions"]
        self.assertEqual(assumptions["events_per_usable_pass"], 1)
        self.assertAlmostEqual(
            assumptions["power_conversion_specific_mass_kg_per_kw"], 5.0
        )
        self.assertEqual(
            manifest["architecture_boundary"]["coupled_trade_provisional_reference"],
            "reel_dominant_daily",
        )
        with (RESULTS / "dare_coupled_balance_power_trade.csv").open(
            newline="", encoding="utf-8"
        ) as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 9)
        reel_daily = next(
            row
            for row in rows
            if row["balance_strategy"] == "reel_dominant"
            and row["cadence_label"] == "daily"
        )
        self.assertAlmostEqual(
            float(reel_daily["incremental_mobile_ballast_t"]), 16.8471, delta=0.001
        )
        self.assertAlmostEqual(
            float(reel_daily["capital_mass_proxy_excluding_depot_t"]),
            176.6566,
            delta=0.001,
        )

    def test_balance_and_capture_envelopes_preserve_falsification_boundaries(self) -> None:
        with (RESULTS / "dare_balance_state_envelope.csv").open(
            newline="", encoding="utf-8"
        ) as handle:
            balance_rows = list(csv.DictReader(handle))
        self.assertEqual(len(balance_rows), 30)
        self.assertLess(
            max(
                abs(float(row["corrected_first_moment_residual_t_km"]))
                for row in balance_rows
            ),
            1e-9,
        )
        with (RESULTS / "dare_capture_load_envelope.csv").open(
            newline="", encoding="utf-8"
        ) as handle:
            capture_rows = list(csv.DictReader(handle))
        self.assertEqual(len(capture_rows), 6)
        worst = next(
            row
            for row in capture_rows
            if float(row["relative_speed_error_m_s"]) == 50.0
            and float(row["compliant_payout_stroke_m"]) == 100.0
        )
        self.assertGreater(
            float(worst["equivalent_global_root_load_factor"]), 1.4
        )
        self.assertIn("conservative bound", worst["interpretation"])

    def test_human_readable_outputs_state_the_corrected_boundary(self) -> None:
        report = (RESULTS / "dare_shuttle_architecture.md").read_text(
            encoding="utf-8"
        )
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("40 t all-up upper capture object", report)
        self.assertIn("former 100 t lower terminal", report)
        self.assertIn("Counterfactual full-shuttle departure sensitivity", report)
        self.assertIn("Accepted-loss missed-capture policy", report)
        self.assertIn("Partial safety retraction", report)
        self.assertIn("Coupled balance, power, and phasing closure", report)
        self.assertIn("Capture payout load screen", report)
        self.assertNotIn("Full chemical backup", report)
        self.assertNotIn("500 t payload ceiling", report)
        self.assertIn("Modular cislunar capture", readme)

    def test_review_documents_have_no_broken_local_links_or_trailing_space(self) -> None:
        documents = (
            REPO_ROOT / "DARE_REVIEW_GUIDE.md",
            REPO_ROOT / "README.md",
            RESULTS / "dare_shuttle_architecture.md",
            RESULTS / "lunar_tether_operating_concept.md",
        )
        link_pattern = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
        for document in documents:
            text = document.read_text(encoding="utf-8")
            with self.subTest(document=document.name, check="trailing whitespace"):
                self.assertFalse(
                    any(line != line.rstrip() for line in text.splitlines())
                )
            for target in link_pattern.findall(text):
                if target.startswith(("http://", "https://", "#")):
                    continue
                local_target = target.split("#", 1)[0]
                with self.subTest(document=document.name, target=local_target):
                    self.assertTrue((document.parent / local_target).resolve().exists())


if __name__ == "__main__":
    unittest.main()
