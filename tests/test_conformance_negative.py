import json
import os
import shutil
import subprocess
import sys
import tempfile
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
        self.assertTrue(result["cli_project_only"]["denied"])
        for command in ("status", "check"):
            self.assertEqual(result["restricted_checks"][command],
                             {"outside_denied": True, "inside_matches": True})

    def test_project_only_rejects_external_and_symlinked_task_paths(self):
        source = Path(__file__).resolve().parents[1] / "src"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "project"
            root.mkdir()
            outside = Path(directory) / "outside"
            outside.mkdir()
            (root / "link").symlink_to(outside, target_is_directory=True)
            for command in ("status", "check"):
                for path in (str(outside), "../outside", "link"):
                    with self.subTest(command=command, path=path):
                        process = subprocess.run([sys.executable, "-m", "sdlc", command, path, "--project-only"],
                                                 cwd=root, env={**os.environ, "PYTHONPATH": str(source)},
                                                 capture_output=True, text=True, check=False)
                        self.assertEqual(process.returncode, 1)
                        self.assertIn("path rejected", process.stderr)
            unknown = subprocess.run([sys.executable, "-m", "sdlc", "status", "~sdlc-no-such-user-928451/task",
                                      "--project-only"], cwd=root,
                                     env={**os.environ, "PYTHONPATH": str(source)},
                                     capture_output=True, text=True, check=False)
            self.assertEqual(unknown.returncode, 1)
            self.assertNotIn("Traceback", unknown.stderr)
            (root / "cycle-a").symlink_to("cycle-b")
            (root / "cycle-b").symlink_to("cycle-a")
            cycle = subprocess.run([sys.executable, "-m", "sdlc", "status", "cycle-a/x", "--project-only"],
                                   cwd=root, env={**os.environ, "PYTHONPATH": str(source)},
                                   capture_output=True, text=True, check=False)
            self.assertEqual(cycle.returncode, 1)
            self.assertNotIn("Traceback", cycle.stderr)
            process = subprocess.run([sys.executable, "-m", "sdlc", "check", "--all", "--project-only"],
                                     cwd=root, env={**os.environ, "PYTHONPATH": str(source)},
                                     capture_output=True, text=True, check=False)
            self.assertEqual(process.returncode, 1)

    def test_project_only_scan_stays_in_project_and_rejects_symlinks(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "project"
            root.mkdir()
            shutil.copytree(source / "examples/sdlc-demo", root / "work/sdlc-demo")
            env = {**os.environ, "PYTHONPATH": str(source / "src")}

            def scan(*args):
                return subprocess.run([sys.executable, "-m", "sdlc", "check", "--all", "--project-only",
                                       "--json", *map(str, args)], cwd=root, env=env,
                                      capture_output=True, text=True, check=False)

            result = scan()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(json.loads(result.stdout)), 1)
            result = scan("--root", "work", "--root", "work")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(json.loads(result.stdout)), 1)
            (root / "work/broken/task.json").mkdir(parents=True)
            result = scan()
            self.assertEqual(result.returncode, 1)
            self.assertEqual(len(json.loads(result.stdout)), 2)
            shutil.rmtree(root / "work/broken")
            outside = base / "outside"
            outside.mkdir()
            self.assertEqual(scan("--root", outside).returncode, 1)
            (root / "external-root").symlink_to(outside, target_is_directory=True)
            self.assertEqual(scan("--root", "external-root").returncode, 1)
            (root / "work/link").symlink_to(outside, target_is_directory=True)
            result = scan()
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            (root / "work/link").unlink()
            (root / "work/sdlc-demo/task.json").unlink()
            (root / "work/sdlc-demo/task.json").symlink_to(outside / "missing")
            self.assertEqual(scan().returncode, 1)

    def test_owner_denial_and_reason_match_on_both_interfaces(self):
        result = run_negative("denial")
        self.assertEqual(result["cli"]["status"], "fail")
        self.assertEqual(result["recorded_decision"]["reason"], "criteria not met")
        self.assertEqual(result["mcp"]["status"], "fail")
        self.assertEqual(result["cli"], result["mcp"])
        self.assertTrue(result["parity"])

    @unittest.skipUnless(os.name == "posix" and shutil.which("git"), "requires POSIX and Git")
    def test_cost_source_is_explicit_and_not_invented(self):
        result = run_negative("cost")
        self.assertEqual(result["receipt"]["cost_estimate_source"], "not-reported")
        self.assertEqual(result["mcp_receipt"]["cost_estimate_source"], "not-reported")
        self.assertTrue(result["parity"])
        self.assertNotIn("cost", result["receipt"])

    @unittest.skipUnless(os.name == "posix", "requires POSIX")
    def test_recovery_requires_explicit_owner_action(self):
        result = run_negative("resume")
        self.assertTrue(result["parity"])
        self.assertEqual(result["receipt"]["exit_code"], 125)
        self.assertEqual(result["action_after_recovery"], "owner")
        self.assertEqual(result["redispatch_action"], "idle")
        self.assertEqual(result["scenario"], "interrupted detached dispatch")
        self.assertEqual(result["mcp"], "recovered")
        self.assertEqual(result["cli_receipt"]["exit_code"], result["receipt"]["exit_code"])
