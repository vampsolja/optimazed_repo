"""Status and check read the same unchanged task snapshot; never skip a later check."""

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sdlc.core.agents_scaffold import scaffold
from sdlc.core.task import create_task
from sdlc.mcp.server import serve
from sdlc.mcp.tools import tool_definitions


def run_cli(task: Path, command: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "sdlc", command, str(task), "--json", "--project-only"],
        cwd=task.parent.parent,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True, check=False, timeout=15,
    )


def run_mcp(task: Path, command: str) -> bytes:
    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": f"sdlc_{command}", "arguments": {"task_dir": str(task)},
    }}
    output = io.BytesIO()
    previous = Path.cwd()
    try:
        os.chdir(task.parent.parent)
        serve(io.BytesIO(json.dumps(request).encode() + b"\n"), output, tool_definitions())
    finally:
        os.chdir(previous)
    return output.getvalue()


def snapshot(task: Path) -> dict[Path, tuple[bytes, int]]:
    return {path.relative_to(task): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in task.rglob("*") if path.is_file()}


class GateSnapshotEfficiencyTests(unittest.TestCase):
    def test_generated_gate_skill_uses_one_read_per_unchanged_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            scaffold(target)
            skill = (target / "skills/gate-checking/SKILL.md").read_text()
            self.assertIn("one read per unchanged snapshot", skill)
            self.assertIn("fresh check", skill)
            self.assertNotIn(" --json` and `sdlc check", skill)
            instructions = (target / "AGENTS.md").read_text()
            self.assertNotIn("`sdlc status` and `sdlc check`", instructions)

    def test_cli_and_mcp_equivalence_and_fresh_validation_after_change(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory).resolve() / "work"
            complete = work / "sdlc-demo"
            shutil.copytree(ROOT / "examples/sdlc-demo", complete)
            pending = work / "pending"
            create_task(pending, "pending", "Pending", "owner", "low")
            invalid = work / "invalid"
            create_task(invalid, "invalid", "Invalid", "owner", "low")
            (invalid / "task-contract.md").unlink()
            for task, expected_status, expected_check in (
                (complete, 0, 0), (pending, 3, 1), (invalid, 1, 1),
            ):
                with self.subTest(task=task.name):
                    before = snapshot(task)
                    status = run_cli(task, "status")
                    check = run_cli(task, "check")
                    self.assertEqual(status.returncode, expected_status, status.stderr)
                    self.assertEqual(check.returncode, expected_check, check.stderr)
                    result = json.loads(status.stdout)
                    self.assertEqual(json.loads(check.stdout), [result])
                    self.assertEqual(result["ready"], expected_check == 0)
                    self.assertEqual(bool(result["open_gates"]), task != complete)
                    self.assertEqual(bool(result["errors"]), task == invalid)
                    self.assertTrue(result["gate_decisions"])
                    for command in ("status", "check"):
                        reply = json.loads(run_mcp(task, command))["result"]
                        self.assertFalse(reply.get("isError", False))
                        self.assertEqual(json.loads(reply["content"][0]["text"]), reply["structuredContent"])
                        self.assertEqual(reply["structuredContent"]["data"],
                                         result if command == "status" else [result])
                    self.assertEqual(snapshot(task), before)
            # An earlier ready status is not evidence that the current task still passes.
            (complete / "task-contract.md").unlink()
            current = run_cli(complete, "check")
            self.assertEqual(current.returncode, 1)
            self.assertTrue(json.loads(current.stdout)[0]["errors"])
