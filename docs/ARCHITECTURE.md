# Architecture

## Layout

```
agent.py                  CLI: smoke | memo <mint> [--json]
solana_safety/
  config.py               .env loading, demo/pro tier, base URLs, network id
  coingecko_client.py     stdlib urllib client; 401 -> needs_key, never a crash
  checks.py               8 Solana checks, _verdict, strict status parser
  memo.py                 markdown/JSON memo rendering (Dec 9 fills in reasons)
  fixtures.py             known-good mints (WSOL, USDC) — constants, not results
tests/
  test_verdict_completeness.py   verdict discipline, ported from Trident Dec 6
  test_client_errors.py          mocked 401/429 + header selection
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

## What Dec 8 needs from this scaffold

1. `solana_safety/checks.py` — replace the 7 `_stub()` entries with
   real implementations, one per check, using `CoinGeckoClient`.
   Keep the verdict function and its tests untouched.
2. `solana_safety/coingecko_client.py` — already has every endpoint
   Dec 8 needs. Add retry/backoff on 429 if the Analyst key is in.
3. `.env` — Analyst key **claimed Dec 7** (Pro API, until Dec 31).
   Pools verified keyed via the helper; OHLCV, trades and top holders
   still need live verification at Dec 8 (the helper has no commands
   for those three — verify against the keyed client + fixtures, and
   re-check live Dec 11). Without a key, 5 of the 8 checks 401
   (see docs/COINGECKO_SETUP.md).
4. Gate (Dec 8, with the port): `parse_statuses()` + all-PASS
   enforcement in the decision step, same shape as Trident's
   `decide()`.

## Open questions for Dec 8

- **Honeypot source.** CoinGecko's onchain API has no direct honeypot
  flag. Candidates: GoPlus Solana token-security API, or DexScreener
  pair data (honeypot flags live there). Decide Dec 8; until then the
  check is UNKNOWN, never guessed.
- **Mint/freeze authority.** CoinGecko token info does not carry it.
  Source is Solana RPC (`getAccountInfo` on the mint) or the token
  metadata program. `SOLANA_RPC_URL` is in `.env.example` for this.
- **New-pool scout (Dec 10)** reuses the same checks against
  `get_new_pools()` + the megafilter endpoint.

## Rules the build follows

- No invented numbers. A check that cannot run says UNKNOWN and the
  memo says why (usually: needs the API key).
- No real keys in the repo. `.env.example` only.
- Every figure links to its data source. CoinGecko attribution
  wherever data is shown.
- Safety/Scout analysis is read-only. Nothing here trades, posts, or
  copies anyone.
