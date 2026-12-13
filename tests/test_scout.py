"""Dec 10 scout tests: new-pool parsing, dedupe, filters, brief grouping.

The canned new_pools payloads below are SHAPE tests: hand-built dicts
mirroring the CoinGecko new_pools response shape (data / attributes /
relationships / included). They are NOT claimed to be API responses.
Screening itself runs against the real Dec 7 fixtures via FakeClient.
"""

import json
import unittest
from pathlib import Path

from solana_safety.coingecko_client import CoinGeckoResult
from solana_safety.scout import (
    parse_new_pool,
    render_brief_json,
    render_brief_markdown,
    scout_new_pools,
)
from test_checks_port import USDC, WSOL, FakeClient, fake_rpc, fake_rugcheck

UNKNOWN_MINT = "11111111111111111111111111111111"


def pool_entry(mint, symbol, reserve, created="2026-12-07T10:00:00Z", name=None):
    return {
        "id": f"solana_pool_{mint[:6]}",
        "type": "pool",
        "attributes": {
            "address": f"pooladdr_{mint[:6]}",
            "name": name or f"{symbol} / SOL",
            "reserve_in_usd": str(reserve),
            "pool_created_at": created,
        },
        "relationships": {
            "base_token": {"data": {"id": f"solana_{mint}", "type": "token"}},
            "quote_token": {"data": {"id": f"solana_{WSOL}", "type": "token"}},
        },
    }


def included_token(mint, symbol):
    return {
        "id": f"solana_{mint}",
        "type": "token",
        "attributes": {"symbol": symbol, "name": symbol},
    }


def new_pools_payload(entries, included):
    return {"data": entries, "included": included}


class FakeScoutClient(FakeClient):
    """FakeClient + get_new_pools, with 404 token info for unknown mints."""

    def __init__(self, mint, pools_payload):
        super().__init__(mint)
        self.pools_payload = pools_payload

    def get_new_pools(self, page=1):
        return CoinGeckoResult(ok=True, data=self.pools_payload, source_url="fixture://new-pools")

    def get_token_info(self, mint):
        if mint in (WSOL, USDC):
            return super().get_token_info(mint)
        return CoinGeckoResult(ok=False, status_code=404, error="HTTP 404: token not found",
                               source_url="fixture://token-info-404")


class FailingPoolsClient(FakeScoutClient):
    def get_new_pools(self, page=1):
        return CoinGeckoResult(ok=False, needs_key=True, error="401: needs an API key",
                               source_url="fixture://new-pools-401")


class TestParseNewPool(unittest.TestCase):
    def test_mint_and_symbol_from_included(self):
        parsed = parse_new_pool(
            pool_entry(WSOL, "SOL", 1500000),
            {f"solana_{WSOL}": included_token(WSOL, "SOL")},
        )
        assert parsed is not None
        self.assertEqual(parsed.mint, WSOL)
        self.assertEqual(parsed.symbol, "SOL")
        self.assertEqual(parsed.reserve_usd, 1500000.0)
        self.assertEqual(parsed.pool_created_at, "2026-12-07T10:00:00Z")

    def test_symbol_falls_back_to_pool_name(self):
        parsed = parse_new_pool(pool_entry(WSOL, "SOL", 100), {})
        assert parsed is not None
        self.assertEqual(parsed.symbol, "SOL")

    def test_missing_base_token_is_none(self):
        entry = pool_entry(WSOL, "SOL", 100)
        entry["relationships"]["base_token"]["data"]["id"] = "ethereum_0xabc"
        self.assertIsNone(parse_new_pool(entry, {}))

    def test_bad_reserve_is_none_not_zero(self):
        # Dot pre-submission review, Dec 13: a garbled reserve is "not
        # reported" (None), never an invented $0.00.
        entry = pool_entry(WSOL, "SOL", "not-a-number")
        parsed = parse_new_pool(entry, {})
        assert parsed is not None
        self.assertIsNone(parsed.reserve_usd)

    def test_missing_reserve_is_none(self):
        entry = pool_entry(WSOL, "SOL", 100)
        del entry["attributes"]["reserve_in_usd"]
        parsed = parse_new_pool(entry, {})
        assert parsed is not None
        self.assertIsNone(parsed.reserve_usd)

    def test_real_new_pools_fixture_parses(self):
        """Real new_pools response captured Dec 7, 2026 (keyless). The
        response carries no `included` tokens, so symbols fall back
        to the pool name."""
        fixture = json.loads(
            (Path(__file__).resolve().parent / "fixtures" / "new-pools-2026-12-07.json").read_text()
        )
        parsed = [parse_new_pool(p, {}) for p in fixture["data"]]
        self.assertEqual(len(parsed), 20)
        self.assertTrue(all(p is not None for p in parsed))
        first = parsed[0]
        assert first is not None
        self.assertEqual(first.mint, "BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump")
        self.assertEqual(first.symbol, "OUTPACING")
        self.assertAlmostEqual(first.reserve_usd, 4917.2337, places=2)
        self.assertEqual(first.pool_created_at, "2026-12-07T17:00:36Z")


class TestScoutOrchestration(unittest.TestCase):
    def _payload(self):
        return new_pools_payload(
            [
                pool_entry(WSOL, "SOL", 1500000),
                pool_entry(WSOL, "SOL", 1400000),  # duplicate mint
                pool_entry(USDC, "USDC", 900000),
                pool_entry(UNKNOWN_MINT, "NOPE", 500),
            ],
            [
                included_token(WSOL, "SOL"),
                included_token(USDC, "USDC"),
                included_token(UNKNOWN_MINT, "NOPE"),
            ],
        )

    def test_dedupes_same_mint(self):
        brief = scout_new_pools(FakeScoutClient(WSOL, self._payload()), rpc=fake_rpc, rugcheck=fake_rugcheck)
        self.assertEqual(brief.pools_seen, 4)
        self.assertEqual(brief.tokens_screened, 3)
        self.assertEqual(len(brief.entries), 3)

    def test_min_liquidity_filter_skips_thin_pool(self):
        brief = scout_new_pools(
            FakeScoutClient(WSOL, self._payload()),
            min_liquidity_usd=1000,
            rpc=fake_rpc,
            rugcheck=fake_rugcheck,
        )
        self.assertEqual(brief.tokens_screened, 2)
        self.assertNotIn(UNKNOWN_MINT, [e.pool.mint for e in brief.entries])

    def test_limit_is_respected(self):
        brief = scout_new_pools(
            FakeScoutClient(WSOL, self._payload()), limit=1, rpc=fake_rpc, rugcheck=fake_rugcheck
        )
        self.assertEqual(brief.tokens_screened, 1)
        self.assertEqual(brief.entries[0].pool.mint, WSOL)

    def test_unknown_mint_is_avoid(self):
        brief = scout_new_pools(FakeScoutClient(WSOL, self._payload()), rpc=fake_rpc, rugcheck=fake_rugcheck)
        by_mint = {e.pool.mint: e.report.verdict for e in brief.entries}
        self.assertEqual(by_mint[UNKNOWN_MINT], "AVOID")
        self.assertEqual(by_mint[WSOL], "WATCH")
        self.assertEqual(by_mint[USDC], "WATCH")

    def test_new_pools_failure_is_reported_not_raised(self):
        brief = scout_new_pools(FailingPoolsClient(WSOL, self._payload()))
        self.assertIsNotNone(brief.error)
        self.assertEqual(brief.tokens_screened, 0)
        self.assertIn("failed", render_brief_markdown(brief).lower())


class TestBriefRendering(unittest.TestCase):
    def _brief(self):
        return scout_new_pools(
            FakeScoutClient(WSOL, new_pools_payload(
                [pool_entry(WSOL, "SOL", 1500000), pool_entry(UNKNOWN_MINT, "NOPE", 500)],
                [included_token(WSOL, "SOL"), included_token(UNKNOWN_MINT, "NOPE")],
            )),
            rpc=fake_rpc,
            rugcheck=fake_rugcheck,
        )

    def test_markdown_groups_avoid_before_watch(self):
        text = render_brief_markdown(self._brief())
        self.assertIn("## Avoid (1)", text)
        self.assertIn("## Watch (1)", text)
        self.assertLess(text.index("## Avoid"), text.index("## Watch"))
        self.assertIn("NOPE", text)
        self.assertIn("Don't touch this one", text)
        self.assertIn("small number of wallets", text)
        self.assertIn("Daily brief — screens only", text)

    def test_json_shape(self):
        out = render_brief_json(self._brief())
        self.assertEqual(out["tokens_screened"], 2)
        self.assertEqual(out["pools_seen"], 2)
        self.assertEqual(out["entries"][0]["verdict"], "WATCH")
        self.assertEqual(out["entries"][1]["verdict"], "AVOID")
        self.assertEqual(out["entries"][1]["gate"], "BLOCKED")
        self.assertIn("plain_summary", out["entries"][0])
        self.assertIn("checks", out["entries"][0])


if __name__ == "__main__":
    unittest.main()
