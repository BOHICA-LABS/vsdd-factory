"""The cross test of ``skills-authoring`` (provider, K2) and ``skills-tools``
(consumer, K3b): the promise is row 11 of
``rewrite/plans/widen/wave-3/ORDER.md`` section 6.1.

The ``retro`` skill's reply tells the person to adopt each proposal with
``/vsdd-factory:author conventions <line>`` or ``/vsdd-factory:author
review-rules <line>``. That is sound only while the type table of
``skills/author/SKILL.md`` holds the rows ``conventions`` and
``review-rules``, dispatched to the ``architect`` agent with the
``conventions`` method. A type renamed there would strand the reply's
command.

The table is parsed by its header cells ``Type``, ``Agent`` and ``Method``,
each Type cell split into its backticked spans (the provider's planned row
puts both types in one cell), so the agent and the method of the row are
held exactly, not as substrings. The three breaks are each demonstrated on a
table of the provider's shape: a type renamed, the method ``decision-record``,
the agent ``product-owner``.

The two units are built in parallel worktrees; the file first runs when both
are on a stack, so a tree without the author skill skips with the unit and
the promise named.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
AUTHOR = PLUGIN / "skills" / "author" / "SKILL.md"

PROMISE = "ORDER.md 6.1 row 11: the type table of skills/author/SKILL.md holds the rows conventions and review-rules, agent architect, method conventions"

#: The provider's planned row (skills-authoring.md 3.4): both types in one
#: Type cell, the architect agent, the conventions method.
PLANNED_ROW = "| `conventions`, `review-rules` | `architect` | `conventions` |"

TABLE_HEADER = "| Type | Agent | Method |\n|---|---|---|\n"


def _type_table(text: str) -> dict[str, tuple[tuple[str, ...], tuple[str, ...]]] | None:
    """The file's type table read by its header cells ``Type``, ``Agent``,
    ``Method``: per type span of a Type cell, the backticked spans of that
    row's Agent and Method cells, in order. ``None`` when no header."""
    lines = text.split("\n")
    start = None
    for index, line in enumerate(lines):
        if not line.lstrip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if [cell.lower() for cell in cells[:3]] == ["type", "agent", "method"]:
            start = index
            break
    if start is None:
        return None
    table: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {}
    for line in lines[start + 1:]:
        if not line.lstrip().startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        agents = tuple(re.findall(r"`([^`]+)`", cells[1])) if len(cells) > 1 else ()
        methods = tuple(re.findall(r"`([^`]+)`", cells[2])) if len(cells) > 2 else ()
        for type_ in re.findall(r"`([^`]+)`", cells[0]):
            table[type_] = (agents, methods)
    return table


def test_planned_row_shape_parses():
    """The parser reads the provider's planned row: one Type cell holding
    two types, the one agent, the one method."""
    table = _type_table(TABLE_HEADER + PLANNED_ROW + "\n")
    assert table is not None
    assert set(table) == {"conventions", "review-rules"}
    assert table["conventions"] == (("architect",), ("conventions",))
    assert table["review-rules"] == (("architect",), ("conventions",))


def test_break_renamed_type():
    """The break: a type renamed means no row for the reply's command."""
    table = _type_table(TABLE_HEADER + PLANNED_ROW.replace("review-rules", "review-rule") + "\n")
    assert table is not None
    assert "review-rules" not in table


def test_break_other_method():
    """The break: the row's method ``decision-record`` fails the exact
    method match, which a substring of the row does not."""
    table = _type_table(TABLE_HEADER + "| `conventions` | `architect` | `decision-record` |\n")
    assert table is not None
    assert table["conventions"][1][:1] != ("conventions",)


def test_break_other_agent():
    """The break: the row's agent ``product-owner`` fails the exact agent
    match."""
    table = _type_table(TABLE_HEADER + "| `conventions` | `product-owner` | `conventions` |\n")
    assert table is not None
    assert table["conventions"][0] != ("architect",)


def test_author_types():
    """The type table of the author skill holds the two rows the retro
    skill's reply commands, with the architect agent and its method."""
    if not AUTHOR.is_file():
        pytest.skip(f"skills-authoring (K2) is not built on this tree; the promise is {PROMISE}")
    table = _type_table(AUTHOR.read_text(encoding="utf-8"))
    assert table is not None, f"skills/author/SKILL.md: no Type/Agent/Method table ({PROMISE})"
    for type_ in ("conventions", "review-rules"):
        assert type_ in table, f"skills/author/SKILL.md: no type-table row for {type_!r} ({PROMISE})"
        agents, methods = table[type_]
        assert agents == ("architect",), (
            f"skills/author/SKILL.md: the {type_!r} row's agents {agents} are not exactly "
            f"('architect',) ({PROMISE})"
        )
        assert methods[:1] == ("conventions",), (
            f"skills/author/SKILL.md: the {type_!r} row's first method is not conventions: "
            f"{methods} ({PROMISE})"
        )
