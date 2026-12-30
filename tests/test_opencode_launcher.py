"""Managed CLI launcher imports the authoritative SDLC package in a clean child."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc.adapters.opencode import _write_cli_launcher
from sdlc.cli import __version__


@unittest.skipUnless(os.name == "posix", "managed launcher uses POSIX shell")
class OpenCodeLauncherTests(unittest.TestCase):
    def test_launcher_imports_trusted_package_without_caller_entrypoint_or_pythonpath(self):
        with tempfile.TemporaryDirectory(prefix="sdlc launcher with spaces ") as directory:
            root = Path(directory)
            launcher = root / "sdlc"
            project = root / "project"
            project.mkdir()
            # Simulate an unrelated project module with the same package name.
            (project / "sdlc.py").write_text("raise RuntimeError('wrong module imported')\n", encoding="utf-8")
            with patch.object(sys, "argv", [str(root / "missing-parent-entry.py")]):
                _write_cli_launcher(launcher)
            for pythonpath in (None, str(project)):
                env = {"PATH": os.environ.get("PATH", os.defpath), "HOME": str(root)}
                if pythonpath is not None:
                    env["PYTHONPATH"] = pythonpath
                with self.subTest(pythonpath=pythonpath):
                    result = subprocess.run(
                        [str(launcher), "--version"], cwd=project, env=env,
                        text=True, capture_output=True, check=False, timeout=10,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.strip(), f"sdlc {__version__}")
