import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sdlc import cli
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

    def test_default_scaffold_preserves_file_created_after_preflight(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            agents = target / "AGENTS.md"
            original_mkdir = Path.mkdir

            def concurrent_mkdir(path, *args, **kwargs):
                if path == target and not agents.exists():
                    agents.write_text("concurrent user instructions")
                return original_mkdir(path, *args, **kwargs)

            with mock.patch.object(Path, "mkdir", concurrent_mkdir), self.assertRaises((OSError, ValueError)):
                scaffold(target)
            self.assertEqual(agents.read_text(), "concurrent user instructions")
            self.assertFalse((target / "skills").exists())

    @unittest.skipUnless(os.name == "posix", "requires symlink and hard-link support")
    def test_force_refuses_link_substituted_after_preflight(self):
        for kind in ("symlink", "hardlink"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                target = root / "target"
                target.mkdir()
                agents = target / "AGENTS.md"
                agents.write_text("existing user instructions")
                outside = root / "outside"
                outside.write_text("keep")
                original_mkdir = Path.mkdir

                def concurrent_mkdir(path, *args, link_kind=kind, target=target, agents=agents,
                                     outside=outside, original_mkdir=original_mkdir, **kwargs):
                    if path == target and agents.is_file() and agents.stat().st_ino != outside.stat().st_ino:
                        agents.unlink()
                        if link_kind == "symlink":
                            agents.symlink_to(outside)
                        else:
                            os.link(outside, agents)
                    return original_mkdir(path, *args, **kwargs)

                with mock.patch.object(Path, "mkdir", concurrent_mkdir), self.assertRaises((OSError, ValueError)):
                    scaffold(target, force=True)
                self.assertEqual(outside.read_text(), "keep")
                self.assertFalse((target / "skills").exists())


    def test_default_publish_does_not_replace_file_created_at_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            agents = target / "AGENTS.md"
            original_link = os.link

            def concurrent_link(source, destination, *args, **kwargs):
                if destination == agents:
                    agents.write_text("late user instructions")
                return original_link(source, destination, *args, **kwargs)

            with mock.patch.object(os, "link", concurrent_link), self.assertRaises(FileExistsError):
                scaffold(target)
            self.assertEqual(agents.read_text(), "late user instructions")
            self.assertEqual(list(target.iterdir()), [agents])

    @unittest.skipUnless(os.name == "posix", "requires POSIX file modes")
    def test_force_replacement_preserves_file_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            scaffold(target)
            agents = target / "AGENTS.md"
            original = agents.read_bytes()
            agents.write_text("custom")
            agents.chmod(0o600)
            scaffold(target, force=True)
            self.assertEqual(agents.read_bytes(), original)
            self.assertEqual(agents.stat().st_mode & 0o777, 0o600)


    def test_force_preserves_file_changed_during_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            agents = target / "AGENTS.md"
            agents.write_text("custom")
            original_chmod = os.chmod

            def concurrent_chmod(path, mode):
                agents.write_text("latest user instructions")
                return original_chmod(path, mode)

            with mock.patch.object(os, "chmod", concurrent_chmod), self.assertRaisesRegex(ValueError, "changed"):
                scaffold(target, force=True)
            self.assertEqual(agents.read_text(), "latest user instructions")
            self.assertEqual(list(target.iterdir()), [agents])

    @unittest.skipUnless(os.name == "posix", "requires POSIX file modes")
    def test_force_respects_existing_file_write_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            agents = target / "AGENTS.md"
            agents.write_text("custom")
            agents.chmod(0o400)
            if os.access(agents, os.W_OK):
                self.skipTest("current user can write a read-only file")
            with self.assertRaises(PermissionError):
                scaffold(target, force=True)
            self.assertEqual(agents.read_text(), "custom")
            self.assertEqual(list(target.iterdir()), [agents])

    def test_default_scaffold_keeps_matching_file_created_after_preflight(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            agents = target / "AGENTS.md"
            templates = [
                cli.TEMPLATE_DIR / name
                for name in ("AGENTS.md", "skills/gate-checking/SKILL.md", "skills/evidence-recording/SKILL.md")
            ]
            source_before = [(path.read_bytes(), path.stat().st_mtime_ns) for path in templates]
            original_mkdir = Path.mkdir

            def concurrent_mkdir(path, *args, **kwargs):
                if path == target and not agents.exists():
                    agents.write_bytes(source_before[0][0])
                    os.utime(agents, (1, 1))
                return original_mkdir(path, *args, **kwargs)

            with mock.patch.object(Path, "mkdir", concurrent_mkdir):
                files = scaffold(target)
            self.assertEqual(len(files), 3)
            self.assertEqual(agents.read_bytes(), source_before[0][0])
            self.assertEqual(agents.stat().st_mtime_ns, 1_000_000_000)
            self.assertEqual([(path.read_bytes(), path.stat().st_mtime_ns) for path in templates], source_before)

    def test_new_install_fails_closed_when_hard_link_publication_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            with mock.patch.object(os, "link", side_effect=OSError("hard links unsupported")):
                with self.assertRaisesRegex(OSError, "hard links unsupported"):
                    scaffold(target)
            self.assertEqual(list(target.iterdir()), [])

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
