"""Regression tests for the two confirmed findings from Dot's
pre-submission review (Dec 13, 2026):

1. `_token_info_from` crashed with ValueError when CoinGecko returned a
   price/FDV as a blank or garbled string. An unparseable (or NaN/inf)
   price is now treated as "no live price" — the existing WATCH path —
   and an unparseable FDV is simply omitted. No crash, no invention.
2. `parse_new_pool` turned a missing/garbled pool reserve into a real
   0.0, which the brief printed as "$0.00". The reserve is now None
   ("not reported") in that case; the brief prints "reserve not
   reported" and the JSON carries null. With a liquidity floor set, an
   unreported reserve cannot be shown to meet it and the pool is
   skipped; with no floor, the pool is screened and its own liquidity
   check judges it.

The payloads below are SHAPE tests in the style of test_scout.py —
hand-built dicts mirroring the API response shapes, not claimed API
responses.
"""

import unittest

from solana_safety.checks import _token_info_from
from solana_safety.coingecko_client import CoinGeckoResult
from solana_safety.scout import render_brief_json, render_brief_markdown, scout_new_pools
from test_checks_port import WSOL, fake_rpc, fake_rugcheck
from test_scout import FakeScoutClient, new_pools_payload, pool_entry


def token_info_result(price, fdv):
    return CoinGeckoResult(
        ok=True,
        data={
            "data": {
                "attributes": {
                    "name": "Wrapped SOL",
                    "symbol": "SOL",
                    "decimals": 9,
                    "price_usd": price,
                    "fdv_usd": fdv,
                }
            }
        },
        source_url="fixture://token-info",
    )


class TestTokenInfoDefensiveParse(unittest.TestCase):
    def test_blank_price_is_watch_not_crash(self):
        status, detail = _token_info_from(token_info_result("", "1000"))
        self.assertEqual(status, "WATCH")
        self.assertIn("no live price", detail)

    def test_garbled_price_is_watch_not_crash(self):
        status, _ = _token_info_from(token_info_result("—", "1000"))
        self.assertEqual(status, "WATCH")

    def test_nan_price_is_watch_not_pass(self):
        status, detail = _token_info_from(token_info_result("NaN", "1000"))
        self.assertEqual(status, "WATCH")
        self.assertNotIn("nan", detail.lower().replace("finance", ""))

    def test_garbled_fdv_omitted_price_still_passes(self):
        status, detail = _token_info_from(token_info_result("12.5", "unknown"))
        self.assertEqual(status, "PASS")
        self.assertIn("price $12.5", detail)
        self.assertNotIn("FDV", detail)

    def test_numeric_strings_still_parse(self):
        status, detail = _token_info_from(token_info_result("0.5", "1234567"))
        self.assertEqual(status, "PASS")
        self.assertIn("price $0.5", detail)
        self.assertIn("FDV $1,234,567", detail)


class TestScoutUnknownReserve(unittest.TestCase):
    def _client(self, entry):
        payload = new_pools_payload([entry], [])
        return FakeScoutClient(WSOL, payload)

    def _entry_without_reserve(self):
        entry = pool_entry(WSOL, "SOL", 100)
        del entry["attributes"]["reserve_in_usd"]
        return entry

    def test_brief_says_not_reported_and_json_null(self):
        brief = scout_new_pools(
            self._client(self._entry_without_reserve()),
            rpc=fake_rpc,
            rugcheck=fake_rugcheck,
        )
        self.assertEqual(brief.tokens_screened, 1)
        text = render_brief_markdown(brief)
        self.assertIn("reserve not reported", text)
        self.assertNotIn("reserve $0.00", text)
        out = render_brief_json(brief)
        self.assertIsNone(out["entries"][0]["reserve_usd"])

    def test_floor_skips_unreported_reserve(self):
        brief = scout_new_pools(
            self._client(self._entry_without_reserve()),
            min_liquidity_usd=100.0,
            rpc=fake_rpc,
            rugcheck=fake_rugcheck,
        )
        self.assertEqual(brief.tokens_screened, 0)

    def test_reported_reserve_still_renders(self):
        brief = scout_new_pools(
            self._client(pool_entry(WSOL, "SOL", 1500)),
            rpc=fake_rpc,
            rugcheck=fake_rugcheck,
        )
        self.assertEqual(brief.tokens_screened, 1)
        self.assertIn("reserve $1,500.00", render_brief_markdown(brief))
        out = render_brief_json(brief)
        self.assertEqual(out["entries"][0]["reserve_usd"], 1500.0)


if __name__ == "__main__":
    unittest.main()
