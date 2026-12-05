"""ORCH-256, ORCH-257 and the rider ORCH-258, through the real commands.

The store refuses a ``done`` review record whose data fails review-data,
naming the failing key, and stores the schema's form; a record that is stored
``done`` and invalid by other means makes the checkpoint's hold name it; and
the survey's round counters for the specification frames carry the person's
granted pass (the clamp) and the scenarios loop's count across runs.

Every test here walks the path of test_wf_feature_close: the real survey on
an imported legacy project, the real hook runner storing the dumped records
of the scenario ``stdFresh``, the real checkpoint.
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
SESSION = "sess-fix-review-data"


def _vsdd(root, key, *args, home):
    from tests.unit.survey_plan_project import vsdd as run

    return run(root, *args, key=key, tmp=home)


def _dump_stdfresh() -> dict:
    proc = subprocess.run(
        ["node", str(NEXT / "tests" / "workflows" / "feature_scenario.mjs"), "dump", "stdFresh"],
        capture_output=True, text=True, timeout=300, cwd=NEXT,
    )
    assert proc.returncode == 0, f"the dump failed:\n{proc.stdout[-800:]}\n{proc.stderr[-800:]}"
    return json.loads(proc.stdout)


def _blocking_finding() -> dict:
    """One located, grounded ``review-specs`` finding of high severity: it is
    blocking at the specification perimeter, so the passes it repeat end the
    loop ``blocked, cap``. The location is a file the imported layout
    carries, two lines and more, so the store grounds it."""
    return {
        "key": "code:specs:n1", "title": "The contract names no invariant",
        "severity": "high", "category": "code", "scope": "spec",
        "owner": "product-owner",
        "location": {"path": ".factory/specs/architecture/SS-01.md", "line_start": 1, "line_end": 2},
        "spec_ref": "BC-1", "repro": "read it", "observed": "wrong", "expected": "right",
    }


def _add_legacy_domain(root: Path) -> None:
    """One legacy domain-spec file, committed before the import: the close's
    gated check measures the live specification."""
    import subprocess

    path = root / ".factory" / "specs" / "domain-spec" / "entities.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\ntitle: entities\n---\n# entities\n\n## CAP-001: The capability\n"
        "The capability the contract specifies.\n",
        encoding="utf-8")
    subprocess.run(["git", "add", "specs/domain-spec/entities.md"],
                   cwd=root / ".factory", check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "test: the domain"],
                   cwd=root / ".factory", check=True, capture_output=True)


_HOOK_PAYLOAD_HEAD = {
    "hook_event_name": "PreToolUse",
    "tool_name": "StructuredOutput",
    "session_id": SESSION,
}


def _step_results_row():
    from vsdd.hooks.model import RuleEntry

    return RuleEntry(
        id="step-results",
        on=(("PreToolUse", ("StructuredOutput",)),),
        kind="gate",
        fail="closed",
        locked=True,
        rewrites=True,
        summary="the step-results row the fix-review-data tests store records through",
    )


def _entries():
    """The rows of a stored step: the stand-in that gives the call the verdict of
    a shipped run's step (origin-refusals: a step result with no verdict is
    refused [origin/unjudged] before the store is reached), then the row."""
    from tests.hooks.origin_steps import SHIPPED_ROW

    return (SHIPPED_ROW, _step_results_row())


def _store(root, key, home, run_id, call, *, agent_id="agent-frd"):
    """One dumped call through the real hook runner. Returns (code, out, err)."""
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env

    record = json.loads(json.dumps(call["result"]))
    record["step"]["run"] = run_id
    record["gates"] = []
    payload = {
        **_HOOK_PAYLOAD_HEAD,
        "agent_type": call["agent_type"],
        "agent_id": agent_id,
        "cwd": str(root),
        "tool_input": record,
    }
    return run_hook(payload, "gate", entries=_entries(), env=base_env(root))


def _open_cycle(tmp_path: Path):
    """The imported project with a standard-route feature run open: the root,
    the caller key, the run id, the cycle and the dumped records."""
    from tests.unit.importer_layouts import legacy_project, run_import
    from tests.unit.survey_plan_project import caller_key, encode

    root = legacy_project(tmp_path / "proj", "flat-slugs")
    _add_legacy_domain(root)
    code, data = run_import(root)
    assert code == 0, data
    key = caller_key(root, session=SESSION)
    code, out, err = _vsdd(root, key, "survey", "feature",
                           "--request-uri", encode("The change"),
                           "--intent", "feature", "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, f"the survey refused: {code} {err} {out[:400]}"
    answer = json.loads(out)
    run_id, cycle = answer["run_id"], answer["cycle"]
    delta = tmp_path / "delta.json"
    delta.write_text(json.dumps({
        "intent": "feature", "severity": "medium",
        "contracts_changed": ["BC-1.02.003"], "contracts_added": [],
        "modules": ["auth"], "critical_modules": [], "cross_repo": [],
        "ui": False, "files_estimate": 4,
    }), encoding="utf-8")
    code, out, err = _vsdd(root, key, "feature", "route", "--run", run_id,
                           "--delta-file", str(delta), "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, f"the route refused: {err} {out[:400]}"
    assert json.loads(out)["route"] == "standard", json.loads(out)
    code, out, err = _vsdd(root, key, "gate", "spec", "--cycle", cycle, "--wait", "540",
                           "--json", home=tmp_path)
    assert code == 0, f"the cross-set check refused: {err} {out[:400]}"
    return root, key, run_id, cycle, _dump_stdfresh()


_REVIEW_NAMES = ("review-product-l1-p1", "review-architecture-l1-p1",
                 "review-ux-l1-p1", "review-ui-l1-p1", "review-scenarios-l1-p1")


def _review_calls(dumped: dict) -> dict:
    by_name = {}
    for call in dumped["calls"]:
        result = call["result"] or {}
        if not result.get("step"):
            continue
        name = str(result["step"]["name"])
        if name in _REVIEW_NAMES:
            by_name[name] = call
    # The dumped scenario's check names no ux item, so no ux reviewer runs.
    missing = set(_REVIEW_NAMES) - set(by_name)
    assert not (missing - {"review-ux-l1-p1", "review-ui-l1-p1"}), sorted(by_name)
    return by_name


def _valid_pass_record(call, run_id: str, pass_no: int, sha: str) -> dict:
    """One review pass's record: the dumped pass with the pass number spelled
    into its identity and one blocking finding aboard."""
    record = json.loads(json.dumps(call["result"]))
    record["step"]["run"] = run_id
    base = str(record["step"]["name"]).rsplit("-p", 1)[0]
    record["step"]["name"] = f"{base}-p{pass_no}"
    record["step"]["pass"] = pass_no
    record["data"]["findings"] = [_blocking_finding()]
    record["data"]["reviewed_sha"] = sha
    record["gates"] = []
    return record


def _non_review_calls(dumped: dict) -> list:
    out = []
    for call in dumped["calls"]:
        result = call["result"] or {}
        if result.get("step") and str(result["step"]["name"]) not in _REVIEW_NAMES \
                and result["step"].get("workflow") == "feature":
            out.append(call)
    return out


def test_store_refuses_wrong_review_data_and_takes_the_schema(tmp_path: Path) -> None:
    """ORCH-256 (a, b): a done review record in each wrong shape is refused
    with the failing key named and nothing is stored; the schema's form is
    stored and the checkpoint opens the spec decision."""
    from vsdd.state.steps import steps_list

    root, key, run_id, cycle, dumped = _open_cycle(tmp_path)
    reviews = _review_calls(dumped)
    live_items, live_sha = _live_items(root, key, tmp_path, cycle)

    bent = json.loads(json.dumps(reviews["review-product-l1-p1"]["result"]))
    bent["step"]["run"] = run_id
    bent["data"]["reviewed_sha"] = live_sha
    bent["data"]["coverage"] = [{"item": one, "state": "checked", "note": "shown"}
                                for one in live_items]
    bent["data"]["findings"] = []
    shapes = {
        "status for state": lambda d: {**d, "coverage": [
            {"item": one["item"], "status": one["state"]} for one in d["coverage"]]},
        "no note": lambda d: {**d, "coverage": [
            {k: v for k, v in one.items() if k != "note"} for one in d["coverage"]]},
        "string entries": lambda d: {**d, "coverage": [one["item"] for one in d["coverage"]]},
        "no reviewed_sha": lambda d: {k: v for k, v in d.items() if k != "reviewed_sha"},
    }
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env

    before = len(steps_list(root, run_id))
    for why, bend in shapes.items():
        record = json.loads(json.dumps(bent))
        record["data"] = bend(record["data"])
        payload = {
            **_HOOK_PAYLOAD_HEAD,
            "agent_type": "vsdd-factory:adversary",
            "agent_id": "agent-shapes",
            "cwd": str(root),
            "tool_input": record,
        }
        code, out, err = run_hook(payload, "gate", entries=_entries(),
                                  env=base_env(root))
        assert code != 0, f"{why}: the hook runner took the invalid record: {out[:400]} {err[:400]}"
        assert "fails review-data" in err, f"{why}: {out[:400]} {err[:400]}"
        assert len(steps_list(root, run_id)) == before, \
            f"{why}: something was stored: {out[:200]}"

    # The schema's form is stored.
    call = reviews["review-product-l1-p1"]
    code, out, err = _store(root, key, tmp_path, run_id, call, agent_id="agent-valid")
    assert code == 0, f"the valid record was refused: {out[:400]} {err[:200]}"


def _live_items(root, key, tmp_path, cycle):
    code, out, err = _vsdd(root, key, "gate", "spec", "--cycle", cycle, "--wait", "540",
                           "--json", home=tmp_path)
    assert code == 0, f"the check refused: {err} {out[:400]}"
    check = json.loads(out)
    items = [one for part in ("product", "architecture", "ux")
             for one in ((check.get("metrics") or {}).get("items") or {}).get(part, [])
             if isinstance(one, str)]
    return items, str(check.get("sha", ""))


def test_hold_names_the_record_that_did_not_count(tmp_path: Path) -> None:
    """ORCH-256 (b): a record that is stored ``done`` and invalid by other
    means makes the checkpoint's hold name it, with the why."""
    from vsdd.state.steps import step_path, steps_list
    from vsdd.state.store import write_record

    root, key, run_id, cycle, dumped = _open_cycle(tmp_path)
    reviews = _review_calls(dumped)
    live_items, live_sha = _live_items(root, key, tmp_path, cycle)
    for name, call in reviews.items():
        record = json.loads(json.dumps(call["result"]))
        record["step"]["run"] = run_id
        record["data"]["reviewed_sha"] = live_sha
        record["data"]["coverage"] = [{"item": one, "state": "checked", "note": "shown"}
                                      for one in live_items] if name != "review-ui-l1-p1" \
            else record["data"]["coverage"]
        record["data"]["findings"] = []
        record["gates"] = []
        payload = {
            **_HOOK_PAYLOAD_HEAD,
            "agent_type": call["agent_type"],
            "agent_id": "agent-hold",
            "cwd": str(root),
            "tool_input": record,
        }
        from tests.hooks.runner_helpers import run_hook
        from tests.hooks.test_runner import base_env

        code, out, err = run_hook(payload, "gate", entries=_entries(),
                                  env=base_env(root))
        assert code == 0, f"{name}: the hook runner refused: {out[:400]} {err[:200]}"

    stored = [one for one in steps_list(root, run_id)
              if str(one["step"]["name"]).startswith("review-product")]
    assert stored, "the adversary's record is not there"
    invalid = json.loads(json.dumps(stored[0]))
    invalid["data"]["coverage"] = [{"item": "x", "status": "checked"}]
    path = step_path(root, run_id,
                     f"feature/{invalid['step']['subject']}/"
                     f"{invalid['step']['name']}.{invalid['step']['attempt']}")
    write_record(path, invalid, cap=64_000, schema="step-record")

    code, out, err = _vsdd(root, key, "checkpoint", "feature", "--run", run_id, "--json",
                           home=tmp_path)
    close_answer = json.loads(out)
    assert code == 1, close_answer
    hold = str(close_answer.get("error", ""))
    assert "did not count" in hold, hold
    assert "review-product-l1-p1.1" in hold, hold
    assert "invalid" in hold, hold


def _three_passes(tmp_path: Path, third_blocked: bool = False):
    """One project at the cap: three passes stored for run 1, the third's
    adversary answering done (blocking) or blocked. Returns the pieces the
    clamp tests read."""
    root, key, run_id, cycle, dumped = _open_cycle(tmp_path)
    reviews = _review_calls(dumped)
    live_items, live_sha = _live_items(root, key, tmp_path, cycle)
    for call in _non_review_calls(dumped):
        code, out, err = _store(root, key, tmp_path, run_id, call)
        assert code == 0, f"the record was refused: {out[:400]} {err[:200]}"
    for pass_no in (1, 2, 3):
        call = reviews["review-product-l1-p1"]
        record = _valid_pass_record(call, run_id, pass_no, live_sha)
        record["data"]["coverage"] = [{"item": one, "state": "checked", "note": "shown"}
                                      for one in live_items]
        if pass_no == 3 and third_blocked:
            record.update(status="blocked", summary="the request file is missing",
                          head="", gates=[],
                          blocked={"kind": "reviewer_blocked",
                                   "reason": "the request file is missing"})
        payload = {
            **_HOOK_PAYLOAD_HEAD,
            "agent_type": call["agent_type"],
            "agent_id": "agent-cap",
            "cwd": str(root),
            "tool_input": record,
        }
        from tests.hooks.runner_helpers import run_hook
        from tests.hooks.test_runner import base_env

        code, out, err = run_hook(payload, "gate", entries=_entries(),
                                  env=base_env(root))
        assert code == 0, f"pass {pass_no}: the hook runner refused: {out[:400]} {err[:200]}"
    # The scenarios loop's own count: three passes of the scenarios reviewer.
    scenario = json.loads(json.dumps(reviews["review-scenarios-l1-p1"]["result"]))
    scenario_sha = str(scenario["data"].get("reviewed_sha") or live_sha)
    scenario["step"]["run"] = run_id
    scenario["data"]["findings"] = []
    for pass_no in (1, 2, 3):
        record = json.loads(json.dumps(scenario))
        base = str(record["step"]["name"]).rsplit("-p", 1)[0]
        record["step"]["name"] = f"{base}-p{pass_no}"
        record["step"]["pass"] = pass_no
        record["data"]["reviewed_sha"] = scenario_sha
        record["gates"] = []
        payload = {
            **_HOOK_PAYLOAD_HEAD,
            "agent_type": "vsdd-factory:scenario-reviewer",
            "agent_id": "agent-cap-scenarios",
            "cwd": str(root),
            "tool_input": record,
        }
        from tests.hooks.runner_helpers import run_hook
        from tests.hooks.test_runner import base_env

        code, out, err = run_hook(payload, "gate", entries=_entries(),
                                  env=base_env(root))
        assert code == 0, f"scenario pass {pass_no}: refused: {out[:400]} {err[:200]}"
    return root, key, run_id, cycle, dumped, live_items, live_sha


def _past_opens_second(started: str, *, clock=None, sleep=None) -> float:
    """Wait until the wall clock's whole second is past the start second of
    the opening run ``started``, and return the second a settlement may
    carry: no stamp is written ahead of the wall clock (ORCH-348). A real
    person settles minutes after the run that opened the decision began, and
    the whole-second stamps must read neither the opener as the spender nor
    the granted run as unspent — so the settlement lands in a second the
    opener did not start in. At most one second passes on a fast machine."""
    if clock is None:
        clock = time.time
    if sleep is None:
        sleep = time.sleep
    from vsdd.state.store import parse_time

    goal = float(int(parse_time(started)) + 1)
    while True:
        now = clock()
        if now >= goal:
            return now
        sleep(goal - now)


def _whole_second_stamp(epoch: float) -> str:
    """An epoch reading in the store's whole-second stamp form: ISO 8601
    UTC, whole seconds, ending ``Z`` (the form ``store.now`` writes)."""
    from datetime import datetime, timezone

    return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _settle(root, key, tmp_path, decision_id: str, choice: str, note: str,
            *, after_run: str | None = None, clock=None, sleep=None) -> dict:
    """Settle the decision, and return the settled record. With
    ``after_run``, the settlement waits for the wall clock's whole second to
    pass that run's start second and carries the second the waiter returned,
    in the store's whole-second stamp form (ORCH-348): a real person
    settles minutes after the run that opened the decision began, and the
    whole-second stamps must not read the opener as a spender. The stamp
    the settlement carries is the stamp the waiter returned — no stamp is
    written ahead of the wall clock — so the counted-clock test holds it."""
    from vsdd.state.decisions import settle_decision
    from vsdd.state.runs import run_read

    stamp = None
    if after_run is not None:
        started = str((run_read(root, after_run) or {}).get("start", "") or "")
        if started:
            stamp = _past_opens_second(started, clock=clock, sleep=sleep)
    if stamp is None:
        return settle_decision(root, decision_id, choice, {}, note, SESSION)
    return settle_decision(root, decision_id, choice, {}, note, SESSION,
                           now=_whole_second_stamp(stamp))


def _blocked_decision(close_answer: dict) -> str:
    """The ``blocked`` decision the close opened, as ``<id>@<cycle>``."""
    for one in close_answer.get("decisions") or []:
        if one.get("kind") == "blocked":
            return one["id"]
    raise AssertionError(f"the close opened no blocked decision: {close_answer}")


def _survey(root, key, tmp_path) -> dict:
    from tests.unit.survey_plan_project import encode

    code, out, err = _vsdd(root, key, "survey", "feature",
                           "--request-uri", encode("The change"),
                           "--intent", "feature", "--wait", "540", "--json",
                           home=tmp_path)
    assert code == 0, f"the survey refused: {code} {err} {out[:400]}"
    return json.loads(out)


def test_clamp_revise_on_spec_grants_one_pass_then_none(tmp_path: Path) -> None:
    """ORCH-256 (c): the settled ``revise`` on the unit's ``spec`` decision
    buys exactly one more pass; after it, a run without a new answer of the
    person gets none. The rider: the survey answers the scenarios loop's
    count (ORCH-258)."""
    from vsdd.state import verdicts

    root, key, run_id, cycle, dumped, live_items, live_sha = _three_passes(tmp_path)
    assert verdicts.rounds_used(root, "", workflow="feature") == 3
    code, out, err = _vsdd(root, key, "checkpoint", "feature", "--run", run_id, "--json",
                           home=tmp_path)
    assert code == 0, f"the checkpoint refused: {err} {out[:400]}"
    _settle(root, key, tmp_path, f"spec@{cycle}", "revise", "take one more pass",
            after_run=run_id)

    answer = _survey(root, key, tmp_path)
    # The clamp: 3 against a cap of 3 is answered 2, the granted pass fits.
    assert answer["rounds_used"] == 2, answer.get("rounds_used")
    frame = (answer.get("config") or {}).get("frame") or {}
    # The rider: the scenarios loop's count rides the answer, clamped the
    # same way while the person's answer stands unspent.
    assert frame.get("scenario_rounds_used") == 2, frame

    # The granted pass runs and is stored; no new answer of the person.
    reviews = _review_calls(dumped)
    record = _valid_pass_record(reviews["review-product-l1-p1"], answer["run_id"], 1, live_sha)
    record["data"]["coverage"] = [{"item": one, "state": "checked", "note": "shown"}
                                  for one in live_items]
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env

    payload = {
        **_HOOK_PAYLOAD_HEAD,
        "agent_type": "vsdd-factory:adversary",
        "agent_id": "agent-granted",
        "cwd": str(root),
        "tool_input": record,
    }
    code, out, err = run_hook(payload, "gate", entries=_entries(),
                              env=base_env(root))
    assert code == 0, f"the granted pass was refused: {out[:400]} {err[:200]}"
    assert verdicts.rounds_used(root, "", workflow="feature") == 4

    answer = _survey(root, key, tmp_path)
    # Spent: the granted run started after the settlement, so this run gets
    # no pass; the count is answered whole.
    assert answer["rounds_used"] == 4, answer.get("rounds_used")
    frame = (answer.get("config") or {}).get("frame") or {}
    assert frame.get("scenario_rounds_used") == 3, frame


def test_clamp_direct_on_blocked_grants_and_retry_does_not(tmp_path: Path) -> None:
    """ORCH-256 (c): a settled ``direct`` on the unit's ``blocked`` decision
    grants the one pass; a settled ``retry`` grants none."""
    root, key, run_id, cycle, dumped, live_items, live_sha = _three_passes(
        tmp_path / "direct", third_blocked=True)
    code, out, err = _vsdd(root, key, "checkpoint", "feature", "--run", run_id, "--json",
                           home=tmp_path)
    assert code == 0, f"the checkpoint refused: {err} {out[:400]}"
    blocked_id = _blocked_decision(json.loads(out))
    _settle(root, key, tmp_path, blocked_id, "direct", "go once more", after_run=run_id)
    answer = _survey(root, key, tmp_path)
    assert answer["rounds_used"] == 2, answer.get("rounds_used")

    root, key, run_id, cycle, dumped, live_items, live_sha = _three_passes(
        tmp_path / "retry", third_blocked=True)
    code, out, err = _vsdd(root, key, "checkpoint", "feature", "--run", run_id, "--json",
                           home=tmp_path)
    assert code == 0, f"the checkpoint refused: {err} {out[:400]}"
    blocked_id = _blocked_decision(json.loads(out))
    _settle(root, key, tmp_path, blocked_id, "retry", "", after_run=run_id)
    answer = _survey(root, key, tmp_path)
    assert answer["rounds_used"] == 3, answer.get("rounds_used")


def test_settle_waits_out_the_openers_second(tmp_path: Path) -> None:
    """ORCH-348: the settlement's wait, driven with a counted clock that
    stands in the opener's start second. The helper must sleep while the
    clock is still in that second, and the stamp the settled record carries
    is the stamp the helper returned: later than the opener's start, never
    ahead of the counted clock, in the store's whole-second form. A settled
    stamp written ahead of the clock, or a settlement that never waits,
    fails here (fix-review-data-r2-C1-1)."""
    import tests.unit.state_fixtures as fx
    from vsdd.state import decisions, runs
    from vsdd.state.store import parse_time

    started = "2026-12-04T11:50:56Z"
    root = fx.make_project(tmp_path)
    opener = runs.run_open(root, workflow="feature", cycle=fx.CYCLE,
                           session="sess", subject="R-1", now=started)
    decision = decisions.decision_open(root, cycle=fx.CYCLE, kind="spec",
                                       packet="# the counted settlement\n")

    start_epoch = parse_time(started)
    counted = [start_epoch + 0.5]  # the counted clock stands in the opener's own second
    waited: list[float] = []

    def clock() -> float:
        return counted[0]

    def sleep(amount: float) -> None:
        waited.append(amount)
        counted[0] += amount  # the counted clock runs while it sleeps

    record = _settle(root, "", tmp_path, decision["id"], "approve", "counted",
                     after_run=opener["id"], clock=clock, sleep=sleep)
    assert waited, "the helper must wait while the clock stands in the opener's second"
    settled = parse_time(str(record["settled"]))
    assert settled > start_epoch, (record["settled"], started)
    assert settled <= counted[0], (record["settled"], counted[0])
    assert str(record["settled"]) == _whole_second_stamp(counted[0]), record["settled"]


# ------------------------------------------------- the frame spec through the real survey


def _spec_grounding(root: Path) -> tuple[str, dict]:
    """The blocking finding of the specification loop, grounded on a
    specification file the project carries, and the project's head."""
    import subprocess

    from tests.unit import survey_plan_project as spp

    path = root / ".factory" / "specs" / "architecture" / "SS-01.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\nid: SS-01\ntitle: Core\nstatus: active\n---\n# Core\n\n"
        "## CAP-001: The capability\nThe capability the contract specifies.\n",
        encoding="utf-8")
    subprocess.run(["git", "add", "specs/architecture/SS-01.md"],
                   cwd=root / ".factory", check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "test: the contract"],
                   cwd=root / ".factory", check=True, capture_output=True)
    head = spp._head(root)
    finding = {
        "key": "code:specs:n1", "title": "The contract names no invariant",
        "severity": "high", "category": "code", "scope": "spec",
        "owner": "product-owner",
        "location": {"path": ".factory/specs/architecture/SS-01.md",
                     "line_start": 1, "line_end": 2},
        "spec_ref": "CAP-001", "repro": "read it", "observed": "wrong", "expected": "right",
    }
    return head, finding


def _spec_record(run_id: str, name: str, method: str, subject: str, pass_no: int,
                 head: str, finding: dict, items) -> dict:
    """One review pass of the spec workflow, its data in the schema's form."""
    return {
        "step": {"run": run_id, "workflow": "spec", "name": name, "subject": subject,
                 "attempt": 1, "method": method, "loop": 1, "pass": pass_no},
        "status": "done", "summary": "reviewed", "head": head,
        "data": {"reviewed_sha": head, "findings": [finding], "claim_checks": [],
                 "coverage": [{"item": one, "state": "checked", "note": "shown"}
                              for one in items]},
        "gates": [],
    }


def _store_record(root: Path, record: dict, agent_type: str, agent_id: str):
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env

    payload = {
        **_HOOK_PAYLOAD_HEAD,
        "agent_type": agent_type,
        "agent_id": agent_id,
        "cwd": str(root),
        "tool_input": record,
    }
    return run_hook(payload, "gate", entries=_entries(), env=base_env(root))


def _spec_three_passes(tmp_path: Path):
    """The specification frame at its cap through the real commands: three
    review-specs passes and three review-scenarios passes stored for the
    first run, the spec gate's answer standing, the checkpoint's close
    having opened the ``spec`` decision."""
    from tests.unit import survey_plan_project as spp

    root = spp.make(tmp_path / "spec-clamp")
    key = spp.caller_key(root)
    head, finding = _spec_grounding(root)
    code, out, err = _vsdd(root, key, "survey", "spec", "--json", home=tmp_path)
    assert code == 0, f"the survey refused: {code} {err} {out[:400]}"
    answer = json.loads(out)
    run_id, cycle = answer["run_id"], answer["cycle"]
    # The spec gate's answer stands for the close's checks stage; the passes
    # review the commit the gate measured, and cover the items it names.
    code, out, err = _vsdd(root, key, "gate", "spec", "--cycle", cycle, "--wait", "540",
                           "--json", home=tmp_path)
    assert code == 0, f"the gate refused: {code} {err} {out[:400]}"
    check = json.loads(out)
    sha = str(check.get("sha", "") or head)
    parts = ((check.get("metrics") or {}).get("items") or {})
    items = [one for part in ("product", "architecture", "ux")
             for one in parts.get(part, []) if isinstance(one, str)]
    for pass_no in (1, 2, 3):
        for method, subject, agent, aid in (
            ("review-specs", "", "vsdd-factory:adversary", "agent-spec-cap"),
            ("review-scenarios", "scenarios", "vsdd-factory:scenario-reviewer",
             "agent-spec-scen"),
        ):
            record = _spec_record(run_id, f"{method}-l1-p{pass_no}", method, subject,
                                  pass_no, sha, finding, items)
            code, out, err = _store_record(root, record, agent, aid)
            assert code == 0, f"{method} pass {pass_no}: refused: {out[:400]} {err[:200]}"
    return root, key, run_id, cycle, sha, finding, items


def test_clamp_through_survey_spec_grants_one_pass_then_none(tmp_path: Path) -> None:
    """ORCH-256 (c), the frame spec: three passes are stored, the ``spec``
    decision is open, the settled ``revise`` buys exactly one more pass
    through the real ``vsdd survey spec`` — ``rounds_used`` and the
    scenarios loop's count are answered 2 and 2, then 4 and 3."""
    root, key, run_id, cycle, sha, finding, items = _spec_three_passes(tmp_path)
    code, out, err = _vsdd(root, key, "checkpoint", "spec", "--run", run_id, "--json",
                           home=tmp_path)
    assert code == 0, f"the checkpoint refused: {err} {out[:400]}"
    _settle(root, key, tmp_path, f"spec@{cycle}", "revise", "take one more pass",
            after_run=run_id)

    code, out, err = _vsdd(root, key, "survey", "spec", "--json", home=tmp_path)
    assert code == 0, f"the survey refused: {code} {err} {out[:400]}"
    answer = json.loads(out)
    # The clamp: 3 against a cap of 3 is answered 2, the granted pass fits,
    # and the scenarios loop's count rides it.
    assert answer["rounds_used"] == 2, answer.get("rounds_used")
    frame = (answer.get("config") or {}).get("frame") or {}
    assert frame.get("scenario_rounds_used") == 2, frame

    # The granted pass runs and is stored; no new answer of the person.
    record = _spec_record(answer["run_id"], "review-specs-l1-p1", "review-specs",
                          "", 1, sha, finding, items)
    code, out, err = _store_record(root, record, "vsdd-factory:adversary",
                                   "agent-spec-granted")
    assert code == 0, f"the granted pass was refused: {out[:400]} {err[:200]}"

    code, out, err = _vsdd(root, key, "survey", "spec", "--json", home=tmp_path)
    assert code == 0, f"the survey refused: {code} {err} {out[:400]}"
    spent = json.loads(out)
    # Spent: the granted run started after the settlement, so this run gets
    # no pass; the scenarios loop's count stands at its whole 3.
    assert spent["rounds_used"] == 4, spent.get("rounds_used")
    frame = (spent.get("config") or {}).get("frame") or {}
    assert frame.get("scenario_rounds_used") == 3, frame


# --------------------------------------------------------- the blocked exemption


def test_blocked_review_result_carries_no_review_data(tmp_path: Path) -> None:
    """ORCH-256 (b)'s blocked exemption: a review method's ``blocked`` result
    with empty data is stored — a reviewer that answers blocked carries no
    counted coverage — and a ``done`` result with the same data is refused."""
    from vsdd.state.steps import steps_list

    root, key, run_id, cycle, dumped = _open_cycle(tmp_path)
    reviews = _review_calls(dumped)
    call = reviews["review-product-l1-p1"]
    bent = json.loads(json.dumps(call["result"]))
    bent["step"]["run"] = run_id
    bent["data"] = {}

    # done with the empty data: refused, the failing key named.
    done = json.loads(json.dumps(bent))
    code, out, err = _store_record(root, done, call["agent_type"], "agent-blocked-done")
    assert code != 0, f"the hook runner took a done review record without data: {out[:400]}"
    assert "fails review-data" in err, f"{out[:400]} {err[:400]}"
    before = len(steps_list(root, run_id))

    # blocked with the same data: stored, for it names no counted coverage.
    blocked = json.loads(json.dumps(bent))
    blocked.update(status="blocked", summary="the request file is missing",
                   blocked={"kind": "reviewer_blocked",
                            "reason": "the request file is missing"})
    code, out, err = _store_record(root, blocked, call["agent_type"], "agent-blocked-cap")
    assert code == 0, f"the blocked result was refused: {out[:400]} {err[:200]}"
    assert len(steps_list(root, run_id)) == before + 1, "the blocked result is not stored"


# ------------------------------------------------- the store's refusal order


def test_store_refuses_run_not_live_before_the_review_data(tmp_path: Path) -> None:
    """fix-review-data-r3-C1-1: the joined region of store_step keeps
    ORCH-170's order — the run's liveness is judged before the review data.
    An admitted (shipped) origin verdict, a run that has ended, a ``done``
    review-method record whose data fails review-data: the refusal is
    ``run_not_live``, never ``schema_invalid``."""
    import pytest

    import tests.unit.state_fixtures as fx
    from tests.unit.caller_markers import shipped
    from vsdd.state import runs
    from vsdd.state.steps import store_step
    from vsdd.state.store import StoreRefused

    root = fx.make_project(tmp_path)
    run = runs.run_open(root, workflow="feature", cycle=fx.CYCLE,
                        session=SESSION, subject="R-1")
    runs.run_end(root, run["id"])
    record = {
        "step": {"run": run["id"], "workflow": "feature",
                 "name": "review-specs-l1-p1", "subject": "", "attempt": 1,
                 "method": "review-specs", "loop": 1, "pass": 1},
        "status": "done", "summary": "reviewed", "head": "abc",
        "data": {},
        "gates": [],
    }
    with pytest.raises(StoreRefused) as exc:
        store_step(root, record, "vsdd-factory:adversary", "",
                   agent_id="agent-order", origin=shipped())
    assert exc.value.code == "run_not_live", (exc.value.code, str(exc.value))


# ------------------------------------------------------------ the uncounted fault


def test_uncounted_names_a_read_fault(tmp_path: Path, monkeypatch) -> None:
    """fix-review-data-C1-5: a fault of the rebuild is named in the hold,
    never swallowed into the silent ``failed (no_result)``."""
    import vsdd.state.surveys.row_stages as row_stages
    from vsdd.state import verdicts
    from vsdd.state.store import StoreError

    def boom(*_args, **_kwargs):
        raise StoreError("corrupt", "a step record does not parse")

    monkeypatch.setattr(verdicts, "rebuilt", boom)
    text = row_stages._uncounted(tmp_path, "", "feature")
    assert "cannot be read" in text, text
    assert "a step record does not parse" in text, text


# ------------------------------------------------------------ the intake's scope


def test_intake_covers_keep_the_agents_scope(tmp_path: Path) -> None:
    """co-spec-late-C1-8: a done intake step's covers are kept only within
    the claiming agent's scope — the product-owner's ``intake`` its three
    stages, the architect's ``intake-retry1`` its two — as the script's
    ``readCovers`` keeps them; a claim outside the scope is left out, so a
    resumed run's ``todo`` does not skip the other agent's stage on it.
    The records are stored through the real hook runner. The survey's own
    done list carries a second, unfiltered reader of ``covers``
    (``surveys/done.py``::_covers, another unit's file): what this fix owns
    is the ``_intake_covers`` list the rows and the checkpoint add."""
    from tests.unit import survey_plan_project as spp
    from vsdd.state.surveys.row_stages import _intake_covers

    root = spp.make(tmp_path / "intake-scope")
    key = spp.caller_key(root)
    head = spp._head(root)
    code, out, err = _vsdd(root, key, "survey", "spec", "--json", home=tmp_path)
    assert code == 0, f"the survey refused: {code} {err} {out[:400]}"
    answer = json.loads(out)
    run_id = answer["run_id"]

    def intake(name: str, agent_type: str, agent_id: str, covers: list) -> None:
        record = {
            "step": {"run": run_id, "workflow": "spec", "name": name,
                     "subject": "", "attempt": 1, "method": "intake",
                     "loop": 1, "pass": 1},
            "status": "done", "summary": "took in the sources", "head": head,
            "data": {"covers": covers}, "gates": [],
        }
        code, out, err = _store_record(root, record, agent_type, agent_id)
        assert code == 0, f"{name}: refused: {out[:400]} {err[:200]}"

    # The product-owner claims the architect's architecture, the architect
    # the product-owner's scenarios: both out-of-scope.
    intake("intake", "vsdd-factory:product-owner", "agent-po-intake",
           ["domain", "contracts", "architecture"])
    intake("intake-retry1", "vsdd-factory:architect", "agent-arch-intake",
           ["assessments", "scenarios"])

    kept = _intake_covers(root, run_id)
    for one in ("domain", "contracts", "assessments"):
        assert one in kept, (one, kept)
    # The out-of-scope claims are left out.
    assert "architecture" not in kept, kept
    assert "scenarios" not in kept, kept


def test_intake_scope_ties_spec_claimable() -> None:
    """co-spec-late-C1-8, the table's one other home: the script's
    ``CLAIMABLE`` in workflows/spec.js, which ``readCovers`` reads, keeps the
    same names as INTAKE_SCOPE, agent for step; the test fails when one of
    the two changes alone."""
    import re

    from vsdd.state.surveys.row_stages import INTAKE_SCOPE

    text = (NEXT / "plugins" / "vsdd-factory" / "workflows" / "spec.js").read_text(
        encoding="utf-8")
    match = re.search(r"const CLAIMABLE = (\{.+?\})", text, re.S)
    assert match, "spec.js's CLAIMABLE table is gone"
    # The script's step names, agent for step: the product-owner's intake
    # step is ``intake``, the architect's ``intake-retry1``.
    step_of = {"product-owner": "intake", "architect": "intake-retry1"}
    for who, name in step_of.items():
        seg = re.search(rf"'?{who}'?\s*:\s*\[(.*?)\]", match.group(1), re.S)
        assert seg, f"CLAIMABLE holds no row for {who}"
        claimed = re.findall(r"'([^']+)'", seg.group(1))
        assert set(claimed) == set(INTAKE_SCOPE[name]), (who, claimed)
