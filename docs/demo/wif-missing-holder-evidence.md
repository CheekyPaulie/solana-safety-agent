# WIF evidence replay: one unavailable check

**Replay prepared Dec. 15, 2026** · **Base snapshot captured Dec. 10, 2026** · **Illustrative replay, not a live scan**

**Expected decision: WATCH / HELD.** Seven recorded checks passed. Holder concentration is deliberately marked **UNKNOWN** to illustrate unavailable evidence. That does not mean holders were concentrated or that CoinGecko was down. The original record is unchanged.

| Check | Replay status | Evidence provenance |
| --- | --- | --- |
| token info | PASS | [Source](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm) from the captured memo |
| mint freeze authority | PASS | [Source](https://api.mainnet-beta.solana.com) from the captured memo |
| holder concentration | UNKNOWN | Withheld for this replay; no holder conclusion |
| liquidity | PASS | [Source](https://pro-api.coingecko.com/api/v3/onchain/networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/pools) from the captured memo |
| price history | PASS | [Source](https://api.coingecko.com/api/v3/onchain/networks/solana/pools/CN8M75cH57DuZNzW5wSUpTXtMrSfXBFScJoQxVCgAXes/ohlcv/day) from the captured memo |
| recent trades | PASS | [Source](https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/trades) from the captured memo |
| categories comparables | PASS | [Source](https://api.coingecko.com/api/v3/coins/dogwifcoin) from the captured memo |
| honeypot | PASS | [Source](https://api.rugcheck.xyz/v1/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/report) from the captured memo |

**What would change the decision?** Obtain a valid holder distribution for the same mint and check it against the agent's policy. If it passes and all seven other checks are still valid, the gate can pass. If the holder check fails, the gate blocks. No UNKNOWN is counted as PASS.

[Original full WIF memo](../safe-demo-2026-12-10/wif-memo.md) · [Gate implementation](../../solana_safety/gate.py)

_Data in the original snapshot: CoinGecko API (api.coingecko.com), Solana RPC, and RugCheck. Screen result is not a guarantee of token safety._
