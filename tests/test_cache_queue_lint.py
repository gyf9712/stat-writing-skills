"""
Stdlib unittest for cache_queue_lint.py's lock-manifest gate.

Run from repo root:
    python -m unittest tests.test_cache_queue_lint
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "stat-shared-references" / "scripts"))

import cache_queue_lint as cql  # noqa: E402

HEAD = ("| Citation site | Reference | Citation purpose | Role in literature | Role relative to current paper "
        "| Source version at decision | Entry hash at decision | Verification level at decision "
        "| Axis or lineage bridge recorded | Decision date |\n"
        "|---|---|---|---|---|---|---|---|---|---|\n")


def row(site, purpose, level):
    return (f"| `{site}` | `paper:x_2009#r` | `{purpose}` | `anchor` | `result_owner` | `published:2009` "
            f"| `sha256:a` | `{level}` | `variant; pkg.md#O1` | 2026-12-01 |\n")


def gate(rows, signed=False):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "cited_results.lock.md"
        p.write_text(HEAD + "".join(rows), encoding="utf-8")
        floor = "human_signed" if signed else cql.rules.DEFAULT_FLOOR
        return [(f.id, f.evidence.get("site")) for f in cql.check_lock(p, floor, signed=signed)
                if f.status == "FAIL"]


class LockGateTest(unittest.TestCase):
    def test_high_stakes_floor_unchanged(self):
        self.assertEqual(gate([row("a", "load_bearing", "source_checked")]),
                         [("below_floor_high_stakes_row", "a")])
        self.assertEqual(gate([row("a", "load_bearing", "independently_checked")]), [])

    def test_attribution_floor_drafting(self):
        self.assertEqual(gate([row("b", "attribution", "unverified_extract")]),
                         [("below_floor_purpose_row", "b")])
        self.assertEqual(gate([row("b", "attribution", "source_checked")]), [])

    def test_attribution_floor_at_signoff(self):
        self.assertEqual(gate([row("b", "attribution", "source_checked")], signed=True),
                         [("below_floor_purpose_row", "b")])
        self.assertEqual(gate([row("b", "attribution", "independently_checked")], signed=True), [])

    def test_other_purposes_stay_ungated(self):
        for purpose in ("lineage_positioning", "background_motivation", "standard_tool"):
            self.assertEqual(gate([row("c", purpose, "unverified_extract")]), [], purpose)

    def test_version_bumped(self):
        self.assertEqual(cql.rules.RULES_VERSION, "1.1.0")
        self.assertEqual(cql.SCRIPT_VERSION, "1.1.0")


if __name__ == "__main__":
    unittest.main()
