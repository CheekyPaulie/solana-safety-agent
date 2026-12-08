"""Dec 11 live-fixture prep: the run script and checklist exist,
name the right tokens, and the known-bad pick is the one RugCheck
flagged (MGOAT), not the thin-but-clean OUTPACING."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

WSOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
MGOAT = "3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump"
OUTPACING = "BZgBNgKq9Utcie42NuCfpjuh7iN1aUhSAekf77A8pump"


class TestLiveFixturesPrep(unittest.TestCase):
    def test_run_script_exists_and_is_executable(self) -> None:
        script = ROOT / "scripts" / "run-live-fixtures.sh"
        self.assertTrue(script.is_file())
        self.assertTrue(os.access(script, os.X_OK))

    def test_run_script_names_all_three_fixture_tokens(self) -> None:
        text = (ROOT / "scripts" / "run-live-fixtures.sh").read_text()
        self.assertIn(WSOL, text)
        self.assertIn(USDC, text)
        self.assertIn(MGOAT, text)
        self.assertIn(OUTPACING, text)  # thin-liquidity control, Dec 8
        self.assertIn("docs/live-fixtures-2026-12-11", text)

    def test_run_script_screens_each_token_once(self) -> None:
        # Dec 8 Dot-review fix: one live run per token (--save writes
        # both files from it), never a separate run per format.
        text = (ROOT / "scripts" / "run-live-fixtures.sh").read_text()
        self.assertEqual(text.count("agent.py memo"), 1)
        self.assertEqual(text.count("agent.py scout"), 1)
        self.assertIn("--save", text)

    def test_run_script_fails_fast_without_a_key_and_records_provenance(self) -> None:
        text = (ROOT / "scripts" / "run-live-fixtures.sh").read_text()
        self.assertIn("COINGECKO_API_KEY", text)
        self.assertIn("run-meta.txt", text)
        self.assertIn("git rev-parse HEAD", text)
        self.assertIn("key: (never recorded)", text)

    def test_checklist_names_mgoat_and_its_rugcheck_evidence(self) -> None:
        text = (ROOT / "docs" / "LIVE_FIXTURES_DEC11.md").read_text()
        self.assertIn(MGOAT, text)
        self.assertIn("Creator history of rugged tokens", text)
        self.assertIn("Single holder ownership", text)
        self.assertIn("$1,163", text)
        self.assertIn("OUTPACING", text)  # why the thin-but-clean one was not picked
        self.assertIn(OUTPACING, text)  # now the control token, Dec 8
        self.assertIn("fixture drift", text)  # a flip is a finding, not a failure


if __name__ == "__main__":
    unittest.main()
