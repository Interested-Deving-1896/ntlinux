import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "sync_policy_validate", ROOT / "overlay_engine" / "validate_sync_policy.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class BidirectionalSyncPolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy = json.loads((ROOT / "overlays" / "sync-policy.json").read_text())

    def test_policy_is_valid(self):
        self.assertEqual(MODULE.validate(self.policy), [])

    def test_live_mode_is_rejected(self):
        candidate = copy.deepcopy(self.policy)
        candidate["mode"] = "automatic"
        self.assertTrue(any("mode must be proposal_only" in e for e in MODULE.validate(candidate)))

    def test_missing_fail_closed_gate_is_rejected(self):
        candidate = copy.deepcopy(self.policy)
        candidate["gates"]["unknown_capabilities_fail_closed"] = False
        self.assertTrue(any("unknown_capabilities_fail_closed" in e for e in MODULE.validate(candidate)))

    def test_direct_sibling_sync_is_rejected(self):
        candidate = copy.deepcopy(self.policy)
        candidate["overlays"][0]["direct_sibling_sync"] = True
        self.assertTrue(any("direct_sibling_sync must be false" in e for e in MODULE.validate(candidate)))

    def test_unverified_validation_cannot_be_promoted(self):
        candidate = copy.deepcopy(self.policy)
        candidate["overlays"][0]["validation"] = "passed"
        self.assertTrue(any("validation must remain not_run" in e for e in MODULE.validate(candidate)))

    def test_unmerged_engine_cannot_have_release_pin(self):
        candidate = copy.deepcopy(self.policy)
        candidate["canonical_engine_reference"]["release_pin"] = "v1.0.0"
        self.assertTrue(any("release_pin must remain null" in e for e in MODULE.validate(candidate)))

    def test_malformed_classification_values_are_rejected_without_crashing(self):
        candidate = copy.deepcopy(self.policy)
        candidate["classifications"][0] = {"unexpected": "object"}
        errors = MODULE.validate(candidate)
        self.assertTrue(any("classifications must contain" in e for e in errors))

    def test_malformed_overlay_id_values_are_rejected_without_crashing(self):
        candidate = copy.deepcopy(self.policy)
        candidate["overlays"][0]["id"] = ["windows"]
        errors = MODULE.validate(candidate)
        self.assertTrue(any("id is not a supported NTLinux target" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
