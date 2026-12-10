"""The round of co-final-product-445, the close-out's last round: the
boundary of ORCH-2204's cure. The cure re-reads a relative text a carrier
moves, and nothing beyond it: the readable absolute twins — a link whose
text is absolute, carried by a `mv` or by a `cp` that keeps links — keep
the answers the base gave them, caller by caller (the sealed look's point
(L7) took both callers), played through the real hook entry in the
create-only world of the r2 report."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit import story_ready
from vsdd.hooks import registry
from vsdd.hooks.writes import _Carried, _carried_target, _carried_text

ROW = next(entry for entry in registry.RULES if entry.id == "write-scopes")

CALLERS = {"main": None, "devops": "vsdd-factory:devops",
           "test-writer": "vsdd-factory:test-writer"}


def _co_world(tmp_path: Path) -> dict:
    """The create-only world of the r2 report, the landed form of
    test_co_final_product_425_round.py: a chore story of the method
    toolchain, ``tally/units.py`` in the base and the worktree, and two
    standing links in the worktree's ``tools/``."""
    def product(root: Path) -> None:
        (root / "tally").mkdir(parents=True, exist_ok=True)
        (root / "tally" / "units.py").write_text("UNITS = 1\n", encoding="utf-8")
        (root / "tests").mkdir(exist_ok=True)
        (root / "tests" / "test_units.py").write_text(
            "def test_units():\n    assert True\n", encoding="utf-8")

    root = story_ready.make_project(tmp_path / "co", product=product)
    rule_projects.set_kind(root, "S-9.01", "chore")
    rule_projects.set_keys(root, "paths", source=["tally/**", "*.py"],
                           tests=["tests/**", "tools/**"],
                           harness=["fuzz/**"])
    rule_projects.survey(root, "S-9.01")
    rule_projects.set_front(root, "S-9.01", "impl_method", "toolchain")
    wt = root / ".worktrees" / "S-9.01"
    (wt / "tools").mkdir(exist_ok=True)
    os.symlink("../tally/units.py", wt / "tools" / "sl1.py")
    os.symlink("../tally", wt / "tools" / "sld")
    return {"root": str(root), "wt": str(wt)}


@pytest.fixture(scope="module")
def co(tmp_path_factory) -> dict:
    return _co_world(tmp_path_factory.mktemp("co-final-product-445"))


def _ask(co: dict, caller: str, command: str, entries) -> tuple[int, str]:
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = co["wt"]
    if CALLERS[caller]:
        payload["agent_type"] = CALLERS[caller]
        payload["agent_id"] = "round-445"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    payload["tool_input"] = {"command": command}
    code, _out, err = helpers.run_hook(payload, "gate", entries=entries,
                                       env=base_env(Path(co["root"])))
    return code, err


def test_the_readable_absolute_twins_keep_their_callers_answers(co):
    """A link the command made with a readable absolute source, carried by
    a `mv` or by a link-keeping `cp`: the write behind the carried name is
    refused create-only for devops, and the test writer, whose row a full
    grant covers, keeps the answer the base gives — the cure re-reads a
    relative text and nothing beyond it (ORCH-2204's boundary)."""
    commands = (
        "ln -s {wt}/tally/units.py /tmp/l6 && "
        "mv /tmp/l6 tools/m6.py && echo x > tools/m6.py",
        "ln -s {wt}/tally/units.py /tmp/l6 && "
        "cp -LP /tmp/l6 tools/m6.py && echo x > tools/m6.py",
    )
    for spelling in commands:
        command = spelling.format(wt=co["wt"])
        for entries in ((ROW,), None):
            code, err = _ask(co, "devops", command, entries)
            assert code == 10, (spelling, entries, err)
            assert "write-scopes/create_only" in err, (spelling, entries, err)
    for spelling in commands:
        command = spelling.format(wt=co["wt"])
        for entries in ((ROW,), None):
            code, err = _ask(co, "test-writer", command, entries)
            assert code == 0, (spelling, entries, err)


def test_the_kept_cells_for_main_are_judged_where_the_link_lands(co):
    """The kept cells P6 of the page set and G3R of co-final-product-425's
    own set for the main caller: the base refused both with
    `write-scopes/outside_project` because it judged the carried text where
    the link was made; the cure reads the text again from the place the
    link lands — wt/tally/units.py and wt/x, inside the project, where the
    main row's full grant answers pass. The ruling on the cure's shape the
    orchestrating session laid (2026-12-10, the thirty-second sweep's
    wording) takes this movement as the cure's own meaning (ORCH-2204):
    base P6/G3R main [10, outside_project] -> mark [0, ''], measured
    through this real hook entry on 2026-12-10."""
    commands = (
        "ln -s ../tally/units.py /tmp/l6 && "
        "mv /tmp/l6 tools/m6.py && echo x > tools/m6.py",
        "ln -s ../x /tmp/l6 && "
        "mv /tmp/l6 tools/m6.py && echo x > tools/m6.py",
    )
    for spelling in commands:
        for entries in ((ROW,), None):
            code, err = _ask(co, "main", spelling, entries)
            assert code == 0, (spelling, entries, err)


def test_a_carried_target_the_overlay_rewrites_keeps_its_raw():
    """The wrap of the carry (co-final-product-445-C1-2, part 1): a source
    that is a landing of the command's own links whose target the overlay
    rewrites — the carried target keeps the relative word, which the next
    hop reads again from the place it lands."""
    made = _Carried("/p/deep/target")
    made.raw = "../deep/target"
    links = (("/p/deep", "/p/other/place"), ("/p/x6", made))
    answer = _carried_target("/p/x6", ("",), links)
    assert answer == "/p/other/place/target", answer
    assert answer.raw == "../deep/target", answer.raw


def test_a_carried_text_under_a_made_landing_resolves_through_the_overlay():
    """The overlay's resolution in the carry (co-final-product-445-C1-2,
    part 2): the relative word is joined at the landing's directory and the
    re-read target resolved through the overlay — a target that lies
    beneath another landing of the links follows that landing's target."""
    answer = _carried_text("/p/tools/m6.py", "../deep/target",
                           (("/p/deep", "/p/other/place"),))
    assert answer == "/p/other/place/target", answer


def test_a_carried_text_carries_its_word_for_the_next_hop():
    """The carry for the next hop (co-final-product-445-C1-2, part 3): the
    resolution is carried with the relative word it was read from, so a
    second carrier reads it again from the place its link lands."""
    answer = _carried_text("/p/tools/m6.py", "../deep/target", ())
    assert answer == "/p/deep/target", answer
    assert answer.raw == "../deep/target", answer.raw
