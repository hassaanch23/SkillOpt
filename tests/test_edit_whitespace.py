"""Regression: edits keep the indentation and line breaks of the skill.

The content of an edit was stripped but its target was not, so a replaced or
inserted nested bullet moved to the top level, and replacing a line including
its newline joined the new line with the following one.
"""
from __future__ import annotations

import pytest

from skillopt.optimizer.skill import (
    SLOW_UPDATE_END,
    SLOW_UPDATE_START,
    apply_edit,
    apply_patch_with_report,
)

SKILL = "# Skill\n\n- Search first\n  - Use short queries\n  - Read two pages\n- Answer briefly\n"


@pytest.mark.parametrize(
    ("target", "content", "expected"),
    [
        # Indentation of the first line
        ("  - Use short queries", "  - Use names", SKILL.replace("Use short queries", "Use names")),
        (
            "  - Use short queries",
            "  - Use names\n  - Use dates",
            SKILL.replace("  - Use short queries", "  - Use names\n  - Use dates"),
        ),
        # The indentation is already in the skill if the target does not quote it
        ("- Use short queries", "  - Use names", SKILL.replace("Use short queries", "Use names")),
        (
            "- Use short queries\n  - Read two pages",
            "  - Use names\n  - Read one page",
            SKILL.replace("Use short queries", "Use names").replace("two pages", "one page"),
        ),
        ("first", " twice", SKILL.replace("first", "twice")),
        # Line breaks around the target, whether or not the content repeats them
        ("- Search first\n", "- Search twice\n", SKILL.replace("first", "twice")),
        ("- Search first\n", "- Search twice", SKILL.replace("first", "twice")),
        ("\n  - Use short queries\n", "  \n\n  - Use names\n", SKILL.replace("Use short queries", "Use names")),
        ("# Skill\n\n", "# QA skill\n", SKILL.replace("# Skill", "# QA skill")),
        # Part of a line
        (" first\n", " twice\n", SKILL.replace("first", "twice")),
        ("- Search ", "- Read ", SKILL.replace("Search", "Read")),
        # Blank lines are only added if the target has them
        ("- Search first", "  \n\n- Search twice\n\n", SKILL.replace("first", "twice")),
        # Empty content removes the whole target
        ("  - Use short queries\n", "", SKILL.replace("  - Use short queries\n", "")),
    ],
)
def test_replace(target: str, content: str, expected: str) -> None:
    assert apply_edit(SKILL, {"op": "replace", "target": target, "content": content}) == expected


def test_replace_keeps_crlf() -> None:
    skill = SKILL.replace("\n", "\r\n")
    edit = {"op": "replace", "target": "\r\n- Search first\r\n", "content": "- Search twice"}
    assert apply_edit(skill, edit) == skill.replace("first", "twice")


def test_insert_after_keeps_indentation() -> None:
    edit = {"op": "insert_after", "target": "  - Read two pages", "content": "\n  - Compare them\n"}
    assert apply_edit(SKILL, edit) == SKILL.replace(
        "  - Read two pages\n", "  - Read two pages\n\n  - Compare them\n"
    )


@pytest.mark.parametrize(
    ("op", "target"), [("append", ""), ("insert_after", ""), ("insert_after", "missing")]
)
@pytest.mark.parametrize("protected", ["", f"\n{SLOW_UPDATE_START}\nKeep.\n{SLOW_UPDATE_END}\n"])
def test_appended_content_starts_at_the_margin(op: str, target: str, protected: str) -> None:
    edit = {"op": op, "target": target, "content": "    ## Sources\nCite them.\n"}
    new, [report] = apply_patch_with_report(SKILL + protected, {"edits": [edit]})
    assert report["content_preview"] == "## Sources\nCite them."
    assert new == SKILL + "\n## Sources\nCite them.\n" + protected
