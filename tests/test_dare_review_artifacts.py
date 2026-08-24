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
            RESULTS / "dare_tether_packetized_structure.csv",
            RESULTS / "dare_tether_structural_safety.csv",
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
        self.assertEqual(boundary["window_constrained_endpoints"], 1)

    def test_manifest_hashes_every_generated_review_artifact(self) -> None:
        manifest = json.loads(
            (RESULTS / "dare_shuttle_trade_manifest.json").read_text(
                encoding="utf-8"
            )
        )
        hashes = manifest["generated_artifact_sha256"]
        self.assertEqual(len(hashes), 7)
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

    def test_human_readable_outputs_state_the_corrected_boundary(self) -> None:
        report = (RESULTS / "dare_shuttle_architecture.md").read_text(
            encoding="utf-8"
        )
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("40 t all-up upper capture object", report)
        self.assertIn("former 100 t lower terminal", report)
        self.assertIn("Counterfactual full-shuttle departure sensitivity", report)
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
