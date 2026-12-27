"""Exercise the learning workflow offline with a synthetic source."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path


def call(*args: str, expected: int = 0) -> dict:
    result = subprocess.run([sys.executable, "-m", "sdlc", *args], capture_output=True, text=True, check=False)
    if result.returncode != expected:
        raise RuntimeError(f"sdlc {args[0]} exited {result.returncode}; expected {expected}: {result.stderr}")
    return json.loads(result.stdout)


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        task = root / "work" / "example"
        call("init", "example", "--title", "Synthetic learning", "--owner", "fixture", "--output", str(task),
             "--json")
        call("technology", "init", str(task), "synthetic-retrieval")
        source = task / "source.txt"
        source.write_text("synthetic source version one\n", encoding="utf-8")
        digest = call("technology", "fingerprint", str(source))["sha256"]
        path = task / "technology-research.json"
        research = json.loads(path.read_text(encoding="utf-8"))
        research.update({
            "question": "Can a changed local snapshot trigger review?",
            "scope": "synthetic offline fixture",
            "alternative": "inspect the snapshot manually",
            "baseline": "the original synthetic snapshot",
            "experiment": "change the local snapshot and search the linked proposal",
            "result": "the search reports review-needed after the change",
            "evidence": "re-run examples/learning-cycle/demo.py",
            "risks": "a fingerprint does not confirm source authority",
            "limitations": "one synthetic run; no model or external source",
            "rollback": "discard the temporary task",
            "owner": "fixture only; human review pending",
            "source": {"label": "synthetic local fixture", "status": "ok", "checked_on": date.today().isoformat(),
                       "version": "fixture-1", "platform": "local", "snapshot": "source.txt",
                       "snapshot_sha256": digest},
        })
        path.write_text(json.dumps(research, indent=2) + "\n", encoding="utf-8")
        call("technology", "check", str(task))
        proposal = call("technology", "propose", str(task))
        before = call("learning-search", str(root / "work"), "synthetic-retrieval", "--verify")["matches"][0]
        source.write_text("synthetic source version two\n", encoding="utf-8")
        after = call("learning-search", str(root / "work"), "synthetic-retrieval", "--verify")["matches"][0]
        invalidated = call("technology", "check", str(task), expected=1)
        status = call("status", str(task), "--json", expected=3)
        if (proposal["status"] != "proposed" or before["provenance"] != "consistent" or
                after["provenance"] != "review-needed" or invalidated["ready_for_review"] or
                not status["open_gates"]):
            raise RuntimeError("learning workflow did not preserve its review boundaries")
        print(json.dumps({"proposal": proposal["status"], "before": before["provenance"],
                          "after_source_change": after["provenance"],
                          "open_gates": status["open_gates"], "human_review": "pending"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
