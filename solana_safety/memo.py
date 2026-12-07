"""Memo generator (Dec 9).

A memo has three layers, in this order:

1. Plain words — one short paragraph saying what the verdict means
   for a human, no jargon.
2. Why — one plain-language reason per check that decided the verdict,
   each paired with its technical evidence.
3. What would change this — the concrete condition that would flip
   each blocking check, so the reader knows what to watch for.

Then the full checks table (every figure linked to its own source),
the sources list, and attribution. No invented numbers: a check that
did not run says so, and the verdict says WATCH, never SAFE. The memo
also shows the gate decision, which re-validates the checks itself and
never trusts the verdict label.

Dot review fix (Dec 7): the memo derives its verdict, its plain-words
summary, and its "why" list from the coerced checks — never from
`report.verdict`. A forged SAFE hiding a FAIL prints AVOID here, and a
malformed check entry becomes UNKNOWN instead of crashing the render.
"""

from __future__ import annotations

from .checks import SafetyReport, derived_verdict, evidence_checks
from .gate import decide

ATTRIBUTION = (
    "Data: CoinGecko API (api.coingecko.com) · "
    "Solana RPC (api.mainnet-beta.solana.com) · RugCheck (api.rugcheck.xyz)"
)

# (check, status) -> plain-language sentence. The technical detail
# (figures, thresholds) stays in the checks table as evidence.
PLAIN_REASONS = {
    ("token_info", "PASS"): "CoinGecko knows this token — it's a real listed token with a live price.",
    ("token_info", "WATCH"): "CoinGecko lists this token, but there's no live price — so the price figures can't be checked.",
    ("token_info", "FAIL"): "CoinGecko doesn't list this token at all, so nothing here is verified.",
    ("token_info", "UNKNOWN"): "We couldn't confirm this token on CoinGecko — the data wasn't available.",
    ("mint_freeze_authority", "PASS"): "Nobody can mint new tokens or freeze accounts — those powers are renounced.",
    ("mint_freeze_authority", "WATCH"): "Someone still holds the power to mint new tokens or freeze accounts.",
    ("mint_freeze_authority", "UNKNOWN"): "We couldn't read the token's mint settings from Solana.",
    ("holder_concentration", "PASS"): "Ownership is spread out — no small group controls the supply.",
    ("holder_concentration", "WATCH"): "A small number of wallets hold a big share of the supply, so a few sellers could move the price a lot.",
    ("holder_concentration", "FAIL"): "Ownership is heavily concentrated — a handful of wallets control most of the supply.",
    ("holder_concentration", "UNKNOWN"): "We couldn't see who holds this token.",
    ("liquidity", "PASS"): "There's deep trading liquidity — you can buy or sell size without moving the price much.",
    ("liquidity", "WATCH"): "Liquidity is thin — big trades could move the price a lot.",
    ("liquidity", "FAIL"): "There's almost no liquidity — selling could be very hard.",
    ("liquidity", "UNKNOWN"): "We couldn't measure the trading liquidity.",
    ("price_history", "PASS"): "The price has been steady over the last day.",
    ("price_history", "WATCH"): "The price moved a lot in the last day — it's volatile right now.",
    ("price_history", "FAIL"): "The price crashed hard in the last day.",
    ("price_history", "UNKNOWN"): "We couldn't see recent price history.",
    ("recent_trades", "PASS"): "Trading is active and balanced between buyers and sellers.",
    ("recent_trades", "WATCH"): "Trading is lopsided — mostly buyers or mostly sellers right now.",
    ("recent_trades", "FAIL"): "There's almost no recent trading — the market looks dead.",
    ("recent_trades", "UNKNOWN"): "We couldn't see recent trades.",
    ("categories_comparables", "PASS"): "It's listed on CoinGecko in known categories, so it can be compared with peers.",
    ("categories_comparables", "WATCH"): "It isn't listed on CoinGecko, so there's nothing to compare it against.",
    ("categories_comparables", "UNKNOWN"): "We couldn't check its CoinGecko listing.",
    ("honeypot", "PASS"): "RugCheck found no rug-pull signals.",
    ("honeypot", "WATCH"): "RugCheck flagged some caution signs.",
    ("honeypot", "FAIL"): "RugCheck flags this as a rug or a serious risk.",
    ("honeypot", "UNKNOWN"): "RugCheck has no report for this token, so the honeypot check couldn't run.",
}

# check -> what would flip a blocking status to PASS.
WHAT_WOULD_CHANGE = {
    "token_info": "a CoinGecko listing with a live price",
    "mint_freeze_authority": "the mint and freeze authorities being renounced",
    "holder_concentration": "the top-10 holder share falling to 50% or below",
    "liquidity": "the deepest pool holding $500k or more",
    "price_history": "a calmer day — price move within 30% either way",
    "recent_trades": "active trading, roughly balanced between buys and sells",
    "categories_comparables": "a CoinGecko coin page with categories",
    "honeypot": "a clean RugCheck report with no risks flagged",
}


def plain_reason(check_name: str, status: str) -> str:
    """Plain-language sentence for one check outcome."""
    return PLAIN_REASONS.get(
        (check_name, status),
        f"The {check_name.replace('_', ' ')} check came back {status}.",
    )


def deciding_checks(report: SafetyReport) -> list[str]:
    """Checks that decided the verdict: every FAIL first, then every
    WATCH/UNKNOWN, in check order. Empty for a clean SAFE. Runs on the
    coerced checks, so a missing or malformed entry shows up as an
    UNKNOWN decider instead of crashing the render."""
    evidence = evidence_checks(report)
    fails = [n for n, (s, _) in evidence.items() if s == "FAIL"]
    others = [n for n, (s, _) in evidence.items() if s in ("WATCH", "UNKNOWN")]
    return fails + others


def plain_summary(report: SafetyReport) -> str:
    """One paragraph in plain words, derived from the gate decision and
    the coerced checks — never from report.verdict, so a forged SAFE
    cannot make the memo say "every check passed"."""
    decision, _ = decide(report)
    evidence = evidence_checks(report)
    fails = [n for n, (s, _) in evidence.items() if s == "FAIL"]
    others = [n for n, (s, _) in evidence.items() if s in ("WATCH", "UNKNOWN")]
    if decision == "APPROVED":
        return (
            "Looks clean. Every check passed — the token is listed, "
            "liquid, spread out, and shows no rug signals. Still do "
            "your own research: a clean memo is a snapshot, not a guarantee."
        )
    if decision == "HELD":
        first = (
            plain_reason(others[0], evidence[others[0]][0])
            if others
            else "Something in this report needs a closer look."
        )
        return (
            "Mostly fine, but something needs a closer look. " + first +
            " Treat it with caution until that clears up."
        )
    # BLOCKED: a FAIL, or a missing/misshapen check.
    if fails:
        first = plain_reason(fails[0], "FAIL")
        return (
            "Don't touch this one on current evidence. " + first +
            " The details below show exactly what failed."
        )
    first = (
        plain_reason(others[0], evidence[others[0]][0])
        if others
        else "A check in this report never ran."
    )
    return (
        "This report is incomplete — something never ran, so nothing "
        "here can be trusted yet. " + first
    )


def what_would_change(report: SafetyReport) -> list[str]:
    """One concrete condition per blocking check."""
    out = []
    evidence = evidence_checks(report)
    for name in deciding_checks(report):
        status, _ = evidence[name]
        label = name.replace("_", " ")
        if status == "UNKNOWN":
            out.append(f"{label}: get the data — {WHAT_WOULD_CHANGE[name]} would let this check run")
        elif status == "WATCH":
            out.append(f"{label}: {WHAT_WOULD_CHANGE[name]} would clear this")
        else:  # FAIL
            out.append(f"{label}: {WHAT_WOULD_CHANGE[name]} would clear this")
    if not out:
        out.append(
            "Re-check if the token's liquidity, holders, or authorities "
            "change — a new mint authority or a big holder sell-off would "
            "change this verdict."
        )
    return out


def render_markdown(report: SafetyReport) -> str:
    decision, gate_reasons = decide(report)
    verdict, _ = derived_verdict(report)
    evidence = evidence_checks(report)
    deciders = deciding_checks(report)
    lines = [
        f"# Solana Safety Memo — `{report.mint}`",
        "",
        f"**Verdict: {verdict}**",
        "",
        f"**Gate: {decision}** — {gate_reasons[0] if gate_reasons else ''}",
        "",
        "## In plain words",
        "",
        plain_summary(report),
        "",
        "## Why",
        "",
    ]
    if deciders:
        for name in deciders:
            status, detail = evidence[name]
            lines.append(f"- {plain_reason(name, status)} ({detail})")
    else:
        lines.append("- All 8 checks passed — see the table below for the evidence.")
    lines += ["", "## What would change this", ""]
    for item in what_would_change(report):
        lines.append(f"- {item}")
    lines += ["", "## Checks", "", "| Check | Status | Evidence | Source |", "|---|---|---|---|"]
    for name, (status, detail) in evidence.items():
        source = (report.check_sources or {}).get(name, "")
        source_cell = f"[link]({source})" if source else "—"
        lines.append(f"| {name.replace('_', ' ')} | {status} | {detail} | {source_cell} |")
    lines += ["", "## Sources", ""]
    for source in report.sources:
        lines.append(f"- {source}")
    lines += [
        "",
        f"_{ATTRIBUTION} · Dec 9 memo generator — all 8 checks live._",
        "",
    ]
    return "\n".join(lines)


def render_json(report: SafetyReport) -> dict:
    decision, gate_reasons = decide(report)
    verdict, reasons = derived_verdict(report)
    evidence = evidence_checks(report)
    deciders = deciding_checks(report)
    return {
        "mint": report.mint,
        "verdict": verdict,
        "plain_summary": plain_summary(report),
        "why": [
            {
                "check": name,
                "status": evidence[name][0],
                "plain": plain_reason(name, evidence[name][0]),
                "evidence": evidence[name][1],
            }
            for name in deciders
        ],
        "what_would_change": what_would_change(report),
        "gate": {"decision": decision, "reasons": gate_reasons},
        "checks": {
            name: {
                "status": status,
                "detail": detail,
                "source": (report.check_sources or {}).get(name, ""),
            }
            for name, (status, detail) in evidence.items()
        },
        "reasons": reasons,
        "sources": report.sources,
        "attribution": ATTRIBUTION,
    }
