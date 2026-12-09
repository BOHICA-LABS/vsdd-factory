"""The readers of a contract descoped with its story (ORCH-726; row 75's
answer, term (ii)): ``vsdd coverage`` lists a descoped story apart in each
contract's row under ``descoped`` and the contract under the view's top key
``descoped`` when no other story's criterion reaches it, and its line reads
``descoped with its story``; the release gate's traceability check names the
contract and never fails for it; the release decision's packet carries a
row a person reads.

Fifteen worlds: n01 to n06 hold no descoped story — there every answer is
the base's (the strict bound of a gate's readers, new keys only where they
have something to say); d01 to d09 hold one. World d01 goes the real route:
``vsdd decide blocked.<story> descope`` at the person's terminal shape and
the next ``vsdd survey wave``, on a fixture whose specification is approved
after its contract file is written — the file the registry commits (id and
place agree, every heading stands), so the wave survey's flush takes it.
The mark the real route writes is the one
:func:`vsdd.state.surveys.units.descope` writes; the other worlds write it
into the closure as the landed tests do.
"""

from __future__ import annotations

import io
import json
import os
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.design import design_path
from tests.unit import release_project as rp
from tests.unit import story_progress, story_ready
from tests.unit import survey_build_project as sbp
from tests.unit.survey_plan_project import approve_spec

STORY = story_progress.STORY          # S-9.01: lists BC-1.00.001, cites it in AC-1
OTHER = "S-9.02"
THIRD = "S-9.03"
CYCLE = sbp.CYCLE
OTHER_CYCLE = "c-2"
C1 = "BC-1.00.001"
C2 = "BC-1.00.002"
WAVE = "W-01"

PATH_C1 = ".factory/specs/product/contracts/1.01/BC-1.00.001.md"


def _line(status: str) -> str:
    """The base text line of the contract at that status."""
    return f"{C1}  {status}  {PATH_C1}"


DESCOPED_TEXT = "  descoped with its story "
HEADING = "### Contracts no story of the cycle delivered"
EMPTY_ASSESSMENT = "the assessment step returned no assessment"


def _env(root):
    return {"HOME": str(Path(root).parent), "VSDD_CALLER": story_ready.write_caller(root)}


def _call(root, *args, as_json=True):
    code, out, err = story_ready.run_vsdd(root, *args, *(["--json"] if as_json else []),
                                          environ=_env(root))
    if not as_json:
        return code, out, err
    return code, json.loads(out) if out.strip() else {}, err


def _edit(root, story, old, new):
    path = next((root / ".factory" / "stories").glob(f"*/{story}.md"))
    text = path.read_text(encoding="utf-8")
    assert old in text, (story, old)
    path.write_text(text.replace(old, new), encoding="utf-8")


def _story(root, story, *, lists=(C1,), cites=(C1,), delivered=False):
    """A second or third story of the cycle; the sample story is edited in
    place by its own calls."""
    if story != STORY:
        from tests.unit.story_ready import _story_file

        _story_file(root, story, cycle=CYCLE)
        sbp.admit(root, CYCLE, story)
    listed = ", ".join(lists)
    _edit(root, story, f"contracts: [{C1}]", f"contracts: [{listed}]")
    _edit(root, story, f"### AC-1 ({C1})", "### AC-1" + (f" ({cites[0]})" if cites else ""))
    for number, one in enumerate(cites[1:], start=2):  # one criterion a contract
        path = next((root / ".factory" / "stories").glob(f"*/{story}.md"))
        path.write_text(path.read_text(encoding="utf-8").rstrip("\n")
                        + f"\n\n### AC-{number} ({one})\n\nThe sample behaves as the second contract says.\n",
                        encoding="utf-8")
    if delivered:
        sbp.deliver(root, CYCLE, story, merged_sha=sbp.head_of(root))


def _descoped(root, story, cycle=CYCLE):
    """The mark the survey's descope writes (state/surveys/units.py), into
    the story closure of ``cycle`` — the landed tests' way."""
    from vsdd.state.cycles import closure_update

    closure_update(root, cycle, "story", story,
                   lambda record: record.update({"descoped": f"blocked.{story}@{cycle}",
                                                 "state": "closed",
                                                 "closed": "2026-12-05T22:00:00Z"}))


def _valid_contract(root, ident=C1):
    """A contract file the registry commits: the id's own directory, every
    heading the corpus asks for. ``release_project.write_contract`` plants
    the file at a place the registry refuses, which stops the wave survey's
    flush; the real route needs one it commits."""
    rel = f".factory/specs/product/contracts/1.00/{ident}.md"
    body = (
        f"---\nid: {ident}\ntitle: The contract\nstatus: draft\n"
        "subsystem: SS-01\ncapability: CAP-001\norigin: new\n---\n\n"
        "## Behavior\n\nThe behaviour is specified.\n\n"
        "## Preconditions\n\nOne is present.\n\n"
        "## Postconditions\n\nFresh.\n\n"
        "## Invariants\n\nAlways.\n\n"
        "## Edge cases\n\nTwo at once.\n\n"
        "## Test vectors\n\nOne vector.\n"
    )
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def _world(tmp_path, name, contracts=(C1,), *, contract_writer=None):
    root = sbp.make(tmp_path / name)
    if contract_writer is not None:
        contract_writer(root)
    else:
        ns = SimpleNamespace(root=root, cycle=CYCLE)
        for one in contracts:
            rp.write_contract(ns, one)
    sbp.plan_waves(root, {WAVE: [STORY, OTHER]})
    sbp.admit(root)
    return root


def _real_route_world(tmp_path, name):
    """The case, reached the way a person reaches it: the contract file
    committed with the specification that approves it, the sample story's
    decision answered ``descope`` at the terminal, and the wave survey that
    takes the story out."""
    root = sbp.make(tmp_path / name)
    _valid_contract(root, C1)
    approve_spec(root, CYCLE)  # the specification approved after the contract file is written
    from vsdd.state.commits import flush

    assert flush(root, "the contract, in the approved specification")["ok"]
    sbp.plan_waves(root, {WAVE: [STORY, OTHER]})
    sbp.admit(root)
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    story_progress.decision_open(root, "blocked", cycle=CYCLE, story=STORY, reason="stuck",
                                 packet=f"# blocked.{STORY}\n\nno honest red\n")
    code, _said, _err = story_ready.run_vsdd(
        root, "decide", f"blocked.{STORY}", "descope", "--", "the behaviour stands on the base",
        environ={"HOME": str(root.parent)},  # the person's own terminal shape: no caller marker
    )
    assert code == 0
    code_wave, survey, err = story_ready.run_vsdd(root, "survey", "wave", "--json", environ=_env(root))
    assert code_wave == 0, (survey, err)
    from vsdd.state.cycles import closure_read

    record = closure_read(root, CYCLE, "story", STORY)
    assert record and record.get("descoped") == f"blocked.{STORY}@{CYCLE}", record
    return root


def _trace(root, name):
    """The release gate's traceability check over the cycle's delivered
    stories, through the gate's own functions (the way the play runs it)."""
    from tests.unit.wave_project import job_context
    from vsdd.config import load
    from vsdd.gates import gate_release, treejob
    from vsdd.state import worktrees

    sbp.integration_tree(root)
    units = gate_release._delivered_units(root, CYCLE)
    head = sbp.head_of(root)
    scope = treejob.Scope(root=root, gate="release", subject=CYCLE, cycle=CYCLE, base=head, head=head,
                          tree=worktrees.integration_path(root),
                          config=load(root / ".factory" / "factory.toml"),
                          stories=units, key=f"dcr0000{name:0<6}0000"[:20])
    built = treejob.load([("traceability", "vsdd.gates.checks.traceability:CHECK")])
    answer = treejob.run_checks(job_context(root, key=scope.key), scope, built)
    return {"judged": [str(unit.get("id", "")) for unit in units],
            "passed": answer.passed,
            "failures": [str(one) for one in answer.failures],
            "row": dict(answer.metrics or {}).get("checks", {}).get("traceability")}


def _packet_rows(root, kind="release"):
    """This unit's packet row alone, asked once (ORCH-69: a test names the
    row it means and holds by name that its walk is not empty; it does not
    assert a whole listing of a table a later unit adds to)."""
    from vsdd.state.surveys import rows_after

    named = [fn for name, fn in rows_after("packet", "assessment")
             if name == "descoped_contracts"]
    assert len(named) == 1, named  # the walk is not empty; the row is registered once
    return named[0](root, CYCLE, {"_kind": kind, "_unit": ""})


def _release_packet(root, kind="release", unit=""):
    """A decision's packet, whole, opened the way a frame's close opens it."""
    from vsdd.state.surveys import packet as packet_mod

    detail = {"summary": "the release of the cycle"}
    if kind == "blocked":
        detail = {"summary": "the story is held", "reason": "stuck"}
    packet_mod.open_unit_decision(root, cycle=CYCLE, kind=kind, unit=unit,
                                  detail=detail,
                                  digest=sbp.head_of(root), ref="refs/heads/develop")
    path = root / ".factory" / "cycles" / CYCLE / "decisions" / f"{kind}{('.' + unit) if unit else ''}.md"
    return path.read_text(encoding="utf-8").splitlines()


def _readers(root, name):
    code, coverage, _ = _call(root, "coverage")
    assert code == 0
    _code, text, _err = _call(root, "coverage", as_json=False)
    return {"view": coverage, "text": text, "trace": _trace(root, name),
            "packet_rows": _packet_rows(root)}


def _row(readers, ident=C1):
    found = [one for one in readers["view"]["contracts"] if one["id"] == ident]
    assert len(found) == 1, readers["view"]["contracts"]
    return found[0]


def _top_key(readers):
    return readers["view"].get("descoped")


def _named(trace):
    return (trace["row"] or {}).get("descoped")


# ----------------------------------------------------- no story is descoped
# Six worlds where no story of any contract is descoped: every answer is the
# base's, byte for byte — the top key stands in no row, the text gains no
# word, the check's row gains no key, the packet's rows speak nothing.


def test_n01_the_only_story_of_the_contract_not_delivered(tmp_path):
    root = _world(tmp_path, "n01")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    got = _readers(root, "n01")
    assert _row(got)["stories"] == [STORY]
    assert _row(got)["criteria"] == [f"{STORY}#AC-1"]
    assert "descoped" not in _row(got)
    assert got["view"]["uncovered"] == []
    assert _top_key(got) is None
    assert got["text"].splitlines() == [_line("draft")]
    assert got["trace"]["judged"] == [OTHER] and got["trace"]["passed"] is True
    assert got["trace"]["failures"] == [] and _named(got["trace"]) is None
    assert got["packet_rows"] == []


def test_n02_a_delivered_story_lists_it_no_criterion_reaches(tmp_path):
    root = _world(tmp_path, "n02")
    _story(root, STORY, lists=(C1,), cites=(), delivered=True)
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    got = _readers(root, "n02")
    assert _row(got)["stories"] == [STORY]  # OTHER lists no contract
    assert _row(got)["criteria"] == []
    assert got["view"]["uncovered"] == [C1]
    assert _top_key(got) is None
    assert got["text"].splitlines() == [_line("implemented")]
    assert got["trace"]["passed"] is False and got["trace"]["failures"]
    assert _named(got["trace"]) is None
    assert got["packet_rows"] == []


def test_n03_the_only_story_dropped_in_its_file(tmp_path):
    root = _world(tmp_path, "n03")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    _edit(root, STORY, "status: draft", "status: dropped")
    got = _readers(root, "n03")
    assert _row(got)["stories"] == [] and _row(got)["criteria"] == []
    assert got["view"]["uncovered"] == [C1]
    assert _top_key(got) is None
    assert got["text"].splitlines() == [_line("draft")]
    assert got["trace"]["passed"] is True and _named(got["trace"]) is None
    assert got["packet_rows"] == []


def test_n04_two_contracts_two_delivered_stories(tmp_path):
    root = _world(tmp_path, "n04", contracts=(C1, C2))
    sbp.deliver(root, CYCLE, STORY, merged_sha=sbp.head_of(root))
    _story(root, OTHER, lists=(C2,), cites=(C2,), delivered=True)
    got = _readers(root, "n04")
    assert _row(got)["criteria"] == [f"{STORY}#AC-1"]
    assert got["view"]["uncovered"] == []
    assert _top_key(got) is None
    assert got["trace"]["judged"] == [STORY, OTHER]
    assert got["trace"]["passed"] is True and _named(got["trace"]) is None
    assert got["packet_rows"] == []


def test_n05_the_storys_decision_open_and_not_answered(tmp_path):
    root = _world(tmp_path, "n05")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    story_progress.decision_open(root, "blocked", cycle=CYCLE, story=STORY, reason="stuck",
                                 packet=f"# blocked.{STORY}\n\nno honest red\n")
    got = _readers(root, "n05")
    assert _row(got)["stories"] == [STORY] and _row(got)["criteria"] == [f"{STORY}#AC-1"]
    assert got["view"]["uncovered"] == [] and _top_key(got) is None
    assert got["trace"]["passed"] is True and _named(got["trace"]) is None
    assert got["packet_rows"] == []


def test_n06_the_storys_decision_answered_retry(tmp_path):
    root = _world(tmp_path, "n06")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    story_progress.decision_open(root, "blocked", cycle=CYCLE, story=STORY, reason="stuck",
                                 packet=f"# blocked.{STORY}\n\nno honest red\n")
    story_progress.decide(root, f"blocked.{STORY}", "retry", (), "once more")
    got = _readers(root, "n06")
    assert _row(got)["stories"] == [STORY] and _row(got)["criteria"] == [f"{STORY}#AC-1"]
    assert got["view"]["uncovered"] == [] and _top_key(got) is None
    assert got["trace"]["passed"] is True and _named(got["trace"]) is None
    assert got["packet_rows"] == []


# ------------------------------------------------------ a story is descoped
# Nine worlds. The descoped story stands in no row's `stories` and its
# criteria in no row's `criteria`; the row names it under `descoped` for
# every contract it lists or cites; `uncovered` is the base's list in every
# world; the check's verdict is the base's and its row gains the one key;
# the packet's rows gain exactly the named lines.


def test_d01_the_only_story_of_the_contract_descoped(tmp_path):
    root = _real_route_world(tmp_path, "d01")  # the real route: decide, then the wave survey
    got = _readers(root, "d01")
    assert _row(got)["stories"] == []
    assert _row(got)["criteria"] == []
    assert _row(got)["descoped"] == [STORY]
    assert got["view"]["uncovered"] == []
    assert _top_key(got) == [C1]
    # the real route's contract is the committed one: approved, at the id's own place
    assert got["text"].splitlines() == [
        f"{C1}  {_row(got)['status']}  {_row(got)['path']}" + DESCOPED_TEXT + STORY]
    assert got["trace"]["judged"] == [OTHER]
    assert got["trace"]["passed"] is True and got["trace"]["failures"] == []
    assert _named(got["trace"]) == [f"{C1}: descoped with its story {STORY}: "
                                    "no story of the cycle delivered it"]
    assert got["packet_rows"] == [HEADING, f"- {C1}: descoped with its story {STORY}"]
    lines = _release_packet(root)
    assert HEADING in lines and f"- {C1}: descoped with its story {STORY}" in lines
    assert EMPTY_ASSESSMENT not in lines


def test_d02_descoped_beside_a_delivered_story_that_cites_it(tmp_path):
    root = _world(tmp_path, "d02")
    _story(root, OTHER, lists=(C1,), cites=(C1,), delivered=True)
    _descoped(root, STORY)
    got = _readers(root, "d02")
    assert _row(got)["stories"] == [OTHER]
    assert _row(got)["criteria"] == [f"{OTHER}#AC-1"]
    assert _row(got)["descoped"] == [STORY]
    assert got["view"]["uncovered"] == []
    assert _top_key(got) is None  # the delivered story's criterion covers it
    assert got["text"].splitlines() == [_line("implemented")]  # no mark on a covered contract
    assert got["trace"]["passed"] is True and _named(got["trace"]) is None
    assert got["packet_rows"] == []


def test_d03_descoped_and_delivered_both_list_it_no_criterion(tmp_path):
    root = _world(tmp_path, "d03")
    _story(root, STORY, lists=(C1,), cites=())
    _story(root, OTHER, lists=(C1,), cites=(), delivered=True)
    _descoped(root, STORY)
    got = _readers(root, "d03")
    assert _row(got)["stories"] == [OTHER] and _row(got)["criteria"] == []
    assert _row(got)["descoped"] == [STORY]
    assert got["view"]["uncovered"] == [C1]  # the base's list, as on the base
    assert _top_key(got) is None  # no descoped criterion reached it: uncovered, not descoped
    assert got["trace"]["passed"] is False and got["trace"]["failures"]
    assert _named(got["trace"]) is None
    assert got["text"].splitlines() == [_line("implemented")]  # uncovered, not descoped: no mark
    assert got["packet_rows"] == []


def test_d04_one_contract_descoped_one_covered(tmp_path):
    root = _world(tmp_path, "d04", contracts=(C1, C2))
    _story(root, OTHER, lists=(C2,), cites=(C2,), delivered=True)
    _descoped(root, STORY)
    got = _readers(root, "d04")
    assert _row(got)["stories"] == [] and _row(got)["criteria"] == []
    assert _row(got)["descoped"] == [STORY]
    assert _row(got, C2)["criteria"] == [f"{OTHER}#AC-1"] and "descoped" not in _row(got, C2)
    assert got["view"]["uncovered"] == []
    assert _top_key(got) == [C1]
    assert got["trace"]["passed"] is True
    assert _named(got["trace"]) == [f"{C1}: descoped with its story {STORY}: "
                                    "no story of the cycle delivered it"]
    assert got["packet_rows"] == [HEADING, f"- {C1}: descoped with its story {STORY}"]


def test_d05_descoped_and_the_contract_retired(tmp_path):
    root = _world(tmp_path, "d05")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    _descoped(root, STORY)
    contract = next((root / ".factory" / "specs" / "product" / "contracts").glob(f"*/{C1}.md"))
    contract.write_text(contract.read_text(encoding="utf-8").replace(
        "status: draft", "status: retired"), encoding="utf-8")
    got = _readers(root, "d05")
    assert got["view"]["contracts"] == []  # a retired contract is not listed, as on the base
    assert got["view"]["uncovered"] == [] and _top_key(got) is None
    assert got["trace"]["passed"] is True and _named(got["trace"]) is None
    assert got["packet_rows"] == []


def test_d06_descoped_the_only_story_of_two_contracts(tmp_path):
    root = _world(tmp_path, "d06", contracts=(C1, C2))
    _story(root, STORY, lists=(C1, C2), cites=(C1, C2))
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    _descoped(root, STORY)
    got = _readers(root, "d06")
    assert _row(got)["descoped"] == [STORY] and _row(got, C2)["descoped"] == [STORY]
    assert _row(got, C2)["criteria"] == []
    assert got["view"]["uncovered"] == []
    assert _top_key(got) == [C1, C2]
    assert got["trace"]["passed"] is True
    assert _named(got["trace"]) == [f"{C1}: descoped with its story {STORY}: "
                                    "no story of the cycle delivered it",
                                    f"{C2}: descoped with its story {STORY}: "
                                    "no story of the cycle delivered it"]
    assert got["packet_rows"] == [HEADING, f"- {C1}: descoped with its story {STORY}",
                                  f"- {C2}: descoped with its story {STORY}"]


def test_d07_delivered_lists_it_only_the_descoped_criterion_reaches_it(tmp_path):
    root = _world(tmp_path, "d07")
    _story(root, OTHER, lists=(C1,), cites=(), delivered=True)
    _descoped(root, STORY)
    got = _readers(root, "d07")
    assert _row(got)["stories"] == [OTHER] and _row(got)["criteria"] == []
    assert _row(got)["descoped"] == [STORY]
    assert got["view"]["uncovered"] == []  # a descoped story's criterion keeps it out of uncovered
    assert _top_key(got) == [C1]
    assert got["trace"]["passed"] is True  # the verdict is the base's: the check passes here
    assert got["text"].splitlines() == [_line("implemented") + DESCOPED_TEXT + STORY]
    assert _named(got["trace"]) == [f"{C1}: descoped with its story {STORY}: "
                                    "no story of the cycle delivered it"]
    assert got["packet_rows"] == [HEADING, f"- {C1}: descoped with its story {STORY}"]


def test_d08_a_failure_for_another_contract_carries_the_named_line(tmp_path):
    """The named line stands in the failing answer too (ruling d: 'in the
    passing answer and in the failing answer alike'): the delivered story
    lists C1 with no criterion, so the check fails for C1 exactly as on the
    base, and C2, descoped with its story, is named in the row of the
    failing answer all the same."""
    root = _world(tmp_path, "d08", contracts=(C1, C2))
    _story(root, STORY, lists=(C1, C2), cites=(C2,))
    _story(root, OTHER, lists=(C1,), cites=(), delivered=True)
    _descoped(root, STORY)
    got = _readers(root, "d08")
    assert _row(got)["stories"] == [OTHER] and _row(got)["criteria"] == []
    assert _row(got)["descoped"] == [STORY]
    assert _row(got, C2)["stories"] == [] and _row(got, C2)["criteria"] == []
    assert _row(got, C2)["descoped"] == [STORY]
    assert got["view"]["uncovered"] == [C1]  # the base's list, as on the base
    assert _top_key(got) == [C2]
    assert got["trace"]["passed"] is False  # the failing answer of the base
    assert got["trace"]["failures"] == [f"traceability: the contract {C1} is uncovered: "
                                        "no reaching story, criterion, property or scenario"]
    assert _named(got["trace"]) == [f"{C2}: descoped with its story {STORY}: "
                                    "no story of the cycle delivered it"]
    assert got["packet_rows"] == [HEADING, f"- {C2}: descoped with its story {STORY}"]


def test_d09_descoped_story_cites_a_contract_it_does_not_list(tmp_path):
    """A descoped story's id stands in the row's `descoped` for every
    contract it lists or cites: S-9.01 lists C1 and cites C1 and C2, and C2
    is named in row, text, check and packet without being listed by it."""
    root = _world(tmp_path, "d09", contracts=(C1, C2))
    _story(root, STORY, lists=(C1,), cites=(C1, C2))
    _story(root, OTHER, lists=(C2,), cites=(), delivered=True)
    _descoped(root, STORY)
    got = _readers(root, "d09")
    assert _row(got)["descoped"] == [STORY]  # listed by the descoped story
    assert _row(got, C2)["descoped"] == [STORY]  # cited, though not listed by it
    assert _row(got, C2)["stories"] == [OTHER] and _row(got, C2)["criteria"] == []
    assert got["view"]["uncovered"] == []
    assert _top_key(got) == [C1, C2]
    c2_line = next(one for one in got["text"].splitlines() if one.startswith(C2))
    assert c2_line.endswith(DESCOPED_TEXT + STORY)
    assert got["trace"]["passed"] is True
    assert _named(got["trace"]) == [f"{C1}: descoped with its story {STORY}: "
                                    "no story of the cycle delivered it",
                                    f"{C2}: descoped with its story {STORY}: "
                                    "no story of the cycle delivered it"]
    assert got["packet_rows"] == [HEADING, f"- {C1}: descoped with its story {STORY}",
                                  f"- {C2}: descoped with its story {STORY}"]


# ------------------------------------------------- worlds of the round's own

def test_a_story_descoped_in_another_cycle_than_the_judged_one(tmp_path):
    """The view lists the story apart whatever its cycle; the check of the
    judged cycle names nothing, and the packet row of the judged cycle
    speaks nothing."""
    root = _world(tmp_path, "ocyc")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    story_path = next((root / ".factory" / "stories").glob(f"*/{STORY}.md"))
    story_path.write_text(story_path.read_text(encoding="utf-8").replace(
        f"cycle: {CYCLE}", f"cycle: {OTHER_CYCLE}"), encoding="utf-8")
    _descoped(root, STORY, cycle=OTHER_CYCLE)
    got = _readers(root, "ocyc")
    assert _row(got)["stories"] == [] and _row(got)["criteria"] == []
    assert _row(got)["descoped"] == [STORY]
    assert _top_key(got) == [C1]
    assert got["trace"]["passed"] is True
    assert _named(got["trace"]) is None  # the descoped story is of another cycle
    assert got["packet_rows"] == []


def test_two_descoped_stories_of_one_contract(tmp_path):
    root = _world(tmp_path, "twod")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    _story(root, THIRD, lists=(C1,), cites=(C1,))
    _descoped(root, STORY)
    _descoped(root, THIRD)
    got = _readers(root, "twod")
    assert _row(got)["descoped"] == [STORY, THIRD]
    assert _top_key(got) == [C1]
    assert got["text"].splitlines() == [_line("draft") + DESCOPED_TEXT + f"{STORY}, {THIRD}"]
    assert _named(got["trace"]) == [f"{C1}: descoped with its story {STORY}, {THIRD}: "
                                    "no story of the cycle delivered it"]
    assert got["packet_rows"] == [HEADING, f"- {C1}: descoped with its story {STORY}, {THIRD}"]


def test_descoped_and_dropped_dropped_wins(tmp_path):
    """A descoped story that is also dropped in its file: a dropped story
    covers nothing and is listed apart by nothing, as on the base."""
    root = _world(tmp_path, "ddpd")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    _descoped(root, STORY)
    _edit(root, STORY, "status: draft", "status: dropped")
    got = _readers(root, "ddpd")
    assert _row(got)["stories"] == [] and _row(got)["criteria"] == []
    assert "descoped" not in _row(got)
    assert got["view"]["uncovered"] == [C1]
    assert _top_key(got) is None
    assert got["trace"]["passed"] is True and _named(got["trace"]) is None
    assert got["packet_rows"] == []


def test_a_story_closure_that_cannot_be_read_rises(tmp_path):
    """There the story LISTS the contract, so the base reads its closure
    through the contract's status (decisions.story_done) and the view
    raises as the base does — a fault out of the status read, not out of
    the descope rule. After the second round's change _story_descoped
    answers False for a closure it cannot read, and this fault still
    rises (the assertion stands unchanged)."""
    from vsdd.state.cycles import closure_path
    from vsdd.state.store import StoreCorrupt

    root = _world(tmp_path, "corr")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    path = closure_path(root, CYCLE, "story", STORY)
    path.write_text("{ not json", encoding="utf-8")
    from vsdd.state import catalogue

    with pytest.raises(StoreCorrupt):
        catalogue.coverage(root)


# ------------------------------------------- ORCH-849: the two commands' doors
# `vsdd coverage` and `vsdd list story` answer a store record they read
# through the statuses and cannot read with the named refusal — exit 1, the
# file named, a remedy — instead of the dispatcher's internal error; the
# view keeps raising toward every other caller (the test above pins that).

def _door(root, *args, as_json):
    """One run of the dispatcher, in process, plain or ``--json``."""
    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *args, *(["--json"] if as_json else [])],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ=_env(root),
    )
    return code, out.getvalue(), err.getvalue()


def _damaged_world(tmp_path, name):
    """The world of the pinned rise above, at its terminal: a story that
    lists the contract, delivered, over a story closure that does not
    parse. Returns the root and the closure's path."""
    root = _world(tmp_path, name)
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    from vsdd.state.cycles import closure_path

    path = closure_path(root, CYCLE, "story", STORY)
    path.write_text("{ not json", encoding="utf-8")
    return root, path


@pytest.mark.parametrize("as_json", [False, True], ids=["text", "json"])
def test_coverage_answers_an_unreadable_record_with_the_named_refusal(tmp_path, as_json):
    root, path = _damaged_world(tmp_path, "dcov")
    code, out, err = _door(root, "coverage", as_json=as_json)
    assert code == 1
    assert "internal error" not in out + err
    assert str(path) in out  # the file the fault names
    assert "vsdd status lists what the project cannot read" in out  # the remedy
    if as_json:
        answer = json.loads(out)
        assert answer["ok"] is False and "error" in answer and "remedy" in answer
    else:
        assert out.startswith("coverage: a record of the project's state cannot be read")


@pytest.mark.parametrize("as_json", [False, True], ids=["text", "json"])
def test_list_story_answers_an_unreadable_record_with_the_named_refusal(tmp_path, as_json):
    root, path = _damaged_world(tmp_path, "dlst")
    code, out, err = _door(root, "list", "story", as_json=as_json)
    assert code == 1
    assert "internal error" not in out + err
    assert str(path) in out  # the file the fault names
    assert "vsdd status lists what the project cannot read" in out  # the remedy
    if as_json:
        answer = json.loads(out)
        assert answer["ok"] is False and "error" in answer and "remedy" in answer
    else:
        assert out.startswith("list story: a record of the project's state cannot be read")


@pytest.mark.parametrize("as_json", [False, True], ids=["text", "json"])
def test_the_doors_answer_a_parsing_closure_as_the_base_did(tmp_path, as_json):
    """The control: a record that parses answers as the base answers — the
    refusal takes the damaged record alone."""
    root = _world(tmp_path, "dcctl")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    code, out, _err = _door(root, "coverage", as_json=as_json)
    assert code == 0
    code_list, out_list, _err_list = _door(root, "list", "story", as_json=as_json)
    assert code_list == 0
    if as_json:
        view = json.loads(out)
        assert [row["id"] for row in view["contracts"]] == [C1]
        listed = json.loads(out_list)
        assert {row["id"] for row in listed["rows"]} == {STORY, OTHER}
    else:
        assert out == _line("draft") + "\n"
        assert f"{STORY}  in-progress  " in out_list
        assert f"{OTHER}  done  " in out_list


def test_the_list_door_keeps_the_unknown_kind_a_usage_refusal(tmp_path):
    """The unknown kind's ``ArtifactError`` keeps exit 2 through the clause
    before the store catch (ruling 4 of the round: the store catch's bound —
    a fault that is no ``StoreCorrupt`` of a record stays the dispatcher's
    internal error — is the next test's, not this one's)."""
    root = _world(tmp_path, "dknd")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    code, _out, err = _door(root, "list", "nosuchkind", as_json=False)
    assert code == 2
    assert "no artifact kind named" in err


@pytest.mark.parametrize("argv, view", [
    (["coverage"], "coverage"),
    (["list", "story"], "status"),
], ids=["coverage", "list-story"])
def test_the_doors_keep_a_fault_that_is_no_store_corrupt_internal(
    tmp_path, monkeypatch, argv, view
):
    """The bound of the two doors' catch (the ORCH-849 rider): a fault that
    is no ``StoreCorrupt`` of a record is not the doors' to answer. With the
    view patched to raise a plain ``ValueError`` — the store's own fault
    would be ``StoreCorrupt`` — each door answers the dispatcher's internal
    error, exit 2, and not the named refusal."""
    root = _world(tmp_path, "dbnd")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    from vsdd.state import catalogue

    def not_a_store_fault(*args, **kwargs):
        raise ValueError("not a store fault")

    monkeypatch.setattr(catalogue, view, not_a_store_fault)
    code, out, err = _door(root, *argv, as_json=False)
    assert code == 2, (out, err)
    assert "internal error: ValueError" in err, err
    assert "cannot be read" not in out  # not the named refusal


# ------------------------------------------ ORCH-1051: the third door, refs
# `vsdd refs` answers the same store records with the same named refusal as
# the two doors above: its targets' statuses are computed through the same
# catalogue. The damaged world is theirs; the bounds travel with it.

@pytest.mark.parametrize("as_json", [False, True], ids=["text", "json"])
def test_refs_answers_an_unreadable_record_with_the_named_refusal(tmp_path, as_json):
    root, path = _damaged_world(tmp_path, "dref")
    code, out, err = _door(root, "refs", STORY, as_json=as_json)
    assert code == 1
    assert "internal error" not in out + err
    assert str(path) in out  # the file the fault names
    assert "vsdd status lists what the project cannot read" in out  # the remedy
    if as_json:
        answer = json.loads(out)
        assert answer["ok"] is False and "error" in answer and "remedy" in answer
    else:
        assert out.startswith("refs: a record of the project's state cannot be read")


@pytest.mark.parametrize("as_json", [False, True], ids=["text", "json"])
def test_the_refs_door_answers_a_parsing_closure_as_the_base_did(tmp_path, as_json):
    """The control, at the third door: a record that parses answers as the
    base answers, and an unknown identifier keeps its own negative answer
    (neither takes the refusal's remedy)."""
    root = _world(tmp_path, "drctl")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    code, out, _err = _door(root, "refs", C1, as_json=as_json)
    assert code == 0
    if as_json:
        view = json.loads(out)
        assert view["id"] == C1
        assert [row["id"] for row in view["targets"]] == [C1]
        assert [(row["id"], row["via"]) for row in view["links"]] == [
            (STORY, "contracts"),
            (STORY, f"{STORY}#AC-1"),
        ]
        assert view["unreadable"] == []
    else:
        assert out == (
            f".factory/stories/E-9/{STORY}.md  contracts\n"
            f".factory/stories/E-9/{STORY}.md  {STORY}#AC-1\n"
        )
    code_unknown, out_unknown, err_unknown = _door(
        root, "refs", "NO-SUCH-ID", as_json=as_json
    )
    assert code_unknown == 1
    assert "cannot be read" not in out_unknown + err_unknown


def test_the_refs_door_keeps_a_fault_that_is_no_store_corrupt_internal(
    tmp_path, monkeypatch
):
    """The bound of the third door's catch (the ORCH-1051 rider): a fault
    that is no ``StoreCorrupt`` of a record is not the door's to answer.
    With the view patched to raise a plain ``ValueError`` the door answers
    the dispatcher's internal error, exit 2, and not the named refusal."""
    root = _world(tmp_path, "drefb")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    from vsdd.state import catalogue

    def not_a_store_fault(*args, **kwargs):
        raise ValueError("not a store fault")

    monkeypatch.setattr(catalogue, "links", not_a_store_fault)
    code, out, err = _door(root, "refs", C1, as_json=False)
    assert code == 2, (out, err)
    assert "internal error: ValueError" in err, err
    assert "cannot be read" not in out  # not the named refusal


def test_include_walled_lists_the_apart_story_with_the_walled_rows(tmp_path):
    root = _world(tmp_path, "wall")
    _story(root, OTHER, lists=(C1,), cites=(C1,), delivered=True)
    _descoped(root, STORY)
    scenario = root / ".factory" / "holdout" / "HS-001.md"
    scenario.parent.mkdir(parents=True, exist_ok=True)
    scenario.write_text(
        "---\nid: HS-001\ntitle: The holdout\nstatus: active\n"
        f"contracts: [{C1}]\ncategory: behaviour\nmust_pass: true\n---\n\nKeeps freshness.\n",
        encoding="utf-8")
    from vsdd.state import catalogue

    with_walled = catalogue.coverage(root, include_walled=True)
    without = catalogue.coverage(root, include_walled=False)
    row = [one for one in with_walled["contracts"] if one["id"] == C1][0]
    bare = [one for one in without["contracts"] if one["id"] == C1][0]
    assert row["scenarios"] == ["HS-001"] and bare["scenarios"] == []
    assert row["descoped"] == [STORY] and bare["descoped"] == [STORY]
    # the wall governs the scenarios only; the descope marking stands either
    # way (this world's contract is covered by the delivered story: no top key)
    assert "descoped" not in with_walled and "descoped" not in without


def test_the_packet_rows_of_a_decision_that_is_not_a_release(tmp_path):
    """The row speaks for a `release` decision alone: a blocked decision's
    packet carries no line of it (and no heading), a release one does."""
    root = _world(tmp_path, "pktb")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    _descoped(root, STORY)
    assert _packet_rows(root, kind="release") == [HEADING, f"- {C1}: descoped with its story {STORY}"]
    assert _packet_rows(root, kind="blocked") == []
    lines = _release_packet(root, kind="blocked", unit="S-9.02")
    assert HEADING not in lines
    assert not any(one.startswith("- " + C1) for one in lines)
    release_lines = _release_packet(root, kind="release")
    assert HEADING in release_lines and f"- {C1}: descoped with its story {STORY}" in release_lines


# ------------------------------------------------------------ the second round
# ORCH-795: a story closure that cannot be read says nothing of a descope.
# The base's view never read the closure of a story that lists no contract
# (or whose cycle is another one); a record that does not parse, is no JSON
# object, fails its schema, is not UTF-8, holds a 5,000-digit integer the
# parser refuses, or is nested deeper than the parser climbs must leave
# every reader where the base left it — the bound of a gate's readers: no
# verdict moves.
#
# ORCH-761: the change log gives a descoped story no line — unless its merge
# is recorded, and then its line is the base's (the third round's ruling: a
# merged delivery wins).


R2_OLD_CYCLE = "c-0"


def _foreign_story_without_contracts(root, story, cycle=R2_OLD_CYCLE):
    """A story file of another cycle, never admitted, that lists no contract
    and cites none (the report-taker's play's way); answers the path of that
    cycle's closure for it, its directory made ready."""
    from tests.unit.story_ready import _story_file

    _story_file(root, story, cycle=cycle)
    _edit(root, story, f"contracts: [{C1}]", "contracts: []")
    _edit(root, story, f"### AC-1 ({C1})", "### AC-1")
    from vsdd.state.cycles import closure_path

    path = closure_path(root, cycle, "story", story)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _r2_base_world(tmp_path, name):
    """The play's base world: the sample story delivered and covering C1 by
    its own criterion; the other story delivered, listing nothing."""
    root = _world(tmp_path, name)
    sbp.deliver(root, CYCLE, STORY, merged_sha=sbp.head_of(root))
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    return root


def _r2_the_readers_answer_as_the_base(root, path, name):
    """The three readers of a world whose only oddity is a damaged closure
    the base never read: `vsdd coverage --json` exits 0 with the object the
    same world gives without the damaged record; the traceability check
    judges both delivered stories and passes with the base's row (no
    contract named); the packet's rows are empty."""
    code, view, _ = _call(root, "coverage")
    assert code == 0
    rows = {row["id"]: row for row in view["contracts"]}
    assert rows[C1]["stories"] == [STORY] and rows[C1]["criteria"] == [f"{STORY}#AC-1"]
    assert view["uncovered"] == []
    trace = _trace(root, name)
    assert trace["judged"] == [STORY, OTHER]
    assert trace["passed"] is True and trace["failures"] == []
    assert _named(trace) is None
    assert _packet_rows(root) == []
    path.unlink()
    again_code, again_view, _ = _call(root, "coverage")
    assert again_code == 0
    assert view == again_view  # the object the world gives without the damaged record


DAMAGED_FORMS = (
    "text-that-does-not-parse",
    "a-json-list-no-object",
    "an-object-that-fails-the-schema",
    "bytes-that-are-not-utf8",
    "a-5000-digit-integer",
    "nested-beyond-the-parser",
    "a-fifo-in-place-of-the-closure",
    "a-link-to-a-fifo",
)

#: Seconds the child that plays `vsdd coverage` may take before it is
#: killed: the unguarded read of a FIFO never ends (measured on the mark
#: 0b4de0d8, where the command was still running at twenty).
COVERAGE_CHILD_TIMEOUT = 20

#: The command the child plays, at the tree's own plugin entry.
_CLI = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "cli.py"


def _damaged_closure(form: str):
    """The bytes of the damaged closure record named by ``form`` — the
    round's four forms, and the two the second round measured on the mark
    (ORCH-795: a plain ValueError for the int-digit limit, a RecursionError
    out of the parser's climb)."""
    if form == "text-that-does-not-parse":
        return "{ not json"
    if form == "a-json-list-no-object":
        return "[]"
    if form == "an-object-that-fails-the-schema":
        return '{"stray": 1}'
    if form == "bytes-that-are-not-utf8":
        return b"\xff\xfe{}"
    if form == "a-5000-digit-integer":
        return '{"schema": ' + "1" * 5000 + "}"
    if form == "nested-beyond-the-parser":
        # 1,000 levels is enough on 3.11, the floor; the C parser of 3.12
        # and later climbs past it and needs far more (200,000 measured).
        depth = 200_000 if sys.version_info >= (3, 12) else 1_000
        return ("[" * depth) + ("]" * depth)
    raise AssertionError(form)


def _coverage_child(root, seconds=COVERAGE_CHILD_TIMEOUT):
    """`vsdd coverage --json` as a child process with a timeout: the record
    the in-process read would wait for ever on (a FIFO holds no writer) has
    to be caught by the child's death, never by a hang of the worker. The
    child runs `-B` on the plugin's own entry, with the caller's key."""
    import subprocess

    env = dict(os.environ)
    env["HOME"] = str(Path(root).parent)
    env["VSDD_CALLER"] = story_ready.write_caller(root)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run([sys.executable, "-B", str(_CLI), "-C", str(root),
                           "coverage", "--json"],
                          capture_output=True, text=True, timeout=seconds, env=env)


def _the_fifo_form(root, path, form):
    """The closure path made a FIFO, or a link to one: the world a record
    whose read never ends lives in. The child that plays coverage answers
    exit 0 (the view turns the not-regular-file record away before it reads
    it); on `since`, without the guard, the read blocks and the child is
    still running at its timeout. The traceability check and the packet's
    rows are asked WHILE the FIFO stands, in a worker thread bounded at the
    same twenty seconds — a hang of either is the test's red, never the
    worker's — and they judge as the base does. The record removed, the
    object is the world's own again."""
    if not hasattr(os, "mkfifo"):
        pytest.skip("this platform has no os.mkfifo, so no FIFO is made")
    if form == "a-link-to-a-fifo":
        fifo = path.parent / "the-record-behind-the-link.fifo"
        os.mkfifo(fifo)
        os.symlink(fifo, path)
    else:
        os.mkfifo(path)
    done = _coverage_child(root)
    assert done.returncode == 0, done.stderr[-500:]
    view = json.loads(done.stdout) if done.stdout.strip() else {}
    box: dict = {}

    def bounded():
        try:
            box["trace"] = _trace(root, "r2fifo")
            box["rows"] = _packet_rows(root)
        except Exception as exc:  # raised by the test, never lost
            box["error"] = exc

    worker = threading.Thread(target=bounded, daemon=True)
    worker.start()
    worker.join(COVERAGE_CHILD_TIMEOUT)
    assert not worker.is_alive(), "the readers did not end while the FIFO stands"
    assert box.get("error") is None, box["error"]
    trace, rows = box["trace"], box["rows"]
    assert trace["judged"] == [STORY, OTHER]
    assert trace["passed"] is True and trace["failures"] == []
    assert _named(trace) is None
    assert rows == []
    path.unlink()  # the world without the record the read never ended on
    again = _coverage_child(root)
    assert again.returncode == 0, again.stderr[-500:]
    assert view == (json.loads(again.stdout) if again.stdout.strip() else {})


@pytest.mark.parametrize("form", DAMAGED_FORMS)
def test_r2_a_closure_the_view_cannot_read_says_nothing_of_a_descope(tmp_path, form):
    """A story of another cycle that lists no contract, its closure there a
    record the store or the parser refuses — the round's four damaged forms,
    a 5,000-digit integer, a nesting deeper than the parser climbs, a FIFO in
    the record's place and a link to one: WHATEVER fault the read raises,
    every reader answers as the base (the ruling: a closure the view cannot
    read says nothing of a descope). Coverage exits 0 with the object the
    same world gives without the damaged record, the traceability check
    passes with the base's row, and the packet's rows are empty."""
    root = _r2_base_world(tmp_path, "r2dmg")
    path = _foreign_story_without_contracts(root, THIRD)
    if form in ("a-fifo-in-place-of-the-closure", "a-link-to-a-fifo"):
        _the_fifo_form(root, path, form)
        return
    damaged = _damaged_closure(form)
    if isinstance(damaged, bytes):
        path.write_bytes(damaged)
    else:
        path.write_text(damaged, encoding="utf-8")
    _r2_the_readers_answer_as_the_base(root, path, "r2dmg")


@pytest.mark.parametrize("form", ["a-5000-digit-integer", "nested-beyond-the-parser"])
def test_r2_the_coverage_door_answers_the_quiet_faults_with_the_named_refusal(
    tmp_path, form
):
    """The door's named refusal holds for the two quiet faults too: a listing
    story whose closure holds a 5,000-digit integer, or a nesting the parser
    cannot climb, leaves the store's read as a ``StoreCorrupt`` — the store
    wraps both plain faults (state/store.py::read_record, the
    ``ValueError`` and ``RecursionError`` arms) — and ``vsdd coverage``
    answers exit 1 with the file named and the remedy, plain and ``--json``
    alike. The breaks table anchors the rows over the store's two wrap arms
    here: a wrap lifted, the fault leaves the read bare, the door's answer
    moves (the dispatcher's internal error, or the view the base gives where
    the view's own catch takes the bare fault), and the row turns red on
    this test (measured on the base e8c5f5a8: with the arms standing the
    door answers the refusal in both shapes, 2026-12-07)."""
    root, path = _damaged_world(tmp_path, "dquiet")
    damaged = _damaged_closure(form)
    if isinstance(damaged, bytes):
        path.write_bytes(damaged)
    else:
        path.write_text(damaged, encoding="utf-8")
    code, out, err = _door(root, "coverage", as_json=False)
    assert code == 1
    assert "internal error" not in out + err
    assert str(path) in out  # the file the fault names
    assert "vsdd status lists what the project cannot read" in out  # the remedy
    code_json, out_json, _err = _door(root, "coverage", as_json=True)
    assert code_json == 1
    answer = json.loads(out_json)
    assert answer["ok"] is False and "error" in answer and "remedy" in answer


def test_r2_the_gates_read_of_a_fifo_closure_refuses_without_a_wait(tmp_path):
    """The release gate reads the judged cycle's closures itself: for the
    listing story's closure standing a FIFO the read is refused without a
    wait — the store's own regular-file guard answers before the blocking
    read (state/store.py::read_record opens non-blocking and refuses what
    fstat shows to be no regular file), one layer past the catalogue's own
    stat guard. The worker that asks the gate ends, and its refusal names
    the record. Which red a break leaves the guard's shape decides: with
    the regular-file guard lifted (row B19 of the table of breaks) the
    read — the store makes the descriptor blocking again before it
    (``os.set_blocking``, state/store.py::read_record) — returns the empty
    text at once where no writer holds the FIFO and waits where one does,
    and the gate's refusal
    becomes ``does not parse``, so the red is this test's refusal-message
    assertion, in seconds and with no wait; the worker's bound is the red
    only where the open itself blocks, the ``O_NONBLOCK`` taken out of the
    open (measured on the base e8c5f5a8: the refusal comes out as
    ``_Refused`` naming the record on the base and as ``_Refused`` carrying
    ``does not parse: Expecting value: line 1 column 1 (char 0)`` with the
    guard lifted, red at the message assertion in 1.2 s, 2026-12-07)."""
    if not hasattr(os, "mkfifo"):
        pytest.skip("this platform has no os.mkfifo, so no FIFO is made")
    root = _r2_base_world(tmp_path, "r2gate")
    from vsdd.state.cycles import closure_path

    path = closure_path(root, CYCLE, "story", STORY)
    path.unlink()
    os.mkfifo(path)
    box: dict = {}

    def bounded():
        try:
            box["trace"] = _trace(root, "r2gate")
            box["refusal"] = None
        except BaseException as exc:  # the gate's refusal: the record is no regular file
            box["trace"] = None
            box["refusal"] = f"{type(exc).__name__}: {exc}"

    worker = threading.Thread(target=bounded, daemon=True)
    worker.start()
    worker.join(COVERAGE_CHILD_TIMEOUT)
    assert not worker.is_alive(), "the gate's read of the FIFO closure did not end"
    assert box["trace"] is None  # the gate refuses; the closure is never judged
    assert "not a regular file" in box["refusal"], box["refusal"]


def test_r2_a_judged_cycle_closure_that_does_not_parse_says_nothing_of_a_descope(tmp_path):
    """A story of the judged cycle that lists no contract, its closure
    overwritten with text that does not parse: the view answers exit 0 with
    the object the same world gives without the record, and the packet rows
    are empty. THE TRACEABILITY CHECK IS NOT ASKED HERE: the release gate
    reads the judged cycle's closures itself and refuses on both trees (the
    play's world t05 raises StoreCorrupt on the base and on the unit
    alike), so only the view's half is red on `since`."""
    root = _r2_base_world(tmp_path, "r2own")
    from tests.unit.story_ready import _story_file

    _story_file(root, THIRD, cycle=CYCLE)
    sbp.admit(root, CYCLE, THIRD)
    _edit(root, THIRD, f"contracts: [{C1}]", "contracts: []")
    _edit(root, THIRD, f"### AC-1 ({C1})", "### AC-1")
    from vsdd.state.cycles import closure_path

    path = closure_path(root, CYCLE, "story", THIRD)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{ not json", encoding="utf-8")
    code, view, _ = _call(root, "coverage")
    assert code == 0
    assert _packet_rows(root) == []
    path.unlink()
    again_code, again_view, _ = _call(root, "coverage")
    assert again_code == 0
    assert view == again_view  # the object the world gives without the damaged record


@pytest.mark.parametrize("damaged", ["text-that-does-not-parse", "a-5000-digit-integer"])
def test_r2_the_whole_release_gate_passes_when_a_foreign_closure_cannot_be_read(tmp_path, damaged):
    """The report's world g02 through the command: a release fixture whose
    traceability passes, beside a story of another cycle that lists no
    contract and whose closure there cannot be read — once text that does
    not parse, once the 5,000-digit integer, whose plain ValueError the
    second round measured (the whole gate answered exit 1, passed false on
    the mark). Both `vsdd gate release --only baseline --run <run>` and the
    whole `vsdd gate release --run <run>` answer exit 0, passed true — the
    base's verdicts; on `since` the check crashes and both calls answer
    exit 1, passed false."""
    from tests.unit import wave_checks_project

    ns = rp.make(tmp_path / "r2gate", stories=None, commands={"build": "true", "lint": "true"})
    rp.write_contract(ns, "BC-1.01.001")
    wave_checks_project.edit_story(ns, "S-9.01", contracts='["BC-1.01.001"]')
    story_file = next((ns.root / ".factory" / "stories").glob("*/S-9.01.md"))
    text = story_file.read_text(encoding="utf-8")
    assert "### AC-1 (BC-1.00.001)" in text
    story_file.write_text(text.replace("### AC-1 (BC-1.00.001)", "### AC-1 (BC-1.01.001)", 1),
                          encoding="utf-8")
    path = _foreign_story_without_contracts(ns.root, "S-9.04")
    damaged = _damaged_closure(damaged)
    if isinstance(damaged, bytes):
        path.write_bytes(damaged)
    else:
        path.write_text(damaged, encoding="utf-8")

    def gate(*args):
        import io

        from vsdd.cli import dispatch

        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(["-C", str(ns.root), "gate", "release", *args, "--wait", "540", "--json"],
                             stdout=out, stderr=err, stdin_tty=True,
                             environ={"HOME": str(Path(ns.root).parents[1]),
                                      "VSDD_CALLER": story_ready.write_caller(ns.root)})
        raw = out.getvalue()
        try:
            answer = json.loads(raw) if raw.strip() else {}
        except ValueError:
            answer = {}
        return code, answer

    baseline = gate("--only", "baseline", "--run", ns.run)
    whole = gate("--run", ns.run)
    assert baseline[0] == 0 and baseline[1].get("passed") is True, (baseline, whole)
    assert whole[0] == 0 and whole[1].get("passed") is True, whole


def test_r2_the_change_log_names_a_delivered_story_alone(tmp_path):
    """One delivered story and one story descoped as the survey's descope
    writes it (state closed, the mark): the change log's line-maker answers
    the delivered story's line and, apart after it, the descoped story's
    (ORCH-771's ruling; the base — as on `since` — answered the delivered
    story's line alone and named the descoped story as delivered)."""
    root = _world(tmp_path, "r2cl")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    _descoped(root, STORY)
    from vsdd.gates import release_files

    assert release_files.stories(root, CYCLE) == ["- Sample story (S-9.02)",
                                                  "- descoped: Sample story (S-9.01)"]


def test_r2_the_change_log_without_a_descoped_story_is_unchanged(tmp_path):
    """A cycle with no descoped story: the lines are `since`'s, line for
    line — one `- <title> (<id>)` a delivered story, in the closures' path
    order."""
    root = _world(tmp_path, "r2cl0")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    sbp.deliver(root, CYCLE, STORY, merged_sha=sbp.head_of(root))
    from vsdd.gates import release_files

    assert release_files.stories(root, CYCLE) == ["- Sample story (S-9.01)",
                                                  "- Sample story (S-9.02)"]


def test_r3_a_descoped_story_whose_merge_is_recorded_keeps_its_line(tmp_path):
    """A closure that carries `descoped` AND a recorded merge keeps the line
    the base gave the story — a merged delivery wins (the third round's
    ruling): the commit is in the release, and the status readers read the
    pair as delivered. The record is the strong one built by hand, the world
    the turned test r2 held: `position: delivered` and `delivery.merged_sha`
    both set; the lines are the base's two, the story's own line given back
    with the delivered cycle-mate's."""
    root = _world(tmp_path, "r3clm")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    _descoped(root, STORY)
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"position": "delivered",
                                                 "delivery": {"merged_sha": sbp.head_of(root)}}))
    from vsdd.gates import release_files

    assert release_files.stories(root, CYCLE) == ["- Sample story (S-9.01)",
                                                  "- Sample story (S-9.02)"]


def test_r3_a_killed_descope_then_a_typed_delivery_keeps_the_storys_line(tmp_path):
    """The pair made by the shipped commands, as the ruling measured it: a
    descope killed between its closure write and its worktree removal leaves
    the three fields its own mutate writes (state closed, closed, descoped)
    and a clean worktree, and `vsdd story deliver` typed for that story in
    its run then MERGES it — the delivery asks nothing of the mark. The
    change log keeps the line the base gave the story, `- Sample story
    (S-9.01)`: a merged delivery wins."""
    from tests.unit import delivery_fixtures as dfx

    ns = dfx.deliverable(tmp_path)
    from vsdd.state.cycles import closure_update

    closure_update(ns.root, ns.cycle, "story", ns.story,
                   lambda record: record.update({"descoped": f"blocked.{ns.story}@{ns.cycle}",
                                                 "state": "closed",
                                                 "closed": "2026-12-05T22:00:00Z"}))
    out, err = io.StringIO(), io.StringIO()
    from vsdd.cli import dispatch

    code = dispatch.main(["-C", str(ns.root), "story", "deliver", "--story", ns.story,
                          "--run", ns.run, "--json"],
                         stdout=out, stderr=err, stdin_tty=True, cwd=str(ns.root),
                         environ={"HOME": str(tmp_path),
                                  "VSDD_CALLER": story_ready.write_caller(ns.root)})
    raw = out.getvalue()
    payload = json.loads(raw) if raw.strip() else {}
    assert code == 0 and payload.get("ok") is True and payload.get("state") == "merged", \
        (code, payload, err.getvalue()[-300:])
    from vsdd.gates import release_files

    assert release_files.stories(ns.root, ns.cycle) == ["- Sample story (S-9.01)"]


def test_r3_a_descoped_story_with_a_delivered_position_and_no_merge_gets_no_line(tmp_path):
    """A closure that carries `descoped` and `position: delivered` and no
    recorded merge — built by hand; no shipped command writes that position
    without the merge. The position alone is no merge: a story a person took
    out of the cycle gets no delivered line, the delivered line being the
    cycle-mate's alone, and is named apart after it (ORCH-771)."""
    root = _world(tmp_path, "r3cln")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    _descoped(root, STORY)
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"position": "delivered"}))
    from vsdd.gates import release_files

    assert release_files.stories(root, CYCLE) == ["- Sample story (S-9.02)",
                                                  "- descoped: Sample story (S-9.01)"]


# ------------------------------------------- the regular-file guard, pinned
# The third round's confirmation left two halves of the guard without a test
# of their own: the guard follows a link to a sound closure (os.stat, never
# os.lstat), and the guard's answer for a record it turns away is `False`,
# which leaves a story that cites the contract among its cover. Here too the
# packet row's own answer when the view itself cannot be read.


def test_r3_a_link_to_a_sound_closure_that_carries_the_mark(tmp_path):
    """The closure that carries the mark sits behind a symlink — the record
    renamed, a link at its place: the guard stats THROUGH the link (os.stat,
    never os.lstat), the view reads the record past it and names the
    descope. C1's row lists S-9.01 under `descoped`, the top key `descoped`
    is [C1], the packet's rows name the contract, and the whole answer is
    the one the same world gives without the link."""
    root = _world(tmp_path, "r3lnk")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    _descoped(root, STORY)
    from vsdd.state.cycles import closure_path

    path = closure_path(root, CYCLE, "story", STORY)
    elsewhere = path.parent / "elsewhere.record"
    path.rename(elsewhere)
    os.symlink(elsewhere, path)
    code, view, _ = _call(root, "coverage")
    assert code == 0
    rows = {row["id"]: row for row in view["contracts"]}
    assert rows[C1]["descoped"] == [STORY]
    assert view["descoped"] == [C1]
    assert _packet_rows(root) == [HEADING, f"- {C1}: descoped with its story {STORY}"]
    path.unlink()
    os.rename(elsewhere, path)  # the same world without the link
    again_code, again_view, _ = _call(root, "coverage")
    assert again_code == 0
    assert view == again_view


def test_r3_a_fifo_for_a_story_that_cites_the_contract(tmp_path):
    """S-9.03 of another cycle cites C1 in AC-1 and lists nothing, and its
    closure there is a FIFO: the guard turns the not-regular-file record
    away with `return False` BEFORE it reads it, so the story keeps counting
    as cover — the view is the world's own answer without the record, C1's
    criteria keep S-9.03#AC-1, and no `descoped` key stands in the row. The
    child and its bound are the FIFO forms' (the in-process read of `since`
    never ends)."""
    if not hasattr(os, "mkfifo"):
        pytest.skip("this platform has no os.mkfifo, so no FIFO is made")
    root = _r2_base_world(tmp_path, "r3fitc")
    from tests.unit.story_ready import _story_file

    _story_file(root, THIRD, cycle=R2_OLD_CYCLE)
    _edit(root, THIRD, f"contracts: [{C1}]", "contracts: []")  # cites C1, lists none
    from vsdd.state.cycles import closure_path

    path = closure_path(root, R2_OLD_CYCLE, "story", THIRD)
    path.parent.mkdir(parents=True, exist_ok=True)
    os.mkfifo(path)
    done = _coverage_child(root)
    assert done.returncode == 0, done.stderr[-500:]
    view = json.loads(done.stdout) if done.stdout.strip() else {}
    rows = {row["id"]: row for row in view["contracts"]}
    assert rows[C1]["criteria"] == [f"{STORY}#AC-1", f"{THIRD}#AC-1"]
    assert "descoped" not in rows[C1]
    assert view.get("descoped") is None
    path.unlink()
    again = _coverage_child(root)
    assert again.returncode == 0, again.stderr[-500:]
    assert view == (json.loads(again.stdout) if again.stdout.strip() else {})


R3_DAMAGED_FORMS = (
    "text-that-does-not-parse",
    "a-5000-digit-integer",
    "nested-beyond-the-parser",
    "bytes-that-are-not-utf8",
    "a-cycle-folder-that-is-no-safe-segment",
)


@pytest.mark.parametrize("form", R3_DAMAGED_FORMS)
def test_r3_the_packet_row_says_nothing_when_the_view_cannot_be_read(tmp_path, form):
    """The coverage view itself cannot be read: a story of the judged cycle
    (S-9.03, admitted, listing and citing the contract) carries the mark, so
    that the row reaches the view, and the judged cycle's listing story's
    closure stands damaged — one of the four forms that make `coverage`
    raise, the fault rising out of `coverage` past the status predicates
    (the base's own path — the base's packet never asked the view) — or the
    cycle folder `.factory/cycles/-x/`, a folder made by hand whose name no
    path segment may carry, which the view's own walk of the cycles refuses
    with StoreRefused. The row answers empty — a view that cannot be read
    says nothing of a descope — and the whole release packet holds the
    frame's line `the assessment step returned no assessment` and no fault
    line of a row; with the row's catch reduced to the store's two kinds, or
    out, the packet carries `the assessment row could not be read`. In the
    folder world the packet itself is not opened — the same refusal the base
    meets — so the packet assertions stand in the closure forms' world; the
    row's empty answer is theirs too. No damaged closure leaves the view a
    bare OSError to catch: the store wraps every OSError of a record's read
    into StoreCorrupt (state/store.py::read_record), so the row's catch
    names the faults the five forms leave and no dead class besides."""
    root = _r2_base_world(tmp_path, "r3pknr")
    from tests.unit.story_ready import _story_file

    _story_file(root, THIRD, cycle=CYCLE)
    sbp.admit(root, CYCLE, THIRD)
    _mark(root, THIRD, {"descoped": f"blocked.{THIRD}@{CYCLE}", "state": "closed",
                        "closed": "2026-12-05T22:00:00Z"})
    if form == "a-cycle-folder-that-is-no-safe-segment":
        # The listing story's closure stands sound; the damage is the cycle
        # folder `-x` (a copy of this cycle's record) beside the marked
        # story: `coverage`'s walk of the cycle directories raises
        # StoreRefused on both trees, the packet is not opened, and the
        # row's answer is the empty list — through its catch.
        folder = Path(root) / ".factory" / "cycles" / "-x" / "cycle.json"
        folder.parent.mkdir(parents=True, exist_ok=True)
        folder.write_bytes((Path(root) / ".factory" / "cycles" / CYCLE
                            / "cycle.json").read_bytes())
        assert _packet_rows(root) == []
        from vsdd.state.store import StoreRefused

        with pytest.raises(StoreRefused, match="'-x' is not a safe path segment"):
            _release_packet(root, kind="release")
        return
    from vsdd.state.cycles import closure_path

    path = closure_path(root, CYCLE, "story", STORY)
    damaged = _damaged_closure(form)
    if isinstance(damaged, bytes):
        path.write_bytes(damaged)
    else:
        path.write_text(damaged, encoding="utf-8")
    assert _packet_rows(root) == []
    lines = _release_packet(root, kind="release")
    assert any("the assessment step returned no assessment" in one for one in lines)
    assert not any("could not be read" in one for one in lines)


@pytest.mark.parametrize("form", ["a-5000-digit-integer", "nested-beyond-the-parser",
                                  "bytes-that-are-not-utf8"])
def test_r3_the_rows_catch_answers_a_bare_fault_the_store_does_not_wrap(
    tmp_path, monkeypatch, form
):
    """The row's catch breadth alone decides a fault the store does not wrap:
    the store's read_record folds every fault of a damaged record into
    ``StoreCorrupt``, one layer before the row's catch, so this world lifts
    the wrap by hand — the view asked through a ``coverage`` that raises the
    bare fault the named damaged form leaves (the plain ``ValueError`` of
    the int-digit limit, the ``RecursionError`` of a deep nesting, the
    ``UnicodeDecodeError`` of bytes that are not UTF-8) — and the row answers
    empty through its own catch, the frame keeping its line. With the row's
    catch reduced to the store's two kinds, the bare fault rises past it and
    the frame's fault line appears: the assertion that turns red (measured
    on the base e8c5f5a8, 2026-12-07). The other two forms of the
    damaged-forms table are the row's ``StoreCorrupt`` and ``StoreRefused``
    worlds, which the reduced catch still holds — their parameters stay the
    last test's."""
    root = _r2_base_world(tmp_path, "r3bare")
    from tests.unit.story_ready import _story_file

    _story_file(root, THIRD, cycle=CYCLE)
    sbp.admit(root, CYCLE, THIRD)
    _mark(root, THIRD, {"descoped": f"blocked.{THIRD}@{CYCLE}", "state": "closed",
                        "closed": "2026-12-05T22:00:00Z"})
    from vsdd.state import catalogue

    faults = {
        "a-5000-digit-integer": ValueError(
            "Exceeds the limit (4300 digits) for integer string conversion"),
        "nested-beyond-the-parser": RecursionError(
            "maximum recursion depth exceeded while decoding a JSON array"),
        "bytes-that-are-not-utf8": UnicodeDecodeError(
            "utf-8", b"\xff", 0, 1, "invalid start byte"),
    }

    def bare_fault(*args, **kwargs):
        raise faults[form]

    monkeypatch.setattr(catalogue, "coverage", bare_fault)
    lines = _release_packet(root, kind="release")
    assert any("the assessment step returned no assessment" in one for one in lines)
    assert not any("could not be read" in one for one in lines)


def test_r3_every_kind_the_rows_catch_names_has_a_parameter_and_a_break_row():
    """The rule the ruling states for every catch of this unit, closed for
    the whole class rather than one case: every kind the packet row's catch
    names is pinned — the table of breaks holds a row over the row's own
    file that reduces the catch, whose `old` names the kind and whose `new`
    carries the catch without it, and whose `tests` name a parameter of the
    damaged-forms tables that turns red at the row's first assertion."""
    import inspect
    import re

    from vsdd.state.surveys import row_descoped_contracts

    source = inspect.getsource(row_descoped_contracts)
    found = re.search(r"except \(([A-Za-z,. ]+)\):", source)
    assert found, source  # the row's catch tuple is there to be read
    kinds = [one.strip() for one in found.group(1).split(",") if one.strip()]
    assert kinds, found.group(1)
    table = json.loads(
        (Path(__file__).with_name("fix_descoped_contract_readers_breaks.json"))
        .read_text(encoding="utf-8"))
    for kind in kinds:
        reductions = [
            row for row in table
            if row["file"] == "next/plugins/vsdd-factory/py/vsdd/"
                              "state/surveys/row_descoped_contracts.py"
            and kind in row["old"] and kind not in row["new"]
            and "except (" in row["new"]
            and row["tests"] and any("[" in one for one in row["tests"])
        ]
        assert reductions, (kind, "the catch kind no break row reduces")


# --------------------------------------------------------- the fourth round
# (Q1): the row asks the view only where a story of the packet's cycle
# carries the descope's mark, through the view's own guarded read — a cycle
# with no descoped story reads no closure through the view, so its packet
# never waits where the base answers (the report's world g-1: the judged
# story's closure a FIFO, where the third round's catch waited with the
# read). (Q3) way (A): a merged delivery wins in every reader — the mark
# sets a story apart only while its delivery is not recorded, the one
# expression the change log's lister (gates/release_files.py::stories) reads
# the pair by.


def _mark(root, story, fields, cycle=CYCLE):
    """Fields written into the story's closure of ``cycle`` — the descope's
    three, or the subset a kill halfway leaves."""
    from vsdd.state.cycles import closure_update

    closure_update(root, cycle, "story", story, lambda record: record.update(fields))


def _packet_child(root, seconds=COVERAGE_CHILD_TIMEOUT):
    """The whole release packet built in a child process with a bound: the
    unguarded read of a FIFO closure never ends, so only the child's death
    bounds it, never a hang of the worker. The child runs `-B` on the tree's
    plugin package with the caller's key, as the coverage child does; the
    parent reads the packet file the child left."""
    import subprocess

    env = dict(os.environ)
    env["HOME"] = str(Path(root).parent)
    env["VSDD_CALLER"] = story_ready.write_caller(root)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    code = (
        "import sys;"
        "sys.path.insert(0, sys.argv[1]);"
        "from vsdd.state.surveys import packet as packet_mod;"
        "packet_mod.open_unit_decision(sys.argv[2], cycle=sys.argv[3],"
        "kind='release', unit='',"
        "detail={'summary': 'the release of the cycle'},"
        "digest=sys.argv[4], ref='refs/heads/develop')"
    )
    subprocess.run([sys.executable, "-B", "-c", code, str(_CLI.parent), str(root),
                    CYCLE, sbp.head_of(root)],
                   capture_output=True, text=True, timeout=seconds, env=env, check=True)
    path = Path(root) / ".factory" / "cycles" / CYCLE / "decisions" / "release.md"
    return path.read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("form", ["a-fifo-in-place-of-the-closure", "a-link-to-a-fifo"])
def test_r4_the_packet_never_waits_where_the_base_answers(tmp_path, form):
    """The report's world g-1 through the packet: the judged cycle's listing
    story's closure — S-9.01's, delivered and merged — stands a FIFO (or a
    link to one) and no story of the cycle is descoped. The whole release
    packet is built in a child bounded at twenty seconds: it ends, holds the
    frame's line `the assessment step returned no assessment` and no fault
    line of a row, and equals the packet of the same world with the closure
    sound; a cycle with a descoped story still gets its two lines. On
    `since` the row asked the view unasked, the view's status read waited on
    the FIFO, and the child was killed at its bound — the third round's
    finding: a catch cannot end a read that never ends."""
    if not hasattr(os, "mkfifo"):
        pytest.skip("this platform has no os.mkfifo, so no FIFO is made")
    root = _r2_base_world(tmp_path, "r4pkt")
    from vsdd.state.cycles import closure_path

    path = closure_path(root, CYCLE, "story", STORY)
    sound = path.read_text(encoding="utf-8")
    if form == "a-link-to-a-fifo":
        backing = path.parent / "the-record-behind-the-link.fifo"
        os.mkfifo(backing)
        path.unlink()
        os.symlink(backing, path)
    else:
        path.unlink()
        os.mkfifo(path)
    lines = _packet_child(root)
    assert any("the assessment step returned no assessment" in one for one in lines)
    assert not any("could not be read" in one for one in lines)
    assert HEADING not in lines
    path.unlink()  # the world with the closure sound but for the record gone
    if form == "a-link-to-a-fifo":
        backing.unlink()
    path.write_text(sound, encoding="utf-8")
    assert lines == _release_packet(root, kind="release")
    # a cycle with a descoped story still gets its two lines: the delivered
    # story taken out of its delivery and descoped, C1 undelivered, its only
    # criterion kept aside
    _mark(root, STORY, {"descoped": f"blocked.{STORY}@{CYCLE}", "state": "closed",
                        "closed": "2026-12-05T22:00:00Z"})
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", STORY,
                   lambda record: (record.pop("position", None),
                                   record.pop("delivery", None)))
    final = _release_packet(root, kind="release")
    assert HEADING in final
    assert f"- {C1}: descoped with its story {STORY}" in final


@pytest.mark.parametrize("fields", [
    {"descoped": f"blocked.{STORY}@{CYCLE}", "state": "closed",
     "closed": "2026-12-05T22:00:00Z"},
    {"descoped": f"blocked.{STORY}@{CYCLE}"},
    {"descoped": f"blocked.{STORY}@{CYCLE}", "state": "closed"},
], ids=["a02", "a03", "a04"])
def test_orch921_a_descoped_story_whose_merge_is_recorded_reads_delivered(tmp_path, fields):
    """A story that is descoped and merged is told one way at one release
    (ORCH-921, the ruling: a merged delivery wins in every reader). S-9.01
    lists and cites BC-1.00.001, is delivered with its merge recorded, and
    then carries the descope's fields — all three (a02), the mark alone
    (a03), the mark and the state, a descope killed half way (a04): the
    coverage view, the traceability check and the packet's row answer the
    base's objects whole — the same world's answers without the descope's
    fields — and the change log keeps both lines."""
    root = _r2_base_world(tmp_path, "a02")
    from vsdd.state.cycles import closure_path

    path = closure_path(root, CYCLE, "story", STORY)
    sound = path.read_text(encoding="utf-8")
    _mark(root, STORY, fields)
    code, marked_view, _ = _call(root, "coverage")
    assert code == 0
    marked_trace = _trace(root, "a02")
    marked_rows = _packet_rows(root)
    marked_packet = _release_packet(root, kind="release")
    # the change log of the descoped and merged story, read while the mark
    # stands (ORCH-1450's rider): the write-back below lifts the fields, and
    # the assertion after it would never read the marked world
    from vsdd.gates import release_files

    assert release_files.stories(root, CYCLE) == ["- Sample story (S-9.01)",
                                                  "- Sample story (S-9.02)"]
    path.write_text(sound, encoding="utf-8")  # the same world without the fields
    code, bare_view, _ = _call(root, "coverage")
    assert code == 0
    assert marked_view == bare_view
    assert marked_trace == _trace(root, "a02")
    assert marked_rows == _packet_rows(root) == []
    assert marked_packet == _release_packet(root, kind="release")
    rows = {row["id"]: row for row in marked_view["contracts"]}
    assert rows[C1]["stories"] == [STORY] and rows[C1]["criteria"] == [f"{STORY}#AC-1"]
    assert "descoped" not in rows[C1]
    assert marked_view.get("descoped") is None
    assert marked_trace["judged"] == [STORY, OTHER]
    assert marked_trace["passed"] is True and _named(marked_trace) is None
    from vsdd.gates import release_files

    assert release_files.stories(root, CYCLE) == ["- Sample story (S-9.01)",
                                                  "- Sample story (S-9.02)"]


#: The delivery record the fixture's admission never writes and a real one
#: does: state/admission.py stamps `delivery.run` and `delivery.at`, and
#: record_base stamps `delivery.branch` and `delivery.base` — no
#: `merged_sha` in any of it, so the mark's boundary keeps the story apart.
_ADMITTED_DELIVERY = {"run": "run-1", "at": "2026-12-06T00:00:00Z",
                      "branch": "vsdd/c-1/S-9.01", "base": "0abc123"}


@pytest.mark.parametrize("fields", [
    {},
    {"delivery": _ADMITTED_DELIVERY},
    {"delivery": {"state": "ci_failed"}},
    {"position": "delivered"},
], ids=["no-delivery", "the-delivery-admission-writes", "a-stopped-delivery",
        "position-delivered"])
def test_orch921_a_descoped_story_without_a_recorded_merge_stands_apart(tmp_path, fields):
    """The boundary that keeps (ORCH-921): no recorded merge, and the mark
    sets the story apart as today. The descoped story's closure is
    parametrized over the shapes a real cycle leaves beside the mark — no
    delivery record, the delivery record an admission writes (run, at,
    branch, base, no merged_sha), a delivery that stopped, a delivered
    position without a recorded merge — and in each the boundary holds in
    the same words: the view's row and top key, the traceability check's
    named line, the packet's two lines, and the change log's line for the
    delivered story with the descoped story named apart after it (ORCH-771's
    ruling; a delivery record read as a merge, or the position read in
    merged_sha's place, un-set-aparts every ordinarily descoped story)."""
    root = _world(tmp_path, "a01")
    _story(root, OTHER, lists=(), cites=(), delivered=True)
    _descoped(root, STORY)
    if fields:
        _mark(root, STORY, fields)
    got = _readers(root, "a01")
    assert _row(got)["stories"] == [] and _row(got)["descoped"] == [STORY]
    assert _top_key(got) == [C1]
    assert _named(got["trace"]) == [f"{C1}: descoped with its story {STORY}: "
                                    "no story of the cycle delivered it"]
    assert got["packet_rows"] == [HEADING, f"- {C1}: descoped with its story {STORY}"]
    from vsdd.gates import release_files

    assert release_files.stories(root, CYCLE) == ["- Sample story (S-9.02)",
                                                  "- descoped: Sample story (S-9.01)"]


def test_r4_every_break_row_over_a_python_file_still_compiles():
    """A row of the unit's table of breaks measures its boundary only while
    the file with the row applied is still Python: a `new` that does not
    compile turns every test that imports the module red, the breaks tool
    reads that as held, and the row would hold for any slip of syntax
    (fix-descoped-contract-readers-r4-C1-1: row B28's `new` closed one
    parenthesis too many and held by that accident). For every row over a
    Python file: its `old` stands exactly once, and the file compiles with
    the row applied; a fault names the row."""
    table = json.loads(
        (Path(__file__).with_name("fix_descoped_contract_readers_breaks.json"))
        .read_text(encoding="utf-8"))
    tree = Path(__file__).resolve().parents[2]
    checked = 0
    for row in table:
        rel = row["file"]
        if not rel.endswith(".py"):
            continue
        inner = rel[len("next/"):] if rel.startswith("next/") else rel
        source = (tree / inner).read_text(encoding="utf-8")
        assert source.count(row["old"]) == 1, (row["id"], "its old does not stand exactly once")
        try:
            compile(source.replace(row["old"], row["new"]), rel, "exec")
        except SyntaxError as exc:
            raise AssertionError(
                f"{row['id']}: {rel} does not compile with the row applied: {exc}") from exc
        checked += 1
    assert checked, "the table holds no row over a Python file"


@pytest.mark.parametrize("form", ["a-fifo-beside-a-story-descoped-in-another-cycle",
                                  "a-link-to-a-fifo-beside-a-story-descoped-in-another-cycle"])
def test_r4_the_rows_mark_check_reads_the_packets_own_cycle_alone(tmp_path, form):
    """The row asks the view only where a story OF THE PACKET'S OWN CYCLE
    carries the descope's mark (fix-descoped-contract-readers-r4-C2-1: no
    test held that condition; read over every cycle, the row's lines stay
    the same and only the wait changes). S-9.03, a story of the other cycle
    c-0, carries the mark in its closure there with no recorded merge;
    S-9.01's closure in the judged cycle stands a FIFO (or a link to one);
    no story of the judged cycle is descoped. The whole release packet,
    built in a child bounded at twenty seconds, ends, holds the frame's line
    `the assessment step returned no assessment` and no fault line of a row
    and no heading of the row, and equals the packet of the same world with
    the closure sound: the base's packet, which reads no closure."""
    if not hasattr(os, "mkfifo"):
        pytest.skip("this platform has no os.mkfifo, so no FIFO is made")
    root = _r2_base_world(tmp_path, "r4own")
    _foreign_story_without_contracts(root, THIRD)
    _mark(root, THIRD, {"descoped": f"blocked.{THIRD}@{R2_OLD_CYCLE}", "state": "closed",
                        "closed": "2026-12-01T10:00:00Z"}, cycle=R2_OLD_CYCLE)
    from vsdd.state.catalogue import entries, story_descoped

    foreign = [one for one in entries(root, "story") if one.id == THIRD]
    assert foreign and story_descoped(root, foreign[0])  # the mark stands, in the other cycle
    from vsdd.state.cycles import closure_path

    path = closure_path(root, CYCLE, "story", STORY)
    sound = path.read_text(encoding="utf-8")
    if form.startswith("a-link-to-a-fifo"):
        backing = path.parent / "the-record-behind-the-link.fifo"
        os.mkfifo(backing)
        path.unlink()
        os.symlink(backing, path)
    else:
        path.unlink()
        os.mkfifo(path)
    lines = _packet_child(root)
    assert any(EMPTY_ASSESSMENT in one for one in lines)
    assert not any("could not be read" in one for one in lines)
    assert HEADING not in lines
    path.unlink()
    if form.startswith("a-link-to-a-fifo"):
        backing.unlink()
    path.write_text(sound, encoding="utf-8")
    assert lines == _release_packet(root, kind="release")


def test_r4_the_row_asks_the_view_only_where_a_story_of_the_cycle_carries_the_mark(
    tmp_path, monkeypatch
):
    """The row's early return is the ask's own gate: with no story of the
    packet's cycle carrying the descope's mark, the row never asks the
    coverage view — recorded here at the view's own door, a stand-in wrapped
    around the real one — and the packet keeps the frame's line. With the
    row's check taken out (the break's shape) the row asks the view unasked,
    and the recorded ask is the assertion that turns red: the wait the
    row's why speaks of is barred by the view's own guarded read, so the ask
    itself is what the check alone decides. A story of the cycle marked, the
    row asks once and answers the two lines (measured on the base e8c5f5a8,
    2026-12-07)."""
    root = _r2_base_world(tmp_path, "r4ask")
    from vsdd.state import catalogue

    asks: list[str] = []
    real = catalogue.coverage

    def watched(*args, **kwargs):
        asks.append("asked")
        return real(*args, **kwargs)

    monkeypatch.setattr(catalogue, "coverage", watched)
    assert _packet_rows(root, kind="release") == []
    assert asks == []  # no mark in the cycle: the view was never asked
    _descoped(root, STORY)
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", STORY,
                   lambda record: (record.pop("position", None),
                                   record.pop("delivery", None)))
    assert _packet_rows(root, kind="release") == [
        HEADING, f"- {C1}: descoped with its story {STORY}"]
    assert asks == ["asked"]  # the mark makes the row ask the view, once


def test_r4_the_rows_mark_check_counts_marks_of_the_packets_own_cycle_alone(
    tmp_path, monkeypatch
):
    """The mark the row's check reads is the packet's own cycle's: a story of
    another cycle may carry it (its closure read through the same guarded
    read), and the row still does not ask the view — the foreign mark alone
    must not open the ask. The break reads the mark over every cycle, where
    the ask happens and only the wait is spared by the view's own guard, so
    the recorded ask is the assertion that turns red. A mark of the packet's
    own cycle flips the check, and the row asks once and answers the two
    lines."""
    root = _r2_base_world(tmp_path, "r4ownm")
    _foreign_story_without_contracts(root, THIRD)
    _mark(root, THIRD, {"descoped": f"blocked.{THIRD}@{R2_OLD_CYCLE}", "state": "closed",
                        "closed": "2026-12-01T10:00:00Z"}, cycle=R2_OLD_CYCLE)
    from vsdd.state import catalogue

    asks: list[str] = []
    real = catalogue.coverage

    def watched(*args, **kwargs):
        asks.append("asked")
        return real(*args, **kwargs)

    monkeypatch.setattr(catalogue, "coverage", watched)
    assert _packet_rows(root, kind="release") == []
    assert asks == []  # the mark is another cycle's: the view was never asked
    _descoped(root, STORY)
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", STORY,
                   lambda record: (record.pop("position", None),
                                   record.pop("delivery", None)))
    assert _packet_rows(root, kind="release") == [
        HEADING, f"- {C1}: descoped with its story {STORY}"]
    assert asks == ["asked"]  # the cycle's own mark makes the row ask the view


# ------------------------------------------------------- ORCH-1052: the page
# The page of `vsdd list` says what the doors do (ruling of 01:15 on
# 2026-12-07, way (A), as its confirmation corrected it; the condition
# widened to the code's own by co-final-product-191-C2-1): an unknown kind
# is a usage error (exit 2), and no configuration fault is an error of the
# kinds whose statuses read only the store and its records — `list
# contract`, `list subsystem` and the rest — and a story that carries an
# `admitted_by` mark is admitted before any wave is read. The in-progress
# status of a story that no `admitted_by` mark admits is another matter as
# soon as the cycle's plan holds a wave that its closure does not mark
# closed, whether or not that wave lists the story:
# state/admission.py::admissible reaches state/hub.py::wave_closed, whose
# `_config_or_none` loads .factory/factory.toml, so there `list story`
# answers a configuration that does not load with the configuration's own
# error, exit 2. `vsdd status` is the command that names such a
# configuration, and a configuration that is absent is the dispatcher's
# refusal for every command that needs an initialised project. Measured on the base 434b7bcb through the real
# launcher, bin/vsdd, on 2026-12-07: with .factory/factory.toml that is no
# TOML ('[[[ broken'), and with one that holds an unknown section and no
# schema key, `vsdd list contract`, `vsdd list subsystem` and
# `vsdd coverage` answered exit 0 with rows byte for byte the sound world's,
# plain and --json alike, and so did `vsdd list story` in a world whose
# stories carry the mark, while `vsdd status` on the same worlds said the
# configuration does not load; in the world without any mark `vsdd list
# story` answered exit 2 with the configuration's own error and the other
# three stayed at exit 0. With the configuration absent each command
# answered the dispatcher's refusal, exit 2.

_PAGE_KNOWS_ONLY_THE_UNKNOWN_KIND = "An unknown kind is a usage error (exit 2)"
_PAGE_WITHDRAWN_PROMISE = "a configuration fault is a usage error"
_PAGE_ONLY_THE_STORE_KINDS = "answered as a sound one by every kind whose statuses read only the store"
_PAGE_STORY_READS_THE_HUB = "reads the configuration to learn whether the project is a hub"
_PAGE_STORY_CONFIG_ERROR = "answers the configuration's own error, exit 2"
_PAGE_ABSENT_NEEDS_INITIALISED = "as for every command that needs an initialised project"


def _world_unadmitted(tmp_path, name, contracts=(C1,)):
    """The world of ``_world`` without any admission mark: no closure
    carries `admitted_by`, so the in-progress status of each story goes
    through the admission predicate as soon as the cycle's plan holds a
    wave that its closure does not mark closed — whether or not that wave
    lists the story — and the hub's wave read loads
    .factory/factory.toml (state/admission.py::admissible ->
    state/hub.py::wave_closed)."""
    root = sbp.make(tmp_path / name)
    ns = SimpleNamespace(root=root, cycle=CYCLE)
    for one in contracts:
        rp.write_contract(ns, one)
    sbp.plan_waves(root, {WAVE: [STORY, OTHER]})
    return root


@pytest.mark.parametrize("argv", [
    ("list", "story"),
    ("list", "contract"),
    ("list", "subsystem"),
    ("coverage",),
], ids=["list-story", "list-contract", "list-subsystem", "coverage"])
def test_orch1052_the_doors_answer_a_configuration_that_does_not_load_as_a_sound_one(
    tmp_path, argv
):
    """The page and the door agree (ORCH-1052) where the stories carry an
    ``admitted_by`` mark: the page promises a usage error of an unknown kind
    alone and no configuration fault of this command, and the door answers a
    configuration that does not load as it answers a sound one — exit 0 with
    the sound world's rows, plain and ``--json`` alike, for a
    ``factory.toml`` that is no TOML and for one that holds an unknown
    section and no schema key. With no configuration at all the door answers
    the dispatcher's refusal, exit 2; the world without the mark, where
    ``list story`` reads the configuration, is the next test's."""
    folded = " ".join(
        design_path("commands/list.md").read_text(encoding="utf-8").split())
    assert _PAGE_KNOWS_ONLY_THE_UNKNOWN_KIND in folded
    assert _PAGE_WITHDRAWN_PROMISE not in folded
    root = _world(tmp_path, "cfgf")
    config = root / ".factory" / "factory.toml"
    sound_json = _door(root, *argv, as_json=True)
    sound_text = _door(root, *argv, as_json=False)
    assert sound_json[0] == 0 and sound_text[0] == 0
    for form, text in (("no TOML", "[[[ broken"),
                       ("an unknown section and no schema key",
                        "[stray-section]\nflag = 1\n")):
        config.write_text(text, encoding="utf-8")
        code, view, err = _door(root, *argv, as_json=True)
        assert code == 0, (form, view, err)
        assert view == sound_json[1], form  # the rows of a sound project
        code_plain, plain, err_plain = _door(root, *argv, as_json=False)
        assert code_plain == 0, (form, plain, err_plain)
        assert plain == sound_text[1], form
    config.unlink()  # no configuration at all: the dispatcher's refusal
    code, out, err = _door(root, *argv, as_json=False)
    assert code == 2, (out, err)
    assert "this is not an initialised vsdd-factory project" in out + err


def test_orch1052_a_story_waiting_in_the_wave_answers_the_configurations_own_error(
    tmp_path,
):
    """The confirmation's world (ORCH-1052): no story of the plan's open
    wave carries an ``admitted_by`` mark, so ``list story``'s in-progress
    row reads the configuration through the hub's wave read
    (state/hub.py::wave_closed), and the door answers a configuration that
    does not load with the configuration's own error, exit 2 — ``invalid
    TOML`` for one that is no TOML, ``the schema key is missing (must be
    1)`` for one that holds an unknown section and no schema key (measured
    on the mark a350de22, played on the base 434b7bcb) — while the kinds
    whose statuses read only the store and its records, ``list contract``,
    ``list subsystem`` and ``coverage``, answer exit 0 with the sound
    world's rows in the same worlds. The page says both halves and names the
    kinds and the story's path, and its clause for an absent configuration
    holds it for every command that needs an initialised project."""
    folded = " ".join(
        design_path("commands/list.md").read_text(encoding="utf-8").split())
    assert _PAGE_ONLY_THE_STORE_KINDS in folded
    assert _PAGE_STORY_READS_THE_HUB in folded
    assert _PAGE_STORY_CONFIG_ERROR in folded
    assert _PAGE_ABSENT_NEEDS_INITIALISED in folded
    root = _world_unadmitted(tmp_path, "cfgw")
    config = root / ".factory" / "factory.toml"
    kinds = (("list", "contract"), ("list", "subsystem"), ("coverage",))
    sound_story = _door(root, "list", "story", as_json=True)
    assert sound_story[0] == 0  # the sound world's own answer
    sound_rows = {argv: _door(root, *argv, as_json=True) for argv in kinds}
    assert all(code == 0 for code, _view, _err in sound_rows.values())
    for form, text, fragment in (
        ("no TOML", "[[[ broken", "invalid TOML"),
        ("an unknown section and no schema key", "[stray-section]\nflag = 1\n",
         "the schema key is missing (must be 1)"),
    ):
        config.write_text(text, encoding="utf-8")
        code, out, err = _door(root, "list", "story", as_json=False)
        assert code == 2, (form, out, err)
        assert fragment in out + err, (form, out, err)  # the configuration's own text
        for argv in kinds:
            code, view, err = _door(root, *argv, as_json=True)
            assert code == 0, (form, argv, view, err)
            assert view == sound_rows[argv][1], (form, argv)  # the sound world's rows


def test_orch1052_an_open_wave_that_lists_another_story_still_reads_the_configuration(
    tmp_path,
):
    """The page's wider half (ORCH-1052, co-final-product-191-C2-1): the
    configuration is read for a story no ``admitted_by`` mark admits as
    soon as the cycle's plan holds a wave that its closure does not mark
    closed, whether or not that wave lists the story — so a wave that
    lists another story only (``S-9.99``, no story file behind it) still
    puts ``list story`` on the hub's wave read, and the door answers the
    configuration's own error, exit 2: ``invalid TOML`` for one that is no
    TOML, ``the schema key is missing (must be 1)`` for one that holds an
    unknown section and no schema key, while the sound world's own answer
    is exit 0 with the story ``draft`` — the row measured ``S-9.01  draft
    Sample story`` on the base 841177c3, 2026-12-08. The break that spares
    every wave the story is not listed by (row B01 of
    co_final_product_317_breaks.json) turns the two exit-2 answers exit 0
    and is red here."""
    folded = " ".join(
        design_path("commands/list.md").read_text(encoding="utf-8").split())
    assert _PAGE_ONLY_THE_STORE_KINDS in folded
    assert _PAGE_STORY_READS_THE_HUB in folded
    assert _PAGE_STORY_CONFIG_ERROR in folded
    root = sbp.make(tmp_path / "cfpa")
    ns = SimpleNamespace(root=root, cycle=CYCLE)
    for one in (C1,):
        rp.write_contract(ns, one)
    sbp.plan_waves(root, {WAVE: ["S-9.99"]})
    config = root / ".factory" / "factory.toml"
    code, out, err = _door(root, "list", "story", as_json=False)
    assert code == 0, (out, err)  # the sound world's own answer
    assert STORY in out and "draft" in out, out
    for form, text, fragment in (
        ("no TOML", "[[[ broken", "invalid TOML"),
        ("an unknown section and no schema key", "[stray-section]\nflag = 1\n",
         "the schema key is missing (must be 1)"),
    ):
        config.write_text(text, encoding="utf-8")
        code, out, err = _door(root, "list", "story", as_json=False)
        assert code == 2, (form, out, err)
        assert fragment in out + err, (form, out, err)  # the configuration's own text


def test_orch1052_a_closed_wave_that_lists_the_story_spares_the_configuration(
    tmp_path,
):
    """The page's other end (ORCH-1052, co-final-product-191-C2-1): the
    wave's own closed closure answers the admission predicate's question
    before the hub's wave read is reached, so a cycle whose only wave is
    marked closed keeps ``list story`` at exit 0 with the sound world's
    rows for every configuration that does not load, though the wave lists
    the story — the configuration is read only while the cycle's plan
    holds a wave that its closure does not mark closed, whether or not
    that wave lists the story, and here none is left (measured on the base
    841177c3, 2026-12-08: the sound row ``S-9.01  ready  Sample story``).
    The break that drops the closure's ``closed`` check (row B02 of
    co_final_product_317_breaks.json) sends every configuration to the hub
    and turns both answers exit 2, red here."""
    root = sbp.make(tmp_path / "cfpb")
    ns = SimpleNamespace(root=root, cycle=CYCLE)
    for one in (C1,):
        rp.write_contract(ns, one)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.wave_closed(root, WAVE)
    config = root / ".factory" / "factory.toml"
    sound = _door(root, "list", "story", as_json=False)
    assert sound[0] == 0, sound  # the sound world's own answer
    assert STORY in sound[1] and "ready" in sound[1], sound
    for form, text in (
        ("no TOML", "[[[ broken"),
        ("an unknown section and no schema key", "[stray-section]\nflag = 1\n"),
    ):
        config.write_text(text, encoding="utf-8")
        code, out, err = _door(root, "list", "story", as_json=False)
        assert (code, out, err) == sound, (form, out, err)  # the sound world's rows


@pytest.mark.parametrize("form", ["a-5000-digit-integer", "nested-beyond-the-parser"])
def test_r5_the_views_own_catch_takes_the_bare_fault_the_store_lifts(
    tmp_path, monkeypatch, form
):
    """The view's own catch is a second layer that holds where the store's
    wrap is lifted: with a stand-in on ``vsdd.state.cycles.closure_read``
    (the name the view imports at its read) raising the bare fault — the
    plain ``ValueError`` of the int-digit limit, the ``RecursionError`` of a
    nesting the parser cannot climb — ``story_descoped`` answers ``False``
    through its own two quiet limbs, the view's promise kept: a closure the
    view cannot read says nothing of a descope. While the store's wrap
    stands (state/store.py::read_record) the limbs are never reached — the
    store folds both faults into ``StoreCorrupt`` one layer before the
    catch. With one limb taken out (the rows B31 and B32 of the table of
    breaks, the catalogue form the rows B13 and B15 held on the base
    e8c5f5a8), the bare fault rises out of the view's function and the red
    is this test's no-fault assertion (the report's plays p2, p3, p5 and
    p6, measured on the base e8c5f5a8, 2026-12-07)."""
    root = _r2_base_world(tmp_path, "r5lift")
    from vsdd.state import catalogue
    from vsdd.state import cycles as cycles_module

    faults = {
        "a-5000-digit-integer": ValueError(
            "Exceeds the limit (4300 digits) for integer string conversion"),
        "nested-beyond-the-parser": RecursionError(
            "maximum recursion depth exceeded while decoding a JSON array"),
    }
    story = next(one for one in catalogue.entries(root, "story")
                 if one.id == STORY)

    def bare_fault(*args, **kwargs):
        raise faults[form]

    monkeypatch.setattr(cycles_module, "closure_read", bare_fault)
    answer = None
    risen = None
    try:
        answer = catalogue.story_descoped(root, story)
    except Exception as exc:  # the break: the limb is out, the fault rises
        risen = exc
    assert risen is None, risen
    assert answer is False, answer


def test_r5_the_views_own_guard_turns_a_fifo_away_before_any_read(
    tmp_path, monkeypatch
):
    """The view's regular-file guard is the second layer's other half: a
    FIFO with a silent writer held by the test stands where the listing
    story's closure lives, and a stand-in on
    ``vsdd.state.cycles.closure_read`` records whether the read is asked —
    it is asked never: the guard turns the record away before any read, the
    view answers ``False``, and no read waits on the writer that never
    writes. While the store's fstat guard stands
    (state/store.py::read_record) the guard is never reached on the tree as
    it stands — the store refuses what is no regular file one layer further
    out, which is why no unbroken world reaches it. With the guard out
    (the row B33 of the table of breaks, the catalogue form the row B19
    held on the base e8c5f5a8), the read is asked — the store's fstat guard
    then refuses the FIFO and the view's catch keeps the answer ``False`` —
    so the red is this test's recorded ask, not a wait (the report's
    writer-world play, measured on the base e8c5f5a8, 2026-12-07)."""
    if not hasattr(os, "mkfifo"):
        pytest.skip("this platform has no os.mkfifo, so no FIFO is made")
    root = _r2_base_world(tmp_path, "r5fifo")
    from vsdd.state import catalogue
    from vsdd.state import cycles as cycles_module
    from vsdd.state.cycles import closure_path
    from vsdd.state.cycles import closure_read as real_read

    path = closure_path(root, CYCLE, "story", STORY)
    path.unlink()
    os.mkfifo(path)
    held = os.open(path, os.O_RDWR | os.O_NONBLOCK)  # the silent writer
    try:
        asks = []

        def recording(*args, **kwargs):
            asks.append(args)
            return real_read(*args, **kwargs)

        monkeypatch.setattr(cycles_module, "closure_read", recording)
        story = next(one for one in catalogue.entries(root, "story")
                     if one.id == STORY)
        assert catalogue.story_descoped(root, story) is False
        assert asks == [], asks
    finally:
        os.close(held)


def test_the_remedy_names_the_folder_above_the_record(tmp_path):
    """ORCH-1140: where the fault is the folder above the record — the
    cycle's units folder with no access, or a file standing in the place
    of ``.factory/cycles`` (the report of co-final-product-174) — the
    record named cannot be repaired or removed until the folder is, so
    the remedy names the folder as well, at the doors' answers too
    (measured on the base cbde78a2: the doors answered the shorter
    remedy, without the folder's words, 2026-12-09)."""
    from vsdd.state.cmd_list import UNREADABLE_REMEDY

    assert "or the folder above it where the fault names one" \
        in UNREADABLE_REMEDY
    root, _path = _damaged_world(tmp_path, "foldremedy")
    code, out, _err = _door(root, "list", "story", as_json=False)
    assert code == 1, out
    assert "or the folder above it where the fault names one" in out, out
    assert "vsdd status lists what the project cannot read" in out, out
    code_json, out_json, _err = _door(root, "coverage", as_json=True)
    assert code_json == 1
    answer = json.loads(out_json)
    assert answer["ok"] is False and "remedy" in answer, answer
    assert "or the folder above it where the fault names one" \
        in answer["remedy"], answer
    assert "vsdd status lists what the project cannot read" \
        in answer["remedy"], answer
