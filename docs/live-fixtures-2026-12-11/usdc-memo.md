# Solana Safety Memo — `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`

**Verdict: WATCH**

**Gate: HELD** — mint freeze authority: mint authority still held — supply can grow; freeze authority still held — accounts can be frozen — data: Solana RPC

## In plain words

Mostly fine, but something needs a closer look. Someone still holds the power to mint new tokens or freeze accounts. Treat it with caution until that clears up.

## Why

- Someone still holds the power to mint new tokens or freeze accounts. (mint authority still held — supply can grow; freeze authority still held — accounts can be frozen — data: Solana RPC)

## What would change this

- mint freeze authority: the mint and freeze authorities being renounced would clear this

## Checks

| Check | Status | Evidence | Source |
|---|---|---|---|
| token info | PASS | USD Coin (USDC), 6 decimals, price $0.99851, FDV $8,278,945,586 — data: CoinGecko | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v) |
| mint freeze authority | WATCH | mint authority still held — supply can grow; freeze authority still held — accounts can be frozen — data: Solana RPC | [link](https://api.mainnet-beta.solana.com) |
| holder concentration | PASS | top 10 hold 39.2%, top holder 14.6% — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v/top_holders) |
| liquidity | PASS | deepest pool GRAM / USDC holds $9,820,887,595 across 20 pool(s) — data: CoinGecko | [link](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v/pools?page=1) |
| price history | PASS | 24h change -0.1% over 8 daily candle(s) — pool GRAM / USDC — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/pools/6fYS7zGwvUX8sPj2tjPkhkoMNESCuzMa3xMP6mZ3KsqL/ohlcv/day) |
| recent trades | PASS | 300 recent trades: 149 buys / 151 sells — data: CoinGecko | [link](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v/trades) |
| categories comparables | PASS | listed on CoinGecko — categories: Stablecoins, USD Stablecoin, Solana Ecosystem — market-cap rank #4 — data: CoinGecko | [link](https://api.coingecko.com/api/v3/coins/usd-coin) |
| honeypot | PASS | RugCheck score 1, no risks flagged — data: RugCheck | [link](https://api.rugcheck.xyz/v1/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v/report) |

## Sources

- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v
- https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v/pools?page=1
- https://api.mainnet-beta.solana.com (getAccountInfo)
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v/top_holders
- https://api.coingecko.com/api/v3/onchain/networks/solana/pools/6fYS7zGwvUX8sPj2tjPkhkoMNESCuzMa3xMP6mZ3KsqL/ohlcv/day
- https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v/trades
- https://api.coingecko.com/api/v3/coins/usd-coin
- https://api.rugcheck.xyz/v1/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v/report

_Data: CoinGecko API (api.coingecko.com) · Solana RPC (api.mainnet-beta.solana.com) · RugCheck (api.rugcheck.xyz) · Dec 9 memo generator — all 8 checks live._
