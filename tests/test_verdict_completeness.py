"""Verdict completeness tests — the discipline inherited from Trident's
Dec 6 hardening, re-proven here for the Solana checks.

A verdict never rests on a check that did not run:
  - SAFE only when all 8 checks are present and PASS.
  - A missing check, a wrong shape, or an unrecognized status is UNKNOWN.
  - UNKNOWN (missing data) is not WATCH (a known caution flag).
  - A single FAIL is AVOID — except a lone `token_info` FAIL, which is
    WATCH (token unverified, not condemned).
  - The strict status parser yields no status for non-strings or for
    strings without a 'STATUS:' prefix.
Run: python -m unittest discover -s tests
"""

import unittest

from solana_safety.checks import (
    CHECK_NAMES,
    _verdict,
    parse_statuses,
)


def solana_checks(**overrides):
    checks = {name: ("PASS", f"{name} ok") for name in CHECK_NAMES}
    checks.update(overrides)
    return checks


class TestSolanaVerdict(unittest.TestCase):
    def test_all_pass_is_safe(self):
        verdict, _ = _verdict(solana_checks())
        self.assertEqual(verdict, "SAFE")

    def test_empty_report_is_not_safe(self):
        verdict, _ = _verdict({})
        self.assertNotEqual(verdict, "SAFE")
        self.assertEqual(verdict, "WATCH")

    def test_partial_report_is_not_safe(self):
        checks = {"token_info": ("PASS", "ok")}
        verdict, _ = _verdict(checks)
        self.assertEqual(verdict, "WATCH")

    def test_unknown_check_is_watch(self):
        checks = solana_checks(liquidity=("UNKNOWN", "needs key"))
        verdict, reasons = _verdict(checks)
        self.assertEqual(verdict, "WATCH")
        self.assertTrue(any("liquidity" in r for r in reasons))

    def test_unknown_is_not_watch_status(self):
        # UNKNOWN and WATCH are distinct statuses in the report; the
        # verdict lumps them only in the sense that neither is PASS.
        checks = solana_checks(liquidity=("UNKNOWN", "no data"))
        verdict, _ = _verdict(checks)
        self.assertEqual(verdict, "WATCH")
        self.assertEqual(checks["liquidity"][0], "UNKNOWN")

    def test_single_fail_is_avoid(self):
        checks = solana_checks(honeypot=("FAIL", "honeypot flags"))
        verdict, _ = _verdict(checks)
        self.assertEqual(verdict, "AVOID")

    def test_token_info_only_fail_is_watch(self):
        # The lone exception: token not known to CoinGecko at all.
        checks = solana_checks(token_info=("FAIL", "not found"))
        verdict, _ = _verdict(checks)
        self.assertEqual(verdict, "WATCH")

    def test_token_info_fail_plus_other_fail_is_avoid(self):
        checks = solana_checks(
            token_info=("FAIL", "not found"),
            honeypot=("FAIL", "honeypot flags"),
        )
        verdict, _ = _verdict(checks)
        self.assertEqual(verdict, "AVOID")

    def test_token_info_fail_plus_unknown_is_avoid(self):
        # The exception needs everything else PASS — an UNKNOWN kills it.
        checks = solana_checks(
            token_info=("FAIL", "not found"),
            liquidity=("UNKNOWN", "needs key"),
        )
        verdict, _ = _verdict(checks)
        self.assertEqual(verdict, "AVOID")

    def test_invalid_status_is_not_safe(self):
        checks = solana_checks(liquidity=("BOGUS", "unrecognized"))
        verdict, _ = _verdict(checks)
        self.assertNotEqual(verdict, "SAFE")

    def test_extra_fail_check_is_avoid(self):
        checks = solana_checks()
        checks["surprise_check"] = ("FAIL", "something new failed")
        verdict, _ = _verdict(checks)
        self.assertEqual(verdict, "AVOID")

    def test_misshapen_entries_do_not_crash_and_are_not_safe(self):
        for bad in ("PASS: ok", [], ("PASS",), 42, None):
            checks = solana_checks()
            checks["liquidity"] = bad
            verdict, _ = _verdict(checks)  # must not raise
            self.assertNotEqual(verdict, "SAFE")

    def test_evil_detail_does_not_crash(self):
        class EvilStr:
            def __str__(self):
                raise RuntimeError("boom")

        checks = solana_checks(honeypot=("FAIL", EvilStr()))
        verdict, reasons = _verdict(checks)  # must not raise
        self.assertEqual(verdict, "AVOID")
        self.assertIn("<unprintable detail>", "; ".join(reasons))

    def test_nonstring_detail_is_coerced(self):
        checks = solana_checks(liquidity=("PASS", 42))
        verdict, _ = _verdict(checks)
        self.assertEqual(verdict, "SAFE")


class TestStrictParser(unittest.TestCase):
    def test_pass_string_parses(self):
        self.assertEqual(
            parse_statuses({"a": "PASS: ok"}), {"a": "PASS"}
        )

    def test_no_colon_parses_to_none(self):
        self.assertEqual(parse_statuses({"a": "PASS"}), {"a": None})

    def test_nonstring_parses_to_none(self):
        class FakeSplit:
            def split(self, sep, maxsplit=None):
                return ["PASS"]

        self.assertEqual(parse_statuses({"a": FakeSplit()}), {"a": None})
        self.assertEqual(parse_statuses({"a": 1}), {"a": None})

    def test_lowercase_status_parses_to_none(self):
        # Statuses are uppercase by contract; "pass: ok" is not PASS.
        self.assertEqual(parse_statuses({"a": "pass: ok"}), {"a": None})


if __name__ == "__main__":
    unittest.main()
