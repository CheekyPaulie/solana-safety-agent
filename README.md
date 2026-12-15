# Solana Safety Agent

Paste a Solana mint, get a sourced **SAFE / WATCH / AVOID** memo.

Built for the **Superteam + CoinGecko Long Tail hackathon, AI Agents
track** (Dec 1–15, 2026). CoinGecko API is the core data source;
Solana is the chain. A second mode (Dec 10) screens new pools for a
daily brief — no auto-posting.

> **Status Dec 10 — build complete: Dec 8 port, Dec 9 memo and
> Dec 10 scout all done; the live-fixture pass ran Dec 8 and is
> committed under `docs/live-fixtures-2026-12-11/`; SAFE demo tokens
> found Dec 10 — WIF and POPCAT pass all 8 checks (see Demo).** All 8
> checks run live: CoinGecko for token info,
> pools, OHLCV, trades, holders and categories; Solana RPC for
> mint/freeze authorities; RugCheck for honeypot. The gate enforces
> all-8-PASS and never trusts the verdict label. A memo says WATCH
> until every check passes — it never claims SAFE on missing data.
> Without the Analyst key, the five key-gated checks report UNKNOWN
> and say so. `agent.py scout` screens the newest pools into a daily
> brief — screens only, nothing is bought or published.

## Try it with no API key

**Missing evidence isn’t a green light.** Compare three decisions before you run anything:

| Sample memo | What the agent does |
| --- | --- |
| [Evidence missing: WIF replay · Dec. 15](docs/demo/wif-missing-holder-evidence.md) | **WATCH / HELD.** A controlled replay of the Dec. 10 snapshot with holder evidence deliberately withheld. Seven passes do not clear the gate. |
| [All eight checks passed: WIF · Dec. 10](docs/safe-demo-2026-12-10/wif-memo.md) | The captured holder data clears the check; all eight passed **at capture**, not a safety guarantee. |
| [Observed risk: MGOAT · Dec. 8](docs/live-fixtures-2026-12-11/mgoat-memo.md) | **AVOID / BLOCKED.** Roughly $1 in reported pool liquidity and holder concentration; missing price history stays unknown. |

**Browser demo:** [Download the standalone HTML](https://raw.githubusercontent.com/CheekyPaulie/solana-safety-agent/main/docs/demo/index.html), save it as `index.html`, and open it in a browser. No server, install, API calls, or wallet. The three links above also open directly on GitHub.

For a **live** memo, the public Solana mint is the input. The optional **CoinGecko API key** is a credential for live market-data endpoints; it is not a wallet private key. Without the appropriate CoinGecko access, five checks can remain UNKNOWN rather than produce a false pass.

## Quickstart

```bash
git clone https://github.com/CheekyPaulie/solana-safety-agent.git
cd solana-safety-agent
cp .env.example .env   # optional — public tier works with no key
python agent.py smoke
python agent.py memo So11111111111111111111111111111111111111112
python agent.py memo So11111111111111111111111111111111111111112 --json
```

Requirements: Python 3.12+, nothing else — the client is stdlib only,
so there is nothing to install. Tests: `python -m unittest discover -s tests`.

## How CoinGecko API is used

Every check reads live CoinGecko data — token info, top pools and
liquidity, pool OHLCV, recent trades, top holders, coin categories and
comparables — through `solana_safety/coingecko_client.py` (Onchain/Dex
API + classic coins API, network id `solana`). Each memo figure links
to its source. Keyless, the public tier answers token info, new pools
and coin data; pools, OHLCV, trades and top holders need an API key
(see `docs/COINGECKO_SETUP.md` for the verified boundary). A check
that needs a key reports UNKNOWN and says so — nothing is fabricated.

Data: CoinGecko API (api.coingecko.com).

## How Solana is used

The agent screens Solana tokens by mint address: token metadata,
mint/freeze authorities (Solana RPC), onchain pools and holders, all
keyed to the `solana` network id. Fixtures are known-good Solana
tokens (WSOL, USDC); the full live-fixture pass ran Dec 8 — results
in `docs/live-fixtures-2026-12-11/`.

## Demo (Dec 10)

The demo leads with a token that passes everything. On Dec 10, seven
well-known Solana tokens were screened live through the agent's own
checks to find one (full record: `docs/safe-demo-2026-12-10/`).

- **dogwifhat (WIF) — SAFE / APPROVED, all 8 checks PASS.** Top-10
  holders 44.9%, deepest pool $3.35M, RugCheck 1 with no risks,
  market-cap rank #200, $118M FDV. WIF leads the demo video.
  Mint: `EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm`
  Memo: `docs/safe-demo-2026-12-10/wif-memo.md`
- **Popcat (POPCAT) — SAFE / APPROVED, all 8 checks PASS.** Top-10
  holders 41.7%, deepest pool $1.96M, RugCheck 1 with no risks,
  rank #624, $23.6M FDV. A second, independent SAFE — the verdict
  isn't a one-off.
  Mint: `7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr`
  Memo: `docs/safe-demo-2026-12-10/popcat-memo.md`

The contrast is the point: BONK, JUP, PYTH and JTO land WATCH (thin
liquidity or concentrated holders), RAY is AVOID (top-10 holders 83%,
one holder over 50%), and ORCA was filtered out before screening
because its mint authority is still held. The agent judges evidence,
not reputation — a memecoin can pass all 8 checks while a big DeFi
name fails.

![WIF memo run in the terminal](docs/screenshots/01-wif-terminal.png)

![WIF safety memo — SAFE / APPROVED](docs/screenshots/02-wif-memo.png)

![POPCAT safety memo — the second SAFE](docs/screenshots/03-popcat-memo.png)

![Scout brief and the Dec 8 live-fixture outputs](docs/screenshots/04-scout-brief.png)

## CoinGecko agent tooling

- **Agent SKILL:** `npx skills add coingecko/skills -g -y`
  (or `bash scripts/setup-coingecko-tools.sh`).
- **MCP server:** `.mcp.json` wires the CoinGecko MCP
  (`https://mcp.api.coingecko.com/mcp`, keyless) and the docs MCP.
  With a key, use `https://mcp.pro-api.coingecko.com/mcp` and
  authenticate with `/mcp` in your agent session.
- **Python SDK:** optional, documented in `docs/COINGECKO_SETUP.md`.
  The scaffold client is stdlib because the SDK refuses keyless calls.

## Configuration

Copy `.env.example` to `.env`. The only secret is `COINGECKO_API_KEY`
— never commit `.env` or any key. The free Analyst access (500k calls,
500 RPM, Pro API until Dec 31, 2026) was **claimed Dec 7**; to run the
agent with it, set `COINGECKO_API_KEY` in your local `.env` with
`COINGECKO_API_TIER=pro`. Without a key, 5 of the 8 checks stay
UNKNOWN (and the keyless tier throttles to ~10 calls/min).

## Post-quantum readiness scan (added Dec 15, 2026 — Quantum Solana hackathon)

`python agent.py pq <address>` — give it any Solana address (a wallet,
a token mint, or a program) and it reports where that account relies
on cryptography that will need replacing before quantum computers
matter, in plain language. This mode is new for the Quantum Solana
hackathon; the eight safety checks and the gate above are unchanged.

It reads the account directly from Solana RPC (keyless, first 128
bytes only — every pattern it checks lives in the account header) and
looks for a small set of patterns:

- an ordinary Ed25519 account key — every regular Solana address is a
  public key, fully exposed on-chain, and Ed25519 is the scheme a
  future quantum computer running Shor's algorithm would break
- live SPL mint / freeze authorities (renounced ones are not flagged)
- a program's live upgrade authority under the upgradeable loader
- off-curve addresses — the form program-derived addresses take —
  are reported as notes, not flags: the scan claims only what the
  curve test proves

It never calls an account quantum-safe or quantum-proof: a scan with
no flags means none of those patterns matched, nothing more, and an
account it cannot read is reported as unread. Sample output from live
mainnet accounts is in `docs/pq-readiness-samples/` — a wallet with
one flag, the WIF mint with none (authorities renounced), and the
Raydium AMM program flagged for its live upgrade authority.

## Roadmap

- Dec 7 — scaffold: structure, client, MCP + SKILL, verdict discipline
- Dec 8 — port Safety's 8 checks to Solana via CoinGecko (**done Dec 7**, a day early)
- Dec 9 — memo generator with plain-language reasons + source links (**done Dec 7**, 86 tests)
- Dec 10 — new-pool scout mode (daily brief, no auto-posting) (**done Dec 7**, 98 tests)
- Dec 7 — Dot review fixes: memo/brief derive their verdict from the checks, never the label; unparseable numbers never become invented zeros (115 tests)
- Dec 11 — live fixtures: WSOL, USDC (known-good), MGOAT (known-bad) + OUTPACING control (**run done Dec 8** — results in `docs/live-fixtures-2026-12-11/`; prep done Dec 7, Dot-review fixes applied Dec 8)
- Dec 12 — README polish, screenshots (Analyst access already claimed Dec 7; this polish landed Dec 11)
- Dec 13 — demo video (≤3 min)
- Dec 14 — dry-run submission + fresh-clone test
- Dec 15 — submit by 23:59 UTC / 6:59pm ET
- Dec 15 — post-quantum readiness scan (`agent.py pq`) added for the Quantum Solana hackathon (158 tests)

## License

MIT.
