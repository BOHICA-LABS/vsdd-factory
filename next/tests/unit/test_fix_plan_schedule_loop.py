"""The plan workflow's schedule loop, the gate half of the round
fix-plan-schedule-loop (ORCH-577, ORCH-578).

Two seams:

- ORCH-577, the guard: on a project whose lacks no chore meets, the whole-plan
  measure answers one ``P-READY:no_chore`` finding a lack, and each finding's
  title says what meets the lack - the kind's word ``chore``, the epic ``E-0``
  and the lack's method of ``gates.planlib.READINESS``, read from ``planlib``,
  never retyped. This holds before the round: the plan workflow's outline and
  write steps now carry these titles, so the gate keeping them whole is what
  the script's words stand on.
- ORCH-578, the one gate change: the ``--story`` measure's metrics gain
  ``plan_findings`` - the whole-plan findings that still stand, each as its key
  and title, at most 20, in the gate's order. Advisory: the story's pass, its
  findings and its failures are what they were; the whole-plan measure gains
  nothing.
"""
from pathlib import Path

import pytest

from tests.unit import gate_plan_project as gp
from tests.unit._repo import set_keys
from vsdd.gates import gate_plan
from vsdd.gates import planlib as PL


def _lacking(tmp_path):
    """A project whose scaffold and harness lacks no chore meets."""
    root = gp.project(tmp_path)
    set_keys(root, "paths", source=["gone/**"])
    set_keys(root, "commands", test="", test_report="")
    return root


def _plan_run(root) -> str:
    from vsdd.state.locks import run_begin

    record = run_begin(root, scope="plan", workflow="plan", subject="",
                       session=gp.SESSION, cycle="c-1")
    assert record["ok"] is True, record
    begun = record["run"]
    return str(begun["id"] if isinstance(begun, dict) else begun)


def _ready(findings) -> dict:
    return {one["key"]: one["title"] for one in findings
            if one["key"].startswith("P-READY")}


# --------------------------------------------------------------------------- ORCH-577

def test_every_lack_reads_one_finding_whose_title_says_what_meets_it(tmp_path):
    """The guard the script's sentences stand on: one P-READY:no_chore finding
    a lack, its key ending with the lack's word, its title holding the chore
    kind, the epic E-0 and the method planlib.READINESS gives the lack."""
    root = _lacking(tmp_path)
    passed, findings, failures, metrics = gate_plan.evaluate(root, "c-1")
    by_key = {one["key"]: one for one in findings}
    for lack in metrics["lacks"]:
        mine = [key for key in by_key
                if key.startswith("P-READY:no_chore") and key.endswith(lack)]
        assert len(mine) == 1, (lack, sorted(by_key))
        title = by_key[mine[0]]["title"]
        assert "chore story" in title, title
        assert "E-0" in title, title
        method = PL.READINESS[lack]
        assert method in title, title


# --------------------------------------------------------------------------- ORCH-578

def test_the_story_measure_reports_the_whole_plan_findings(tmp_path):
    """On a plan whose lacks no chore meets the --story measure passes as
    before and its metrics name the whole-plan findings that still stand,
    key and title, as the whole-plan measure answers them."""
    root = _lacking(tmp_path)
    run = _plan_run(root)
    result = gate_plan.measure_story(root, "S-1.01", run)
    assert result["passed"] is True, result["failures"]
    assert result["findings"] == []
    assert result["failures"] == []
    plan_findings = result["metrics"]["plan_findings"]
    assert plan_findings == [{"key": one["key"], "title": one["title"]}
                             for one in _whole(root)]
    assert set(plan_findings[0]) == {"key", "title"}


def _whole(root):
    _passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    return findings


def test_the_answer_still_validates_against_the_gate_result_schema(tmp_path):
    root = _lacking(tmp_path)
    run = _plan_run(root)
    result = gate_plan.measure_story(root, "S-1.01", run)
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    assert not validate(result, schema_of("gate-result"), _registry())


def test_a_met_lack_leaves_the_plan_findings_but_stays_in_lacks(tmp_path):
    """With the harness chore written the harness key is gone from
    plan_findings, while metrics.lacks still names what the project lacks."""
    root = _lacking(tmp_path)
    gp.write_story(root, "S-0.01", gp.story_md("S-0.01", kind="chore", contracts=[]).replace(
        "kind: chore", "kind: chore\nimpl_method: toolchain", 1))
    run = _plan_run(root)
    result = gate_plan.measure_story(root, "S-1.01", run)
    assert result["passed"] is True, result["failures"]
    keys = {one["key"] for one in result["metrics"]["plan_findings"]}
    assert "P-READY:no_chore:lack: harness" not in keys
    assert "P-READY:no_chore:lack: scaffold" in keys
    assert result["metrics"]["lacks"] == ["scaffold", "harness"]


def test_the_whole_plan_measure_gains_nothing(tmp_path):
    root = _lacking(tmp_path)
    _passed, _findings, _failures, metrics = gate_plan.evaluate(root, "c-1")
    assert "plan_findings" not in metrics


def test_plan_findings_are_cut_to_twenty_in_the_gate_s_order(tmp_path, monkeypatch):
    """More than 20 whole-plan findings are cut to the first 20 of the gate's
    order, shown on a stand-in list."""
    root = _lacking(tmp_path)
    stubs = [{"key": f"P-STUB:row:{i:02d}", "title": f"row {i}"} for i in range(25)]
    monkeypatch.setattr(gate_plan, "evaluate",
                        lambda *a, **k: (True, stubs, [], {"lacks": []}))
    run = _plan_run(root)
    result = gate_plan.measure_story(root, "S-1.01", run)
    listed = result["metrics"]["plan_findings"]
    assert [one["key"] for one in listed] == [one["key"] for one in stubs[:20]]
    assert all(one["key"] != "P-STUB:row:20" for one in listed)


def test_plan_findings_leaves_out_what_the_wall_holds(tmp_path):
    """On a scheduled plan whose one wave's scenario is unwritten the story
    measure's metrics.plan_findings keeps the unwalled findings that still
    stand (the P-READY rows) and leaves out what the wall holds from the
    story's fixer - the P-SCEN row, whose location the tool's wall predicate
    reads as a path under .factory/holdout (fix-plan-schedule-loop-C1-2)."""
    root = _lacking(tmp_path)
    from vsdd.state.cycles import closure_update

    closure_update(root, "c-1", "plan", "", lambda record: record.update(
        waves={"W-01": ["S-1.01"]}))
    whole = {one["key"]: one for one in _whole(root)}
    walled = [key for key in whole if ".factory/holdout" in key]
    assert walled, sorted(whole)
    run = _plan_run(root)
    result = gate_plan.measure_story(root, "S-1.01", run)
    listed = {one["key"] for one in result["metrics"]["plan_findings"]}
    assert "P-READY:no_chore:lack: harness" in listed, sorted(listed)
    assert "P-READY:no_chore:lack: harness" in whole, sorted(whole)
    assert not (set(walled) & listed), sorted(set(walled) & listed)


# --------------------------------------------------------------------------- ORCH-615, ORCH-635
# One definition of what the plan gate cannot read in a story's criteria
# (vsdd.state.artifacts.criteria_unread): the story's own gate refuses by it
# (the story scope alone, P-CITE:no_criterion), a parenthesis piece that is no
# contract id is no unknown contract (P-CITE:not_an_id), and `vsdd validate`
# says the sentence and refuses nothing. The heading forms below are the three
# the real legs wrote (r2-corpus/stories/_must-refuse/), with the builders'
# contract id.

LEG_FORMS = (
    "### BC-1.01.001: the contract is implemented, with the guard",
    "### BC-1.01.001: the contract is implemented",
    "### The contract is implemented (BC-1.01.001)",
)


def _story_leg_md(story: str, heading: str, *, kind: str = "feature", contract: str = gp.CONTRACT) -> str:
    """One valid story file whose criteria are list lines under a heading that
    is no `### AC-<N>` heading (the brownfield leg's S-1.01 as first written);
    an empty ``heading`` gives the greenfield leg's S-5.02 form, criteria under
    no heading at all."""
    cited = f" [{contract}]" if contract else " []"
    return (
        "---\n"
        f"id: {story}\n"
        "title: The story as the leg wrote it\n"
        "status: draft\n"
        "cycle: c-1\n"
        f"kind: {kind}\n"
        "priority: P1\n"
        "criticality: high\n"
        "points: 2\n"
        f"contracts:{cited}\n"
        "---\n"
        "## Acceptance criteria\n"
        "\n"
        + (f"{heading}\n" if heading else "")
        + "\n"
        "- AC1: The observable behaviour holds, and the case is covered.\n"
        "- AC2: The empty case raises, in the same curated guard style.\n"
    )


def test_the_legs_heading_forms_fail_the_story_gate_with_the_form(tmp_path):
    """Each form the twin legs wrote passes `vsdd validate` and its own plan
    gate today; after the round the story's own gate refuses it with ONE
    finding P-CITE:no_criterion, titled with the story and the form."""
    for number, form in enumerate(LEG_FORMS):
        case = tmp_path / f"case{number}"
        case.mkdir()
        root = _lacking(case)
        gp.write_story(root, "S-1.01", _story_leg_md("S-1.01", form))
        run = _plan_run(root)
        result = gate_plan.measure_story(root, "S-1.01", run)
        assert result["passed"] is False, (form, result["failures"])
        mine = [one for one in result["findings"] if one["key"].startswith("P-CITE:no_criterion")]
        assert len(mine) == 1, (form, result["findings"])
        title = mine[0]["title"]
        assert title.startswith("S-1.01: "), title
        assert "### AC-<N> (BC-1.01.001)" in title, title
        # The whole-plan measure gains no failure by the key: no P-CITE row of
        # it rides in the advisory list either.
        assert [one["key"] for one in result["metrics"]["plan_findings"]
                if one["key"].startswith("P-CITE:no_criterion")] == []


def test_the_repaired_story_passes_its_own_gate(tmp_path):
    """With the criteria under `### AC-<N> (<contract>)` headings the same
    story passes: the definition answers nothing."""
    root = _lacking(tmp_path)
    repaired = gp.story_md("S-1.01", title="The story, repaired")
    gp.write_story(root, "S-1.01", repaired)
    run = _plan_run(root)
    result = gate_plan.measure_story(root, "S-1.01", run)
    assert result["passed"] is True, result["failures"]
    assert result["findings"] == []


def test_a_chore_without_a_tests_stage_passes(tmp_path):
    """A chore that holds no criterion heading passes its own gate, with no
    contract listed and with one listed: the definition holds no kind without
    a tests stage to the form."""
    for number, contract in enumerate(([], [gp.CONTRACT])):
        case = tmp_path / f"case{number}"
        case.mkdir()
        root = _lacking(case)
        listed = gp.story_md("S-1.01", kind="chore", contracts=contract).replace(
            "### AC-1 (BC-1.01.001)\nThe contract is implemented.",
            "The chore is described.").replace(
            "### AC-1\nSomething observable changes.",
            "The chore is described.")
        gp.write_story(root, "S-1.01", listed)
        result = gate_plan.measure_story(root, "S-1.01", _plan_run(root))
        assert result["passed"] is True, (contract, result["failures"])
        assert [one for one in result["findings"] if "P-CITE" in one["key"]] == []


def test_a_story_listing_two_contracts_and_citing_one_passes(tmp_path):
    """A story whose `contracts` list two ids and whose one criterion heading
    cites one of them passes its own gate (no_criterion is no rule that every
    listed contract is cited at the story's gate)."""
    from tests.unit.state_fixtures import approve_spec, spec_file

    root = _lacking(tmp_path)
    second = gp.CONTRACT_MD.replace("BC-1.01.001", "BC-1.02.001")
    spec_file(root, ".factory/specs/product/contracts/1.02/BC-1.02.001.md", second)
    approve_spec(root, "c-1")
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", contracts=[gp.CONTRACT, "BC-1.02.001"]))
    run = _plan_run(root)
    result = gate_plan.measure_story(root, "S-1.01", run)
    assert result["passed"] is True, result["failures"]
    assert [one for one in result["findings"] if "P-CITE" in one["key"]] == []


def test_the_whole_plan_titles_the_listing_story(tmp_path):
    """On the whole-plan measure P-COVER's key, location, owner and category
    stay; its title names the listing story, its file and the form. The story
    scope alone carries P-CITE:no_criterion."""
    root = _lacking(tmp_path)
    gp.write_story(root, "S-1.01", _story_leg_md("S-1.01", LEG_FORMS[0]))
    passed, findings, failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False and failures
    cover = [one for one in findings if one["key"].startswith("P-COVER:uncovered")]
    assert len(cover) == 1, findings
    assert cover[0]["key"] == f"P-COVER:uncovered:{gp.CONTRACT_REL}"
    assert cover[0]["location"]["path"] == gp.CONTRACT_REL
    title = cover[0]["title"]
    assert title.startswith("the contract BC-1.01.001 of the delta has no covering criterion: ")
    assert "S-1.01 lists it" in title, title
    assert ".factory/stories/E-1/S-1.01.md" in title, title
    assert "### AC-<N> (BC-1.01.001)" in title, title
    assert [one for one in findings if one["key"].startswith("P-CITE:no_criterion")] == []


def test_validate_says_criterion_unread_and_refuses_nothing(tmp_path):
    """`vsdd validate` reports the definition's sentence as a warning of the
    story's file, exit 0 and `ok` true, and the write judge's own answer for
    the file stays empty as before."""
    import json
    import subprocess
    from vsdd.config import loads as config_loads
    from vsdd.state import artifacts

    bin_launcher = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"

    root = _lacking(tmp_path)
    text = _story_leg_md("S-1.01", LEG_FORMS[0])
    gp.write_story(root, "S-1.01", text)
    proc = subprocess.run(
        [str(bin_launcher), "-C", str(root), "validate", "--json"],
        capture_output=True, text=True,
    )
    code, out, err = proc.returncode, proc.stdout, proc.stderr
    assert code == 0, out + err
    payload = json.loads(out)
    assert payload["ok"] is True
    mine = [p for p in payload["problems"] if p["code"] == "criterion_unread"]
    assert len(mine) == 1, payload["problems"]
    assert mine[0]["path"] == ".factory/stories/E-1/S-1.01.md"
    assert mine[0]["severity"] == "warning"
    # the same sentence the story gate's finding carries, without its title
    run = _plan_run(root)
    result = gate_plan.measure_story(root, "S-1.01", run)
    gate_sentence = [one["title"] for one in result["findings"]
                     if one["key"].startswith("P-CITE:no_criterion")][0]
    # the gate's title carries the story's prefix and the same sentence; the
    # schema cuts a title at 160 characters, the warning's message stands whole
    assert gate_sentence == f"S-1.01: {mine[0]['message']}"[:160]
    # the write judge's per-file answer: empty as before the round
    assert artifacts.check_text(
        ".factory/stories/E-1/S-1.01.md", text, config=config_loads("schema = 1\n")) == []


# ORCH-635: the parenthesis holds contract ids and nothing else.


def test_the_legs_remark_heading_is_no_unknown_contract(tmp_path):
    """The greenfield leg's heading, two pieces that are no contract id: the
    story gate answers two P-CITE:not_an_id findings, each title holding the
    heading, and no P-CITE:unknown_contract."""
    root = _lacking(tmp_path)
    remark = gp.story_md("S-1.01", contracts=[]).replace(
        "### AC-1", "### AC-1 (traceability: CR-001 pyproject homepage, no contract clause)")
    gp.write_story(root, "S-1.01", remark)
    run = _plan_run(root)
    result = gate_plan.measure_story(root, "S-1.01", run)
    assert result["passed"] is False, result["failures"]
    keys = [one["key"] for one in result["findings"]]
    assert len([k for k in keys if k.startswith("P-CITE:not_an_id")]) == 2, keys
    assert len([k for k in keys if k.startswith("P-CITE:unknown_contract")]) == 0, keys
    for one in result["findings"]:
        assert "### AC-1" in one["title"], one["title"]


def test_a_real_id_beside_a_remark_reads_the_id(tmp_path):
    """A heading that cites a real id beside a remark: the id is read (the
    unknown-contract answer stands as landed) and the remark is the one
    not_an_id finding."""
    root = _lacking(tmp_path)
    mixed = gp.story_md("S-1.01", contracts=[]).replace(
        "### AC-1", "### AC-1 (BC-9.99.001, a remark)")
    gp.write_story(root, "S-1.01", mixed)
    run = _plan_run(root)
    result = gate_plan.measure_story(root, "S-1.01", run)
    keys = sorted(one["key"] for one in result["findings"])
    assert len([k for k in keys if k.startswith("P-CITE:not_an_id")]) == 1, keys
    assert len([k for k in keys if k.startswith("P-CITE:unknown_contract")]) == 1, keys
    assert result["passed"] is False, result["failures"]


def test_the_bare_form_is_admitted(tmp_path):
    """A feature story with `contracts: []` and one `### AC-1` heading alone
    is admitted on a fast route of a feature run: the definition answers
    nothing and the gate passes."""
    root = _lacking(tmp_path)
    bare = gp.story_md("S-1.01", cycle="c-feat-1", contracts=[])
    gp.write_story(root, "S-1.01", bare)
    run = gp.feature_run(root, "trivial")
    result = gate_plan.measure_story(root, "S-1.01", run)
    assert result["passed"] is True, result["failures"]
    assert result["findings"] == []
    assert result["unit"] is not None


def _launcher():
    return Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"


def test_the_unlisted_form_warns_at_validate_and_fails_at_its_gate(tmp_path):
    """ORCH-615, the unlisted form (the greenfield leg's S-5.02): a feature
    story with `contracts: []` and its criteria under no heading at all is
    refused by its own gate with ONE P-CITE:no_criterion whose title names the
    bare form, and `vsdd validate --json` says the same sentence as a warning,
    exit 0 and `ok` true."""
    import json
    import subprocess

    root = _lacking(tmp_path)
    gp.write_story(root, "S-1.01", _story_leg_md("S-1.01", "", contract=""))
    run = _plan_run(root)
    result = gate_plan.measure_story(root, "S-1.01", run)
    assert result["passed"] is False, result["failures"]
    mine = [one for one in result["findings"] if one["key"].startswith("P-CITE:no_criterion")]
    assert len(mine) == 1, result["findings"]
    title = mine[0]["title"]
    assert title.startswith("S-1.01: "), title
    assert "traces to no contract" in title, title
    assert "`### AC-<N>` alone" in title, title
    proc = subprocess.run(
        [str(_launcher()), "-C", str(root), "validate", "--json"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    mine = [p for p in payload["problems"] if p["code"] == "criterion_unread"]
    assert len(mine) == 1, payload["problems"]
    assert mine[0]["severity"] == "warning"
    assert "traces to no contract" in mine[0]["message"], mine[0]
    assert "`### AC-<N>` alone" in mine[0]["message"], mine[0]


def test_a_chore_without_a_heading_warns_nothing_at_validate(tmp_path):
    """ORCH-615: the definition holds no kind without a tests stage to the
    form, so a chore with no criterion heading draws no criterion_unread
    answer at `vsdd validate`, with no contract listed and with one listed."""
    import json
    import subprocess

    for number, contract in enumerate(([], [gp.CONTRACT])):
        case = tmp_path / f"case{number}"
        case.mkdir()
        root = _lacking(case)
        chore = gp.story_md("S-1.01", kind="chore", contracts=contract).replace(
            "### AC-1 (BC-1.01.001)\nThe contract is implemented.",
            "The chore is described.").replace(
            "### AC-1\nSomething observable changes.",
            "The chore is described.")
        gp.write_story(root, "S-1.01", chore)
        proc = subprocess.run(
            [str(_launcher()), "-C", str(root), "validate", "--json"],
            capture_output=True, text=True,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        payload = json.loads(proc.stdout)
        assert payload["ok"] is True
        mine = [p for p in payload["problems"] if p["code"] == "criterion_unread"]
        assert mine == [], (contract, payload["problems"])


def test_validate_says_not_an_id_piece_by_piece(tmp_path):
    """ORCH-635 at `vsdd validate`: the leg's remark story answers two
    criterion_unread warnings, one a piece of the parenthesis, each naming its
    piece and the bare `### AC-1` form, with exit 0 and `ok` true."""
    import json
    import subprocess

    root = _lacking(tmp_path)
    remark = gp.story_md("S-1.01", contracts=[]).replace(
        "### AC-1", "### AC-1 (traceability: CR-001 pyproject homepage, no contract clause)")
    gp.write_story(root, "S-1.01", remark)
    proc = subprocess.run(
        [str(_launcher()), "-C", str(root), "validate", "--json"],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    mine = [p for p in payload["problems"] if p["code"] == "criterion_unread"]
    assert len(mine) == 2, payload["problems"]
    pieces = ("traceability: CR-001 pyproject homepage", "no contract clause")
    for piece in pieces:
        named = [p for p in mine if f'"{piece}"' in p["message"]]
        assert len(named) == 1, (piece, mine)
        assert "`### AC-1` alone" in named[0]["message"], named[0]


def test_a_string_contracts_is_one_id_in_the_sentence(tmp_path):
    """r2-C1-4: a `contracts` given as one string is read as one id, not as a
    list of its characters: the no_criterion sentence carries the id whole."""
    root = _lacking(tmp_path)
    text = _story_leg_md("S-1.01", LEG_FORMS[0], contract="").replace(
        "contracts: []", "contracts: BC-1.01.001")
    gp.write_story(root, "S-1.01", text)
    result = gate_plan.measure_story(root, "S-1.01", _plan_run(root))
    assert result["passed"] is False, result["failures"]
    mine = [one for one in result["findings"] if one["key"].startswith("P-CITE:no_criterion")]
    assert len(mine) == 1, result["findings"]
    title = mine[0]["title"]
    assert "the story lists BC-1.01.001 and holds no criterion heading" in title, title
    assert "`### AC-<N> (BC-1.01.001)`" in title, title
    assert "B, C" not in title, title


def test_the_whole_plan_titles_two_listing_stories_within_the_bound(tmp_path):
    """r2-C1-2: two stories list the uncovered contract, and the files no
    longer fit P-COVER's title: the title stays within the 160 characters
    planlib.finding cuts at and still names both listing ids and where the
    criterion is written - each listing story's file. Key, location, owner and
    category stay as they are."""
    root = _lacking(tmp_path)
    gp.write_story(root, "S-1.01", _story_leg_md("S-1.01", LEG_FORMS[0]))
    gp.write_story(root, "S-1.02", _story_leg_md("S-1.02", LEG_FORMS[0]))
    passed, findings, failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False and failures
    cover = [one for one in findings if one["key"].startswith("P-COVER:uncovered")]
    assert len(cover) == 1, findings
    one = cover[0]
    assert one["key"] == f"P-COVER:uncovered:{gp.CONTRACT_REL}"
    assert one["location"]["path"] == gp.CONTRACT_REL
    assert one["category"] == "coverage"
    assert one["owner"] == PL.owner_of("stories")
    title = one["title"]
    assert len(title) <= 160, title
    assert "S-1.01, S-1.02 list it" in title, title
    assert "each listing story's file" in title, title
    assert ".md" not in title, title


# ---------------------------------------------------------------------------
# co-final-spec-10-C1-1 and fix-plan-schedule-loop-r2-C1-2: P-COVER's cure and
# its bound, on the planning-gate project with the contract edited under a
# delta scope — the world the finding measured.


def _descope(root, story, closed="2026-01-02T00:00:00Z"):
    """The descope mark the survey's descope writes into the story closure."""
    from vsdd.state.cycles import closure_update

    closure_update(root, "c-1", "story", story,
                   lambda record: record.update({"descoped": f"blocked.{story}@c-1",
                                                 "state": "closed", "closed": closed}))


def _delta_scope(root) -> str:
    """The cycle record committed as the delta's base (D6, fact 1)."""
    from tests.unit.state_fixtures import git as state_git
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.surveys.plan import plan_scope

    record = dict(cycle_read(root, "c-1"))
    record["baseline"] = "v0.1.0"
    cycle_write(root, record)
    state_git(root / ".factory", "add", "--", "cycles/c-1/cycle.json")
    import subprocess
    done = subprocess.run(
        ["git", "-c", "user.name=Factory Test", "-c", "user.email=factory@example.test",
         "commit", "-qm", "factory: the cycle record"],
        cwd=str(root / ".factory"), capture_output=True)
    assert done.returncode in (0, 1), done.stderr
    return plan_scope(root, "c-1")


def _edited_contract(root):
    """The contract edited with no change of behaviour (ORCH-527's limit), the
    set approved again."""
    from tests.unit.state_fixtures import approve_spec, spec_file

    spec_file(root, gp.CONTRACT_REL,
              gp.CONTRACT_MD.replace("None.", "None (see NFR-008)."))
    approve_spec(root, "c-1")


def _gate_command(root):
    """The real dispatcher's `gate plan --cycle c-1 --json` answer."""
    import io
    import json

    from tests.unit import story_ready
    from vsdd.cli import dispatch

    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": story_ready.write_caller(root)}
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "gate", "plan", "--cycle", "c-1", "--json"],
                         stdout=out, stderr=err, stdin_tty=True, environ=environ)
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data


def _cover_title(findings) -> str:
    cover = [one for one in findings if one["key"].startswith("P-COVER:uncovered")]
    assert len(cover) == 1, findings
    return cover[0]["title"]


def test_the_cure_sends_the_writer_to_no_file_of_a_done_story(tmp_path):
    """co-final-spec-10-C1-1: the only story that lists the uncovered contract
    is a done story of the same cycle whose closure closed before the
    contract's last change. The title names no file, says that a draft story
    of the cycle must cite the contract and holds the form whole; the
    criterion written into the done story's file cures nothing; a draft story
    of the cycle that cites the contract does."""
    root = gp.project(tmp_path / "c02")
    gp.admit_story(root, _plan_run(root), "S-1.01", delivered=True, cycle="c-1")
    from vsdd.state.cycles import closure_update

    closure_update(root, "c-1", "story", "S-1.01",
                   lambda record: record.update(closed="2026-01-01T00:00:00Z"))
    assert _delta_scope(root) == "delta"
    _edited_contract(root)
    passed, findings, failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False and failures
    title = _cover_title(findings)
    assert "S-1.01" not in title, title
    assert ".md" not in title, title
    assert "draft story" in title, title
    assert "`### AC-<N> (BC-1.01.001)`" in title, title
    assert len(title) <= 160, title
    # the criterion written into the done story's file, as the old title told
    # the writer: the finding is the same
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01")
                   + "### AC-2 (BC-1.01.001)\nThe contract is implemented, twice.\n")
    passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False
    assert "none can still cover it" in _cover_title(findings), _cover_title(findings)
    # a draft story of the cycle that cites the contract cures it
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02"))
    passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is True, [one["title"] for one in findings]
    # the same answer through the real command
    code, data = _gate_command(root)
    assert code == 0, data
    assert data["passed"] is True


def test_a_draft_that_lists_beside_the_done_story_is_named_alone(tmp_path):
    """Where a draft that can still cover lists the contract beside a done
    story that cannot, the title names the draft alone, its file and the
    form."""
    root = gp.project(tmp_path / "c04")
    gp.admit_story(root, _plan_run(root), "S-1.01", delivered=True, cycle="c-1")
    from vsdd.state.cycles import closure_update

    closure_update(root, "c-1", "story", "S-1.01",
                   lambda record: record.update(closed="2026-01-01T00:00:00Z"))
    assert _delta_scope(root) == "delta"
    _edited_contract(root)
    gp.write_story(root, "S-1.02", _story_leg_md("S-1.02", LEG_FORMS[0]))
    passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False
    title = _cover_title(findings)
    assert "S-1.02 lists it" in title, title
    assert "S-1.01" not in title, title
    assert ".factory/stories/E-1/S-1.02.md" in title, title
    assert len(title) <= 160, title
    code, data = _gate_command(root)
    assert code == 1 and data["passed"] is False
    titles = [one["title"] for one in data["findings"]
              if one["key"].startswith("P-COVER:uncovered")]
    assert titles == [title], (titles, title)


def test_the_control_the_done_story_closed_after_the_change_covers(tmp_path):
    """A done story whose closure closed after the contract's last change
    still covers it: the gate passes as it did."""
    root = gp.project(tmp_path / "c03")
    gp.admit_story(root, _plan_run(root), "S-1.01", delivered=True, cycle="c-1")
    from vsdd.state.cycles import closure_update

    closure_update(root, "c-1", "story", "S-1.01",
                   lambda record: record.update(closed="2099-01-01T00:00:00Z"))
    assert _delta_scope(root) == "delta"
    _edited_contract(root)
    passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is True, [one["title"] for one in findings]
    assert [one for one in findings if one["key"].startswith("P-COVER:uncovered")] == []
    code, data = _gate_command(root)
    assert code == 0 and data["passed"] is True


@pytest.mark.parametrize("count", [4, 8, 12])
def test_the_bound_of_many_listing_stories(tmp_path, count):
    """r2-C1-2: with four and more listing stories the title stays within 160
    characters, holds the form whole, ends in `each listing story's file`,
    names S-1.01 and says `, and <k> more` for the ids left out."""
    root = gp.project(tmp_path / f"n{count}")
    for i in range(1, count + 1):
        gp.write_story(root, f"S-1.{i:02d}", _story_leg_md(f"S-1.{i:02d}", LEG_FORMS[0]))
    passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False
    title = _cover_title(findings)
    assert len(title) <= 160, title
    assert "`### AC-<N> (BC-1.01.001)`" in title, title
    assert title.endswith("each listing story's file"), title
    assert "S-1.01" in title, title
    assert f", and {count - 1} more" in title, title


def test_the_bound_holds_through_the_real_command_with_longer_ids(tmp_path):
    """Four listing stories of which three carry longer ids: the bound and the
    form hold through the real dispatcher too."""
    root = gp.project(tmp_path / "long")
    gp.write_story(root, "S-1.01", _story_leg_md("S-1.01", LEG_FORMS[0]))
    for sid in ("S-12.03", "S-12.04", "S-12.05"):
        gp.write_story(root, sid, _story_leg_md(sid, LEG_FORMS[0]))
    code, data = _gate_command(root)
    assert code == 1 and data["passed"] is False
    titles = [one["title"] for one in data["findings"]
              if one["key"].startswith("P-COVER:uncovered")]
    assert len(titles) == 1, data["findings"]
    title = titles[0]
    assert len(title) <= 160, title
    assert "`### AC-<N> (BC-1.01.001)`" in title, title
    assert title.endswith("each listing story's file"), title
    assert "S-1.01" in title and ", and 3 more" in title, title


# ------------------------------------------------- co-final-product-129-C1-1

LONG_CONTRACT = "BC-1234567.01.001"
LONG_STORY = "S-1234567.01"
# The contract id's own tree folder, grouped as the shipped contract's is.
LONG_CONTRACT_REL = ".factory/specs/product/contracts/1234567.01/BC-1234567.01.001.md"
LONG_CONTRACT_MD = gp.CONTRACT_MD.replace(gp.CONTRACT, LONG_CONTRACT)


def _long_project(tmp_path):
    """The planning-gate project with the longer contract id: one contract
    BC-1234567.01.001 in the approved set, no lacks a chore meets — the world
    where the single listing story's one-id title passes the 160 characters
    planlib.finding cuts at and _bounded_cover_title takes its fallback."""
    from tests.unit.state_fixtures import approve_spec, open_cycle, spec_file
    from tests.unit._repo import make_project

    root = make_project(tmp_path)
    set_keys(root, "delivery", mode="local")
    set_keys(root, "commands", test="true", run="true", test_report="junit:build/junit.xml")
    open_cycle(root, "c-1")
    spec_file(root, gp.SUBSYSTEM_REL, gp.SUBSYSTEM)
    spec_file(root, gp.DOMAIN_REL, gp.DOMAIN)
    spec_file(root, LONG_CONTRACT_REL, LONG_CONTRACT_MD)
    approve_spec(root, "c-1")
    set_keys(root, "paths", source=["gone/**"])
    set_keys(root, "commands", test="", test_report="")
    return root


def test_the_fallback_names_one_listing_story_with_no_count(tmp_path):
    """co-final-product-129-C1-1: with one listing story whose ids are so long
    that even the one-id title passes 160 characters, the fallback names the
    story with no `, and 0 more` — the form `### AC-<N> (<id>)` stands whole
    in title and observed."""
    root = _long_project(tmp_path)
    gp.write_story(root, LONG_STORY,
                   _story_leg_md(LONG_STORY,
                                 LEG_FORMS[0].replace(gp.CONTRACT, LONG_CONTRACT),
                                 contract=LONG_CONTRACT))
    passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False
    title = _cover_title(findings)
    assert ", and 0 more" not in title, title
    assert "`### AC-<N> (BC-1234567.01.001)`" in title, title
    assert LONG_STORY in title, title
    finding = next(one for one in findings
                   if one["key"].startswith("P-COVER:uncovered"))
    assert ", and 0 more" not in finding["observed"], finding["observed"]


@pytest.mark.parametrize("count", [2, 3])
def test_the_fallback_counts_the_more_than_one_listing_story(tmp_path, count):
    """co-final-product-129-C2-1: with two and three listing stories whose ids
    are so long that no k-id title fits the 160 characters planlib.finding cuts
    at, the fallback's other arm keeps the count of the stories it does not
    name: `, and <count - 1> more list it` stands in title and observed, no
    `, and 0 more` stands in either, the form `### AC-<N> (<id>)` stands whole
    and the cut title stays within 160. (Measured on the base 252cd7fd: the
    whole title is 172 characters, so planlib's cut leaves the form whole.)"""
    root = _long_project(tmp_path)
    for number in range(1, count + 1):
        sid = f"S-1234567.{number:02d}"
        gp.write_story(root, sid,
                       _story_leg_md(sid,
                                     LEG_FORMS[0].replace(gp.CONTRACT, LONG_CONTRACT),
                                     contract=LONG_CONTRACT))
    passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False
    title = _cover_title(findings)
    counted = f", and {count - 1} more list it"
    assert counted in title, title
    assert LONG_STORY in title, title
    assert ", and 0 more" not in title, title
    assert "`### AC-<N> (BC-1234567.01.001)`" in title, title
    assert len(title) <= 160, title
    finding = next(one for one in findings
                   if one["key"].startswith("P-COVER:uncovered"))
    assert counted in finding["observed"], finding["observed"]
    assert ", and 0 more" not in finding["observed"], finding["observed"]
