"""Every .cursor/commands/*.md must point to canonical .jobcraft/ specs."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CURSOR_CMD = REPO / ".cursor" / "commands"
JOBCRAFT_CMD = REPO / ".jobcraft" / "commands"
JOBCRAFT_SKILLS = REPO / ".jobcraft" / "skills"

POINTER = re.compile(
    r"\.jobcraft/(commands|skills)/[a-z0-9_-]+(?:/SKILL\.md|\.md)",
    re.IGNORECASE,
)


class WorkflowPointerIntegrity(unittest.TestCase):
    def test_cursor_commands_exist(self):
        files = sorted(CURSOR_CMD.glob("*.md"))
        self.assertGreater(len(files), 0, "no cursor commands found")

    def test_each_cursor_command_has_canonical_pointer(self):
        for path in sorted(CURSOR_CMD.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            with self.subTest(command=path.name):
                self.assertRegex(text, POINTER, f"{path.name} missing .jobcraft pointer")

    def test_jobcraft_command_has_matching_cursor_pointer(self):
        for path in sorted(JOBCRAFT_CMD.glob("*.md")):
            name = path.name
            cursor_path = CURSOR_CMD / name
            with self.subTest(command=name):
                self.assertTrue(cursor_path.is_file(), f"missing .cursor/commands/{name}")

    def test_upskill_points_to_skill_not_missing_command(self):
        upskill = CURSOR_CMD / "upskill.md"
        text = upskill.read_text(encoding="utf-8")
        self.assertIn(".jobcraft/skills/upskill/SKILL.md", text)
        self.assertTrue((JOBCRAFT_SKILLS / "upskill" / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
