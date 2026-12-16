import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import sdlc
from sdlc_cycle import require_clean_git


class CycleTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.task = Path(self.directory.name) / "work" / "cycle-demo"
        sdlc.create_task(self.task, self.task.name, "Portable cycle", "maintainer", "low", today="2026-12-17")

    def invoke(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = sdlc.main(list(args))
        return code, stdout.getvalue(), stderr.getvalue()

    def assignment(self, revision="test-revision"):
        code, stdout, stderr = self.invoke("cycle", "next", str(self.task), "--revision", revision)
        self.assertEqual(code, 0, stderr)
        return json.loads(stdout)

    def test_external_harness_report_is_immutable_and_does_not_close_gate(self):
        incoming = self.assignment()
        self.assertEqual((incoming["gate"], incoming["role"], incoming["read_only"]), ("intake", "planner", True))
        self.assertNotIn("approval_evidence", incoming["policy"])
        manifest = self.task / "task.json"
        original = manifest.read_bytes()
        args = (
            "cycle", "record", str(self.task), "--revision", "test-revision", "--assignment", incoming["assignment"],
            "--harness", "independent-cli", "--model", "local-model", "--exit-code", "0",
        )
        with patch("sys.stdin", io.StringIO("Draft acceptance criteria.")):
            self.assertEqual(self.invoke(*args)[0], 0)
        with patch("sys.stdin", io.StringIO("Overwrite.")):
            self.assertEqual(self.invoke(*args)[0], 1)
        result = self.assignment()
        self.assertEqual(result["action"], "owner")
        receipt = json.loads((self.task / result["receipt"]).read_text())
        self.assertEqual(receipt["report"], "Draft acceptance criteria.")
        self.assertEqual(receipt["harness"], "independent-cli")
        self.assertEqual(manifest.read_bytes(), original)
        self.assertEqual(self.assignment("new-revision")["action"], "agent")
        with patch("sys.stdin", io.StringIO("Unknown snapshot")):
            wrong = self.invoke(*args[:4], "new-revision", *args[5:])
        self.assertEqual(wrong[0], 1)
        self.assertIn("assignment is stale", wrong[2])

    def test_active_attempt_waits_and_a_deliberate_attempt_has_its_own_id(self):
        incoming = self.assignment()
        active = self.task.parent.parent / ".sdlc-runtime" / f"cycle-{incoming['assignment']}.active"
        active.parent.mkdir()
        active.touch()
        self.assertEqual(self.assignment()["action"], "wait")
        with patch("sys.stdin", io.StringIO("Result while attempt is active.")):
            code, _, error = self.invoke(
                "cycle", "record", str(self.task), "--revision", "test-revision", "--assignment",
                incoming["assignment"], "--harness", "local", "--model", "local", "--exit-code", "0",
            )
        self.assertEqual(code, 1)
        self.assertIn("active marker", error)
        code, stdout, error = self.invoke(
            "cycle", "next", str(self.task), "--revision", "test-revision", "--attempt", "2",
        )
        self.assertEqual(code, 0, error)
        retry = json.loads(stdout)
        self.assertEqual((retry["attempt"], retry["action"]), (2, "agent"))
        self.assertNotEqual(retry["assignment"], incoming["assignment"])

    def test_queue_keeps_ready_owner_waiting_and_invalid_entries_distinct(self):
        root = self.task.parent
        for name in ("owner-task", "waiting-task", "broken-task"):
            sdlc.create_task(root / name, name, name, "maintainer", "low", today="2026-12-17")
        (root / "broken-task" / "task.json").write_text("bad manifest", encoding="utf-8")
        args = ("cycle", "queue", "--root", str(root), "--revision", "test-revision")
        code, stdout, stderr = self.invoke(*args)
        self.assertEqual((code, stderr), (1, ""))
        queue = {Path(item["path"]).name: item for item in json.loads(stdout)}
        owner = queue["owner-task"]
        with patch("sys.stdin", io.StringIO("Ready for owner review.")):
            self.assertEqual(self.invoke(
                "cycle", "record", str(root / "owner-task"), "--revision", "test-revision", "--assignment",
                owner["assignment"], "--harness", "local", "--model", "local", "--exit-code", "0",
            )[0], 0)
        runtime = root.parent / ".sdlc-runtime"
        runtime.mkdir()
        (runtime / f"cycle-{queue['waiting-task']['assignment']}.active").touch()
        code, stdout, stderr = self.invoke(*args)
        self.assertEqual((code, stderr), (1, ""))
        items = json.loads(stdout)
        self.assertEqual([item["action"] for item in items], ["invalid", "agent", "owner", "wait"])
        self.assertEqual(items[1]["assignment"], self.assignment()["assignment"])
        self.assertTrue(items[0]["errors"])

    @unittest.skipUnless(shutil.which("git"), "requires Git")
    def test_snapshot_verification_rejects_relabelled_and_dirty_checkouts(self):
        project = Path(self.directory.name).resolve()
        base = ["git", "-C", str(project), "-c", "core.hooksPath=/dev/null"]
        subprocess.run([*base, "init", "--quiet"], check=True)
        (project / ".gitignore").write_text("/work/\n", encoding="utf-8")
        tracked = project / "sample.txt"
        tracked.write_text("before\n", encoding="utf-8")
        subprocess.run([*base, "add", ".gitignore", "sample.txt"], check=True)
        subprocess.run(
            [*base, "-c", "user.name=Pilot", "-c", "user.email=pilot@example.invalid",
             "commit", "--quiet", "-m", "Fixture"],
            check=True,
        )
        head = subprocess.check_output([*base, "rev-parse", "HEAD"], text=True).strip()
        require_clean_git(project, head)
        with self.assertRaisesRegex(ValueError, "complete commit ID"):
            require_clean_git(project, head[:8])
        tracked.write_text("after\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "clean Git checkout"):
            require_clean_git(project, head)
        for flag in ("assume-unchanged", "skip-worktree"):
            with self.subTest(flag=flag):
                tracked.write_text("before\n", encoding="utf-8")
                subprocess.run([*base, "update-index", f"--{flag}", "sample.txt"], check=True)
                try:
                    tracked.write_text("hidden change\n", encoding="utf-8")
                    self.assertEqual(subprocess.check_output([*base, "status", "--porcelain"], text=True), "")
                    with self.assertRaisesRegex(ValueError, "hidden by Git index flags"):
                        require_clean_git(project, head)
                finally:
                    tracked.write_text("before\n", encoding="utf-8")
                    subprocess.run([*base, "update-index", f"--no-{flag}", "sample.txt"], check=True)
        require_clean_git(project, head)

    def test_owner_decisions_advance_roles_and_release_stays_with_owner(self):
        for gate, role in (("intake", "planner"), ("design", "architect"), ("plan", "planner"),
                           ("implementation", "implementer"), ("verification", "verifier"), ("review", "reviewer")):
            incoming = self.assignment()
            self.assertEqual((incoming["gate"], incoming["role"]), (gate, role))
            self.assertEqual(incoming["read_only"], role != "implementer")
            artifact = sdlc.GATE_EVIDENCE_HINTS[gate][0]
            code, _, error = self.invoke("gate", str(self.task), gate, "--status", "pass",
                                         "--owner", "maintainer", "--evidence", f"{artifact}: verified outcome")
            self.assertEqual(code, 0, error)
        self.assertEqual((self.assignment()["gate"], self.assignment()["action"]), ("release", "owner"))
