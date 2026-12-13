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

Dec 8 port (landed Dec 7, a day early): all 8 checks run live.
`token_info`, `liquidity`, `price_history`, `recent_trades`,
`holder_concentration` and `categories_comparables` read CoinGecko
(Analyst key for the five key-gated ones); `mint_freeze_authority`
reads Solana RPC directly; `honeypot` reads RugCheck. Each check is a
pure `_assess_*` function over fetched data plus a thin live wrapper,
so the rules are testable offline against captured fixtures.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from . import config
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

# Check -> source. `key` means the endpoint 401s on the keyless tier
# and needs the Analyst key (claimed Dec 7).
CHECK_SOURCES = {
    "token_info": "GET /onchain/networks/solana/tokens/{mint} (works keyless)",
    "mint_freeze_authority": "Solana RPC getAccountInfo on the mint (keyless)",
    "holder_concentration": "GET /onchain/networks/solana/tokens/{mint}/top_holders (key)",
    "liquidity": "GET /onchain/networks/solana/tokens/{mint}/pools (key)",
    "price_history": "GET /onchain/networks/solana/pools/{pool_address}/ohlcv/day on the deepest stable-pair pool (key); token OHLCV fallback",
    "recent_trades": "GET /onchain/networks/solana/tokens/{mint}/trades (key)",
    "categories_comparables": "GET /coins/{coin_id} (works keyless)",
    "honeypot": "RugCheck report (keyless) — CoinGecko has no honeypot flag",
}


@dataclass
class SafetyReport:
    mint: str
    verdict: str  # SAFE | WATCH | AVOID
    checks: dict[str, tuple[str, str]] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    # check name -> the URL its evidence came from (Dec 9 memo links
    # each check row to its own source).
    check_sources: dict[str, str] = field(default_factory=dict)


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


def evidence_checks(report: SafetyReport) -> dict[str, tuple[str, str]]:
    """The 8 named checks, coerced: a missing entry, a wrong shape, or
    an unrecognized status becomes UNKNOWN ("no evidence"). Extra keys
    are dropped here — the gate still sees them, but the memo and the
    brief only ever reason about the 8 named checks."""
    return {
        name: _coerce_check(name, (report.checks or {}).get(name))
        for name in CHECK_NAMES
    }


def derived_verdict(report: SafetyReport) -> tuple[str, list[str]]:
    """The verdict re-derived from the coerced checks, never the
    report's own verdict label. In the normal flow (reports built by
    screen_token) this agrees with report.verdict exactly; for a
    forged or hand-built report it is the honest one."""
    return _verdict(evidence_checks(report))


# -- checks ----------------------------------------------------------

_BASE58 = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")


def is_valid_mint(mint: str) -> bool:
    """A Solana mint is a base58 address, 32-44 characters."""
    return (
        isinstance(mint, str)
        and 32 <= len(mint) <= 44
        and all(c in _BASE58 for c in mint)
    )


# -- pure assessors ------------------------------------------------
# Each takes already-fetched data and returns (status, detail). They
# never touch the network, so tests run them offline against captured
# fixtures. Thresholds are documented per function; none of them
# invents data — bad or missing input is UNKNOWN (or FAIL where the
# data itself says "no market"), never a guess.

STABLE_SYMBOLS = ("USDC", "USDT", "DAI", "USDH", "PYUSD", "FDUSD")


def _num(value, default: float = 0.0) -> float:
    """Parse a number that may arrive as a string, else the default."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _pct(value) -> float | None:
    """Parse a number that may arrive as a string, else None. Unlike
    _num, this does NOT invent a zero: callers that need to tell
    "genuinely 0" apart from "unreadable" use this (Dot review, Dec 7:
    defaulting to 0 let unparseable holder percentages PASS and a
    missing RugCheck score print as "score 0")."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _assess_mint_freeze(account) -> tuple[str, str]:
    """Authorities still held are a known caution, not proof of malice
    (USDC legitimately keeps both) — so set authorities are WATCH,
    never FAIL. Renounced = PASS. Unreadable = UNKNOWN."""
    if account is None or getattr(account, "error", None):
        reason = getattr(account, "error", None) or "no mint account data"
        return ("UNKNOWN", f"mint/freeze authorities unreadable — {reason}")
    if account.mint_authority_set is None or account.freeze_authority_set is None:
        return ("UNKNOWN", "mint/freeze authorities unreadable — RPC gave no flags")
    held = []
    if account.mint_authority_set:
        held.append("mint authority still held — supply can grow")
    if account.freeze_authority_set:
        held.append("freeze authority still held — accounts can be frozen")
    if held:
        return ("WATCH", "; ".join(held) + " — data: Solana RPC")
    return ("PASS", "mint and freeze authorities renounced — data: Solana RPC")


def _assess_holders(holders_data) -> tuple[str, str]:
    """Top-10 share of supply. PASS <= 50%, WATCH 50-70%, FAIL > 70%
    or a single holder over 50%. WSOL (59.6%, top holder an LP) is the
    calibration point for WATCH; USDC (42.4%) for PASS."""
    if not isinstance(holders_data, dict):
        return ("UNKNOWN", "holder data missing — CoinGecko top_holders unreadable")
    holders = (holders_data.get("data") or {}).get("attributes", {}).get("holders")
    if not holders:
        return ("UNKNOWN", "holder data missing — CoinGecko has no top holders for this token")
    parsed = [(_pct(h.get("percentage")), h) for h in holders]
    if not any(p is not None for p, _ in parsed):
        return ("UNKNOWN", "holder data unreadable — no holder percentages parsed from CoinGecko data")
    top = sorted(parsed, key=lambda ph: ph[0] or 0.0, reverse=True)
    top10 = sum(p or 0.0 for p, _ in top[:10])
    top1, top1_holder = top[0]
    label = top1_holder.get("label")
    detail = f"top 10 hold {top10:.1f}%"
    if top1 is not None:
        detail += f", top holder {top1:.1f}%"
        if label:
            detail += f" ({label})"
    detail += " — data: CoinGecko"
    if top1 is not None and top1 > 50:
        return ("FAIL", detail + " — one holder controls a majority")
    if top10 > 70:
        return ("FAIL", detail + " — heavily concentrated")
    if top10 > 50:
        return ("WATCH", detail + " — concentrated")
    return ("PASS", detail)


def _assess_liquidity(pools_data) -> tuple[str, str]:
    """Deepest single pool's reserve. >= $500k PASS, $50k-500k WATCH,
    < $50k FAIL. No pools at all is FAIL (no market), not UNKNOWN —
    the call succeeded and the answer is "nothing trades"."""
    if not isinstance(pools_data, dict):
        return ("UNKNOWN", "pool data missing — CoinGecko token pools unreadable")
    pools = pools_data.get("data") or []
    if not pools:
        return ("FAIL", "no pools on CoinGecko Solana — no market to trade in")
    best = max(pools, key=lambda p: _num((p.get("attributes") or {}).get("reserve_in_usd")))
    attrs = best.get("attributes") or {}
    reserve = _pct(attrs.get("reserve_in_usd"))
    if reserve is None:
        return (
            "UNKNOWN",
            f"deepest pool {attrs.get('name', '?')} reserve unreadable — "
            "CoinGecko reserve did not parse",
        )
    detail = (
        f"deepest pool {attrs.get('name', '?')} holds ${reserve:,.0f} "
        f"across {len(pools)} pool(s) — data: CoinGecko"
    )
    if reserve >= 500_000:
        return ("PASS", detail)
    if reserve >= 50_000:
        return ("WATCH", detail + " — thin liquidity")
    return ("FAIL", detail + " — very thin liquidity")


def _pick_price_pool(pools_data) -> tuple[str, str] | None:
    """Deepest stable-pair pool (name contains USDC/USDT/...) by reserve.
    Returns (pool_address, pool_name) or None. Pool OHLCV takes the
    on-chain pool ADDRESS, not the solana_... id."""
    if not isinstance(pools_data, dict):
        return None
    stable = []
    for pool in pools_data.get("data") or []:
        attrs = pool.get("attributes") or {}
        name = (attrs.get("name") or "").upper()
        if any(sym in name for sym in STABLE_SYMBOLS):
            stable.append(( _num(attrs.get("reserve_in_usd")), attrs.get("address"), attrs.get("name")))
    if not stable:
        return None
    stable.sort(reverse=True)
    _, address, name = stable[0]
    if not address:
        return None
    return (address, name or "?")


def _assess_price_history(candles) -> tuple[str, str]:
    """24h close-to-close change from daily candles. Needs >= 2
    candles. <= -50% FAIL (crash/rug-like), -50..-30% or > +50% WATCH,
    else PASS."""
    if not isinstance(candles, list) or len(candles) < 2:
        return ("UNKNOWN", "price history missing — fewer than 2 daily candles from CoinGecko")
    try:
        # CoinGecko returns candles newest-first; sort oldest-first so
        # the last two are the most recent two days.
        ordered = sorted(candles, key=lambda c: c[0])
        prev_close = float(ordered[-2][4])
        last_close = float(ordered[-1][4])
    except (TypeError, ValueError, IndexError):
        return ("UNKNOWN", "price history unreadable — candle data malformed")
    if prev_close <= 0:
        return ("UNKNOWN", "price history unreadable — previous close is zero")
    change = (last_close - prev_close) / prev_close * 100
    detail = f"24h change {change:+.1f}% over {len(candles)} daily candle(s) — data: CoinGecko"
    if change <= -50:
        return ("FAIL", detail + " — price halved in a day")
    if change < -30 or change > 50:
        return ("WATCH", detail + " — large daily move")
    return ("PASS", detail)


def _assess_trades(trades_data) -> tuple[str, str]:
    """Recent trading activity (last 300 trades, token-wide). Empty is
    FAIL (dead market). Buy/sell imbalance over 80% either way is
    WATCH; otherwise PASS."""
    if not isinstance(trades_data, dict):
        return ("UNKNOWN", "trade data missing — CoinGecko token trades unreadable")
    trades = trades_data.get("data") or []
    if not trades:
        return ("FAIL", "no recent trades on CoinGecko — market looks dead")
    kinds = [str((t.get("attributes") or {}).get("kind") or "").lower() for t in trades]
    buys = sum(1 for kind in kinds if kind == "buy")
    sells = sum(1 for kind in kinds if kind == "sell")
    total = buys + sells
    if total == 0:
        return ("UNKNOWN", "trade data unreadable — no recognizable buy/sell kinds in CoinGecko data")
    sell_share = sells / total * 100
    buy_share = buys / total * 100
    detail = f"{len(trades)} recent trades: {buys} buys / {sells} sells — data: CoinGecko"
    if sell_share > 80:
        return ("WATCH", detail + " — heavy selling")
    if buy_share > 80:
        return ("WATCH", detail + " — heavy buying")
    return ("PASS", detail)


def _assess_categories(coin_data) -> tuple[str, str]:
    """A CoinGecko coin page with categories grounds the token in a
    known set. No coin page (unlisted token) is WATCH, not FAIL —
    unverified, not condemned."""
    if coin_data is None:
        return ("WATCH", "no CoinGecko coin page — unlisted, no categories or comparables")
    if not isinstance(coin_data, dict):
        return ("UNKNOWN", "coin data unreadable — CoinGecko coins/{id} malformed")
    categories = coin_data.get("categories") or []
    rank = coin_data.get("market_cap_rank")
    if not categories:
        detail = "listed on CoinGecko but no categories — nothing to compare against"
        if rank:
            detail += f" — market-cap rank #{rank}"
        detail += " — data: CoinGecko"
        return ("WATCH", detail)
    detail = "listed on CoinGecko"
    detail += f" — categories: {', '.join(categories[:3])}"
    if rank:
        detail += f" — market-cap rank #{rank}"
    detail += " — data: CoinGecko"
    return ("PASS", detail)


def _assess_honeypot(report_data) -> tuple[str, str]:
    """RugCheck: rugged or a danger-level risk is FAIL; a warn-level
    risk or a normalised score >= 50 is WATCH; otherwise PASS.
    No RugCheck coverage is UNKNOWN."""
    if not isinstance(report_data, dict):
        return ("UNKNOWN", "honeypot data missing — no RugCheck report for this token")
    if report_data.get("rugged") is True:
        return ("FAIL", "RugCheck flags this token as rugged — data: RugCheck")
    risks = report_data.get("risks") or []
    danger = [r for r in risks if isinstance(r, dict) and (r.get("level") or "").lower() == "danger"]
    warn = [r for r in risks if isinstance(r, dict) and (r.get("level") or "").lower() == "warn"]
    # A score that was never in the report must never be printed as 0
    # (Dot review, Dec 7: "RugCheck score 0" is an invented number).
    score = _pct(report_data.get("score_normalised"))
    if score is None:
        score = _pct(report_data.get("score"))
    detail = f"RugCheck score {score:.0f}" if score is not None else "RugCheck score not reported"
    if danger:
        names = ", ".join(str(r.get("name", "?")) for r in danger[:3])
        return ("FAIL", detail + f" — danger risk(s): {names} — data: RugCheck")
    if warn or (score is not None and score >= 50):
        names = ", ".join(str(r.get("name", "?")) for r in warn[:3])
        extra = f" — warn risk(s): {names}" if names else ""
        return ("WATCH", detail + extra + " — data: RugCheck")
    return ("PASS", detail + ", no risks flagged — data: RugCheck")


# -- live wrappers ---------------------------------------------------
# Each calls one source and maps its failure modes onto the assessors.
# needs_key (401) and 404-no-coverage are UNKNOWN with the reason named.

def _check_mint_freeze(mint: str, rpc) -> tuple[str, str]:
    from .solana_rpc import MintAuthority, get_mint_account

    account = rpc(mint) if callable(rpc) else get_mint_account(mint)
    if not isinstance(account, MintAuthority):
        return ("UNKNOWN", "mint/freeze authorities unreadable — unexpected RPC result")
    return _assess_mint_freeze(account)


def _check_holders(mint: str, client: CoinGeckoClient) -> tuple[str, str]:
    result = client.get_top_holders(mint)
    if not result.ok:
        if result.needs_key:
            return ("UNKNOWN", "holder data needs a CoinGecko API key — claim Analyst access")
        if result.status_code == 404:
            return ("UNKNOWN", "holder data missing — CoinGecko has no top holders for this token")
        return ("UNKNOWN", f"holder data unreadable — {result.error or 'no data'}")
    return _assess_holders(result.data)


def _check_liquidity(pools_result) -> tuple[str, str]:
    if not pools_result.ok:
        if pools_result.needs_key:
            return ("UNKNOWN", "liquidity data needs a CoinGecko API key — claim Analyst access")
        if pools_result.status_code == 404:
            return ("FAIL", "no pools on CoinGecko Solana — no market to trade in")
        return ("UNKNOWN", f"liquidity data unreadable — {pools_result.error or 'no data'}")
    return _assess_liquidity(pools_result.data)


def _check_price_history(
    mint: str, client: CoinGeckoClient, pools_data
) -> tuple[str, str]:
    """Stable-pair pool OHLCV first; token OHLCV (most liquid pool)
    as fallback. Either way the rule is the same."""
    picked = _pick_price_pool(pools_data)
    if picked is not None:
        address, name = picked
        result = client.get_pool_ohlcv(address, "day", 30)
        if result.ok:
            candles = (result.data or {}).get("data", {}).get("attributes", {}).get("ohlcv_list")
            status, detail = _assess_price_history(candles)
            return (status, detail.replace("— data: CoinGecko", f"— pool {name} — data: CoinGecko"))
        if not result.needs_key and result.status_code != 404:
            return ("UNKNOWN", f"price history unreadable — {result.error or 'no data'}")
    result = client.get_token_ohlcv(mint, "day", 30)
    if not result.ok:
        if result.needs_key:
            return ("UNKNOWN", "price history needs a CoinGecko API key — claim Analyst access")
        return ("UNKNOWN", f"price history unreadable — {result.error or 'no data'}")
    candles = (result.data or {}).get("data", {}).get("attributes", {}).get("ohlcv_list")
    return _assess_price_history(candles)


def _check_trades(mint: str, client: CoinGeckoClient) -> tuple[str, str]:
    result = client.get_token_trades(mint)
    if not result.ok:
        if result.needs_key:
            return ("UNKNOWN", "trade data needs a CoinGecko API key — claim Analyst access")
        if result.status_code == 404:
            return ("FAIL", "no recent trades on CoinGecko — market looks dead")
        return ("UNKNOWN", f"trade data unreadable — {result.error or 'no data'}")
    return _assess_trades(result.data)


def _check_categories(
    coin_id: str | None, client: CoinGeckoClient, token_info_ok: bool = True
) -> tuple[str, str]:
    if not token_info_ok:
        # The coin id comes from token info — if that call failed, we
        # do not know whether the token is listed. UNKNOWN, not WATCH.
        return ("UNKNOWN", "coin id unknown — token info unavailable, cannot check categories")
    if not coin_id:
        return ("WATCH", "no CoinGecko coin page — unlisted, no categories or comparables")
    result = client.get_coin(coin_id)
    if not result.ok:
        if result.needs_key:
            return ("UNKNOWN", "category data needs a CoinGecko API key — claim Analyst access")
        if result.status_code == 404:
            return ("WATCH", "no CoinGecko coin page — unlisted, no categories or comparables")
        return ("UNKNOWN", f"category data unreadable — {result.error or 'no data'}")
    return _assess_categories(result.data)


def _check_honeypot(mint: str, rugcheck) -> tuple[str, str]:
    from .rugcheck_client import get_report

    result = rugcheck(mint) if callable(rugcheck) else get_report(mint)
    if not result.ok:
        if result.status_code == 404:
            return ("UNKNOWN", "honeypot data missing — RugCheck has no report for this token")
        return ("UNKNOWN", f"honeypot data unreadable — {result.error or 'no data'}")
    return _assess_honeypot(result.data)


def screen_token(
    mint: str,
    client: CoinGeckoClient | None = None,
    rpc=None,
    rugcheck=None,
) -> SafetyReport:
    """Screen one Solana mint. Returns a SafetyReport; the verdict never
    rests on a check that did not run. `rpc`/`rugcheck` are injectable
    callables (mint -> result) for offline tests; live runs use the
    real Solana RPC and RugCheck clients."""
    client = client or CoinGeckoClient()
    if not is_valid_mint(mint):
        return SafetyReport(
            mint=mint,
            verdict="AVOID",
            checks={"token_info": ("FAIL", "not a valid Solana mint address")},
            reasons=["token info: not a valid Solana mint address"],
            sources=[],
        )
    sources: list[str] = []
    check_sources: dict[str, str] = {}
    checks: dict[str, tuple[str, str]] = {}

    info = client.get_token_info(mint)
    checks["token_info"] = _token_info_from(info)
    token_info_url = (
        info.source_url
        or f"https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/{mint}"
    )
    sources.append(token_info_url)
    check_sources["token_info"] = token_info_url
    coin_id = None
    if info.ok:
        coin_id = ((info.data or {}).get("data", {}).get("attributes", {}) or {}).get("coingecko_coin_id")

    pools_result = client.get_token_pools(mint)
    pools_url = (
        pools_result.source_url
        or f"https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/{mint}/pools"
    )
    sources.append(pools_url)
    check_sources["liquidity"] = pools_url
    checks["liquidity"] = _check_liquidity(pools_result)
    pools_data = pools_result.data if pools_result.ok else None

    checks["mint_freeze_authority"] = _check_mint_freeze(mint, rpc)
    rpc_url = config.solana_rpc_url()
    sources.append(f"{rpc_url} (getAccountInfo)")
    check_sources["mint_freeze_authority"] = rpc_url

    checks["holder_concentration"] = _check_holders(mint, client)
    holders_url = f"https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/{mint}/top_holders"
    sources.append(holders_url)
    check_sources["holder_concentration"] = holders_url

    checks["price_history"] = _check_price_history(mint, client, pools_data)
    picked = _pick_price_pool(pools_data)
    if picked is not None:
        ohlcv_url = f"https://api.coingecko.com/api/v3/onchain/networks/solana/pools/{picked[0]}/ohlcv/day"
    else:
        ohlcv_url = f"https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/{mint}/ohlcv/day"
    sources.append(ohlcv_url)
    check_sources["price_history"] = ohlcv_url

    checks["recent_trades"] = _check_trades(mint, client)
    trades_url = f"https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/{mint}/trades"
    sources.append(trades_url)
    check_sources["recent_trades"] = trades_url

    checks["categories_comparables"] = _check_categories(coin_id, client, token_info_ok=info.ok)
    if coin_id:
        coin_url = f"https://api.coingecko.com/api/v3/coins/{coin_id}"
        sources.append(coin_url)
        check_sources["categories_comparables"] = coin_url

    checks["honeypot"] = _check_honeypot(mint, rugcheck)
    rugcheck_url = f"https://api.rugcheck.xyz/v1/tokens/{mint}/report"
    sources.append(rugcheck_url)
    check_sources["honeypot"] = rugcheck_url

    verdict, reasons = _verdict(checks)
    return SafetyReport(
        mint=mint,
        verdict=verdict,
        checks=checks,
        reasons=reasons,
        sources=sources,
        check_sources=check_sources,
    )


def _token_info_from(info) -> tuple[str, str]:
    """Token-info check from an already-fetched result (screen_token
    fetches once and reuses it for the coin id)."""
    if not info.ok:
        if info.needs_key:
            return ("UNKNOWN", "token info needs a CoinGecko API key — claim Analyst access")
        return ("FAIL", f"token not found on CoinGecko Solana — {info.error or 'no data'}")
    attrs = (info.data or {}).get("data", {}).get("attributes", {}) or {}
    name = attrs.get("name")
    symbol = attrs.get("symbol")
    if not name or not symbol:
        return ("UNKNOWN", "token listed but name/symbol missing from CoinGecko data")
    # Parse defensively (Dot pre-submission review, Dec 13): a price or
    # FDV arriving as a blank/garbled string — or NaN/inf — is "not
    # reported", never a crash and never a printed invention. An
    # unparseable price takes the same WATCH path as a missing one.
    price = _pct(attrs.get("price_usd"))
    if price is not None and not math.isfinite(price):
        price = None
    fdv = _pct(attrs.get("fdv_usd"))
    if fdv is not None and not math.isfinite(fdv):
        fdv = None
    detail = f"{name} ({symbol}), {attrs.get('decimals')} decimals"
    if price is not None:
        detail += f", price ${float(price):,.6g}".rstrip("0").rstrip(".")
    if fdv is not None:
        detail += f", FDV ${float(fdv):,.0f}"
    detail += " — data: CoinGecko"
    if price is None:
        return ("WATCH", detail + "; no live price in CoinGecko data")
    return ("PASS", detail)
