import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_site


class CheckSiteTests(unittest.TestCase):
    def test_checks_local_links_assets_and_encoded_anchors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs").mkdir()
            (root / "docs/index.html").write_text('<h1 id="раздел">Guide</h1>', encoding="utf-8")
            (root / "search.js").write_text("// Search", encoding="utf-8")
            (root / "index.html").write_text(
                '<a href="docs/?query=1#%D1%80%D0%B0%D0%B7%D0%B4%D0%B5%D0%BB">Guide</a>'
                '<a href="/docs/index.html#раздел">Root</a><a href="#home">Home</a>'
                '<a name="home"></a><script src="search.js"></script>'
                '<a href="https://example.invalid/ignored">External</a>'
                '<a href="mailto:test@example.invalid">Email</a>',
                encoding="utf-8",
            )
            audit = check_site.audit_site(root)
            self.assertEqual(audit.pages, 2)
            self.assertEqual(audit.references, 4)
            self.assertEqual(audit.anchors, 3)
            self.assertEqual(audit.errors, [])

    def test_reports_missing_assets_anchors_and_escaping_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text(
                '<a href="gone.html">Gone</a><a href="#gone">Anchor</a>'
                '<script src="gone.js"></script><img src="gone.png">'
                '<link href="gone.css"><a href="../outside.html">Outside</a>'
                '<a href="http://[invalid">Invalid</a>',
                encoding="utf-8",
            )
            errors = check_site.audit_site(root).errors
            self.assertEqual(len(errors), 7)
            self.assertEqual(sum("missing target" in error for error in errors), 4)
            self.assertTrue(any("missing anchor" in error for error in errors))
            self.assertTrue(any("escapes site root" in error for error in errors))
            self.assertTrue(any("malformed URL" in error for error in errors))

    def test_rejects_symlinked_html_and_external_directory_index(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            site = root / "site"
            site.mkdir()
            (root / "outside.html").write_text("<h1>Outside</h1>", encoding="utf-8")
            (site / "alias.html").symlink_to(root / "outside.html")
            (site / "docs").mkdir()
            (site / "docs/index.html").symlink_to(root / "outside.html")
            (site / "index.html").write_text('<a href="docs/">Docs</a>', encoding="utf-8")
            errors = check_site.audit_site(site).errors
            self.assertEqual(sum("symlinked HTML" in error for error in errors), 2)
            self.assertTrue(any("escapes site root" in error for error in errors))

    def test_reports_duplicate_ids_and_anchor_names(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text(
                '<h2 id="added">One</h2><h2 id="added">Two</h2>'
                '<a name="home"></a><a name="home"></a>'
                '<a id="unique" name="unique"></a><h2 id="changed">Only</h2>'
                '<a href="#added">Anchor</a>',
                encoding="utf-8",
            )
            audit = check_site.audit_site(root)
            self.assertEqual(len(audit.errors), 2)
            self.assertEqual(sum("duplicate id" in error for error in audit.errors), 2)
            self.assertTrue(any("'added'" in error for error in audit.errors))
            self.assertTrue(any("'home'" in error for error in audit.errors))
            self.assertEqual(audit.anchors, 1)

    def test_accepts_a_well_formed_sitemap(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text("<h1>Home</h1>", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs/Guide & notes.html").touch()
            (root / "robots.txt").write_text(
                "Sitemap: https://example.test/project/sitemap.xml\n", encoding="utf-8"
            )
            (root / "sitemap.xml").write_text(
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                "<url><loc>https://example.test/project/index.html</loc><lastmod>2024-05-06</lastmod></url>"
                "<url><loc>https://example.test/project/docs/Guide%20%26%20notes.html</loc></url>"
                "</urlset>",
                encoding="utf-8",
            )
            self.assertEqual(check_site.audit_site(root).errors, [])

    def test_reports_sitemap_urls_that_do_not_match_the_published_pages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("index.html", "omitted.html", "download.txt"):
                (root / name).touch()
            (root / "robots.txt").write_text(
                "Sitemap: https://example.test/project/sitemap.xml\n", encoding="utf-8"
            )
            urls = (
                "https://example.test/project/index.html",
                "https://example.test/project/%69ndex.html",
                "https://example.test/project/deleted.html",
                "https://example.test/project/download.txt",
                "https://other.test/project/omitted.html",
                "https://example.test/project-other/omitted.html",
                "https://example.test/project/%2e%2e/omitted.html",
                "https://example.test/project/omitted.html#heading",
            )
            (root / "sitemap.xml").write_text(
                f'<urlset xmlns="{check_site.SITEMAP_NS}">'
                + "".join(f"<url><loc>{url}</loc></url>" for url in urls)
                + "</urlset>",
                encoding="utf-8",
            )
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(check_site.main(["--site", directory]), 1)
            report = output.getvalue()
            self.assertIn("missing published page 'omitted.html'", report)
            self.assertIn("duplicate published page 'index.html'", report)
            for url in urls[2:]:
                self.assertIn(f"unexpected loc {url!r}", report)
            self.assertIn("8 errors", report)

    def test_reports_broken_sitemap_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text("<h1>Home</h1>", encoding="utf-8")
            (root / "sitemap.xml").write_text(
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                "<url><loc>index.html</loc></url>"
                "<url><loc>https://example.test/index.html</loc><lastmod>2024-13-99</lastmod></url>"
                "<url><loc>https://example.test/index.html</loc></url>"
                "<url><loc>https://[broken</loc><lastmod>20240506</lastmod></url>"
                "<url></url>"
                "</urlset>",
                encoding="utf-8",
            )
            errors = check_site.audit_site(root).errors
            self.assertEqual(sum("not an absolute http(s) URL" in error for error in errors), 2)
            self.assertEqual(sum("lastmod is not YYYY-MM-DD" in error for error in errors), 2)
            self.assertTrue(any("duplicate loc" in error for error in errors))
            self.assertTrue(any("missing loc" in error for error in errors))

    def test_requires_sitemap_file_only_when_robots_declares_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").touch()
            robots = root / "robots.txt"
            robots.write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
            self.assertEqual(check_site.audit_site(root).errors, [])

            robots.write_text(
                "User-agent: *\nAllow: /\nSitemap: https://example.test/project/sitemap.xml\n",
                encoding="utf-8",
            )
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(check_site.main(["--site", directory]), 1)
            self.assertIn("robots.txt: declares sitemap.xml, but the file is missing", output.getvalue())

    def test_reports_malformed_sitemap_xml(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text("<h1>Home</h1>", encoding="utf-8")
            (root / "sitemap.xml").write_text("<urlset>", encoding="utf-8")
            errors = check_site.audit_site(root).errors
            self.assertTrue(any("cannot read or parse XML" in error for error in errors))

    def test_main_reports_success_and_empty_site_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(check_site.main(["--site", directory]), 1)
            self.assertIn("no HTML pages found", output.getvalue())
            (root / "index.html").write_text("<h1>Home</h1>", encoding="utf-8")
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(check_site.main(["--site", directory]), 0)
            self.assertIn("1 pages, 0 local references, 0 anchors, 0 errors", output.getvalue())
