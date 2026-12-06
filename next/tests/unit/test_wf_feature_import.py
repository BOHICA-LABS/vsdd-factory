"""The fixture ``import, then one fast-route feature`` (plan wf-feature.md 3.6)
and the plan gate's order refusal on the imported tree.

The real importer converts the in-flight layout; the real survey, route, plan
gate and checkpoint then run through the dispatcher, each command as its
caller (the clerk's marker). The dumped run of the shipped ``feature.js``
dictates the same commands, in the same order, and each dumped step result
passes the real hook runner.

HOME is the temporary root, never the project: ``find_project_root`` stops
below the home directory, so a project that sits at HOME is no project at
all (WR-wf-feature-1).
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from tests.unit.importer_layouts import legacy_project, run_import
from tests.unit.survey_plan_project import caller_key, encode

NEXT = Path(__file__).resolve().parents[2]
SESSION = "sess-feature-fixture"

_CHORE_METHODS = {"scaffold": "repo-setup", "harness": "toolchain", "ci": "ci"}
_REQUEST = "Checkout bulk discounts"


def _vsdd(root, key, *args, home):
    from tests.unit.survey_plan_project import vsdd as run

    return run(root, *args, key=key, tmp=home)


def _story_md(story: str, *, title: str, kind: str, cycle: str, method: str = "") -> str:
    """One story file; ``impl_method`` is frontmatter, the line the plan gate reads."""
    from tests.unit.gate_plan_project import story_md

    text = story_md(story, title=title, kind=kind, cycle=cycle, contracts=[])
    marker = "---\n\n## Acceptance criteria"
    assert marker in text
    if method:
        return text.replace(marker, f"impl_method: {method}\n---\n\n## Acceptance criteria", 1)
    return text


def _import_and_survey(tmp_path: Path, *, request_text: str = _REQUEST):
    """The imported in-flight project with one live feature run; the run's id,
    its cycle, the survey answer and the caller key."""
    root = legacy_project(tmp_path, "in-flight")
    code, data = run_import(root)
    assert code == 0, data
    key = caller_key(root, session=SESSION)
    code, out, err = _vsdd(root, key,
                           "survey", "feature", "--request-uri", encode(request_text),
                           "--intent", "bug-fix", "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, f"the survey refused: {code} {err} {out[:400]}"
    answer = json.loads(out)
    run_id = answer["run_id"]
    cycle = answer["cycle"]
    assert run_id, answer
    assert answer["config"]["frame"]["baseline"] == "import", answer["config"]["frame"]
    return root, key, run_id, cycle, answer


def _delta_file(tmp_path: Path) -> Path:
    delta = {
        "intent": "bug-fix", "severity": "", "contracts_changed": [], "contracts_added": [],
        "modules": ["checkout"], "critical_modules": [], "cross_repo": [], "ui": False,
        "files_estimate": 2,
    }
    path = Path(tmp_path) / "delta.json"
    path.write_text(json.dumps(delta), encoding="utf-8")
    return path


def _deliver(root, cycle: str, story: str) -> None:
    """The child's delivery, level with a real one: the delivery's own facts
    and the passing gate records the checkpoint's assessment reads a real
    delivery's stages from (ORCH-600: the row assesses the fast route's
    children since it serves the frame; a stand-in that leaves no passing
    record makes the delivered story's close loud, and rightly so)."""
    from vsdd.state import story_unit
    from vsdd.state.cycles import closure_update
    from vsdd.state.gate_evidence import evidence_write

    sha = "1" * 40
    if story_unit.kind_has_red_gate(story_unit.story_kind(root, story)):
        evidence_write(root, {"gate": "red", "subject": story, "sha": sha,
                              "passed": True, "frozen": [], "tests": [],
                              "criteria": {}})
    evidence_write(root, {"gate": "green", "subject": story, "sha": sha,
                          "passed": True})

    def deliver(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        delivery["merged_sha"] = sha
        delivery["head"] = sha
        delivery["patch_id"] = "patch-1"

    closure_update(root, cycle, "story", story, deliver)


def _bare(line: str) -> str:
    """The command as a form: the ``vsdd`` word and the ``-C <dir>`` prefix dropped."""
    return re.sub(r"^vsdd (-C \S+ )?", "", line)


def _set_test_commands(root, home) -> None:
    """The project's two test commands, set as a person does after an import:
    by the tool's own ``config set`` — this tree has the command, and it is
    person-only — run with no caller key, with the scratch home the other
    calls use (route row 13 holds ``next`` at a human line while either of
    the two keys is empty, WR-wf-feature-C1-2)."""
    from tests.unit.survey_plan_project import vsdd as run

    for key, value in (("commands.test", "python -m pytest -q"),
                       ("commands.test_report", "report.xml")):
        code, out, err = run(root, "config", "set", key, value, tmp=home)
        assert code == 0, f"config set {key} refused: {err} {out[:300]}"


def _commands(dumped: dict) -> list:
    """Every vsdd command the dumped run dictated, in order, as a form: the
    clerk's relays by their line, the steps by their closing command."""
    commands = []
    for call in dumped["calls"]:
        line = (call["prompt"] or "").split("\n")[-1]
        if call["agent_type"] == "vsdd-factory:clerk":
            if line.startswith("vsdd "):
                commands.append(_bare(line))
            continue
        prompt = call["prompt"] or ""
        for needle in ("Finish by running: ", "Finish by running, once for each story: "):
            if needle in prompt:
                tail = prompt.split(needle, 1)[1]
                commands.append(_bare(tail.split("  with a Bash timeout")[0]))
                break
    return commands


def test_import_then_feature(tmp_path: Path) -> None:
    root, key, run_id, cycle, survey_answer = _import_and_survey(tmp_path)

    # The route: a bug fix with no contract change, the change analysis given.
    delta = _delta_file(tmp_path)
    code, out, err = _vsdd(root, key, "feature", "route", "--run", run_id,
                           "--delta-file", str(delta), "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, f"the route refused: {err} {out[:400]}"
    route_answer = json.loads(out)
    assert route_answer["route"] == "bugfix", route_answer
    needs = [one["need"] for one in route_answer["readiness"] if one["need"] != "story"]

    # Each readiness need in the tool's order: a chore, admitted by the plan gate,
    # delivered by the child's stand-in; the change's own story last.
    from vsdd.gates import planlib

    ordered = [need for need in planlib.READINESS_ORDER if need in needs]
    stories = []
    for n, need in enumerate(ordered):
        story = f"S-9.{n + 1:02d}"
        (root / ".factory" / "stories" / "E-9").mkdir(parents=True, exist_ok=True)
        (root / ".factory" / "stories" / "E-9" / f"{story}.md").write_text(
            _story_md(story, title=f"The {need} chore", kind="chore", cycle=cycle,
                      method=_CHORE_METHODS[need]),
            encoding="utf-8")
        code, out, err = _vsdd(root, key, "gate", "plan", "--story", story, "--run", run_id,
                               "--wait", "540", "--json", home=tmp_path)
        assert code == 0, f"the plan gate refused the chore: {err} {out[:400]}"
        result = json.loads(out)
        assert result["passed"] is True, result
        _deliver(root, cycle, story)
        stories.append(story)
    fix = f"S-9.{len(ordered) + 1:02d}"
    (root / ".factory" / "stories" / "E-9" / f"{fix}.md").write_text(
        _story_md(fix, title="The bulk discount fix", kind="fix", cycle=cycle, method="tdd"),
        encoding="utf-8")
    code, out, err = _vsdd(root, key, "gate", "plan", "--story", fix, "--run", run_id,
                           "--wait", "540", "--json", home=tmp_path)
    assert code == 0, err
    result = json.loads(out)
    assert result["passed"] is True, result
    assert result["metrics"]["missing"] == [], result["metrics"]
    _deliver(root, cycle, fix)
    stories.append(fix)

    # The checkpoint closes the cycle; the next workflow is the verify (plan 3.6).
    # The project's two test commands are set first, as a person does after an
    # import: with either key empty, row 13 of the route holds next at a human
    # line naming the lines to add (WR-wf-feature-C1-2).
    _set_test_commands(root, tmp_path)
    code, out, err = _vsdd(root, key, "checkpoint", "feature", "--run", run_id, "--json",
                           home=tmp_path)
    assert code == 0, f"the checkpoint refused: {err} {out[:400]}"
    close_answer = json.loads(out)
    assert close_answer["status"] == "done", close_answer
    assert "verify" in json.dumps(close_answer.get("next", {})), close_answer.get("next")

    # The dumped run of the shipped feature.js, the real answers laid over the
    # imported scenario: its prompts dictate the commands just run, in order,
    # and by form (WR-wf-feature-1): the script's own closing commands carry
    # no --delta-file, for the tool holds the stored analysis.
    answers = tmp_path / "answers.json"
    answers.write_text(json.dumps({
        "survey": survey_answer,
        "routes": [route_answer],
        "close": [close_answer],
    }), encoding="utf-8")

    proc = subprocess.run(
        ["node", str(NEXT / "tests" / "workflows" / "feature_scenario.mjs"),
         "dump", "imported", str(answers)],
        capture_output=True, text=True, timeout=300, cwd=NEXT,
    )
    assert proc.returncode == 0, f"the dump failed:\n{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}"
    dumped = json.loads(proc.stdout)
    assert dumped["error"] is None, dumped["error"]
    result = dumped["result"]
    assert result["status"] == close_answer["status"], result["summary"]
    assert result["next"] == close_answer.get("next"), result

    dictated = _commands(dumped)
    survey_forms = [one for one in dictated if re.match(r"^survey feature ", one)]
    route_forms = [one for one in dictated if re.match(r"^feature route ", one)]
    plan_forms = [one for one in dictated if re.match(r"^gate plan --story ", one)]
    close_forms = [one for one in dictated if re.match(r"^checkpoint feature ", one)]
    assert len(survey_forms) == 1 and len(close_forms) == 1, dictated
    assert len(route_forms) == 2, (route_forms, dictated)  # the delta's closing and the relay
    assert re.match(r"^survey feature --request-uri \S+ --intent bug-fix --wait 540 --json$",
                    survey_forms[0]), survey_forms
    assert all(re.match(rf"^feature route --run {re.escape(run_id)}( --wait 540 --json)?$",
                        one) for one in route_forms), route_forms
    # the steps close with the <id> form the brief gives the agent; one a story.
    assert len(plan_forms) == len(stories), (plan_forms, stories)
    assert all(re.match(r"^gate plan --story <id> --run \S+( --wait 540 --json)?$", one)
               for one in plan_forms), plan_forms
    assert re.match(r"^checkpoint feature --run \S+ --json$", close_forms[0]), close_forms
    # the run the commands name is the survey answer's own, not the canned one:
    # the dump lays the file's survey answer whole (WR-wf-feature-1).
    assert close_forms[0] == f"checkpoint feature --run {run_id} --json", close_forms
    # the readiness needs are told in the tool's own order (the plan's D2).
    told = []
    for call in dumped["calls"]:
        m = re.search(r"chore story for ([a-z]+):", call["prompt"] or "")
        if m:
            told.append(m.group(1))
    assert told == ordered, (told, ordered)
    # the order: survey, the route's two lines, the plan commands, the close.
    order = [dictated.index(one) for one in (survey_forms[0], *route_forms, close_forms[0])]
    assert order == sorted(order), (order, dictated)
    assert dictated.index(route_forms[-1]) < dictated.index(plan_forms[0]), dictated
    assert dictated.index(plan_forms[-1]) < dictated.index(close_forms[0]), dictated

    # Each dumped step result passes the real hook runner, with the registry whole.
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env

    for call in dumped["calls"]:
        if not (call["result"] or {}).get("step"):
            continue
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "StructuredOutput",
            "session_id": SESSION,
            "agent_type": call["agent_type"],
            "agent_id": "agent-fixture",
            "cwd": str(root),
            "tool_input": call["result"],
        }
        code, out, err = run_hook(payload, "gate", entries=(), env=base_env(root))
        assert code == 0, f"the hook runner blocked a dumped result: {out[:400]} {err[:200]}"


def test_order_refused(tmp_path: Path) -> None:
    """The fix story is refused by ``gate plan --story`` while an admitted
    readiness chore of the cycle is undelivered, and admitted once it is
    delivered (P-ORDER; WR-wf-feature-1)."""
    root, key, run_id, cycle, _survey = _import_and_survey(tmp_path)
    delta = _delta_file(tmp_path)
    code, out, err = _vsdd(root, key, "feature", "route", "--run", run_id,
                           "--delta-file", str(delta), "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, err
    route_answer = json.loads(out)
    needs = [one["need"] for one in route_answer["readiness"] if one["need"] != "story"]
    assert needs, "the fixture's route lists a readiness chore"
    need = needs[0]

    # The chore is written and ADMITTED, and stays undelivered: P-ORDER has
    # something to demand of the change story now.
    (root / ".factory" / "stories" / "E-9").mkdir(parents=True, exist_ok=True)
    chore = "S-9.98"
    (root / ".factory" / "stories" / "E-9" / f"{chore}.md").write_text(
        _story_md(chore, title=f"The {need} chore", kind="chore", cycle=cycle,
                  method=_CHORE_METHODS[need]),
        encoding="utf-8")
    code, out, err = _vsdd(root, key, "gate", "plan", "--story", chore, "--run", run_id,
                           "--wait", "540", "--json", home=tmp_path)
    assert code == 0, err
    admitted = json.loads(out)
    assert admitted["passed"] is True, admitted

    fix = "S-9.99"
    (root / ".factory" / "stories" / "E-9" / f"{fix}.md").write_text(
        _story_md(fix, title="The bulk discount fix", kind="fix", cycle=cycle, method="tdd"),
        encoding="utf-8")
    code, out, err = _vsdd(root, key, "gate", "plan", "--story", fix, "--run", run_id,
                           "--wait", "540", "--json", home=tmp_path)
    assert code in (0, 1), err
    refused = json.loads(out)
    assert refused["passed"] is False, refused
    assert any("P-ORDER" in str(one.get("key", "")) for one in refused.get("findings", [])), refused

    # the chore delivered, the fix is admitted.
    _deliver(root, cycle, chore)
    code, out, err = _vsdd(root, key, "gate", "plan", "--story", fix, "--run", run_id,
                           "--wait", "540", "--json", home=tmp_path)
    assert code == 0, err
    admitted = json.loads(out)
    assert admitted["passed"] is True, admitted


def test_fast_close_answers_done_with_next_verify(tmp_path: Path) -> None:
    """The fixture's close requirement (plan 3.6), alone: on a fast route with
    every story merged the real checkpoint answers done and names verify."""
    root, key, run_id, cycle, _survey = _import_and_survey(tmp_path)
    delta = _delta_file(tmp_path)
    code, out, err = _vsdd(root, key, "feature", "route", "--run", run_id,
                           "--delta-file", str(delta), "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, err
    route_answer = json.loads(out)
    needs = [one["need"] for one in route_answer["readiness"] if one["need"] != "story"]
    from vsdd.gates import planlib

    ordered = [need for need in planlib.READINESS_ORDER if need in needs]
    for n, need in enumerate(ordered):
        story = f"S-9.{n + 1:02d}"
        (root / ".factory" / "stories" / "E-9").mkdir(parents=True, exist_ok=True)
        (root / ".factory" / "stories" / "E-9" / f"{story}.md").write_text(
            _story_md(story, title=f"The {need} chore", kind="chore", cycle=cycle,
                      method=_CHORE_METHODS[need]),
            encoding="utf-8")
        code, out, err = _vsdd(root, key, "gate", "plan", "--story", story, "--run", run_id,
                               "--wait", "540", "--json", home=tmp_path)
        assert code == 0, err
        _deliver(root, cycle, story)
    _set_test_commands(root, tmp_path)
    code, out, err = _vsdd(root, key, "checkpoint", "feature", "--run", run_id, "--json",
                           home=tmp_path)
    assert code == 0, err
    close_answer = json.loads(out)
    assert close_answer["status"] == "done", close_answer
    assert "verify" in json.dumps(close_answer.get("next", {})), close_answer.get("next")


def test_fast_close_held_while_one_story_unmerged(tmp_path: Path) -> None:
    """WR-wf-feature-2's other edge: the hunk opens nothing the stories hold
    closed. On a fast route with one story of the cycle NOT merged, close_rule's
    ``_fast_close`` decides today's hold — the checkpoint does not answer done."""
    root, key, run_id, cycle, _survey = _import_and_survey(tmp_path)
    delta = _delta_file(tmp_path)
    code, out, err = _vsdd(root, key, "feature", "route", "--run", run_id,
                           "--delta-file", str(delta), "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, err
    route_answer = json.loads(out)
    needs = [one["need"] for one in route_answer["readiness"] if one["need"] != "story"]
    from vsdd.gates import planlib

    ordered = [need for need in planlib.READINESS_ORDER if need in needs]
    last = None
    for n, need in enumerate(ordered):
        story = f"S-9.{n + 1:02d}"
        (root / ".factory" / "stories" / "E-9").mkdir(parents=True, exist_ok=True)
        (root / ".factory" / "stories" / "E-9" / f"{story}.md").write_text(
            _story_md(story, title=f"The {need} chore", kind="chore", cycle=cycle,
                      method=_CHORE_METHODS[need]),
            encoding="utf-8")
        code, out, err = _vsdd(root, key, "gate", "plan", "--story", story, "--run", run_id,
                               "--wait", "540", "--json", home=tmp_path)
        assert code == 0, err
        if last is not None:
            _deliver(root, cycle, last)
        last = story  # every story delivered but the one before it: one stays unmerged
    _set_test_commands(root, tmp_path)
    code, out, err = _vsdd(root, key, "checkpoint", "feature", "--run", run_id, "--json",
                           home=tmp_path)
    close_answer = json.loads(out)
    assert close_answer["status"] != "done", close_answer
    assert close_answer["status"] == "partial", close_answer
    assert "verify" not in json.dumps(close_answer.get("next", {})), close_answer.get("next")
