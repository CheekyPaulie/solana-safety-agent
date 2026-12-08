# Dec 11 live fixtures — run checklist

Prep done Dec 7, 2026; Dot-review fixes applied Dec 8. The keyed run
happens on Paul's machine, where `.env` holds the CoinGecko Analyst key.
The key never goes in this repo, in chat, or in Muse's sandbox.

## The four tokens

| Role | Token | Mint | Why this one |
| --- | --- | --- | --- |
| Known-good | WSOL | `So11111111111111111111111111111111111111112` | Wrapped SOL. Expected **WATCH** — top-10 holders 59.64% in the Dec 7 fixture, over the 50% bar. |
| Known-good | USDC | `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v` | Expected **WATCH** — mint and freeze authorities are both still set. |
| Known-bad | MGOAT | `3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump` | From the Dec 7 `new_pools` fixture: reserve **$1,163** (liquidity FAIL, under $50K) and RugCheck **score 65 with two danger risks** — "Creator history of rugged tokens" and "Single holder ownership" (honeypot FAIL). Verified Dec 7, 4:01pm ET. |
| Control | OUTPACING | `BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump` | Thin-liquidity-only control, added Dec 8 on Dot's review: reserve **$4,917** at Dec 7 capture (liquidity FAIL) but RugCheck-clean (**score 1, no risks**, honeypot PASS). Expected **AVOID on liquidity alone** — it proves the agent distinguishes "thin" from "thin + dangerous". |

MGOAT's liquidity case is Dec 7 data and could move by Dec 11; its
honeypot case (creator history) does not move. OUTPACING exists so the
fixture cannot be invalidated by one token's market movement.

## Run

```bash
cd solana-safety-agent
cp .env.example .env   # first time only, then set COINGECKO_API_KEY
bash scripts/run-live-fixtures.sh
```

The script fails fast with a clear message if no CoinGecko key is
loaded, then runs the four memos plus a 5-token scout brief. Each memo
is screened **once** (`agent.py memo --save`) and its Markdown + JSON
are written from that one run, so the two files can never disagree.
It also writes `run-meta.txt` (timestamp, commit, Python version, RPC
URL, key tier — never the key) so a Dec 11 result that differs from
Dec 7 can be attributed to data movement vs code/config change.

Outputs land under `docs/live-fixtures-2026-12-11/`.

## What to send back

The five verdict lines the script prints (WSOL, USDC, MGOAT,
OUTPACING, scout), or the files in `docs/live-fixtures-2026-12-11/`.
Sydney records the live results — nothing is fabricated.

## Expectations — and what a flip means

Expected: WSOL WATCH, USDC WATCH, MGOAT AVOID, OUTPACING AVOID on
liquidity alone. If any of those flips on Dec 11, that is **fixture drift** —
a finding to record, not a test failure. Live data moves; the fixture list
is Dec 7 evidence, not a promise about Dec 11.

## Open question the run answers

WSOL and USDC are both WATCH for real, stated reasons. Whether any
known-good token can actually reach SAFE for the demo is still unresolved —
if both stay WATCH, the demo shows a WATCH memo honestly, or a different
known-good (e.g. a token with renounced authorities and dispersed
holders) is picked.

## Note for the record

Token info returned 401 keyless on Dec 7 afternoon (4:01pm ET), after
working keyless that morning. It may be quota exhaustion on the shared
sandbox IP, or a CoinGecko boundary change. The keyed run bypasses it
entirely, so it does not block Dec 11 — but if the keyed run ever shows
token info UNKNOWN, check the key first, then re-check this boundary.
The key is attached to every CoinGecko call through one shared request
path, so when a key is set there are no keyless CoinGecko paths left
(verified in code Dec 8).
