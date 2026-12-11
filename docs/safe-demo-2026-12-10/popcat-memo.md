# Solana Safety Memo — `7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr`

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
| token info | PASS | POPCAT (POPCAT), 9 decimals, price $0.0241228, FDV $23,638,676 — data: CoinGecko | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr) |
| mint freeze authority | PASS | mint and freeze authorities renounced — data: Solana RPC | [link](https://api.mainnet-beta.solana.com) |
| holder concentration | PASS | top 10 hold 41.7%, top holder 16.8% — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr/top_holders) |
| liquidity | PASS | deepest pool POPCAT / SOL holds $1,960,420 across 20 pool(s) — data: CoinGecko | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr/pools) |
| price history | PASS | 24h change -5.3% over 30 daily candle(s) — pool POPCAT / USDC — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/pools/HBS7a3br8GMMWuqVa7VB3SMFa7xVi1tSFdoF5w4ZZ3kS/ohlcv/day) |
| recent trades | PASS | 300 recent trades: 174 buys / 126 sells — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr/trades) |
| categories comparables | PASS | listed on CoinGecko — categories: Solana Ecosystem, Meme, Solana Meme — market-cap rank #624 — data: CoinGecko | [link](https://api.coingecko.com/api/v3/coins/popcat) |
| honeypot | PASS | RugCheck score 1, no risks flagged — data: RugCheck | [link](https://api.rugcheck.xyz/v1/tokens/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr/report) |

## Sources

- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr
- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr/pools
- https://api.mainnet-beta.solana.com (getAccountInfo)
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr/top_holders
- https://api.coingecko.com/api/v3/onchain/networks/solana/pools/HBS7a3br8GMMWuqVa7VB3SMFa7xVi1tSFdoF5w4ZZ3kS/ohlcv/day
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr/trades
- https://api.coingecko.com/api/v3/coins/popcat
- https://api.rugcheck.xyz/v1/tokens/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr/report

_Data: CoinGecko API (api.coingecko.com) · Solana RPC (api.mainnet-beta.solana.com) · RugCheck (api.rugcheck.xyz) · Dec 9 memo generator — all 8 checks live._
