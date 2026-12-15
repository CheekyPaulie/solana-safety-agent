#!/usr/bin/env python3
"""Solana Safety Agent — CLI.

    python agent.py smoke            # check CoinGecko connectivity (WSOL)
    python agent.py memo <mint>      # print a sourced SAFE / WATCH / AVOID memo
    python agent.py memo <mint> --json
    python agent.py memo <mint> --save docs/live-fixtures-2026-12-11/wsol-memo
    python agent.py scout            # daily brief: screen the newest pools
    python agent.py scout --limit 2 --json
    python agent.py pq <address>     # post-quantum readiness scan of any
                                     # Solana address (wallet, mint, program)

--save runs the screen ONCE and writes both <prefix>.json and
<prefix>.md from that one report, so the two files can never disagree
about a live token. (Dec 8 Dot-review fix: the Dec 11 run script used
to run each memo twice, once per format.)

Dec 8 port landed Dec 7: all 8 checks run live (CoinGecko Analyst key
for the five key-gated endpoints, Solana RPC for authorities, RugCheck
for honeypot). A memo says WATCH until every check passes — it never
claims SAFE on missing data.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from solana_safety.checks import SafetyReport, screen_token
from solana_safety.coingecko_client import CoinGeckoClient
from solana_safety.fixtures import KNOWN_GOOD, WSOL_MINT
from solana_safety.gate import decide
from solana_safety.memo import derived_verdict, render_json, render_markdown
from solana_safety.pq_readiness import (
    PQReport,
    render_pq_json,
    render_pq_markdown,
    scan_address,
)
from solana_safety.scout import (
    ScoutBrief,
    render_brief_json,
    render_brief_markdown,
    scout_new_pools,
)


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


def save_memo_files(report: SafetyReport, prefix: str) -> str:
    """Write <prefix>.json + <prefix>.md from ONE screened report and
    return the one-line verdict summary. Both files describe the same
    run by construction — no second live call, no drift between them."""
    prefix_path = Path(prefix)
    prefix_path.with_suffix(".json").write_text(
        json.dumps(render_json(report), indent=2), encoding="utf-8"
    )
    prefix_path.with_suffix(".md").write_text(
        render_markdown(report), encoding="utf-8"
    )
    verdict, _ = derived_verdict(report)
    decision, _ = decide(report)
    return f"saved {prefix}.md + {prefix}.json — {verdict} / {decision}"


def save_brief_files(brief: ScoutBrief, prefix: str) -> str:
    """Write <prefix>.json + <prefix>.md from ONE scout brief."""
    prefix_path = Path(prefix)
    prefix_path.with_suffix(".json").write_text(
        json.dumps(render_brief_json(brief), indent=2), encoding="utf-8"
    )
    prefix_path.with_suffix(".md").write_text(
        render_brief_markdown(brief), encoding="utf-8"
    )
    return (
        f"saved {prefix}.md + {prefix}.json — "
        f"{brief.tokens_screened} tokens screened "
        f"from {brief.pools_seen} pools"
    )


def cmd_memo(mint: str, as_json: bool, save: str | None, client: CoinGeckoClient) -> int:
    report = screen_token(mint, client)
    if save:
        print(save_memo_files(report, save))
        return 0
    if as_json:
        print(json.dumps(render_json(report), indent=2))
    else:
        print(render_markdown(report))
    return 0


def cmd_scout(
    limit: int,
    min_liquidity: float,
    as_json: bool,
    save: str | None,
    client: CoinGeckoClient,
) -> int:
    brief = scout_new_pools(client, limit=limit, min_liquidity_usd=min_liquidity)
    if save:
        print(save_brief_files(brief, save))
        return 0 if not brief.error else 1
    if as_json:
        print(json.dumps(render_brief_json(brief), indent=2))
    else:
        print(render_brief_markdown(brief))
    return 0 if not brief.error else 1


def save_pq_files(report: PQReport, prefix: str) -> str:
    """Write <prefix>.json + <prefix>.md from ONE pq scan."""
    prefix_path = Path(prefix)
    prefix_path.with_suffix(".json").write_text(
        json.dumps(render_pq_json(report), indent=2), encoding="utf-8"
    )
    prefix_path.with_suffix(".md").write_text(
        render_pq_markdown(report), encoding="utf-8"
    )
    outcome = report.error or f"{len(report.flags)} flag(s)"
    return f"saved {prefix}.md + {prefix}.json — {outcome}"


def cmd_pq(address: str, as_json: bool, save: str | None) -> int:
    report = scan_address(address)
    if save:
        print(save_pq_files(report, save))
        return 0 if not report.error else 1
    if as_json:
        print(json.dumps(render_pq_json(report), indent=2))
    else:
        print(render_pq_markdown(report))
    return 0 if not report.error else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Solana Safety Agent (Long Tail hackathon)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("smoke", help="check CoinGecko connectivity")
    memo = sub.add_parser("memo", help="print a safety memo for a Solana mint")
    memo.add_argument("mint", help="Solana mint address, e.g. WSOL")
    memo.add_argument("--json", action="store_true", help="print the memo as JSON")
    memo.add_argument(
        "--save",
        metavar="PREFIX",
        help="run once and write PREFIX.json + PREFIX.md from that one run",
    )
    scout = sub.add_parser("scout", help="daily brief: screen the newest Solana pools")
    scout.add_argument("--limit", type=int, default=5, help="max tokens to screen (default 5)")
    scout.add_argument("--min-liquidity", type=float, default=0.0,
                       help="skip pools below this reserve in USD (default 0)")
    scout.add_argument("--json", action="store_true", help="print the brief as JSON")
    scout.add_argument(
        "--save",
        metavar="PREFIX",
        help="run once and write PREFIX.json + PREFIX.md from that one run",
    )
    pq = sub.add_parser(
        "pq", help="post-quantum readiness scan of a Solana address (wallet, mint or program)"
    )
    pq.add_argument("address", help="any Solana address, e.g. a wallet, mint or program id")
    pq.add_argument("--json", action="store_true", help="print the scan as JSON")
    pq.add_argument(
        "--save",
        metavar="PREFIX",
        help="run once and write PREFIX.json + PREFIX.md from that one run",
    )
    args = parser.parse_args(argv)

    if args.command == "pq":
        return cmd_pq(args.address, args.json, args.save)
    client = CoinGeckoClient()
    if args.command == "smoke":
        return cmd_smoke(client)
    if args.command == "scout":
        return cmd_scout(args.limit, args.min_liquidity, args.json, args.save, client)
    return cmd_memo(args.mint, args.json, args.save, client)


if __name__ == "__main__":
    sys.exit(main())
