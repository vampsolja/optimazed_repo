import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import case_study_quality


class CaseStudyTests(unittest.TestCase):
    def test_probe_failure_cleans_only_owned_scratch_directories(self):
        temporary_directory = tempfile.TemporaryDirectory
        allocated = []
        with temporary_directory() as directory:
            root = Path(directory)
            sentinel = root / "keep.txt"
            sentinel.write_bytes(b"User data")

            def allocate(*args, **kwargs):
                scratch = temporary_directory(*args, **kwargs)
                allocated.append(Path(scratch.name))
                return scratch

            with (
                mock.patch.object(case_study_quality, "ROOT", root),
                mock.patch.object(case_study_quality.tempfile, "TemporaryDirectory", side_effect=allocate),
                mock.patch.object(case_study_quality, "repo_scan_metrics", return_value={}),
                mock.patch.object(case_study_quality, "markdown_probes", side_effect=OSError("probe failure")),
                self.assertRaisesRegex(OSError, "probe failure"),
            ):
                case_study_quality.main()
            self.assertEqual(len(allocated), 2)
            self.assertTrue(all(not path.exists() for path in allocated))
            self.assertEqual(sentinel.read_bytes(), b"User data")
            self.assertEqual(list(root.iterdir()), [sentinel])

    def test_second_allocation_failure_cleans_first_scratch_directory(self):
        temporary_directory = tempfile.TemporaryDirectory
        allocated = []
        with temporary_directory() as directory:
            root = Path(directory)
            sentinel = root / "keep.txt"
            sentinel.write_bytes(b"User data")

            def allocate(*args, **kwargs):
                if kwargs.get("prefix") == "sdlc-secret-probe-":
                    raise OSError("allocation failure")
                scratch = temporary_directory(*args, **kwargs)
                allocated.append(Path(scratch.name))
                return scratch

            with (
                mock.patch.object(case_study_quality, "ROOT", root),
                mock.patch.object(case_study_quality.tempfile, "TemporaryDirectory", side_effect=allocate),
                self.assertRaisesRegex(OSError, "allocation failure"),
            ):
                case_study_quality.main()
            self.assertEqual(len(allocated), 1)
            self.assertFalse(allocated[0].exists())
            self.assertEqual(sentinel.read_bytes(), b"User data")
            self.assertEqual(list(root.iterdir()), [sentinel])

    def test_markdown_probes_match_expectations(self):
        with tempfile.TemporaryDirectory(dir=case_study_quality.ROOT) as directory:
            results = case_study_quality.markdown_probes(Path(directory))
        by_case = {item["case"]: item for item in results}
        self.assertTrue(by_case["clean"]["caught"] is True)
        self.assertTrue(all(by_case[name]["caught"] for name in ("broken-internal-link", "external-url", "trailing-whitespace", "broken-anchor")))
        self.assertTrue(all(item["caught"] for item in results))
        self.assertEqual(by_case["clean"]["check_docs_errors"], 0)

    def test_secret_probes_count_true_and_false_positives(self):
        with tempfile.TemporaryDirectory() as directory:
            metrics = case_study_quality.secret_probes(Path(directory))
        self.assertEqual(metrics["synthetic_secrets"], 8)
        self.assertEqual(metrics["benign_samples"], 3)
        self.assertEqual(metrics["true_positives"], 8)
        self.assertEqual(metrics["false_negatives"], 0)
        self.assertEqual(metrics["false_positives"], 0)

    def test_repo_scan_metrics_find_no_secrets(self):
        metrics = case_study_quality.repo_scan_metrics()
        self.assertEqual(metrics["findings"], 0)
        self.assertGreater(metrics["files"], 100)

    def test_main_writes_artifact_to_custom_path(self):
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / "report.json"
            code = case_study_quality.main(["--artifact", str(artifact)])
            self.assertEqual(code, 0)
            payload = json.loads(artifact.read_text(encoding="utf-8"))
            self.assertEqual(payload["check_docs"]["cases"][0]["case"], "clean")
            self.assertEqual(payload["secret_scan"]["true_positives"], 8)
            self.assertIn("markdownlint", payload)


if __name__ == "__main__":
    unittest.main()
