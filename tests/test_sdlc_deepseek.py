import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc.adapters.deepseek import check_hard_links, guard_tool, main, run
from sdlc.adapters.opencode import completion_tool_calls


class ManagedDeepSeekTests(unittest.TestCase):
    def test_launch_isolates_profile_and_only_writes_explicit_scopes(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory).resolve()
            project = fixture / "project"
            task = project / "work" / "demo"
            task.mkdir(parents=True)
            source = project / "src"
            source.mkdir()
            launcher = fixture / "Harness.app" / "bin" / "dsh"
            launcher.parent.mkdir(parents=True)
            launcher.touch(mode=0o700)
            item = {
                "task_id": "demo", "read_only": False, "tools_approved": True,
                "policy": {"level": "approve", "filesystem_scope": ["src"], "network_access": "disabled",
                           "max_runtime_minutes": 1, "max_steps": 4, "max_tool_calls": 3, "max_retries": 0},
            }
            args = argparse.Namespace(
                launcher=str(launcher), endpoint="http://127.0.0.1:8000/v1", model="fixture",
                instruction="Check the change.",
            )

            def fake_launch(command, **options):
                sandbox = Path(command[2]).read_text()
                patch_file = Path(command[command.index("--patch") + 1])
                profile = json.loads(patch_file.read_text())
                provider = profile[-1]["insert"][0]["config"]
                port = provider["baseURL"].split(":")[-1].split("/")[0]
                self.assertIn(f'(allow network-outbound (remote tcp "localhost:{port}"))', sandbox)
                self.assertIn("(deny network*)", sandbox)
                write_rule = next(line for line in sandbox.splitlines() if line.startswith("(allow file-write*"))
                self.assertEqual(str(source) in write_rule, not item["read_only"])
                self.assertNotIn(str(task), write_rule)
                self.assertIn(str(task / "task.json"), sandbox)
                self.assertIn(str(project / ".sdlc-runtime"), sandbox)
                self.assertNotIn("SDLC_PROVIDER_API_KEY", options["env"])
                home = Path(options["env"]["HOME"])
                self.assertTrue(Path(options["env"]["DSH_HOME"]).is_relative_to(home))
                self.assertIn(b"Check the change.", options["input"])
                self.assertEqual(options["cwd"], project)
                options["stdout"].write(b'{"type":"final","text":"fixture report"}\n')
                return subprocess.CompletedProcess(command, 0)

            with (
                patch("sdlc.adapters.deepseek.sys.platform", "darwin"),
                patch("sdlc.adapters.deepseek.SANDBOX", launcher),
                patch("sdlc.adapters.deepseek.Path.cwd", return_value=project),
                patch("sdlc.adapters.deepseek.subprocess.run", side_effect=fake_launch),
                contextlib.redirect_stdout(io.StringIO()) as output,
            ):
                self.assertEqual(run(args, item), 0)
                item["read_only"] = True
                self.assertEqual(run(args, item), 0)
            self.assertEqual(output.getvalue().count("fixture report"), 2)

    def test_background_shell_is_rejected_after_streamed_arguments_are_reassembled(self):
        fragments = [
            {"name": "bash", "arguments": '{"command":"pwd",'},
            {"arguments": '"run_in_background":true}'},
        ]
        events = [
            {"choices": [{"index": 0, "delta": {"tool_calls": [{"index": 0, "function": fragment}]}}]}
            for fragment in fragments
        ]
        response = b"".join(b"data: " + json.dumps(event).encode() + b"\n\n" for event in events)
        response += b"data: [DONE]\n\n"
        with self.assertRaisesRegex(ValueError, "must run in the foreground"):
            completion_tool_calls(response, "text/event-stream", guard_tool)
        response = response.replace(b"true", b"false")
        self.assertEqual(completion_tool_calls(response, "text/event-stream", guard_tool), 1)
        with self.assertRaisesRegex(ValueError, "Unsupported managed DeepSeek tool"):
            guard_tool("job_output", "{}")

    def test_shell_rejects_asynchronous_lists_and_accepts_foreground_operators(self):
        for command in ("sleep 15 &", "(sleep 15 &)", "bash -c 'sleep 15 &'", 'echo "$(sleep 15 &)"'):
            with self.subTest(command=command), self.assertRaisesRegex(ValueError, "background command"):
                guard_tool("bash", json.dumps({"command": command, "run_in_background": False}))
        for command in ("echo 'A & B'", "echo A && echo B", "cat file 2>&1", "cat file &>log", "cat file |& cat"):
            with self.subTest(command=command):
                guard_tool("bash", json.dumps({"command": command}))

    def test_preexisting_hard_links_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scope = root / "scope"
            scope.mkdir()
            outside = root / "outside"
            outside.write_text("protected")
            os.link(outside, scope / "alias")
            with self.assertRaisesRegex(ValueError, "hard link"):
                check_hard_links((scope,))

    def test_cli_records_a_timeout(self):
        argv = ["sdlc_deepseek", "--launcher", "dsh", "--endpoint", "fixture", "--model", "fixture"]
        with (
            patch("sys.argv", argv),
            patch("sys.stdin", io.StringIO("{}")),
            patch("sdlc.adapters.deepseek.run", side_effect=subprocess.TimeoutExpired("fixture", 1)),
            contextlib.redirect_stdout(io.StringIO()) as output,
        ):
            self.assertEqual(main(), 124)
        self.assertIn("assignment timeout", output.getvalue())
