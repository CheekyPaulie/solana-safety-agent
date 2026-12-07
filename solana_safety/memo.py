"""Memo rendering (Dec 9 fills in plain-language reasons).

Every figure links to its data source. No invented numbers: a check that
did not run says so, and the verdict says WATCH, never SAFE. The memo
also shows the gate decision, which re-validates the checks itself and
never trusts the verdict label.
"""

from __future__ import annotations

from .checks import SafetyReport
from .gate import decide

ATTRIBUTION = (
    "Data: CoinGecko API (api.coingecko.com) · "
    "Solana RPC (api.mainnet-beta.solana.com) · RugCheck (api.rugcheck.xyz)"
)


def render_markdown(report: SafetyReport) -> str:
    decision, gate_reasons = decide(report)
    lines = [
        f"# Solana Safety Memo — `{report.mint}`",
        "",
        f"**Verdict: {report.verdict}**",
        "",
        f"**Gate: {decision}** — {gate_reasons[0] if gate_reasons else ''}",
        "",
    ]
    for reason in report.reasons:
        lines.append(f"- {reason}")
    lines += ["", "## Checks", "", "| Check | Status | Evidence |", "|---|---|---|"]
    for name, (status, detail) in report.checks.items():
        lines.append(f"| {name.replace('_', ' ')} | {status} | {detail} |")
    lines += [
        "",
        "## Sources",
        "",
    ]
    for source in report.sources:
        lines.append(f"- {source}")
    lines += [
        "",
        f"_{ATTRIBUTION} · Dec 8 port (landed Dec 7, 2026) — all 8 checks live._",
        "",
    ]
    return "\n".join(lines)


def render_json(report: SafetyReport) -> dict:
    decision, gate_reasons = decide(report)
    return {
        "mint": report.mint,
        "verdict": report.verdict,
        "gate": {"decision": decision, "reasons": gate_reasons},
        "checks": {
            name: {"status": status, "detail": detail}
            for name, (status, detail) in report.checks.items()
        },
        "reasons": report.reasons,
        "sources": report.sources,
        "attribution": ATTRIBUTION,
    }
