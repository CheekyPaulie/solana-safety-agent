#!/usr/bin/env bash
# Dec 11 live fixtures — run on Paul's machine, where .env holds the
# CoinGecko Analyst key. Never run this in Muse's sandbox: the key must
# never be placed in a file or environment variable there.
#
#   bash scripts/run-live-fixtures.sh
#
# Runs four fixture memos (WSOL + USDC known-good, MGOAT known-bad,
# OUTPACING thin-liquidity control) and a 5-token scout brief, saving
# Markdown + JSON under docs/live-fixtures-2026-12-11/. Each memo is
# screened ONCE and both files are written from that one run
# (agent.py --save), so .md and .json can never disagree. A run-meta.txt
# records timestamp, commit, RPC URL and key tier (never the key) so a
# Dec 11 result that differs from Dec 7 can be attributed.
#
# Expected: WSOL WATCH (holders), USDC WATCH (authorities), MGOAT AVOID
# (honeypot danger risks + thin liquidity), OUTPACING AVOID on liquidity
# alone (thin but RugCheck-clean). If any of those flips on Dec 11, that
# is fixture drift — a finding to record, not a test failure.
# See docs/LIVE_FIXTURES_DEC11.md.

set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f .env ]; then
  echo "No .env found — copy .env.example to .env and set COINGECKO_API_KEY first."
  exit 1
fi

# Preflight: fail fast if the key is not actually loaded. config.py
# reads .env itself, so this checks the same path the agent will use.
python -c "
from solana_safety.config import api_key, api_tier
if not api_key():
    raise SystemExit('No CoinGecko API key loaded — check COINGECKO_API_KEY in .env (see docs/LIVE_FIXTURES_DEC11.md).')
print(f'CoinGecko key loaded, tier: {api_tier()}')
"

OUT="docs/live-fixtures-2026-12-11"
mkdir -p "$OUT"

# Provenance: what this run was, so later differences are attributable.
{
  echo "run: $(date -Is)"
  echo "commit: $(git rev-parse HEAD 2>/dev/null || echo 'not a git checkout')"
  echo "python: $(python --version 2>&1)"
  echo "rpc: $(python -c 'from solana_safety.config import solana_rpc_url; print(solana_rpc_url())')"
  echo "coingecko_tier: $(python -c 'from solana_safety.config import api_tier; print(api_tier())')"
  echo "key: (never recorded)"
} > "$OUT/run-meta.txt"

run_memo() {
  local name="$1" mint="$2"
  echo "--- $name ($mint)"
  python agent.py memo "$mint" --save "$OUT/$name-memo"
}

run_memo wsol So11111111111111111111111111111111111111112
run_memo usdc EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v
run_memo mgoat 3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump
run_memo outpacing BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump

echo "--- scout (5 newest pools)"
python agent.py scout --limit 5 --save "$OUT/scout-brief"

echo
echo "Saved to $OUT/ (memos + scout brief + run-meta.txt)."
echo "Send the verdict lines above (or the files) back to Sydney."
