#!/usr/bin/env python3
"""Solana Safety Agent — CLI.

    python agent.py smoke            # check CoinGecko connectivity (WSOL)
    python agent.py memo <mint>      # print a sourced SAFE / WATCH / AVOID memo
    python agent.py memo <mint> --json
    python agent.py scout            # daily brief: screen the newest pools
    python agent.py scout --limit 2 --json

Dec 8 port landed Dec 7: all 8 checks run live (CoinGecko Analyst key
for the five key-gated endpoints, Solana RPC for authorities, RugCheck
for honeypot). A memo says WATCH until every check passes — it never
claims SAFE on missing data.
"""

from __future__ import annotations

import argparse
import json
import sys

from solana_safety.checks import screen_token
from solana_safety.coingecko_client import CoinGeckoClient
from solana_safety.fixtures import KNOWN_GOOD, WSOL_MINT
from solana_safety.memo import render_json, render_markdown
from solana_safety.scout import render_brief_json, render_brief_markdown, scout_new_pools


def cmd_smoke(client: CoinGeckoClient) -> int:
    print("CoinGecko connectivity smoke test (public tier, no key needed)")
    ping = client.ping()
    print(f"  ping: {'OK' if ping.ok else 'FAIL — ' + (ping.error or '')}")
    info = client.get_token_info(WSOL_MINT)
    if info.ok:
        attrs = (info.data or {}).get("data", {}).get("attributes", {}) or {}
        print(
            f"  token info: OK — {attrs.get('name')} ({attrs.get('symbol')}), "
            f"price ${attrs.get('price_usd')}"
        )
    else:
        print(f"  token info: FAIL — {info.error}")
        if info.needs_key:
            print("  (this endpoint needs an API key — see docs/COINGECKO_SETUP.md)")
    pools = client.get_token_pools(WSOL_MINT)
    print(
        "  token pools: "
        + ("OK" if pools.ok else "needs key" if pools.needs_key else f"FAIL — {pools.error}")
    )
    if not ping.ok or not info.ok:
        return 1
    print("Smoke test passed. Pools/OHLCV/trades/holders need the Analyst key (claimed Dec 7).")
    return 0


def cmd_memo(mint: str, as_json: bool, client: CoinGeckoClient) -> int:
    report = screen_token(mint, client)
    if as_json:
        print(json.dumps(render_json(report), indent=2))
    else:
        print(render_markdown(report))
    return 0


def cmd_scout(limit: int, min_liquidity: float, as_json: bool, client: CoinGeckoClient) -> int:
    brief = scout_new_pools(client, limit=limit, min_liquidity_usd=min_liquidity)
    if as_json:
        print(json.dumps(render_brief_json(brief), indent=2))
    else:
        print(render_brief_markdown(brief))
    return 0 if not brief.error else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Solana Safety Agent (Long Tail hackathon)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("smoke", help="check CoinGecko connectivity")
    memo = sub.add_parser("memo", help="print a safety memo for a Solana mint")
    memo.add_argument("mint", help="Solana mint address, e.g. WSOL")
    memo.add_argument("--json", action="store_true", help="print the memo as JSON")
    scout = sub.add_parser("scout", help="daily brief: screen the newest Solana pools")
    scout.add_argument("--limit", type=int, default=5, help="max tokens to screen (default 5)")
    scout.add_argument("--min-liquidity", type=float, default=0.0,
                       help="skip pools below this reserve in USD (default 0)")
    scout.add_argument("--json", action="store_true", help="print the brief as JSON")
    args = parser.parse_args(argv)

    client = CoinGeckoClient()
    if args.command == "smoke":
        return cmd_smoke(client)
    if args.command == "scout":
        return cmd_scout(args.limit, args.min_liquidity, args.json, client)
    return cmd_memo(args.mint, args.json, client)


if __name__ == "__main__":
    sys.exit(main())
