"""Dec 9 memo generator tests: plain words, why, what-would-change,
per-check source links, and JSON shape."""

import unittest

from solana_safety.checks import ALLOWED_STATUSES, CHECK_NAMES, SafetyReport, screen_token
from solana_safety.memo import (
    PLAIN_REASONS,
    deciding_checks,
    plain_reason,
    plain_summary,
    render_json,
    render_markdown,
    what_would_change,
)
from test_checks_port import WSOL, FakeClient, fake_rpc, fake_rugcheck


def make_report(checks, verdict="WATCH", mint=WSOL, check_sources=None):
    return SafetyReport(
        mint=mint,
        verdict=verdict,
        checks=checks,
        reasons=["holder concentration: top 10 hold 59.6%"],
        sources=["https://example.com/token"],
        check_sources=check_sources or {},
    )


def all_pass_checks():
    return {name: ("PASS", f"{name} ok") for name in CHECK_NAMES}


# Statuses a check can never return by design: mint/freeze authorities
# alone never FAIL (WATCH at worst), and categories never FAIL
# (no coin page is WATCH).
IMPOSSIBLE = {("mint_freeze_authority", "FAIL"), ("categories_comparables", "FAIL")}


class TestPlainReasons(unittest.TestCase):
    def test_every_check_and_status_has_plain_words(self):
        for name in CHECK_NAMES:
            for status in ALLOWED_STATUSES:
                if (name, status) in IMPOSSIBLE:
                    continue
                reason = plain_reason(name, status)
                self.assertNotIn("came back", reason, f"{name}/{status} has no plain wording")
                self.assertTrue(len(reason) > 20, f"{name}/{status} wording too short")

    def test_holders_watch_is_plain(self):
        reason = plain_reason("holder_concentration", "WATCH")
        self.assertIn("small number of wallets", reason)
        self.assertNotIn("top 10", reason)  # figures live in the evidence, not the plain line


class TestSummaries(unittest.TestCase):
    def test_safe_summary(self):
        report = make_report(all_pass_checks(), verdict="SAFE")
        summary = plain_summary(report)
        self.assertIn("Looks clean", summary)
        self.assertIn("snapshot, not a guarantee", summary)

    def test_watch_summary_leads_with_first_decider(self):
        checks = all_pass_checks()
        checks["holder_concentration"] = ("WATCH", "top 10 hold 59.6%")
        summary = plain_summary(make_report(checks, verdict="WATCH"))
        self.assertIn("Mostly fine", summary)
        self.assertIn("small number of wallets", summary)

    def test_avoid_summary(self):
        checks = all_pass_checks()
        checks["honeypot"] = ("FAIL", "rugged")
        summary = plain_summary(make_report(checks, verdict="AVOID"))
        self.assertIn("Don't touch", summary)
        self.assertIn("rug", summary)

    def test_deciding_checks_fail_first(self):
        checks = all_pass_checks()
        checks["holder_concentration"] = ("WATCH", "concentrated")
        checks["honeypot"] = ("FAIL", "rugged")
        self.assertEqual(deciding_checks(make_report(checks)), ["honeypot", "holder_concentration"])

    def test_safe_has_no_deciders(self):
        self.assertEqual(deciding_checks(make_report(all_pass_checks(), verdict="SAFE")), [])


class TestWhatWouldChange(unittest.TestCase):
    def test_watch_names_the_fix(self):
        checks = all_pass_checks()
        checks["holder_concentration"] = ("WATCH", "top 10 hold 59.6%")
        items = what_would_change(make_report(checks))
        self.assertEqual(len(items), 1)
        self.assertIn("holder concentration", items[0])
        self.assertIn("50% or below", items[0])

    def test_unknown_asks_for_data(self):
        checks = all_pass_checks()
        checks["liquidity"] = ("UNKNOWN", "needs a key")
        items = what_would_change(make_report(checks))
        self.assertIn("get the data", items[0])

    def test_safe_says_recheck(self):
        items = what_would_change(make_report(all_pass_checks(), verdict="SAFE"))
        self.assertEqual(len(items), 1)
        self.assertIn("Re-check", items[0])


class TestRender(unittest.TestCase):
    def test_markdown_has_all_sections_and_source_links(self):
        checks = all_pass_checks()
        checks["holder_concentration"] = ("WATCH", "top 10 hold 59.6%")
        report = make_report(
            checks,
            check_sources={"holder_concentration": "https://api.coingecko.com/api/v3/x/top_holders"},
        )
        text = render_markdown(report)
        self.assertIn("## In plain words", text)
        self.assertIn("## Why", text)
        self.assertIn("## What would change this", text)
        self.assertIn("small number of wallets", text)
        self.assertIn("top-10 holder share falling to 50% or below", text)
        self.assertIn("[link](https://api.coingecko.com/api/v3/x/top_holders)", text)
        self.assertIn("**Gate: HELD**", text)

    def test_json_shape(self):
        checks = all_pass_checks()
        checks["holder_concentration"] = ("WATCH", "top 10 hold 59.6%")
        out = render_json(make_report(checks, check_sources={"holder_concentration": "https://example.com/h"}))
        self.assertEqual(out["verdict"], "WATCH")
        self.assertIn("plain_summary", out)
        self.assertEqual(len(out["why"]), 1)
        self.assertEqual(out["why"][0]["check"], "holder_concentration")
        self.assertIn("small number of wallets", out["why"][0]["plain"])
        self.assertIn("top 10 hold 59.6%", out["why"][0]["evidence"])
        self.assertEqual(out["checks"]["holder_concentration"]["source"], "https://example.com/h")
        self.assertEqual(out["gate"]["decision"], "HELD")

    def test_invalid_mint_renders_without_crashing(self):
        report = SafetyReport(
            mint="not-a-mint",
            verdict="AVOID",
            checks={"token_info": ("FAIL", "not a valid Solana mint address")},
            reasons=["token info: not a valid Solana mint address"],
            sources=[],
        )
        text = render_markdown(report)
        self.assertIn("**Verdict: AVOID**", text)
        self.assertIn("**Gate: BLOCKED**", text)
        out = render_json(report)
        self.assertEqual(out["gate"]["decision"], "BLOCKED")


class TestOfflineWsolMemo(unittest.TestCase):
    def test_wsol_memo_end_to_end_offline(self):
        report = screen_token(WSOL, FakeClient(WSOL), rpc=fake_rpc, rugcheck=fake_rugcheck)
        text = render_markdown(report)
        self.assertIn("**Verdict: WATCH**", text)
        self.assertIn("Mostly fine", text)
        self.assertIn("small number of wallets", text)
        self.assertIn("top-10 holder share falling to 50% or below", text)
        # Every check row links to its own source.
        for name in CHECK_NAMES:
            self.assertIn(report.check_sources[name], text)
        out = render_json(report)
        self.assertEqual(out["gate"]["decision"], "HELD")
        self.assertEqual(len(out["why"]), 1)  # only holders blocks WSOL


if __name__ == "__main__":
    unittest.main()
