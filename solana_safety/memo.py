"""Memo rendering (scaffold — Dec 9 fills in plain-language reasons).

Every figure links to its data source. No invented numbers: a check that
did not run says so, and the verdict says WATCH, never SAFE.
"""

from __future__ import annotations

from .checks import SafetyReport

ATTRIBUTION = "Data: CoinGecko API (api.coingecko.com)"


def render_markdown(report: SafetyReport) -> str:
    lines = [
        f"# Solana Safety Memo — `{report.mint}`",
        "",
        f"**Verdict: {report.verdict}**",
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
        f"_{ATTRIBUTION} · Scaffold build Dec 7, 2026 — 7 of 8 checks land Dec 8._",
        "",
    ]
    return "\n".join(lines)


def render_json(report: SafetyReport) -> dict:
    return {
        "mint": report.mint,
        "verdict": report.verdict,
        "checks": {
            name: {"status": status, "detail": detail}
            for name, (status, detail) in report.checks.items()
        },
        "reasons": report.reasons,
        "sources": report.sources,
        "attribution": ATTRIBUTION,
    }
