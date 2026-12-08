# Solana Safety Memo — `BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump`

**Verdict: AVOID**

**Gate: BLOCKED** — liquidity: deepest pool OUTPACING / PLTRx holds $2,497 across 1 pool(s) — data: CoinGecko — very thin liquidity

## In plain words

Don't touch this one on current evidence. Ownership is heavily concentrated — a handful of wallets control most of the supply. The details below show exactly what failed.

## Why

- Ownership is heavily concentrated — a handful of wallets control most of the supply. (top 10 hold 100.0%, top holder 100.0% (LP) — data: CoinGecko — one holder controls a majority)
- There's almost no liquidity — selling could be very hard. (deepest pool OUTPACING / PLTRx holds $2,497 across 1 pool(s) — data: CoinGecko — very thin liquidity)
- We couldn't see recent price history. (price history missing — fewer than 2 daily candles from CoinGecko)
- It isn't listed on CoinGecko, so there's nothing to compare it against. (no CoinGecko coin page — unlisted, no categories or comparables)

## What would change this

- holder concentration: the top-10 holder share falling to 50% or below would clear this
- liquidity: the deepest pool holding $500k or more would clear this
- price history: get the data — a calmer day — price move within 30% either way would let this check run
- categories comparables: a CoinGecko coin page with categories would clear this

## Checks

| Check | Status | Evidence | Source |
|---|---|---|---|
| token info | PASS | Outpacing The Frontier (OUTPACING), 6 decimals, price $3.22762e-06, FDV $3,228 — data: CoinGecko | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump) |
| mint freeze authority | PASS | mint and freeze authorities renounced — data: Solana RPC | [link](https://api.mainnet-beta.solana.com) |
| holder concentration | FAIL | top 10 hold 100.0%, top holder 100.0% (LP) — data: CoinGecko — one holder controls a majority | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump/top_holders) |
| liquidity | FAIL | deepest pool OUTPACING / PLTRx holds $2,497 across 1 pool(s) — data: CoinGecko — very thin liquidity | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump/pools?page=1) |
| price history | UNKNOWN | price history missing — fewer than 2 daily candles from CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump/ohlcv/day) |
| recent trades | PASS | 124 recent trades: 58 buys / 66 sells — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump/trades) |
| categories comparables | WATCH | no CoinGecko coin page — unlisted, no categories or comparables | — |
| honeypot | PASS | RugCheck score 1, no risks flagged — data: RugCheck | [link](https://api.rugcheck.xyz/v1/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump/report) |

## Sources

- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump
- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump/pools?page=1
- https://api.mainnet-beta.solana.com (getAccountInfo)
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump/top_holders
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump/ohlcv/day
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump/trades
- https://api.rugcheck.xyz/v1/tokens/BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump/report

_Data: CoinGecko API (api.coingecko.com) · Solana RPC (api.mainnet-beta.solana.com) · RugCheck (api.rugcheck.xyz) · Dec 9 memo generator — all 8 checks live._
