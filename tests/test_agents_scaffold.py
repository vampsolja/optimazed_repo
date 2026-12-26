import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sdlc.core.agents_scaffold import scaffold


class ScaffoldTests(unittest.TestCase):
    def test_force_refuses_hard_link(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target"
            target.mkdir()
            outside = root / "outside"
            outside.write_text("keep")
            os.link(outside, target / "AGENTS.md")
            with self.assertRaisesRegex(ValueError, "hard link"):
                scaffold(target, force=True)
            self.assertEqual(outside.read_text(), "keep")

    def test_idempotence_refusal_and_force(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            scaffold(target)
            agents = target / "AGENTS.md"
            original = agents.read_bytes()
            self.assertTrue((target / "skills" / "gate-checking" / "SKILL.md").is_file())
            scaffold(target)
            self.assertEqual(agents.read_bytes(), original)
            agents.write_text("custom")
            with self.assertRaisesRegex(ValueError, "overwrite"):
                scaffold(target)
            self.assertEqual(agents.read_text(), "custom")
            scaffold(target, force=True)
            self.assertEqual(agents.read_bytes(), original)

    def test_cli_accepts_target(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, "-m", "sdlc", "agents", "--target", directory],
                                    capture_output=True, check=False, cwd=Path(__file__).resolve().parents[1],
                                    env={"PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")})
            self.assertEqual(result.returncode, 0, result.stderr)
