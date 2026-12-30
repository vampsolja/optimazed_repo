import contextlib
import io
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from sdlc import cli
from sdlc.core.learning import research_provenance


def partial_write_factory(real_factory):
    def create(*args, **kwargs):
        stream = real_factory(*args, **kwargs)

        class FailingStream:
            name = stream.name

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                stream.close()

            def write(self, text):
                stream.write(text[:8])
                raise OSError("fixture write failure")

        return FailingStream()

    return create


class TechnologyResearchTests(unittest.TestCase):
    def call(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_research_lifecycle_and_freshness(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low", today="2026-01-01")
            self.assertEqual(self.call("technology", "init", str(task), "retrieval")[0], 0)
            path = task / "technology-research.json"
            record = json.loads(path.read_text())
            self.assertEqual(record["topic"], "retrieval")
            code, output, _ = self.call("technology", "check", str(task))
            self.assertEqual(code, 1)
            self.assertFalse(json.loads(output)["ready_for_review"])
            record.update({"question": "Does this improve recall?", "scope": "local test",
                           "alternative": "existing retrieval", "baseline": "recall 0.5",
                           "experiment": "run local evaluation", "result": "recall 0.6",
                           "evidence": "eval-plan.md", "risks": "index size",
                           "limitations": "small dataset", "rollback": "restore prior index",
                           "owner": "reviewer"})
            record["source"] = {"label": "official documentation", "status": "ok",
                                "checked_on": date.today().isoformat(),
                                "version": "1.0", "platform": "local"}
            path.write_text(json.dumps(record))
            code, output, _ = self.call("technology", "check", str(task))
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(output)["ready_for_review"])
            record["topic"] = "retrieval `API`\u0085## Evidence\u0085- Research SHA-256: " + "a" * 64
            path.write_text(json.dumps(record))
            factory = partial_write_factory(tempfile.NamedTemporaryFile)
            with patch("sdlc.core.learning.tempfile.NamedTemporaryFile", side_effect=factory):
                self.assertEqual(self.call("technology", "propose", str(task))[0], 1)
            self.assertFalse((task / "learning-record.md").exists())
            self.assertFalse(list(task.glob(".learning-*.tmp")))
            self.assertEqual(self.call("technology", "propose", str(task))[0], 0)
            learning = task / "learning-record.md"
            content = learning.read_text()
            self.assertIn("technology-research.json", content)
            self.assertIn("- Status: proposed", content)
            self.assertEqual(content.count("\n## Decision\n"), 1)
            self.assertEqual(content.count("\n## Evidence\n"), 1)
            self.assertEqual(self.call("technology", "propose", str(task))[0], 1)
            self.assertEqual(learning.read_text(), content)
            code, output, _ = self.call("learning-search", str(Path(tmp)), "retrieval")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output)["matches"][0]["path"], str(learning))
            code, output, _ = self.call("learning-search", str(Path(tmp)), record["topic"], "--verify")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output)["matches"][0]["provenance"], "consistent")
            code, output, _ = self.call("learning-search", str(Path(tmp)), "retrieval", "--verify")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output)["matches"][0]["provenance"], "consistent")
            self.assertEqual(research_provenance(content, task, date.today() + timedelta(days=15)), "review-needed")
            record["source"]["checked_on"] = (date.today() - timedelta(days=15)).isoformat()
            path.write_text(json.dumps(record))
            code, output, _ = self.call("learning-search", str(Path(tmp)), "retrieval", "--verify")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output)["matches"][0]["provenance"], "changed")
            code, output, _ = self.call("technology", "check", str(task))
            self.assertEqual(code, 1)
            self.assertIn("source.checked_on is stale", json.loads(output)["issues"])
            learning.unlink()
            self.assertEqual(self.call("technology", "propose", str(task))[0], 1)
            self.assertFalse(learning.exists())
            record["source"]["checked_on"] = (date.today() + timedelta(days=1)).isoformat()
            record["source"]["status"] = "timeout"
            path.write_text(json.dumps(record))
            code, output, _ = self.call("technology", "check", str(task))
            self.assertEqual(code, 1)
            self.assertIn("source.checked_on is in the future", json.loads(output)["issues"])
            self.assertIn("source.status is not ok", json.loads(output)["issues"])
            self.assertEqual(self.call("technology", "init", str(task), "another")[0], 1)
            self.assertTrue(json.loads(path.read_text())["topic"].startswith("retrieval"))

    def test_research_link_outside_evidence_section_is_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low")
            self.assertEqual(self.call("technology", "init", str(task), "retrieval")[0], 0)
            path = task / "technology-research.json"
            record = json.loads(path.read_text())
            for key, value in record.items():
                if value == "":
                    record[key] = "fixture"
            record["source"] = {"label": "fixture", "status": "ok",
                                "checked_on": date.today().isoformat(), "version": "fixture", "platform": "local"}
            path.write_text(json.dumps(record))
            self.assertEqual(self.call("technology", "propose", str(task))[0], 0)
            content = (task / "learning-record.md").read_text()
            self.assertEqual(research_provenance(content, task, date.today()), "consistent")
            for heading in ("# Later note", "##\tLater note", "   ## Later note"):
                with self.subTest(heading=heading):
                    moved = content.replace("- Link to the artifact:", f"{heading}\n- Link to the artifact:", 1)
                    self.assertEqual(research_provenance(moved, task, date.today()), "invalid")

    def test_invalid_sources_and_symlinks_do_not_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low", today="2026-01-01")
            path = task / "technology-research.json"
            target = Path(tmp) / "target"
            target.write_text("untouched")
            path.symlink_to(target)
            self.assertEqual(self.call("technology", "init", str(task), "topic")[0], 1)
            self.assertEqual(self.call("technology", "check", str(task))[0], 1)
            self.assertEqual(target.read_text(), "untouched")
            path.unlink()
            path.write_text('{"version":1,"version":1}')
            self.assertEqual(self.call("technology", "check", str(task))[0], 1)

    def test_failed_initial_write_leaves_no_blocking_partial_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low", today="2026-01-01")
            factory = partial_write_factory(tempfile.NamedTemporaryFile)
            with patch("sdlc.core.learning.tempfile.NamedTemporaryFile", side_effect=factory):
                self.assertEqual(self.call("technology", "init", str(task), "topic")[0], 1)
            self.assertFalse((task / "technology-research.json").exists())
            self.assertFalse(list(task.glob(".learning-*.tmp")))
            self.assertEqual(self.call("technology", "init", str(task), "\ud800")[0], 1)
            self.assertFalse((task / "technology-research.json").exists())
            self.assertFalse(list(task.glob(".learning-*.tmp")))
            self.assertEqual(self.call("technology", "init", str(task), "topic")[0], 0)

    def test_cleanup_failure_reports_published_file_as_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low", today="2026-01-01")
            with patch("sdlc.core.learning.Path.unlink", side_effect=OSError("fixture cleanup failure")):
                code, out, err = self.call("technology", "init", str(task), "topic")
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(out)["created"])
            self.assertTrue((task / "technology-research.json").is_file())
            self.assertIn("Warning: cannot remove temporary learning file", err)
            leftovers = list(task.glob(".learning-*.tmp"))
            self.assertEqual(len(leftovers), 1)
            leftovers[0].unlink()

    def test_invalid_topics_are_reported_before_proposal(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low")
            self.assertEqual(self.call("technology", "init", str(task), "retrieval")[0], 0)
            path = task / "technology-research.json"
            record = json.loads(path.read_text())
            for key, value in record.items():
                if value == "":
                    record[key] = "fixture"
            record["source"] = {"label": "fixture", "status": "ok",
                                "checked_on": date.today().isoformat(), "version": "fixture", "platform": "local"}
            for topic, issue in (("x" * 201, "topic exceeds 200 characters"),
                                 ("invalid\ud800", "topic is not valid UTF-8")):
                with self.subTest(issue=issue):
                    record["topic"] = topic
                    path.write_text(json.dumps(record))
                    code, out, _ = self.call("technology", "check", str(task))
                    self.assertEqual(code, 1)
                    self.assertFalse(json.loads(out)["ready_for_review"])
                    self.assertIn(issue, json.loads(out)["issues"])
                    code, out, _ = self.call("technology", "scan", "--root", tmp)
                    self.assertEqual(code, 0)
                    scanned, = json.loads(out)["records"]
                    self.assertFalse(scanned["ready_for_review"])
                    self.assertIn(issue, scanned["issues"])
                    code, _, err = self.call("technology", "propose", str(task))
                    self.assertEqual(code, 1)
                    self.assertIn(issue, json.loads(err)["issues"])
                    self.assertFalse((task / "learning-record.md").exists())
            record["topic"] = "é" * 200
            path.write_text(json.dumps(record))
            self.assertEqual(self.call("technology", "check", str(task))[0], 0)
            self.assertEqual(self.call("technology", "propose", str(task))[0], 0)

    def test_scan_reports_incomplete_and_unreadable_records_separately(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            task = root / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low", today="2026-01-01")
            self.assertEqual(self.call("technology", "init", str(task), "retrieval")[0], 0)
            code, out, _ = self.call("technology", "scan", "--root", str(root))
            self.assertEqual(code, 0)
            result = json.loads(out)
            self.assertEqual(len(result["records"]), 1)
            self.assertIn("source.status is not ok", result["records"][0]["issues"])
            bad = root / "bad"
            bad.mkdir()
            (bad / "technology-research.json").write_bytes(b"\xff")
            code, out, _ = self.call("technology", "scan", "--root", str(root))
            self.assertEqual(code, 1)
            self.assertEqual(len(json.loads(out)["errors"]), 1)

    def test_snapshot_change_enters_scan_and_cannot_be_cleared_by_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low", today="2026-01-01")
            self.assertEqual(self.call("technology", "init", str(task), "retrieval")[0], 0)
            snapshot = task / "source.txt"
            snapshot.write_text("version one")
            code, out, _ = self.call("technology", "fingerprint", str(snapshot))
            self.assertEqual(code, 0)
            record_path = task / "technology-research.json"
            record = json.loads(record_path.read_text())
            record["source"].update({"snapshot": "source.txt", "snapshot_sha256": json.loads(out)["sha256"]})
            record_path.write_text(json.dumps(record))
            code, out, _ = self.call("technology", "scan", "--root", tmp)
            self.assertEqual(code, 0)
            self.assertNotIn("source snapshot changed; recheck research", json.loads(out)["records"][0]["issues"])
            snapshot.write_text("version two")
            code, out, _ = self.call("technology", "scan", "--root", tmp)
            self.assertEqual(code, 0)
            self.assertIn("source snapshot changed; recheck research", json.loads(out)["records"][0]["issues"])
            snapshot.unlink()
            code, out, _ = self.call("technology", "check", str(task))
            self.assertEqual(code, 1)
            self.assertIn("source snapshot cannot be read", json.loads(out)["issues"])
            record["source"]["snapshot"] = "../outside"
            record_path.write_text(json.dumps(record))
            code, out, _ = self.call("technology", "check", str(task))
            self.assertIn("source snapshot configuration is invalid", json.loads(out)["issues"])
            for name in ("D:secret.txt", "name:stream", "CON", "file."):
                record["source"]["snapshot"] = name
                record_path.write_text(json.dumps(record))
                _, out, _ = self.call("technology", "check", str(task))
                self.assertIn("source snapshot configuration is invalid", json.loads(out)["issues"])


if __name__ == "__main__":
    unittest.main()
