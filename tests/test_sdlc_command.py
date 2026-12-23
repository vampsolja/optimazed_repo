"""Tests for the data-driven command adapter."""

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

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
# Spawned workers and gate children must resolve `sdlc` the way a source checkout run does.
os.environ["PYTHONPATH"] = (
    str(Path(__file__).resolve().parents[1] / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")
)

from sdlc import cli as sdlc
from sdlc.core.cycle import receipt_path


def _restore_pythonpath(original: str | None) -> None:
    if original is None:
        os.environ.pop("PYTHONPATH", None)
    else:
        os.environ["PYTHONPATH"] = original


def _hermetic_pythonpath(cls) -> None:
    # Spawned workers and gate children must resolve `sdlc` the way a source checkout run does.
    cls.addClassCleanup(_restore_pythonpath, os.environ.get("PYTHONPATH"))
    os.environ["PYTHONPATH"] = (
        str(Path(__file__).resolve().parents[1] / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")
    )


class CommandAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _hermetic_pythonpath(cls)

    def test_arg_prompt_without_instruction_fails(self):
        from sdlc.adapters import command
        route = {"adapter": "command", "model": "m", "runner": "/bin/echo",
                 "args": ["-p", "{prompt}"], "prompt": "arg"}
        command.validate_route(route)
        with self.assertRaises(ValueError):
            command.worker_command(Path("/p/work/demo"), {"assignment": "a", "role": "fixer", "attempt": 1, "revision": "r"}, route)

    def test_profile_requires_prompt_placeholder(self):
        from sdlc.adapters import command
        with self.assertRaises(ValueError):
            command.validate_route({"adapter": "command", "model": "m", "runner": "x", "prompt": "arg"})

    def test_stdin_command_matches_external_shape(self):
        from sdlc.adapters import command
        route = {"adapter": "command", "model": "m", "runner": "python3", "args": ["-c", "pass"]}
        cmd = command.worker_command(Path("/p/work/demo"),
            {"assignment": "a", "task_id": "demo", "role": "fixer", "attempt": 1, "revision": "r"}, route)
        self.assertIn("--runner=python3", cmd)

    def test_arg_prompt_substitutes_the_instruction(self):
        from sdlc.adapters import command
        route = {"adapter": "command", "model": "m", "runner": "/bin/echo",
                 "args": ["-p", "{prompt}"], "prompt": "arg"}
        command.validate_route(route)
        cmd = command.worker_command(Path("/p/work/demo"),
            {"assignment": "a", "task_id": "demo", "role": "fixer", "attempt": 1, "revision": "r",
             "instruction": "close the release gate"}, route)
        self.assertIn("--runner-arg=close the release gate", cmd)
        self.assertNotIn("--runner-arg={prompt}", cmd)


class CommandDispatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _hermetic_pythonpath(cls)
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.task = Path(self.directory.name) / "work" / "command-demo"
        sdlc.create_task(self.task, self.task.name, "Command adapter smoke", "maintainer", "low", today="2026-12-17")

    def invoke(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = sdlc.main(list(args))
        return code, stdout.getvalue(), stderr.getvalue()

    def wait_for_file(self, path):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if path.is_file():
                return
            time.sleep(0.02)
        self.fail(f"{path.name} did not appear")

    @unittest.skipUnless(os.name == "posix" and shutil.which("git"), "requires POSIX and Git")
    def test_command_profile_dispatches_a_full_cycle(self):
        project = self.task.parent.parent
        git = ["git", "-C", str(project), "-c", "core.hooksPath=/dev/null"]
        subprocess.run([*git, "init", "--quiet"], check=True)
        (project / ".gitignore").write_text("/work/\n/.sdlc-runtime/\n", encoding="utf-8")
        # Fake harness: reads the JSON assignment from stdin and reports the role.
        config = project / "routes.json"
        config.write_text(json.dumps({"version": 1, "roles": {
            "planner": {"adapter": "command", "model": "fixture", "runner": sys.executable,
                        "args": ["-c", "import json, sys; print(json.load(sys.stdin)['role'])"]},
        }}), encoding="utf-8")
        subprocess.run([*git, "add", ".gitignore", "routes.json"], check=True)
        subprocess.run([*git, "-c", "user.name=CI", "-c", "user.email=ci@example.invalid",
                        "commit", "--quiet", "-m", "Command adapter fixture"], check=True)
        revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        incoming = json.loads(self.invoke("cycle", "next", str(self.task), "--revision", revision)[1])
        args = ("cycle", "schedule", "--root", str(project / "work"), "--config", str(config), "--revision", revision)
        code, stdout, stderr = self.invoke(*args)
        self.assertEqual(code, 0, stderr)
        launched = json.loads(stdout)
        self.assertEqual(launched["action"], "dispatched")
        self.assertEqual(launched["adapter"], "command")
        receipt_file = receipt_path(self.task, incoming["assignment"])
        self.wait_for_file(receipt_file)
        receipt = json.loads(receipt_file.read_text())
        self.assertEqual((receipt["exit_code"], receipt["report"]), (0, "planner"))
        self.assertEqual((receipt["harness"], receipt["revision_proof"]),
                         ("command", "git-clean-before-and-after"))


if __name__ == "__main__":
    unittest.main()
