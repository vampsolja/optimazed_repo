import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sdlc.core.conformance import run_negative


class NegativeConformanceTests(unittest.TestCase):
    def test_cli_reports_partial_without_claiming_parity(self):
        root = Path(__file__).resolve().parents[1]
        process = subprocess.run([sys.executable, "-m", "sdlc", "conformance", "negative-permissions"],
                                 env={**os.environ, "PYTHONPATH": str(root / "src")},
                                 capture_output=True, text=True, check=False)
        self.assertEqual(process.returncode, 2)
        self.assertEqual(json.loads(process.stdout)["status"], "partial")

    def test_malformed_task_is_rejected_by_both_interfaces(self):
        result = run_negative("error")
        self.assertEqual(result["cli"]["errors"], result["mcp"]["errors"])
        self.assertTrue(result["cli"]["errors"])

    def test_outside_path_permission_difference_is_explicit(self):
        result = run_negative("permissions")
        self.assertTrue(result["cli"]["allowed"])
        self.assertTrue(result["mcp"]["denied"])

    def test_owner_denial_status_is_visible_but_reason_is_not_exposed_by_mcp(self):
        result = run_negative("denial")
        self.assertEqual(result["cli"]["status"], "fail")
        self.assertEqual(result["recorded_decision"]["reason"], "criteria not met")
        self.assertEqual(result["mcp"]["status"], "fail")
        self.assertFalse(result["parity"])

    @unittest.skipUnless(os.name == "posix" and shutil.which("git"), "requires POSIX and Git")
    def test_cost_source_is_explicit_and_not_invented(self):
        result = run_negative("cost")
        self.assertEqual(result["receipt"]["cost_estimate_source"], "not-reported")
        self.assertNotIn("cost", result["receipt"])

    @unittest.skipUnless(os.name == "posix", "requires POSIX")
    def test_recovery_requires_explicit_owner_action(self):
        result = run_negative("resume")
        self.assertEqual(result["receipt"]["exit_code"], 125)
        self.assertEqual(result["action_after_recovery"], "owner")
        self.assertEqual(result["redispatch_action"], "owner")
        self.assertEqual(result["scenario"], "interrupted detached dispatch")
        self.assertEqual(result["mcp"], "unsupported")
