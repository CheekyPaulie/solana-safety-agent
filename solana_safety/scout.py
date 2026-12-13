"""New-pool scout (Dec 10).

Takes the newest Solana pools from CoinGecko, screens each distinct
base token with the same 8 checks as `memo`, and renders a daily brief
— grouped AVOID / WATCH / SAFE, worst first. Read-only and
prep-only: it screens and reports, it never buys, posts, or publishes
anything. The brief is meant to be read by a human, or pasted by hand.

Keyless note: `new_pools` works keyless, but screening each mint hits
the five key-gated endpoints, so a keyless run should use a small
--limit (2 is safe inside the ~10 calls/min public quota). With the
Analyst key, the default limit of 5 is comfortable at 500 RPM.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .checks import SafetyReport, derived_verdict, evidence_checks, screen_token
from .gate import decide
from .memo import ATTRIBUTION, deciding_checks, plain_reason, plain_summary

NETWORK_PREFIX = "solana_"


@dataclass
class ScoutPool:
    mint: str
    symbol: str
    pool_address: str
    pool_name: str
    reserve_usd: float | None  # None = CoinGecko did not report one
    pool_created_at: str


@dataclass
class ScoutEntry:
    pool: ScoutPool
    report: SafetyReport


@dataclass
class ScoutBrief:
    generated_at: str  # UTC ISO
    pools_seen: int
    tokens_screened: int
    entries: list[ScoutEntry] = field(default_factory=list)
    error: str | None = None


def parse_new_pool(pool: dict, included_tokens: dict[str, dict]) -> ScoutPool | None:
    """One new_pools entry -> ScoutPool, or None if the base token
    mint cannot be read. The mint lives in
    relationships.base_token.data.id as `solana_<mint>`."""
    attrs = pool.get("attributes") or {}
    base = ((pool.get("relationships") or {}).get("base_token") or {}).get("data") or {}
    token_id = base.get("id") or ""
    if not token_id.startswith(NETWORK_PREFIX):
        return None
    mint = token_id[len(NETWORK_PREFIX):]
    if not mint:
        return None
    token = included_tokens.get(token_id) or {}
    token_attrs = token.get("attributes") or {}
    symbol = token_attrs.get("symbol") or ""
    if not symbol:
        # Fall back to the pool name: "TOKEN / SOL".
        symbol = (attrs.get("name") or "").split(" / ")[0].strip() or mint[:8]
    # A missing or garbled reserve is None — "not reported" — never an
    # invented $0.00 in the brief (Dot pre-submission review, Dec 13;
    # the same no-invented-numbers rule the Dec 7 fixes applied to
    # holder percentages and the RugCheck score).
    try:
        reserve = float(attrs.get("reserve_in_usd"))
    except (TypeError, ValueError):
        reserve = None
    if reserve is not None and not math.isfinite(reserve):
        reserve = None
    return ScoutPool(
        mint=mint,
        symbol=symbol,
        pool_address=attrs.get("address") or "",
        pool_name=attrs.get("name") or "",
        reserve_usd=reserve,
        pool_created_at=attrs.get("pool_created_at") or "",
    )


def scout_new_pools(
    client,
    limit: int = 5,
    min_liquidity_usd: float = 0.0,
    rpc=None,
    rugcheck=None,
) -> ScoutBrief:
    """Fetch the newest Solana pools, screen each distinct base token
    once, and return the brief. Pools below the liquidity floor are
    skipped before screening, so they cost no API calls."""
    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    result = client.get_new_pools(page=1)
    if not result.ok:
        return ScoutBrief(
            generated_at=generated_at,
            pools_seen=0,
            tokens_screened=0,
            error=result.error or "new pools unavailable",
        )
    data = (result.data or {}).get("data") or []
    included = {
        item.get("id"): item
        for item in (result.data or {}).get("included") or []
        if item.get("type") == "token"
    }
    pools_seen = len(data)
    seen_mints: set[str] = set()
    entries: list[ScoutEntry] = []
    for pool in data:
        parsed = parse_new_pool(pool, included)
        if parsed is None:
            continue
        if min_liquidity_usd > 0 and (
            parsed.reserve_usd is None or parsed.reserve_usd < min_liquidity_usd
        ):
            # With a floor set, an unreported reserve cannot be shown to
            # meet it. With no floor, the pool is screened anyway and
            # its own liquidity check judges it on fetched pool data.
            continue
        if parsed.mint in seen_mints:
            continue
        seen_mints.add(parsed.mint)
        entries.append(
            ScoutEntry(pool=parsed, report=screen_token(parsed.mint, client, rpc=rpc, rugcheck=rugcheck))
        )
        if len(entries) >= limit:
            break
    return ScoutBrief(
        generated_at=generated_at,
        pools_seen=pools_seen,
        tokens_screened=len(entries),
        entries=entries,
    )


def _group(brief: ScoutBrief) -> dict[str, list[ScoutEntry]]:
    """Bucket entries by the DERIVED verdict (recomputed from the
    coerced checks), never by report.verdict — Dot review, Dec 7: a
    forged label must not put a token under the wrong header, and an
    unexpected verdict value must not crash the brief with KeyError
    (derived verdicts are always AVOID / WATCH / SAFE)."""
    groups: dict[str, list[ScoutEntry]] = {"AVOID": [], "WATCH": [], "SAFE": []}
    for entry in brief.entries:
        groups[derived_verdict(entry.report)[0]].append(entry)
    return groups


def render_brief_markdown(brief: ScoutBrief) -> str:
    lines = [
        "# Solana New-Pool Scout — Daily Brief",
        "",
        f"Generated {brief.generated_at} UTC · "
        f"{brief.pools_seen} new pools seen, {brief.tokens_screened} tokens screened.",
        "",
    ]
    if brief.error:
        lines += [f"Scout failed: {brief.error}", ""]
        return "\n".join(lines)
    if not brief.entries:
        lines.append("No new pools to screen.")
        return "\n".join(lines)
    for verdict in ("AVOID", "WATCH", "SAFE"):
        group = _group(brief)[verdict]
        if not group:
            continue
        lines.append(f"## {verdict.title()} ({len(group)})")
        lines.append("")
        for entry in group:
            pool, report = entry.pool, entry.report
            verdict, _ = derived_verdict(report)
            gate, _ = decide(report)
            evidence = evidence_checks(report)
            lines.append(
                f"### {pool.symbol} — `{pool.mint}`"
            )
            reserve_text = (
                f"${pool.reserve_usd:,.2f}"
                if pool.reserve_usd is not None
                else "not reported"
            )
            lines.append(
                f"Pool: {pool.pool_name} · reserve {reserve_text} · "
                f"created {pool.pool_created_at or 'unknown'}"
            )
            lines.append(f"Verdict: **{verdict}** · Gate: {gate}")
            lines.append(plain_summary(report))
            for name in deciding_checks(report):
                status, detail = evidence[name]
                lines.append(f"- {plain_reason(name, status)} ({detail})")
            lines.append("")
    lines += [
        f"_{ATTRIBUTION} · Daily brief — screens only. Nothing here is bought or published._",
        "",
    ]
    return "\n".join(lines)


def render_brief_json(brief: ScoutBrief) -> dict:
    return {
        "generated_at": brief.generated_at,
        "pools_seen": brief.pools_seen,
        "tokens_screened": brief.tokens_screened,
        "error": brief.error,
        "entries": [
            {
                "mint": entry.pool.mint,
                "symbol": entry.pool.symbol,
                "pool_address": entry.pool.pool_address,
                "pool_name": entry.pool.pool_name,
                "reserve_usd": entry.pool.reserve_usd,
                "pool_created_at": entry.pool.pool_created_at,
                "verdict": derived_verdict(entry.report)[0],
                "gate": decide(entry.report)[0],
                "plain_summary": plain_summary(entry.report),
                "checks": {
                    name: {"status": status, "detail": detail}
                    for name, (status, detail) in evidence_checks(entry.report).items()
                },
                "sources": entry.report.sources,
            }
            for entry in brief.entries
        ],
        "attribution": ATTRIBUTION,
    }
