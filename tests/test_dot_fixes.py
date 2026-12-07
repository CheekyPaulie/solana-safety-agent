"""Dot review fixes (Dec 7): the memo and brief derive their verdict
from the coerced checks, never from report.verdict; unparseable numbers
never become invented zeros; unreadable data is UNKNOWN, not FAIL or
PASS. Each test names the Dot finding it covers."""

import os
import unittest
from unittest.mock import patch

from solana_safety.checks import (
    CHECK_NAMES,
    SafetyReport,
    _assess_categories,
    _assess_holders,
    _assess_honeypot,
    _assess_liquidity,
    _assess_trades,
    derived_verdict,
    screen_token,
)
from solana_safety.coingecko_client import CoinGeckoClient
from solana_safety.memo import plain_summary, render_json, render_markdown
from solana_safety.scout import ScoutBrief, ScoutEntry, ScoutPool, _group, render_brief_markdown
from test_checks_port import USDC, WSOL, FakeClient, fake_rpc, fake_rugcheck, load


def all_pass_checks():
    return {name: ("PASS", f"{name} ok") for name in CHECK_NAMES}


def make_report(checks, verdict="WATCH", mint=WSOL):
    return SafetyReport(
        mint=mint, verdict=verdict, checks=checks,
        reasons=["test"], sources=["https://example.com/token"],
        check_sources={},
    )


class TestMemoDerivesVerdict(unittest.TestCase):
    def test_forged_safe_with_fail_prints_avoid(self):
        """Dot 3.1: a report claiming SAFE while hiding a FAIL must
        not make the memo say 'every check passed'."""
        checks = all_pass_checks()
        checks["honeypot"] = ("FAIL", "rugged")
        report = make_report(checks, verdict="SAFE")
        self.assertEqual(derived_verdict(report)[0], "AVOID")
        self.assertTrue(plain_summary(report).startswith("Don't touch"))
        text = render_markdown(report)
        self.assertIn("**Verdict: AVOID**", text)
        self.assertIn("**Gate: BLOCKED**", text)
        self.assertNotIn("Every check passed", text)
        self.assertEqual(render_json(report)["verdict"], "AVOID")

    def test_malformed_check_entry_renders_as_unknown(self):
        """Dot 1.3/4.1: a wrong-shape check entry must not crash the
        render — it becomes UNKNOWN and the gate BLOCKEDs."""
        checks = all_pass_checks()
        checks["holder_concentration"] = "not-a-tuple"
        del checks["liquidity"]
        report = make_report(checks, verdict="SAFE")
        text = render_markdown(report)  # must not raise
        self.assertIn("**Verdict: WATCH**", text)
        self.assertIn("**Gate: BLOCKED**", text)
        self.assertIn("| holder concentration | UNKNOWN |", text)
        self.assertIn("| liquidity | UNKNOWN |", text)
        # The table always has all 8 rows.
        self.assertEqual(text.count("| PASS |") + text.count("| WATCH |")
                         + text.count("| UNKNOWN |") + text.count("| FAIL |"), 8)

    def test_incomplete_report_says_so(self):
        """A report missing a check is BLOCKED and the summary says
        the report is incomplete, not 'mostly fine'."""
        checks = all_pass_checks()
        del checks["honeypot"]
        report = make_report(checks, verdict="SAFE")
        self.assertTrue(plain_summary(report).startswith("This report is incomplete"))
        self.assertIn("**Gate: BLOCKED**", render_markdown(report))


class TestScoutGroupsByDerivedVerdict(unittest.TestCase):
    def _entry(self, mint, verdict, checks):
        return ScoutEntry(
            pool=ScoutPool(mint=mint, symbol="T", pool_address="p",
                           pool_name="T / SOL", reserve_usd=1000,
                           pool_created_at="2026-12-07T00:00:00Z"),
            report=make_report(checks, verdict=verdict, mint=mint),
        )

    def test_bogus_verdict_does_not_crash_grouping(self):
        """Dot 1.1/4.2: an unexpected verdict value must not KeyError
        the brief."""
        entry = self._entry(WSOL, "BOGUS", all_pass_checks())
        brief = ScoutBrief(generated_at="2026-12-07T00:00:00Z", pools_seen=1,
                           tokens_screened=1, entries=[entry])
        groups = _group(brief)
        self.assertEqual(len(groups["SAFE"]), 1)
        self.assertIn("## Safe (1)", render_brief_markdown(brief))

    def test_forged_safe_with_fail_lands_in_avoid(self):
        """Dot 3.2: grouping follows the derived verdict, not the label."""
        checks = all_pass_checks()
        checks["honeypot"] = ("FAIL", "rugged")
        entry = self._entry(WSOL, "SAFE", checks)
        brief = ScoutBrief(generated_at="2026-12-07T00:00:00Z", pools_seen=1,
                           tokens_screened=1, entries=[entry])
        self.assertEqual(len(_group(brief)["AVOID"]), 1)
        self.assertIn("## Avoid (1)", render_brief_markdown(brief))


class TestNoInventedNumbers(unittest.TestCase):
    def test_honeypot_missing_score_is_not_zero(self):
        """Dot 2.4/3.3: a report with no score fields must not print
        'score 0'."""
        status, detail = _assess_honeypot({"rugged": False, "risks": []})
        self.assertEqual(status, "PASS")
        self.assertIn("score not reported", detail)
        self.assertNotIn("score 0", detail)

    def test_honeypot_falls_back_to_score_field(self):
        status, detail = _assess_honeypot(
            {"rugged": False, "score_normalised": "garbage", "score": "75", "risks": []}
        )
        self.assertEqual(status, "WATCH")
        self.assertIn("score 75", detail)

    def test_holders_unparseable_percentages_are_unknown(self):
        """Verification-added: all percentages garbled must not PASS
        on a fabricated 0.0%."""
        payload = {"data": {"attributes": {"holders": [
            {"rank": 1, "percentage": "garbage"},
            {"rank": 2, "percentage": None},
        ]}}}
        self.assertEqual(_assess_holders(payload)[0], "UNKNOWN")

    def test_holders_zero_top_holder_is_shown(self):
        """Dot 2.1: a top holder of exactly 0% is evidence, not absent."""
        payload = {"data": {"attributes": {"holders": [
            {"rank": 1, "percentage": "0.0"},
            {"rank": 2, "percentage": "0.0"},
        ]}}}
        status, detail = _assess_holders(payload)
        self.assertEqual(status, "PASS")
        self.assertIn("top holder 0.0%", detail)

    def test_liquidity_missing_reserve_is_unknown(self):
        """Dot 2.2: pools with an unreadable reserve are unreadable
        data, not 'no market'."""
        payload = {"data": [{"attributes": {"name": "X / SOL"}}]}
        self.assertEqual(_assess_liquidity(payload)[0], "UNKNOWN")

    def test_liquidity_genuine_zero_is_still_fail(self):
        payload = {"data": [{"attributes": {"name": "X / SOL", "reserve_in_usd": "0"}}]}
        self.assertEqual(_assess_liquidity(payload)[0], "FAIL")


class TestAssessorTightening(unittest.TestCase):
    def test_categories_without_categories_is_watch(self):
        """Dot 2.5: listed but category-less is WATCH, not PASS."""
        status, detail = _assess_categories({"id": "some-coin", "market_cap_rank": 123})
        self.assertEqual(status, "WATCH")
        self.assertIn("no categories", detail)

    def test_categories_with_categories_still_pass(self):
        self.assertEqual(_assess_categories(load("wrapped-solana-coin-2026-12-07.json"))[0], "PASS")

    def test_trades_kinds_case_insensitive(self):
        """Dot 2.3: BUY/Sell count the same as buy/sell."""
        payload = {"data": [
            {"attributes": {"kind": "BUY"}},
            {"attributes": {"kind": "Sell"}},
            {"attributes": {"kind": "buy"}},
        ]}
        status, detail = _assess_trades(payload)
        self.assertEqual(status, "PASS")
        self.assertIn("2 buys / 1 sells", detail)

    def test_trades_unknown_kinds_are_unknown(self):
        payload = {"data": [{"attributes": {"kind": "swap"}}] * 5}
        self.assertEqual(_assess_trades(payload)[0], "UNKNOWN")


class TestClientAndConfig(unittest.TestCase):
    def test_query_params_are_url_encoded(self):
        """Dot 4.3: params go through urlencode, not f-string join."""
        class FakeResp:
            status = 200
            def read(self):
                return b'{"ok": true}'
            def __enter__(self):
                return self
            def __exit__(self, *a):
                return False

        seen = {}

        def fake_urlopen(req, timeout=None):
            seen["url"] = req.full_url
            return FakeResp()

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            CoinGeckoClient()._get("/coins/x", {"q": "a b&c=d"})
        self.assertIn("q=a+b%26c%3Dd", seen["url"])

    def test_rpc_source_link_uses_configured_url(self):
        """Hard-coded RPC URL fix: the memo source follows
        SOLANA_RPC_URL when set."""
        os.environ["SOLANA_RPC_URL"] = "https://example.invalid/rpc"
        self.addCleanup(os.environ.pop, "SOLANA_RPC_URL", None)
        report = screen_token(WSOL, FakeClient(WSOL), rpc=fake_rpc, rugcheck=fake_rugcheck)
        self.assertEqual(
            report.check_sources["mint_freeze_authority"], "https://example.invalid/rpc"
        )


if __name__ == "__main__":
    unittest.main()
