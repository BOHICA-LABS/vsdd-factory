"""T17 to T21 of ``feature route`` (plan widen/wave-2/gate-plan.md 7): the
route rule by hand, the grammar, the writes and their idempotence, the
amendment rule (CL-R1) and the kill points (5.2)."""

import json

import pytest

from tests.tool_path import with_uv
from tests.unit import gate_plan_project as gp
from vsdd.gates import feature_route as FR
from vsdd.gates import gate_plan
from vsdd.gates import planlib as PL
from vsdd.schema import validate
from vsdd.state.store import _registry, schema_of


def test_t17_rule_by_hand():
    """T17: the rule by hand — 10 files are trivial, 11 not; a contract
    changed or added blocks every fast route; the severity makes the hotfix;
    a critical module by the map alone blocks trivial (the break reads
    ``critical_modules`` only); a delta module with no row in the map is
    never trivial (D12's second sentence, WR-gate-plan-11)."""
    def delta(**kw):
        base = {"intent": "feature", "severity": "",
                "contracts_changed": [], "contracts_added": [],
                "modules": ["app"], "critical_modules": [],
                "ui": False, "cross_repo": [], "files_estimate": 3}
        return dict(base, **kw)
    critical = {"mod": ("app", ["app/**"], "critical")}
    with gp.modules_installed([critical["mod"]]):
        # 10 files, no contract change, no critical module: trivial
        assert FR.derive(delta(files_estimate=10), critical=set())[0] == "trivial"
        # 11 files: not trivial
        route, reasons = FR.derive(delta(files_estimate=11), critical={"app"})
        assert route == "standard"
        assert any("11 files" in one for one in reasons), reasons
        # a contract changed blocks bugfix and trivial
        route, reasons = FR.derive(delta(contracts_changed=[gp.CONTRACT]),
                                   critical={"app"})
        assert route == "standard"
        assert len(reasons) == 3
        # a contract added too
        route, _ = FR.derive(delta(contracts_added=["BC-1.01.009"]), critical={"app"})
        assert route == "standard"
    with gp.modules_installed([("app", ["app/**"], "low")]):
        # the map gives app a low row: trivial stands
        route, _ = FR.derive(delta(), critical=set())
        assert route == "trivial"
    # the agent's critical list joins the map's (D12): the map's reader
    # contributes its criticals, and a map-only critical module blocks
    with gp.modules_installed([("app", ["app/**"], "critical")]):
        critical, notes = FR._critical_modules(Path("."), delta())
        assert "app" in critical, critical
        assert notes == [], notes
        assert FR.derive(delta(), critical={"app"})[0] == "standard"
    # D12's second sentence: a delta module with no row is never trivial
    with gp.modules_installed([("app", ["app/**"], "low")]):
        unmapped = dict(delta(modules=["app", "unmapped"], files_estimate=2))
        critical, notes = FR._critical_modules(Path("."), unmapped)
        assert any("unmapped" in one and "no row" in one for one in notes), notes
        # derive is pure: the measure joins the notes and downgrades a
        # trivial route to standard, as the unreadable map already does
        route, _reasons = FR.derive(unmapped, critical=critical)
        assert route == "trivial"
    # hotfix: a bug fix, critical, no contracts
    hot = delta(intent="bug-fix", severity="critical")
    assert FR.derive(hot, critical=set())[0] == "hotfix"
    bug = delta(intent="bug-fix", severity="high")
    assert FR.derive(bug, critical=set())[0] == "bugfix"
    port = delta(intent="port")
    assert FR.derive(port, critical=set())[0] == "standard"


def test_t17_differential():
    """T17's differential: a second checker, written from the sentence of
    commands/feature-route.md, agrees with :func:`FR.derive`."""
    sentences = [
        ("trivial", dict(intent="enhancement", files_estimate=10)),
        ("standard", dict(intent="enhancement", files_estimate=11)),
        ("standard", dict(intent="deprecation")),
        ("bugfix", dict(intent="bug-fix", severity="low")),
        ("hotfix", dict(intent="bug-fix", severity="critical")),
        ("standard", dict(intent="bug-fix", severity="critical",
                          contracts_changed=["BC-1.01.001"])),
    ]
    for expected, over in sentences:
        delta = dict({"intent": "feature", "severity": "",
                      "contracts_changed": [], "contracts_added": [],
                      "modules": ["app"], "critical_modules": [], "ui": False,
                      "cross_repo": [], "files_estimate": 3}, **over)
        route, _ = FR.derive(delta, critical=set())
        # from the spec's sentence: bug-fix plus no contract changes is a
        # fast bugfix route, critical makes it a hotfix, and an enhancement
        # within the file limit with no contract change is trivial
        if delta["intent"] == "bug-fix" and not delta["contracts_changed"] \
                and not delta["contracts_added"]:
            sentence = "hotfix" if delta["severity"] == "critical" else "bugfix"
        elif delta["intent"] in ("feature", "enhancement") \
                and not delta["contracts_changed"] and not delta["contracts_added"] \
                and delta["files_estimate"] <= FR.STORY_FILES_MAX:
            sentence = "trivial"
        else:
            sentence = "standard"
        assert route == sentence == expected, over


def test_t18_the_four_writes(tmp_path, monkeypatch):
    """1.4 row 6: the delta stored, the route in ``cycle.json``, the run's
    amendment flag and the record; again with no file (the derived one) is
    byte for byte the same, its ``sha`` the digest of the file read, and the
    record one the evidence store reads back. The readiness the route lists
    carries the story kind P-ROUTE admits (WR-gate-plan-10)."""
    from vsdd.state.cycles import closure_read, cycle_read
    from vsdd.state.gate_evidence import evidence_read
    from vsdd.state.runs import run_read

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "trivial")
    delta_path = gp.delta_file(root, intent="enhancement", files_estimate=4,
                               contracts_changed=[], contracts_added=[])
    # the module map stand-in gives app a low row: the trivial route stands
    with gp.modules_installed([("app", ["app/**"], "low")]):
        with gp.surveys_installed():
            code_result = FR.measure(root, "", run, delta_file=str(delta_path))
        assert code_result["passed"] is True, code_result["failures"]
        assert validate(code_result, schema_of("route-data"), _registry()) == []
        assert code_result["route"] == "trivial"
        assert code_result["amendment"] is False
        # the story the route tells the story-writer to write is one P-ROUTE
        # admits on the route (WR-gate-plan-10): trivial writes a feature
        kinds = [one["kind"] for one in code_result["readiness"]
                 if one["need"] == "story"]
        assert kinds == ["feature"], code_result["readiness"]
        gp.write_story(root, "S-1.02", gp.story_md(
            "S-1.02", cycle="c-feat-1", kind="feature", contracts=[gp.CONTRACT]))
        judged = gate_plan.measure_story(root, "S-1.02", run)
        assert judged["passed"] is True, judged["failures"]
        assert not [one for one in judged["findings"]
                    if one["key"].startswith("P-ROUTE")], judged["findings"]
        record = run_read(root, run)
        assert record["amendment"] is False  # trivial is not standard
        cycle = cycle_read(root, "c-feat-1")
        assert cycle["route"] == "trivial"
        stored = closure_read(root, "c-feat-1", "feature", "")["delta"]
        assert stored["intent"] == "enhancement" and stored["route"] == "trivial"
        first = json.dumps(stored, sort_keys=True)
        # again with no file: the stored analysis is derived again, same
        # bytes, and the record's sha is one the evidence store reads back
        with gp.surveys_installed():
            again = FR.measure(root, "", run)
        assert again["route"] == "trivial"
        assert again["sha"], again
        assert evidence_read(root, "c-feat-1", "route", again["sha"]) is not None
        stored2 = closure_read(root, "c-feat-1", "feature", "")["delta"]
        assert json.dumps(stored2, sort_keys=True) == first
    # a bugfix route tells the story-writer to write a fix, which P-ROUTE
    # admits on the bugfix route
    _end_live_runs(root)
    bug_run = gp.feature_run(root, "bugfix", run_session="session-bug")
    bug_delta = gp.delta_file(root, intent="bug-fix", severity="high",
                              contracts_changed=[], contracts_added=[])
    with gp.modules_installed([("app", ["app/**"], "low")]):
        with gp.surveys_installed():
            bug = FR.measure(root, "", bug_run, delta_file=str(bug_delta))
    assert bug["route"] == "bugfix", bug
    kinds = [one["kind"] for one in bug["readiness"] if one["need"] == "story"]
    assert kinds == ["fix"], bug["readiness"]
    gp.write_story(root, "S-1.03", gp.story_md(
        "S-1.03", cycle="c-feat-1", kind="fix", contracts=[gp.CONTRACT]))
    judged = gate_plan.measure_story(root, "S-1.03", bug_run)
    assert judged["passed"] is True, judged["failures"]
    assert not [one for one in judged["findings"]
                if one["key"].startswith("P-ROUTE")], judged["findings"]
    # on standard the run is marked as holding the amendment
    _end_live_runs(root)
    run2 = gp.feature_run(root, "standard", run_session="session-two")
    delta2 = gp.delta_file(root, intent="enhancement", files_estimate=99)
    with gp.surveys_installed():
        out = FR.measure(root, "", run2, delta_file=str(delta2))
    assert out["route"] == "standard" and out["amendment"] is True
    assert run_read(root, run2)["amendment"] is True

    # 5.1: no module-map reader on the stack — the route is standard, with
    # the reason in reasons (WR-gate-plan-6). The same downgrade names a
    # delta module the map gives no row for (D12, WR-gate-plan-11).
    _end_live_runs(root)
    run4 = gp.feature_run(root, "standard", run_session="session-unmapped")
    stranger = gp.delta_file(root, intent="enhancement", files_estimate=4,
                             contracts_changed=[], contracts_added=[],
                             modules=["app", "unmapped"])
    with gp.modules_installed([("app", ["app/**"], "low")]):
        with gp.surveys_installed():
            unmapped = FR.measure(root, "", run4, delta_file=str(stranger))
    assert unmapped["route"] == "standard", unmapped
    assert any("module unmapped has no row in the module map" in one
               for one in unmapped["reasons"]), unmapped["reasons"]
    _end_live_runs(root)
    # and with no reader on the stack at all, the reason names it; a map
    # that cannot be read is "not trivial, with the reason" as well (5.1)
    _end_live_runs(root)
    run5 = gp.feature_run(root, "standard", run_session="session-badmap")
    badmap = gp.delta_file(root, intent="enhancement", files_estimate=4,
                           contracts_changed=[], contracts_added=[])
    with gp.modules_installed([("app", ["app/**"], "low")], failing="does not parse"):
        with gp.surveys_installed():
            unreadable = FR.measure(root, "", run5, delta_file=str(badmap))
    assert unreadable["route"] == "standard"
    assert any("cannot be read" in one and "no trivial route" in one
               for one in unreadable["reasons"]), unreadable["reasons"]
    _end_live_runs(root)
    run3 = gp.feature_run(root, "standard", run_session="session-nomap")
    nomap = gp.delta_file(root, intent="enhancement", files_estimate=4,
                          contracts_changed=[], contracts_added=[])
    # the reader is made absent here, so the ImportError branch of
    # _critical_modules is proved on any tree (widen-gate-plan-r3-C1-1;
    # by make_absent, widen-gate-plan-r3-C2-1): with wave-checks on the
    # stack, only this line keeps the branch reached
    gp.make_absent(monkeypatch, "vsdd.gates.checks.modules")
    with gp.surveys_installed():
        unanswered = FR.measure(root, "", run3, delta_file=str(nomap))
    assert unanswered["route"] == "standard"
    assert any("not built yet" in one for one in unanswered["reasons"]), \
        unanswered["reasons"]


def test_t19_amendment_leaves_the_cycle(tmp_path):
    """CL-R1: an amendment run answers standard and leaves ``cycle.json``;
    the run that opened the cycle writes the route; a run of another request
    is refused. The break writes whenever derived."""
    from vsdd.state.cycles import cycle_read

    root = gp.project(tmp_path)
    # the cycle's stored route differs from the amendment's standard, so a
    # write would be visible (T19's break writes whenever derived)
    run = gp.feature_run(root, "bugfix", amendment=True)
    before = cycle_read(root, "c-feat-1")
    delta_path = gp.delta_file(root)
    with gp.surveys_installed():
        out = FR.measure(root, "", run, delta_file=str(delta_path))
    assert out["route"] == "standard" and out["amendment"] is True
    assert cycle_read(root, "c-feat-1") == before  # byte for byte untouched
    # a resumed standard run of the same request writes the route
    _end_live_runs(root)
    run2 = gp.feature_run(root, "standard", run_session="session-resumed")
    with gp.surveys_installed():
        out = FR.measure(root, "", run2, delta_file=str(gp.delta_file(root, intent="port")))
    assert out["route"] == "standard"
    # a run of another request: refused
    _end_live_runs(root)
    stranger = gp.feature_run(root, "standard", run_session="session-stranger")
    from vsdd.state.runs import run_set

    run_set(root, stranger, request="req-other")
    with gp.surveys_installed():
        refused = FR.measure(root, "", stranger, delta_file=str(gp.delta_file(root)))
    assert refused["ok"] is False
    assert "did not open cycle" in refused["error"]


def test_t20_grammar_and_files(tmp_path):
    """The grammar and file rows of 5.1 and 5.4: absent, a directory, too
    large, not UTF-8, not JSON, no object, key and type problems; the hub; a
    leak of the file's text is a defect. The path is named, never the text."""
    root = gp.project(tmp_path)
    run = gp.feature_run(root, "trivial")
    absent = Path(tmp_path) / "nope.json"
    with gp.surveys_installed():
        result = FR.measure(root, "", run, delta_file=str(absent))
    assert result["ok"] is False and "nope.json" in result["error"]
    directory = Path(tmp_path) / "adir"
    directory.mkdir()
    with gp.surveys_installed():
        result = FR.measure(root, "", run, delta_file=str(directory))
    assert result["ok"] is False and "not a file" in result["error"]
    # the refusal names the size, never an excerpt of the body (T20's break
    # prints the parse error's excerpt)
    marker = "UNIQUE_FILE_BODY_MARKER"
    big = Path(tmp_path) / "big.json"
    good = gp.delta_file(tmp_path, intent="enhancement",
                         contracts_changed=[], contracts_added=[])
    body = good.read_text(encoding="utf-8")
    big.write_text(body + marker + " " * (FR.DELTA_FILE_MAX + 1 - len(body)), encoding="utf-8")
    assert marker in big.read_text(encoding="utf-8")
    with gp.surveys_installed():
        result = FR.measure(root, "", run, delta_file=str(big))
    assert result["ok"] is False and "bytes" in result["error"]
    assert marker not in result["error"]
    binary = Path(tmp_path) / "binary.json"
    binary.write_bytes(b'{"intent": "\xff\xfe"}')
    with gp.surveys_installed():
        result = FR.measure(root, "", run, delta_file=str(binary))
    assert result["ok"] is False and "UTF-8" in result["error"]
    text = Path(tmp_path) / "text.json"
    text.write_text("not json", encoding="utf-8")
    with gp.surveys_installed():
        result = FR.measure(root, "", run, delta_file=str(text))
    assert result["ok"] is False and "not JSON" in result["error"]
    # a holdout file as the path leaks nothing: the refusal and the failures
    # carry no line of the file's body (WR-gate-plan-17)
    leak = Path(tmp_path) / "leak.json"
    leak.write_text("# HOLDOUT_SECRET_TEXT inside\nnot json\n", encoding="utf-8")
    with gp.surveys_installed():
        result = FR.measure(root, "", run, delta_file=str(leak))
    assert result["ok"] is False and "not JSON" in result["error"]
    dumped = json.dumps(result)
    assert "HOLDOUT_SECRET_TEXT" not in dumped, dumped[:400]
    # grammar problems: each is one failure line, nothing written, and the
    # file's body is not excerpted into the failures
    for problems in ({"intent": "shipping"}, {"severity": "loud"},
                     {"files_estimate": -1}, {"ui": "yes"},
                     {"critical_modules": ["nope"]}, {"extra": "key"}):
        path = gp.delta_file(tmp_path, **problems)
        with gp.surveys_installed():
            with pytest.raises(PL.GrammarProblems) as excinfo:
                FR.read_delta_file(path)
        assert excinfo.value.problems
        # through the measure, the problems are failure lines of a
        # passed:false answer that never excerpt the file's body
        broken = gp.delta_file(tmp_path, **problems)
        with gp.surveys_installed():
            measure_level = FR.measure(root, "", run, delta_file=str(broken))
        assert measure_level["passed"] is False
        assert all("the file says" not in one
                   for one in measure_level["failures"]), measure_level["failures"]


def test_t20_hub_refusal(tmp_path):
    """A hub is refused: its repositories take the route in their own
    clones, and there is no single ``cycle.json`` to write. Until hub-state,
    a ``cross_repo`` change is refused before anything is written
    (plan 1.3, WR-gate-plan-12; the break accepts it)."""
    from pathlib import Path as _Path
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "trivial")
    set_keys(root, "project", layout="hub")
    hub = _Path(root) / ".factory" / "factory.toml"
    hub.write_text(hub.read_text(encoding="utf-8")
                   + '\n[[repo]]\nname = "twin"\npath = "repos/twin"\n'
                     'url = "https://x.test/t"\n', encoding="utf-8")
    _seed_member(root, "twin", {"README.md": "# twin\n"})
    with gp.surveys_installed():
        result = FR.measure(root, "", run, delta_file=str(gp.delta_file(root)))
    # at a hub the route runs (the widening's hub-gates): the delta's
    # cross_repo names members, so the route answers on the hub's cycle
    assert result["ok"] is True, result
    crossing = gp.delta_file(
        root, intent="enhancement", files_estimate=4, contracts_changed=[],
        contracts_added=[], cross_repo=["nope", "twin"])
    with gp.modules_installed([("app", ["app/**"], "low")]):
        with gp.surveys_installed():
            refused = FR.measure(root, "", run, delta_file=str(crossing))
    assert refused["ok"] is False
    assert "no [[repo]] entry" in " ".join(refused["failures"]), refused


def test_t20_escaping_member_designed(tmp_path):
    """A hub whose ``[[repo]]`` entry names a path outside the project gets
    a designed answer, not an escaping HubError (the widening's ORCH-428):
    the route answers ``ok`` false naming the member's path, and the plan
    gate answers ``P-READY:unmeasurable`` with the same sentence."""
    from pathlib import Path as _Path
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "trivial")
    set_keys(root, "project", layout="hub")
    hub = _Path(root) / ".factory" / "factory.toml"
    hub.write_text(hub.read_text(encoding="utf-8")
                   + '\n[[repo]]\nname = "twin"\npath = "../twin"\n'
                     'url = "https://x.test/t"\n', encoding="utf-8")
    with gp.surveys_installed():
        refused = FR.measure(root, "", run, delta_file=str(gp.delta_file(root)))
    assert refused["ok"] is False, refused
    assert "the member path ../twin is not a relative path inside the project" \
        in json.dumps(refused), refused
    findings = gate_plan._p_ready({
        "root": root, "config": gate_plan._config(root), "cycle": "c-feat-1",
    })
    unmeasured = [one for one in findings
                  if one.get("key", "").startswith("P-READY:unmeasurable")]
    assert unmeasured, findings
    assert any("../twin" in one["title"] for one in unmeasured), unmeasured


def test_t20_member_lacks_measured_once_a_member(tmp_path):
    """At a hub the readiness lacks are measured once a ``[[repo]]`` entry,
    with the member's own head, paths and commands
    (fix-scaffold-lack-C1-3): a member holding app.py lacks no scaffold
    though the hub's own head tracks README.md alone, and a member holding
    notes alone lacks the scaffold named for it — the chore that meets it
    carries ``repo:``."""
    from tests.unit.hub_project import make_hub
    from vsdd.config import load as _load
    from vsdd.state import hub as SH

    hub = make_hub(tmp_path)
    config = _load(hub / ".factory" / "factory.toml")
    assert SH.site(hub, "api", config=config).git != hub
    lacks = gate_plan.planned_lacks(hub, config)
    assert not any(one.endswith(": scaffold") for one in lacks), lacks
    assert "scaffold" not in lacks, lacks
    # web's checkout holds notes alone: the scaffold lack is web's, named,
    # while api's app.py keeps api clear of it
    web = hub / "repos" / "web é"
    (web / "app.py").unlink()
    (web / "notes.md").write_text("# notes\n", encoding="utf-8")
    _member_commit(web, "notes alone")
    lacks = gate_plan.planned_lacks(hub, config)
    assert "web: scaffold" in lacks, lacks
    assert "api: scaffold" not in lacks, lacks
    # the plan gate's finding names the member and asks the chore for repo:
    findings = gate_plan._p_ready({"root": hub, "config": config,
                                   "cycle": "c-1"})
    member_findings = [one for one in findings
                       if "lack: web: scaffold" in str(one.get("key", ""))]
    assert member_findings, findings
    assert "repo: web" in member_findings[0]["title"], member_findings
    assert not any(str(one.get("key", "")).endswith("lack: scaffold")
                   for one in findings), findings


def _seed_member(root, name: str, files: dict) -> None:
    """One member checkout inside the project's hub, on the hub's
    integration branch (a member has no state tree of its own): a git
    repository of its own seeded with ``files``. The checkout alone stands
    — no remote, so the identity rides on the commit and never on a push."""
    import subprocess

    directory = root / "repos" / name
    directory.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "develop"], cwd=directory,
                   check=True, capture_output=True)
    for rel, text in files.items():
        path = directory / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    identity = ["-c", "user.email=factory@example.test",
                "-c", "user.name=Factory Test"]
    subprocess.run(["git", *identity, "add", "-A"], cwd=directory,
                   check=True, capture_output=True)
    subprocess.run(["git", *identity, "commit", "-qm", f"seed {name}"],
                   cwd=directory, check=True, capture_output=True)
    return directory


def _chore_md(story: str, repo: str) -> str:
    """One readiness chore of the method ``repo-setup``, its ``repo:`` the
    member the finding asks for."""
    return "\n".join([
        "---", f"id: {story}", "title: The readiness chore", "status: draft",
        "cycle: c-feat-1", "kind: chore", "priority: P1",
        "criticality: medium", f"repo: {repo}",
        "impl_method: repo-setup", "contracts: [BC-1.01.001]",
        "---", "", "## Acceptance criteria", "", "### AC-1 (BC-1.01.001)",
        "The chore is done.", "",
    ])


def _trivial_delta(root):
    """The trivial delta: the grammar's nine keys with no contract change."""
    return gp.delta_file(root, contracts_changed=[], contracts_added=[])


def test_t20_readiness_items_at_a_hub_are_schema_clean(tmp_path):
    """A trivial route at a hub whose member holds a README alone: the
    readiness item carries the bare lack in ``need`` and the member in
    ``repo``, so the shipped route-data schema answers nothing (the
    widening's widen-hub-gates-r2-C1-1); the plan gate's ``_missing`` lists
    the need until a chore with the member's ``repo:`` is admitted, and a
    chore of another member meets nothing (fix-scaffold-lack-C1-3)."""
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "trivial")
    set_keys(root, "project", layout="hub")
    hub = root / ".factory" / "factory.toml"
    hub.write_text(hub.read_text(encoding="utf-8")
                   + '\n[[repo]]\nname = "twin"\npath = "repos/twin"\n'
                     'url = "https://x.test/t"\n'
                   + '\n[[repo]]\nname = "api"\npath = "repos/api"\n'
                     'url = "https://x.test/a"\n', encoding="utf-8")
    _seed_member(root, "twin", {"README.md": "# twin\n"})
    _seed_member(root, "api", {"app.py": "VALUE = 1\n", "README.md": "# api\n"})
    with gp.surveys_installed(), gp.modules_installed([("app", ["app/**"], "low")]):
        result = FR.measure(root, "", run, delta_file=str(_trivial_delta(root)))
    assert result["ok"] is True, result
    assert result["route"] == "trivial", result
    assert validate(result, schema_of("route-data"), _registry()) == []
    scaffold = [one for one in result["readiness"]
                if one["need"] == "scaffold" and one["repo"] == "twin"]
    assert scaffold == [{"need": "scaffold", "kind": "chore",
                         "method": "repo-setup", "repo": "twin",
                         "depends_on": []}], result["readiness"]
    # P-CL-R3: each member-named item is listed until the chore with its
    # member's repo: is admitted — two scaffold items stand, api's is met
    # by the api chore, twin's by the twin chore. At a hub the member is
    # named in the list, in the lack's own form (widen-hub-gates-r2-C1-1):
    # two members that lack the same need read as two lines.
    missing = gate_plan._missing(root, "c-feat-1")
    assert missing.count("twin: scaffold") == 1, missing
    assert missing.count("api: scaffold") == 1, missing
    gp.write_story(root, "S-0.01", _chore_md("S-0.01", "api"))
    gp.admit_story(root, run, "S-0.01")
    # the plan gate's finding stands while no chore of the member's repo:
    # meets it (fix-scaffold-lack-C1-3)
    ctx = {"root": root, "config": gate_plan._config(root), "cycle": "c-feat-1"}
    ready = [one for one in gate_plan._p_ready(ctx)
             if "lack: twin: scaffold" in str(one.get("key", ""))]
    assert ready, gate_plan._p_ready(ctx)
    missing = gate_plan._missing(root, "c-feat-1")
    assert missing.count("twin: scaffold") == 1, missing
    assert missing.count("api: scaffold") == 0, missing
    gp.write_story(root, "S-0.02", _chore_md("S-0.02", "twin"))
    gp.admit_story(root, run, "S-0.02")
    assert "twin: scaffold" not in gate_plan._missing(root, "c-feat-1")
    ready = [one for one in gate_plan._p_ready(ctx)
             if "lack: twin: scaffold" in str(one.get("key", ""))]
    assert not ready, gate_plan._p_ready(ctx)


def test_t20_chore_without_repo_meets_nothing(tmp_path):
    """A draft chore of the method ``repo-setup`` with no ``repo:`` line
    meets no member's lack (fix-scaffold-lack-C1-3): the plan gate still
    holds the P-READY:no_chore finding keyed ``lack: twin: scaffold``, and
    the need stands in ``_missing`` until a chore with the member's
    ``repo:`` is admitted."""
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "trivial")
    set_keys(root, "project", layout="hub")
    hub = root / ".factory" / "factory.toml"
    hub.write_text(hub.read_text(encoding="utf-8")
                   + '\n[[repo]]\nname = "twin"\npath = "repos/twin"\n'
                     'url = "https://x.test/t"\n'
                   + '\n[[repo]]\nname = "api"\npath = "repos/api"\n'
                     'url = "https://x.test/a"\n', encoding="utf-8")
    _seed_member(root, "twin", {"README.md": "# twin\n"})
    _seed_member(root, "api", {"app.py": "VALUE = 1\n", "README.md": "# api\n"})
    with gp.surveys_installed(), gp.modules_installed([("app", ["app/**"], "low")]):
        result = FR.measure(root, "", run, delta_file=str(_trivial_delta(root)))
    assert result["ok"] is True, result
    # the draft chore carries the method and no ``repo:``: it meets nothing
    # (admission would refuse it at a hub, which names the members to set)
    gp.write_story(root, "S-0.03", _chore_md_without_repo("S-0.03"))
    ctx = {"root": root, "config": gate_plan._config(root), "cycle": "c-feat-1"}
    ready = [one for one in gate_plan._p_ready(ctx)
             if "lack: twin: scaffold" in str(one.get("key", ""))]
    assert ready, gate_plan._p_ready(ctx)
    assert "twin: scaffold" in gate_plan._missing(root, "c-feat-1")


def _chore_md_without_repo(story: str) -> str:
    """One readiness chore of the method ``repo-setup`` with no ``repo:``
    line -- the fix-scaffold-lack-C1-3 case that meets no member's lack."""
    return "\n".join([
        "---", f"id: {story}", "title: The readiness chore", "status: draft",
        "cycle: c-feat-1", "kind: chore", "priority: P1",
        "criticality: medium",
        "impl_method: repo-setup", "contracts: [BC-1.01.001]",
        "---", "", "## Acceptance criteria", "", "### AC-1 (BC-1.01.001)",
        "The chore is done.", "",
    ])


def test_t20_member_not_cloned_unmeasurable(tmp_path):
    """A member not cloned is a designed refusal, never a pass that
    measures the entry's lacks away (the widening's
    widen-hub-gates-r2-C1-2; plan 5.1 row 1): the plan gate answers
    ``P-READY:unmeasurable`` naming the member, and the route answers
    ``ok`` false with the site's M4 sentence."""
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "trivial")
    set_keys(root, "project", layout="hub")
    hub = root / ".factory" / "factory.toml"
    hub.write_text(hub.read_text(encoding="utf-8")
                   + '\n[[repo]]\nname = "twin"\npath = "repos/twin"\n'
                     'url = "https://x.test/t"\n', encoding="utf-8")
    member = _seed_member(root, "twin", {"README.md": "# twin\n"})
    member.rename(root / "repos" / "twin-held")
    ctx = {"root": root, "config": gate_plan._config(root), "cycle": "c-feat-1"}
    findings = gate_plan._p_ready(ctx)
    unmeasured = [one for one in findings
                  if str(one.get("key", "")).startswith("P-READY:unmeasurable")]
    assert unmeasured, findings
    assert any("twin" in one["title"] for one in unmeasured), findings
    with gp.surveys_installed(), gp.modules_installed([("app", ["app/**"], "low")]):
        refused = FR.measure(root, "", run, delta_file=str(_trivial_delta(root)))
    assert refused["ok"] is False, refused
    assert "twin" in json.dumps(refused), refused


def _member_commit(root, message: str) -> None:
    """One member commit with the fixture's identity, loud (the widening's
    WR-hub-gates-11): pr mode's target head is the remote's, so the push
    rides with the commit."""
    import subprocess

    identity = ["-c", "user.email=factory@example.test",
                "-c", "user.name=Factory Test"]
    subprocess.run(["git", *identity, "add", "-A"], cwd=root, check=True,
                   capture_output=True)
    subprocess.run(["git", *identity, "commit", "-qm", message], cwd=root,
                   check=True, capture_output=True)
    subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=root,
                   check=True, capture_output=True)


def test_t20_cross_repo_refused_before_anything_is_written(tmp_path):
    """A non-empty ``cross_repo`` on a project that is no hub: the
    hub-layout refusal, and nothing is written (WR-gate-plan-12)."""
    from vsdd.state.cycles import closure_read, cycle_read

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "standard")
    crossing = gp.delta_file(root, intent="enhancement", files_estimate=4,
                             contracts_changed=[], contracts_added=[],
                             cross_repo=["twin", "other"])
    with gp.modules_installed([("app", ["app/**"], "low")]):
        with gp.surveys_installed():
            refused = FR.measure(root, "", run, delta_file=str(crossing))
    assert refused["ok"] is False
    assert "this project is not a hub" in refused["error"], refused["error"]
    stored = closure_read(root, "c-feat-1", "feature", "") or {}
    assert stored["delta"]["digest"] == "0123456789abcdef"  # the seed, not ours
    assert cycle_read(root, "c-feat-1")["route"] == "standard"


def test_t20_grammar_closings(tmp_path):
    """The closed surface of 5.4 item 1 (WR-gate-plan-25):
    ``contracts_changed`` names contracts that exist; a key defined twice is
    refused; ``cross_repo`` holds non-empty names; the stored payload is
    compared whole, so a later call with a changed route rewrites."""
    from vsdd.state.cycles import closure_read

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "trivial")
    # a contract id no artifact defines is a grammar problem
    ghost = gp.delta_file(root, intent="enhancement", files_estimate=4,
                          contracts_changed=[], contracts_added=[],
                          modules=["app"])
    good = ghost.read_text(encoding="utf-8").replace(
        '"contracts_changed": []', '"contracts_changed": ["BC-9.99.999"]')
    ghost.write_text(good, encoding="utf-8")
    with gp.modules_installed([("app", ["app/**"], "low")]):
        with gp.surveys_installed():
            result = FR.measure(root, "", run, delta_file=str(ghost))
    assert result["passed"] is False
    assert any("BC-9.99.999" in one and "no contract artifact" in one
               for one in result["failures"]), result["failures"]

    # a key defined twice: the first occurrence is not silently dropped
    doubled = gp.delta_file(root, intent="enhancement", files_estimate=4,
                            contracts_changed=[], contracts_added=[])
    body = doubled.read_text(encoding="utf-8")
    doubled.write_text(body.replace("{", "{", 1).replace(
        '{\n  "intent": "enhancement",',
        '{\n  "intent": "bug-fix",\n  "intent": "enhancement",', 1),
        encoding="utf-8")
    with gp.surveys_installed():
        with pytest.raises(PL.GrammarProblems) as excinfo:
            FR.read_delta_file(doubled)
    assert any("twice" in one for one in excinfo.value.problems)

    # an empty repository name is refused
    base = json.loads(gp.delta_file(tmp_path).read_text(encoding="utf-8"))
    base["cross_repo"] = [""]
    with gp.surveys_installed():
        with pytest.raises(ValueError) as excinfo:
            FR.read_delta(json.dumps(base))
    assert "non-empty repository names" in str(excinfo.value)

    # the whole payload but ``at`` is compared: a changed route rewrites
    with gp.modules_installed([("app", ["app/**"], "low")]):
        with gp.surveys_installed():
            FR.measure(root, "", run, delta_file=str(gp.delta_file(
                root, intent="enhancement", files_estimate=4,
                contracts_changed=[], contracts_added=[])))
        before = closure_read(root, "c-feat-1", "feature", "")["delta"]
        assert before["route"] == "trivial"
        other = gp.delta_file(root, intent="bug-fix", severity="high",
                              contracts_changed=[], contracts_added=[])
        with gp.surveys_installed():
            second = FR.measure(root, "", run, delta_file=str(other))
        after = closure_read(root, "c-feat-1", "feature", "")["delta"]
        assert after["route"] == "bugfix", after
        assert second["route"] == "bugfix"


def test_t21_kill_points(tmp_path):
    """5.2 for the route: a raise after each write is completed by the next
    call, every write repeating to the same bytes — the stored delta, the
    route in ``cycle.json``, the run's amendment on standard, and the record
    (WR-gate-plan-5). Row 6 through ``bin/vsdd``."""
    import subprocess

    from vsdd.state import cycles as cycles_mod
    from vsdd.state import runs as runs_mod
    from vsdd.state.cycles import closure_read, cycle_read
    from vsdd.gates import planlib as PL

    bin_vsdd = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"
    map_row = [("app", ["app/**"], "low")]
    for killer in ("closure", "cycle", "record", "run_set"):
        root = gp.project(tmp_path / killer)
        # the cycle killer needs a stored route that differs from the derived
        # one (5.3, T21); the run_set killer needs the standard route, the
        # one that marks the run
        derived = "standard" if killer == "run_set" else "trivial"
        stored = "bugfix" if killer == "cycle" else derived
        run = gp.feature_run(root, stored)
        delta_path = gp.delta_file(
            root, intent="enhancement",
            contracts_changed=[gp.CONTRACT] if killer == "run_set" else [],
            contracts_added=[])
        if killer == "run_set":
            module, target, original = runs_mod, "run_set", runs_mod.run_set
        else:
            target = {"closure": "closure_update", "cycle": "cycle_write",
                      "record": "stamp"}[killer]
            module = cycles_mod if killer != "record" else None
            original = PL.stamp if killer == "record" else getattr(cycles_mod, target)
        calls = {"n": 0}

        def raise_once(*args, **kwargs):
            calls["n"] += 1
            if calls["n"] != 1:
                return original(*args, **kwargs)
            if killer == "record":
                # a kill before the record leaves none (5.2); the break
                # writes the record first
                raise RuntimeError("killed before the write")
            # a raise after each write (plan 7): the write completed, and
            # the next call repeats it to the same bytes
            original(*args, **kwargs)
            raise RuntimeError("killed after the write")

        if killer == "record":
            PL.stamp = raise_once
        else:
            setattr(module, target, raise_once)
        try:
            with pytest.raises(RuntimeError):
                with gp.modules_installed(map_row), gp.surveys_installed():
                    FR.measure(root, "", run, delta_file=str(delta_path))
        finally:
            if killer == "record":
                PL.stamp = original
            else:
                setattr(module, target, original)
        with gp.surveys_installed():
            killed_left_no_record(root)
        with gp.modules_installed(map_row), gp.surveys_installed():
            out = FR.measure(root, "", run, delta_file=str(delta_path))
        assert out["passed"] is True
        assert cycle_read(root, "c-feat-1")["route"] == derived, killer
        stored_after = closure_read(root, "c-feat-1", "feature", "")["delta"]
        assert stored_after["route"] == derived
        # the next call stored the delta from the file (the seed's intent is
        # `feature`): under the run_set write moved first, the second call
        # answers as the amendment and the file's analysis is never stored
        assert stored_after["intent"] == "enhancement", stored_after
        if killer == "run_set":
            from vsdd.state.runs import run_read

            assert run_read(root, run)["amendment"] is True
    # row 6 through bin/vsdd (STACK-gate-plan-2, widen-gate-plan-r3-C2-1).
    # No stand-in reaches a subprocess, so the launcher's branch is the
    # provider's, not the test's: with P5 absent the run answers the loud
    # refusal (ok false, exit 1); with P5 present — survey-plan on the
    # stack — it answers the row in full (1.4 row 6: exit 0, the route in
    # ``cycle.json``, a record that ``evidence_read`` finds).
    if bin_vsdd.is_file():
        root = gp.project(tmp_path / "bin")
        run = gp.feature_run(root, "trivial", run_session="session-bin")
        from tests.unit.story_ready import write_caller

        done = subprocess.run(
            [str(bin_vsdd), "-C", str(root), "feature", "route", "--run", run,
             "--delta-file", str(gp.delta_file(root, intent="enhancement",
                                               contracts_changed=[], contracts_added=[])),
             "--json"],
            capture_output=True, text=True,
            env={"HOME": str(Path(root).parent), "PATH": with_uv("/usr/bin:/bin"),
                 "VSDD_CALLER": write_caller(root)},
        )
        answer = json.loads(done.stdout)
        if gp.provider("vsdd.state.surveys.feature"):
            from vsdd.state.gate_evidence import evidence_read

            assert done.returncode == 0, done.stdout + done.stderr
            assert answer["ok"] is True and answer["passed"] is True, answer
            route = answer["route"]
            # the map (P13/P25) decides between trivial and standard; both
            # are the row answered in full
            assert route in ("standard", "trivial"), answer
            assert cycle_read(root, "c-feat-1")["route"] == route
            assert evidence_read(root, "c-feat-1", "route", answer["sha"]) is not None
        else:
            assert done.returncode == 1, done.stdout + done.stderr
            assert answer["ok"] is False
            assert "intent list" in answer["error"]


def test_t21_no_surveys_in_process(tmp_path, monkeypatch):
    """The absent-path twin in process (widen-gate-plan-r3-C2-1): with P5
    made absent by ``make_absent`` — on any tree, below or above survey-plan
    — the route answers the loud refusal before any write. The input is
    shown accepted first (plan 7)."""
    from vsdd.state.cycles import closure_read, cycle_read

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "standard")
    delta_path = gp.delta_file(root, intent="enhancement",
                               contracts_changed=[], contracts_added=[])
    with gp.surveys_installed():
        accepted = FR.measure(root, "", run, delta_file=str(delta_path))
    assert accepted["passed"] is True, accepted["failures"]
    _end_live_runs(root)
    run2 = gp.feature_run(root, "standard", run_session="session-nosurveys")
    gp.make_absent(monkeypatch, "vsdd.state.surveys.feature")
    refused = FR.measure(root, "", run2, delta_file=str(delta_path))
    assert refused["ok"] is False, refused
    assert "intent list" in refused["error"], refused["error"]
    # the refusal comes before any write: the cycle keeps its stored route,
    # and the stored delta is still feature_run's seed. The route alone
    # cannot see a write — the seed's route and the file analysis's are both
    # standard (widen-gate-plan-r4-C1-1) — so digest and intent are what is
    # asserted: a write would replace them with the file's (intent
    # enhancement, the payload's digest, as the break measures).
    assert cycle_read(root, "c-feat-1")["route"] == "standard"
    stored = closure_read(root, "c-feat-1", "feature", "")["delta"]
    assert stored["digest"] == "0123456789abcdef", stored  # the seed's
    assert stored["intent"] == "feature", stored  # the file's is enhancement


def test_t20_cross_repo_refused_on_the_amendment_path(tmp_path):
    """A non-empty ``cross_repo`` is refused on every path — the amendment
    run's too (WR-gate-plan-12; the break checks it in the opener's branch
    only, and the amendment answers standard)."""
    from vsdd.state.cycles import closure_read

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "trivial", amendment=True)
    crossing = gp.delta_file(root, intent="enhancement", files_estimate=4,
                             contracts_changed=[], contracts_added=[],
                             cross_repo=["twin"])
    with gp.surveys_installed():
        refused = FR.measure(root, "", run, delta_file=str(crossing))
    assert refused["ok"] is False
    assert "this project is not a hub" in refused["error"], refused["error"]
    stored = closure_read(root, "c-feat-1", "feature", "") or {}
    assert stored["delta"]["digest"] == "0123456789abcdef"  # the seed, not ours


def test_t18_digest_failure_is_ok_false(tmp_path, monkeypatch):
    """A failing digest of the stored analysis is 5.1's row 2: ``ok: false``
    naming the class — never a pass whose record cannot be written
    (WR-gate-plan-22; the break answers sha '' and passes)."""
    from vsdd.state import digests

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "trivial")

    def broken(paths, root=None):
        raise OSError("the digest is unavailable")

    monkeypatch.setattr(digests, "digest", broken)
    result = FR.measure(root, "", run)  # no delta file: the stored branch
    assert result["ok"] is False, result
    assert "OSError" in result["error"], result


def test_t20_changed_readiness_rewrites_the_delta(tmp_path):
    """The whole payload but ``at`` is compared (WR-gate-plan-25): the same
    nine keys and the same route with a different readiness rewrite the
    stored delta (the break compares the nine keys and the route only)."""
    from tests.unit._repo import set_keys
    from vsdd.state.cycles import closure_read

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "trivial")
    measure = lambda: FR.measure(  # noqa: E731
        root, "", run,
        delta_file=str(gp.delta_file(root, intent="enhancement",
                                     files_estimate=4, contracts_changed=[],
                                     contracts_added=[])))
    set_keys(root, "commands", test="", test_report="")  # the harness lack
    with gp.modules_installed([("app", ["app/**"], "low")]):
        with gp.surveys_installed():
            assert measure()["passed"] is True
    before = closure_read(root, "c-feat-1", "feature", "")["delta"]
    assert any(one["need"] == "harness" for one in before["readiness"]), before
    set_keys(root, "commands", test="true", test_report="junit:build/junit.xml")
    with gp.modules_installed([("app", ["app/**"], "low")]):
        with gp.surveys_installed():
            assert measure()["passed"] is True
    after = closure_read(root, "c-feat-1", "feature", "")["delta"]
    assert after["readiness"] != before["readiness"], after
    assert not [one for one in after["readiness"] if one["need"] == "harness"], after


def killed_left_no_record(root):
    """5.2: a kill in a gap leaves no record, so the step runs the command
    again (the break writes the record first)."""
    from vsdd.state.gate_evidence import evidence_dir

    directory = evidence_dir(root, "c-feat-1")
    left = sorted(p.name for p in directory.glob("*.json")) if directory.is_dir() else []
    assert not left, left


def cycle_write_of(root):
    from vsdd.state import cycles

    return {"fn": cycles.cycle_write}


def _patch_cycle_write(root, replacement):
    from vsdd.state import cycles

    cycles.cycle_write = replacement


from pathlib import Path  # noqa: E402


def _end_live_runs(root) -> None:
    """End the live feature runs: the feature scope holds one lock, so the
    next run of the tests begins after the previous one ended."""
    from vsdd.state.runs import run_end, runs_list

    for record in runs_list(root, live=True):
        run_end(root, str(record["id"]))
