# Solana Safety Memo — `3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump`

**Verdict: AVOID**

**Gate: BLOCKED** — liquidity: deepest pool MGOAT / SOL holds $1 across 1 pool(s) — data: CoinGecko — very thin liquidity

## In plain words

Don't touch this one on current evidence. Ownership is heavily concentrated — a handful of wallets control most of the supply. The details below show exactly what failed.

## Why

- Ownership is heavily concentrated — a handful of wallets control most of the supply. (top 10 hold 100.0%, top holder 50.4% (LP) — data: CoinGecko — one holder controls a majority)
- There's almost no liquidity — selling could be very hard. (deepest pool MGOAT / SOL holds $1 across 1 pool(s) — data: CoinGecko — very thin liquidity)
- RugCheck flags this as a rug or a serious risk. (RugCheck score 40 — danger risk(s): Single holder ownership — data: RugCheck)
- We couldn't see recent price history. (price history missing — fewer than 2 daily candles from CoinGecko)
- It isn't listed on CoinGecko, so there's nothing to compare it against. (no CoinGecko coin page — unlisted, no categories or comparables)

## What would change this

- holder concentration: the top-10 holder share falling to 50% or below would clear this
- liquidity: the deepest pool holding $500k or more would clear this
- honeypot: a clean RugCheck report with no risks flagged would clear this
- price history: get the data — a calmer day — price move within 30% either way would let this check run
- categories comparables: a CoinGecko coin page with categories would clear this

## Checks

| Check | Status | Evidence | Source |
|---|---|---|---|
| token info | PASS | MoonGoat (MGOAT), 6 decimals, price $9.19358e-1, FDV $2 — data: CoinGecko | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump) |
| mint freeze authority | PASS | mint and freeze authorities renounced — data: Solana RPC | [link](https://api.mainnet-beta.solana.com) |
| holder concentration | FAIL | top 10 hold 100.0%, top holder 50.4% (LP) — data: CoinGecko — one holder controls a majority | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump/top_holders) |
| liquidity | FAIL | deepest pool MGOAT / SOL holds $1 across 1 pool(s) — data: CoinGecko — very thin liquidity | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump/pools?page=1) |
| price history | UNKNOWN | price history missing — fewer than 2 daily candles from CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump/ohlcv/day) |
| recent trades | PASS | 300 recent trades: 164 buys / 136 sells — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump/trades) |
| categories comparables | WATCH | no CoinGecko coin page — unlisted, no categories or comparables | — |
| honeypot | FAIL | RugCheck score 40 — danger risk(s): Single holder ownership — data: RugCheck | [link](https://api.rugcheck.xyz/v1/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump/report) |

## Sources

- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump
- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump/pools?page=1
- https://api.mainnet-beta.solana.com (getAccountInfo)
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump/top_holders
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump/ohlcv/day
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump/trades
- https://api.rugcheck.xyz/v1/tokens/3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump/report

_Data: CoinGecko API (api.coingecko.com) · Solana RPC (api.mainnet-beta.solana.com) · RugCheck (api.rugcheck.xyz) · Dec 9 memo generator — all 8 checks live._
