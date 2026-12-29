import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_site
import site_output


def make_root(root: Path) -> None:
    (root / "docs").mkdir()
    (root / "README.md").write_text(
        "# Project\n\nIntro [guide](docs/guide.md) and <script>alert(1)</script>.\n\n"
        "- one\n- two\n  - nested\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n```python\nprint('hi')\n```\n",
        encoding="utf-8",
    )
    (root / "docs" / "guide.md").write_text(
        "# Guide\n\nDetails with [back link](../README.md#project).\n\n- item one\n- item two\n",
        encoding="utf-8",
    )


class BuildSiteTests(unittest.TestCase):
    def test_refuses_source_ancestor_external_and_unowned_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "repository"
            root.mkdir()
            make_root(root)
            for name in ("scripts", "tests", ".git", "work", "unrelated"):
                (root / name).mkdir()
                (root / name / "keep.txt").write_text("Keep me\n", encoding="utf-8")
            external = base / "external"
            external.mkdir()
            (external / "keep.txt").write_text("Keep me too\n", encoding="utf-8")
            before = {str(p.relative_to(base)): p.read_bytes() for p in base.rglob("*") if p.is_file()}
            entries = sorted(str(p.relative_to(base)) for p in base.rglob("*"))
            candidates = [
                root, base, external, root / "docs", root / "docs/fresh",
                *(root / name for name in ("scripts", "tests", ".git", "work", "unrelated")),
            ]
            with mock.patch.object(build_site, "ROOT", root):
                for candidate in candidates:
                    with self.subTest(out=candidate), self.assertRaises(ValueError):
                        build_site.build(candidate, quiet=True)
            self.assertEqual(
                {str(p.relative_to(base)): p.read_bytes() for p in base.rglob("*") if p.is_file()},
                before,
            )
            self.assertEqual(sorted(str(p.relative_to(base)) for p in base.rglob("*")), entries)

    def test_reuses_empty_or_owned_output_without_deleting_the_directory(self):
        for empty_directory in (True, False):
            with self.subTest(empty_directory=empty_directory), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                make_root(root)
                out = root / "site"
                if empty_directory:
                    out.mkdir()
                with mock.patch.object(build_site, "ROOT", root):
                    build_site.build(out, quiet=True)
                    inode = out.stat().st_ino
                    self.assertIsNotNone(site_output.inspect_output(out))
                    (root / "README.md").write_text("# Updated home\n", encoding="utf-8")
                    (root / "docs/guide.md").unlink()
                    build_site.build(out, quiet=True)
                self.assertEqual(out.stat().st_ino, inode)
                self.assertFalse((out / "docs").exists())
                self.assertIn("Updated home", (out / "index.html").read_text(encoding="utf-8"))
                self.assertIsNotNone(site_output.inspect_output(out))
                self.assertEqual(list(root.glob(".site-build-*")), [])

    def test_preserves_modified_output_and_unknown_files_or_directories(self):
        for change in ("modified", "extra-file", "extra-directory"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                make_root(root)
                out = root / "site"
                with mock.patch.object(build_site, "ROOT", root):
                    build_site.build(out, quiet=True)
                    if change == "modified":
                        (out / "index.html").write_text("User changes\n", encoding="utf-8")
                    elif change == "extra-file":
                        (out / "notes.txt").write_text("User notes\n", encoding="utf-8")
                    else:
                        (out / "photos").mkdir()
                    before = {str(p.relative_to(out)): p.read_bytes() for p in out.rglob("*") if p.is_file()}
                    entries = sorted(str(p.relative_to(out)) for p in out.rglob("*"))
                    with self.assertRaises(ValueError):
                        build_site.build(out, quiet=True)
                self.assertEqual(
                    {str(p.relative_to(out)): p.read_bytes() for p in out.rglob("*") if p.is_file()},
                    before,
                )
                self.assertEqual(sorted(str(p.relative_to(out)) for p in out.rglob("*")), entries)

    def test_failed_render_preserves_previous_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            make_root(root)
            out = root / "site"
            with mock.patch.object(build_site, "ROOT", root):
                build_site.build(out, quiet=True)
                before = {str(p.relative_to(out)): p.read_bytes() for p in out.rglob("*") if p.is_file()}
                (root / "README.md").write_text("# Home\n[Broken](missing.md)\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "missing target"):
                    build_site.build(out, quiet=True)
            self.assertEqual(
                {str(p.relative_to(out)): p.read_bytes() for p in out.rglob("*") if p.is_file()},
                before,
            )
            self.assertEqual(list(root.glob(".site-build-*")), [])

    def test_preserves_files_added_during_rendering(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            make_root(root)
            out = root / "site"
            with mock.patch.object(build_site, "ROOT", root):
                build_site.build(out, quiet=True)
                previous = (out / "index.html").read_bytes()
                render = build_site._render_site

                def add_user_file(stage, corpus, base_url=None):
                    result = render(stage, corpus, base_url)
                    (out / "notes.txt").write_text("New user notes\n", encoding="utf-8")
                    return result

                with (
                    mock.patch.object(build_site, "_render_site", side_effect=add_user_file),
                    self.assertRaises(ValueError),
                ):
                    build_site.build(out, quiet=True)
            self.assertEqual((out / "index.html").read_bytes(), previous)
            self.assertEqual((out / "notes.txt").read_text(encoding="utf-8"), "New user notes\n")

    def test_cli_and_builder_refuse_symlinked_output_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            make_root(root)
            out = root / "site"
            with mock.patch.object(build_site, "ROOT", root):
                build_site.build(out, quiet=True)
                (root / "alias").symlink_to(out, target_is_directory=True)
                (root / "dangling").symlink_to(root / "absent", target_is_directory=True)
                (root / "parent").symlink_to(root / "docs", target_is_directory=True)
                for candidate in (root / "alias", root / "dangling", root / "parent/output"):
                    with self.subTest(out=candidate), self.assertRaises(ValueError):
                        build_site.build(candidate, quiet=True)
                self.assertEqual(build_site.main(["--out", str(root / "alias")]), 1)
            self.assertTrue((root / "alias").is_symlink())
            self.assertTrue((root / "dangling").is_symlink())
            self.assertFalse((root / "docs/output").exists())

    def test_publishes_only_reviewed_references_and_downloads(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = {
                "README.md": (
                    "# Home\n[Policy](CONTRIBUTING.md) [License](LICENSE) "
                    "[Skill](.opencode/skills/fact-verification/SKILL.md) "
                    "[Form](.github/ISSUE_TEMPLATE/bug_report.yml)\n"
                ),
                "CONTRIBUTING.md": "# Contributing\n",
                "CONTRIBUTING.ru.md": "# Russian contributing\n",
                ".opencode/skills/fact-verification/SKILL.md": "# Reviewed reference\n[Policy](../../../CONTRIBUTING.md)\n",
                ".opencode/skills/failure-investigation/SKILL.md": "# Failure investigation\n",
                "docs/ru/opencode/skills/failure-investigation/SKILL.md": "# Russian failure investigation\n",
                ".github/pull_request_template.md": "# Pull request\n[Home](../README.md)\n",
                "docs/ru/opencode/skills/fact-verification/SKILL.md": "# Russian reference\n",
                "LICENSE": "Public license\n",
                ".github/ISSUE_TEMPLATE/bug_report.yml": "name: Bug report\n",
                "docs/sdlc/task.schema.json": '{"type": "object"}\n',
                ".opencode/opencode.jsonc": "PRIVATE CONFIG",
                ".opencode/skills/private/SKILL.md": "# Private skill\n",
                "docs/ru/opencode/skills/private/SKILL.md": "# Private reference\n",
                ".github/workflows/private.yml": "PRIVATE WORKFLOW",
                "scripts/private.py": "PRIVATE SCRIPT",
                "private/CONTRIBUTING.md": "# Private policy\n",
                "private/README.md": "# Private readme\n",
                ".env": "PRIVATE ENV",
                "work/private.md": "# Private workspace\n",
            }
            for name, text in sources.items():
                source = root / name
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_text(text, encoding="utf-8")
            with mock.patch.object(build_site, "ROOT", root):
                out = root / "site"
                build_site.build(out, quiet=True)
            for name in (
                "CONTRIBUTING.html", "CONTRIBUTING.ru.html",
                "reference/opencode/skills/fact-verification/SKILL.html",
                "docs/ru/opencode/skills/fact-verification/SKILL.html",
                "reference/opencode/skills/failure-investigation/SKILL.html",
                "docs/ru/opencode/skills/failure-investigation/SKILL.html",
                "reference/github/pull_request_template.html",
            ):
                self.assertTrue((out / name).is_file(), name)
            for name in ("LICENSE", ".github/ISSUE_TEMPLATE/bug_report.yml", "docs/sdlc/task.schema.json"):
                self.assertEqual(
                    (out / build_site.published_path(Path(name))).read_bytes(),
                    (root / name).read_bytes(),
                )
            self.assertFalse((out / ".opencode").exists())
            self.assertFalse((out / ".github").exists())
            self.assertTrue((out / "reference/github/ISSUE_TEMPLATE/bug_report.yml").is_file())
            for name in (
                ".opencode/opencode.jsonc", ".opencode/skills/private/SKILL.html",
                "docs/ru/opencode/skills/private/SKILL.html", ".github/workflows/private.yml",
                "scripts/private.py", ".env", "work/private.html",
                "private/CONTRIBUTING.html", "private/README.html",
                "reference/opencode/opencode.jsonc",
                "reference/opencode/skills/private/SKILL.html",
                "reference/github/workflows/private.yml",
            ):
                self.assertFalse((out / name).exists(), name)

    def test_does_not_publish_allowlisted_symlinks_or_symlinked_parents(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("# Home\n", encoding="utf-8")
            private = root / "work"
            private.mkdir()
            (private / "payload.md").write_text("PRIVATE\n", encoding="utf-8")
            (root / "CONTRIBUTING.md").symlink_to(private / "payload.md")
            (root / "LICENSE").symlink_to(private / "payload.md")
            (root / "docs").symlink_to(private, target_is_directory=True)
            (private / "task.schema.json").write_text("PRIVATE JSON", encoding="utf-8")
            with mock.patch.object(build_site, "ROOT", root):
                self.assertFalse(build_site.safe_source(Path("docs/task.schema.json")))
                self.assertFalse(build_site.safe_source(Path("../payload.md")))
                self.assertFalse(build_site.safe_source(private / "payload.md"))
                corpus = build_site.collect_corpus()
                self.assertNotIn(Path("CONTRIBUTING.md"), corpus)
                out = root / "site"
                build_site.build(out, quiet=True)
            self.assertFalse((out / "LICENSE").exists())
            self.assertFalse((out / "CONTRIBUTING.html").exists())
            self.assertFalse((out / "docs").exists())

    def test_build_rejects_broken_rendered_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("# Home\n[Broken](missing.md)\n", encoding="utf-8")
            with mock.patch.object(build_site, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "missing target"):
                    build_site.build(root / "site", quiet=True)

    def test_sidebar_home_links_resolve_for_each_language_and_depth(self):
        for russian_home in (True, False):
            with self.subTest(russian_home=russian_home), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                names = [
                    "README.md",
                    "docs/nested/guide.md",
                    "docs/ru/nested/guide.md",
                    "examples/demo/README.md",
                    "examples/ru/demo/README.md",
                ]
                if russian_home:
                    names.append("README.ru.md")
                for name in names:
                    source = root / name
                    source.parent.mkdir(parents=True, exist_ok=True)
                    source.write_text("# Page\n", encoding="utf-8")
                with mock.patch.object(build_site, "ROOT", root):
                    out = root / "site"
                    build_site.build(out, quiet=True)
                for name in names:
                    with self.subTest(page=name):
                        source = Path(name)
                        russian = "/ru/" in name or name.endswith(".ru.md")
                        home = "README.ru.html" if russian and russian_home else "index.html"
                        expected = "../" * (len(source.parts) - 1) + home
                        page = out / build_site.page_url(source)
                        text = page.read_text(encoding="utf-8")
                        self.assertIn(
                            f'<h1><a href="{expected}">AI SDLC Control Plane</a></h1>',
                            text,
                        )
                        self.assertTrue((page.parent / expected).resolve().is_file())

    def test_bilingual_language_switches_have_correct_existing_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = {
                "README.md": "# Home\n",
                "README.ru.md": "# Russian home\n",
                "CHANGELOG.md": "# Changes\n",
                "CHANGELOG.ru.md": "# Russian changes\n",
                "docs/nested/guide.md": "# Guide\n",
                "docs/ru/nested/guide.md": "# Russian guide\n",
                "docs/ru/github/pull_request_template.md": "# Reference only\n",
            }
            for name, text in sources.items():
                source = root / name
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_text(text, encoding="utf-8")
            with mock.patch.object(build_site, "ROOT", root):
                out = root / "site"
                result = build_site.build(out, quiet=True)
            self.assertEqual(result["pages"], 7)
            reference = (out / "docs/ru/github/pull_request_template.html").read_text(encoding="utf-8")
            self.assertNotIn('<div class="lang-switch">', reference)
            switches = {
                "index.html": ("en", "README.ru.html"),
                "README.ru.html": ("ru", "index.html"),
                "CHANGELOG.html": ("en", "CHANGELOG.ru.html"),
                "CHANGELOG.ru.html": ("ru", "CHANGELOG.html"),
                "docs/nested/guide.html": ("en", "../ru/nested/guide.html"),
                "docs/ru/nested/guide.html": ("ru", "../../nested/guide.html"),
            }
            for name, (language, href) in switches.items():
                with self.subTest(page=name):
                    page = out / name
                    text = page.read_text(encoding="utf-8")
                    self.assertIn(f'<html lang="{language}">', text)
                    self.assertIn(f'<div class="lang-switch"><a href="{href}">', text)
                    self.assertTrue((page.parent / href).resolve().is_file())

    def test_builds_pages_nav_and_search_index(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            make_root(root)
            original_root = build_site.ROOT
            original_files = build_site.CORPUS_FILES
            original_dirs = build_site.CORPUS_DIRS
            try:
                build_site.ROOT = root
                build_site.CORPUS_FILES = ("README.md",)
                build_site.CORPUS_DIRS = ("docs",)
                out = root / "site"
                result = build_site.build(out, quiet=True)
            finally:
                build_site.ROOT = original_root
                build_site.CORPUS_FILES = original_files
                build_site.CORPUS_DIRS = original_dirs
            self.assertEqual(result["pages"], 2)
            self.assertTrue((out / "index.html").is_file())
            self.assertTrue((out / "docs" / "guide.html").is_file())
            self.assertTrue((out / "search-index.json").is_file())
            self.assertTrue((out / "style.css").is_file())
            self.assertTrue((out / "search.js").is_file())

            index_page = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn("docs/guide.html", index_page)
            self.assertIn("&lt;script&gt;", index_page)
            self.assertNotIn("<script>alert", index_page)
            self.assertIn("<li>one\n</li>", index_page)
            self.assertIn("<li>nested\n</li>", index_page)
            self.assertIn("<table><tbody>", index_page)
            self.assertIn("<pre><code>", index_page)

            guide = (out / "docs" / "guide.html").read_text(encoding="utf-8")
            self.assertIn("../index.html#project", guide)
            self.assertIn('<script src="../search.js">', guide)
            self.assertIn('var SITE_ROOT = "../"', guide)

            payload = json.loads((out / "search-index.json").read_text(encoding="utf-8"))
            self.assertEqual(len(payload), 2)
            self.assertTrue(any("guide" in entry["url"] for entry in payload))
            self.assertTrue(any(entry["title"] == "Project" for entry in payload))

    def test_writes_robots_txt_and_favicon_for_every_page(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            make_root(root)
            original_root = build_site.ROOT
            original_files = build_site.CORPUS_FILES
            original_dirs = build_site.CORPUS_DIRS
            try:
                build_site.ROOT = root
                build_site.CORPUS_FILES = ("README.md",)
                build_site.CORPUS_DIRS = ("docs",)
                out = root / "site"
                build_site.build(out, quiet=True, base_url="")
            finally:
                build_site.ROOT = original_root
                build_site.CORPUS_FILES = original_files
                build_site.CORPUS_DIRS = original_dirs
            self.assertEqual(
                (out / "robots.txt").read_text(encoding="utf-8"),
                "User-agent: *\nAllow: /\n",
            )
            self.assertEqual(
                (out / "favicon.svg").read_text(encoding="utf-8"), build_site.favicon_svg()
            )
            self.assertEqual(
                (out / "favicon.ico").read_bytes(), build_site.favicon_ico()
            )
            self.assertFalse((out / "sitemap.xml").exists())
            index_page = (out / "index.html").read_text(encoding="utf-8")
            guide = (out / "docs" / "guide.html").read_text(encoding="utf-8")
            self.assertIn(
                '<link rel="icon" type="image/svg+xml" href="favicon.svg">',
                index_page,
            )
            self.assertIn(
                '<link rel="icon" type="image/svg+xml" href="../favicon.svg">',
                guide,
            )
            self.assertIn('<link rel="icon" href="favicon.ico" sizes="32x32">', index_page)
            self.assertIn(
                '<link rel="icon" href="../favicon.ico" sizes="32x32">', guide
            )

    def test_refuses_repository_root_output(self) -> None:
        with self.assertRaises(ValueError):
            build_site.build(build_site.ROOT, quiet=True)

    def test_main_reports_error_for_missing_corpus(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with mock.patch.object(build_site, "ROOT", Path(directory)):
                code = build_site.main(["--out", str(Path(directory) / "site")])
        self.assertEqual(code, 1)


class MetaDescriptionTests(unittest.TestCase):
    def test_description_uses_first_prose_paragraph(self):
        raw = "# Title\n\nShort **intro** with [link](a.md).\n\nSecond paragraph.\n"
        self.assertEqual(build_site.page_description(raw, "Title"), "Short intro with link.")

    def test_description_skips_frontmatter_headings_lists_and_code(self):
        raw = (
            "---\ntitle: Front matter value\n---\n\n"
            "## Heading only\n\n- list item\n\n```sh\nsecret_code()\n```\n\n"
            "Real prose here.\n"
        )
        self.assertEqual(build_site.page_description(raw, "Title"), "Real prose here.")

    def test_description_is_bounded_and_falls_back_to_title(self):
        long_text = "# Title\n\n" + " ".join(["word"] * 120)
        summary = build_site.page_description(long_text, "Title")
        self.assertLessEqual(len(summary), 156)
        self.assertTrue(summary.endswith("…"))
        self.assertEqual(build_site.page_description("# Title\n", "Fallback"), "Fallback")

    def test_rendered_pages_include_escaped_description(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text(
                '# Project\n\nIntro with <script>alert("x")</script> and "quotes".\n',
                encoding="utf-8",
            )
            original_root = build_site.ROOT
            original_files = build_site.CORPUS_FILES
            original_dirs = build_site.CORPUS_DIRS
            try:
                build_site.ROOT = root
                build_site.CORPUS_FILES = ("README.md",)
                build_site.CORPUS_DIRS = ()
                build_site.build(root / "site", quiet=True)
            finally:
                build_site.ROOT = original_root
                build_site.CORPUS_FILES = original_files
                build_site.CORPUS_DIRS = original_dirs
            page = (root / "site" / "index.html").read_text(encoding="utf-8")
            self.assertIn('<meta name="description" content="Intro with', page)
            self.assertNotIn("<script>alert", page)
            self.assertNotIn('content="Intro with <script>', page)
            self.assertIn("&quot;quotes&quot;", page)

    def test_content_links_are_not_distinguished_by_color_only(self):
        self.assertIn(".content a { text-decoration: underline;", build_site.STYLE)


if __name__ == "__main__":
    unittest.main()

class SitemapAndIconTests(unittest.TestCase):
    def build(self, root: Path, base_url: str | None) -> Path:
        make_root(root)
        original_root = build_site.ROOT
        original_files = build_site.CORPUS_FILES
        original_dirs = build_site.CORPUS_DIRS
        try:
            build_site.ROOT = root
            build_site.CORPUS_FILES = ("README.md",)
            build_site.CORPUS_DIRS = ("docs",)
            out = root / "site"
            build_site.build(out, quiet=True, base_url=base_url)
            return out
        finally:
            build_site.ROOT = original_root
            build_site.CORPUS_FILES = original_files
            build_site.CORPUS_DIRS = original_dirs

    def test_normalizes_and_rejects_base_urls(self):
        self.assertEqual(
            build_site.normalize_base_url("https://example.test/docs"),
            "https://example.test/docs/",
        )
        self.assertEqual(
            build_site.normalize_base_url("http://example.test/"),
            "http://example.test/",
        )
        self.assertEqual(
            build_site.normalize_base_url(" http://[::1]:8080/project%20docs "),
            "http://[::1]:8080/project%20docs/",
        )
        self.assertIsNone(build_site.normalize_base_url(""))
        self.assertIsNone(build_site.normalize_base_url(None))
        for bad in (
            "example.test",
            "ftp://example.test/",
            "https://example.test/a?b=1",
            "https://example.test/a#frag",
            "https://example.test/a?",
            "https://example.test/a#",
            "https://:443/project",
            "https://user@example.test/",
            "https://example.test:bad/",
            "https://example.test:65536/",
            "https://example.test:/",
            "https://example.test/project docs/",
            "https://example.test/project\n",
            "https://example.test/pro\tject/",
            "https://example.test/project\\docs/",
        ):
            with self.subTest(base_url=bad), self.assertRaises(ValueError):
                build_site.normalize_base_url(bad)

    def test_sitemap_lists_every_page_and_robots_points_to_it(self):
        with tempfile.TemporaryDirectory() as directory:
            out = self.build(Path(directory), "https://example.test/docs")
            sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn('<?xml version="1.0" encoding="UTF-8"?>', sitemap)
            self.assertIn('xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"', sitemap)
            tree = ElementTree.fromstring(sitemap)
            locs = [node.text for node in tree.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
            self.assertEqual(
                locs,
                [
                    "https://example.test/docs/index.html",
                    "https://example.test/docs/docs/guide.html",
                ],
            )
            self.assertEqual(
                (out / "robots.txt").read_text(encoding="utf-8"),
                "User-agent: *\nAllow: /\nSitemap: https://example.test/docs/sitemap.xml\n",
            )

    def test_sitemap_adds_lastmod_only_for_known_pages(self):
        pages = [
            {"path": Path("README.md"), "url": "index.html"},
            {"path": Path("docs/new & ñ.md"), "url": "docs/new & ñ.html"},
        ]
        xml = build_site.sitemap_xml(
            pages, "https://example.test/", {Path("README.md"): "2024-05-06"}
        )
        self.assertIn(
            "<url><loc>https://example.test/index.html</loc><lastmod>2024-05-06</lastmod></url>",
            xml,
        )
        self.assertIn("<url><loc>https://example.test/docs/new%20%26%20%C3%B1.html</loc></url>", xml)
        self.assertEqual(xml.count("<lastmod>"), 1)

    def test_build_passes_git_lastmods_to_the_sitemap(self):
        with tempfile.TemporaryDirectory() as directory:
            with mock.patch.object(
                build_site,
                "git_lastmods",
                return_value={Path("README.md"): "2024-05-06"},
            ):
                out = self.build(Path(directory), "https://example.test/")
            sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
            self.assertEqual(sitemap.count("<lastmod>"), 1)
            self.assertIn("<lastmod>2024-05-06</lastmod>", sitemap)

    @unittest.skipUnless(shutil.which("git"), "git is required")
    def test_git_lastmods_uses_the_latest_commit_per_path(self):
        def commit(root: Path, date: str, *paths: str) -> None:
            env = os.environ | {
                "GIT_AUTHOR_DATE": date,
                "GIT_COMMITTER_DATE": date,
                "GIT_AUTHOR_NAME": "Test",
                "GIT_AUTHOR_EMAIL": "test@example.test",
                "GIT_COMMITTER_NAME": "Test",
                "GIT_COMMITTER_EMAIL": "test@example.test",
            }
            subprocess.run(
                ["git", "add", "--", *paths], cwd=root, check=True, capture_output=True
            )
            subprocess.run(
                ["git", "commit", "-m", "change", "--", *paths],
                cwd=root,
                check=True,
                capture_output=True,
                env=env,
            )

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "docs").mkdir()
            (root / "README.md").write_text("# Home\n", encoding="utf-8")
            source = Path("docs/é [guide].md")
            (root / source).write_text("# A\n", encoding="utf-8")
            commit(root, "2024-01-02T12:00:00+00:00", "README.md", source.as_posix())
            (root / source).write_text("# A changed\n", encoding="utf-8")
            commit(root, "2024-02-03T12:00:00+00:00", source.as_posix())

            original_root = build_site.ROOT
            try:
                build_site.ROOT = root
                dates = build_site.git_lastmods(
                    [Path("README.md"), source, Path("docs/missing.md")]
                )
            finally:
                build_site.ROOT = original_root
            self.assertEqual(
                dates,
                {Path("README.md"): "2024-01-02", source: "2024-02-03"},
            )

    def test_git_lastmods_returns_empty_outside_a_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            original_root = build_site.ROOT
            try:
                build_site.ROOT = Path(directory)
                self.assertEqual(build_site.git_lastmods([Path("README.md")]), {})
            finally:
                build_site.ROOT = original_root

    def test_without_base_url_no_sitemap_is_claimed(self):
        with tempfile.TemporaryDirectory() as directory:
            out = self.build(Path(directory), None)
            self.assertFalse((out / "sitemap.xml").exists())
            self.assertNotIn("Sitemap:", (out / "robots.txt").read_text(encoding="utf-8"))

    def test_favicon_ico_is_a_valid_single_32px_image(self):
        data = build_site.favicon_ico()
        reserved, kind, count = struct.unpack("<HHH", data[:6])
        self.assertEqual((reserved, kind, count), (0, 1, 1))
        width, height, colors, entry_reserved, planes, bits, length, offset = struct.unpack(
            "<BBBBHHII", data[6:22]
        )
        self.assertEqual((width, height, colors, entry_reserved), (32, 32, 0, 0))
        self.assertEqual((planes, bits, offset), (1, 32, 22))
        self.assertEqual(length, len(data) - offset)
        header_size, header_width, header_height = struct.unpack("<Iii", data[22:34])
        self.assertEqual((header_size, header_width, header_height), (40, 32, 64))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            out = self.build(root, None)
            self.assertEqual((out / "favicon.ico").read_bytes(), data)

    def test_both_published_favicons_follow_the_shared_mark(self):
        mark = build_site.FaviconMark(
            extent=32, radius=8, background="#123456", accent="#abcdef",
            stroke=4, points=((6, 8), (26, 8)),
        )
        with tempfile.TemporaryDirectory() as directory:
            with mock.patch.object(build_site, "FAVICON_MARK", mark):
                out = self.build(Path(directory), None)
            svg = ElementTree.parse(out / "favicon.svg").getroot()
            ico = (out / "favicon.ico").read_bytes()

        self.assertEqual(svg.attrib["viewBox"], "0 0 32 32")
        rectangle, line = svg
        self.assertEqual(rectangle.attrib, {"width": "32", "height": "32", "rx": "8", "fill": "#123456"})
        self.assertEqual(line.attrib["points"], "6,8 26,8")
        self.assertEqual(line.attrib["stroke"], "#abcdef")
        self.assertEqual(line.attrib["stroke-width"], "4")
        self.assertEqual(line.attrib["stroke-linecap"], "round")

        bitmap = struct.unpack_from("<I", ico, 18)[0]
        pixels = bitmap + struct.unpack_from("<I", ico, bitmap)[0]
        for (x, y), expected in {
            (0, 0): b"\x00\x00\x00\x00",
            (12, 8): b"\xef\xcd\xab\xff",
            (12, 9): b"\xef\xcd\xab\xff",
            (12, 10): b"\x56\x34\x12\xff",
            (0, 16): b"\x56\x34\x12\xff",
        }.items():
            with self.subTest(x=x, y=y):
                offset = pixels + ((31 - y) * 32 + x) * 4
                self.assertEqual(ico[offset : offset + 4], expected)
        mask = pixels + 32 * 32 * 4
        self.assertEqual(ico[mask + 31 * 4] & 0x80, 0x80)
        self.assertEqual(ico[mask + 15 * 4] & 0x80, 0)


class HelperTests(unittest.TestCase):
    def test_strip_markdown_removes_markup(self):
        text = build_site.strip_markdown("# Title\n\n- item [link](a.md)\n\n```text\ncode\n```\n| a | b |")
        self.assertIn("Title", text)
        self.assertIn("item link", text)
        self.assertNotIn("|", text)
        self.assertNotIn("code", text)

    def test_is_corpus_and_skip_parts(self):
        self.assertTrue(build_site.is_corpus(Path("docs/README.md")))
        self.assertTrue(build_site.is_corpus(Path("README.md")))
        self.assertFalse(build_site.is_corpus(Path("README.en.md")))
        self.assertFalse(build_site.is_corpus(Path("docs/skills/x.md")))
        self.assertFalse(build_site.is_corpus(Path("site/x.md")))
        self.assertFalse(build_site.is_corpus(Path("work/x.md")))

    def test_relative_url_variants(self):
        self.assertEqual(build_site.relative_url("index.html", Path(".")), "index.html")
        self.assertEqual(build_site.relative_url("index.html", Path("docs")), "../index.html")
        self.assertEqual(build_site.relative_url("docs/x.html", Path("docs/a")), "../x.html")

    def test_page_url_variants(self):
        self.assertEqual(build_site.page_url(Path("README.md")), "index.html")
        self.assertEqual(build_site.page_url(Path("docs/guide.md")), "docs/guide.html")
        self.assertEqual(
            build_site.page_url(Path(build_site.ROOT) / "docs" / "guide.md"),
            "docs/guide.html",
        )
        self.assertEqual(
            build_site.page_url(Path(".opencode/agents/fact-checker.md")),
            "reference/opencode/agents/fact-checker.html",
        )
        self.assertEqual(
            build_site.rewrite_link(
                ".github/ISSUE_TEMPLATE/bug_report.yml?raw=1#form", Path(".")
            ),
            "reference/github/ISSUE_TEMPLATE/bug_report.yml?raw=1#form",
        )

    def test_search_js_and_nojekyll_written(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("# Site\n\nBody text for search.\n", encoding="utf-8")
            original_root = build_site.ROOT
            original_files = build_site.CORPUS_FILES
            original_dirs = build_site.CORPUS_DIRS
            try:
                build_site.ROOT = root
                build_site.CORPUS_FILES = ("README.md",)
                build_site.CORPUS_DIRS = ()
                build_site.build(root / "site", quiet=True)
            finally:
                build_site.ROOT = original_root
                build_site.CORPUS_FILES = original_files
                build_site.CORPUS_DIRS = original_dirs
            js = (root / "site" / "search.js").read_text(encoding="utf-8")
            self.assertIn("SITE_ROOT", js)
            self.assertIn("search-index.json", js)
            self.assertTrue((root / "site" / ".nojekyll").is_file())
            page = (root / "site" / "index.html").read_text(encoding="utf-8")
            self.assertIn('var SITE_ROOT = ""', page)
            self.assertNotIn('<div class="lang-switch">', page)
            self.assertIn('<div class="next">', page)
            self.assertNotIn('style="text-align:right"', page)

    def test_responsive_layout_rules(self):
        style = build_site.STYLE
        self.assertIn("max-width: 980px; min-width: 0;", style)
        self.assertIn("overflow-wrap: anywhere;", style)
        media = style.split("@media (max-width: 640px)", 1)
        self.assertEqual(len(media), 2)
        rules = media[1]
        self.assertIn("main { padding: 20px 16px; }", rules)
        self.assertIn(".pager { flex-direction: column; gap: 12px; }", rules)
        self.assertIn(".pager .next { text-align: left; }", rules)

class RendererTests(unittest.TestCase):
    def test_blockquote_frontmatter_and_unclosed_fence(self):
        md = "---\ntitle: x\n---\n\n> quoted line\n\n- a\n- b\n\n1. one\n2. two\n\n```python\nprint('x')\n"
        body, _ = build_site.markdown_to_html(md, Path("."))
        self.assertIn("<blockquote><p>quoted line</p></blockquote>", body)
        self.assertNotIn("title: x", body)
        self.assertIn("<ul>", body)
        self.assertIn("<ol>", body)
        self.assertIn("<pre><code>print('x')\n</code></pre>", body)
        self.assertIn("<li>a</li>", body.replace("\n", ""))

    def test_inline_and_links_edges(self):
        body, _ = build_site.markdown_to_html(
            "[ext](https://e.com) [anchor](#top) [mail](mailto:a@b.c) [md](a.md) **bold** *em* `code`",
            Path("docs"),
        )
        self.assertIn('href="https://e.com"', body)
        self.assertIn('href="#top"', body)
        self.assertIn('href="mailto:a@b.c"', body)
        self.assertIn('href="a.html"', body)
        self.assertIn("<strong>bold</strong>", body)
        self.assertIn("<em>em</em>", body)
        self.assertIn("<code>code</code>", body)

    def test_html_in_code_is_escaped(self):
        body, _ = build_site.markdown_to_html("```text\n<script>x</script>\n```", Path("."))
        self.assertIn("&lt;script&gt;", body)

    def test_duplicate_heading_ids_get_unique_suffixes(self):
        md = "# Guide\n\n## Checks\n\n## Checks\n\n## Checks\n\n## checks-2\n\n## Guide\n"
        body, _ = build_site.markdown_to_html(md, Path("."))
        self.assertEqual(
            re.findall(r'id="([^"]+)"', body),
            ["guide", "checks", "checks-2", "checks-3", "checks-2-2", "guide-2"],
        )
