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
        self.assertIn("docs/live-fixtures-2026-12-11", text)

    def test_checklist_names_mgoat_and_its_rugcheck_evidence(self) -> None:
        text = (ROOT / "docs" / "LIVE_FIXTURES_DEC11.md").read_text()
        self.assertIn(MGOAT, text)
        self.assertIn("Creator history of rugged tokens", text)
        self.assertIn("Single holder ownership", text)
        self.assertIn("$1,163", text)
        self.assertIn("OUTPACING", text)  # why the thin-but-clean one was not picked


if __name__ == "__main__":
    unittest.main()
