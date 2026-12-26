import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sdlc.core.conformance import compare_results, run_case


class ConformanceTests(unittest.TestCase):
    def test_comparison_detects_gate_or_evidence_difference(self):
        result = {"contract": {"id": "demo"}, "gates": {"intake": "pending"},
                  "check": {"ready": False}, "evidence": {"label": "smoke", "revision": "rev", "exit_code": 0}}
        self.assertEqual(compare_results(result, result), [])
        self.assertIn("gates", compare_results(result, result | {"gates": {"intake": "pass"}}))
        self.assertIn("evidence", compare_results(result, result | {"evidence": {"exit_code": 1}}))
        self.assertIn("contract", compare_results({}, {}))

    def test_cli_and_mcp_execute_identical_scenario(self):
        cli = run_case("cli")
        mcp = run_case("mcp")
        self.assertEqual(compare_results(cli, mcp), [])
        self.assertEqual((cli["evidence"]["exit_code"], cli["gates"]["intake"]), (0, "pending"))
        self.assertFalse(cli["check"]["ready"])
        self.assertIn("check", compare_results(cli, cli | {"check": cli["check"] | {"ready": True}}))
        self.assertEqual((cli["evidence_source"], mcp["evidence_source"]), ("executed", "caller-reported"))

    @unittest.skipUnless(shutil.which("git") and os.name == "posix", "requires Git and POSIX")
    def test_fake_app_runs_command_adapter(self):
        result = run_case("fake-app")
        self.assertEqual(result["receipt"]["exit_code"], 0)
        self.assertEqual(result["receipt"]["report"], "planner")
        self.assertEqual(result["evidence_source"], "app-reported")
        self.assertEqual(compare_results(run_case("cli"), result), [])

    def test_unconfigured_app_is_skipped(self):
        result = subprocess.run([sys.executable, "-m", "sdlc", "conformance", "unconfigured-app"],
                                env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src"),
                                     "PATH": ""}, capture_output=True, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"Skipped", result.stdout)
        negative = subprocess.run([sys.executable, "-m", "sdlc", "conformance", "negative-unknown"],
                                  env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")},
                                  capture_output=True, check=False)
        self.assertEqual(negative.returncode, 2)

    def test_external_case_with_missing_executable_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            case = Path(directory) / "missing.json"
            case.write_text(json.dumps({"app": "missing", "mode": "command", "create": "shared-task",
                                        "execute": "shared-check", "verify": "gates-and-evidence",
                                        "runner": "missing-sdlc-app-for-test", "args": []}))
            result = subprocess.run([sys.executable, "-m", "sdlc", "conformance", str(case)],
                                    env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src"),
                                         "PATH": ""}, capture_output=True, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"missing-sdlc-app-for-test", result.stdout)

    @unittest.skipUnless(shutil.which("git") and os.name == "posix", "requires Git and POSIX")
    def test_command_that_only_prints_planner_is_not_conformant(self):
        with tempfile.TemporaryDirectory() as directory:
            case = Path(directory) / "dummy.json"
            case.write_text(json.dumps({"app": "dummy", "mode": "command", "create": "shared-task",
                                        "execute": "shared-check", "verify": "gates-and-evidence",
                                        "runner": sys.executable, "args": ["-c", "print('planner')"]}))
            result = subprocess.run([sys.executable, "-m", "sdlc", "conformance", str(case)],
                                    env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")},
                                    capture_output=True, check=False)
            self.assertEqual(result.returncode, 1, result.stdout)
