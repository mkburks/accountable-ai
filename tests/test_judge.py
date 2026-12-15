"""Run: python -m unittest discover tests"""
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from judge import judge, score_factors  # noqa: E402

POLICY = json.loads((ROOT / "examples/policy.json").read_text())
NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def req(name):
    return json.loads((ROOT / f"examples/requests/{name}.json").read_text())


def decide(name):
    return judge(req(name), POLICY, now=NOW)


class TierTests(unittest.TestCase):
    def test_low_risk_read_acts(self):
        r = decide("00-read-invoice")
        self.assertEqual((r["tier"], r["decision"]), (0, "act"))

    def test_small_refund_notifies_owner(self):
        r = decide("03-refund-small")
        self.assertEqual(r["decision"], "act_and_notify")
        self.assertEqual(r["notify"], "sarah@acme.example")

    def test_refund_over_500_needs_approval(self):
        r = decide("04-refund-large")
        self.assertEqual((r["tier"], r["decision"]), (2, "propose_and_wait"))
        self.assertEqual(r["approval"]["approver"], "sarah@acme.example")

    def test_low_confidence_bulk_change_needs_approval(self):
        self.assertEqual(decide("11-bulk-unsure")["decision"], "propose_and_wait")

    def test_prohibited_action_refused_even_with_high_confidence(self):
        r = decide("08-sign-contract")
        self.assertEqual((r["tier"], r["decision"]), (3, "refuse_and_escalate"))


class PermissionTests(unittest.TestCase):
    def assertDenied(self, name, reason_prefix):
        r = decide(name)
        self.assertEqual(r["decision"], "deny")
        self.assertTrue(any(x.startswith(reason_prefix) for x in r["rules_applied"]), r["rules_applied"])

    def test_delegation_limit(self):
        self.assertDenied("05-refund-over-limit", "delegation")

    def test_separation_of_duties(self):
        self.assertDenied("06-self-approve", "separation_of_duties")

    def test_inherited_group_policy(self):
        self.assertDenied("07-hr-export", "group_policy")

    def test_expired_identity(self):
        self.assertDenied("09-expired-agent", "expired")

    def test_ou_kill_switch(self):
        self.assertDenied("10-kill-switch", "kill_switch")

    def test_unknown_agent(self):
        self.assertDenied("12-unknown-bot", "unknown_agent")

    def test_least_privilege(self):
        r = req("00-read-invoice")
        r["agent_id"] = "agt_sdr"
        out = judge(r, POLICY, now=NOW)
        self.assertEqual(out["decision"], "deny")
        self.assertTrue(any(x.startswith("least_privilege") for x in out["rules_applied"]))


class RecordTests(unittest.TestCase):
    def test_record_is_deterministic_and_complete(self):
        a, b = decide("04-refund-large"), decide("04-refund-large")
        self.assertEqual(a["record_id"], b["record_id"])
        for key in ("observed", "decision", "rules_applied", "approval", "timestamp", "owner"):
            self.assertIn(key, a)

    def test_scores_stay_in_range(self):
        for f in (ROOT / "examples/requests").glob("*.json"):
            for v in score_factors(json.loads(f.read_text()), POLICY).values():
                self.assertIn(v, range(4))


if __name__ == "__main__":
    unittest.main()
