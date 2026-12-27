"""Regression tests for real OpenCode fixture process cleanup."""

import os
import shutil
import signal
import subprocess
import sys
import time
import unittest

from test_real_opencode_create import stop_owned_process


@unittest.skipUnless(sys.platform == "darwin", "requires POSIX process groups")
class RealOpenCodeHelperTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ps"), "requires ps")
    def test_cleanup_kills_descendants_after_group_leader_exits(self):
        leader = subprocess.Popen([
            sys.executable, "-c",
            ("import subprocess,sys; "
             "child=subprocess.Popen([sys.executable,'-c','import signal; signal.pause()']); "
             "print(child.pid, flush=True)"),
        ], stdout=subprocess.PIPE, text=True, start_new_session=True)
        assert leader.stdout is not None
        with leader.stdout:
            child = int(leader.stdout.readline())
        leader.wait(timeout=5)
        try:
            stop_owned_process(leader)
            for _ in range(50):
                try:
                    os.kill(child, 0)
                except ProcessLookupError:
                    break
                time.sleep(0.01)
            result = subprocess.run(["ps", "-o", "stat=", "-p", str(child)], check=False,
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, f"child remains present: {result.stdout}")
        finally:
            try:
                os.kill(child, signal.SIGKILL)
            except ProcessLookupError:
                pass


if __name__ == "__main__":
    unittest.main()
