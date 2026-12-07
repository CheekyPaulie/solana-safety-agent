# Test fixtures — real captured CoinGecko responses

These are **real responses captured live Dec 7, 2026** through the keyed
CoinGecko helper (`custom.coingecko`, Pro API, Analyst plan). They exist
so the Dec 8 port's tests can run offline against true response shapes —
not invented data.

- `wsol-token-info-2026-12-07.json` — onchain token info, Wrapped SOL
- `usdc-token-info-2026-12-07.json` — onchain token info, USD Coin (Solana)
- `wsol-pools-2026-12-07.json` — pools for Wrapped SOL (20 pools, as returned)

Rules:

- Prices and figures are **as of capture**. Never present them as
  current; Dec 11 re-checks everything live.
- Do not edit the captured payloads. If a response shape changes,
  capture a new dated file instead.
- No keys in these files — responses only.
