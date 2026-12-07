"""Solana Safety checks + verdict.

Written fresh for Solana — this is NOT Trident's `_verdict` copied over.
It inherits only the discipline Trident's Dec 6 hardening established:

- A verdict rests on ALL 8 checks, named. A missing check, a wrong
  shape, or an unrecognized status is UNKNOWN ("no evidence"), never
  silently skipped.
- UNKNOWN (missing data) is NOT WATCH (a known caution flag). A check
  that could not run blocks SAFE; it never approves on its absence.
- SAFE is reserved for a complete report in which every check passed.
- The gate (Dec 8) must enforce the PASS statuses itself, not trust the
  verdict label — see docs/ARCHITECTURE.md.

Dec 7 status: `token_info` runs live against CoinGecko (the wiring
proof). The other 7 checks are UNKNOWN stubs — each names the endpoint
Dec 8 will fill in. Nothing can claim SAFE on the scaffold.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .coingecko_client import CoinGeckoClient

CHECK_NAMES = (
    "token_info",
    "mint_freeze_authority",
    "holder_concentration",
    "liquidity",
    "price_history",
    "recent_trades",
    "categories_comparables",
    "honeypot",
)

ALLOWED_STATUSES = ("PASS", "FAIL", "WATCH", "UNKNOWN")

# Check -> CoinGecko (or Solana RPC) source Dec 8 fills in. `key` means
# the endpoint 401s on the keyless tier and needs the Analyst key.
CHECK_SOURCES = {
    "token_info": "GET /onchain/networks/solana/tokens/{mint} (works keyless)",
    "mint_freeze_authority": "Solana RPC getAccountInfo / token metadata (Dec 8)",
    "holder_concentration": "GET /onchain/networks/solana/tokens/{mint}/top_holders (key)",
    "liquidity": "GET /onchain/networks/solana/tokens/{mint}/pools (key)",
    "price_history": "GET /onchain/networks/solana/pools/{pool}/ohlcv/{timeframe} (key)",
    "recent_trades": "GET /onchain/networks/solana/pools/{pool}/trades (key)",
    "categories_comparables": "GET /coins/{coin_id} (works keyless)",
    "honeypot": "TBD Dec 8 — CoinGecko has no direct honeypot flag (see docs/ARCHITECTURE.md)",
}


@dataclass
class SafetyReport:
    mint: str
    verdict: str  # SAFE | WATCH | AVOID
    checks: dict[str, tuple[str, str]] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)


def _safe_detail(detail) -> str:
    """Coerce a check detail to a plain string. A non-string detail is
    stringified; an object whose __str__ raises becomes a placeholder
    instead of crashing _verdict when reasons are formatted."""
    if isinstance(detail, str):
        return detail
    try:
        return str(detail)
    except Exception:
        return "<unprintable detail>"


def _coerce_check(name: str, entry) -> tuple[str, str]:
    """Normalize one check entry. A missing entry, a wrong shape (not a
    2-item tuple/list with a string status), or an unrecognized status
    becomes UNKNOWN ("no evidence"). A malformed entry can never crash
    _verdict or silently contribute to a SAFE."""
    label = name.replace("_", " ")
    if entry is None:
        return ("UNKNOWN", f"{label}: no evidence — check missing from report")
    if not isinstance(entry, (tuple, list)) or len(entry) != 2 or not isinstance(entry[0], str):
        return ("UNKNOWN", f"{label}: invalid check shape — treated as no evidence")
    if entry[0] not in ALLOWED_STATUSES:
        return ("UNKNOWN", f"{label}: invalid status {entry[0]!r} — treated as no evidence")
    return (entry[0], _safe_detail(entry[1]))


_STATUS_RE = re.compile(r"^\s*([A-Z]+)\s*:")


def parse_statuses(checks: dict | None) -> dict[str, str | None]:
    """Strictly parse 'STATUS: detail' strings. A value that is not a
    string, or a string without a 'STATUS:' prefix, parses to None.
    The gate uses this — it never calls .split() on untrusted values."""
    out: dict[str, str | None] = {}
    for name, result in (checks or {}).items():
        if not isinstance(result, str):
            out[name] = None
            continue
        match = _STATUS_RE.match(result)
        out[name] = match.group(1) if match else None
    return out


def _verdict(checks: dict[str, tuple[str, str]]) -> tuple[str, list[str]]:
    """Apply the verdict rules. Returns (verdict, reasons).

    SAFE: every check present and PASS. Anything else names the exact
    check that decided it. One deliberate exception: if the ONLY fail is
    `token_info` (the token is not known to CoinGecko at all) and there
    is no other FAIL and no WATCH/UNKNOWN, the verdict is WATCH — the
    token is unverified, treat with caution, not condemned. That is the
    Solana analog of Trident's verified-only FAIL exception.
    """
    normalized: dict[str, tuple[str, str]] = {}
    for name in CHECK_NAMES:
        normalized[name] = _coerce_check(name, checks.get(name))
    for name, entry in checks.items():
        if name not in CHECK_NAMES:
            normalized[name] = _coerce_check(name, entry)
    checks = normalized

    fails = {n: d for n, (s, d) in checks.items() if s == "FAIL"}
    watches = {n: d for n, (s, d) in checks.items() if s in ("WATCH", "UNKNOWN")}

    if fails:
        if "token_info" in fails and len(fails) == 1 and not watches:
            reasons = [
                "token info: token not known to CoinGecko on Solana — "
                "unverified, treat with caution"
            ]
            return "WATCH", reasons
        reasons = [
            f"{name.replace('_', ' ')}: {detail}"
            for name, detail in fails.items()
        ]
        return "AVOID", reasons
    if watches:
        reasons = [
            f"{name.replace('_', ' ')}: {detail}"
            for name, detail in watches.items()
        ]
        return "WATCH", reasons
    return "SAFE", ["all 8 checks passed"]


# -- checks ----------------------------------------------------------

_BASE58 = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")


def is_valid_mint(mint: str) -> bool:
    """A Solana mint is a base58 address, 32-44 characters."""
    return (
        isinstance(mint, str)
        and 32 <= len(mint) <= 44
        and all(c in _BASE58 for c in mint)
    )


def _check_token_info(mint: str, client: CoinGeckoClient) -> tuple[str, str]:
    """Live since Dec 7 (the wiring proof). Fails only when CoinGecko
    does not know the token; UNKNOWN when the data is missing or the
    endpoint needs a key."""
    result = client.get_token_info(mint)
    if not result.ok:
        if result.needs_key:
            return ("UNKNOWN", "token info needs a CoinGecko API key — claim Analyst access")
        return ("FAIL", f"token not found on CoinGecko Solana — {result.error or 'no data'}")
    attrs = (result.data or {}).get("data", {}).get("attributes", {}) or {}
    name = attrs.get("name")
    symbol = attrs.get("symbol")
    if not name or not symbol:
        return ("UNKNOWN", "token listed but name/symbol missing from CoinGecko data")
    price = attrs.get("price_usd")
    fdv = attrs.get("fdv_usd")
    detail = f"{name} ({symbol}), {attrs.get('decimals')} decimals"
    if price is not None:
        detail += f", price ${float(price):,.6g}".rstrip("0").rstrip(".")
    if fdv is not None:
        detail += f", FDV ${float(fdv):,.0f}"
    detail += " — data: CoinGecko"
    if price is None:
        return ("WATCH", detail + "; no live price in CoinGecko data")
    return ("PASS", detail)


def _stub(name: str) -> tuple[str, str]:
    return ("UNKNOWN", f"not yet implemented — lands Dec 8 ({CHECK_SOURCES[name]})")


def screen_token(mint: str, client: CoinGeckoClient | None = None) -> SafetyReport:
    """Screen one Solana mint. Returns a SafetyReport; the verdict never
    rests on a check that did not run."""
    client = client or CoinGeckoClient()
    if not is_valid_mint(mint):
        return SafetyReport(
            mint=mint,
            verdict="AVOID",
            checks={"token_info": ("FAIL", "not a valid Solana mint address")},
            reasons=["token info: not a valid Solana mint address"],
            sources=[],
        )
    checks: dict[str, tuple[str, str]] = {"token_info": _check_token_info(mint, client)}
    for name in CHECK_NAMES:
        if name not in checks:
            checks[name] = _stub(name)
    verdict, reasons = _verdict(checks)
    sources = [
        f"https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/{mint}"
    ]
    return SafetyReport(
        mint=mint, verdict=verdict, checks=checks, reasons=reasons, sources=sources
    )
