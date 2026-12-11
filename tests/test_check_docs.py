import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_docs

ROOT = Path(__file__).resolve().parents[1]


class SlugTests(unittest.TestCase):
    def test_cyrillic_and_punctuation(self):
        self.assertEqual(check_docs.slugify("Привет, мир!"), "привет-мир")

    def test_inline_markdown_is_stripped(self):
        self.assertEqual(
            check_docs.slugify("[Skills](skills.md) и `agents`"),
            "skills-и-agents",
        )

    def test_duplicate_headings_get_suffixes(self):
        text = "# Раздел\n\n## Раздел\n\n## Раздел\n"
        self.assertEqual(check_docs.heading_slugs(text), ["раздел", "раздел-1", "раздел-2"])

    def test_fenced_code_is_ignored(self):
        text = "# Заголовок\n\n```text\n# Не заголовок\n[ссылка](missing.md)\n```\n"
        self.assertEqual(check_docs.heading_slugs(text), ["заголовок"])
        self.assertEqual(check_docs.link_targets(text), [])

    def test_repository_agents_have_frontmatter(self):
        self.assertEqual(check_docs.check_agents(), [])

    def test_json_config_duplicate_keys_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            check_docs.json.loads(
                '{"mcp":{"servers":{}},"mcp":{"servers":{"headroom":{}}}}',
                object_pairs_hook=check_docs.reject_duplicate_keys,
            )

    def test_check_markdown_finds_broken_anchor(self):
        with tempfile.TemporaryDirectory(dir=check_docs.ROOT) as directory:
            root = Path(directory)
            (root / "target.md").write_text("# Раздел\n", encoding="utf-8")
            source = root / "source.md"
            source.write_text("[bad](target.md#missing)\n", encoding="utf-8")
            errors = check_docs.check_markdown(source)
            self.assertTrue(any("broken internal anchor" in error for error in errors))

    def test_check_markdown_accepts_valid_anchor(self):
        with tempfile.TemporaryDirectory(dir=check_docs.ROOT) as directory:
            root = Path(directory)
            (root / "target.md").write_text("# Раздел\n", encoding="utf-8")
            source = root / "source.md"
            source.write_text("[ok](target.md#раздел)\n", encoding="utf-8")
            self.assertEqual(check_docs.check_markdown(source), [])

    def test_check_markdown_rejects_link_escape(self):
        with tempfile.TemporaryDirectory(dir=check_docs.ROOT) as directory:
            source = Path(directory) / "source.md"
            source.write_text("[bad](../../../../etc/passwd)\n", encoding="utf-8")
            errors = check_docs.check_markdown(source)
            self.assertTrue(any("link escapes repository" in error for error in errors))

    def test_check_markdown_rejects_trailing_whitespace(self):
        with tempfile.TemporaryDirectory(dir=check_docs.ROOT) as directory:
            source = Path(directory) / "source.md"
            source.write_text("text \n", encoding="utf-8")
            errors = check_docs.check_markdown(source)
            self.assertTrue(any("trailing whitespace" in error for error in errors))

    def test_check_markdown_rejects_forbidden_reference(self):
        with tempfile.TemporaryDirectory(dir=check_docs.ROOT) as directory:
            source = Path(directory) / "source.md"
            source.write_text("https://example.com\n", encoding="utf-8")
            errors = check_docs.check_markdown(source)
            self.assertTrue(any("forbidden" in error for error in errors))

    def test_check_markdown_rejects_symlink(self):
        with tempfile.TemporaryDirectory(dir=check_docs.ROOT) as directory:
            root = Path(directory)
            target = root / "target.md"
            target.write_text("# Target\n", encoding="utf-8")
            source = root / "source.md"
            source.symlink_to(target)
            errors = check_docs.check_markdown(source)
            self.assertTrue(any("symlink not allowed" in error for error in errors))


if __name__ == "__main__":
    unittest.main()

class RepositoryLevelTests(unittest.TestCase):
    def test_markdown_files_cover_repo_and_skip_non_markdown(self):
        files = check_docs.markdown_files()
        self.assertTrue(any(str(path).endswith("README.md") for path in files))
        self.assertTrue(all(path.suffix == ".md" for path in files))

    def test_link_targets_and_heading_slugs(self):
        text = "[a](x.md#Anchor) [b](#top) [c](mailto:x@y.z) [d](https://e.com)"
        targets = check_docs.link_targets(text)
        self.assertIn("x.md#Anchor", targets)
        self.assertIn("#top", targets)
        self.assertIn("mailto:x@y.z", targets)
        slugs = check_docs.heading_slugs("# Заголовок!\n## Второй\n")
        self.assertIn("заголовок", slugs)
        self.assertIn("второй", slugs)

    def test_check_markdown_catches_missing_file_and_escape(self):
        with tempfile.TemporaryDirectory() as _tmp:
            page = ROOT / ".tmp-page"
            page.mkdir()
            (page / "doc.md").write_text(
                "[x](missing-file.md)\n[y](../../outside.md)\n[z](#absent)\n",
                encoding="utf-8",
            )
            try:
                errors = check_docs.check_markdown(page / "doc.md")
            finally:
                shutil.rmtree(page)
        self.assertTrue(any("broken internal link: missing-file.md" in e for e in errors))
        self.assertTrue(any("link escapes repository" in e for e in errors))
        self.assertTrue(any("broken internal anchor" in e for e in errors))

    def test_repository_checks_pass(self):
        self.assertEqual(check_docs.check_skills(), [])
        self.assertEqual(check_docs.check_agents(), [])

    def test_main_passes_and_counts_markdown(self):
        with mock.patch.object(check_docs, "markdown_files", return_value=[]):
            self.assertEqual(check_docs.main(), 0)

    def test_main_reports_markdown_errors(self):
        with tempfile.TemporaryDirectory(dir=check_docs.ROOT) as tmp:
            page = Path(tmp) / "bad.md"
            page.write_text("[x](missing-file.md)\n", encoding="utf-8")
            with mock.patch.object(check_docs, "markdown_files", return_value=[page]):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(check_docs.main(), 1)
