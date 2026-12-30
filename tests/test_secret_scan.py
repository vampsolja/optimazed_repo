from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from os import fsdecode, fsencode
from pathlib import Path
from subprocess import run
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import secret_scan

REPO = Path(__file__).resolve().parents[1]


def fake_github_token() -> str:
    return "gh" + "p_" + "a" * 36


def fake_private_key() -> str:
    return "-----BEGIN " + "RSA PRIVATE KEY-----"


class ScanTextTests(unittest.TestCase):
    def test_detects_github_token(self) -> None:
        findings = secret_scan.scan_text("config.py", f"token = '{fake_github_token()}'\n")
        self.assertEqual([finding["rule"] for finding in findings], ["github-token"])

    def test_detects_private_key_header(self) -> None:
        findings = secret_scan.scan_text("key.pem", fake_private_key() + "\n")
        self.assertEqual([finding["rule"] for finding in findings], ["private-key"])

    def test_detects_anthropic_key(self) -> None:
        key = "sk-" + "ant-" + "b" * 24
        findings = secret_scan.scan_text("notes.md", key + "\n")
        self.assertEqual([finding["rule"] for finding in findings], ["anthropic-key"])

    def test_ignores_short_and_placeholder_values(self) -> None:
        text = "api_key = '<your-key-here>'\nsk-short\nBEGIN PRIVATE KEY\n"
        self.assertEqual(secret_scan.scan_text("doc.md", text), [])

    def test_reports_line_and_column(self) -> None:
        findings = secret_scan.scan_text("a.txt", "first\n" + fake_github_token() + "\n")
        self.assertEqual(findings[0]["line"], 2)
        self.assertEqual(findings[0]["column"], 1)


class ScanPathsTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix", "requires symlink support")
    def test_does_not_read_symlink_target_outside_repository(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            root.mkdir()
            target = root.parent / "external.txt"
            target.write_text(fake_github_token() + "\n", encoding="utf-8")
            link = root / "link.txt"
            link.symlink_to(target)
            self.assertEqual(secret_scan.scan_paths([link], root), [])

    @unittest.skipUnless(os.name == "posix", "requires symlink support")
    def test_scans_dangling_symlink_text_as_repository_content(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            link = root / "link.txt"
            link.symlink_to(fake_github_token())
            self.assertIn(link, secret_scan.walk_files(root))
            findings = secret_scan.scan_paths([link], root)
            self.assertEqual(findings, [{"path": "link.txt", "line": 1, "rule": "github-token", "column": 1}])

    @unittest.skipUnless(hasattr(os, "mkfifo"), "requires POSIX FIFOs")
    def test_skips_nonregular_files_without_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            fifo = Path(directory) / "pipe"
            os.mkfifo(fifo)
            completed = subprocess.run(
                [sys.executable, str(REPO / "scripts/secret_scan.py"), "--json", str(fifo)],
                capture_output=True, text=True, timeout=3, check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(json.loads(completed.stdout), {"findings": []})

    def test_scans_directory_and_skips_binary_suffix(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "leak.txt").write_text(fake_github_token() + "\n", encoding="utf-8")
            (root / "image.png").write_bytes(fake_github_token().encode())
            files = secret_scan.walk_files(root)
            findings = secret_scan.scan_paths(files, root)
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0]["path"], "leak.txt")


class MainTests(unittest.TestCase):
    def test_clean_file_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ok.py"
            path.write_text("print('hello')\n", encoding="utf-8")
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = secret_scan.main([str(path)])
            self.assertEqual(code, 0)
            self.assertIn("Secret scan passed", stream.getvalue())

    def test_leak_exits_one_without_echoing_value(self) -> None:
        token = fake_github_token()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "leak.txt"
            path.write_text(token + "\n", encoding="utf-8")
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = secret_scan.main([str(path)])
            self.assertEqual(code, 1)
            self.assertNotIn(token, stream.getvalue())

    def test_json_output_shape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "leak.txt"
            path.write_text(fake_github_token() + "\n", encoding="utf-8")
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = secret_scan.main([str(path), "--json"])
            self.assertEqual(code, 1)
            payload = json.loads(stream.getvalue())
            self.assertEqual(payload["findings"][0]["rule"], "github-token")


if __name__ == "__main__":
    unittest.main()

class CliAndFileTests(unittest.TestCase):
    def test_tracked_files_lists_repo_files(self):
        files = secret_scan.tracked_files(REPO)
        self.assertTrue(any(str(path).endswith("pyproject.toml") for path in files))

    @unittest.skipUnless(sys.platform.startswith("linux"), "requires Git filenames with arbitrary bytes")
    def test_default_scan_finds_tokens_in_non_utf8_git_paths(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run(["git", "init", "-q"], cwd=root, capture_output=True, check=True)
            raw_name = b"leak-" + bytes([0xff]) + b".txt"
            name = fsdecode(raw_name)
            if fsencode(name) != raw_name or not any(0xDC80 <= ord(char) <= 0xDCFF for char in name):
                self.skipTest("filesystem encoding does not preserve arbitrary filenames through surrogateescape")
            unicode_name = "кофе.txt"
            control_name = "control-\n\x1b.txt"
            filenames = (name, unicode_name, control_name)
            token = fake_github_token()
            for filename in filenames:
                (root / filename).write_text(token + "\n", encoding="utf-8")
            run(["git", "add", "--", *filenames], cwd=root, capture_output=True, check=True)

            output = io.StringIO()
            with mock.patch.object(secret_scan, "ROOT", root), redirect_stdout(output):
                code = secret_scan.main(["--json"])
            self.assertEqual(code, 1)
            # The JSON must round-trip the actual paths and remain valid UTF-8.
            payload = json.loads(output.getvalue().encode("utf-8"))
            self.assertCountEqual(payload["findings"], [
                {"path": filename, "line": 1, "rule": "github-token", "column": 1}
                for filename in filenames
            ])
            self.assertNotIn(token, output.getvalue())

            output = io.StringIO()
            with mock.patch.object(secret_scan, "ROOT", root), redirect_stdout(output):
                self.assertEqual(secret_scan.main([]), 1)
            self.assertIn(r"leak-\udcff.txt:1: github-token", output.getvalue())
            self.assertIn(unicode_name + ":1: github-token", output.getvalue())
            self.assertIn(r"control-\n\x1b.txt:1: github-token", output.getvalue())
            self.assertNotIn("\x1b", output.getvalue())
            self.assertNotIn(token, output.getvalue())
            output.getvalue().encode("utf-8")

            binary_output = io.BytesIO()
            with io.TextIOWrapper(binary_output, encoding="ascii", errors="strict") as console:
                with mock.patch.object(secret_scan, "ROOT", root), redirect_stdout(console):
                    self.assertEqual(secret_scan.main([]), 1)
                console.flush()
                ascii_report = binary_output.getvalue().decode("ascii")
            self.assertIn(r"leak-\udcff.txt:1: github-token", ascii_report)
            self.assertIn(r"\u043a\u043e\u0444\u0435.txt:1: github-token", ascii_report)
            self.assertNotIn(token, ascii_report)

    def test_walk_files_skips_hidden_and_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "keep.py").write_text("x = 1\n", encoding="utf-8")
            (root / "node_modules").mkdir()
            (root / "node_modules" / "cache.py").write_text("x = 3\n", encoding="utf-8")
            (root / "skip.bin").write_bytes(b"\x00\x01")
            (root / "big.log").write_text("x\n", encoding="utf-8")
            files = secret_scan.walk_files(root)
            names = [path.name for path in files]
            self.assertIn("keep.py", names)
            self.assertNotIn("cache.py", names)

    def test_scan_paths_handles_outside_root_and_oversize(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inside = root / "inside.txt"
            inside.write_text("AKIA" + "A" * 16 + "\n", encoding="utf-8")
            findings = secret_scan.scan_paths([inside], root)
            self.assertEqual(len(findings), 1)

            big = root / "big.txt"
            big.write_bytes(b"AKIA" + b"B" * 16 + b"\n" * secret_scan.MAX_BYTES)
            self.assertEqual(secret_scan.scan_paths([big], root), [])

            outside = Path(directory) / "other" / "leak.txt"
            outside.parent.mkdir()
            outside.write_text("AKIA" + "C" * 16 + "\n", encoding="utf-8")
            results = secret_scan.scan_paths([outside], root)
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["path"], "other/leak.txt")

    def test_main_json_and_explicit_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            leak = Path(directory) / "leak.txt"
            leak.write_text("AKIA" + "A" * 16 + "\n", encoding="utf-8")
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = secret_scan.main(["--json", str(leak)])
            self.assertEqual(code, 1)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(len(payload["findings"]), 1)
            self.assertNotIn("AKIA", stdout.getvalue())

        clean_dir = tempfile.TemporaryDirectory()
        try:
            clean = Path(clean_dir.name) / "clean.txt"
            clean.write_text("safe\n", encoding="utf-8")
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = secret_scan.main([str(clean)])
            self.assertEqual(code, 0)
            self.assertIn("1 file(s) checked", stdout.getvalue())
        finally:
            clean_dir.cleanup()
