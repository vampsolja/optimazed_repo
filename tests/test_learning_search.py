import contextlib
import io
import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path

from sdlc import cli
from sdlc.core.learning import record_metadata


class LearningSearchTests(unittest.TestCase):
    def test_search_ignores_invalid_and_fenced_encoded_topics(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory) / "task"
            task.mkdir()
            (task / "learning-record.md").write_text(
                '- Topic: `"broken\\u0060`\n```\n- Topic: `"hidden\\u0060topic"`\n```\n',
                encoding="utf-8",
            )
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(cli.main(["learning-search", directory, "hidden`topic"]), 0)
            self.assertEqual(json.loads(output.getvalue())["matches"], [])

    def test_metadata_requires_unambiguous_decision_and_valid_date(self):
        body = "## Decision\n- Status: accepted\n- Review date: 2026-12-28\n"
        self.assertEqual(record_metadata(body, date(2026, 12, 27)), ("accepted", "scheduled"))
        self.assertEqual(record_metadata(body, date(2026, 12, 28)), ("accepted", "due"))
        self.assertEqual(record_metadata(body + "- Status: pending\n", date.today())[0], "unknown")
        self.assertEqual(record_metadata(body.replace("2026-12-28", "2026-02-30"), date.today())[1], "unknown")
        self.assertEqual(record_metadata("```\n" + body + "```\n", date.today()), ("unknown", "unknown"))

    def test_metadata_cannot_read_status_from_a_later_markdown_section(self):
        today = date(2026, 12, 27)
        fields = "- Status: accepted\n- Review date: 2099-01-01\n"
        for heading in ("# Later note", "##\tLater note", "   ## Later note"):
            with self.subTest(heading=heading):
                later = f"{heading}\n{fields}"
                self.assertEqual(record_metadata("## Decision\n\n" + later, today),
                                 ("unknown", "unknown"))
                self.assertEqual(record_metadata("## Decision\n" + fields + "\n" + later, today),
                                 ("accepted", "scheduled"))

    def test_long_fence_does_not_expose_inner_decision(self):
        body = "````markdown\n```\n## Decision\n- Status: accepted\n- Review date: 2099-01-01\n````\n"
        self.assertEqual(record_metadata(body, date.today()), ("unknown", "unknown"))
        body = "~~~~\n~~~\n~~~~ suffix\n## Decision\n- Status: accepted\n~~~~~\n"
        self.assertEqual(record_metadata(body, date.today()), ("unknown", "unknown"))
        body += "## Decision\n- Status: proposed\n- Review date: 2099-01-01\n"
        self.assertEqual(record_metadata(body, date.today()), ("proposed", "scheduled"))

    def test_search_reports_matches_and_read_errors_without_following_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "first"
            first.mkdir()
            (first / "learning-record.md").write_text(
                "# API\n## Decision\n- Status: proposed\n- Review date: \n", encoding="utf-8"
            )
            second = root / "second"
            second.mkdir()
            (second / "learning-record.md").symlink_to(first / "learning-record.md")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = cli.main(["learning-search", str(root), "api"])
            data = json.loads(output.getvalue())
            self.assertEqual(result, 1)
            self.assertEqual(data["matches"], [{"path": str(first / "learning-record.md"),
                                                "status": "proposed", "review": "unknown"}])
            self.assertEqual(len(data["errors"]), 1)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "requires named pipes")
    def test_search_refuses_named_pipe_instead_of_blocking(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory) / "task"
            task.mkdir()
            os.mkfifo(task / "learning-record.md")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(cli.main(["learning-search", directory, "topic"]), 1)
            self.assertIn("regular file", json.loads(output.getvalue())["errors"][0])

    def test_verification_does_not_treat_ambiguous_or_unlinked_records_as_consistent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = root / "task"
            task.mkdir()
            record = task / "learning-record.md"
            record.write_text("topic\n## Decision\n- Status: accepted\n")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(cli.main(["learning-search", directory, "topic", "--verify"]), 0)
            self.assertEqual(json.loads(output.getvalue())["matches"][0]["provenance"], "unlinked")
            record.write_text("topic\n- Research SHA-256: bad\n")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(cli.main(["learning-search", directory, "topic", "--verify"]), 0)
            self.assertEqual(json.loads(output.getvalue())["matches"][0]["provenance"], "invalid")
            record.write_text("topic\n## Evidence\n- Link to the artifact: technology-research.json\n"
                              "- Research SHA-256: " + "a" * 64 + "\n")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(cli.main(["learning-search", directory, "topic", "--verify"]), 1)
            self.assertEqual(json.loads(output.getvalue())["matches"][0]["provenance"], "unavailable")

    def test_task_symlink_is_reported_as_incomplete_search(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "real"
            target.mkdir()
            (target / "learning-record.md").write_text("topic")
            (root / "linked").symlink_to(target, target_is_directory=True)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(cli.main(["learning-search", directory, "topic", "--verify"]), 1)
            self.assertEqual(len(json.loads(output.getvalue())["matches"]), 1)
            self.assertIn("symlink refused", json.loads(output.getvalue())["errors"][0])


if __name__ == "__main__":
    unittest.main()
