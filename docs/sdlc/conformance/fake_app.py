"""Fixture application for the command-adapter conformance case."""

import json
import subprocess
import sys
from pathlib import Path


def main():
    assignment = json.load(sys.stdin)
    if assignment.get("role") != "planner":
        raise ValueError("unexpected assignment role")
    task = Path("work/app/conformance")
    subprocess.run([sys.executable, "-m", "sdlc", "init", "conformance", "--title", "Conformance",
                    "--owner", "owner", "--risk", "low", "--output", str(task)],
                   stdout=subprocess.DEVNULL, check=True)
    subprocess.run([sys.executable, "-m", "sdlc", "evidence", "test", "--label", "smoke", "--revision", "rev",
                    str(task), "--", sys.executable, "-c", "assert 2 + 2 == 4"],
                   stdout=subprocess.DEVNULL, check=True)
    result = subprocess.run([sys.executable, "-m", "sdlc", "check", str(task), "--json"],
                            stdout=subprocess.DEVNULL, check=False)
    if result.returncode != 1:
        raise ValueError("unexpected gate check result")
    print("planner")


if __name__ == "__main__":
    main()
