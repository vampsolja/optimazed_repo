"""Generated skills carry metadata required for OpenCode V2 discovery."""

import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sdlc.core.agents_scaffold import scaffold


class ScaffoldSkillMetadataTests(unittest.TestCase):
    def test_generated_skills_have_discoverable_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            scaffold(target)
            for skill_id in ("gate-checking", "evidence-recording"):
                with self.subTest(skill_id=skill_id):
                    content = (target / "skills" / skill_id / "SKILL.md").read_text(encoding="utf-8")
                    match = re.match(r"\A---\n(.*?)\n---\n", content, re.DOTALL)
                    self.assertIsNotNone(match, "Skill must start with YAML frontmatter")
                    if match is None:
                        continue
                    metadata = match.group(1)
                    self.assertRegex(metadata, rf"(?m)^name: {re.escape(skill_id)}$")
                    self.assertRegex(metadata, r"(?m)^description: \S.+$")
