# Dec 11 live fixtures — results (run Dec 8, 2026 on Paul's PC)

Run: `bash scripts/run-live-fixtures.sh`, 2026-12-08 11:13 ET, Git Bash.
Key loaded, tier pro, Python 3.12.10, RPC api.mainnet-beta.solana.com.
Commit recorded as "not a git checkout" (run from the ZIP download,
no .git — expected). Key never recorded.
Raw outputs: the files in this folder (4 memos + scout brief,
.md + .json each, written from single runs via `agent.py --save`).
.md and .json agree on verdict/gate in all four memos (verified).

## WSOL — WATCH / HELD (expected WATCH)

7 PASS, 1 WATCH. No UNKNOWNs — the key answered every keyed check.
- Holders WATCH: top 10 59.1%, top holder 30.4% (LP). Fixture Dec 7: 59.64%.
- Price $58.7889, FDV $815,571,757. Deepest pool MONERO/SOL $1.88B.
- 24h -1.2% over 30 candles (SOL/USDC pool). Trades 157 buys / 143 sells.
- Mint/freeze renounced, RugCheck score 1, categories present.

## USDC — WATCH / HELD (expected WATCH)

7 PASS, 1 WATCH. No UNKNOWNs.
- Mint/freeze WATCH: both authorities still held.
- Holders PASS: top 10 39.2%, top holder 14.6%. Fixture Dec 7: 42.44%.
- Price $0.99851, FDV $8,278,945,586. Deepest pool GRAM/USDC $9.82B.
- 24h -0.1% over 8 candles. Trades 149 buys / 151 sells. Rank #4.

## MGOAT — AVOID / BLOCKED (expected AVOID)

3 FAILs (holders, liquidity, honeypot), 1 UNKNOWN, 1 WATCH.
- Holders FAIL: top 10 100.0%, top holder 50.4% (LP).
- Liquidity FAIL: deepest pool MGOAT/SOL holds **$1** (was $1,163 Dec 7 —
  nearly drained in a day).
- Honeypot FAIL: RugCheck score **40** (was 65 Dec 7), danger risk
  "Single holder ownership". The Dec 7 "Creator history of rugged
  tokens" danger is gone from the report — live RugCheck data moved,
  the agent still fails on the remaining danger.
- Price history UNKNOWN (<2 candles), categories WATCH (unlisted).
- Token info PASS but FDV $2 at price $0.919 — a CoinGecko data quirk
  for a dead token (implied supply ~2). The agent reports it as-is;
  the decisive evidence is the $1 reserve + danger risk, not the price.

## OUTPACING — AVOID / BLOCKED (expected AVOID on liquidity alone)

Control worked as designed: AVOID, but honeypot PASS (score 1, no risks)
— unlike MGOAT. 2 FAILs, 1 UNKNOWN, 1 WATCH.
- Holders FAIL: top 10 100.0%, single top holder 100.0% (LP) — more
  concentrated than expected (Dec 7 expectation was liquidity-only).
- Liquidity FAIL: deepest pool OUTPACING/PLTRx holds $2,497 (was $4,917).
- Price history UNKNOWN, categories WATCH. Trades 124 (58 buys / 66 sells).

## Scout brief — 5 tokens screened from 20 pools, all AVOID / BLOCKED

All five failed liquidity (reserves $328–$3,985, all under the $50K bar);
all five had holders + price history UNKNOWN (too new for either).
Honeypot discriminated: FAIL on 2 (🚀, HOHO), WATCH on 1 (FIGHT),
PASS on 2 (Agents, 猫).

| Token | Reserve | FAIL | Honeypot |
| --- | --- | --- | --- |
| Agents | $1,330 | liquidity | PASS |
| 🚀 | $3,985 | liquidity, honeypot | FAIL |
| FIGHT | $1,306 | liquidity | WATCH |
| HOHO | $328 | liquidity, honeypot | FAIL |
| 猫 | $1,362 | liquidity | PASS |

## Open question — still unresolved

No known-good token reached SAFE: WSOL and USDC are both WATCH for
real, stated reasons. The demo shows a WATCH memo honestly, or a
different known-good (renounced authorities + dispersed holders) is
picked for a SAFE demo.
