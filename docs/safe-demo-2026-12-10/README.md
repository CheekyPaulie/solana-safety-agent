# SAFE demo-token hunt — results (Dec 10, 2026)

Screened through the agent's own `screen_token()` with a keyed CoinGecko
client (registered helper, vault surrogate — no key in any file).
Phase 1 filtered on mint/freeze authorities via public Solana RPC;
phase 2 ran the full 8-check screen. All figures are live Dec 10.

## SAFE / APPROVED — two found

### dogwifhat (WIF) — `EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm`
All 8 PASS. Price $0.118478, FDV $118,340,410, rank #200.
- Holders PASS: top 10 44.9%, top holder 17.6%
- Liquidity PASS: deepest pool $WIF/SOL $3,353,885
- Authorities renounced; 24h +1.8%; trades 152 buys / 148 sells
- Categories: Solana Ecosystem, Meme, Dog-Themed
- RugCheck score 1, no risks
- Memo: `wif-memo.md` / `wif-memo.json` — SAFE / APPROVED

### Popcat (POPCAT) — `7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr`
All 8 PASS. Price $0.0240564, FDV $23,573,638, rank #624.
- Holders PASS: top 10 41.7%, top holder 16.8%
- Liquidity PASS: deepest pool POPCAT/SOL $1,960,046
- Authorities renounced; 24h -5.6%; trades 175 buys / 125 sells
- Categories: Solana Ecosystem, Meme, Solana Meme
- RugCheck score 1, no risks
- Memo: `popcat-memo.md` / `popcat-memo.json` — SAFE / APPROVED

## WATCH / HELD

- **BONK** — liquidity WATCH (deepest pool $189,199 < $500K bar),
  honeypot WATCH (RugCheck 7, warn: Mutable metadata). Holders fine 41.0%.
- **JUP** — holders WATCH (top 10 64.7%), honeypot WATCH (RugCheck 7,
  Mutable metadata). Liquidity PASS $1,381,554.
- **PYTH** — liquidity WATCH (deepest pool $256,953), honeypot WATCH
  (RugCheck 7, Mutable metadata). Holders fine 45.6%.
- **JTO** — holders WATCH (top 10 53.5%), honeypot WATCH (RugCheck 35,
  warns: Single holder ownership, High holder concentration, Mutable
  metadata). Liquidity PASS $511,020.

## AVOID / BLOCKED

- **RAY** — holders FAIL (top 10 83.0%, top holder 50.9% — one holder
  controls a majority), honeypot FAIL (RugCheck 56, danger: Top 10
  holders high ownership).

## Eliminated in phase 1

- **ORCA** — mint authority still SET (freeze renounced).

## Notes

- Two candidate mints from memory were wrong and caught by the chain:
  the POPCAT and JTO mints first tried did not exist; the correct ones
  were confirmed via DexScreener before screening. The hunt never
  trusted a remembered mint — every screen ran against a verified one.
- WIF is the stronger demo pick: bigger, more recognizable (rank #200),
  deepest liquidity of the two. POPCAT is the backup.
- Both SAFE memos are real memecoins — the agent judges evidence, not
  narrative. That is itself a good demo point: a memecoin can pass all
  8 checks while a big DeFi name (RAY) fails.
