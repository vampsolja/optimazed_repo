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

    def test_parent_file_refused_before_installation(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            (target / "skills").write_text("existing user file")
            with self.assertRaises((OSError, ValueError)):
                scaffold(target)
            self.assertEqual([path.name for path in target.iterdir()], ["skills"])
            self.assertEqual((target / "skills").read_text(), "existing user file")

    def run_agents_check(self, target, *extra):
        root = Path(__file__).resolve().parents[1]
        return subprocess.run([sys.executable, "-m", "sdlc", "agents", "--target", str(target), "--check", *extra],
                              capture_output=True, text=True, check=False, cwd=root,
                              env={"PYTHONPATH": str(root / "src")})

    def test_check_missing_files_does_not_install(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            result = self.run_agents_check(target)
            self.assertEqual(result.returncode, 1, result.stderr)
            for name in ("AGENTS.md", "skills/gate-checking/SKILL.md", "skills/evidence-recording/SKILL.md"):
                self.assertIn(f"missing: {name}", result.stderr)
            self.assertEqual(list(target.iterdir()), [])

    def test_check_success_does_not_rewrite(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            paths = scaffold(target)
            for path in paths:
                os.utime(path, (1, 1))
            before = [(path.read_bytes(), path.stat().st_mtime_ns) for path in paths]
            result = self.run_agents_check(target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual([(path.read_bytes(), path.stat().st_mtime_ns) for path in paths], before)

    def test_check_reports_different_and_missing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            scaffold(target)
            (target / "AGENTS.md").write_text("custom instructions")
            missing = target / "skills" / "gate-checking" / "SKILL.md"
            missing.unlink()
            result = self.run_agents_check(target)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("different: AGENTS.md", result.stderr)
            self.assertIn("missing: skills/gate-checking/SKILL.md", result.stderr)
            self.assertEqual((target / "AGENTS.md").read_text(), "custom instructions")
            self.assertFalse(missing.exists())

    def test_check_conflict_with_force_is_usage_error(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            result = self.run_agents_check(target, "--force")
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(list(target.iterdir()), [])

    def test_check_refuses_symlink_without_reading_or_writing_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "project"
            target.mkdir()
            outside = root / "outside"
            outside.write_text("keep")
            (target / "AGENTS.md").symlink_to(outside)
            result = self.run_agents_check(target)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("symlink", result.stderr)
            self.assertEqual(outside.read_text(), "keep")
