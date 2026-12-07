"""RugCheck report client (keyless, read-only).

CoinGecko has no honeypot flag, so the honeypot check reads RugCheck
(api.rugcheck.xyz), the Solana-native security scanner. Its report
carries `rugged`, a risk `score` / `score_normalised`, and a `risks`
list whose entries carry a `level` (danger / warn / info).

Verified live Dec 7, 2026 for WSOL and USDC (score 1, rugged False,
no risks). A token RugCheck has not indexed answers 404 — that is
UNKNOWN ("no RugCheck coverage"), never evidence of safety or danger.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

RUGCHECK_BASE = "https://api.rugcheck.xyz/v1"


@dataclass
class RugCheckResult:
    ok: bool
    data: dict | None = None
    error: str | None = None
    status_code: int | None = None
    source_url: str = ""


def get_report(mint: str, timeout: int = 30) -> RugCheckResult:
    """Fetch the RugCheck report for one Solana mint."""
    url = f"{RUGCHECK_BASE}/tokens/{mint}/report"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "solana-safety-agent/0.1 (Long Tail hackathon)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return RugCheckResult(
                ok=True,
                data=json.loads(resp.read().decode("utf-8")),
                status_code=resp.status,
                source_url=url,
            )
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:200]
        return RugCheckResult(
            ok=False,
            error=f"HTTP {exc.code}: {body}",
            status_code=exc.code,
            source_url=url,
        )
    except urllib.error.URLError as exc:
        return RugCheckResult(
            ok=False, error=f"network error: {exc.reason}", source_url=url
        )
