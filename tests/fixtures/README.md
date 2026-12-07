# Test fixtures — real captured responses

These are **real responses captured live Dec 7, 2026** — CoinGecko
through the keyed helper (`custom.coingecko`, Pro API, Analyst plan),
Solana RPC and RugCheck keyless. They exist so the Dec 8 port's tests
can run offline against true response shapes — not invented data.

CoinGecko (WSOL / USDC):
- `wsol-token-info-2026-12-07.json`, `usdc-token-info-2026-12-07.json` — onchain token info
- `wsol-pools-2026-12-07.json`, `usdc-pools-2026-12-07.json` — pools (20 each, as returned)
- `wsol-top-holders-2026-12-07.json`, `usdc-top-holders-2026-12-07.json` — top 10 holders
- `wsol-ohlcv-day-2026-12-07.json`, `usdc-ohlcv-day-2026-12-07.json` — token OHLCV, day candles
- `sol-usdc-pool-ohlcv-day-2026-12-07.json` — pool OHLCV (SOL/USDC pool, by address), 30 day candles
- `wsol-trades-2026-12-07.json`, `usdc-trades-2026-12-07.json` — recent trades (300 each)
- `wrapped-solana-coin-2026-12-07.json`, `usd-coin-coin-2026-12-07.json` — coins/{id} pages

Solana RPC (`getAccountInfo`, base64 mint account):
- `wsol-mint-account-2026-12-07.json`, `usdc-mint-account-2026-12-07.json`

RugCheck reports:
- `wsol-rugcheck-2026-12-07.json`, `usdc-rugcheck-2026-12-07.json`

Notes:
- The token-level OHLCV for WSOL returns only 2 daily candles — its
  "most liquid pool" is a 2-day-old memecoin pool. Price history
  therefore prefers the deepest stable-pair pool's OHLCV (see
  `_pick_price_pool`); the token endpoint is only a fallback.
- The pool-level OHLCV/trades endpoints take the pool ADDRESS
  (`attributes.address`), not the `solana_...` id — the id 404s.

Rules:

- Prices and figures are **as of capture**. Never present them as
  current; Dec 11 re-checks everything live.
- Do not edit the captured payloads. If a response shape changes,
  capture a new dated file instead.
- No keys in these files — responses only.
