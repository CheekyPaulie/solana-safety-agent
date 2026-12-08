# Solana Safety Memo — `So11111111111111111111111111111111111111112`

**Verdict: WATCH**

**Gate: HELD** — holder concentration: top 10 hold 59.1%, top holder 30.4% (LP) — data: CoinGecko — concentrated

## In plain words

Mostly fine, but something needs a closer look. A small number of wallets hold a big share of the supply, so a few sellers could move the price a lot. Treat it with caution until that clears up.

## Why

- A small number of wallets hold a big share of the supply, so a few sellers could move the price a lot. (top 10 hold 59.1%, top holder 30.4% (LP) — data: CoinGecko — concentrated)

## What would change this

- holder concentration: the top-10 holder share falling to 50% or below would clear this

## Checks

| Check | Status | Evidence | Source |
|---|---|---|---|
| token info | PASS | Wrapped SOL (SOL), 9 decimals, price $58.7889, FDV $815,571,757 — data: CoinGecko | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112) |
| mint freeze authority | PASS | mint and freeze authorities renounced — data: Solana RPC | [link](https://api.mainnet-beta.solana.com) |
| holder concentration | WATCH | top 10 hold 59.1%, top holder 30.4% (LP) — data: CoinGecko — concentrated | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/top_holders) |
| liquidity | PASS | deepest pool MONERO / SOL holds $1,876,672,737 across 20 pool(s) — data: CoinGecko | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/pools?page=1) |
| price history | PASS | 24h change -1.2% over 30 daily candle(s) — pool SOL / USDC — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE/ohlcv/day) |
| recent trades | PASS | 300 recent trades: 157 buys / 143 sells — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/trades) |
| categories comparables | PASS | listed on CoinGecko — categories: Crypto-Backed Tokens, Wrapped-Tokens, Solana Ecosystem — data: CoinGecko | [link](https://api.coingecko.com/api/v3/coins/wrapped-solana) |
| honeypot | PASS | RugCheck score 1, no risks flagged — data: RugCheck | [link](https://api.rugcheck.xyz/v1/tokens/So11111111111111111111111111111111111111112/report) |

## Sources

- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112
- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/pools?page=1
- https://api.mainnet-beta.solana.com (getAccountInfo)
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/top_holders
- https://api.coingecko.com/api/v3/onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE/ohlcv/day
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/trades
- https://api.coingecko.com/api/v3/coins/wrapped-solana
- https://api.rugcheck.xyz/v1/tokens/So11111111111111111111111111111111111111112/report

_Data: CoinGecko API (api.coingecko.com) · Solana RPC (api.mainnet-beta.solana.com) · RugCheck (api.rugcheck.xyz) · Dec 9 memo generator — all 8 checks live._
