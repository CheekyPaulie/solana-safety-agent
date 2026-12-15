"""Post-quantum readiness scan (added Dec 15, 2026 for the Quantum
Solana hackathon — the eight safety checks and the gate are untouched).

    python agent.py pq <address>

Give it any Solana address — a wallet, a token mint, a program — and
it reports where that account relies on cryptography that will need
replacing before quantum computers matter, in plain language.

What it looks for (a small, deliberately honest set of patterns, all
read from the account itself over Solana RPC):

- An ordinary Ed25519 account key. Every regular Solana address IS a
  public key, fully exposed on-chain. Ed25519 is an elliptic-curve
  scheme; a cryptographically relevant quantum computer running
  Shor's algorithm could derive the private key from it. Nothing is
  broken today — this is the key that will need a post-quantum
  replacement or migration path.
- An off-curve address. Program-derived addresses (PDAs) are
  chosen precisely so they are NOT valid curve points, and this
  scan reports exactly what the curve test proves: the address is
  not an ordinary Ed25519 public key, so no Ed25519 private key
  corresponds to it. (The scan cannot prove from an address alone
  how it was created, and does not claim to.)
- Live token mint / freeze authorities. Each one that is still set is
  an Ed25519 key with the same exposure; a renounced authority is not
  flagged.
- A program's upgrade authority (upgradeable loader). A live one is
  an Ed25519 key that can replace the program's code. A program with
  no upgrade authority, or one on the legacy loader, is a note.

What this scan NEVER does: it never calls an account quantum-safe or
quantum-proof. A scan with no flags means none of the patterns above
matched — nothing more. An account this scan cannot read is reported
as unreadable, never guessed at.

Solana's published plan targets post-quantum account security on
mainnet by March 31, 2027. This scan exists so a holder knows what
they hold before migration opens.
"""

from __future__ import annotations

import base64
import hashlib
import json
import struct
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from . import config

# --- well-known program addresses -------------------------------------------

SYSTEM_PROGRAM = "11111111111111111111111111111111"
TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
UPGRADEABLE_LOADER = "BPFLoaderUpgradeab1e11111111111111111111111"
LEGACY_LOADERS = (
    "BPFLoader111111111111111111111111111111111",
    "BPFLoader2111111111111111111111111111111111",
)

CAVEAT = (
    "This scan never certifies an account as quantum-safe or "
    "quantum-proof. A scan with no flags means none of the patterns "
    "it looks for matched — nothing more."
)
TIMING_NOTE = (
    "No quantum computer today can break Ed25519. Solana's published "
    "plan targets post-quantum account security on mainnet by "
    "March 31, 2027; this scan is about knowing what you hold before "
    "migration opens."
)

# --- base58 (Solana addresses) ------------------------------------------------

_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_B58_INDEX = {ch: i for i, ch in enumerate(_B58_ALPHABET)}


def b58decode(text: str) -> bytes:
    """Decode a base58 string. Raises ValueError on a bad character."""
    if not isinstance(text, str) or not text:
        raise ValueError("address is empty")
    num = 0
    for ch in text:
        if ch not in _B58_INDEX:
            raise ValueError(f"invalid base58 character {ch!r}")
        num = num * 58 + _B58_INDEX[ch]
    raw = num.to_bytes((num.bit_length() + 7) // 8, "big") if num else b""
    pad = len(text) - len(text.lstrip("1"))
    return b"\x00" * pad + raw


def b58encode(raw: bytes) -> str:
    num = int.from_bytes(raw, "big") if raw else 0
    chars = ""
    while num:
        num, rem = divmod(num, 58)
        chars = _B58_ALPHABET[rem] + chars
    pad = len(raw) - len(raw.lstrip(b"\x00"))
    return "1" * pad + (chars or "")


# --- Ed25519 curve membership ---------------------------------------------------
#
# Many Solana addresses are 32-byte compressed Ed25519 points.
# Ordinary keypair addresses decompress to a point on the curve;
# program-derived addresses (PDAs) are chosen precisely so they do
# NOT. Testing curve membership is therefore the standard way to
# tell an ordinary public key from an off-curve address — it proves
# "not an ordinary key", never "this is a PDA".

_P = 2**255 - 19
_D = (-121665 * pow(121666, _P - 2, _P)) % _P


def is_on_curve(point: bytes) -> bool:
    """True if the 32 bytes are a valid compressed Ed25519 point."""
    if len(point) != 32:
        return False
    y = int.from_bytes(point, "little") & ((1 << 255) - 1)
    sign = point[31] >> 7
    if y >= _P:
        return False
    yy = (y * y) % _P
    xx = ((yy - 1) * pow((_D * yy + 1) % _P, _P - 2, _P)) % _P
    if xx == 0:
        return sign == 0
    return pow(xx, (_P - 1) // 2, _P) == 1


# --- account reads ------------------------------------------------------------


@dataclass
class AccountData:
    owner: str | None = None
    executable: bool = False
    lamports: int = 0
    data: bytes = b""
    error: str | None = None


def _rpc_get_account(address: str, rpc_url: str | None, timeout: int) -> AccountData:
    url = (rpc_url or config.solana_rpc_url()).rstrip("/")
    payload = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getAccountInfo",
            # dataSlice: every pattern in this scan reads only the
            # account header (mint layout 82 bytes, program header 36,
            # program-data header 45), so fetch just the first 128
            # bytes — large program accounts otherwise truncate on
            # the public RPC.
            "params": [
                address,
                {"encoding": "base64", "dataSlice": {"offset": 0, "length": 128}},
            ],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "solana-safety-agent/0.2 (Quantum Solana hackathon)",
        },
    )
    body = None
    last_error: str | None = None
    for _attempt in range(2):  # one retry: the public RPC drops large reads
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            last_error = None
            break
        except urllib.error.HTTPError as exc:
            return AccountData(error=f"Solana RPC HTTP {exc.code}")
        except urllib.error.URLError as exc:
            last_error = f"Solana RPC network error: {exc.reason}"
        except Exception as exc:  # malformed JSON, dropped connection etc.
            last_error = f"Solana RPC unreadable response: {exc}"
    if body is None:
        return AccountData(error=last_error or "Solana RPC unreadable response")
    if body.get("error"):
        return AccountData(error=f"Solana RPC error: {body['error']}")
    value = (body.get("result") or {}).get("value")
    if value is None:
        return AccountData(error="account not found on Solana RPC")
    data = value.get("data") or []
    raw = b""
    if data and isinstance(data[0], str) and data[0]:
        try:
            raw = base64.b64decode(data[0], validate=True)
        except Exception as exc:
            return AccountData(error=f"account data is not valid base64: {exc}")
    return AccountData(
        owner=value.get("owner"),
        executable=bool(value.get("executable")),
        lamports=int(value.get("lamports") or 0),
        data=raw,
    )


# --- findings -------------------------------------------------------------------


@dataclass
class Finding:
    kind: str
    level: str  # FLAG | NOTE
    title: str
    plain: str
    detail: str = ""


@dataclass
class PQReport:
    address: str
    findings: list[Finding] = field(default_factory=list)
    owner: str | None = None
    executable: bool = False
    error: str | None = None
    sources: list[str] = field(default_factory=list)

    @property
    def flags(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "FLAG"]


_KEY_PLAIN = (
    "This address is a regular Solana public key, and Solana signatures "
    "today use Ed25519, an elliptic-curve scheme. A sufficiently "
    "powerful quantum computer running Shor's algorithm could work "
    "the private key back out of a public key — and this public key is "
    "visible to everyone, because it is the address itself. Nothing is "
    "broken today; this is the key that will need a post-quantum "
    "replacement or a migration path."
)


def _authority_findings(data: bytes) -> list[Finding]:
    """Mint / freeze authority findings from an 82-byte SPL mint layout.

    The option fields are COption tags: exactly 0 (none) or 1 (some).
    Any other value is malformed data — reported as unread, never
    treated as a live authority and never as renounced.
    """
    out: list[Finding] = []
    mint_opt = struct.unpack("<I", data[0:4])[0]
    freeze_opt = struct.unpack("<I", data[46:50])[0]
    malformed = []
    if mint_opt == 1:
        out.append(
            Finding(
                kind="mint_authority_live",
                level="FLAG",
                title="Live mint authority",
                plain=(
                    "This mint still has a mint authority — an Ed25519 "
                    "key that can create new supply. It carries the same "
                    "quantum exposure as any account key. Renouncing it, "
                    "or moving it to a post-quantum account when those "
                    "ship, removes this path."
                ),
                detail=f"mint authority: {b58encode(data[4:36])}",
            )
        )
    elif mint_opt != 0:
        malformed.append("mint")
    if freeze_opt == 1:
        out.append(
            Finding(
                kind="freeze_authority_live",
                level="FLAG",
                title="Live freeze authority",
                plain=(
                    "This mint still has a freeze authority — an Ed25519 "
                    "key that can freeze token accounts. Same exposure "
                    "as the mint authority: renounce it, or move it to a "
                    "post-quantum account when those ship."
                ),
                detail=f"freeze authority: {b58encode(data[50:82])}",
            )
        )
    elif freeze_opt != 0:
        malformed.append("freeze")
    if malformed:
        out.append(
            Finding(
                kind="authority_field_unread",
                level="NOTE",
                title="Authority field unread",
                plain=(
                    "The "
                    + " and ".join(malformed)
                    + " authority field holds a value this scan does "
                    "not recognize, so it does not claim the authority "
                    "is set — or that it is renounced."
                ),
            )
        )
    elif not out:
        out.append(
            Finding(
                kind="authorities_renounced",
                level="NOTE",
                title="Mint and freeze authorities renounced",
                plain=(
                    "Neither authority is set on this mint, so no live "
                    "authority key exists to expose. That covers the "
                    "authorities only — it is not a statement about the "
                    "mint as a whole."
                ),
            )
        )
    return out


def parse_programdata_authority(data: bytes) -> str | None:
    """Upgrade authority from a ProgramData account, or None.

    Layout: 4-byte state enum (3 = ProgramData), 8-byte slot,
    1-byte authority option, then the 32-byte authority when set.
    Returns "" when the layout says no authority, None when the data
    cannot be read as ProgramData at all.
    """
    if len(data) < 13:
        return None
    state = struct.unpack("<I", data[0:4])[0]
    if state != 3:
        return None
    option = data[12]
    if option == 0:
        return ""
    if option != 1:  # Option discriminant is exactly 0 or 1; else malformed
        return None
    if len(data) < 45:
        return None
    return b58encode(data[13:45])


def assess(
    address: str,
    account: AccountData,
    programdata: AccountData | None = None,
) -> PQReport:
    """Pure assessment over already-fetched account data."""
    report = PQReport(address=address, owner=account.owner, executable=account.executable)
    if account.error:
        report.error = account.error
        return report
    try:
        raw_address = b58decode(address)
    except ValueError as exc:
        report.error = f"not a valid Solana address: {exc}"
        return report
    if len(raw_address) != 32:
        report.error = f"not a valid Solana address: decodes to {len(raw_address)} bytes, need 32"
        return report

    on_curve = is_on_curve(raw_address)
    is_mint = (
        account.owner in (TOKEN_PROGRAM, TOKEN_2022_PROGRAM)
        and len(account.data) >= 82
    )

    if on_curve and not is_mint and not account.executable:
        report.findings.append(
            Finding(
                kind="ed25519_account_key",
                level="FLAG",
                title="Ordinary Ed25519 account key",
                plain=_KEY_PLAIN,
            )
        )
    elif on_curve and is_mint:
        report.findings.append(
            Finding(
                kind="mint_address_key",
                level="NOTE",
                title="Mint address is an Ed25519 public key",
                plain=(
                    "A mint's address is a public key, but control of a "
                    "mint runs through its authorities (below), not "
                    "through this key — so the authorities are what "
                    "this scan flags."
                ),
            )
        )
    elif on_curve and account.executable:
        report.findings.append(
            Finding(
                kind="program_id_key",
                level="NOTE",
                title="Program ID is an Ed25519 public key",
                plain=(
                    "A program's address is a public key, but programs "
                    "do not sign with it. What controls a program is "
                    "its upgrade authority (below)."
                ),
            )
        )
    else:
        report.findings.append(
            Finding(
                kind="off_curve_address",
                level="NOTE",
                title="Off-curve address — not an ordinary Ed25519 key",
                plain=(
                    "This address does not decode as a valid Ed25519 "
                    "public key, so no Ed25519 private key corresponds "
                    "to it — there is no account key here for a quantum "
                    "computer to recover. Program-derived addresses "
                    "(PDAs) are deliberately created in exactly this "
                    "off-curve form, though this scan cannot prove "
                    "from the address alone how it was created. "
                    "Control of an account at an address like this "
                    "runs through its owning program — scan the "
                    "program's own address to see what controls it."
                ),
                detail=f"owner program: {account.owner}",
            )
        )

    if is_mint:
        report.findings.extend(_authority_findings(account.data))

    if account.executable:
        if account.owner == UPGRADEABLE_LOADER:
            if programdata is None or programdata.error:
                report.findings.append(
                    Finding(
                        kind="upgrade_authority_unread",
                        level="NOTE",
                        title="Upgrade authority not read",
                        plain=(
                            "This program uses the upgradeable loader, "
                            "but this scan could not establish whether "
                            "an upgrade authority is set — and does not "
                            "guess."
                        ),
                        detail=(
                            f"program-data read failed: {programdata.error}"
                            if programdata is not None and programdata.error
                            else ""
                        ),
                    )
                )
            else:
                authority = parse_programdata_authority(programdata.data)
                if authority:
                    report.findings.append(
                        Finding(
                            kind="upgrade_authority_live",
                            level="FLAG",
                            title="Live upgrade authority",
                            plain=(
                                "An Ed25519 key can replace this "
                                "program's code at any time. It carries "
                                "the same quantum exposure as any "
                                "account key; moving it to a "
                                "post-quantum account when those ship "
                                "removes this path."
                            ),
                            detail=f"upgrade authority: {authority}",
                        )
                    )
                elif authority == "":
                    report.findings.append(
                        Finding(
                            kind="upgrade_authority_none",
                            level="NOTE",
                            title="No upgrade authority",
                            plain=(
                                "This program's code cannot be changed "
                                "by any key — the upgrade authority is "
                                "not set."
                            ),
                        )
                    )
                else:
                    report.findings.append(
                        Finding(
                            kind="upgrade_authority_unread",
                            level="NOTE",
                            title="Upgrade authority not read",
                            plain=(
                                "The program-data account did not parse "
                                "as expected, so this scan does not "
                                "know whether an upgrade authority is "
                                "set — and does not guess."
                            ),
                        )
                    )
        elif account.owner in LEGACY_LOADERS:
            report.findings.append(
                Finding(
                    kind="legacy_loader_program",
                    level="NOTE",
                    title="Legacy loader program — no upgrade authority exists",
                    plain=(
                        "This program was deployed with the legacy "
                        "loader, which has no upgrade authority at "
                        "all: its code is fixed."
                    ),
                )
            )
    return report


def scan_address(
    address: str,
    rpc_url: str | None = None,
    timeout: int = 30,
    fetcher=_rpc_get_account,
) -> PQReport:
    """Fetch the account (and program data when relevant) and assess."""
    account = fetcher(address, rpc_url, timeout)
    report_source = f"Solana RPC getAccountInfo on {address} (keyless)"
    programdata = None
    if not account.error and account.executable and account.owner == UPGRADEABLE_LOADER:
        if len(account.data) >= 36 and struct.unpack("<I", account.data[0:4])[0] == 2:
            programdata_address = b58encode(account.data[4:36])
            programdata = fetcher(programdata_address, rpc_url, timeout)
        else:
            programdata = AccountData(
                error=(
                    "program account header unread or unexpected — its "
                    "program-data account could not be located"
                )
            )
    report = assess(address, account, programdata)
    report.sources.append(report_source)
    return report


# --- rendering ------------------------------------------------------------------


def render_pq_json(report: PQReport) -> dict:
    return {
        "address": report.address,
        "owner": report.owner,
        "executable": report.executable,
        "error": report.error,
        "flag_count": len(report.flags),
        "findings": [
            {
                "kind": f.kind,
                "level": f.level,
                "title": f.title,
                "plain": f.plain,
                "detail": f.detail,
            }
            for f in report.findings
        ],
        "caveat": CAVEAT,
        "timing": TIMING_NOTE,
        "sources": report.sources,
    }


def render_pq_markdown(report: PQReport) -> str:
    lines = [f"# Post-quantum readiness scan", "", f"**Address:** {report.address}"]
    if report.owner:
        lines.append(f"**Owner:** {report.owner}")
    lines.append(f"**Executable (a program):** {'yes' if report.executable else 'no'}")
    lines.append("")
    if report.error:
        lines.append(f"**Could not scan this account:** {report.error}")
        lines.append("")
        lines.append("An unreadable account is reported as unreadable — never guessed at.")
        return "\n".join(lines) + "\n"
    if report.flags:
        lines.append(f"## {len(report.flags)} flag(s) — cryptography that will need replacing")
        lines.append("")
        for f in report.flags:
            lines.append(f"### ⚑ {f.title}")
            lines.append("")
            lines.append(f.plain)
            if f.detail:
                lines.append("")
                lines.append(f"*{f.detail}*")
            lines.append("")
    else:
        lines.append("## Nothing to flag")
        lines.append("")
        lines.append(
            "Nothing to flag: none of the patterns this scan looks for "
            "matched this account."
        )
        lines.append("")
    notes = [f for f in report.findings if f.level == "NOTE"]
    if notes:
        lines.append("## Notes")
        lines.append("")
        for f in notes:
            lines.append(f"### {f.title}")
            lines.append("")
            lines.append(f.plain)
            if f.detail:
                lines.append("")
                lines.append(f"*{f.detail}*")
            lines.append("")
    lines.append("## What this scan does not say")
    lines.append("")
    lines.append(CAVEAT)
    lines.append("")
    lines.append(TIMING_NOTE)
    lines.append("")
    lines.append("## Sources")
    lines.append("")
    for src in report.sources:
        lines.append(f"- {src}")
    return "\n".join(lines) + "\n"


def derive_pda_for_test(seeds: list[bytes], program_id: str) -> str:
    """Test helper: the first program-derived address for these seeds.

    Not used by the scan itself — the tests use it to produce a genuine
    off-curve address from first principles (sha256 over the seeds,
    the program id, a bump byte, and the PDA marker, kept only when
    the result is NOT a curve point).
    """
    program_raw = b58decode(program_id)
    for bump in range(255, -1, -1):
        hasher = hashlib.sha256()
        for seed in seeds:
            hasher.update(seed)
        hasher.update(bytes([bump]))
        hasher.update(program_raw)
        hasher.update(b"ProgramDerivedAddress")
        candidate = hasher.digest()
        if not is_on_curve(candidate):
            return b58encode(candidate)
    raise ValueError("no off-curve address found for these seeds")
