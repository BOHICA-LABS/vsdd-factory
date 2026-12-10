"""The ``repos split`` and ``repos scan`` tests (plan widen/wave-5
hub-run.md 3.2, 3.3, section 7's ``p::`` rows): every path of the split,
the kill points, the refusals and their remedies, the destructive-action
proofs, and the scan's walk and edges. Real command, real hub, no stubs."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.unit.hub_run_project import (
    SESSION,
    git_identity,  # noqa: F401  (autouse: the identity of every commit below)
    make,
    make_with_split,
    run_id_of,
    subsystem_and_contract_files,
    vsdd,
)

# ---------------------------------------------------------------- p::split ---


def test_split(tmp_path):
    """3.2's happy path: an entry a member, the new last, the text a
    superset, nothing else changed. A third subsystem names a member no
    entry holds yet: the split makes it."""
    hub = make_with_split(tmp_path, third=True)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True and data["error"] == ""
    names = [row["name"] for row in data["repos"]]
    assert names == ["api", "web", "app"]
    app = hub / "repos" / "app"
    assert (app / ".git").is_dir()
    # F1: a first empty commit stands; the head answers
    head = _git_out(app, "rev-parse", "HEAD")
    assert len(head) == 40
    # the exclude line: the member is hidden from the hub's status
    exclude = (hub / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    assert "repos/app/" in exclude
    # the url is the member's path (D4)
    assert data["repos"][-1]["url"].endswith("repos/app")
    # the appended text keeps the old text as its prefix and the loader passes
    text = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert "[[repo]]" in text
    code, out, err = vsdd(hub, "config", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)


def _write_subsystem(hub: Path, ident: str, repo: str, depends: str = "") -> None:
    architecture = hub / ".factory" / "specs" / "architecture"
    architecture.mkdir(parents=True, exist_ok=True)
    rows = [
        "---",
        f"id: {ident}",
        f'title: "The {repo} subsystem"',
        "status: active",
        f"repo: {repo}",
    ]
    if depends:
        rows.append(f"depends_on: [{depends}]")
    rows.extend(["---", "", "## Behavior", "", f"The {repo} subsystem holds.", ""])
    (architecture / f"{ident}.md").write_text("\n".join(rows), encoding="utf-8")


def _write_contract(hub: Path, ident: str, subsystem: str) -> None:
    group, _, number = ident.partition(".")
    area = ".".join(ident.split(".")[:2])
    contracts = hub / ".factory" / "specs" / "product" / "contracts" / area
    contracts.mkdir(parents=True, exist_ok=True)
    (contracts / f"{ident}.md").write_text(
        "\n".join([
            "---",
            f"id: {ident}",
            f'title: "The {subsystem} contract"',
            "status: draft",
            f"subsystem: {subsystem}",
            "capability: CAP-01",
            "origin: new",
            "---",
            "",
            "## Behavior",
            "",
            "The contract holds.",
            "",
        ]),
        encoding="utf-8",
    )


def test_split_twice_adopts_and_adds_nothing(tmp_path):
    """The second run adopts what the first made and appends nothing."""
    hub = make_with_split(tmp_path)
    code, out, _err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, out
    before = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    after = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert before == after


_DECIDE = ("repos split: no approved spec decision chose topology=split: "
           "vsdd decide spec approve topology=split")
_STAGE = ("repos split: no approved spec decision chose topology=split: "
          "run /vsdd-factory:multi stage=synthesize")
_INGEST = ("repos split: no approved spec decision chose topology=split: "
           "run /vsdd-factory:ingest")
_SPEC = ("repos split: no approved spec decision chose topology=split: "
         "run /vsdd-factory:spec")
_BRIEF = ("repos split: no approved spec decision chose topology=split: "
          "run /vsdd-factory:brief")
_BRIEF_OPEN = ("repos split: no approved spec decision chose topology=split: "
               "the brief decision is open: vsdd decide brief approve")
_NOREOPEN_ROUTE = ("repos split: no approved spec decision chose topology=split: "
                   "no command re-opens the decision: ")
_NOREOPEN = _NOREOPEN_ROUTE + "run /vsdd-factory:multi stage=contracts"
_NOREOPEN_STEADY = (_NOREOPEN_ROUTE
                    + "the lines to add to factory.toml: [commands] test = "
                      "<the project's test command> and test_report = "
                      "<the project's test_report command>")
_NOREOPEN_DONE = _NOREOPEN_ROUTE + "nothing is due at the hub"

#: The literal answers of the hub route in the states the route rows
#: build (widen-hub-run-r2-C2-1): the route rows pin them literally, not
#: only the test's copy of the rendering.
_ROUTE_LITERALS = {
    "approved-single, no consumed interface": _NOREOPEN_STEADY,
    "approved-single, the contracts gate passed": _NOREOPEN_STEADY,
    "approved-single, the cycle closed": _NOREOPEN_DONE,
}


def _route_remedy(step: dict) -> str:
    """The route's answer rendered as M4's step is printed — the test's own
    rendering, never the code's (WR-hub-run-11): a workflow answer as
    ``run /vsdd-factory:<command>`` followed by every argument of the
    answer as ``<key>=<value>``, in the answer's order; a ``done`` answer
    by the fixed line that names no flow; a human answer by its reason
    (widen-hub-run-r2-C2-1)."""
    if step.get("kind") == "workflow":
        args = step.get("args") or {}
        rendered = "run /vsdd-factory:" + str(step.get("command", ""))
        for key, value in args.items():
            rendered += f" {key}={value}"
        return rendered
    if step.get("kind") == "done":
        return "nothing is due at the hub"
    return str((step.get("args") or {}).get("reason", ""))


def _end_runs(hub) -> None:
    """Every live run lock of the hub, ended: the contracts gate the row
    runs begins one (``run_id_of``), and the route answer the row asserts
    is the steady state's, never the live-lock line
    (widen-hub-run-r2-C2-1)."""
    from vsdd.state import locks

    for entry in locks.lock_entries(hub):
        run = str(entry.get("run", "") or "")
        if run:
            locks.lock_release(hub, run=run)


def _close_cycle(hub) -> None:
    """The standing cycle closed (the hub after its release, a hub that
    kept ``topology=single``): the state whose route answer is ``done``
    (widen-hub-run-r2-C2-1)."""
    from vsdd.state import cycles

    cycles.cycle_close(hub, "c-1", version="1.0.0")


def _ss02_alone(hub) -> None:
    """SS-02 with no ``depends_on``: no consumed interface, so the
    contracts row is not due over its pair."""
    architecture = hub / ".factory" / "specs" / "architecture"
    (architecture / "SS-02.md").write_text(
        "---\nid: SS-02\ntitle: \"The web subsystem\"\nstatus: active\n"
        "repo: web\n---\n\n## Behavior\n\nThe web subsystem holds.\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(hub), "add", "-f", "-A", "--", ".factory"],
                   check=True, capture_output=True, text=True)
    subprocess.run(["git", "-C", str(hub), "commit", "-qm", "no consumed interface"],
                   check=False, capture_output=True, text=True)


def _pass_contracts(hub) -> None:
    """`gate contracts` passed once: the pair's reference stands and the
    pair reads current — the steady state of a hub that kept
    ``topology=single``."""
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run_id_of(hub),
                          "--wait", "120", "--json", key=SESSION, tmp=hub.parent)
    assert code == 0, (out, err)
    assert json.loads(out)["passed"] is True, out


def _baseline_members(hub, names) -> None:
    """Every named member baselined: the standing cycle's ``ingest``
    closure closed."""
    from vsdd.state import cycles

    for name in sorted(names):
        def close_it(record: dict) -> None:
            record["state"] = "closed"

        cycles.closure_update(hub, cycles.STANDING, "ingest", name, close_it)


def _baseline_records(hub, names) -> None:
    """Every named member's ``ingest`` baseline record, written at the
    member's head beside its closed standing closure: the member holds
    its baseline as the one reader of that fact reads it
    (:func:`vsdd.state.surveys.feature.members_without_baseline`: the
    closure closed WITH its record). A closure closed by hand alone is
    read unbaselined there, and a route that asks that reader names the
    member's ingest where a cell means the ``done`` answer — the world,
    never the pinned sentence, is what is brought level
    (co-final-product-401-r2, the meeting with co-final-product-298)."""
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
    assert members_without_baseline(hub) == (), members_without_baseline(hub)


def _open_brief(hub) -> None:
    """The open cycle's ``brief`` decision, typed and left open, every
    member baselined (the ingest row holds no more)."""
    from vsdd.state.decisions import decision_open

    _baseline_records(hub, ("api", "web"))
    decision_open(hub, cycle="c-1", kind="brief", packet="brief",
                  reason="brief the cycle")


def test_remedies(tmp_path):
    """3.2's first row: M4's remedy runs as typed on the state that printed
    it (p::remedies, WR-hub-run-11), a table over the states: no decision,
    one open, one open but stale, one approved with ``topology=single``
    with and without ``synthesize`` due, one revised, one rejected, no
    decision with every member baselined, that state with the cycle's
    brief approved, the hub's steady state with the contracts gate passed
    and the run it began ended, and a single-topology hub after its cycle
    closed (widen-hub-run-r2-C2-1). A decide remedy is played through the real command; a
    stage remedy through the real survey and checkpoint, to the close; a
    flow remedy names a step whose survey accepts the state, read first
    through the real dispatcher with a caller marker — the named flow's
    survey exits 0 with ``ok`` true before the close's own decision write is
    played (WR-hub-run-11: never a flow whose survey refuses). Where the
    stored approval is another topology while ``synthesize`` is not due, no
    command re-opens the decision, and the refusal names the hub route's
    own answer as it stands — beside the survey that refuses the old flow
    remedy, with no interface consumed, and after the contracts gate has
    passed — and an open ``brief`` decision is named for the person to
    decide."""
    def open_spec(hub, reason="split the hub"):
        from vsdd.state.decisions import decision_open
        from vsdd.state.digests import spec_digest

        digest, files = spec_digest(hub)
        decision_open(hub, cycle="c-1", kind="spec", packet="spec",
                      digest=digest, files=files, reason=reason)

    def settle(hub, choice, values, note):
        from vsdd.state.decisions import settle_decision

        settle_decision(hub, "spec", choice, values, note, SESSION)

    def brief_approve(hub):
        """The open cycle's ``brief`` decision, approved: the state the
        ``spec`` survey's ``brief_approved`` row asks for."""
        baseline(hub, {"api", "web"})
        from vsdd.state.decisions import decision_open, settle_decision

        decision_open(hub, cycle="c-1", kind="brief", packet="brief",
                      reason="brief the cycle")
        settle_decision(hub, "brief", "approve", {}, "the brief stands", SESSION)

    def baseline(hub, names):
        """Every named member baselined as the product's own ingest close
        lays one: the standing closure closed WITH its record (the one
        reader's definition of the fact, ORCH-2042)."""
        from vsdd.gates.baseline import create as bl_create
        from vsdd.state import hub as SH
        from vsdd.state import cycles

        heads = SH.hub_heads(hub)
        for name in sorted(names):
            bl_create(hub, "ingest", head=heads[name], repo=name)

            def close_it(record: dict) -> None:
                record["state"] = "closed"

            cycles.closure_update(hub, cycles.STANDING, "ingest", name,
                                  close_it)

    def stale_the_decision(hub):
        arch = hub / ".factory" / "specs" / "architecture" / "SS-01.md"
        text = arch.read_text(encoding="utf-8")
        arch.write_text(
            text.replace("The api subsystem holds.", "The api subsystem holds, edited."),
            encoding="utf-8")

    def synth_due(hub):
        """An approved ``topology=single`` decision, every member baselined,
        one member no active subsystem names: the ``synthesize`` row
        holds."""
        baseline(hub, {"api", "web"})
        open_spec(hub, "keep the hub whole")
        settle(hub, "approve", {"topology": "single"}, "keep the hub whole")

    states = [
        ("none", lambda hub: None, _INGEST, "flow:ingest"),
        ("open", open_spec, _DECIDE, "decide"),
        ("open-stale", lambda hub: (subsystem_and_contract_files(hub),
                                    open_spec(hub), stale_the_decision(hub)),
         _INGEST, "flow:ingest"),
        ("approved-single, synthesize due", synth_due, _STAGE, "stage"),
        ("approved-single, synthesize not due",
         lambda hub: (subsystem_and_contract_files(hub),
                      open_spec(hub, "keep the hub whole"),
                      settle(hub, "approve", {"topology": "single"},
                             "keep the hub whole")),
         _NOREOPEN, "noreopen"),
        ("approved-single, no consumed interface",
         lambda hub: (subsystem_and_contract_files(hub), _ss02_alone(hub),
                      open_spec(hub, "keep the hub whole"),
                      settle(hub, "approve", {"topology": "single"},
                             "keep the hub whole"),
                      baseline(hub, {"api", "web"})),
         _NOREOPEN_ROUTE, "noreopen-route"),
        ("approved-single, the contracts gate passed",
         lambda hub: (subsystem_and_contract_files(hub),
                      open_spec(hub, "keep the hub whole"),
                      settle(hub, "approve", {"topology": "single"},
                             "keep the hub whole"),
                      baseline(hub, {"api", "web"}), _pass_contracts(hub),
                      _end_runs(hub)),
         _NOREOPEN_ROUTE, "noreopen-route"),
        ("approved-single, the cycle closed",
         lambda hub: (subsystem_and_contract_files(hub), _ss02_alone(hub),
                      open_spec(hub, "keep the hub whole"),
                      settle(hub, "approve", {"topology": "single"},
                             "keep the hub whole"),
                      baseline(hub, {"api", "web"}),
                      _baseline_records(hub, ("api", "web")), _close_cycle(hub)),
         _NOREOPEN_ROUTE, "noreopen-route"),
        ("a brief decision open", _open_brief, _BRIEF_OPEN, "brief-open"),
        ("revise", lambda hub: (subsystem_and_contract_files(hub), open_spec(hub),
                                settle(hub, "revise", {}, "rework the set")),
         _INGEST, "flow:ingest"),
        ("rejected", lambda hub: (subsystem_and_contract_files(hub), open_spec(hub),
                                  settle(hub, "drop", {}, "no split")),
         _INGEST, "flow:ingest"),
        ("none, every member baselined", lambda hub: baseline(hub, {"api", "web"}),
         _BRIEF, "brief"),
        ("none, baselined, the brief approved", brief_approve, _SPEC, "flow:spec"),
    ]

    for name, build, remedy, kind in states:
        (tmp_path / name).mkdir()
        hub = make(tmp_path / name)
        build(hub)
        code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
        assert code == 1, (name, out, err)
        data = json.loads(out)
        assert data["ok"] is False, (name, data)
        if kind == "noreopen-route":
            # the remedy's step is the hub route's own answer as it stands
            # (WR-hub-run-11: never a fixed stage), rendered by the test
            # and pinned literally, not the test's copy of the rendering
            # alone (widen-hub-run-r2-C2-1)
            from vsdd.state.route import next_step

            expected = remedy + _route_remedy(next_step(hub))
            assert data["error"] == expected, (name, data["error"], expected)
            assert data["error"] == _ROUTE_LITERALS[name], (name, data["error"])
            assert not data["error"].endswith(": "), (name, data["error"])
            if name == "approved-single, the contracts gate passed":
                # the run the gate began is ended before the split: the
                # steady state's answer, never the live-lock line
                assert "a run lock is held by a live run" \
                    not in data["error"], (name, data["error"])
        else:
            assert data["error"] == remedy, (name, data["error"])
        if kind == "decide":
            _play_decide(hub, tmp_path, name)
        elif kind == "stage":
            _play_stage(hub, tmp_path, name)
        elif kind == "noreopen":
            # the old flow remedy is named no more: at a hub whose
            # specification is approved the hub-level survey is refused
            # before a run opens (ORCH-1567's rule (1), the round
            # co-final-product-298's — re-ruled as the landed tests of
            # co-final-product-209 were), and the refusal still hands the
            # baton to the hub route's next step, the multi workflow's
            # contracts stage (WR-hub-run-11)
            code, out, err = vsdd(hub, "survey", "ingest", "--json",
                                  key=SESSION, tmp=tmp_path)
            assert code == 1, (name, out, err)
            answer = json.loads(out)
            assert answer.get("ok") is False, (name, out)
            assert answer.get("run_id") == "", (name, out)
            assert ("the specification is approved: a hub-level ingest "
                    "cannot be measured now" in str(answer.get("error", ""))), \
                (name, out)
            assert answer.get("next") == {"kind": "workflow", "command": "multi",
                                          "args": {"stage": "contracts"}}, (name, out)
        elif kind == "brief-open":
            # the remedy names the decision the spec survey's own refusal
            # names, and the route answers 'the decisions: brief'
            # (WR-hub-run-11)
            code, out, err = vsdd(hub, "survey", "spec", "--json",
                                  key=SESSION, tmp=tmp_path)
            assert code == 1, (name, out, err)
            assert "the brief decision is open" in _survey_error(out), (name, out)
            from vsdd.state.route import next_step

            assert next_step(hub).get("args", {}).get("decisions") == ["brief"], \
                (name, next_step(hub))
        elif kind == "noreopen-route":
            pass  # the route's own agreement is asserted above the branches
        elif kind == "brief":
            # the named step is the one the spec survey's own refusal leads
            # to: the survey refuses for the open brief it wants
            code, out, err = vsdd(hub, "survey", "spec", "--json",
                                  key=SESSION, tmp=tmp_path)
            assert code == 1, (name, out, err)
            assert "no brief decision is open for the cycle" in _survey_error(out), \
                (name, out)
        else:
            _play_flow(hub, tmp_path, name, kind.split(":", 1)[1])


def test_the_route_step_names_every_arg_and_a_done_step(monkeypatch):
    """The no-reopen remedy's step is the route's whole answer
    (widen-hub-run-r2-C2-1): a workflow answer renders every argument as
    ``<key>=<value>`` in the answer's order — the wave answer's ``repo``
    beside its ``cycle``, dropped by the stage-only rendering — and a
    ``done`` answer, the hub owed nothing, names no flow: a fixed line,
    never the empty step. A false argument is spelled as the workflow
    reads it typed, ``false`` (ORCH-2052), and a list argument, the
    spikes, and a mapping argument are not rendered
    (co-final-product-401-r2-C1-2)."""
    from vsdd.gates import repos
    from vsdd.state import route as route_module

    def wave_answer(root, **kwargs):
        return {"kind": "workflow", "command": "wave",
                "args": {"cycle": "c-1", "repo": "api"}}

    monkeypatch.setattr(route_module, "next_step", wave_answer)
    assert repos._route_step(Path("/hub")) == (
        "run /vsdd-factory:wave cycle=c-1 repo=api")

    def amend_answer(root, **kwargs):
        return {"kind": "workflow", "command": "feature",
                "args": {"amend": True}}

    monkeypatch.setattr(route_module, "next_step", amend_answer)
    # a truth value as the workflow's own parser reads it typed
    # (ORCH-2052): the feature workflow reads `true` and `false` alone
    assert repos._route_step(Path("/hub")) == (
        "run /vsdd-factory:feature amend=true")

    def amend_false_answer(root, **kwargs):
        return {"kind": "workflow", "command": "feature",
                "args": {"amend": False}}

    monkeypatch.setattr(route_module, "next_step", amend_false_answer)
    # the false spelling too (co-final-product-401-r2-C1-2): Python's own
    # text, `False`, is not what the workflow's parser reads typed
    assert repos._route_step(Path("/hub")) == (
        "run /vsdd-factory:feature amend=false")

    def wave_spikes_answer(root, **kwargs):
        return {"kind": "workflow", "command": "wave",
                "args": {"cycle": "c-1", "spikes": ["s-1"], "repo": "api"}}

    monkeypatch.setattr(route_module, "next_step", wave_spikes_answer)
    # a list argument is not rendered (co-final-product-401-r2-C1-2): the
    # spikes are no typed value the workflow's parser reads back
    assert repos._route_step(Path("/hub")) == (
        "run /vsdd-factory:wave cycle=c-1 repo=api")

    def wave_mapping_answer(root, **kwargs):
        return {"kind": "workflow", "command": "wave",
                "args": {"cycle": "c-2", "opts": {"deep": "yes"},
                         "repo": "web"}}

    monkeypatch.setattr(route_module, "next_step", wave_mapping_answer)
    # a mapping argument is not rendered either
    # (co-final-product-401-r2-C1-2): the answer carries a mapping and the
    # skip takes it out of the check with the list
    assert repos._route_step(Path("/hub")) == (
        "run /vsdd-factory:wave cycle=c-2 repo=web")

    def done_answer(root, **kwargs):
        return {"kind": "done", "command": "", "args": {}}

    monkeypatch.setattr(route_module, "next_step", done_answer)
    assert repos._route_step(Path("/hub")) == "nothing is due at the hub"


def test_a_corrupt_brief_record_is_named_no_flow(tmp_path):
    """The unmet ``brief_approved`` detail no flow settles is answered as
    the store's own words, the record named, and names no flow
    (widen-hub-run-r2-C2-2; co-final-product-401-C2-1): a ``brief``
    decision whose record the store cannot read — the record overwritten
    by hand, no monkeypatch — is refused with 'the decisions cannot be
    read: ...', the same sentence the brief flow's own checkpoint answers
    at their one home, never the brief remedy, which would refuse the
    same state again."""
    hub = make(tmp_path)
    _open_brief(hub)
    record = (hub / ".factory" / "cycles" / "c-1" / "decisions"
              / "brief.json")
    record.write_text("{ not json", encoding="utf-8")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"].startswith(
        "repos split: no approved spec decision chose topology=split: "
        "the decisions cannot be read: "), data
    assert "the decisions cannot be read" in data["error"], data
    assert "/vsdd-factory" not in data["error"], data


def test_an_answer_outside_the_predicate_refuses_the_split(tmp_path, monkeypatch):
    """The guard is fail-closed on an answer of the predicate its contract
    excludes (co-final-product-401-r2-C2-1): in the agreement leg's world
    with no brief decision, :func:`vsdd.state.surveys.brief.brief_settles`
    — read by the gate where it stands, at the call — planted with the
    excluded answer ``(False, '')`` still leaves ``vsdd repos split``
    refused: exit 1, ``ok`` false, no member made, the exclude file and
    factory.toml untouched. The tail of ``_decision_stands`` ends on the
    unconditional refusal; an answer neither condition takes falls into
    it, never past it."""
    hub = make(tmp_path)
    # the members' baselines as the product's own ingest close lays them:
    # the closure closed WITH its record — the one reader's (and this
    # guard's, ORCH-2042) definition of the fact — so the split reaches
    # the tail the plant is answered at
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state import hub as SH
    from vsdd.state import cycles

    heads = SH.hub_heads(hub)
    for name in ("api", "web"):
        bl_create(hub, "ingest", head=heads[name], repo=name)
        cycles.closure_update(hub, cycles.STANDING, "ingest", name,
                              lambda record: record.update({"state": "closed"}))
    from vsdd.state.surveys import brief as brief_module

    def excluded(root, cycle_id):
        return False, ""

    monkeypatch.setattr(brief_module, "brief_settles", excluded)
    # this world's members stand pre-cloned (make_hub's own cloning, the
    # entries init --hub wrote), so `no member made` reads here as: no
    # entry appended, no exclude line, the configuration byte for byte —
    # the writes a fall-open tail's adoption would make
    from vsdd.gates.repos import current_entries

    entries_before = current_entries(hub)
    exclude = hub / ".git" / "info" / "exclude"
    config = hub / ".factory" / "factory.toml"

    def snap(path: Path):
        return path.read_bytes() if path.exists() else None

    exclude_before, config_before = snap(exclude), snap(config)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["repos"] == entries_before, data
    assert snap(exclude) == exclude_before, data
    assert snap(config) == config_before, data


def test_the_brief_answers_agree_with_the_checkpoint(tmp_path):
    """The split's brief answers against the brief flow's own close, state
    for state (co-final-product-401-C1-1): every world built fresh, on a
    draft ``vsdd new brief`` stamps and ``vsdd validate`` passes, the
    cycle's ``brief`` decision opened with the draft's file and digest,
    api and web baselined. The leg plays ``vsdd checkpoint brief --json``
    for real and asserts that ``/vsdd-factory:brief`` is named exactly
    where the checkpoint accepts the state — every state but the open
    one, where the split names the decision for the person to settle (the
    decide line, WR-hub-run-11) while the checkpoint would open the
    decision again. Stale — the brief edited after the decision, left
    open or approved — is the checkpoint's to accept, and is named
    ``/vsdd-factory:brief`` again; a settled ``drop`` (status
    ``rejected``) is answered with the checkpoint's own refusal, no flow
    named; a record the store cannot read is answered with the store's own
    words and the record's path, the same sentence the checkpoint answers
    at their one home, exit 1 (ORCH-2053); and a state the checkpoint
    refuses — the decision ``approved`` beside a hotfix cycle, a cycle of
    another kind than product or hotfix open — is answered with the
    checkpoint's own sentence and no flow named
    (co-final-product-401-C2-1)."""
    from vsdd.state.decisions import (decision_open, decision_status,
                                      settle_decision)
    from vsdd.state.digests import digest

    brief_rel = ".factory/specs/product/brief.md"

    def baseline(hub):
        """Every member baselined as the product's own ingest close lays
        one: the standing closure closed WITH its record (the one
        reader's definition of the fact, ORCH-2042)."""
        from vsdd.gates.baseline import create as bl_create
        from vsdd.state import hub as SH
        from vsdd.state import cycles

        heads = SH.hub_heads(hub)
        for name in ("api", "web"):
            bl_create(hub, "ingest", head=heads[name], repo=name)

            def close_it(record: dict) -> None:
                record["state"] = "closed"

            cycles.closure_update(hub, cycles.STANDING, "ingest", name,
                                  close_it)

    def draft(hub):
        code, out, err = vsdd(hub, "new", "brief", "--json", key=SESSION,
                              tmp=tmp_path)
        assert code == 0, (out, err)
        code, out, err = vsdd(hub, "validate", "--json", key=SESSION,
                              tmp=tmp_path)
        assert code == 0, (out, err)

    def build(hub):
        """The confirm finding's world: the hub with api and web
        baselined, the draft stamped and valid, the cycle's ``brief``
        decision opened with the draft's file and digest."""
        baseline(hub)
        draft(hub)
        decision_open(hub, cycle="c-1", kind="brief", packet="brief",
                      files=[brief_rel], digest=digest([brief_rel], root=hub),
                      reason="brief the cycle")

    def edit(hub):
        brief = hub / brief_rel
        brief.write_text(brief.read_text(encoding="utf-8") + "\nedited.\n",
                         encoding="utf-8")

    def record(hub):
        return (hub / ".factory" / "cycles" / "c-1" / "decisions"
                / "brief.json")

    def second_cycle(hub, kind):
        from vsdd.state.cycles import cycle_open
        from vsdd.state.requests import request_new

        request = request_new(hub, title="a second cycle",
                              body="change the thing\n")
        return cycle_open(hub, kind=kind, title="the " + kind,
                          request=request["id"])

    def feature_after_close(hub):
        from vsdd.state.cycles import cycle_close

        baseline(hub)
        cycle_close(hub, "c-1", version="1.0.0")
        second_cycle(hub, "feature")

    worlds = (
        ("none", lambda hub: (baseline(hub), draft(hub))),
        ("open", build),
        ("revise", lambda hub: (build(hub),
                                settle_decision(hub, "brief", "revise", {},
                                                "rework", SESSION))),
        ("rejected", lambda hub: (build(hub),
                                  settle_decision(hub, "brief", "drop", {},
                                                  "dropped", SESSION))),
        ("stale-left-open", lambda hub: (build(hub), edit(hub))),
        ("stale-after-approval",
         lambda hub: (build(hub),
                      settle_decision(hub, "brief", "approve", {}, "ok",
                                      SESSION),
                      edit(hub))),
        ("unreadable", lambda hub: (build(hub),
                                    record(hub).write_text("{ not json",
                                                           encoding="utf-8"))),
        ("unreadable-bytes", lambda hub: (build(hub),
                                          record(hub).write_bytes(
                                              b"\xff\xfe not utf-8"))),
        ("approved-beside-hotfix",
         lambda hub: (build(hub),
                      settle_decision(hub, "brief", "approve", {}, "ok",
                                      SESSION),
                      second_cycle(hub, "hotfix"))),
        ("feature-open", feature_after_close),
        ("hotfix-alone",
         lambda hub: (baseline(hub), draft(hub), second_cycle(hub, "hotfix"))),
    )
    for name, make_world in worlds:
        hub = make(tmp_path / name, cycles=name != "hotfix-alone")
        make_world(hub)
        code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                              tmp=tmp_path)
        assert code == 1, (name, out, err)
        data = json.loads(out)
        assert data["ok"] is False, (name, data)
        error = data["error"]
        code_cp, out_cp, err_cp = vsdd(hub, "checkpoint", "brief", "--json",
                                       key=SESSION, tmp=tmp_path)
        close = json.loads(out_cp)
        if name == "open":
            # the decide line: the decision named for the person to settle,
            # while the checkpoint would open the decision again
            assert error == _BRIEF_OPEN, (name, error)
            assert close["ok"] is True, (name, out_cp)
            continue
        if name.startswith("unreadable"):
            # the store's own words at the one home of what the checkpoint
            # refuses: the split and the checkpoint answer the same typed
            # refusal, the record's path named, no flow named by either —
            # the checkpoint's old exit-2 internal error is now its ask of
            # the same home, exit 1 (ORCH-2053)
            assert error.startswith(
                "repos split: no approved spec decision chose topology=split:"
                " the decisions cannot be read: "
            ), (name, error)
            assert "/vsdd-factory" not in error, (name, error)
            assert code_cp == 1, (name, out_cp, err_cp)
            assert close["ok"] is False, (name, out_cp)
            assert error[len("repos split: no approved spec decision chose "
                             "topology=split: "):] \
                == str(close["error"]), (name, error, out_cp)
            continue
        if name == "approved-beside-hotfix" or name == "feature-open":
            # the one home's answer on both sides: the split's refusal is
            # the checkpoint's own sentence, no flow named, where the
            # flow's own close refuses the state
            # (co-final-product-401-C2-1)
            refusal = error[len("repos split: no approved spec decision "
                                "chose topology=split: "):]
            assert refusal == str(close["error"]), (name, error, out_cp)
            assert "/vsdd-factory" not in error, (name, error)
            assert close["ok"] is False, (name, out_cp)
            continue
        if name == "rejected":
            # the checkpoint's own refusal, no flow named: never
            # /vsdd-factory:brief, whose close refuses the same state
            assert error == (
                "repos split: no approved spec decision chose topology=split:"
                " the brief was dropped; close the cycle: vsdd cycle close"
                " --cycle c-1"
            ), (name, error)
            assert "/vsdd-factory" not in error, (name, error)
            assert close["ok"] is False, (name, out_cp)
            assert "the brief was dropped" in str(close["error"]), (name, out_cp)
            continue
        # none, revise, stale-left-open, stale-after-approval: the flow's
        # remedy, named exactly where its checkpoint accepts the state
        assert error == _BRIEF, (name, error)
        assert close["ok"] is True and close["status"] == "needs_human", \
            (name, out_cp)
        # the stale decision is re-opened by the close the remedy names:
        # the state the split's answer was read from stands no more
        if name.startswith("stale-"):
            opened = close["decisions"][0]["id"]
            assert decision_status(hub, opened) == "open", (name, out_cp)


def _survey_error(out: str) -> str:
    """The refusal's ``error`` of a survey's ``--json`` answer."""
    return str(json.loads(out).get("error", ""))


def _play_decide(hub, tmp_path, name: str) -> None:
    """The decide remedy as typed, through the real command: a person runs
    it, no caller marker, and the split moves on."""
    code, out, err = vsdd(hub, "decide", "spec", "approve", "topology=split",
                          key="", tmp=tmp_path)
    assert code == 0, (name, out, err)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (name, out, err)
    assert json.loads(out)["ok"] is True, (name, out)


def _play_stage(hub, tmp_path, name: str) -> None:
    """The stage remedy as typed, through the real commands to the close
    (never a session): the survey begins the run that holds the amendment,
    the stage's product clears the row, the checkpoint closes and opens the
    ``spec`` packet — and the next ``repos split`` prints a different
    remedy, whose typed approval finishes the split."""
    code, out, err = vsdd(hub, "survey", "multi", "--stage", "synthesize",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (name, out, err)
    data = json.loads(out)
    from vsdd.state.runs import run_read

    record = run_read(hub, data["run_id"])
    assert record.get("amendment") is True, (name, record)
    _write_subsystem(hub, "SS-01", "api")
    _write_subsystem(hub, "SS-02", "web")
    _commit(hub)
    code, out, err = vsdd(hub, "checkpoint", "multi", "--run", data["run_id"],
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (name, out, err)
    close = json.loads(out)
    assert close["status"] == "needs_human", (name, close)
    assert [row["kind"] for row in close["decisions"]] == ["spec"], (name, close)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 1, (name, out, err)
    assert json.loads(out)["error"] == _DECIDE, (name, json.loads(out))
    _play_decide(hub, tmp_path, name)


def _play_flow(hub, tmp_path, name: str, flow: str) -> None:
    """The flow remedy's chain, read from the survey's answer (never a
    session): the named flow's survey is run first, through the real
    dispatcher with a caller marker, and accepts the state — exit 0 with
    ``ok`` true, never a refusal (WR-hub-run-11) — then the close opens the
    ``spec`` decision (a project ingest closes like ``spec`` (D8) and the
    ``spec`` frame's own decision is ``spec``), played through the close's
    own decision write. The next ``repos split`` prints a different remedy,
    never the same line again, and its typed approval finishes the split."""
    from types import SimpleNamespace

    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys import spec as spec_frame
    from vsdd.state.surveys.packet import open_unit_decision

    code, out, err = vsdd(hub, "survey", flow, "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (name, out, err)
    answer = json.loads(out)
    assert answer.get("ok") is True, (name, out)
    assert ingest_frame.FRAME.decision == "spec", name
    # the stand-in context carries the root every real context carries: the
    # decision's kind is the frame's mode, read from the project's own
    # configuration (ORCH-903, way (A)), never the bare subject
    assert ingest_frame.decision_kind(
        SimpleNamespace(root=hub, subject="")) == "spec", name
    assert spec_frame.FRAME.decision == "spec", name
    # the close's packet reads the survey's own run's findings, and the
    # tool's verdict of the frame's own review loops (ORCH-686): the stand-in
    # context carries the frame every real close's context carries
    frame_module = ingest_frame if flow == "ingest" else spec_frame
    detail = frame_module.close_detail(
        SimpleNamespace(root=hub, subject="", errors=[], frame=frame_module.FRAME,
                        run_id=str(answer.get("run_id", "") or "")))
    opened = open_unit_decision(hub, cycle="c-1", kind="spec", unit="",
                              detail=detail)
    assert opened["id"] == "spec", (name, opened)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 1, (name, out, err)
    assert json.loads(out)["error"] == _DECIDE, (name, json.loads(out))
    _play_decide(hub, tmp_path, name)


def test_refused(tmp_path):
    """5.1: a ``repo`` of ``A b``, ``é``, ``../x`` or 41 letters refuses all,
    nothing made (p::refused)."""
    hub = make_with_split(tmp_path)
    architecture = hub / ".factory" / "specs" / "architecture"
    text = (architecture / "SS-01.md").read_text(encoding="utf-8")
    for bad in ("A b", "web é", "../x", "a" * 41):
        (architecture / "SS-01.md").write_text(text.replace("repo: api", f"repo: {bad}"),
                                               encoding="utf-8")
        _commit(hub)
        code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
        assert code == 1, (bad, out, err)
        data = json.loads(out)
        assert data["ok"] is False and data["repos"], (bad, data)
        assert not (hub / "repos" / "app").exists(), bad


def test_split_mixed_names_make_nothing(tmp_path):
    """5.1 (WR-hub-run-8): one good name beside a bad one — every name and
    path is validated before anything is made, so the refusal leaves no
    repository with a commit and no entry."""
    hub = make_with_split(tmp_path, third=True)
    architecture = hub / ".factory" / "specs" / "architecture"
    (architecture / "SS-06.md").write_text(
        "---\nid: SS-06\ntitle: \"The bad\"\nstatus: active\nrepo: Bad Name\n---\n",
        encoding="utf-8",
    )
    _commit(hub)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False and "Bad Name" in data["error"], data
    assert not (hub / "repos" / "app").exists(), "a member was made beside the refusal"
    text = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert 'name = "app"' not in text, "an entry was appended beside the refusal"


def test_split_without_a_git_identity_names_the_remedy(tmp_path, monkeypatch):
    """WR-hub-run-12: the identity is checked first, with init's one line.
    Under ``GIT_CONFIG_GLOBAL=/dev/null`` in the environment the tests run
    under: the environment's ``GIT_*`` pair is enough; a hub whose identity
    is its local configuration only has the pair carried to the member's
    first commit; no identity anywhere is refused before any member stands."""
    from vsdd.config import loads

    # the environment's identity alone (the fixture's, no global config): runs
    (tmp_path / "env").mkdir(parents=True, exist_ok=True)
    hub = make_with_split(tmp_path / "env", third=True)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    # a hub with a local identity only: the member's commit carries the pair
    (tmp_path / "local").mkdir(parents=True, exist_ok=True)
    bare = make_with_split(tmp_path / "local", third=True)
    for variable in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL",
                     "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL",
                     "GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0",
                     "GIT_CONFIG_KEY_1", "GIT_CONFIG_VALUE_1"):
        monkeypatch.delenv(variable, raising=False)
    code, out, err = vsdd(bare, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    app = bare / "repos" / "app"
    head = subprocess.run(["git", "-C", str(app), "log", "--format=%an <%ae>", "-1"],
                          capture_output=True, text=True, check=True).stdout.strip()
    assert head == "Factory Test <factory@example.test>", head
    # an email alone is no identity (WR-hub-run-12): user.email in the hub's
    # local configuration (and its single ``GIT_AUTHOR_EMAIL`` echo in the
    # environment — no pair), no name anywhere — init's line, nothing made
    (tmp_path / "email-only").mkdir(parents=True, exist_ok=True)
    half = make_with_split(tmp_path / "email-only", third=True)
    for variable in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL",
                     "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL",
                     "GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0",
                     "GIT_CONFIG_KEY_1", "GIT_CONFIG_VALUE_1"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "factory@example.test")
    subprocess.run(["git", "config", "--unset-all", "user.name"], cwd=str(half),
                   check=False, capture_output=True, text=True)
    code, out, err = vsdd(half, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["error"] == (
        "repos split: git has no identity (user.email, user.name); "
        "configure it in your own terminal"), data["error"]
    assert not (half / "repos" / "app").exists(), "a member stands on an email alone"
    # no identity anywhere: init's one line, nothing made
    (tmp_path / "naked").mkdir(parents=True, exist_ok=True)
    naked = make_with_split(tmp_path / "naked", third=True)
    for variable in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL",
                     "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL",
                     "GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0",
                     "GIT_CONFIG_KEY_1", "GIT_CONFIG_VALUE_1"):
        monkeypatch.delenv(variable, raising=False)
    for variable in ("user.email", "user.name"):
        subprocess.run(["git", "config", "--unset-all", variable], cwd=str(naked),
                       check=False, capture_output=True, text=True)
    code, out, err = vsdd(naked, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["error"] == (
        "repos split: git has no identity (user.email, user.name); "
        "configure it in your own terminal"), data["error"]
    assert not (naked / "repos" / "app").exists(), "a member stands beside the refusal"
    loads((naked / ".factory" / "factory.toml").read_text(encoding="utf-8"))


def test_proofs(tmp_path):
    """5.3: a directory that holds something and no ``.git`` directory is
    refused, untouched; a repository there is adopted, never re-initialised
    (p::proofs): its head stands, its commit survives the split."""
    hub = make_with_split(tmp_path, third=True)
    occupied = hub / "repos" / "app"
    occupied.mkdir(parents=True)
    (occupied / "precious.txt").write_text("keep me\n", encoding="utf-8")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 1, (out, err)
    assert (occupied / "precious.txt").read_text(encoding="utf-8") == "keep me\n"
    # adopted: a repository there is never re-initialised
    _git(occupied, "init", "-q", "-b", "develop")
    _git(occupied, "commit", "--allow-empty", "-qm", "mine")
    mine = _git_out(occupied, "rev-parse", "HEAD")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert _git_out(occupied, "rev-parse", "HEAD") == mine, "the member was re-made"
    assert (occupied / ".git").is_dir()


def test_split_makes_an_empty_directory_a_member(tmp_path):
    """5.3 (WR-hub-run-8): an empty directory at the member's path — a kill
    before ``git init`` — is free: the split makes the member there, commits
    it and appends its entry."""
    hub = make_with_split(tmp_path, third=True)
    (hub / "repos" / "app").mkdir(parents=True)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True and data["error"] == "", data
    app = hub / "repos" / "app"
    assert (app / ".git").is_dir() and _git_out(app, "rev-parse", "HEAD")
    text = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert 'name = "app"' in text


def test_append_adopts_an_entry_written_beside_it(tmp_path):
    """3.2 under the one flush lock (WR-hub-run-7): the present names are
    judged again inside the lock. An entry written between the reading of
    the names and the lock is adopted: the same call appends nothing, the
    text is byte-identical and still loads."""
    import tomllib

    from vsdd.config import loads
    from vsdd.gates import repos

    hub = make_with_split(tmp_path, third=True)
    row = {"name": "app", "path": "repos/app", "url": str(hub / "repos" / "app")}
    path = hub / ".factory" / "factory.toml"
    # the entry written between the read of the names and the lock: a split
    # that ran beside this one wrote the row and made the member
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text + f'\n[[repo]]\nname = "{row["name"]}"\n'
               f'path = "{row["path"]}"\nurl = "{row["url"]}"\n', encoding="utf-8")
    before = path.read_bytes()
    repos._append_entries(hub, [row])
    after = path.read_bytes()
    assert before == after, "the present entry was appended again"
    loads(after.decode("utf-8"), path)  # still loads
    data = tomllib.loads(after.decode("utf-8"))
    names = [one["name"] for one in data.get("repo") or []]
    assert names.count("app") == 1, names


def test_append_refuses_a_candidate_the_loader_refuses(tmp_path):
    """3.2's measured write (WR-hub-run-7): a candidate that parses as TOML
    but the loader refuses — an entry whose ``url`` is empty, where the
    loader wants a non-empty string — is answered, nothing written."""
    import tomllib

    from vsdd.gates import repos

    hub = make_with_split(tmp_path, third=True)
    path = hub / ".factory" / "factory.toml"
    before = path.read_bytes()
    row = {"name": "app", "path": "repos/app", "url": ""}
    raised = None
    try:
        repos._append_entries(hub, [row])
    except repos._Refused as exc:
        raised = exc
    assert raised is not None, "the loader's refusal was swallowed"
    assert path.read_bytes() == before, "something was written beside the refusal"
    tomllib.loads(before.decode("utf-8"))  # the standing text still parses


def test_split_two_processes_racing_leave_one_entry_a_member(tmp_path):
    """3.2 under the one flush lock (WR-hub-run-7): two splits started
    together, each its own process: one ``[[repo]]`` entry a member, the
    configuration loading. The command is the whole Bash command of each
    process (the origin rules refuse a wrapper)."""
    import os

    hub = make_with_split(tmp_path, third=True)
    binary = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"
    # the origin rules: a call carries its marker, as the suite's one writer
    # writes it (the in-process runs take theirs through `vsdd`); a marker is
    # read once, so every process carries its own
    from tests.unit.caller_markers import write as write_marker

    argv = ["/bin/sh", str(binary), "-C", str(hub), "repos", "split", "--json"]
    processes = []
    for _ in range(2):
        environment = dict(os.environ)
        environment["HOME"] = str(tmp_path)
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["VSDD_CALLER"] = write_marker(hub, session_id=SESSION)
        processes.append(subprocess.Popen(
            argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, env=environment))
    answers = []
    for one in processes:
        out, err = one.communicate(timeout=240)
        answers.append((one.returncode, out, err))
    for code, out, err in answers:
        assert code in (0, 1), (out, err)
        if code == 0:
            assert json.loads(out)["ok"] is True
    text = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    import tomllib

    data = tomllib.loads(text)
    names = [one["name"] for one in data.get("repo") or []]
    assert sorted(names) == ["api", "app", "web"], names
    assert names.count("app") == 1, names


def test_kill(tmp_path):
    """5.2's kill point: a repository with no entry is adopted by the next
    run, which commits if F1 says none and appends (p::kill)."""
    hub = make_with_split(tmp_path, third=True)
    app = hub / "repos" / "app"
    app.mkdir(parents=True)
    subprocess_ok = _git(app, "init", "-q", "-b", "develop")
    assert subprocess_ok.returncode == 0
    # no commit yet (F1): the adopting run makes the first commit
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert _git_out(app, "rev-parse", "HEAD")
    text = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert "repos/app" in text


# ---------------------------------------------------------------- p::scan ---


def test_scan(tmp_path):
    """3.3's walk: each repository with a manifest, the edges by hand, the
    start named only with a manifest; by path."""
    hub = make_with_split(tmp_path)
    _manifest(hub / "repos" / "api", "package.json",
              {"name": "api-pkg", "dependencies": {"web-pkg": "1.0.0"}})
    _manifest(hub / "repos" / "web é", "go.mod",
              "module web-pkg\n\ngo 1.22\n")
    _git(hub, "add", "-A")
    _git(hub, "commit", "-qm", "manifests", check=False)
    code, out, err = vsdd(hub, "repos", "scan", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True and data["error"] == ""
    paths = [row["path"] for row in data["repos"]]
    assert "repos/api" in paths and "repos/web é" in paths
    api = next(row for row in data["repos"] if row["path"] == "repos/api")
    web = next(row for row in data["repos"] if row["path"] == "repos/web é")
    assert api["name"] == "api"
    # the directory `web é` holds a space: no name of the grammar's, so the
    # listing asks the person for one (T3)
    assert web["name"] == ""
    # the edge: api's manifest names web's package
    assert web["path"] in api["depends_on"]
    # the url through D1's reader: the members hold remotes
    assert api["url"], "the clone's origin is named"


def test_scan_list_and_count_forms(tmp_path):
    """The two person forms: a line a repository, the ``--member`` word as
    typed, ``no remote`` for an unmoted one; the count as a number."""
    hub = make_with_split(tmp_path)
    _manifest(hub / "repos" / "api", "package.json", {"name": "api-pkg"})
    # one repository of the walk with no remote at all
    manual = hub / "repos" / "manual"
    manual.mkdir(parents=True)
    _git(manual, "init", "-q", "-b", "develop")
    _manifest(manual, "package.json", {"name": "manual-pkg"})
    _git(manual, "add", "-A")
    _git(manual, "commit", "-qm", "no remote here")
    _git(hub, "add", "-A")
    _git(hub, "commit", "-qm", "manifests", check=False)
    code, out, err = vsdd(hub, "repos", "scan", "--list", key=SESSION, tmp=tmp_path)
    assert code == 2, (out, err)
    report = err or out
    assert "'api=repos/api'" in report, report
    assert "no remote" in report, report
    assert "# repos/web é: give it a name" in report, report
    code, out, err = vsdd(hub, "repos", "scan", "--count", key=SESSION, tmp=tmp_path)
    assert code == 2, (out, err)
    import re as _re

    match = _re.search(r"(\d+)\s*$", (err or out))
    assert match, (out, err)
    assert int(match.group(1)) == 3


def test_append_measurement_refuses_a_text_that_rewrites(tmp_path):
    """3.2's measured write: a candidate that does not keep the old text as
    its prefix is refused, nothing written."""
    import tomllib


    from vsdd.gates import repos

    hub = make_with_split(tmp_path)
    path = hub / ".factory" / "factory.toml"
    old_text = path.read_text(encoding="utf-8")
    old_data = tomllib.loads(old_text)
    # the candidate: one blank line slipped after the first line — the data
    # is the same, the old text is no longer the new text's prefix
    lines = old_text.split("\n")
    rewritten = "\n".join(lines[:1]) + "\n\n" + "\n".join(lines[1:])
    rewritten += '\n[[repo]]\nname = "app"\npath = "repos/app"\nurl = "/p"\n'
    with pytest.raises(repos._Refused):
        repos._measured_append(old_text, old_data, rewritten,
                               [{"name": "app", "path": "repos/app", "url": "/p"}])


def test_scan_faults(tmp_path):
    """5.1: a manifest that does not parse stands in ``unread`` and gives no
    edge; a link out of the tree is not followed (p::scan_faults)."""
    hub = make_with_split(tmp_path)
    _manifest(hub / "repos" / "api", "package.json", "not json at all {{{")
    (tmp_path / "elsewhere").mkdir()
    outside = tmp_path / "elsewhere" / "outer"
    outside.mkdir()
    _git(outside, "init", "-q", "-b", "develop")
    _manifest(outside, "package.json", {"name": "outer-pkg"})
    link = hub / "repos" / "linked"
    link.symlink_to(outside)
    _git(hub, "add", "-A")
    _git(hub, "commit", "-qm", "faults")
    code, out, err = vsdd(hub, "repos", "scan", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    unread_paths = [row["path"] for row in data["unread"]]
    assert any("package.json" in one for one in unread_paths), data["unread"]
    api = next(row for row in data["repos"] if row["path"] == "repos/api")
    assert api["depends_on"] == []
    assert all(row["path"] != "repos/linked" for row in data["repos"]), data["repos"]


def test_scan_reads_every_manifest_family_and_tolerates_a_cycle(tmp_path):
    """T3's grammar over the families (WR-hub-run-9): Cargo.toml,
    pyproject.toml and the single-line `require` of go.mod give edges, each
    provably its own; a repository with no manifest is listed; a manifest
    over 1 MB is named in `unread` and never parsed to a name or an edge; a
    dependency cycle hangs nothing."""
    hub = make_with_split(tmp_path)
    _manifest(hub / "repos" / "api", "Cargo.toml",
              '[package]\nname = "api-crate"\n\n[dependencies]\nweb-crate = "1"\n')
    _manifest(hub / "repos" / "web é", "pyproject.toml",
              '[project]\nname = "web-crate"\n\ndependencies = ["api-crate>=1"]\n')
    # the single-line require: api requires plain's module, an edge no other
    # manifest names (RH T3's `require <path> <version>`)
    _manifest(hub / "repos" / "api", "go.mod",
              "module api-mod\n\ngo 1.22\n\nrequire plain-mod v1.0.0\n")
    plain = hub / "repos" / "plain"
    plain.mkdir(parents=True, exist_ok=True)
    _git(plain, "init", "-q", "-b", "develop")
    _git(plain, "commit", "--allow-empty", "-qm", "plain")
    _manifest(plain, "go.mod", "module plain-mod\n\ngo 1.22\n")
    # plain's manifest references a package only the over-cap manifest names
    _manifest(hub / "repos" / "plain", "package.json",
              {"name": "plain-name", "dependencies": {"solo-pkg": "1"}})
    # a repository with no manifest at all is listed, edges none
    bare = hub / "repos" / "bare"
    bare.mkdir(parents=True)
    _git(bare, "init", "-q", "-b", "develop")
    _git(bare, "commit", "--allow-empty", "-qm", "bare")
    # the over-cap manifest: named in unread, never parsed — its package name
    # (plain's dependency) registers, so it gives no edge
    (hub / "repos" / "api" / "package.json").write_text(
        json.dumps({"name": "solo-pkg"}) + " " * 1_000_001,
        encoding="utf-8")
    _git(hub, "add", "-A")
    _git(hub, "commit", "-qm", "families", check=False)
    code, out, err = vsdd(hub, "repos", "scan", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    paths = {row["path"]: row for row in data["repos"]}
    assert "repos/bare" in paths and paths["repos/bare"]["depends_on"] == []
    # the edges: api's Cargo names web's crate, web's pyproject names api's,
    # api's go.mod single-line require is read
    assert "repos/web é" in paths["repos/api"]["depends_on"], paths["repos/api"]
    assert "repos/plain" in paths["repos/api"]["depends_on"], paths["repos/api"]
    assert "repos/api" in paths["repos/web é"]["depends_on"], paths["repos/web é"]
    # the over-cap manifest: in unread, never parsed to a name or an edge
    unread_paths = [row["path"] for row in data["unread"]]
    assert any("package.json" in one for one in unread_paths), data["unread"]
    assert paths["repos/plain"]["depends_on"] == [], paths["repos/plain"]
    # the cycle hung nothing and listed every repository
    assert set(paths) == {"repos/api", "repos/web é", "repos/plain", "repos/bare"}, paths


# ----------------------------------------------------------------- helpers ---


def _git_out(root: Path, *args: str) -> str:
    proc = _git(root, *args, check=False)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


def _git(root: Path, *args: str, check: bool = True):
    import subprocess

    return subprocess.run(
        ["git", "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
         *args], cwd=str(root), check=check, capture_output=True, text=True,
    )


def _commit(hub: Path) -> None:
    _git(hub, "add", "-A")
    _git(hub, "commit", "-qm", "the change", check=False)  # nothing but excluded files: fine


def _manifest(directory: Path, name: str, body) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    text = body if isinstance(body, str) else json.dumps(body, indent=1)
    (directory / name).write_text(text, encoding="utf-8")


def test_synthesize_holds_trusts_the_row_to_be_total(tmp_path, monkeypatch):
    """WR-hub-run-r1-C2-1: ``_synthesize_holds`` stands no handler beside
    the row — the row of :func:`vsdd.state.hub.due_row` is the one
    measurer, and a row that cannot measure answers ``True`` itself (3.4,
    :func:`vsdd.gates.hubdue.synthesize`). A fault in the row rises; it is
    not swallowed into ``due``."""
    import pytest

    from vsdd.gates import repos

    def raising(root):
        raise RuntimeError("the row cannot read")

    monkeypatch.setattr("vsdd.state.hub.due_row", lambda stage: raising)
    with pytest.raises(RuntimeError):
        repos._synthesize_holds(tmp_path)


def test_a_cycle_record_the_store_cannot_read_is_named(tmp_path, monkeypatch):
    """WR-hub-run-r2-C1-1: a cycle record the store cannot read is a 5.1 row
    whose M4 text names the fault and names no flow — never the ``brief``
    remedy a swallowed fault turned into."""
    from vsdd.state import cycles
    from vsdd.state.store import StoreCorrupt

    hub = make(tmp_path)
    _baseline_records(hub, {"api", "web"})

    def corrupt(project):
        raise StoreCorrupt("corrupt", "the cycle record does not parse")

    monkeypatch.setattr(cycles, "cycles_open", corrupt)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 1, (out, err)
    error = json.loads(out)["error"]
    assert error == ("repos split: no approved spec decision chose "
                     "topology=split: the open cycles cannot be read: "
                     "the cycle record does not parse"), error
    assert "run /vsdd-factory" not in error, error
