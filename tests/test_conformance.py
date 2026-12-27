import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sdlc.core.conformance import compare_results, conformance_project, run_case


class ConformanceTests(unittest.TestCase):
    def test_timed_out_project_is_retained_for_inspection(self):
        directory = None
        try:
            with self.assertRaisesRegex(TimeoutError, "workspace retained at"):
                with conformance_project() as directory:
                    (Path(directory) / "marker").write_text("active")
                    raise TimeoutError("worker did not stop")
            self.assertIsNotNone(directory)
            assert directory is not None
            self.assertTrue((Path(directory) / "marker").is_file())
        finally:
            if directory is not None:
                shutil.rmtree(directory)

    def test_completed_project_is_removed(self):
        with conformance_project() as directory:
            self.assertTrue(Path(directory).is_dir())
        self.assertFalse(Path(directory).exists())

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

    def test_failing_test_command_matches_across_cli_and_mcp(self):
        command = [sys.executable, "-c", "raise SystemExit(7)"]
        cli = run_case("cli", test_command=command)
        mcp = run_case("mcp", test_command=command)
        self.assertEqual(cli["evidence"]["exit_code"], 7)
        self.assertEqual(cli["evidence"]["command_argv"], command)
        self.assertEqual(compare_results(cli, mcp), [])
        self.assertFalse(cli["check"]["ready"])

    @unittest.skipUnless(os.name == "posix", "requires POSIX signals")
    def test_test_terminated_by_signal_matches_across_cli_and_mcp(self):
        command = [sys.executable, "-c", "import os,signal; os.kill(os.getpid(), signal.SIGTERM)"]
        cli = run_case("cli", test_command=command)
        mcp = run_case("mcp", test_command=command)
        self.assertEqual(cli["evidence"]["exit_code"], 143)
        self.assertEqual(compare_results(cli, mcp), [])

    @unittest.skipUnless(shutil.which("git") and os.name == "posix", "requires Git and POSIX")
    def test_fake_app_runs_command_adapter(self):
        result = run_case("fake-app")
        self.assertEqual(result["receipt"]["exit_code"], 0)
        self.assertEqual(result["receipt"]["report"], "planner")
        self.assertEqual(result["evidence_source"], "app-reported")
        self.assertEqual(compare_results(run_case("cli"), result), [])

    @unittest.skipUnless(shutil.which("git") and os.name == "posix", "requires Git and POSIX")
    def test_app_running_different_test_command_is_rejected(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "different_app.py"
            original = (source / "docs/sdlc/conformance/fake_app.py").read_text()
            self.assertIn("assert 2 + 2 == 4", original)
            fixture.write_text(original.replace("assert 2 + 2 == 4", "pass"))
            case = Path(directory) / "case.json"
            case.write_text(json.dumps({"app": "different", "mode": "command", "create": "shared-task",
                                        "execute": "shared-check", "verify": "gates-and-evidence",
                                        "runner": sys.executable, "args": [str(fixture)]}))
            result = subprocess.run([sys.executable, "-m", "sdlc", "conformance", str(case)],
                                    env={**os.environ, "PYTHONPATH": str(source / "src")},
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("evidence", json.loads(result.stdout)["differences"])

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
