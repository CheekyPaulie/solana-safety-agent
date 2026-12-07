"""Minimal Solana JSON-RPC client (stdlib only) for mint account reads.

The mint/freeze authority check reads the chain directly — no API key,
no third party. It calls `getAccountInfo` on the mint and parses the
82-byte SPL Token mint layout:

    offset  0: mint_authority_option (u32 LE) — 0 = renounced
    offset  4: mint_authority (32 bytes)
    offset 36: supply (u64 LE) — NOT used (see note below)
    offset 44: decimals (u8)
    offset 45: is_initialized (u8)
    offset 46: freeze_authority_option (u32 LE) — 0 = renounced
    offset 50: freeze_authority (32 bytes)

Verified live Dec 7, 2026 against RugCheck for WSOL (both renounced)
and USDC (both set). Supply bytes read 0 for WSOL on the public RPC,
so supply is deliberately not parsed or reported.
"""

from __future__ import annotations

import base64
import json
import struct
import urllib.error
import urllib.request
from dataclasses import dataclass

from . import config

MINT_ACCOUNT_BYTES = 82


@dataclass
class MintAuthority:
    """What the chain says about a mint's authorities.

    `None` means "could not determine" (RPC error, missing account,
    short data) — the check reports UNKNOWN, never a guess.
    """

    mint_authority_set: bool | None = None
    freeze_authority_set: bool | None = None
    error: str | None = None


def parse_mint_account(data_b64: str) -> MintAuthority:
    """Parse base64 mint account data into authority flags."""
    try:
        raw = base64.b64decode(data_b64, validate=True)
    except Exception as exc:
        return MintAuthority(error=f"mint account data is not valid base64: {exc}")
    if len(raw) < MINT_ACCOUNT_BYTES:
        return MintAuthority(
            error=f"mint account data too short ({len(raw)} bytes, need 82)"
        )
    mint_opt = struct.unpack("<I", raw[0:4])[0]
    freeze_opt = struct.unpack("<I", raw[46:50])[0]
    return MintAuthority(
        mint_authority_set=mint_opt != 0,
        freeze_authority_set=freeze_opt != 0,
    )


def get_mint_account(
    mint: str, rpc_url: str | None = None, timeout: int = 30
) -> MintAuthority:
    """Fetch and parse a mint account from Solana RPC."""
    url = (rpc_url or config.solana_rpc_url()).rstrip("/")
    payload = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getAccountInfo",
            "params": [mint, {"encoding": "base64"}],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "solana-safety-agent/0.1 (Long Tail hackathon)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return MintAuthority(error=f"Solana RPC HTTP {exc.code}")
    except urllib.error.URLError as exc:
        return MintAuthority(error=f"Solana RPC network error: {exc.reason}")
    except Exception as exc:  # malformed JSON etc.
        return MintAuthority(error=f"Solana RPC unreadable response: {exc}")
    if body.get("error"):
        return MintAuthority(error=f"Solana RPC error: {body['error']}")
    value = (body.get("result") or {}).get("value")
    if value is None:
        return MintAuthority(error="mint account not found on Solana RPC")
    data = value.get("data") or []
    if not data or not isinstance(data[0], str):
        return MintAuthority(error="mint account returned no base64 data")
    return parse_mint_account(data[0])
