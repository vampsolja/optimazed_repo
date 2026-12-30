from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class CoverageReportTests(unittest.TestCase):
    def run_fixture(
        self, assertion: str | None, *, expected_failure: bool = False, minimum: int = 85,
        skip_class: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir()
            shutil.copyfile(REPO / "scripts/coverage_report.py", scripts / "coverage_report.py")
            (root / "src").mkdir()
            (root / "src/sample.py").write_text("def add_one(value):\n    return value + 1\n", encoding="utf-8")
            (root / "tests").mkdir()
            if assertion is not None:
                decorator = "    @unittest.expectedFailure\n" if expected_failure else ""
                setup = (
                    "    @classmethod\n    def setUpClass(cls):\n"
                    '        raise unittest.SkipTest("fixture class skip")\n'
                    if skip_class else ""
                )
                (root / "tests/test_fixture.py").write_text(
                    "import sys\nimport unittest\nfrom pathlib import Path\n"
                    'sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))\n'
                    "from sample import add_one\n\n"
                    "class Fixture(unittest.TestCase):\n"
                    f"{setup}{decorator}    def test_add_one(self):\n        {assertion}\n",
                    encoding="utf-8",
                )
            return subprocess.run(
                [sys.executable, str(scripts / "coverage_report.py"), "--min", str(minimum), "--json"],
                cwd=root, capture_output=True, text=True, timeout=15, check=False,
            )

    def test_unexpected_success_fails_even_with_full_coverage(self):
        result = self.run_fixture("self.assertEqual(add_one(1), 2)", expected_failure=True)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("unexpected_successes=1", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_ordinary_failure_still_fails(self):
        result = self.run_fixture("self.assertEqual(add_one(1), 3)")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("failures=1", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_expected_failure_and_success_preserve_json_schema(self):
        for assertion, expected_failure in (("self.assertEqual(add_one(1), 3)", True),
                                            ("self.assertEqual(add_one(1), 2)", False)):
            with self.subTest(expected_failure=expected_failure):
                result = self.run_fixture(assertion, expected_failure=expected_failure)
                self.assertEqual(result.returncode, 0, result.stderr)
                payload = json.loads(result.stdout)
                self.assertEqual(payload, {
                    "total_percent": 100.0,
                    "files": [{"file": "src/sample.py", "covered": 2, "executable": 2, "percent": 100.0}],
                })

    def test_class_skip_is_not_empty_discovery(self):
        result = self.run_fixture("self.fail('must not run')", minimum=0, skip_class=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(set(json.loads(result.stdout)), {"total_percent", "files"})

    def test_no_tests_is_not_a_successful_test_suite(self):
        result = self.run_fixture(None, minimum=0)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("No tests", result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
