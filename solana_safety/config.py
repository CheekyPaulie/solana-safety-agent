"""Configuration: environment, CoinGecko tier, Solana network id.

Stdlib only. A `.env` file is supported (never committed) — see
`.env.example`. The public CoinGecko tier works with no key at all; a key
only widens which endpoints answer.
"""

from __future__ import annotations

import os
from pathlib import Path

# CoinGecko onchain network id for Solana (per the Long Tail rules).
SOLANA_NETWORK_ID = "solana"

SOLANA_RPC_URL_DEFAULT = "https://api.mainnet-beta.solana.com"

DEMO_BASE_URL = "https://api.coingecko.com/api/v3"
PRO_BASE_URL = "https://pro-api.coingecko.com/api/v3"


def _load_dotenv(path: Path | None = None) -> None:
    """Minimal `.env` loader. Never overwrites a real environment var."""
    env_path = path or Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def api_key() -> str | None:
    """The CoinGecko API key, or None on the keyless public tier."""
    return os.environ.get("COINGECKO_API_KEY") or None


def api_tier() -> str:
    """`demo` (api.coingecko.com) or `pro` (pro-api.coingecko.com)."""
    tier = os.environ.get("COINGECKO_API_TIER", "demo").strip().lower()
    return tier if tier in ("demo", "pro") else "demo"


def base_url() -> str:
    override = os.environ.get("COINGECKO_API_BASE_URL", "").strip()
    if override:
        return override.rstrip("/")
    return PRO_BASE_URL if api_tier() == "pro" else DEMO_BASE_URL


def api_key_header() -> tuple[str, str] | None:
    """The auth header for the configured tier, or None when keyless."""
    key = api_key()
    if not key:
        return None
    name = "x-cg-pro-api-key" if api_tier() == "pro" else "x-cg-demo-api-key"
    return (name, key)


def solana_rpc_url() -> str:
    return os.environ.get("SOLANA_RPC_URL", SOLANA_RPC_URL_DEFAULT).strip()
