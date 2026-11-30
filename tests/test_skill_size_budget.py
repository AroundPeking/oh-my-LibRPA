"""Every SKILL.md must fit inside the DSH tool-result pruning threshold.

DeepSeek Harness renders a loaded skill as one tool result. At every context compaction its
``dsh-compaction-tool-result-pruner`` replaces any tool result longer than 8,192 code points
with its first 4,096 and its last 1,024 characters, so a longer SKILL.md reloads after each
compaction with its protocol cut out. In session ``ec3ac40b`` four loads of a 19,547- to
27,143-character entry were each pruned to 5,159 characters.

The wrapper length below is the one ``@deepseek-ai/dsh-skill`` renders around the body.
"""

import os
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
THRESHOLD = 8192
# Room for a wrapper that grows a little between DSH versions.
SAFETY = 48
# Where DSH loads skills from; the longer of this and the logged base is used, so that a
# longer real path never makes the budget less strict.
HOME_BASE = str(pathlib.Path.home() / ".dsh" / "skills")
LOGGED_BASE = "/Users/ghj/.dsh/skills"
BASE = max(HOME_BASE, LOGGED_BASE, key=len)
RESOURCE_HINT = (
    "Resolve relative paths mentioned by this skill against the base directory before using "
    "them. Load referenced resources only as needed."
)


def wrapper_length(name: str, base: str = BASE) -> int:
    """Characters DSH adds around the body of the skill called ``name``."""
    lines = [
        f'<skill_content name="{name}">',
        "<skill_resources>",
        f"Base directory for this skill: {base}/{name}",
        RESOURCE_HINT,
        "</skill_resources>",
        "",
        "<skill_instructions>",
        "",
        "</skill_instructions>",
        "</skill_content>",
    ]
    # The newline in front of the empty body slot belongs to the body, not to the wrapper.
    return len("\n".join(lines)) - 1


def body_length(path: pathlib.Path) -> int:
    """Code points of SKILL.md after its frontmatter."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n.*?\n---\n", text, re.S)
    return len(text) - match.end() if match else len(text)


def rendered_sizes():
    """(skill name, body, wrapper, rendered) for every skill, largest rendered first."""
    rows = []
    for path in sorted(SKILLS.glob("*/SKILL.md")):
        name = path.parent.name
        body = body_length(path)
        rows.append((name, body, wrapper_length(name), body + wrapper_length(name)))
    rows.sort(key=lambda row: row[3], reverse=True)
    return rows


class SkillSizeBudgetTest(unittest.TestCase):
    def test_every_skill_survives_compaction_pruning(self):
        self.assertTrue(rendered_sizes(), "no skills found")
        over = [
            f"{name}: {rendered} rendered ({body} body + {wrapper} wrapper)"
            for name, body, wrapper, rendered in rendered_sizes()
            if rendered + SAFETY > THRESHOLD
        ]
        self.assertEqual(
            over,
            [],
            "These SKILL.md files lose their middle at every DSH compaction; move detail into "
            "references/:\n" + "\n".join(over),
        )

    def test_wrapper_formula_reproduces_a_logged_load(self):
        # Session ec3ac40b, 2026-11-27 17:52:17: oh-my-librpa, body of 7,775 code points after
        # the file's trailing newline was dropped, loaded as a tool result of 8,110 characters.
        if not os.path.isdir(LOGGED_BASE):
            self.skipTest("the logged sample comes from another machine")
        self.assertEqual(wrapper_length("oh-my-librpa", LOGGED_BASE), 8110 - 7775)
