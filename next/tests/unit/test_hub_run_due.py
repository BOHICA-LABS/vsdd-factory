"""The due stages of the route (plan widen/wave-5 hub-run.md 3.4, section
7's ``u::`` rows): every condition of the four rows worked by hand, both
sides (u::examples); the route's ``multi`` answer with ``args.stage``
(u::route); the one hub head (u::head)."""

from __future__ import annotations

from pathlib import Path

from tests.unit.hub_run_project import (
    SESSION,
    git_identity,  # noqa: F401  (autouse: the identity of every commit below)
    make,
    make_with_split,
    vsdd,
)

def _config(hub: Path):
    from vsdd.config import load

    return load(hub / ".factory" / "factory.toml")


def test_examples(tmp_path):
    """3.4, every row, both sides (u::examples, WR-hub-run-11): the split
    row follows the decision (open, unapproved, approved) and the
    subsystems; synthesize the baselines and the unowned member; contracts
    the pairs; integrate the command, the cycle, the gate's evidence, the
    closed wave and verify_ready."""
    from tests.unit.hub_run_project import subsystem_and_contract_files
    from vsdd.gates import hubdue as DU
    from vsdd.state.decisions import decision_open
    from vsdd.state.digests import spec_digest

    hub = make(tmp_path)
    config = _config(hub)
    # split: no decision, no due
    assert DU.split(hub, config) is False
    subsystem_and_contract_files(hub)
    _third(hub)
    # the orphan subsystem names a member no entry holds; the decision is
    # opened over the spec digest as it stands with it, and while the
    # decision is open and not approved the approved-status clause holds the
    # row down (WR-hub-run-11) — under the approval the split is due
    _fourth(hub)
    digest, files = spec_digest(hub)
    decision_open(hub, cycle="c-1", kind="spec", packet="spec", digest=digest,
                  files=files, reason="split the hub")
    assert DU.split(hub, config) is False
    from vsdd.state.decisions import settle_decision

    settle_decision(hub, "spec", "approve", {"topology": "split"},
                    "split the hub", SESSION)
    assert DU.split(hub, config) is True
    # the topology clause: an approval that settled topology=single holds
    # the row down although the orphan stands (WR-hub-run-11's starter)
    digest, files = spec_digest(hub)
    decision_open(hub, cycle="c-1", kind="spec", packet="spec", digest=digest,
                  files=files, reason="keep the hub whole")
    settle_decision(hub, "spec", "approve", {"topology": "single"},
                    "keep the hub whole", SESSION)
    assert DU.split(hub, config) is False
    # contracts: a new pair is due
    assert DU.contracts(hub, config) is True
    # synthesize: a member exists, none baselined, and `web` unowned by the
    # subsystems: the baselines clause holds the row down (WR-hub-run-11)
    _withdraw_web_repo(hub)
    _baseline(hub, {"api"})
    assert DU.synthesize(hub, config) is False
    # every member baselined, `web` still unowned: due
    _baseline(hub, {"api", "web"})
    assert DU.synthesize(hub, config) is True
    # the stage is not due while the latest standing spec decision is
    # settled revise or rejected (co-final-product-278-C1-1): a revise or a
    # drop of the specification sends the hub back to its ingest, the
    # walk's own answer, as at a single project
    digest, files = spec_digest(hub)
    decision_open(hub, cycle="c-1", kind="spec", packet="spec", digest=digest,
                  files=files, reason="the revise world")
    settle_decision(hub, "spec", "revise", {}, "do the recovery again", SESSION)
    assert DU.synthesize(hub, config) is False
    digest, files = spec_digest(hub)
    decision_open(hub, cycle="c-1", kind="spec", packet="spec", digest=digest,
                  files=files, reason="the drop world")
    settle_decision(hub, "spec", "drop", {}, "", SESSION)
    assert DU.synthesize(hub, config) is False
    # the newest place two records share (D4): the record the order reads
    # latest is the settled drop (spec@c-1, `rejected`) — at the same
    # `follows` the qualified id breaks the tie and '.' sorts before '@' —
    # the hand record spec.z@c-1 below is a settled revise, and the stage
    # is due because the newest place is shared: no settled decision is
    # read from it (co-final-product-278-r3-C1-1's second cell)
    from vsdd.state import decisions as decisions_mod

    latest = decisions_mod.latest_decision(hub, "spec")
    assert latest is not None and isinstance(latest[1].get("follows"), int), latest
    _hand_spec_decision(hub, "c-1", ident="spec.z", follows=latest[1]["follows"],
                        status="revise", choice="revise")
    latest = decisions_mod.latest_decision(hub, "spec")
    assert latest[0] == "spec@c-1" and latest[1]["status"] == "rejected", latest
    assert sorted(decisions_mod.order_problem(hub, "spec")) == [
        "spec.z@c-1", "spec@c-1"]
    assert DU.synthesize(hub, config) is True
    # the latest spec decision open and not settled: the stage is due
    # (co-final-product-278-r3-C1-1's first cell)
    digest, files = spec_digest(hub)
    decision_open(hub, cycle="c-1", kind="spec", packet="spec", digest=digest,
                  files=files, reason="the open world")
    assert DU.synthesize(hub, config) is True
    # integrate: no command is configured: not due
    assert DU.integrate(hub, config) is False


def test_split_not_due_when_no_member_is_orphaned(tmp_path):
    """3.4's split row, the row's own False (WR-hub-run-11): the decision
    stands approved with the split's topology and every active subsystem's
    ``repo`` is an entry — no member is owed, the row is not due."""
    from vsdd.gates import hubdue as DU

    hub = make_with_split(tmp_path)
    assert DU.split(hub, _config(hub)) is False


def _hand_spec_decision(hub: Path, cycle: str, *, ident: str, follows: int,
                        status: str, choice: str) -> None:
    """A ``spec`` decision record written by hand at the given place: what a
    fetched record of an older clone holds (the D4 device of
    test_team_records_decisions; two clones racing share the greatest
    place)."""
    from vsdd.state.decisions import RECORD_CAP, _decision_path
    from vsdd.state.store import write_record

    record = {
        "id": ident,
        "kind": "spec",
        "status": status,
        "choice": choice,
        "values": {},
        "note": "",
        "digest": "",
        "opened": "2026-12-01T10:00:00Z",
        "settled": "2026-12-01T10:00:00Z",
        "settled_by": "terminal",
        "settled_by_session": "",
        "follows": follows,
    }
    path = _decision_path(hub, cycle, ident)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, record, cap=RECORD_CAP, schema="decision-record")


def _withdraw_web_repo(hub: Path) -> None:
    """SS-02's ``repo`` key withdrawn: `web` is the member no active
    subsystem names, `synthesize`'s due part."""
    architecture = hub / ".factory" / "specs" / "architecture"
    text = (architecture / "SS-02.md").read_text(encoding="utf-8")
    (architecture / "SS-02.md").write_text(text.replace("repo: web", "repo: "),
                                           encoding="utf-8")


def _baseline(hub: Path, names: set) -> None:
    """Every named member's ``ingest`` baseline record, written at the
    member's head beside its closed standing closure — the state the one
    reader of a member's baseline reads
    (:func:`vsdd.state.surveys.feature.members_without_baseline`; the
    model is ``test_hub_run_repos._baseline_records``)."""
    from vsdd.gates.baseline import create
    from vsdd.state import cycles
    from vsdd.state import hub as state_hub
    from vsdd.state.surveys.feature import members_without_baseline

    heads = state_hub.hub_heads(hub)
    for name in sorted(names):
        create(hub, "ingest", head=heads[name], repo=name)

        def close_it(record: dict) -> None:
            record["state"] = "closed"

        cycles.closure_update(hub, cycles.STANDING, "ingest", name, close_it)
    waiting = members_without_baseline(hub)
    assert not set(names) & set(waiting), waiting


def _third(hub: Path) -> None:
    """An active subsystem whose ``repo`` is an entry."""
    architecture = hub / ".factory" / "specs" / "architecture"
    architecture.mkdir(parents=True, exist_ok=True)
    (architecture / "SS-04.md").write_text(
        "---\nid: SS-04\ntitle: \"The third\"\nstatus: active\nrepo: api\n---\n",
        encoding="utf-8",
    )


def _fourth(hub: Path) -> None:
    """An active subsystem whose ``repo`` is no [[repo]] entry: the split is
    due (3.4's first row)."""
    architecture = hub / ".factory" / "specs" / "architecture"
    architecture.mkdir(parents=True, exist_ok=True)
    (architecture / "SS-05.md").write_text(
        "---\nid: SS-05\ntitle: \"The orphan\"\nstatus: active\nrepo: app\n---\n",
        encoding="utf-8",
    )


def _set_integration_command(hub: Path, command: str, tmp_path) -> None:
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(hub), "config", "set", "commands.integration", command],
        stdout=out, stderr=err, stdin_tty=True, environ={"HOME": str(tmp_path)},
    )
    assert code == 0, (out.getvalue(), err.getvalue())


def test_integrate_without_a_cycle_or_a_command_is_not_due(tmp_path):
    """3.4's integrate row: with the command configured but no cycle open the
    stage is not due (u::examples, the no-cycle leg)."""
    from vsdd.gates import hubdue as DU

    hub = make(tmp_path, cycles=False)
    _set_integration_command(hub, "bash -c 'true'", tmp_path)
    config = _config(hub)
    assert DU.integrate(hub, config) is False


def test_integrate_no_command_with_a_closed_wave_is_not_due(tmp_path):
    """3.4's integrate row, the command clause (WR-hub-run-11): the cycle
    open and a wave of it closed, but no ``commands.integration`` set —
    the row is not due, its measure unasked."""
    from tests.unit.hub_run_project import write_cycle_story
    from vsdd.gates import hubdue as DU
    from vsdd.state import cycles

    hub = make(tmp_path)
    config = _config(hub)
    write_cycle_story(hub, "S-1.01", "medium", "api")

    def place(record: dict) -> None:
        record["waves"] = {"W-1": ["S-1.01"]}

    cycles.closure_update(hub, "c-1", "plan", "", place)
    for name in ("api", "web"):
        def close_it(record: dict) -> None:
            record["state"] = "closed"

        cycles.closure_update(hub, "c-1", "wave", f"W-1.{name}", close_it)
    assert DU.integrate(hub, config) is False


def test_integrate_legs_of_the_open_cycle(tmp_path):
    """3.4's integrate row with a cycle open (u::examples, WR-hub-run-11):
    the gate's evidence not held, a wave of the cycle placed with a story
    whose part stands open and verify_ready unmet: not due; that wave part
    closed: due; the evidence held at the hub head: not due again."""
    from tests.unit.hub_run_project import run_id_of, write_cycle_story
    from vsdd.gates import hubdue as DU
    from vsdd.state import cycles

    hub = make(tmp_path)
    _set_integration_command(hub, "bash -c 'true'", tmp_path)
    config = _config(hub)
    # the wave placed with one story of `api`, whose part stands open
    write_cycle_story(hub, "S-1.01", "medium", "api")

    def place(record: dict) -> None:
        record["waves"] = {"W-1": ["S-1.01"]}

    cycles.closure_update(hub, "c-1", "plan", "", place)
    # the cycle open, the gate never measured, the wave open, the plan open:
    # verify_ready's first clause does not hold: not due
    assert DU.integrate(hub, config) is False
    # the wave's parts closed: due
    for name in ("api", "web"):
        def close_it(record: dict) -> None:
            record["state"] = "closed"

        cycles.closure_update(hub, "c-1", "wave", f"W-1.{name}", close_it)
    assert DU.integrate(hub, config) is True
    # the gate's evidence holds passed at the head: not due again
    run = run_id_of(hub)
    code, out, err = vsdd(hub, "gate", "integration", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert DU.integrate(hub, config) is False


def test_integrate_by_verify_ready_without_a_closed_wave(tmp_path):
    """3.4's integrate row (u::examples, WR-hub-run-11): no wave closed, the
    plan of the standard product cycle closed — the first clause of
    `verify_ready` holds, the row is due."""
    from vsdd.gates import hubdue as DU
    from vsdd.state import cycles

    hub = make(tmp_path)
    _set_integration_command(hub, "bash -c 'true'", tmp_path)

    def close_it(record: dict) -> None:
        record["state"] = "closed"

    cycles.closure_update(hub, "c-1", "plan", "", close_it)
    assert DU.integrate(hub, _config(hub)) is True


def test_due_rows_answer_true_when_the_configuration_does_not_load(tmp_path):
    """3.4's rule (WR-hub-run-5): a row that cannot measure answers true.
    For every stage of SH.DUE, on a factory.toml that does not parse:
    SH.due_row is True, the close does not close, and the frame answers the
    hub's refusal rather than a due list that hides the row."""
    import pytest

    from vsdd.cli.dispatch import Refuse
    from vsdd.state import hub as SH
    from vsdd.state.surveys.multi import close_rule, frame_config

    hub = make(tmp_path)
    (hub / ".factory" / "factory.toml").write_text("not toml at all [[[",
                                                   encoding="utf-8")
    for stage in SH.DUE:
        assert SH.due_row(stage)(hub) is True, stage
    import types

    ctx = types.SimpleNamespace(root=hub, cycle="c-1")
    assert close_rule(ctx) is False, "the close closed over an unmeasurable row"
    with pytest.raises(Refuse):
        frame_config(ctx)


def test_route(tmp_path):
    """u::route (WR-hub-run-10): after the split ran, the route's ``multi``
    answer names the first due stage unconditionally — `contracts`."""
    from vsdd.gates import repos as RP
    from vsdd.state.route import next_step

    hub = make_with_split(tmp_path)
    answer = RP.split(hub)
    assert answer["ok"] is True, answer
    answer = next_step(hub)
    assert answer.get("command") == "multi", answer
    assert answer.get("args") == {"stage": "contracts"}, answer


def test_head(tmp_path):
    """u::head: ``SH.head_of(SH.hub_heads(...))`` is ``SH.head`` over every
    member's site, a member with no story counted; a member not cloned is
    the ``HubError``."""
    from tests.unit.hub_project import MEMBERS
    from vsdd import hub as vh
    from vsdd.state import hub as SH

    hub = make(tmp_path)
    config = _config(hub)
    heads = SH.hub_heads(hub, config)
    assert set(heads) == {name for name, _rel in MEMBERS}
    sites = [SH.site(hub, name) for name, _rel in MEMBERS]
    assert SH.head_of(heads) == SH.head(sites)
    # one string: the head of the hub changes when a member's head does
    before = SH.head_of(heads)
    _commit_member(hub, "api")
    assert SH.head_of(SH.hub_heads(hub, config)) != before
    # the map reads the integration branch's head, not the checkout's HEAD:
    # a member checked out on another branch still measures at its
    # integration head (WR-hub-run-6)
    import subprocess

    member = hub / "repos" / "api"
    subprocess.run(["git", "checkout", "-q", "-b", "feature-other"], cwd=str(member),
                   check=True, capture_output=True, text=True)
    (member / "branch.md").write_text("on the branch\n", encoding="utf-8")
    for argv in (["add", "-A"], ["commit", "-qm", "on the branch"]):
        subprocess.run(["git", "-C", str(member), *argv], check=True,
                       capture_output=True, text=True)
    reread = SH.hub_heads(hub, config)
    branch_head = subprocess.run(["git", "-C", str(member), "rev-parse", "HEAD"],
                                 check=True, capture_output=True, text=True).stdout.strip()
    named = SH.site(hub, "api").branch
    integration_head = subprocess.run(
        ["git", "-C", str(member), "rev-parse", named], check=True,
        capture_output=True, text=True).stdout.strip()
    assert reread["api"] == integration_head != branch_head, (reread, branch_head)
    # a member not cloned is a HubError of the member_missing code
    import shutil

    shutil.rmtree(hub / "repos" / "web é")
    try:
        SH.hub_heads(hub, config)
        raise AssertionError("a member not cloned raised nothing")
    except vh.HubError as exc:
        assert exc.code == "member_missing"


def _commit_member(hub: Path, name: str) -> None:
    import subprocess

    member = hub / "repos" / name
    (member / "work.md").write_text("work\n", encoding="utf-8")
    for argv in (["add", "-A"], ["commit", "-qm", "the change"]):
        subprocess.run(["git", "-C", str(member), *argv], check=True,
                       capture_output=True, text=True)


def json_obj(out: str) -> dict:
    import json

    return json.loads(out)


def test_a_row_that_cannot_measure_answers_true(tmp_path, monkeypatch):
    """3.4's rule, each row's own answer (WR-hub-run-11 part 2): the
    measurement raising inside the row's ``try`` — the decision read, the
    member names, the contract pairs, the integration command — answers
    ``True``: due, and the stage's own command says why."""
    from vsdd.gates import hubdue as DU

    hub = make(tmp_path)
    config = _config(hub)

    def blows(*_args, **_kwargs):
        raise OSError("the measure blows")

    import vsdd.gates.gate_contracts as gc
    import vsdd.gates.gate_integration as gi
    import vsdd.hub as vh
    import vsdd.state.decisions as dec

    monkeypatch.setattr(dec, "latest_decision", blows)
    monkeypatch.setattr(vh, "names", blows)
    monkeypatch.setattr(gc, "pairs", blows)
    monkeypatch.setattr(gi, "_integration_command", blows)
    assert DU.split(hub, config) is True
    assert DU.synthesize(hub, config) is True
    assert DU.contracts(hub, config) is True
    assert DU.integrate(hub, config) is True


def test_the_narrowed_due_loop_handlers_hold_a_store_failure(tmp_path, monkeypatch):
    """The five narrowed handlers of ``surveys/multi.py`` are reached
    (widen-hub-run-r1-C1-1): a due row whose store read raises
    ``StoreCorrupt`` — the frame lists every stage due, the close holds the
    run open, and the idle row keeps the stuck decision."""
    import types

    from vsdd.state import hub as SH
    from vsdd.state.store import StoreCorrupt
    from vsdd.state.surveys.multi import _multi_idle, close_rule, frame_config

    hub = make(tmp_path)

    def rows_raise(stage):
        def row(_root):
            raise StoreCorrupt("corrupt", f"{stage} cannot be read")

        return row

    monkeypatch.setattr(SH, "due_row", rows_raise)
    ctx = types.SimpleNamespace(root=hub, cycle="c-1")
    assert frame_config(ctx)["due"] == list(SH.DUE)
    assert close_rule(ctx) is False
    stuck = {"decision": {"detail": {"reason": "stuck"}}}
    idle = types.SimpleNamespace(frame=types.SimpleNamespace(workflow="multi"),
                                 root=hub, assessed=stuck)
    _multi_idle(idle)
    assert stuck["decision"] is not None, "the blocked step's decision was dropped"


def test_decision_kind_of_a_run_the_store_cannot_answer(tmp_path, monkeypatch):
    """The narrowed ``decision_kind`` (WR-hub-run-C2-2): a run the store
    does not know holds no amendment — the close answers ``""``."""
    import types

    from vsdd.state import runs
    from vsdd.state.store import StoreRefused
    from vsdd.state.surveys.multi import decision_kind

    hub = make(tmp_path)

    def blown(root, run_id):
        raise StoreRefused("run_unknown", f"no run {run_id}")

    monkeypatch.setattr(runs, "run_require", blown)
    answer = decision_kind(types.SimpleNamespace(root=hub, run_id="r-x"))
    assert answer == ""


def test_survey_begin_marks_no_amendment_when_the_decision_cannot_be_read(tmp_path, monkeypatch):
    """The narrowed ``survey_begin`` (WR-hub-run-C2-2): a decision the
    store cannot read marks nothing — the function returns, the run's own
    record keeps no amendment, no crash (5.1)."""
    import types

    from vsdd.state import decisions, runs
    from vsdd.state.store import StoreCorrupt
    from vsdd.state.surveys.multi import survey_begin
    from tests.unit.hub_run_project import run_id_of

    hub = make(tmp_path)
    run_id = run_id_of(hub)

    def blown(root, kind):
        raise StoreCorrupt("corrupt", "the decision cannot be read")

    def rows_due(stage):
        def row(_root):
            return True

        return row

    monkeypatch.setattr(decisions, "latest_decision", blown)
    import vsdd.state.hub as SH

    monkeypatch.setattr(SH, "due_row", rows_due)
    survey_begin(types.SimpleNamespace(root=hub, run_id=run_id))
    record = runs.run_read(hub, run_id)
    assert not record.get("amendment"), record


def test_synthesize_without_members_is_not_due(tmp_path, monkeypatch):
    """3.4's synthesize row, the members clause: a hub whose configuration
    holds no member is not due."""
    import vsdd.hub as vh
    from vsdd.gates import hubdue as DU

    hub = make(tmp_path)
    monkeypatch.setattr(vh, "names", lambda *_args, **_kwargs: [])
    assert DU.synthesize(hub, _config(hub)) is False


def test_every_return_branch_of_the_due_rows_is_named_by_a_break():
    """3.4's clause table (WR-hub-run-11): every return branch of
    hubdue.py's four row functions is named by a break of
    hub_run_breaks.json, the clause a ``u::`` leg holds both ways. The four
    ``except`` answers are each row's own rule that a row which cannot
    measure answers true (3.4), named by its row's break and held by
    ``test_a_row_that_cannot_measure_answers_true``."""
    import ast
    import json as _json
    from pathlib import Path

    from vsdd.gates import hubdue as DU

    break_rows = _json.loads(
        (Path(__file__).resolve().parent / "hub_run_breaks.json")
        .read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in break_rows}
    named = {
        "split": {
            "if latest is None: return False": "du-split-decision-present",
            "if record.get('status') != 'approved': return False":
                "du-split-approved-clause",
            "if (record.get('values') or {}).get('topology') != 'split': return False":
                "du-split-topology-clause",
            "if name and name not in entries: return True": "du-split-orphan-clause",
            "return False": "du-split-no-orphan",
            "except Exception: return True": "du-split-unmeasurable",
        },
        "synthesize": {
            "if not names: return False": "du-synth-members-clause",
            "if any((name in waiting for name in names)): return False":
                "du-synth-baselines",
            "if decisions.decision_status(root, latest[0]) in ('revise', 'rejected'): return False":
                "du-synth-spec-revised",
            "return any((name not in owned for name in names))":
                "du-synth-unowned-clause",
            "except Exception: return True": "du-synth-unmeasurable",
        },
        "contracts": {
            "return any((state in ('new', 'changed') for state in states.values()))":
                "du-contracts-pair-clause",
            "except Exception: return True": "du-contracts-unmeasurable",
        },
        "integrate": {
            "if not GI._integration_command(config): return False":
                "du-integrate-command-clause",
            "if not open_cycles: return False": "du-integrate-condition-dropped",
            "if GI.passed_at(root, config): return False": "du-integrate-passed-clause",
            "if SH.wave_closed(root, cycle, wave): return True":
                "du-integrate-wave-closed",
            "return bool(met)": "du-integrate-verify-ready",
            "except Exception: return True": "du-integrate-unmeasurable",
        },
    }
    source = Path(DU.__file__).resolve().read_text(encoding="utf-8")
    tree = ast.parse(source)
    parents = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[child] = parent
    for fn, table in named.items():
        node = next(one for one in tree.body
                    if isinstance(one, ast.FunctionDef) and one.name == fn)
        seen: dict = {}
        for one in ast.walk(node):
            if not isinstance(one, ast.Return):
                continue
            parent = parents[one]
            value = ast.unparse(one.value) if one.value is not None else "None"
            if isinstance(parent, ast.If) and one in parent.body:
                key = f"if {ast.unparse(parent.test)}: return {value}"
            elif isinstance(parent, ast.ExceptHandler):
                key = f"except {ast.unparse(parent.type)}: return {value}"
            else:
                key = f"return {value}"
            seen[key] = named[fn].get(key)
        missing = {key: bid for key, bid in seen.items() if bid is None}
        assert not missing, f"{fn}: return branches no break names: {missing}"
        extra = set(table) - set(seen)
        assert not extra, f"{fn}: breaks named for branches that are gone: {extra}"
        for key, bid in table.items():
            row = by_id.get(bid)
            assert row is not None, f"{fn}: {key!r} names break {bid!r}: none"
            assert row["tests"], f"{bid}: no test carries the break"
