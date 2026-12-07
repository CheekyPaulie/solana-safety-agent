# Architecture

## Layout

```
agent.py                  CLI: smoke | memo <mint> [--json]
solana_safety/
  config.py               .env loading, demo/pro tier, base URLs, network id
  coingecko_client.py     stdlib urllib client; 401 -> needs_key, never a crash
  solana_rpc.py           Solana JSON-RPC getAccountInfo + mint parsing (Dec 8)
  rugcheck_client.py      RugCheck report client (Dec 8)
  checks.py               8 Solana checks, _verdict, strict status parser
  gate.py                 decide(): all-8-PASS enforcement, never trusts labels (Dec 8)
  memo.py                 markdown/JSON memo rendering (Dec 9: plain words, why, what-would-change, per-check source links; Dec 7 Dot fix: derives verdict from checks, never the label)
  scout.py                new-pool scout: newest pools -> screened brief, AVOID/WATCH/SAFE (Dec 10; Dec 7 Dot fix: groups by derived verdict)
  fixtures.py             known-good mints (WSOL, USDC) — constants, not results
tests/
  test_verdict_completeness.py   verdict discipline, ported from Trident Dec 6
  test_client_errors.py          mocked 401/429 + header selection
  test_checks_port.py            Dec 8 checks vs captured fixtures + rule logic
  test_gate.py                   gate: forged SAFE blocked, all-PASS approved
  fixtures/                      real captured responses, Dec 7 (see its README)
```

## The completeness contract (inherited from Trident, Dec 6)

- A verdict rests on ALL 8 checks, named. Missing, misshapen, or
  unrecognized-status entries become UNKNOWN.
- UNKNOWN (missing data) is distinct from WATCH (a known caution flag).
  A check that could not run blocks SAFE.
- SAFE only when every check is present and PASS.
- One exception: a lone `token_info` FAIL (token unknown to CoinGecko)
  is WATCH, not AVOID — the Solana analog of Trident's verified-only
  FAIL exception. Any other FAIL, or any WATCH/UNKNOWN alongside it,
  is AVOID.
- Check details are coerced to safe strings (`_safe_detail`) — a
  hostile detail object cannot crash `_verdict`.
- The Dec 8 gate must enforce the PASS statuses itself via
  `parse_statuses()` (strict: non-strings and strings without a
  `STATUS:` prefix parse to no status). It must never trust the verdict
  label alone.

## Trident -> Solana check mapping

| Trident (ETH/Base) | Solana (CoinGecko) | Dec 8 source |
|---|---|---|
| contract_verified | `token_info` | onchain token info (live Dec 7) |
| holder_concentration | `holder_concentration` | top_holders (key) |
| deployer_history | `mint_freeze_authority` | Solana RPC getAccountInfo / metadata |
| mint/pause/blacklist | `mint_freeze_authority` | same as above |
| governance | `categories_comparables` | coins/{id} categories + comparables |
| oracle_liveness | `price_history` | pool OHLCV (key) |
| liquidity | `liquidity` | token pools (key) |
| honeypot | `honeypot` | TBD — see below |
| — | `recent_trades` | pool trades (key) |

## Dec 8 port — DONE Dec 7 (a day early)

All 8 checks are implemented in `checks.py` as pure `_assess_*`
functions over fetched data plus thin live wrappers, so the rules are
testable offline against `tests/fixtures/` (72 tests pass). Thresholds,
with Dec 7 calibration points:

- `mint_freeze_authority` — Solana RPC `getAccountInfo`, 82-byte mint
  layout, options at offsets 0 and 46. Both renounced = PASS; either
  held = WATCH (USDC legitimately keeps both — never FAIL on
  authorities alone). WSOL PASS, USDC WATCH, verified vs RugCheck.
- `holder_concentration` — CoinGecko top holders: top-10 share
  ≤50% PASS, 50–70% WATCH, >70% or a single holder >50% FAIL.
  WSOL 59.6% = WATCH (top holder is an LP), USDC 42.4% = PASS.
- `liquidity` — deepest single pool reserve: ≥$500k PASS,
  $50k–500k WATCH, <$50k or no pools FAIL.
- `price_history` — 24h close-to-close from daily candles (sorted
  oldest-first; CoinGecko returns newest-first): ≤-50% FAIL,
  -50..-30% or >+50% WATCH, else PASS. Source is the deepest
  stable-pair pool's OHLCV by pool ADDRESS; token OHLCV is the
  fallback (WSOL's "most liquid pool" is a 2-day-old memecoin pool
  with only 2 daily candles).
- `recent_trades` — last 300 token-wide trades: empty = FAIL,
  buy/sell imbalance >80% either way = WATCH, else PASS.
- `categories_comparables` — `coins/{coin_id}` from token info's
  `coingecko_coin_id`; no coin page = WATCH. If token info itself
  failed, the coin id is unknown so this is UNKNOWN, not WATCH.
- `honeypot` — RugCheck report: rugged or a danger-level risk =
  FAIL; warn risk or normalised score ≥50 = WATCH; else PASS.
  No RugCheck coverage = UNKNOWN.

Decisions made Dec 7 (see `tests/fixtures/README.md` for evidence):
- **Honeypot source = RugCheck.** GoPlus's Solana endpoints 404
  keyless (both `/api/v1/solana/token_security/{mint}` and
  `/api/v1/token_security/101/{mint}`); RugCheck works keyless and
  returns `rugged`, score, and levelled risks.
- **Pool OHLCV/trades take the pool ADDRESS**, not the `solana_...`
  id — the id 404s. The helper and client are fixed to the address.
- **Gate** (`gate.py`, `decide()`): APPROVED only on all-8-PASS;
  any FAIL, missing, or misshapen check is BLOCKED; WATCH/UNKNOWN is
  HELD. It never reads the verdict label — a forged SAFE is BLOCKED.
- **Memo/brief never trust the label either** (Dot review fix, Dec 7):
  `checks.evidence_checks()` coerces the 8 named checks (missing /
  wrong shape / unrecognized status → UNKNOWN) and
  `derived_verdict()` re-runs `_verdict` on them; the memo and the
  scout group by that derived verdict. A forged SAFE hiding a FAIL
  prints AVOID, and a malformed entry renders as UNKNOWN instead of
  crashing the render.
- **No invented zeros** (Dot review fix, Dec 7): `_pct()` returns
  None for unparseable numbers, where `_num()` defaults to 0.0.
  Assessors use `_pct` wherever 0 and "unreadable" must stay apart:
  a missing RugCheck score is "not reported", never "score 0"; a
  missing pool reserve is UNKNOWN, never FAIL on $0; holder
  percentages that all fail to parse are UNKNOWN, never PASS on 0.0%.
- **New-pool scout (Dec 10)** takes `get_new_pools()` page 1, parses
  each pool's base-token mint (`solana_<mint>`, symbol from `included`
  or the pool name), dedupes by mint, applies the `--min-liquidity`
  floor, and screens each distinct token with `screen_token()` — same
  8 checks, same gate. The brief groups AVOID / WATCH / SAFE, worst
  first, and is prep-only: nothing is bought or published.

## Rules the build follows

- No invented numbers. A check that cannot run says UNKNOWN and the
  memo says why (usually: needs the API key).
- No real keys in the repo. `.env.example` only.
- Every figure links to its data source. CoinGecko attribution
  wherever data is shown.
- Safety/Scout analysis is read-only. Nothing here trades, posts, or
  copies anyone.
