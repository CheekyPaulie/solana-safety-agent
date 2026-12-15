"""Tests for the post-quantum readiness scan (Dec 15, 2026).

The curve test vectors were cross-verified during development with
two independent methods — the Legendre-symbol test used here and a
full Ed25519 sqrt-recovery decompression — plus pubkeys produced by
an independent pure-Python point multiplication. The PDA vector was
derived from first principles (sha256 PDA derivation) and confirmed
off-curve by both methods.
"""

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from solana_safety.pq_readiness import (
    CAVEAT,
    LEGACY_LOADERS,
    SYSTEM_PROGRAM,
    TOKEN_PROGRAM,
    UPGRADEABLE_LOADER,
    AccountData,
    assess,
    b58decode,
    b58encode,
    derive_pda_for_test,
    is_on_curve,
    parse_programdata_authority,
    render_pq_json,
    render_pq_markdown,
    scan_address,
)

WIF_MINT = "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm"
USDC_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
# Derived for seeds [b"pq-readiness-test"] under the Token program;
# confirmed off-curve by two independent decompression methods.
PDA_ADDRESS = "74CLiSFQdGDP8nuHQKXox51HB3YtDNWZKBdjcZeEwjZo"


def mint_data(mint_opt=0, freeze_opt=0):
    data = bytearray(82)
    struct.pack_into("<I", data, 0, mint_opt)
    if mint_opt:
        data[4:36] = b58decode(WIF_MINT)
    struct.pack_into("<I", data, 46, freeze_opt)
    if freeze_opt:
        data[50:82] = b58decode(USDC_MINT)
    return bytes(data)


def programdata(authority=True):
    data = bytearray(45)
    struct.pack_into("<I", data, 0, 3)  # ProgramData state
    if authority:
        data[12] = 1
        data[13:45] = b58decode(WIF_MINT)
    return bytes(data)


class TestBase58(unittest.TestCase):
    def test_round_trip_known_addresses(self):
        for addr in (WIF_MINT, USDC_MINT, TOKEN_PROGRAM, SYSTEM_PROGRAM, PDA_ADDRESS):
            self.assertEqual(b58encode(b58decode(addr)), addr)
            self.assertEqual(len(b58decode(addr)), 32)

    def test_invalid_character(self):
        with self.assertRaises(ValueError):
            b58decode("0OIl-not-base58")


class TestCurve(unittest.TestCase):
    def test_keypair_address_on_curve(self):
        self.assertTrue(is_on_curve(b58decode(WIF_MINT)))

    def test_pda_off_curve(self):
        self.assertFalse(is_on_curve(b58decode(PDA_ADDRESS)))

    def test_derivation_reproduces_pda_vector(self):
        self.assertEqual(
            derive_pda_for_test([b"pq-readiness-test"], TOKEN_PROGRAM), PDA_ADDRESS
        )

    def test_wrong_length(self):
        self.assertFalse(is_on_curve(b"\x01" * 31))


class TestAssess(unittest.TestCase):
    def test_plain_wallet_flagged(self):
        report = assess(
            WIF_MINT, AccountData(owner=SYSTEM_PROGRAM, executable=False, data=b"")
        )
        self.assertEqual([f.kind for f in report.flags], ["ed25519_account_key"])

    def test_pda_is_note_only(self):
        report = assess(
            PDA_ADDRESS, AccountData(owner=TOKEN_PROGRAM, executable=False, data=b"")
        )
        self.assertEqual(report.flags, [])
        self.assertEqual(report.findings[0].kind, "off_curve_address")
        text = render_pq_markdown(report)
        self.assertIn("Nothing to flag", text)
        self.assertIn(CAVEAT, text)

    def test_mint_with_live_authorities(self):
        report = assess(
            WIF_MINT,
            AccountData(owner=TOKEN_PROGRAM, executable=False, data=mint_data(1, 1)),
        )
        kinds = [f.kind for f in report.flags]
        self.assertEqual(kinds, ["mint_authority_live", "freeze_authority_live"])
        details = " ".join(f.detail for f in report.flags)
        self.assertIn(WIF_MINT, details)
        self.assertIn(USDC_MINT, details)

    def test_mint_renounced_no_flags(self):
        report = assess(
            WIF_MINT,
            AccountData(owner=TOKEN_PROGRAM, executable=False, data=mint_data(0, 0)),
        )
        self.assertEqual(report.flags, [])
        self.assertEqual(report.findings[-1].kind, "authorities_renounced")

    def test_mint_malformed_option_is_unread_not_flagged(self):
        # COption tags are exactly 0 or 1; a 7 is malformed data —
        # never a live authority, never "renounced".
        report = assess(
            WIF_MINT,
            AccountData(owner=TOKEN_PROGRAM, executable=False, data=mint_data(7, 0)),
        )
        self.assertEqual(report.flags, [])
        kinds = [f.kind for f in report.findings]
        self.assertIn("authority_field_unread", kinds)
        self.assertNotIn("authorities_renounced", kinds)

    def test_upgradeable_program_live_authority(self):
        program = AccountData(
            owner=UPGRADEABLE_LOADER,
            executable=True,
            data=struct.pack("<I", 2) + b58decode(USDC_MINT),
        )
        report = assess(WIF_MINT, program, AccountData(data=programdata(True)))
        self.assertEqual([f.kind for f in report.flags], ["upgrade_authority_live"])
        self.assertIn(WIF_MINT, report.flags[0].detail)

    def test_upgradeable_program_no_authority(self):
        program = AccountData(
            owner=UPGRADEABLE_LOADER,
            executable=True,
            data=struct.pack("<I", 2) + b58decode(USDC_MINT),
        )
        report = assess(WIF_MINT, program, AccountData(data=programdata(False)))
        self.assertEqual(report.flags, [])
        self.assertIn("upgrade_authority_none", [f.kind for f in report.findings])

    def test_upgradeable_program_unread(self):
        program = AccountData(
            owner=UPGRADEABLE_LOADER,
            executable=True,
            data=struct.pack("<I", 2) + b58decode(USDC_MINT),
        )
        report = assess(WIF_MINT, program, None)
        self.assertEqual(report.flags, [])
        self.assertIn("upgrade_authority_unread", [f.kind for f in report.findings])

    def test_legacy_loader_program(self):
        report = assess(
            WIF_MINT,
            AccountData(owner=LEGACY_LOADERS[1], executable=True, data=b""),
        )
        self.assertEqual(report.flags, [])
        self.assertIn("legacy_loader_program", [f.kind for f in report.findings])

    def test_error_account(self):
        report = assess(WIF_MINT, AccountData(error="account not found on Solana RPC"))
        self.assertEqual(report.error, "account not found on Solana RPC")
        self.assertEqual(report.findings, [])

    def test_invalid_address(self):
        report = assess("not-an-address", AccountData(owner=SYSTEM_PROGRAM))
        self.assertIsNotNone(report.error)


class TestProgramDataParse(unittest.TestCase):
    def test_authority_set(self):
        self.assertEqual(parse_programdata_authority(programdata(True)), WIF_MINT)

    def test_authority_unset(self):
        self.assertEqual(parse_programdata_authority(programdata(False)), "")

    def test_authority_option_garbage_is_unreadable(self):
        # The Option discriminant is exactly 0 or 1; a 2 must not be
        # read as "authority present".
        data = bytearray(programdata(True))
        data[12] = 2
        self.assertIsNone(parse_programdata_authority(bytes(data)))

    def test_wrong_state(self):
        data = bytearray(programdata(True))
        struct.pack_into("<I", data, 0, 2)
        self.assertIsNone(parse_programdata_authority(bytes(data)))

    def test_too_short(self):
        self.assertIsNone(parse_programdata_authority(b"\x03\x00"))


class TestScanAddress(unittest.TestCase):
    def test_wallet_via_fake_fetcher(self):
        def fetcher(address, rpc_url, timeout):
            return AccountData(owner=SYSTEM_PROGRAM, executable=False, data=b"")

        report = scan_address(WIF_MINT, fetcher=fetcher)
        self.assertEqual(len(report.flags), 1)
        self.assertTrue(report.sources)

    def test_program_fetches_programdata(self):
        calls = []

        def fetcher(address, rpc_url, timeout):
            calls.append(address)
            if len(calls) == 1:
                return AccountData(
                    owner=UPGRADEABLE_LOADER,
                    executable=True,
                    data=struct.pack("<I", 2) + b58decode(USDC_MINT),
                )
            return AccountData(data=programdata(True))

        report = scan_address(WIF_MINT, fetcher=fetcher)
        self.assertEqual(calls[1], USDC_MINT)
        self.assertEqual([f.kind for f in report.flags], ["upgrade_authority_live"])

    def test_program_header_unread_names_the_reason(self):
        def fetcher(address, rpc_url, timeout):
            # Upgradeable-loader program whose header is too short to
            # locate a program-data account.
            return AccountData(owner=UPGRADEABLE_LOADER, executable=True, data=b"\x02")

        report = scan_address(WIF_MINT, fetcher=fetcher)
        unread = [f for f in report.findings if f.kind == "upgrade_authority_unread"]
        self.assertEqual(len(unread), 1)
        self.assertIn("could not be located", unread[0].detail)

    def test_json_shape(self):
        report = assess(
            WIF_MINT, AccountData(owner=SYSTEM_PROGRAM, executable=False, data=b"")
        )
        payload = render_pq_json(report)
        self.assertEqual(payload["flag_count"], 1)
        self.assertEqual(payload["caveat"], CAVEAT)
        self.assertEqual(payload["findings"][0]["level"], "FLAG")


if __name__ == "__main__":
    unittest.main()
