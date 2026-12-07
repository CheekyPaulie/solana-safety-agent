#!/usr/bin/env bash
# Dec 11 live fixtures — run on Paul's machine, where .env holds the
# CoinGecko Analyst key. Never run this in Muse's sandbox: the key must
# never be placed in a file or environment variable there.
#
#   bash scripts/run-live-fixtures.sh
#
# Runs the three fixture memos (WSOL + USDC known-good, MGOAT known-bad)
# and a 5-token scout brief, saving Markdown + JSON under
# docs/live-fixtures-2026-12-11/. Prints a one-line verdict summary.
# Expected: WSOL WATCH (holders), USDC WATCH (authorities), MGOAT AVOID
# (honeypot danger risks + thin liquidity). See docs/LIVE_FIXTURES_DEC11.md.

set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f .env ]; then
  echo "No .env found — copy .env.example to .env and set COINGECKO_API_KEY first."
  exit 1
fi

OUT="docs/live-fixtures-2026-12-11"
mkdir -p "$OUT"

run_memo() {
  local name="$1" mint="$2"
  echo "--- $name ($mint)"
  python agent.py memo "$mint" > "$OUT/$name-memo.md"
  python agent.py memo "$mint" --json > "$OUT/$name-memo.json"
  python -c "import json; d=json.load(open('$OUT/$name-memo.json')); print(' ', d['verdict'], '/', d['gate']['decision'])"
}

run_memo wsol So11111111111111111111111111111111111111112
run_memo usdc EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v
run_memo mgoat 3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump

echo "--- scout (5 newest pools)"
python agent.py scout --limit 5 > "$OUT/scout-brief.md"
python agent.py scout --limit 5 --json > "$OUT/scout-brief.json"

echo
echo "Saved to $OUT/. Send the four verdict lines (or the files) back to Sydney."
