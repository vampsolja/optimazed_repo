from __future__ import annotations

import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import create_ru_copies


class CreateRussianCopiesTests(unittest.TestCase):
    def test_translation_paths_are_not_canonical(self):
        for path in ("README.ru.md", "docs/ru/README.md", "examples/ru/demo/README.md"):
            with self.subTest(path=path):
                self.assertIsNone(create_ru_copies.ru_path(Path(path)))

    def test_creates_only_missing_drafts_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs").mkdir()
            (root / "README.md").write_text("English\n", encoding="utf-8")
            translation = root / "README.ru.md"
            translation.write_text("Maintained translation\n", encoding="utf-8")
            (root / "docs/new.md").write_text(
                "[Home](../README.md#start)\n```\n[Home](../README.md)\n```\n",
                encoding="utf-8",
            )
            result = subprocess.CompletedProcess(
                [], 0, stdout="README.md\nREADME.ru.md\ndocs/new.md\ndocs/ru/new.md\n"
            )
            with (
                mock.patch.object(create_ru_copies, "ROOT", root),
                mock.patch.object(create_ru_copies.subprocess, "run", return_value=result) as run,
                redirect_stdout(io.StringIO()) as output,
            ):
                self.assertEqual(create_ru_copies.main(), 0)
                self.assertEqual(create_ru_copies.main(), 0)
            self.assertEqual(translation.read_text(encoding="utf-8"), "Maintained translation\n")
            self.assertEqual(
                (root / "docs/ru/new.md").read_text(encoding="utf-8"),
                "[Home](../../README.ru.md#start)\n```\n[Home](../README.md)\n```\n",
            )
            self.assertFalse((root / "README.ru.ru.md").exists())
            self.assertFalse((root / "docs/ru/ru").exists())
            self.assertIn("created 0 Russian drafts; preserved 2 existing paths", output.getvalue())
            self.assertEqual(run.call_args.kwargs["cwd"], root)

    def test_preserves_dangling_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            destination = root / "README.ru.md"
            destination.symlink_to(root / "absent.md")
            result = subprocess.CompletedProcess([], 0, stdout="README.md\n")
            with (
                mock.patch.object(create_ru_copies, "ROOT", root),
                mock.patch.object(create_ru_copies.subprocess, "run", return_value=result),
                redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(create_ru_copies.main(), 0)
            self.assertTrue(destination.is_symlink())
            self.assertFalse((root / "absent.md").exists())

    def test_git_failure_is_not_reported_as_success(self):
        with (
            mock.patch.object(
                create_ru_copies.subprocess,
                "run",
                side_effect=subprocess.CalledProcessError(1, ["git", "ls-files"]),
            ),
            self.assertRaises(subprocess.CalledProcessError),
        ):
            create_ru_copies.main()

    def test_file_created_during_generation_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "README.md"
            source.write_text("English\n", encoding="utf-8")
            destination = root / "README.ru.md"
            read_text = Path.read_text

            def concurrent_read(path, *args, **kwargs):
                text = read_text(path, *args, **kwargs)
                if path == source:
                    destination.write_text("Concurrent translation\n", encoding="utf-8")
                return text

            result = subprocess.CompletedProcess([], 0, stdout="README.md\n")
            with (
                mock.patch.object(create_ru_copies, "ROOT", root),
                mock.patch.object(create_ru_copies.subprocess, "run", return_value=result),
                mock.patch.object(Path, "read_text", concurrent_read),
                redirect_stdout(io.StringIO()) as output,
            ):
                self.assertEqual(create_ru_copies.main(), 0)
            self.assertEqual(
                destination.read_text(encoding="utf-8"), "Concurrent translation\n"
            )
            self.assertIn("created 0 Russian drafts; preserved 1 existing paths", output.getvalue())

    def test_asset_links_resolve_against_repository_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "LICENSE").write_text("License\n", encoding="utf-8")
            with mock.patch.object(create_ru_copies, "ROOT", root):
                self.assertEqual(
                    create_ru_copies.rewrite_target(
                        "../LICENSE", Path("docs/topic.md"), Path("docs/ru/topic.md")
                    ),
                    "../../LICENSE",
                )
