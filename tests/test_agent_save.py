"""--save: one screen run writes both .json and .md from the same
report, so the two files can never disagree (Dec 8 Dot-review fix
for the Dec 11 run script, which used to run each memo twice)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from agent import save_brief_files, save_memo_files
from solana_safety.checks import CHECK_NAMES, SafetyReport
from solana_safety.scout import ScoutBrief, ScoutEntry, ScoutPool


def all_pass_report() -> SafetyReport:
    return SafetyReport(
        mint="So11111111111111111111111111111111111111112",
        verdict="SAFE",
        checks={name: ("PASS", f"{name} ok") for name in CHECK_NAMES},
        reasons=["all 8 checks passed"],
        sources=["https://example.invalid/token"],
    )


class TestSaveMemoFiles(unittest.TestCase):
    def test_json_and_md_agree_on_verdict_and_gate(self) -> None:
        with TemporaryDirectory() as tmp:
            prefix = str(Path(tmp) / "wsol-memo")
            line = save_memo_files(all_pass_report(), prefix)
            self.assertIn("SAFE / APPROVED", line)
            data = json.loads(Path(prefix + ".json").read_text())
            md = Path(prefix + ".md").read_text()
            self.assertEqual(data["verdict"], "SAFE")
            self.assertEqual(data["gate"]["decision"], "APPROVED")
            self.assertIn("**Verdict: SAFE**", md)
            self.assertIn("**Gate: APPROVED**", md)
            self.assertEqual(len(data["checks"]), 8)

    def test_forged_safe_still_renders_avoid_blocked(self) -> None:
        report = all_pass_report()
        report.verdict = "SAFE"  # label lies; honeypot actually failed
        report.checks["honeypot"] = ("FAIL", "danger risk(s): test")
        with TemporaryDirectory() as tmp:
            prefix = str(Path(tmp) / "mgoat-memo")
            line = save_memo_files(report, prefix)
            self.assertIn("AVOID / BLOCKED", line)
            data = json.loads(Path(prefix + ".json").read_text())
            self.assertEqual(data["verdict"], "AVOID")
            self.assertEqual(data["gate"]["decision"], "BLOCKED")


class TestSaveBriefFiles(unittest.TestCase):
    def test_brief_files_agree_on_counts(self) -> None:
        brief = ScoutBrief(
            generated_at="2026-12-08T00:00:00+00:00",
            pools_seen=20,
            tokens_screened=1,
            entries=[
                ScoutEntry(
                    pool=ScoutPool(
                        mint="3vdSDUGmTW2bc6qMVY4y5ByGVDXPY4huW6zwFBzMpump",
                        symbol="MGOAT",
                        pool_address="addr",
                        pool_name="MGOAT / SOL",
                        reserve_usd=1163.0,
                        pool_created_at="2026-12-07T17:00:00Z",
                    ),
                    report=all_pass_report(),
                )
            ],
        )
        with TemporaryDirectory() as tmp:
            prefix = str(Path(tmp) / "scout-brief")
            line = save_brief_files(brief, prefix)
            self.assertIn("1 tokens screened", line)
            data = json.loads(Path(prefix + ".json").read_text())
            md = Path(prefix + ".md").read_text()
            self.assertEqual(data["tokens_screened"], 1)
            self.assertIn("MGOAT", md)


if __name__ == "__main__":
    unittest.main()
