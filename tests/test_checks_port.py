"""Dec 8 port tests: the 7 new checks + orchestration.

Assessor tests run against real responses captured Dec 7, 2026
(tests/fixtures/) — no invented API data. The synthetic payloads in
the FAIL/WATCH branch tests are labelled as rule-logic tests: they
feed hand-built payloads to the pure assessors to prove the thresholds,
they are NOT claimed to be API responses.
"""

import json
import unittest
from pathlib import Path

from solana_safety import checks
from solana_safety.checks import (
    SafetyReport,
    _assess_categories,
    _assess_holders,
    _assess_honeypot,
    _assess_liquidity,
    _assess_mint_freeze,
    _assess_price_history,
    _assess_trades,
    _pick_price_pool,
    screen_token,
)
from solana_safety.coingecko_client import CoinGeckoResult
from solana_safety.rugcheck_client import RugCheckResult
from solana_safety.solana_rpc import MintAuthority, parse_mint_account

FIXTURES = Path(__file__).resolve().parent / "fixtures"

WSOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def mint_account(name):
    raw = load(name)["result"]["value"]["data"][0]
    return parse_mint_account(raw)


class TestMintFreezeFixtures(unittest.TestCase):
    def test_wsol_renounced_is_pass(self):
        self.assertEqual(_assess_mint_freeze(mint_account("wsol-mint-account-2026-12-07.json"))[0], "PASS")

    def test_usdc_authorities_set_is_watch(self):
        status, detail = _assess_mint_freeze(mint_account("usdc-mint-account-2026-12-07.json"))
        self.assertEqual(status, "WATCH")
        self.assertIn("mint authority", detail)
        self.assertIn("freeze authority", detail)

    def test_rpc_error_is_unknown(self):
        self.assertEqual(
            _assess_mint_freeze(MintAuthority(error="mint account not found"))[0],
            "UNKNOWN",
        )

    def test_short_data_is_unknown(self):
        self.assertIsNotNone(parse_mint_account("AAAA").error)


class TestHoldersFixtures(unittest.TestCase):
    def test_wsol_concentrated_is_watch(self):
        status, detail = _assess_holders(load("wsol-top-holders-2026-12-07.json"))
        self.assertEqual(status, "WATCH")  # top 10 hold 59.6%
        self.assertIn("59.6%", detail)

    def test_usdc_is_pass(self):
        status, detail = _assess_holders(load("usdc-top-holders-2026-12-07.json"))
        self.assertEqual(status, "PASS")  # top 10 hold 42.4%
        self.assertIn("42.4%", detail)

    def test_empty_holders_is_unknown(self):
        self.assertEqual(_assess_holders({"data": {"attributes": {"holders": []}}})[0], "UNKNOWN")

    # Rule-logic tests (synthetic payloads, not API responses).
    def test_top10_over_70_is_fail(self):
        payload = {"data": {"attributes": {"holders": [
            {"rank": 1, "percentage": "75.0"},
            {"rank": 2, "percentage": "1.0"},
        ]}}}
        self.assertEqual(_assess_holders(payload)[0], "FAIL")

    def test_single_holder_majority_is_fail(self):
        payload = {"data": {"attributes": {"holders": [
            {"rank": 1, "percentage": "51.0"},
            {"rank": 2, "percentage": "1.0"},
        ]}}}
        self.assertEqual(_assess_holders(payload)[0], "FAIL")


class TestLiquidityFixtures(unittest.TestCase):
    def test_wsol_deep_is_pass(self):
        status, detail = _assess_liquidity(load("wsol-pools-2026-12-07.json"))
        self.assertEqual(status, "PASS")
        self.assertIn("1,957,407,812", detail)

    def test_usdc_deep_is_pass(self):
        self.assertEqual(_assess_liquidity(load("usdc-pools-2026-12-07.json"))[0], "PASS")

    # Rule-logic tests (synthetic payloads, not API responses).
    def test_no_pools_is_fail(self):
        self.assertEqual(_assess_liquidity({"data": []})[0], "FAIL")

    def test_thin_pool_is_watch(self):
        payload = {"data": [{"attributes": {"name": "X / SOL", "reserve_in_usd": "100000"}}]}
        self.assertEqual(_assess_liquidity(payload)[0], "WATCH")

    def test_tiny_pool_is_fail(self):
        payload = {"data": [{"attributes": {"name": "X / SOL", "reserve_in_usd": "1000"}}]}
        self.assertEqual(_assess_liquidity(payload)[0], "FAIL")


class TestPricePoolPick(unittest.TestCase):
    def test_picks_deepest_stable_pool(self):
        address, name = _pick_price_pool(load("wsol-pools-2026-12-07.json"))
        self.assertEqual(address, "Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE")
        self.assertEqual(name, "SOL / USDC")

    def test_no_stable_pool_is_none(self):
        payload = {"data": [{"attributes": {"name": "MONERO / SOL", "reserve_in_usd": "100", "address": "abc"}}]}
        self.assertIsNone(_pick_price_pool(payload))


class TestPriceHistoryFixtures(unittest.TestCase):
    def test_sol_usdc_pool_is_pass(self):
        candles = load("sol-usdc-pool-ohlcv-day-2026-12-07.json")["data"]["attributes"]["ohlcv_list"]
        status, detail = _assess_price_history(candles)
        self.assertEqual(status, "PASS")  # +0.21% in 24h
        self.assertIn("+0.2%", detail)

    def test_token_ohlcv_two_candles_is_pass(self):
        candles = load("wsol-ohlcv-day-2026-12-07.json")["data"]["attributes"]["ohlcv_list"]
        self.assertEqual(_assess_price_history(candles)[0], "PASS")

    def test_one_candle_is_unknown(self):
        self.assertEqual(_assess_price_history([[1, 2, 3, 4, 5, 6]])[0], "UNKNOWN")

    # Rule-logic tests (synthetic payloads, not API responses).
    def test_halved_in_a_day_is_fail(self):
        self.assertEqual(_assess_price_history([[1, 100, 100, 100, 100, 1], [2, 100, 100, 40, 49, 1]])[0], "FAIL")

    def test_big_drop_is_watch(self):
        self.assertEqual(_assess_price_history([[1, 100, 100, 100, 100, 1], [2, 100, 100, 60, 65, 1]])[0], "WATCH")

    def test_big_pump_is_watch(self):
        self.assertEqual(_assess_price_history([[1, 100, 100, 100, 100, 1], [2, 100, 200, 100, 160, 1]])[0], "WATCH")


class TestTradesFixtures(unittest.TestCase):
    def test_wsol_balanced_is_pass(self):
        status, detail = _assess_trades(load("wsol-trades-2026-12-07.json"))
        self.assertEqual(status, "PASS")  # 186 buys / 114 sells
        self.assertIn("300 recent trades", detail)

    def test_usdc_is_pass(self):
        self.assertEqual(_assess_trades(load("usdc-trades-2026-12-07.json"))[0], "PASS")

    # Rule-logic tests (synthetic payloads, not API responses).
    def test_no_trades_is_fail(self):
        self.assertEqual(_assess_trades({"data": []})[0], "FAIL")

    def test_heavy_selling_is_watch(self):
        payload = {"data": [{"attributes": {"kind": "sell"}}] * 9 + [{"attributes": {"kind": "buy"}}]}
        self.assertEqual(_assess_trades(payload)[0], "WATCH")


class TestCategoriesFixtures(unittest.TestCase):
    def test_wrapped_solana_is_pass(self):
        status, detail = _assess_categories(load("wrapped-solana-coin-2026-12-07.json"))
        self.assertEqual(status, "PASS")
        self.assertIn("Solana Ecosystem", detail)

    def test_usd_coin_is_pass(self):
        status, detail = _assess_categories(load("usd-coin-coin-2026-12-07.json"))
        self.assertEqual(status, "PASS")
        self.assertIn("Stablecoins", detail)
        self.assertIn("rank #4", detail)

    def test_no_coin_page_is_watch(self):
        self.assertEqual(_assess_categories(None)[0], "WATCH")


class TestHoneypotFixtures(unittest.TestCase):
    def test_wsol_is_pass(self):
        status, detail = _assess_honeypot(load("wsol-rugcheck-2026-12-07.json"))
        self.assertEqual(status, "PASS")
        self.assertIn("score 1", detail)

    def test_usdc_is_pass(self):
        self.assertEqual(_assess_honeypot(load("usdc-rugcheck-2026-12-07.json"))[0], "PASS")

    def test_no_report_is_unknown(self):
        self.assertEqual(_assess_honeypot(None)[0], "UNKNOWN")

    # Rule-logic tests (synthetic payloads, not API responses).
    def test_rugged_is_fail(self):
        self.assertEqual(_assess_honeypot({"rugged": True, "score_normalised": 90})[0], "FAIL")

    def test_danger_risk_is_fail(self):
        payload = {"rugged": False, "score_normalised": 10,
                   "risks": [{"name": "High holder concentration", "level": "danger"}]}
        self.assertEqual(_assess_honeypot(payload)[0], "FAIL")

    def test_warn_risk_is_watch(self):
        payload = {"rugged": False, "score_normalised": 10,
                   "risks": [{"name": "Low liquidity", "level": "warn"}]}
        self.assertEqual(_assess_honeypot(payload)[0], "WATCH")

    def test_high_score_is_watch(self):
        self.assertEqual(_assess_honeypot({"rugged": False, "score_normalised": 75, "risks": []})[0], "WATCH")


# -- offline end-to-end screen --------------------------------------

class FakeClient:
    """CoinGeckoClient stand-in serving captured fixtures."""

    def __init__(self, mint):
        self.mint = mint

    def _result(self, name):
        return CoinGeckoResult(ok=True, data=load(name), source_url=f"fixture://{name}")

    def get_token_info(self, mint):
        return self._result("wsol-token-info-2026-12-07.json" if mint == WSOL else "usdc-token-info-2026-12-07.json")

    def get_token_pools(self, mint):
        return self._result("wsol-pools-2026-12-07.json" if mint == WSOL else "usdc-pools-2026-12-07.json")

    def get_top_holders(self, mint):
        return self._result("wsol-top-holders-2026-12-07.json" if mint == WSOL else "usdc-top-holders-2026-12-07.json")

    def get_pool_ohlcv(self, pool_address, timeframe="day", limit=30):
        return self._result("sol-usdc-pool-ohlcv-day-2026-12-07.json")

    def get_token_ohlcv(self, mint, timeframe="day", limit=30):
        return self._result("wsol-ohlcv-day-2026-12-07.json" if mint == WSOL else "usdc-ohlcv-day-2026-12-07.json")

    def get_token_trades(self, mint):
        return self._result("wsol-trades-2026-12-07.json" if mint == WSOL else "usdc-trades-2026-12-07.json")

    def get_coin(self, coin_id):
        return self._result("wrapped-solana-coin-2026-12-07.json" if coin_id == "wrapped-solana" else "usd-coin-coin-2026-12-07.json")


def fake_rpc(mint):
    return mint_account("wsol-mint-account-2026-12-07.json" if mint == WSOL else "usdc-mint-account-2026-12-07.json")


def fake_rugcheck(mint):
    name = "wsol-rugcheck-2026-12-07.json" if mint == WSOL else "usdc-rugcheck-2026-12-07.json"
    return RugCheckResult(ok=True, data=load(name), source_url=f"fixture://{name}")


class TestScreenTokenOffline(unittest.TestCase):
    def test_wsol_all_checks_present_watch_on_holders(self):
        report = screen_token(WSOL, FakeClient(WSOL), rpc=fake_rpc, rugcheck=fake_rugcheck)
        self.assertEqual(set(report.checks), set(checks.CHECK_NAMES))
        self.assertEqual(report.checks["token_info"][0], "PASS")
        self.assertEqual(report.checks["mint_freeze_authority"][0], "PASS")
        self.assertEqual(report.checks["holder_concentration"][0], "WATCH")
        self.assertEqual(report.checks["liquidity"][0], "PASS")
        self.assertEqual(report.checks["price_history"][0], "PASS")
        self.assertEqual(report.checks["recent_trades"][0], "PASS")
        self.assertEqual(report.checks["categories_comparables"][0], "PASS")
        self.assertEqual(report.checks["honeypot"][0], "PASS")
        self.assertEqual(report.verdict, "WATCH")

    def test_usdc_watch_on_authorities(self):
        report = screen_token(USDC, FakeClient(USDC), rpc=fake_rpc, rugcheck=fake_rugcheck)
        self.assertEqual(set(report.checks), set(checks.CHECK_NAMES))
        self.assertEqual(report.checks["mint_freeze_authority"][0], "WATCH")
        self.assertEqual(report.checks["holder_concentration"][0], "PASS")
        self.assertEqual(report.verdict, "WATCH")

    def test_invalid_mint_is_avoid(self):
        report = screen_token("not-a-mint", FakeClient(WSOL), rpc=fake_rpc, rugcheck=fake_rugcheck)
        self.assertEqual(report.verdict, "AVOID")
        self.assertEqual(report.checks["token_info"][0], "FAIL")

    def test_failed_token_info_makes_categories_unknown_not_watch(self):
        """If token info fails, the coin id is unknown — categories must
        say UNKNOWN, not claim the token is unlisted (WATCH)."""

        class NoTokenInfoClient(FakeClient):
            def get_token_info(self, mint):
                return CoinGeckoResult(
                    ok=False, needs_key=True, error="401: needs an API key",
                    source_url="fixture://token-info-401",
                )

        report = screen_token(WSOL, NoTokenInfoClient(WSOL), rpc=fake_rpc, rugcheck=fake_rugcheck)
        self.assertEqual(report.checks["token_info"][0], "UNKNOWN")
        self.assertEqual(report.checks["categories_comparables"][0], "UNKNOWN")
        self.assertEqual(report.verdict, "WATCH")


if __name__ == "__main__":
    unittest.main()
