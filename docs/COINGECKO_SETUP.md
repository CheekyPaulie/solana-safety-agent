# CoinGecko setup — MCP, Agent SKILL, SDK, tiers

Everything here is verified against CoinGecko's own docs
(docs.coingecko.com/ai-integration) and live on Dec 7, 2026.

## 1. Agent SKILL (recommended)

Gives a coding agent built-in knowledge of the CoinGecko API — endpoints,
parameters, common workflows — so it writes correct requests without
manual prompting. Official package: https://github.com/coingecko/skills

```bash
npx skills add coingecko/skills -g -y
```

Or run the repo script (same thing, plus the MCP commands printed):

```bash
bash scripts/setup-coingecko-tools.sh
```

## 2. MCP server (live CoinGecko data for agents)

Remote HTTP MCP. Keyless (free) and keyed (pro) URLs:

| Tier | URL |
|---|---|
| Free / keyless | `https://mcp.api.coingecko.com/mcp` |
| With API key | `https://mcp.pro-api.coingecko.com/mcp` |

Claude Code:

```bash
claude mcp add --transport http coingecko https://mcp.api.coingecko.com/mcp
```

With a key, authenticate inside a session with `/mcp`. This repo also
ships `.mcp.json` at the root with both servers (keyless URL by default)
plus the docs MCP at `https://docs.coingecko.com/mcp`.

## 3. Python SDK (optional — NOT used by the scaffold client)

```bash
pip install coingecko_sdk
```

```python
from coingecko_sdk import Coingecko
client = Coingecko(demo_api_key="...")  # or pro_api_key="..."
```

**Why the scaffold does not use it:** the SDK refuses keyless calls
entirely — it raises unless a demo or pro key is set. The scaffold must
run today on the public tier with no key, so the client is stdlib
`urllib` (see `solana_safety/coingecko_client.py`). Once the Analyst key
is claimed, the SDK is a fine upgrade path for Dec 8 work — same
endpoints, same data.

## 4. Tiers and the keyless boundary (verified live Dec 7, 2026)

No key — public tier, keyless `GET https://api.coingecko.com/api/v3/...`:

| Endpoint | Keyless? |
|---|---|
| `GET /ping` | yes |
| `GET /onchain/networks/solana/tokens/{mint}` (token info) | yes |
| `GET /onchain/networks/solana/new_pools` | yes |
| `GET /coins/{coin_id}` | yes |
| `GET /onchain/networks/solana/tokens/{mint}/pools` | **401 — needs key** |
| `GET /onchain/networks/solana/pools/{pool}` | **401 — needs key** |
| `GET /onchain/networks/solana/pools/{pool}/ohlcv/{tf}` | **401 — needs key** |
| `GET /onchain/networks/solana/pools/{pool}/trades` | **401 — needs key** |
| `GET /onchain/networks/solana/tokens/{mint}/top_holders` | **401 — needs key** |
| `GET /onchain/simple/networks/solana/token_price/{mint}` | **401 — needs key** |

So today the agent can prove token identity, price, FDV, market cap,
volume and new pools — but liquidity depth, OHLCV, trades and holder
concentration need the key. The client surfaces a 401 as `needs_key`,
and the affected check reports UNKNOWN with the reason. Nothing is
fabricated to fill the gap.

**Keyless quota (verified live Dec 7, 2026):** the keyless tier also
throttles to a small per-minute budget — about 10 calls/min from one
IP in our testing, then even "works keyless" endpoints answer 401
until the window resets (~60s). The client cannot distinguish that
401 from a genuinely key-gated endpoint, so both surface as
`needs_key` with a reason that names the quota. Practical effect:
developing and testing keyless is slow; the Analyst key (below) is
what makes Dec 8–11 workable.

## 5. Analyst key — CLAIMED Dec 7, 2026

The Long Tail hackathon's free Analyst API access is connected:
Pro API (`pro-api.coingecko.com`, header `x-cg-pro-api-key`), good
until **Dec 31, 2026**, 500k calls, 500 RPM. The key lives in Muse's
secure vault (connection `custom.coingecko`) and is used through the
helper — it never appears in this repo, in a file, or in chat.

Verified live Dec 7 via the helper (`coingecko.py`):

- `ping` → `{"gecko_says": "(V3) To the Moon!"}`
- `token` (WSOL, USDC) → full onchain token info
- `pools` (WSOL) → 20 pools with reserves (captured in
  `tests/fixtures/wsol-pools-2026-12-07.json`)
- `price solana,bitcoin` → SOL $61.57, BTC $46,856

**Runtime use:** to run the agent with the key, put it in your own
local `.env` as `COINGECKO_API_KEY` with `COINGECKO_API_TIER=pro`
(see `.env.example`). Never commit `.env` or any key.

**Verified Dec 8 (port day, landed Dec 7):** the helper now also has
`holders`, `ohlcv` (token-level), `trades` (token-level) and
`pool-ohlcv` (by pool address) — all read-only, same credential.
Top holders, token OHLCV, token trades and pool OHLCV are all verified
keyed, with fixtures captured in `tests/fixtures/`. Two endpoint
gotchas, both verified live: (1) pool OHLCV/trades take the pool
ADDRESS, not the `solana_...` id — the id 404s; (2) token OHLCV
returns the most liquid pool's candles, which for WSOL is a 2-day-old
memecoin pool — price history uses the deepest stable-pair pool
instead. Top holders is a Beta endpoint; WSOL and USDC both return
data for it.

## 6. Rate limits

The keyless public tier is rate-limited (tens of calls per minute).
The client does not retry — a 429 is returned as an error and the
affected check reports UNKNOWN. The Analyst grant is 500 RPM.
