# Solana Safety Agent

Paste a Solana mint, get a sourced **SAFE / WATCH / AVOID** memo.

Built for the **Superteam + CoinGecko Long Tail hackathon, AI Agents
track** (Dec 1–15, 2026). CoinGecko API is the core data source;
Solana is the chain. A second mode (Dec 10) screens new pools for a
daily brief — no auto-posting.

> **Status Dec 7 — Dec 8 port, Dec 9 memo and Dec 10 scout all done
> a day early.** All 8 checks run live: CoinGecko for token info,
> pools, OHLCV, trades, holders and categories; Solana RPC for
> mint/freeze authorities; RugCheck for honeypot. The gate enforces
> all-8-PASS and never trusts the verdict label. A memo says WATCH
> until every check passes — it never claims SAFE on missing data.
> Without the Analyst key, the five key-gated checks report UNKNOWN
> and say so. `agent.py scout` screens the newest pools into a daily
> brief — screens only, nothing is bought or published.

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
tokens (WSOL, USDC); Dec 11 runs the full live-fixture pass.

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

## Roadmap

- Dec 7 — scaffold: structure, client, MCP + SKILL, verdict discipline
- Dec 8 — port Safety's 8 checks to Solana via CoinGecko (**done Dec 7**, a day early)
- Dec 9 — memo generator with plain-language reasons + source links (**done Dec 7**, 86 tests)
- Dec 10 — new-pool scout mode (daily brief, no auto-posting) (**done Dec 7**, 98 tests)
- Dec 7 — Dot review fixes: memo/brief derive their verdict from the checks, never the label; unparseable numbers never become invented zeros (115 tests)
- Dec 11 — live fixtures: WSOL, USDC (known-good), MGOAT (known-bad) + OUTPACING control (prep done Dec 7; Dot-review fixes applied Dec 8 — single-run `--save`, provenance, drift-tolerant expectations; keyed run on Paul's machine)
- Dec 12 — Analyst claim deadline; README polish, screenshots
- Dec 13 — demo video (≤3 min)
- Dec 14 — dry-run submission + fresh-clone test
- Dec 15 — submit by 23:59 UTC / 6:59pm ET

## License

MIT.
