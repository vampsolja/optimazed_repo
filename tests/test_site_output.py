import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import site_output


class SiteOutputTests(unittest.TestCase):
    def test_rejects_malformed_and_path_traversing_manifests(self):
        cases = [
            "not JSON", "[]",
            json.dumps({"format": "unknown", "files": {}}),
            json.dumps({"format": site_output.FORMAT, "files": []}),
            json.dumps({"format": site_output.FORMAT, "files": {"index.html": 1}}),
            json.dumps({"format": site_output.FORMAT, "files": {"../keep.txt": "bad"}}),
            json.dumps({"format": site_output.FORMAT, "files": {"/keep.txt": "bad"}}),
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            out = root / "site"
            out.mkdir()
            (root / "keep.txt").write_text("Keep\n", encoding="utf-8")
            for text in cases:
                with self.subTest(manifest=text):
                    (out / site_output.MANIFEST).write_text(text, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        site_output.inspect_output(out)
                    self.assertEqual((root / "keep.txt").read_text(encoding="utf-8"), "Keep\n")

    def test_rejects_output_files_and_symlinked_manifest_or_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "keep.txt"
            source.write_text("Keep\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                site_output.inspect_output(source)
            out = root / "site"
            out.mkdir()
            (out / site_output.MANIFEST).symlink_to(source)
            with self.assertRaises(ValueError):
                site_output.inspect_output(out)
            (out / site_output.MANIFEST).unlink()
            (out / "alias").symlink_to(source)
            with self.assertRaises(ValueError):
                site_output.inspect_output(out)
            alias = root / "dangling"
            alias.symlink_to(root / "absent")
            with self.assertRaises(ValueError):
                site_output.inspect_output(alias)

    def test_publication_refuses_a_directory_created_after_preflight(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stage = root / "stage"
            stage.mkdir()
            (stage / "index.html").write_text("Generated\n", encoding="utf-8")
            site_output.write_manifest(stage)
            out = root / "site"
            out.mkdir()
            with self.assertRaisesRegex(ValueError, "changed during"):
                site_output.publish_output(stage, out, None)
            self.assertEqual(list(out.iterdir()), [])
