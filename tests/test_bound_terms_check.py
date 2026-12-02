"""
Stdlib unittest for bound_terms_check.py.

Run from repo root:
    python -m unittest tests.test_bound_terms_check

The script carries its own fault-injection selftest (clean run; injected faults;
low-precision, undecided, non-additive, collinear, missing-envelope, undeclared-analytic,
exceedance and quantile regressions). This module makes that selftest part of the suite
and pins the CLI contract that theory-simulation Step 1C' depends on. The script imports
stat_consistency, which lives beside it in this repo.
"""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "stat-shared-references" / "scripts" / "bound_terms_check.py"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=120
    )


class BoundTermsCheckTest(unittest.TestCase):
    def test_script_present(self):
        self.assertTrue(SCRIPT.is_file(), SCRIPT)

    def test_selftest_passes(self):
        r = run("--selftest")
        self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
        self.assertIn("SELFTEST OK", r.stdout)

    def test_help_documents_cli_contract(self):
        r = run("--help")
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        for flag in ("--selftest", "--spec", "--markdown", "--out"):
            self.assertIn(flag, r.stdout)

    def test_missing_spec_file_is_an_error_not_a_pass(self):
        r = run("--spec", str(ROOT / "tests" / "no_such_spec.json"))
        self.assertNotEqual(r.returncode, 0, msg=r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
