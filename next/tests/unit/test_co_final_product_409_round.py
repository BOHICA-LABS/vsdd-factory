"""The round's own cases for ORCH-1581 (co-final-product-409): the
caller-and-wall question the step-results rule asks — its fixed sentence —
agrees with the read walls' own refusal, spelling by spelling, caller by
caller, both rules fired through the real hook runner."""

from __future__ import annotations

import pytest

from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from tests.hooks.test_step_results import (
    ROW as STEP_ROW,
    WALL_SENTENCE,
    _wall_finding,
    a_result,
    wall_project,
)
from tests.hooks.origin_steps import SHIPPED_ROW
from vsdd.hooks import registry

READ_WALLS = next(entry for entry in registry.RULES if entry.id == "read-walls")

#: the grid of spellings of one path inside the wall: the path as the finding
#: spells it, a ``./`` prefix, a doubled separator, a dot segment, a ``..``
#: that stays inside the wall, and a linked folder's name. The first flag is
#: where the read walls refuse a Read of the spelling for the class holdout,
#: for the implementer. The second is whether the step side cites the
#: spelling itself (``True``: the outward link, which stands and resolves
#: outside the wall, and the vanished spelling, which does not stand) or the
#: derived non-standing spelling beside it.
WALL_GRID = (
    (".factory/holdout/scenarios/s.md", True, False),
    ("./.factory/holdout/scenarios/s.md", True, False),
    (".factory//holdout/scenarios/s.md", True, False),
    (".factory/./holdout/scenarios/s.md", True, False),
    (".factory/holdout/../holdout/scenarios/s.md", True, False),
    (".factory/wl/scenarios/s.md", True, False),
    # C1-2, the outward link: the citation's spelling is inside the wall and
    # the file it names is a link whose destination is not; the walls refuse
    # the spelling (the literal's class), so the rule answers the sentence in
    # the link's every world and never grounds it through the destination
    (".factory/holdout/scenarios/out.md", True, True),
    (".factory/holdout/scenarios/vanished.md", True, True),
    # ORCH-2148: the wall's own folder, cited by itself. The read walls
    # judge a Read of it by their judged form — a file directly in it — so
    # the Read is refused for the holdout class, and the rule asks the same
    # judged form and answers the sentence
    (".factory/holdout", True, True),
    # a file named holdout under the tree, outside the wall: no class of it
    # is the holdout, the Read passes and the rule grounds as on the base
    ("holdout/notes.md", False, False),
)

VANISHED_SPELLING = ".factory/holdout/scenarios/vanished.md"

_AGENTS = ("vsdd-factory:implementer", "vsdd-factory:scenario-reviewer")


def wall_grid_project(tmp_path):
    """The wall project with one holdout scenario standing, the link beside
    the wall that the sixth spelling reads through, an outward link inside
    the wall (its destination a source file of the project root), the
    vanished spelling's neighbour, and a file named holdout under the root."""
    p = wall_project(tmp_path)
    link = p.root / ".factory" / "wl"
    link.symlink_to(p.root / ".factory" / "holdout")
    source = p.root / "src"
    source.mkdir(exist_ok=True)
    (source / "main.rs").write_text("pub fn one() {}\n", encoding="utf-8")
    (p.root / ".factory" / "holdout" / "scenarios" / "out.md").symlink_to(
        p.root / "src" / "main.rs"
    )
    named = p.root / "holdout"
    named.mkdir(exist_ok=True)
    (named / "notes.md").write_text("a file named holdout outside the wall\n", encoding="utf-8")
    return p


def _ungrounded_spelling(spelling):
    """The same spelling naming a file that never stands: the step side of a
    cell cites the wall through it and is refused without a store — the rule
    answers before anything of the file is read, whatever stands there."""
    return spelling.rsplit("/", 1)[0] + "/gone.md"


def _fire_read_walls(p, spelling, agent_type):
    """One Read of the spelled file, through the real read-walls rule."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Read",
        "session_id": "sess-round-grid",
        "agent_type": agent_type,
        "agent_id": "agent-7",
        "cwd": str(p.root),
        "tool_input": {"file_path": str(p.root / spelling)},
    }
    code, _out, err = run_hook(payload, "gate", entries=(READ_WALLS,), env=base_env(p.root))
    return code, err


def _fire_step(p, citation, attempt, agent_type):
    """One StructuredOutput step result citing ``citation``, through the
    real step-results rule."""
    result = a_result(p, data={"findings": [_wall_finding(citation)]})
    result["step"]["attempt"] = attempt
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "StructuredOutput",
        "session_id": "sess-round-grid-step",
        "agent_type": agent_type,
        "agent_id": "agent-7",
        "cwd": str(p.root),
        "tool_input": result,
    }
    code, _out, err = run_hook(
        payload, "gate", entries=(SHIPPED_ROW, STEP_ROW), env=base_env(p.root)
    )
    return code, err


@pytest.mark.parametrize(
    "cell",
    [(spelling, walled, cited, offset) for offset, (spelling, walled, cited) in enumerate(WALL_GRID)],
    ids=[spelling for spelling, _w, _c in WALL_GRID],
)
def test_the_rules_answer_agrees_with_the_walls_refusal(tmp_path, cell):
    """ORCH-1581's measure: the rule answers the fixed sentence exactly where
    a Read of the same file by the same caller is refused by the read walls
    for the class holdout — never where a Read passes, and never for a caller
    the walls let read the holdout, which is grounded as before. Each cell
    answers under a step attempt of its own, so no once-per-step marker
    stands between the cells."""
    spelling, walled, cited, offset = cell
    p = wall_grid_project(tmp_path)
    if spelling == VANISHED_SPELLING:
        assert not (p.root / spelling).exists()
    elif spelling == ".factory/holdout":
        assert (p.root / spelling).resolve().is_dir()
    else:
        assert (p.root / spelling).resolve().is_file()
    citation = spelling if cited else _ungrounded_spelling(spelling)
    for place, agent in enumerate(_AGENTS):
        step_code, step_err = _fire_step(p, citation, offset * 10 + place + 1, agent)
        said_the_sentence = WALL_SENTENCE in step_err
        read_code, read_err = _fire_read_walls(p, spelling, agent)
        refused = read_code == 10
        if spelling != ".factory/holdout/scenarios/out.md":
            # co-final-product-409-C2-3: the strict oracle restored for every
            # cell but the outward link's — pass 1's `refused == expected`
            # (a Read is refused exactly for the caller the walls keep from
            # the holdout), which this pass had loosened to the bare
            # `not holdout_refused` on every cell; the outward link's cell
            # alone keeps the looser holdout-class oracle, its reviewer
            # refused for the destination's own class
            assert refused == (walled and agent == "vsdd-factory:implementer"), read_err
        # the refusal's own words name the class: the sentence tracks a Read
        # refused for the class holdout, wherever the walls refuse it — and
        # never a refusal of the same spelling for another class of it (the
        # outward link's destination, a source file the reviewer may not
        # read, whose denial leaves the caller's grounding as it was)
        holdout_refused = "is in the holdout class" in read_err
        if walled and agent == "vsdd-factory:implementer":
            # a builder the walls keep from the holdout: the spelling is
            # refused for the class holdout, whatever stands there
            assert holdout_refused, read_err
        else:
            # no caller is answered about the wall who is not refused it for
            # the class holdout: the reviewer's outward-link refusal names
            # the destination's own class, and leaves the grounding as it was
            assert not holdout_refused, read_err
        assert said_the_sentence == holdout_refused, step_err
        if refused:
            assert "class_denied" in read_err, read_err
        if holdout_refused:
            assert "holdout" in read_err, read_err
        else:
            assert "file not found" in step_err, step_err
