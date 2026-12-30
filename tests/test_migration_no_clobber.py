"""Migration must not replace a plan created concurrently by the task owner."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc import cli


class MigrationPlanTests(unittest.TestCase):
    def test_concurrent_plan_is_preserved_and_legacy_manifest_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low")
            manifest_path = task / "task.json"
            plan_path = task / "autonomy-plan.md"
            owner_plan = plan_path.read_bytes() + b"\nOwner-specific plan created during migration.\n"
            plan_path.unlink()
            legacy = json.loads(manifest_path.read_text())
            legacy["schema_version"] = 1
            legacy.pop("autonomy")
            manifest_path.write_text(json.dumps(legacy), encoding="utf-8")
            original = manifest_path.read_bytes(), manifest_path.stat().st_mtime_ns
            named_temp = tempfile.NamedTemporaryFile

            def concurrent_creator(*args, **kwargs):
                if kwargs.get("prefix") == ".autonomy-":
                    with plan_path.open("xb") as plan:
                        plan.write(owner_plan)
                return named_temp(*args, **kwargs)

            with (patch("sdlc.core.evidence.tempfile.NamedTemporaryFile", side_effect=concurrent_creator),
                  contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as error):
                code = cli.main(["migrate", str(task), "--json"])
            self.assertEqual(plan_path.read_bytes(), owner_plan, "migration replaced the concurrent owner plan")
            self.assertEqual(code, 1, error.getvalue())
            self.assertEqual((manifest_path.read_bytes(), manifest_path.stat().st_mtime_ns), original)
            self.assertFalse((task / ".gate.lock").exists())
            self.assertEqual(list(task.glob(".*.tmp")), [])

            # A normal retry validates the now-existing owner plan and preserves it.
            plan_before = plan_path.read_bytes(), plan_path.stat().st_mtime_ns
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(cli.main(["migrate", str(task), "--json"]), 0)
            result = json.loads(output.getvalue())
            self.assertTrue(result["migrated"])
            self.assertFalse(result["autonomy_created"])
            self.assertEqual(json.loads(manifest_path.read_text())["schema_version"], 2)
            self.assertEqual((plan_path.read_bytes(), plan_path.stat().st_mtime_ns), plan_before)

    def test_new_plan_publication_failure_does_not_change_legacy_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low")
            manifest_path = task / "task.json"
            plan_path = task / "autonomy-plan.md"
            plan_path.unlink()
            legacy = json.loads(manifest_path.read_text())
            legacy["schema_version"] = 1
            legacy.pop("autonomy")
            manifest_path.write_text(json.dumps(legacy), encoding="utf-8")
            original = manifest_path.read_bytes(), manifest_path.stat().st_mtime_ns
            with (patch("sdlc.core.evidence.os.link", side_effect=OSError("hard links unavailable")),
                  contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as error):
                code = cli.main(["migrate", str(task), "--json"])
            self.assertEqual(code, 1)
            self.assertIn("hard links unavailable", error.getvalue())
            self.assertFalse(plan_path.exists())
            self.assertEqual((manifest_path.read_bytes(), manifest_path.stat().st_mtime_ns), original)
            self.assertFalse((task / ".gate.lock").exists())
            self.assertEqual(list(task.glob(".*.tmp")), [])

    def test_manifest_replace_failure_keeps_foreign_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low")
            manifest_path = task / "task.json"
            plan_path = task / "autonomy-plan.md"
            plan_path.unlink()
            legacy = json.loads(manifest_path.read_text())
            legacy["schema_version"] = 1
            legacy.pop("autonomy")
            manifest_path.write_text(json.dumps(legacy), encoding="utf-8")
            original_replace = Path.replace

            def owner_plan_then_fail(self, target):
                if self.name.startswith(".task-"):
                    plan_path.unlink()
                    plan_path.write_text("owner plan", encoding="utf-8")
                    raise OSError("manifest replace failed")
                return original_replace(self, target)

            with (patch.object(Path, "replace", autospec=True, side_effect=owner_plan_then_fail),
                  contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO())):
                self.assertEqual(cli.main(["migrate", str(task), "--json"]), 1)
            self.assertEqual(plan_path.read_text(encoding="utf-8"), "owner plan")

    def test_manifest_replace_failure_rolls_back_published_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory) / "demo"
            cli.create_task(task, "demo", "Demo", "owner", "low")
            manifest_path = task / "task.json"
            plan_path = task / "autonomy-plan.md"
            plan_path.unlink()
            legacy = json.loads(manifest_path.read_text())
            legacy["schema_version"] = 1
            legacy.pop("autonomy")
            manifest_path.write_text(json.dumps(legacy), encoding="utf-8")
            original_replace = Path.replace

            def fail_manifest_replace(self, target):
                if self.name.startswith(".task-"):
                    raise OSError("manifest replace failed")
                return original_replace(self, target)

            with (patch.object(Path, "replace", autospec=True, side_effect=fail_manifest_replace),
                  contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as error):
                code = cli.main(["migrate", str(task), "--json"])
            self.assertEqual(code, 1)
            self.assertIn("manifest replace failed", error.getvalue())
            self.assertFalse(plan_path.exists(), "failed migration left a published plan behind")

            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(cli.main(["migrate", str(task), "--json"]), 0)
            self.assertTrue(json.loads(output.getvalue())["autonomy_created"])
