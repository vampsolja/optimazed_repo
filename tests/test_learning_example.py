import json
import os
import subprocess
import sys
import unittest
from pathlib import Path


class LearningExampleTests(unittest.TestCase):
    def test_offline_example_preserves_review_and_detects_source_change(self):
        root = Path(__file__).resolve().parents[1]
        env = {**os.environ, "PYTHONPATH": str(root / "src")}
        result = subprocess.run([sys.executable, "examples/learning-cycle/demo.py"], cwd=root, env=env,
                                capture_output=True, text=True, check=False, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["proposal"], "proposed")
        self.assertEqual(report["before"], "consistent")
        self.assertEqual(report["after_source_change"], "review-needed")
        self.assertEqual(report["human_review"], "pending")
        self.assertIn("release", report["open_gates"])


if __name__ == "__main__":
    unittest.main()
