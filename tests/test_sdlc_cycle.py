import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import ClassVar
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc import cli as sdlc
from sdlc.core.cycle import active_path, agent_may_close_gate, receipt_path, require_clean_git, review_quorum
from sdlc.core.worker import execute


def _restore_pythonpath(original: str | None) -> None:
    if original is None:
        os.environ.pop("PYTHONPATH", None)
    else:
        os.environ["PYTHONPATH"] = original


class CycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Spawned workers and gate children must resolve `sdlc` the way a source checkout run does.
        cls.addClassCleanup(_restore_pythonpath, os.environ.get("PYTHONPATH"))
        os.environ["PYTHONPATH"] = (
            str(Path(__file__).resolve().parents[1] / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")
        )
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

    @unittest.skipUnless(os.name == "posix", "requires POSIX process supervision")
    def test_detached_dispatch_survives_launcher_death_and_runs_once(self):
        item = self.assignment()
        project = self.task.parent.parent
        runner = project / "runner.py"
        runner.write_text(
            "import json, sys, time\n"
            "from pathlib import Path\n"
            "item = json.load(sys.stdin)\n"
            "with Path('invocations').open('a') as calls:\n"
            "    calls.write(item['assignment'] + '\\n')\n"
            "for _ in range(500):\n"
            "    if Path('finish').is_file():\n"
            "        print(item['role'], item['tools_approved'], sep=': ')\n"
            "        break\n"
            "    time.sleep(0.02)\n",
            encoding="utf-8",
        )
        env = {**os.environ, "PYTHONPATH": str(Path(sdlc.__file__).resolve().parents[1])}
        args = [
            sys.executable, "-m", "sdlc", "cycle", "dispatch", str(self.task),
            "--revision", item["revision"], "--assignment", item["assignment"], "--harness", "local",
            "--model", "fixture", "--runner", sys.executable, f"--runner-arg={runner}",
        ]
        launch_script = "import subprocess, sys, time; subprocess.run(sys.argv[1:], check=True); time.sleep(10)"
        launcher = subprocess.Popen(
            [sys.executable, "-c", launch_script, *args],
            cwd=project, stdout=subprocess.DEVNULL, env=env,
        )
        finish = project / "finish"
        try:
            self.wait_for_file(project / "invocations")
            self.assertIsNone(launcher.poll())
            launcher.kill()
            launcher.wait(timeout=5)
            duplicate = subprocess.check_output(args, cwd=project, text=True, timeout=5, env=env)
            self.assertEqual(json.loads(duplicate)["action"], "wait")
            finish.touch()
            receipt_file = receipt_path(self.task, item["assignment"])
            self.wait_for_file(receipt_file)
            receipt = json.loads(receipt_file.read_text())
            self.assertEqual((receipt["exit_code"], receipt["report"]), (0, "planner: False"))
            completed = subprocess.check_output(args, cwd=project, text=True, timeout=5, env=env)
            self.assertEqual(json.loads(completed)["action"], "owner")
            self.assertEqual((project / "invocations").read_text().splitlines(), [item["assignment"]])
        finally:
            finish.touch()
            if launcher.poll() is None:
                launcher.kill()
                launcher.wait(timeout=5)

    def wait_for_file(self, path):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if path.is_file():
                return
            time.sleep(0.02)
        self.fail(f"{path.name} did not appear")

    @unittest.skipUnless(os.name == "posix" and shutil.which("git"), "requires POSIX and Git")
    def test_scheduler_routes_after_owner_decision_and_serializes_workers(self):
        project = self.task.parent.parent
        git = ["git", "-C", str(project), "-c", "core.hooksPath=/dev/null"]
        subprocess.run([*git, "init", "--quiet"], check=True)
        (project / ".gitignore").write_text("/work/\n/.sdlc-runtime/\n", encoding="utf-8")
        runner = project / "runner.py"
        runner.write_text(
            "import json, sys, time\n"
            "from pathlib import Path\n"
            "item = json.load(sys.stdin)\n"
            "if item['role'] == 'planner':\n"
            "    for _ in range(250):\n"
            "        if Path('work/finish').exists():\n"
            "            break\n"
            "        time.sleep(0.02)\n"
            "print(item['role'])\n",
            encoding="utf-8",
        )
        config = project / "routes.json"
        route = {"adapter": "external", "runner": sys.executable, "args": [str(runner)], "model": "fixture"}
        config.write_text(json.dumps({"version": 1, "roles": {
            "planner": route | {"harness": "planning-fixture"},
            "architect": route | {"harness": "design-fixture"},
        }}), encoding="utf-8")
        subprocess.run([*git, "add", ".gitignore", "runner.py", "routes.json"], check=True)
        subprocess.run(
            [*git, "-c", "user.name=Pilot", "-c", "user.email=pilot@example.invalid",
             "commit", "--quiet", "-m", "Fixture"], check=True,
        )
        revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        first = self.assignment(revision)
        args = ("cycle", "schedule", "--root", str(project / "work"), "--config", str(config), "--revision", revision)
        code, stdout, stderr = self.invoke(*args)
        self.assertEqual(code, 0, stderr)
        self.assertEqual(json.loads(stdout)["role"], "planner")
        self.assertEqual(json.loads(self.invoke(*args)[1])["action"], "wait")
        (project / "work" / "finish").touch()
        planner = receipt_path(self.task, first["assignment"])
        self.wait_for_file(planner)
        receipt = json.loads(planner.read_text())
        self.assertEqual((receipt["harness"], receipt["report"]), ("planning-fixture", "planner"))
        self.assertEqual(receipt["revision_proof"], "git-clean-before-and-after")
        self.wait_for_scheduler(args, "idle")
        args = (*args[:-2], "--follow-head")
        with runner.open("a", encoding="utf-8") as stream:
            stream.write("# Updated source snapshot.\n")
        self.assertEqual(json.loads(self.invoke(*args)[1])["action"], "wait")
        subprocess.run([*git, "add", "runner.py"], check=True)
        subprocess.run(
            [*git, "-c", "user.name=Pilot", "-c", "user.email=pilot@example.invalid",
             "commit", "--quiet", "-m", "Advance snapshot"], check=True,
        )
        revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        waiting = self.wait_for_scheduler(args, "idle")["items"][0]
        self.assertEqual((waiting["action"], waiting["receipt"]), ("owner", planner.relative_to(self.task).as_posix()))
        code, _, error = self.invoke(
            "gate", str(self.task), "intake", "--status", "pass", "--owner", "maintainer",
            "--evidence", "task-contract.md: fixture criteria confirmed",
        )
        self.assertEqual(code, 0, error)
        second = self.assignment(revision)
        launched = self.wait_for_scheduler(args, "dispatched")
        self.assertEqual((launched["role"], launched["assignment"]), ("architect", second["assignment"]))
        architect = receipt_path(self.task, second["assignment"])
        self.wait_for_file(architect)
        receipt = json.loads(architect.read_text())
        self.assertEqual((receipt["harness"], receipt["report"]), ("design-fixture", "architect"))

    def wait_for_scheduler(self, args, action):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            code, stdout, stderr = self.invoke(*args)
            self.assertEqual(code, 0, stderr)
            result = json.loads(stdout)
            if result["action"] == action:
                return result
            time.sleep(0.02)
        self.fail(f"scheduler did not reach {action}")

    @unittest.skipUnless(os.name == "posix", "requires POSIX process supervision")
    def test_worker_times_out_adapter_and_keeps_partial_report(self):
        item = self.assignment()
        item["policy"]["max_runtime_minutes"] = 1 / 60
        script = (
            "import json, os, signal, subprocess, sys, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
            "json.load(sys.stdin); "
            "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'], start_new_session=True); "
            "print(os.getpid(), child.pid, flush=True); time.sleep(30)"
        )
        args = SimpleNamespace(
            runner=sys.executable, runner_arg=["-c", script], harness="local", model="fixture", approve_tools=False,
        )
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(execute(self.task, item, args), 124)
        receipt = json.loads(receipt_path(self.task, item["assignment"]).read_text())
        self.assertEqual(receipt["exit_code"], 124)
        adapter, child = map(int, receipt["report"].split())
        with self.assertRaises(ProcessLookupError):
            os.kill(adapter, 0)
        deadline = time.monotonic() + 2
        while True:
            status = subprocess.run(["ps", "-p", str(child), "-o", "stat="], text=True, capture_output=True, check=False)
            if status.returncode or status.stdout.strip().startswith("Z"):
                break
            if time.monotonic() >= deadline:
                self.fail(f"detached child {child} survived the deadline")
            time.sleep(0.02)
        self.assertFalse(active_path(self.task, item["assignment"]).exists())
        self.assertEqual(self.assignment()["action"], "owner")

    @unittest.skipUnless(os.name == "posix", "requires POSIX process supervision")
    def test_failed_receipt_keeps_interrupted_assignment_waiting(self):
        import errno

        item = self.assignment()
        project = self.task.parent.parent
        marker = active_path(self.task, item["assignment"])
        script = (
            "import json, sys; from pathlib import Path; json.load(sys.stdin); "
            "Path('adapter-ran').touch(); print('Finished report')"
        )
        args = SimpleNamespace(
            runner=sys.executable, runner_arg=["-c", script], harness="local", model="fixture",
            approve_tools=False,
        )
        # Inject a receipt publication failure after an actual fixture adapter has run.
        with patch("sdlc.core.worker.write_receipt", side_effect=OSError(errno.ENOSPC, "receipt disk full")):
            with self.assertRaisesRegex(OSError, "receipt disk full"):
                execute(self.task, item, args)
        self.assertTrue((project / "adapter-ran").is_file())
        self.assertFalse(receipt_path(self.task, item["assignment"]).exists())
        self.assertTrue(marker.is_file())
        self.assertEqual(self.assignment()["action"], "wait")
        from sdlc.mcp.tools import call_tool

        with contextlib.chdir(project):
            scheduled = call_tool("sdlc_cycle_schedule", {"revision": item["revision"]}, routes={})
        self.assertEqual(scheduled["data"]["action"], "wait")

    @unittest.skipUnless(os.name == "posix", "requires POSIX process supervision")
    def test_receipt_published_before_error_releases_claim(self):
        import errno

        from sdlc.core.cycle import write_receipt

        item = self.assignment()
        args = SimpleNamespace(
            runner=sys.executable, runner_arg=["-c", "import json,sys; json.load(sys.stdin); print('Report')"],
            harness="local", model="fixture", approve_tools=False,
        )

        def publish_then_fail(*args, **kwargs):
            write_receipt(*args, **kwargs)
            raise OSError(errno.EIO, "error after receipt publication")

        with patch("sdlc.core.worker.write_receipt", side_effect=publish_then_fail):
            with self.assertRaisesRegex(OSError, "error after receipt publication"):
                execute(self.task, item, args)
        self.assertTrue(receipt_path(self.task, item["assignment"]).is_file())
        self.assertFalse(active_path(self.task, item["assignment"]).exists())
        self.assertEqual(self.assignment()["action"], "owner")

    @unittest.skipUnless(os.name == "posix", "requires POSIX process supervision")
    def test_recovery_waits_until_worker_and_adapter_group_have_stopped(self):
        item = self.assignment()
        marker = active_path(self.task, item["assignment"])
        marker.parent.mkdir()
        sleep = [sys.executable, "-c", "import time; time.sleep(30)"]
        with subprocess.Popen(sleep) as worker, subprocess.Popen(sleep, start_new_session=True) as runner:
            try:
                marker.write_text(json.dumps({"version": 1, "worker_pid": worker.pid, "runner_pgid": runner.pid}))
                args = (
                    "cycle", "recover", str(self.task), "--revision", item["revision"], "--assignment",
                    item["assignment"], "--reason", "Interrupted during the pilot.",
                )
                code, _, error = self.invoke(*args)
                self.assertEqual(code, 1)
                self.assertIn("live worker_pid", error)
                worker.kill()
                worker.wait(timeout=5)
                code, _, error = self.invoke(*args)
                self.assertEqual(code, 1)
                self.assertIn("live runner_pgid", error)
            finally:
                if worker.poll() is None:
                    worker.kill()
                runner.kill()
        code, _, error = self.invoke(*args)
        self.assertEqual(code, 0, error)
        self.assertFalse(marker.exists())
        self.assertEqual(self.assignment()["action"], "owner")
        receipt = json.loads(receipt_path(self.task, item["assignment"]).read_text())
        self.assertEqual((receipt["exit_code"], receipt["report"]), (125, "Interrupted during the pilot."))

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

    def test_route_error_message(self):
        from sdlc.adapters import base
        from sdlc.core import scheduler
        with self.assertRaises(ValueError) as caught:
            scheduler.validate_route("fixer", {"adapter": "nope", "model": "m"})
        self.assertEqual(
            str(caught.exception),
            f"fixer: adapter must be external, {', '.join(sorted(base.MANAGED_ADAPTERS))}",
        )

    def test_scheduler_reprefixes_adapter_validation_errors(self):
        from sdlc.core import scheduler
        with self.assertRaises(ValueError) as caught:
            scheduler.validate_route("fixer", {"adapter": "opencode", "model": "m"})
        self.assertEqual(str(caught.exception), "fixer: invalid route fields for opencode")


    def test_failed_gate_is_remediated_by_cli_until_retries_exhausted(self):
        code, _, error = self.invoke(
            "gate", str(self.task), "intake", "--status", "fail",
            "--owner", "maintainer", "--evidence", "task-contract.md: x",
        )
        self.assertEqual(code, 0, error)
        first = self.assignment()
        self.assertEqual((first["action"], first["role"]), ("remediate", "remediator"))
        code, stdout, error = self.invoke("cycle", "next", str(self.task), "--revision", "test-revision", "--attempt", "3")
        self.assertEqual(code, 0, error)
        self.assertEqual(json.loads(stdout)["action"], "owner")

    def test_remediator_records_receipt_without_closing_failed_gate(self):
        self.invoke("gate", str(self.task), "intake", "--status", "fail", "--owner", "maintainer",
                    "--evidence", "task-contract.md: x")
        incoming = self.assignment()
        self.assertEqual(incoming["action"], "remediate")
        args = (
            "cycle", "record", str(self.task), "--revision", "test-revision", "--assignment", incoming["assignment"],
            "--harness", "independent-cli", "--model", "local-model", "--exit-code", "0",
        )
        with patch("sys.stdin", io.StringIO("Fixed the contract.")):
            self.assertEqual(self.invoke(*args)[0], 0)
        manifest = json.loads((self.task / "task.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["gates"]["intake"]["status"], "fail")

    def test_gate_by_quorum_refuses_without_reviewer_quorum(self):
        code, _, stderr = self.invoke("gate", str(self.task), "review", "--status", "pass", "--by-quorum")
        self.assertNotEqual(code, 0, stderr)
        self.assertIn("quorum", stderr.lower())


class FailedGateRemediationTests(unittest.TestCase):
    MANIFEST: ClassVar[dict] = {
        "id": "t1",
        "autonomy": {
            "level": "guided", "max_steps": 10, "max_tool_calls": 10, "max_retries": 2,
            "max_runtime_minutes": 5, "network_access": False, "network_allowlist": [],
            "filesystem_scope": "workspace", "approval_points": [], "kill_switch": True,
        },
    }

    def test_failed_gate_assigns_remediator_within_retry_budget(self):
        from sdlc.core.cycle import assignment

        item = assignment(self.MANIFEST, "r1", {"design": "fail"}, "design", (), attempt=1)
        self.assertEqual((item["action"], item["role"], item["read_only"]), ("remediate", "remediator", False))

    def test_failed_gate_escalates_to_owner_when_retries_exhausted(self):
        from sdlc.core.cycle import assignment

        item = assignment(self.MANIFEST, "r1", {"design": "fail"}, "design", (), attempt=3)
        self.assertEqual(item["action"], "owner")


class ReviewQuorumTests(unittest.TestCase):
    @staticmethod
    def receipt(reviewer: str, exit_code: int, *, model: str = "m-a", harness: str = "h1") -> dict:
        return {"role": "reviewer", "gate": "review", "revision": "r1", "exit_code": exit_code,
                "harness": harness, "model": model, "assignment": reviewer}

    def test_three_independent_passes_close_the_gate(self):
        receipts = [self.receipt("a", 0), self.receipt("b", 0, model="m-b"), self.receipt("c", 0, harness="h2")]
        self.assertEqual(review_quorum(receipts, "review", "r1"), "pass")

    def test_two_passes_with_one_dissent_still_pass(self):
        receipts = [self.receipt("a", 0), self.receipt("b", 0, model="m-b"), self.receipt("c", 1, harness="h2")]
        self.assertEqual(review_quorum(receipts, "review", "r1"), "pass")

    def test_same_adapter_and_model_counts_once(self):
        receipts = [self.receipt("a", 0), self.receipt("b", 0), self.receipt("c", 0)]
        self.assertEqual(review_quorum(receipts, "review", "r1"), "undecided")

    def test_majority_failure_is_a_fail(self):
        receipts = [self.receipt("a", 1), self.receipt("b", 1, model="m-b"), self.receipt("c", 0, harness="h2")]
        self.assertEqual(review_quorum(receipts, "review", "r1"), "fail")

    def test_non_reviewer_receipts_do_not_vote(self):
        receipts = [self.receipt("a", 0), dict(self.receipt("b", 0, model="m-b"), role="implementer"), dict(self.receipt("c", 0, harness="h2"), role="implementer")]
        self.assertEqual(review_quorum(receipts, "review", "r1"), "undecided")

    def test_other_gate_or_revision_is_ignored(self):
        receipts = [self.receipt("a", 0), self.receipt("b", 0, model="m-b"), self.receipt("c", 0, harness="h2")]
        self.assertEqual(review_quorum(receipts, "review", "r2"), "undecided")


class AgentGateCloseTests(unittest.TestCase):
    def write_receipts(self, task: Path, votes: list[tuple[str, int, str]]) -> None:
        (task / ".sdlc-cycle").mkdir(parents=True, exist_ok=True)
        for index, (model, exit_code, role) in enumerate(votes):
            data = {"role": role, "gate": "review", "revision": "r1", "exit_code": exit_code,
                    "harness": f"h{index}", "model": model}
            (task / ".sdlc-cycle" / f"receipt-{index}.json").write_text(json.dumps(data), encoding="utf-8")

    def test_agent_may_close_gate_only_with_reviewer_quorum_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory)
            self.write_receipts(task, [("m-a", 0, "reviewer"), ("m-b", 0, "reviewer"), ("m-c", 1, "reviewer")])
            self.assertTrue(agent_may_close_gate(task, "review", "r1"))

    def test_agent_may_close_gate_with_manifest_quorum(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory)
            (task / "task.json").write_text(json.dumps({"autonomy": {"quorum": 1}}), encoding="utf-8")
            self.write_receipts(task, [("m-a", 0, "reviewer")])
            self.assertTrue(agent_may_close_gate(task, "review", "r1"))

    def test_agent_may_not_close_gate_without_quorum(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory)
            self.write_receipts(task, [("m-a", 0, "reviewer"), ("m-b", 0, "implementer"), ("m-c", 0, "implementer")])
            self.assertFalse(agent_may_close_gate(task, "review", "r1"))

