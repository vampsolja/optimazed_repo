import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CliJsonShapesTests(unittest.TestCase):
    def test_queue_agent_and_invalid_shapes(self):
        from sdlc.core.evidence import cycle_queue_items
        from sdlc.core.shapes import SHAPES
        from sdlc.core.task import create_task

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_task(root / "active", "active", "Active", "owner", "low")
            invalid = root / "invalid"
            invalid.mkdir()
            (invalid / "task.json").write_text("not json")
            queue = cycle_queue_items(root, "rev")
            self.assertEqual(queue[0]["action"], "agent")
            self.assertEqual(set(queue[0]), set(SHAPES["cycle_queue"]) | set(SHAPES["cycle_queue_agent"]))
            self.assertEqual(set(queue[1]), set(SHAPES["cycle_queue_invalid"]))

    def test_machine_readable_shapes(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory) / "work"
            task = work / "sdlc-demo"
            shutil.copytree(ROOT / "examples" / "sdlc-demo", task)

            def run(*args):
                result = subprocess.run([sys.executable, "-m", "sdlc", *map(str, args)],
                                        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
                                        capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)

            from sdlc.core.shapes import SHAPES

            status = run("status", task, "--json")
            self.assertEqual(set(status), set(SHAPES["status"]))
            check = run("check", task, "--json")
            self.assertEqual(set(check[0]), set(SHAPES["check"]))
            queue = run("cycle", "queue", "--root", work, "--revision", "rev")
            self.assertEqual(set(queue[0]), set(SHAPES["cycle_queue"]))
            gate = run("gate", task, "intake", "--status", "pass", "--owner", "owner",
                       "--evidence", "task-contract.md", "--json")
            self.assertEqual(set(gate), set(SHAPES["gate"]))
            evidence = run("evidence", "test", "--json", "--label", "test", "--revision", "rev", task,
                           "--", sys.executable, "-c", "print('test output')")
            self.assertEqual(set(evidence), set(SHAPES["evidence"]))
            self.assertEqual(evidence["exit_code"], 0)
            self.assertTrue(Path(evidence["path"]).is_file())
