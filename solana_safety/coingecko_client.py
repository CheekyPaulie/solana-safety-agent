"""Thin CoinGecko client (stdlib only, no SDK).

Why urllib and not the official `coingecko_sdk`: the SDK refuses keyless
calls entirely, and this scaffold must run today on the public tier with
no key. When a key is set, the right header is sent (demo vs pro). A 401
is surfaced as "needs key" instead of crashing, so a check that needs
keyed data reports UNKNOWN with the reason — never a fabricated value.

Keyless boundary, verified live Dec 7, 2026 (see docs/COINGECKO_SETUP.md):
  works keyless: token info, new pools, coins/{id}
  401 keyless:   token pools, single pool, pool OHLCV, pool trades,
                 top holders, simple token price
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from . import config


@dataclass
class CoinGeckoResult:
    """One API call's outcome. `needs_key` means: this endpoint answered
    401 on the keyless tier — the data exists, we just need a key.
    `status_code` is the HTTP status (200 on success); checks use it to
    tell a 404 ("no coverage for this token") apart from other errors."""

    ok: bool
    data: dict | list | None = None
    error: str | None = None
    needs_key: bool = False
    source_url: str = ""
    status_code: int | None = None


class CoinGeckoClient:
    """Minimal client over the CoinGecko REST + Onchain (Dex) API."""

    def __init__(self, base_url: str | None = None, timeout: int = 30) -> None:
        self.base_url = (base_url or config.base_url()).rstrip("/")
        self.timeout = timeout

    # -- transport ----------------------------------------------------
    def _get(self, path: str, params: dict | None = None) -> CoinGeckoResult:
        url = f"{self.base_url}{path}"
        if params:
            query = "&".join(f"{k}={v}" for k, v in params.items())
            url = f"{url}?{query}"
        headers = {
            "Accept": "application/json",
            "User-Agent": "solana-safety-agent/0.1 (Long Tail hackathon)",
        }
        key_header = config.api_key_header()
        if key_header:
            headers[key_header[0]] = key_header[1]
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return CoinGeckoResult(
                    ok=True,
                    data=json.loads(resp.read().decode("utf-8")),
                    source_url=url,
                    status_code=resp.status,
                )
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:300]
            if exc.code == 401:
                # Same 401 for two cases: the endpoint needs a key, or
                # the keyless per-minute quota is exhausted (verified
                # Dec 7: ~10 keyless calls/min, then 401 until reset).
                return CoinGeckoResult(
                    ok=False,
                    needs_key=True,
                    error=(
                        "401: needs an API key, or the keyless "
                        f"per-minute quota is exhausted. {body}"
                    ),
                    source_url=url,
                    status_code=exc.code,
                )
            if exc.code == 429:
                return CoinGeckoResult(
                    ok=False,
                    error=f"429: rate limited by CoinGecko. {body}",
                    source_url=url,
                    status_code=exc.code,
                )
            return CoinGeckoResult(
                ok=False,
                error=f"HTTP {exc.code}: {body}",
                source_url=url,
                status_code=exc.code,
            )
        except urllib.error.URLError as exc:
            return CoinGeckoResult(
                ok=False, error=f"network error: {exc.reason}", source_url=url
            )

    # -- endpoints ----------------------------------------------------
    def ping(self) -> CoinGeckoResult:
        return self._get("/ping")

    def get_token_info(self, mint: str) -> CoinGeckoResult:
        """Onchain token info. Works keyless."""
        return self._get(f"/onchain/networks/{config.SOLANA_NETWORK_ID}/tokens/{mint}")

    def get_coin(self, coin_id: str) -> CoinGeckoResult:
        """Classic coins/{id}. Works keyless."""
        return self._get(
            f"/coins/{coin_id}",
            {
                "localization": "false",
                "tickers": "false",
                "community_data": "false",
                "developer_data": "false",
            },
        )

    def get_new_pools(self, page: int = 1) -> CoinGeckoResult:
        """New pools on Solana. Works keyless."""
        return self._get(
            f"/onchain/networks/{config.SOLANA_NETWORK_ID}/new_pools",
            {"page": page},
        )

    def get_token_pools(self, mint: str, page: int = 1) -> CoinGeckoResult:
        """Pools for a token. 401 keyless — needs a key."""
        return self._get(
            f"/onchain/networks/{config.SOLANA_NETWORK_ID}/tokens/{mint}/pools",
            {"page": page},
        )

    def get_pool(self, pool_address: str) -> CoinGeckoResult:
        """Single pool, by pool ADDRESS (attributes.address), not the
        solana_... id — the id 404s. 401 keyless — needs a key."""
        return self._get(
            f"/onchain/networks/{config.SOLANA_NETWORK_ID}/pools/{pool_address}"
        )

    def get_pool_ohlcv(
        self, pool_address: str, timeframe: str = "day", limit: int = 30
    ) -> CoinGeckoResult:
        """Pool OHLCV by pool ADDRESS (see get_pool). 401 keyless."""
        return self._get(
            f"/onchain/networks/{config.SOLANA_NETWORK_ID}/pools/{pool_address}/ohlcv/{timeframe}",
            {"aggregate": 1, "limit": limit},
        )

    def get_pool_trades(self, pool_address: str) -> CoinGeckoResult:
        """Recent pool trades, by pool ADDRESS (see get_pool).
        401 keyless — needs a key."""
        return self._get(
            f"/onchain/networks/{config.SOLANA_NETWORK_ID}/pools/{pool_address}/trades"
        )

    def get_token_ohlcv(
        self, mint: str, timeframe: str = "day", limit: int = 30
    ) -> CoinGeckoResult:
        """Token OHLCV from its most liquid pool. 401 keyless — needs
        a key. Note: for WSOL the "most liquid pool" is a 2-day-old
        memecoin pool, so price_history prefers a stable-pair pool's
        OHLCV and uses this only as a fallback."""
        return self._get(
            f"/onchain/networks/{config.SOLANA_NETWORK_ID}/tokens/{mint}/ohlcv/{timeframe}",
            {"aggregate": 1, "limit": limit},
        )

    def get_token_trades(self, mint: str) -> CoinGeckoResult:
        """Recent trades across all of a token's pools (last 300).
        401 keyless — needs a key."""
        return self._get(
            f"/onchain/networks/{config.SOLANA_NETWORK_ID}/tokens/{mint}/trades"
        )

    def get_top_holders(self, mint: str) -> CoinGeckoResult:
        """Top token holders. 401 keyless — needs a key."""
        return self._get(
            f"/onchain/networks/{config.SOLANA_NETWORK_ID}/tokens/{mint}/top_holders"
        )

    def get_token_price(self, mint: str) -> CoinGeckoResult:
        """Simple token price. 401 keyless — needs a key."""
        return self._get(
            f"/onchain/simple/networks/{config.SOLANA_NETWORK_ID}/token_price/{mint}"
        )
