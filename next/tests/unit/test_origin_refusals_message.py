"""The one message of the three refusals (plan widen/wave-4/
origin-refusals.md 7, ``ms``): the head of the codes table holds the
function, the codes table holds what is told, the start line, the
``<tested>`` mark, the =1 switch, and the remedy both units print."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

from vsdd.hooks import origin as ORIGIN
from vsdd.state import origin_refusal as RF

WORKTREE = Path(__file__).resolve().parents[3]
TABLE = WORKTREE / "rewrite" / "spec" / "tables" / "script-origin-codes.toml"

#: The states of the verdict, each with the keys of the shipped answer.
STATES = ORIGIN.STATES + ("unjudged",)

_HEX_RUN = re.compile(r"[0-9a-f]{16,}")
_FORBIDDEN = ("launch record", "saved copy", "manifest", "transcript", "subagents")


def a_verdict(state: str, **keys) -> dict:
    from tests.unit.caller_markers import verdict

    return verdict(state, **keys)


def every_origin():
    out = [a_verdict(state) for state in ORIGIN.STATES]
    out.append(None)
    out.append(a_verdict("not_shipped", keys=["scriptPath"]))
    out.append(a_verdict("not_shipped", keys=["name"], name="vsdd-factory:story"))
    out.append(a_verdict("not_shipped", keys=[]))
    return out


def test_rules():
    """The codes table's head, each of its failures, over every state,
    wording and ``unjudged``, with and without a workflow, store both ways;
    ``/clear`` is an allowed command."""
    for origin in every_origin():
        for workflow, subject in (("", ""), ("story", "S-9.01"), ("", "S-9.01")):
            for store in (False, True):
                message = RF.message(origin, workflow=workflow, subject=subject,
                                     store=store)
                code = RF.code_of(origin) if origin else RF.UNJUDGED
                # Part 1: the tag, then the told; part 2 the remedy; part 3;
                # part 4 the document. Nothing is missing.
                assert message.startswith(f"[origin/{code}] "), message
                assert "Do not copy or edit the plugin's script" in message
                assert message.endswith(f"More: docs/troubleshooting.md, under origin/{code}.")
                if store:
                    assert "Do not return this result again." in message
                else:
                    assert "Do not return this result again." not in message
                # A slash only in the code, the command and the document's
                # path; /clear is an allowed command.
                body = message[len(f"[origin/{code}] "):-len(
                    f"More: docs/troubleshooting.md, under origin/{code}.")]
                body = body.replace("/vsdd-factory:", "").replace("/clear", "")
                assert "/" not in body, body
                # No digest, no state name but the code's own, no name of a
                # thing the check read.
                assert _HEX_RUN.search(message) is None, message
                tail = message.split("] ", 1)[1]
                for state in ORIGIN.STATES:
                    if state != code:
                        assert f"{state}" not in tail or state == "story", (
                            message, state)
                for phrase in _FORBIDDEN:
                    assert phrase not in message, (message, phrase)
        for workflow, subject in (("", ""), ("story", "S-9.01")):
            both = RF.message(None, workflow=workflow, subject=subject)
            # Both remedies of ``unjudged`` stand in its message.
            assert "At a terminal or in the main session:" in both
            assert "In a step of a factory workflow: run the command alone" in both
    # Two states of one code, built for one workflow, say one thing; two
    # verdicts differing only in run, workflow or digest say one thing.
    for first, second in (("several_ties", "launch_conflict"),
                          ("several_ties", "sources_differ"),
                          ("launch_conflict", "no_saved_copy")):
        assert RF.message(a_verdict(first, keys=[]), workflow="story") == RF.message(
            a_verdict(second, keys=[]), workflow="story"
        )
    base = a_verdict("main_session")
    for key, value in (("run", "r-1"), ("workflow", "story"), ("digest", "d" * 64)):
        other = dict(base)
        other[key] = value
        assert RF.message(base, workflow="story") == RF.message(other, workflow="story")


def test_codes():
    """3.1's table and 5.1 by hand: no verdict, each state, ``no_saved_copy``
    with and without ``scriptPath``."""
    assert RF.code_of(None) == RF.UNJUDGED
    assert RF.code_of({}) == RF.UNJUDGED
    assert RF.code_of("a string") == RF.UNJUDGED
    assert RF.code_of({"no": "state"}) == RF.UNJUDGED
    for state, code in (("main_session", "main_session"),
                        ("platform_unrecognised", "platform_unrecognised"),
                        ("direct_dispatch", "direct_dispatch"),
                        ("session_cleared", "session_cleared"),
                        ("several_ties", "records_disagree"),
                        ("launch_conflict", "records_disagree"),
                        ("sources_differ", "records_disagree"),
                        ("no_saved_copy", "records_disagree"),
                        ("no_launch_record", "launch_not_seen"),
                        ("resumed_elsewhere", "resumed_elsewhere"),
                        ("no_reference", "no_reference"),
                        ("not_shipped", "not_shipped"),
                        ("unreadable", "unreadable")):
        origin = a_verdict(state)
        assert RF.code_of(origin) == code, state
        assert not RF.admits(origin)
        with pytest.raises(ValueError):
            RF.code_of({"state": "shipped"})
    assert RF.code_of(a_verdict("no_saved_copy", keys=["scriptPath"])) == "not_shipped"
    assert RF.code_of(a_verdict("no_saved_copy", keys=[])) == "records_disagree"
    assert RF.admits({"state": "shipped"})
    assert not RF.admits({"state": "Shipped"})
    assert not RF.admits({"state": "shipped_newer"})
    assert not RF.admits([])
    assert RF.code_of({"state": "a-state-of-a-newer-runner"}) == "unreadable"


def test_wording():
    """The four wordings: ``name`` beside ``scriptPath`` is ``file``; a name
    of another shape is ``inline``; ``changed`` and ``install`` follow the
    installed script."""
    assert RF.wording_of(a_verdict("not_shipped", keys=["scriptPath", "name"],
                                   name="vsdd-factory:story")) == "file"
    assert RF.wording_of(a_verdict("not_shipped", keys=["name"],
                                   name="vsdd-factory:story")) in ("changed", "install")
    assert RF.wording_of(a_verdict("not_shipped", keys=["name"],
                                   name="other:x")) == "inline"
    assert RF.wording_of(a_verdict("not_shipped", keys=[])) == "inline"
    seen = set()
    for origin in every_origin():
        if RF.code_of(origin) == "not_shipped" or "scriptPath" in (
                origin or {}).get("keys", []):
            seen.add(RF.wording_of(origin))
    assert {"file", "inline"}.issubset(seen)
    for wording, told in (
        ("file", "started from a script file"),
        ("changed", "The plugin changed after this session began"),
        ("install", "The installed workflow script is not the one"),
        ("inline", "started from a script written in the session"),
    ):
        assert told in RF.WORDINGS[wording][0]
    assert RF.do_of("not_shipped") == RF.do_of("not_shipped", wording="inline")
    origin = a_verdict("not_shipped", keys=["scriptPath"])
    assert RF.parts(origin)[1].startswith(RF.do_of("not_shipped", wording="file"))


def test_start_line():
    """Both forms; a workflow or subject with a space, an accent, a glob or
    seventy characters is never echoed."""
    line = RF.start_line("story", "S-9.01")
    assert line == (
        "Start it by its command: /vsdd-factory:story S-9.01, or call the "
        "Workflow tool with the name vsdd-factory:story and no script or "
        "scriptPath."
    ), line
    assert "or call the Workflow tool with the name vsdd-factory:story" in line
    # A workflow with no subject carries no stray blank (WR-origin-refusals-12).
    assert RF.start_line("plan", "") == (
        "Start it by its command: /vsdd-factory:plan, or call the Workflow "
        "tool with the name vsdd-factory:plan and no script or scriptPath."
    )
    assert RF.start_line("story", "").startswith("Start it by its command:")
    for bad in ("a b", "é", "a/b", "a*", "s" * 70):
        assert RF.start_line("story", bad) == RF.start_line("", "")
        assert bad not in RF.start_line("story", bad)
        assert RF.start_line(bad, "S-1") == RF.start_line("", "")
    assert RF.start_line("", "") == (
        "Start the factory workflow by its command: vsdd status gives the next one."
    )
    message = RF.message(a_verdict("main_session"), workflow="a b", subject="é")
    assert "a b" not in message.split("] ", 1)[1][:200]


def test_tested():
    """``(<tested>)`` filled from the doctor's constant, or dropped with its
    space while that is empty."""
    from vsdd.doctor import checks_origin

    message = RF.message(a_verdict("platform_unrecognised"))
    if checks_origin.TESTED_THROUGH:
        assert f"({checks_origin.TESTED_THROUGH})" in message
    else:
        assert "(<tested>)" not in message
        assert "tested through." in message
    record = RF.do_of("records_disagree")
    assert "(<tested>)" not in record if not checks_origin.TESTED_THROUGH else True


def test_switch_value():
    """The built text names ``=1``, and says nothing of a switch being set."""
    message = RF.message(a_verdict("platform_unrecognised"))
    assert "--no-session-persistence" in message
    assert "CLAUDE_CODE_SKIP_PROMPT_HISTORY=1" in message
    assert "is set" not in message


def test_parts():
    """The remedy a reader prints is what the message's second part begins
    with (RS P2, the tie ``F::remedy_is_ox`` reads too); the first part is
    exactly the tag and the code's ``told`` — nothing the verdict's other
    fields or the call's names add."""
    for origin in every_origin():
        code = RF.code_of(origin) if origin else RF.UNJUDGED
        why, instead = RF.parts(origin, workflow="story")
        assert why.startswith("[origin/")
        state = (origin or {}).get("state", "")
        wording = RF.wording_of(origin) if state == "not_shipped" else ""
        table = RF.WORDINGS if code == "not_shipped" else RF.CODES
        told_exact = RF._tested(table[wording or code][0])
        assert why == f"[origin/{code}] {told_exact}", (why, code)
        assert instead.startswith(RF.do_of(code, workflow="story", wording=wording))
        assert RF.message(origin, workflow="story") == f"{why} {instead}"
        lead = RF.lead(origin, workflow="story")
        assert lead.startswith(f"[origin/{code}] ")
        assert "Do not copy or edit the plugin's script" in lead
        assert lead.endswith(f"More: docs/troubleshooting.md, under origin/{code}.")


def _normal(text: str) -> str:
    return " ".join(text.split())


def test_table_tie():
    """The module's tables against the spec table, and ``STATE_CODES``
    against ``OR.STATES``."""
    rows = tomllib.loads(TABLE.read_text(encoding="utf-8"))
    codes = rows["code"]
    assert set(RF.ALL_CODES) == set(codes), RF.ALL_CODES
    for name, row in codes.items():
        if name == "not_shipped":
            continue
        assert name in RF.CODES
        assert _normal(RF.CODES[name][0]) == _normal(row["told"]), name
        assert _normal(RF.CODES[name][1]) == _normal(row["do"]), name
    for wording, row in (
        ("file", "This run was started from a script file"),
        ("changed", "The plugin changed after this session began"),
        ("install", "The installed workflow script is not the one"),
        ("inline", "This run was started from a script written in the session"),
    ):
        assert _normal(RF.WORDINGS[wording][0]) in _normal(codes["not_shipped"]["told"])
        assert wording in _normal(codes["not_shipped"]["do"]) or wording == "install"
    states = rows["state"]
    for state, row in states.items():
        assert RF.STATE_CODES[state] == row["code"], state
    assert tuple(RF.STATE_CODES) == ORIGIN.STATES


def test_fits():
    """RS P4's bound: in the survey's ``error`` the tag stands before the
    remedy and the remedy ends by ``LEAD_CHARS``, over every state and
    wording, each manifest workflow and none, a 64-character subject — with
    a marker and without one, the no-marker error naming ``hooks_alive``
    before the row (RS P4's second prefix)."""
    from vsdd.hooks import workflow_manifest as WM
    from vsdd.hooks.caller import PLUGIN_ROOT
    from vsdd.state import preconditions

    subject = "s" * 64
    try:
        workflows = tuple(WM.read(PLUGIN_ROOT).scripts) + ("",)
    except Exception:
        workflows = ("",)
    for origin in every_origin():
        for workflow in workflows:
            code = RF.code_of(origin) if origin else RF.UNJUDGED
            wording = RF.wording_of(origin) if (origin or {}).get("state") \
                == "not_shipped" else ""
            do = RF.do_of(code, workflow=workflow, subject=subject, wording=wording)
            heads = (
                "shipped_script: ",
                # The no-marker answer: the unmet hooks_alive row stands
                # before the shipped_script row (RS P4).
                f"hooks_alive: {preconditions.HOOKS_ALIVE_UNMET}; shipped_script: ",
            )
            for head in heads:
                error = head + RF.lead(origin, workflow=workflow, subject=subject)
                tag_end = error.index("] ")
                do_start = error.index(do)
                do_end = do_start + len(do)
                assert tag_end < do_start, error[:100]
                assert do_end <= RF.LEAD_CHARS, (code, workflow, head, do_end)
                # The row's own detail stays the whole message, four parts.
                assert RF.message(origin, workflow=workflow, subject=subject).startswith(
                    f"[origin/{code}] "
                )
    assert RF.LEAD_CHARS == 560
