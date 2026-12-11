# Solana Safety Memo — `EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm`

**Verdict: SAFE**

**Gate: APPROVED** — all 8 checks passed

## In plain words

Looks clean. Every check passed — the token is listed, liquid, spread out, and shows no rug signals. Still do your own research: a clean memo is a snapshot, not a guarantee.

## Why

- All 8 checks passed — see the table below for the evidence.

## What would change this

- Re-check if the token's liquidity, holders, or authorities change — a new mint authority or a big holder sell-off would change this verdict.

## Checks

| Check | Status | Evidence | Source |
|---|---|---|---|
| token info | PASS | dogwifhat ($WIF), 6 decimals, price $0.118478, FDV $118,340,410 — data: CoinGecko | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm) |
| mint freeze authority | PASS | mint and freeze authorities renounced — data: Solana RPC | [link](https://api.mainnet-beta.solana.com) |
| holder concentration | PASS | top 10 hold 44.9%, top holder 17.6% — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/top_holders) |
| liquidity | PASS | deepest pool $WIF / SOL holds $3,355,384 across 20 pool(s) — data: CoinGecko | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/pools) |
| price history | PASS | 24h change +2.0% over 30 daily candle(s) — pool $WIF / USDC — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/pools/CN8M75cH57DuZNzW5wSUpTXtMrSfXBFScJoQxVCgAXes/ohlcv/day) |
| recent trades | PASS | 300 recent trades: 163 buys / 137 sells — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/trades) |
| categories comparables | PASS | listed on CoinGecko — categories: Solana Ecosystem, Meme, Dog-Themed — market-cap rank #200 — data: CoinGecko | [link](https://api.coingecko.com/api/v3/coins/dogwifcoin) |
| honeypot | PASS | RugCheck score 1, no risks flagged — data: RugCheck | [link](https://api.rugcheck.xyz/v1/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/report) |

## Sources

- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm
- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/pools
- https://api.mainnet-beta.solana.com (getAccountInfo)
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/top_holders
- https://api.coingecko.com/api/v3/onchain/networks/solana/pools/CN8M75cH57DuZNzW5wSUpTXtMrSfXBFScJoQxVCgAXes/ohlcv/day
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/trades
- https://api.coingecko.com/api/v3/coins/dogwifcoin
- https://api.rugcheck.xyz/v1/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/report

_Data: CoinGecko API (api.coingecko.com) · Solana RPC (api.mainnet-beta.solana.com) · RugCheck (api.rugcheck.xyz) · Dec 9 memo generator — all 8 checks live._
