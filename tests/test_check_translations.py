from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_translations


class MappingTests(unittest.TestCase):
    def test_language_mapping_round_trips(self):
        paths = (
            "README.md",
            "CHANGELOG.md",
            "docs/QUALITY.md",
            "docs/opencode/README.md",
            "docs/opencode/skills-and-agents.md",
            "docs/sdlc/templates/design.md",
            "examples/rag-real/README.md",
            ".opencode/agents/fact-checker.md",
            ".github/pull_request_template.md",
        )
        for name in paths:
            with self.subTest(path=name):
                path = Path(name)
                counterpart = check_translations.russian_counterpart(path)
                self.assertIsNotNone(counterpart)
                assert counterpart is not None
                self.assertEqual(check_translations.english_counterpart(counterpart), path)

    def test_root_and_tree_mappings(self):
        self.assertEqual(check_translations.russian_counterpart(Path("README.md")), Path("README.ru.md"))
        self.assertEqual(
            check_translations.russian_counterpart(Path("docs/sdlc/README.md")),
            Path("docs/ru/sdlc/README.md"),
        )
        self.assertEqual(
            check_translations.russian_counterpart(Path("examples/rag-offline/data/faq.md")),
            Path("examples/ru/rag-offline/data/faq.md"),
        )
        self.assertEqual(
            check_translations.russian_counterpart(Path(".opencode/agents/fact-checker.md")),
            Path("docs/ru/opencode/agents/fact-checker.md"),
        )
        self.assertEqual(
            check_translations.russian_counterpart(Path(".github/pull_request_template.md")),
            Path("docs/ru/github/pull_request_template.md"),
        )

    def test_existing_russian_paths_and_english_summary_are_ignored(self):
        self.assertIsNone(check_translations.russian_counterpart(Path("docs/ru/QUALITY.md")))
        self.assertIsNone(check_translations.russian_counterpart(Path("README.en.md")))
        self.assertIsNone(check_translations.russian_counterpart(Path("LICENSE")))

    def test_root_russian_counterparts_are_not_canonical(self):
        self.assertIsNone(check_translations.russian_counterpart(Path("AGENTS.ru.md")))
        self.assertIsNone(check_translations.russian_counterpart(Path("README.ru.md")))
        self.assertIsNone(check_translations.russian_counterpart(Path("CHANGELOG.ru.md")))


class CheckTests(unittest.TestCase):
    def test_check_reports_missing_and_untranslated(self):
        with mock.patch.object(
            check_translations,
            "canonical_files",
            return_value=[Path("docs/gone.md")],
        ):
            errors = check_translations.check()
        self.assertTrue(any("missing Russian counterpart" in error for error in errors))

    def test_check_passes_with_pair(self):
        with mock.patch.object(
            check_translations,
            "canonical_files",
            return_value=[],
        ):
            self.assertEqual(check_translations.check(), [])

    def test_main_prints_status(self):
        with mock.patch.object(check_translations, "check", return_value=[]):
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(check_translations.main(), 0)
        self.assertIn("Translation check passed", output.getvalue())

    def test_main_returns_one_on_errors(self):
        with mock.patch.object(check_translations, "check", return_value=["broken"]):
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(check_translations.main(), 1)
        self.assertIn("error: broken", output.getvalue())


if __name__ == "__main__":
    unittest.main()
