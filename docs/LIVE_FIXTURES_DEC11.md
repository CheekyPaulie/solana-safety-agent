# Dec 11 live fixtures — run checklist

Prep done Dec 7, 2026. The keyed run happens on Paul's machine, where
`.env` holds the CoinGecko Analyst key. The key never goes in this repo,
in chat, or in Muse's sandbox.

## The three tokens

| Role | Token | Mint | Why this one |
| --- | --- | --- | --- |
| Known-good | WSOL | `So11111111111111111111111111111111111111112` | Wrapped SOL. Expected **WATCH** — top-10 holders 59.64% in the Dec 7 fixture, over the 50% bar. |
| Known-good | USDC | `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v` | Expected **WATCH** — mint and freeze authorities are both still set. |
| Known-bad | MGOAT | `3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump` | From the Dec 7 `new_pools` fixture: reserve **$1,163** (liquidity FAIL, under $50K) and RugCheck **score 65 with two danger risks** — "Creator history of rugged tokens" and "Single holder ownership" (honeypot FAIL). Verified Dec 7, 4:01pm ET. |

MGOAT was picked over OUTPACING (`BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump`,
reserve $4,917): OUTPACING is thin but RugCheck-clean (score 1, no risks),
so it proves thinness only. MGOAT proves both thinness and danger.

## Run

```bash
cd solana-safety-agent
cp .env.example .env   # first time only, then set COINGECKO_API_KEY
bash scripts/run-live-fixtures.sh
```

That runs the three memos plus a 5-token scout brief and saves Markdown +
JSON under `docs/live-fixtures-2026-12-11/`.

## What to send back

The four verdict lines the script prints (WSOL, USDC, MGOAT, scout), or
the files in `docs/live-fixtures-2026-12-11/`. Sydney records the live
results and the known-good/known-bad outcome — nothing is fabricated.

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
