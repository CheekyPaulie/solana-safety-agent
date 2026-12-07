"""Gate tests: decide() enforces all-8-PASS and never trusts the
verdict label — the Solana port of Trident's Dec 6 hardened gate."""

import unittest

from solana_safety.checks import CHECK_NAMES, SafetyReport
from solana_safety.gate import APPROVED, BLOCKED, HELD, decide


def report(checks, verdict="SAFE"):
    return SafetyReport(mint="So11111111111111111111111111111111111111112", verdict=verdict, checks=checks)


def all_pass():
    return {name: ("PASS", f"{name} ok") for name in CHECK_NAMES}


class TestGate(unittest.TestCase):
    def test_all_pass_approves(self):
        decision, reasons = decide(report(all_pass()))
        self.assertEqual(decision, APPROVED)
        self.assertEqual(reasons, ["all 8 checks passed"])

    def test_forged_safe_with_hidden_fail_is_blocked(self):
        forged = all_pass()
        forged["liquidity"] = ("FAIL", "no pools")
        # The label says SAFE; the gate must not believe it.
        decision, _ = decide(report(forged, verdict="SAFE"))
        self.assertEqual(decision, BLOCKED)

    def test_verdict_label_is_ignored(self):
        forged = all_pass()
        forged["honeypot"] = ("FAIL", "rugged")
        decision, _ = decide(report(forged, verdict="SAFE"))
        self.assertEqual(decision, BLOCKED)
        approved, _ = decide(report(all_pass(), verdict="AVOID"))
        self.assertEqual(approved, APPROVED)

    def test_watch_is_held_not_approved(self):
        checks = all_pass()
        checks["holder_concentration"] = ("WATCH", "top 10 hold 59.6%")
        decision, reasons = decide(report(checks))
        self.assertEqual(decision, HELD)
        self.assertIn("holder concentration", reasons[0])

    def test_unknown_is_held_not_approved(self):
        checks = all_pass()
        checks["holder_concentration"] = ("UNKNOWN", "no holder data")
        self.assertEqual(decide(report(checks))[0], HELD)

    def test_missing_check_is_blocked(self):
        checks = all_pass()
        del checks["liquidity"]
        self.assertEqual(decide(report(checks))[0], BLOCKED)

    def test_empty_report_is_blocked(self):
        self.assertEqual(decide(report({}))[0], BLOCKED)

    def test_extra_fail_check_is_blocked(self):
        checks = all_pass()
        checks["extra_check"] = ("FAIL", "something bad")
        self.assertEqual(decide(report(checks))[0], BLOCKED)

    def test_misshapen_entry_is_blocked(self):
        checks = all_pass()
        checks["liquidity"] = ("not-a-status", "weird")
        self.assertEqual(decide(report(checks))[0], BLOCKED)


if __name__ == "__main__":
    unittest.main()
