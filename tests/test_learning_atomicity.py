import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sdlc import cli
from sdlc.core import evidence


class LearningAtomicityTests(unittest.TestCase):
    def call(self, task, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["learn", str(task), *args])
        return code, out.getvalue(), err.getvalue()

    def test_learn_without_force_preserves_record_created_after_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low")
            record = task / "learning-record.md"
            concurrent = "Concurrent human decision\n"
            real_render = evidence.render_template

            def render_while_record_is_created(*args):
                rendered = real_render(*args)
                # A second writer creates the record after learn's existence check.
                record.write_text(concurrent, encoding="utf-8")
                return rendered

            with patch.object(evidence, "render_template", side_effect=render_while_record_is_created):
                code, _, _ = self.call(task)
            self.assertEqual(code, 1)
            self.assertEqual(record.read_text(encoding="utf-8"), concurrent)
            self.assertFalse(list(task.glob(".learning-*.tmp")))

    def test_force_partial_write_failure_preserves_record_and_cleans_temp_file(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low")
            self.assertEqual(self.call(task)[0], 0)
            record = task / "learning-record.md"
            before = record.read_bytes()
            real_temporary = tempfile.NamedTemporaryFile

            def failing_temp(*args, **kwargs):
                stream = real_temporary(*args, **kwargs)

                class PartialWrite:
                    name = stream.name

                    def __enter__(self):
                        return self

                    def __exit__(self, *_args):
                        stream.close()

                    def write(self, text):
                        stream.write(text[:8])
                        raise OSError("simulated partial disk write")

                return PartialWrite()

            with patch.object(tempfile, "NamedTemporaryFile", side_effect=failing_temp):
                code, _, err = self.call(task, "--force")
            self.assertEqual(code, 1)
            self.assertIn("simulated partial disk write", err)
            self.assertEqual(record.read_bytes(), before)
            self.assertFalse(list(task.glob(".learning-*.tmp")))

    def test_cleanup_failure_does_not_report_published_record_as_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low")
            with patch.object(Path, "unlink", side_effect=OSError("simulated cleanup failure")):
                code, _, err = self.call(task)
            self.assertEqual(code, 0)
            self.assertIn("Warning: cannot remove temporary learning file", err)
            self.assertTrue((task / "learning-record.md").is_file())
            leftovers = list(task.glob(".learning-*.tmp"))
            self.assertEqual(len(leftovers), 1)
            leftovers[0].unlink()


if __name__ == "__main__":
    unittest.main()
