"""The gate: the decision step that never trusts the verdict label.

Same shape as Trident's Dec 6 hardened `decide()`: it re-validates the
report's checks itself and enforces every required status as PASS.

- APPROVED: all 8 checks present, well-shaped, and PASS.
- BLOCKED: any FAIL, any check missing, or any check misshapen /
  unrecognized (a forged, truncated, or incomplete report can never
  approve — and a missing check is BLOCKED, not merely HELD, because
  "never ran" is not the same as "ran and found nothing").
- HELD: no FAIL and nothing invalid, but some check is WATCH or
  UNKNOWN (known caution or missing evidence — needs a human look).

The gate never reads `report.verdict`. A report that claims SAFE while
hiding a FAIL is BLOCKED, not approved.
"""

from __future__ import annotations

from .checks import ALLOWED_STATUSES, CHECK_NAMES, SafetyReport, _safe_detail

APPROVED = "APPROVED"
HELD = "HELD"
BLOCKED = "BLOCKED"


def _shape_ok(entry) -> bool:
    """A check entry is well-shaped iff it is a 2-item tuple/list whose
    first item is a recognized status string."""
    return (
        isinstance(entry, (tuple, list))
        and len(entry) == 2
        and isinstance(entry[0], str)
        and entry[0] in ALLOWED_STATUSES
    )


def decide(report: SafetyReport) -> tuple[str, list[str]]:
    """Decide on a SafetyReport. Returns (decision, reasons)."""
    checks = report.checks or {}

    missing = [name for name in CHECK_NAMES if name not in checks]
    if missing:
        return BLOCKED, [
            f"{name.replace('_', ' ')}: missing from report — incomplete"
            for name in missing
        ]

    invalid = [name for name, entry in checks.items() if not _shape_ok(entry)]
    if invalid:
        return BLOCKED, [
            f"{name.replace('_', ' ')}: invalid check entry — treated as forged"
            for name in invalid
        ]

    fails = {
        name: _safe_detail(entry[1])
        for name, entry in checks.items()
        if entry[0] == "FAIL"
    }
    if fails:
        return BLOCKED, [
            f"{name.replace('_', ' ')}: {detail}"
            for name, detail in fails.items()
        ]

    held = {
        name: _safe_detail(entry[1])
        for name, entry in checks.items()
        if entry[0] in ("WATCH", "UNKNOWN")
    }
    if held:
        return HELD, [
            f"{name.replace('_', ' ')}: {detail}"
            for name, detail in held.items()
        ]

    return APPROVED, ["all 8 checks passed"]
