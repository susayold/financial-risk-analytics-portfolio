"""Reconcile D6 aggregates and make common public-data drift visible."""
import copy
from decimal import Decimal
import unittest

from scripts.audit_d6_policy_replay import audit, read_inputs


class PolicyReplayAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = read_inputs()

    def test_frozen_integer_denominators(self):
        result = audit(*self.inputs)
        self.assertEqual((result["accounts"], result["observed_bad"], result["observed_good"]),
                         (44221, 5892, 38329))
        self.assertEqual([p["bad_not_auto_approved"] for p in result["scenarios"]],
                         [3938, 5348, 5848])
        balanced = result["scenarios"][1]
        self.assertEqual(balanced["routes"]["review"]["historical_bad"], 266)
        self.assertEqual(balanced["routes"]["declined"]["historical_bad"], 5082)
        self.assertEqual(balanced["oot_expected_loss_proxy"], "73649604.46")

    def test_bad_capture_drift_is_rejected(self):
        p3, p4, selection, replay = copy.deepcopy(self.inputs)
        p4["policies"][1]["oot"]["bad_capture_rate"] = Decimal("0.908")
        with self.assertRaisesRegex(ValueError, "public bad_capture_rate"):
            audit(p3, p4, selection, replay)

    def test_cutoff_or_amount_drift_is_rejected(self):
        p3, p4, selection, replay = copy.deepcopy(self.inputs)
        replay[1]["approve_cutoff"] = "0.086"
        with self.assertRaisesRegex(ValueError, "frozen Validation-2016"):
            audit(p3, p4, selection, replay)

        p3, p4, selection, replay = copy.deepcopy(self.inputs)
        replay[1]["route_el_total"] = "73649600"
        with self.assertRaisesRegex(ValueError, "total EL"):
            audit(p3, p4, selection, replay)


if __name__ == "__main__":
    unittest.main()
