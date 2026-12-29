import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sdlc import cli
from sdlc.core.scheduler import load_routes


class SchedulerRouteTests(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "routes.json"
            path.write_text(text, encoding="utf-8")
            return load_routes(path)

    def test_duplicate_route_keys_are_rejected_at_all_levels(self):
        route = '{"adapter":"external","runner":"fixture","harness":"fixture","model":"local"}'
        models = '{"adapter":"external","runner":"fixture","harness":"fixture","model":"local","model":"paid"}'
        cases = (
            ('{"version":1,"version":1,"roles":{"planner":' + route + '}}', "version"),
            ('{"version":1,"roles":{"planner":' + route + '},"roles":{"planner":' + route + '}}', "roles"),
            ('{"version":1,"roles":{"planner":' + route + ',"planner":' + route + '}}', "planner"),
            ('{"version":1,"roles":{"planner":' + models + '}}', "model"),
        )
        for text, key in cases:
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, "duplicate routing key"):
                    self.load(text)

    def test_ambiguous_config_never_reaches_scheduler(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "routes.json"
            path.write_text(
                '{"version":1,"roles":{"planner":{"adapter":"external","runner":"fixture",'
                '"harness":"fixture","model":"local","model":"paid"}}}',
                encoding="utf-8",
            )
            stderr = io.StringIO()
            with patch("sdlc.core.scheduler.schedule", return_value={"action": "idle"}) as schedule:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                    code = cli.main(["cycle", "schedule", "--config", str(path), "--revision", "fixture"])
            self.assertEqual(code, 1)
            self.assertIn("duplicate routing key", stderr.getvalue())
            schedule.assert_not_called()

    def test_route_version_must_be_an_integer(self):
        route = {"adapter": "external", "runner": "fixture", "harness": "fixture", "model": "local"}
        for version in (True, 1.0):
            with self.subTest(version=version):
                with self.assertRaisesRegex(ValueError, "requires version 1"):
                    self.load(json.dumps({"version": version, "roles": {"planner": route}}))
        self.assertEqual(
            self.load(json.dumps({"version": 1, "roles": {"planner": route}})),
            {"planner": route},
        )


if __name__ == "__main__":
    unittest.main()
