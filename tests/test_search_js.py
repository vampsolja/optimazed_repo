import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_site


@unittest.skipUnless(shutil.which("node"), "Node.js is required for executable search regressions")
class SearchScriptTests(unittest.TestCase):
    def run_scenario(self, scenario):
        result = subprocess.run(
            ["node", str(ROOT / "tests/search_dom_test.cjs")],
            input=json.dumps({"source": build_site.SEARCH_JS, "scenario": scenario}),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"PASS {scenario}", result.stdout)

    def test_titles_and_snippets_are_literal_text(self):
        self.run_scenario("malicious_fields")

    def test_unsafe_urls_are_rejected_without_attribute_injection(self):
        self.run_scenario("unsafe_urls")

    def test_empty_messages_and_invalid_data_are_safe(self):
        self.run_scenario("empty_and_invalid_data")

    def test_ranking_limit_and_nested_navigation(self):
        self.run_scenario("ranking_limit_and_navigation")

    def test_missing_result_container_is_safe(self):
        self.run_scenario("missing_output")

    def test_rejected_fetch_recovers_on_retry(self):
        self.run_scenario("rejected_fetch")

    def test_http_errors_fail_before_json_and_allow_retry(self):
        self.run_scenario("http_error")

    def test_invalid_json_recovers_on_retry(self):
        self.run_scenario("malformed_json")

    def test_invalid_index_shape_is_retryable(self):
        self.run_scenario("malformed_index")

    def test_pending_requests_are_shared_and_use_latest_query(self):
        self.run_scenario("shared_pending_request")
