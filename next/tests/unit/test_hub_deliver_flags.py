"""The ``flags`` check a repository and the flag rows at a hub (plan
widen/wave-5 hub-deliver.md 3.3, 3.5; RESOLUTIONS-hub.md P5, P10; ORDER.md
9.3). The flags gates measure a member: every reader takes ``repo``, at a
hub a call with none raises; the rows loop over the members."""

from __future__ import annotations

import pytest

from tests.unit.hub_run_project import make, release_hub, vsdd


def _flags_config(hub):
    from vsdd.config import load

    return load(hub / ".factory" / "factory.toml")


def test_readers_raise_without_a_member_at_a_hub(tmp_path):
    """F::per_repo (P10): ``TC.last``, ``TC.removal`` and ``TC.on`` at a hub
    with no member raise :class:`SCK.FlagsUnmeasured`; with ``repo`` the
    member is read — a member with no evidence answers empty, never a
    fault; a single project is unchanged."""
    from vsdd.flags import story_checks as SCK
    from vsdd.flags import tree_checks as TC

    hub, _run = release_hub(tmp_path)
    config = _flags_config(hub)
    for call in (lambda: TC.last(hub, "release"),
                 lambda: TC.on(hub, "F:x", ),
                 lambda: TC.removal(hub, config, hub / "somewhere")):
        with pytest.raises(SCK.FlagsUnmeasured):
            call()
    # with the member, the read happens: no evidence, an empty answer
    assert TC.last(hub, "release", repo="api") is None
    assert TC.on(hub, "F:x", repo="web")[0] is False
    assert TC.removal(hub, config, hub / "somewhere", repo="api") == []
    # a single project is unchanged: no member, no raise
    from tests.unit.story_ready import make_project

    lone = make_project(tmp_path / "single")
    assert TC.last(lone, "release", repo="") is None


def test_the_member_reader_of_the_rows(tmp_path, monkeypatch):
    """F::rows_hub (3.5): ``_members`` — ``("",)`` in a single project;
    ``(site.name,)`` in a run that names a member; every member of the
    configuration in a hub-level run. The two checkpoint rows pass
    ``ctx.site`` through."""
    from tests.unit.story_ready import make_project
    from vsdd.flags import lifecycle as LC
    from vsdd.state.hub import site as sh_site

    hub, _run = release_hub(tmp_path)
    config = _flags_config(hub)
    assert LC._members(hub, config) == ("api", "web")
    assert LC._members(hub, config, site=sh_site(hub, "api")) == ("api",)
    lone = make_project(tmp_path / "single")
    assert LC._members(lone, _flags_config(lone)) == ("",)
    # a checkpoint row passes the run's member: a stand-in ctx whose site
    # names api reaches keep_items as that member alone
    class _Ctx:
        root = hub
        site = sh_site(hub, "api")
        errors = []

    from vsdd.state.surveys import row_flags_life

    names = []

    def spy(ctx, *, site=None):
        names.append(tuple(LC._members(ctx.root, _flags_config(ctx.root),
                                       site=site)))

    monkeypatch.setattr(LC, "keep_items", spy)
    for row in row_flags_life.ROWS:
        if row.name == "flag_items":
            row.fn(_Ctx())
    assert names == [("api",)]


def test_the_release_packet_carries_each_member(tmp_path):
    """F::packet_members (3.5): the packet's section holds each member's
    ``<name>:`` line over its own integration worktree — api's tree
    stands, web's does not, and each still answers its own block: the hub
    as such is no longer "not measured"."""
    from tests.unit.hub_run_project import _git
    from vsdd.flags import lifecycle as LC
    from vsdd.state.hub import site
    from vsdd.state import worktrees as WT

    hub, _run = release_hub(tmp_path)
    code_s, out_s, err_s = vsdd(hub, "config", "set", "flags.enabled", "true",
                                tmp=tmp_path)
    assert code_s == 0, (out_s, err_s)
    # flags state "on": the hub's config carries the approved decision
    # (the packet reads the root's own configuration, D9)
    hub_toml = hub / ".factory" / "factory.toml"
    hub_toml.write_text(
        hub_toml.read_text(encoding="utf-8")
        + "\n[flags.approved]\ndecision = \"ADR-007\"\n", encoding="utf-8")
    # api's integration tree stands; web's does not: measured beside not
    member = site(hub, "api")
    _git(member.git, "checkout", "-qB", member.branch)
    WT.set_integration(hub, _rev_parse(member.git), repo="api")
    lines = LC.packet_release(hub, "c-1", {"_kind": "release"})
    text = "\n".join(lines)
    assert "### Feature flags — api:" in text
    assert "### Feature flags — web:" in text
    # one block a member: the api header stands before the web one, each
    # over its own view (WT.integration_path(root) is not called)
    assert text.index("### Feature flags — api:") \
        < text.index("### Feature flags — web:")
    assert LC.packet_release(hub, "c-1", {"_kind": "story"}) == []


def test_a_member_without_an_integration_tree_gives_its_line(tmp_path):
    """F::unmeasured_member (3.5, 5.1): a member whose flags cannot be
    measured costs nothing of the others: the packet still holds its own
    block, the readers answer honestly for it, and nothing raises — the
    only raise is a reader called with no member at all (f::per_repo)."""
    from tests.unit.hub_run_project import _git
    from vsdd.flags import tree_checks as TC
    from vsdd.flags import lifecycle as LC
    from vsdd.state.hub import site
    from vsdd.state import worktrees as WT

    hub, _run = release_hub(tmp_path)
    code_s, out_s, err_s = vsdd(hub, "config", "set", "flags.enabled", "true",
                                tmp=tmp_path)
    assert code_s == 0, (out_s, err_s)
    hub_toml = hub / ".factory" / "factory.toml"
    hub_toml.write_text(
        hub_toml.read_text(encoding="utf-8")
        + "\n[flags.approved]\ndecision = \"ADR-007\"\n", encoding="utf-8")
    member = site(hub, "api")
    _git(member.git, "checkout", "-qB", member.branch)
    WT.set_integration(hub, _rev_parse(member.git), repo="api")
    # web has no integration tree: the packet answers per member and never
    # with the hub's own "not measured" line
    lines = LC.packet_release(hub, "c-1", {"_kind": "release"})
    text = "\n".join(lines)
    assert "### Feature flags — web:" in text
    assert not any(line.strip() == "- not measured" for line in lines)
    # the readers answer for web honestly: its own (empty) view
    assert TC.last(hub, "release", repo="web") is None
    assert TC.on(hub, "checkout-v3", repo="web")[0] is False
    assert TC.removal(hub, _flags_config(hub), hub / "x", repo="web") == []
    # the rows of the checkpoint still run over both members
    answer = LC.items(hub, _flags_config(hub))
    assert "problems" in answer and "written" in answer


def test_the_pull_request_of_a_member_names_its_runbook(tmp_path):
    """f::pr_member (3.5): the pull request of a story of ``api`` names
    ``api``'s own runbook — the story's ``repo`` governs the read, not the
    hub's."""
    from tests.unit.flags_project import write_record
    from vsdd.flags import lifecycle as LC


    hub, _run = release_hub(tmp_path)
    hub_toml = hub / ".factory" / "factory.toml"
    hub_toml.write_text(
        hub_toml.read_text(encoding="utf-8")
        + '\n[flags.approved]\ndecision = "ADR-007"\nrunbook = "docs/hub.md"\n'
        "\n[flags.approved.repo.api]\nrunbook = \"docs/api-flags.md\"\n",
        encoding="utf-8")
    (hub / "docs").mkdir(exist_ok=True)
    (hub / "docs" / "hub.md").write_text("# the hub's runbook\n")
    (hub / "docs" / "api-flags.md").write_text("# api's own runbook\n")
    # the story of api, its flag turned on by the story
    from vsdd.state.artifacts import path_for

    hit = path_for("S-4.01")
    assert hit is not None
    rel = hub / hit[1]
    rel.parent.mkdir(parents=True, exist_ok=True)
    rel.write_text("\n".join([
        "---",
        "id: S-4.01",
        'title: "The flag story of api"',
        "status: draft",
        "cycle: c-1",
        "kind: feature",
        "repo: api",
        "priority: P1",
        "criticality: medium",
        "contracts: []",
        "flag: checkout-v3",
        'flag_change: "enable"',
        "---",
        "",
        "## Acceptance criteria",
        "",
        "- holds.",
        "",
    ]), encoding="utf-8")
    write_record(hub, "checkout-v3", story="S-4.01")
    lines = LC.pull_sections(hub, "S-4.01")
    text = "\n".join(lines)
    assert "docs/api-flags.md" in text, text  # the member's own runbook
    assert "docs/hub.md" not in text, text


def _rev_parse(git_at):
    import subprocess

    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(git_at),
                          check=True, capture_output=True, text=True).stdout.strip()


def test_the_joined_release_answer(tmp_path):
    """F::joined (3.4, WV-7, RH P5): ``GH.joined_release`` — no
    ``metrics.repos``, the required union, each finding's ``<name>/`` in
    its path and key, the diff one text with the member's prefixes."""
    from vsdd.gates import hubgate as GH
    from vsdd.state.hub import site

    hub, _run = release_hub(tmp_path)
    from vsdd.state.hub import head_of, hub_heads

    head = head_of(hub_heads(hub))
    sites = [site(hub, "api"), site(hub, "web")]

    def _base(member_site):
        import subprocess

        return subprocess.run(["git", "rev-parse", "HEAD~1"], cwd=str(member_site.git),
                              check=True, capture_output=True, text=True).stdout.strip()
    results = [
        {"repo": "api", "ok": True, "gate": "release", "base": _base(sites[0]),
         "sha": _head_of_member(sites[0]), "metrics": {"required": ["unit"],
                                                       "needs": {"unit": True},
                                                       "repos": ["api"]},
         "findings": [{"key": "H:src/x.py:0.5:1", "category": "H",
                       "location": {"path": "src/x.py"}}]},
        {"repo": "web", "ok": True, "gate": "release", "base": _base(sites[1]),
         "sha": _head_of_member(sites[1]), "metrics": {"required": ["unit", "lint"],
                                                       "needs": {"lint": True}},
         "findings": []},
    ]
    answer = GH.joined_release(sites, results, head)
    assert answer["sha"] == head
    del head
    metrics = answer["metrics"]
    assert "repos" not in metrics
    assert metrics["required"] == ["unit", "lint"]
    assert metrics["needs"] == {"unit": True, "lint": True}
    assert "a/api/delivered.txt" in answer["diff_patch"]
    made = answer["findings"][0]
    assert made["location"]["path"] == "api/src/x.py"
    assert made["key"] == "H:api/src/x.py:0.5:1"


def _head_of_member(member_site):
    import subprocess

    return subprocess.run(
        ["git", "rev-parse", member_site.branch],
        cwd=str(member_site.git), check=True, capture_output=True, text=True,
    ).stdout.strip()


def test_grounded_and_integration_first(tmp_path):
    """F::grounded, F::integration_first (P5, P6): the hub-level ``verify``
    unit's tree is the integration directory; with ``commands.integration``
    unset ``GI.owed`` is ``""``, with one set and not passed it is M12's
    text, and the gate attempts nothing."""
    from vsdd.gates import gate_integration as GI
    from vsdd.state import worktrees as WT

    hub, _run = release_hub(tmp_path)
    from tests.unit.hub_run_project import _git
    from vsdd.state.hub import site

    for name in ("api", "web"):
        member = site(hub, name)
        _git(member.git, "checkout", "-qB", member.branch)
        WT.set_integration(hub, _rev_parse(member.git), repo=name)
    tree = WT.unit_tree(hub, "verify", "")
    assert tree == WT.integration_path(hub, repo="api").parent
    config = _flags_config(hub)
    assert GI.owed(hub, config) == ""  # commands.integration unset
    # M12's remedy: a set integration command that has not passed (the
    # table's own empty value is edited in place)
    hub_toml = hub / ".factory" / "factory.toml"
    hub_toml.write_text(hub_toml.read_text(encoding="utf-8").replace(
        'coverage = ""\nintegration = ""',
        'coverage = ""\nintegration = "false"'), encoding="utf-8")
    config = _flags_config(hub)
    owed = GI.owed(hub, config)
    assert "integration" in owed and "/vsdd-factory:multi" in owed



def test_the_gate_joins_through_the_release_path(tmp_path, monkeypatch):
    """F::joined through ``GR._measure_joined`` (WR-hub-deliver-4): the hub
    path's one call answers WV-7's keys and no ``metrics.repos``; with
    ``GI.owed`` not empty the answer is not attempted (M12)."""
    from vsdd.gates import gate_integration as GI
    from vsdd.gates import gate_release as GR
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    from tests.unit.hub_run_project import _release_run

    run_id = _release_run(hub, cycle)
    sites = [site(hub, "api"), site(hub, "web")]

    def measure_one(root, run, *, wait, retry, only, session_id, repo=""):
        return {"ok": True, "passed": True, "gate": "release", "repo": repo,
                "sha": _head_of_member(_site_of(hub, repo)),
                "base": _head_of_member(_site_of(hub, repo)),
                "state": "measured", "failures": [], "metrics": {}}

    def _site_of(root, name):
        from vsdd.state.hub import site as sh_site

        return sh_site(root, name)

    monkeypatch.setattr(GR, "_measure_one", measure_one)
    answer = GR._measure_joined(hub, run_id, sites, wait=0, retry="",
                                only="", session_id="")
    assert answer["ok"] is True and answer["gate"] == "release", answer
    metrics = answer["metrics"]
    assert "repos" not in metrics, metrics
    assert "required" in metrics and "needs" in metrics and "base" in metrics
    assert "diff_patch" in answer and "holdout" in metrics
    # M12: the integration command the table names has not passed — the
    # answer is not attempted, with the owed text
    monkeypatch.setattr(GI, "owed", lambda root, config: "the integration gate "
                                                        "did not pass: run /vsdd-factory:multi")
    answer = GR._measure_joined(hub, run_id, sites, wait=0, retry="",
                                only="baseline", session_id="")
    assert answer["ok"] is False, answer
    assert answer.get("attempted") is False or "not" in str(answer.get("state", "")) \
        or "integration" in str(answer.get("error", "")), answer


def test_a_flag_record_of_no_member_is_a_line(tmp_path, monkeypatch):
    """WR-hub-deliver-17: a record that names no member is one line of
    F-USED, never a silent drop; the guard of F-USED is the bypass scan's
    own problems (WR-hub-deliver-10)."""
    from vsdd.flags import story_checks as SCK
    from vsdd.flags import tree_checks as TC

    hub, _cycle = release_hub(tmp_path)
    del _cycle
    scope = type("S", (), {})()
    scope.root = hub
    scope.tree = hub
    scope.config = _flags_config(hub)
    scope.gate = "sweep"
    scope.head = ""
    scope.base = ""
    scope.repo = "api"
    blank = type("F", (), {"problems": [], "items": []})()
    monkeypatch.setattr(SCK, "reads", lambda *a, **k: blank)
    monkeypatch.setattr(SCK, "bypasses", lambda *a, **k: blank)
    monkeypatch.setattr(SCK, "records", lambda root: {
        "F:stranger-1": {"repo": "", "story": ""}})
    with pytest.raises(TC.CheckFault) as excinfo:
        TC._form_used(scope, scope.config, hub, {}, TC._Scans(scope))
    assert "names no member" in str(excinfo.value)
    # and the guard is the bypass scan's: a problem there is F-USED's
    troubled = type("F", (), {"problems": ["the bypass scan failed"], "items": []})()
    monkeypatch.setattr(SCK, "bypasses", lambda *a, **k: troubled)
    with pytest.raises(TC.CheckFault) as excinfo:
        TC._form_used(scope, scope.config, hub, {}, TC._Scans(scope))
    assert "bypass" in str(excinfo.value)


def test_a_finding_of_a_flag_record_names_its_member(tmp_path):
    """WR-hub-deliver-5: the member of a remove-due finding is chosen
    through the flag record its path names — the record whose enabling
    story is a story of ``web`` is web's, whoever else sweeps."""
    from tests.unit.flags_project import write_record
    from vsdd.flags import lifecycle as LC
    from vsdd.state.artifacts import path_for

    hub, _cycle = release_hub(tmp_path)
    # the story of web, whose record the finding's path names
    hit = path_for("S-4.01")
    story_path = hub / hit[1]
    story_path.parent.mkdir(parents=True, exist_ok=True)
    story_path.write_text("\n".join([
        "---", "id: S-4.01", 'title: "A flag story of web"', "status: draft",
        "cycle: c-1", "kind: feature", "repo: web", "priority: P1",
        "criticality: medium", "contracts: []", "---", "", "holds.",
    ]) + "\n", encoding="utf-8")
    rel = write_record(hub, "checkout-v4", story="S-4.01")
    assert LC._finding_of_member(hub, rel, "web") is True
    assert LC._finding_of_member(hub, rel, "api") is False
    # a record whose story names no member: a stranger to both
    other = write_record(hub, "checkout-v5", story="S-7.01")
    assert LC._finding_of_member(hub, other, "web") is False
    assert LC._finding_of_member(hub, other, "api") is False


def _flags_world(hub, tmp_path):
    """Flags on, an approved proposal with human removal, and a live
    temporary flag of ``api`` whose record is committed: the world the
    checkpoint rows read."""
    code_s, out_s, err_s = vsdd(hub, "config", "set", "flags.enabled", "true",
                                tmp=tmp_path)
    assert code_s == 0, (out_s, err_s)
    hub_toml = hub / ".factory" / "factory.toml"
    hub_toml.write_text(
        hub_toml.read_text(encoding="utf-8")
        + '\n[flags.approved]\ndecision = "ADR-007"\nsource = "named"\n'
          'removal = "human"\n', encoding="utf-8")
    from tests.unit.flags_jobs_project import write_record

    # the record inherited: live with no delivered enabling story
    rel = write_record(hub, "checkout-v4", repo="api", origin='"inherited"')
    # the member's definitions: the flag on, on its integration branch
    from tests.unit.hub_run_project import _git
    from vsdd.state.hub import site

    member = site(hub, "api")
    _git(member.git, "checkout", "-qB", member.branch)
    (member.git / "defs").mkdir(exist_ok=True)
    (member.git / "defs" / "flags.toml").write_text(
        'checkout-v4 = "true"\n', encoding="utf-8")
    _git(member.git, "add", "defs/flags.toml")
    _git(member.git, "commit", "-qm", "api: the flag's definition")
    from vsdd.state import worktrees as WT

    WT.set_integration(hub, _rev_parse(member.git), repo="api")
    from vsdd.state.commits import flush

    settled = flush(hub, "planted")
    assert settled["state"] == "committed", settled
    return rel


def _maintain_run(hub, name, rel):
    """A locked maintain run whose ``repository`` is ``name``, its own
    measured sweep holding the flag's remove-due finding."""
    from tests.unit.hub_run_project import SESSION
    from vsdd.gates.gate_sweep import _data_directory
    from vsdd.state import locks
    from vsdd.state.runs import run_open
    from vsdd.state.store import write_record

    record = run_open(hub, workflow="maintain", subject="", session=SESSION,
                      cycle="c-1", repository=name)
    run_id = str(record["id"])
    locks._write_entries(hub, [{
        "scope": "acme-api:develop", "run": run_id, "workflow": "maintain",
        "subject": "", "session": SESSION,
        "taken": "2026-12-04T10:00:00Z", "seen": "2026-12-04T10:00:00Z",
    }])
    finding = {"key": "H:f:1", "title": "the flag is due", "category": "spec",
               "scope": "spec", "owner": "architect", "observed": "due",
               "expected": "not due", "repro": "the record is due",
               "severity": "medium", "spec_ref": "remove-due",
               "location": {"path": rel}}
    _base, directory = _data_directory(hub, run_id)
    write_record(directory / "flags.json", {
        "sweep": "flags", "findings": [finding], "fixable": ["H:f:1"],
        "run": run_id, "sha": "", "truncated": False}, cap=None, schema="sweep-data")
    return run_id


def test_the_checkpoint_serves_the_runs_member(tmp_path, monkeypatch):
    """WR-hub-deliver-6: the real checkpoint rows of a run opened with
    ``repository=web`` and of one of ``api``, where ``api`` holds the live
    temporary flag: the deferred item is written in the api run and none in
    the web run, and the removal question opens in the api run alone — the
    run record's member is the rows' own fallback, never the test's."""
    from vsdd.state.surveys import row_flags_life

    hub, _cycle = release_hub(tmp_path)
    rel = _flags_world(hub, tmp_path)
    def rows_for(name):
        """The real checkpoint rows over a real run of that member."""
        run_id = _maintain_run(hub, name, rel)
        seen = {}

        class _Ctx:
            pass

        ctx = _Ctx()
        ctx.root = hub
        ctx.run_id = run_id
        ctx.cycle = "c-1"
        ctx.errors = []
        ctx.opened = []
        # the removal row asks in a maintain frame alone (flags-lifecycle, landed)
        ctx.frame = type("Frame", (), {"workflow": "maintain"})()
        for row in row_flags_life.ROWS:
            if row.name == "flag_items":
                row.fn(ctx)
            if row.name == "flag_removals":
                row.fn(ctx)
        seen["errors"] = ctx.errors
        seen["opened"] = sorted(one.get("id", "") for one in ctx.opened)
        seen["item"] = (hub / ".factory" / "deferred" / "flag-checkout-v4.md").exists()
        return seen

    web = rows_for("web")
    assert web["errors"] == [], web
    assert web["item"] is False, web  # the api flag is not web's item
    assert web["opened"] == [], web
    api = rows_for("api")
    assert api["errors"] == [], api
    assert api["item"] is True, api  # the item of api's own flag, deferred
    assert api["opened"] and "merge.flag-checkout-v4" in api["opened"][0], api


def test_a_record_of_another_member_is_not_measured(tmp_path, monkeypatch):
    """WR-hub-deliver-12, WR-hub-deliver-17: a flag record of ``web``
    measured under ``repo=api`` is out of F-USED's findings and F-REMOVE's
    rows; a record of no member is one line, never a silent drop."""
    from tests.unit.flags_jobs_project import write_record as jobs_record
    from vsdd.flags import story_checks as SCK
    from vsdd.flags import tree_checks as TC

    hub, _cycle = release_hub(tmp_path)
    jobs_record(hub, "checkout-v4", repo="web")
    blank = type("F", (), {"problems": [], "items": []})()
    monkeypatch.setattr(SCK, "reads", lambda *a, **k: blank)
    monkeypatch.setattr(SCK, "bypasses", lambda *a, **k: blank)

    def records(root):
        return {"F:web-flag": {"repo": "web", "story": "", "status": "active",
                               "type": "boolean", "lifetime": "temporary"}}

    monkeypatch.setattr(SCK, "records", records)
    scope = type("S", (), {})()
    scope.root = hub
    scope.tree = hub
    scope.config = _flags_config(hub)
    scope.gate = "sweep"
    scope.head = ""
    scope.base = ""
    scope.repo = "api"
    got = TC._form_used(scope, scope.config, hub, {}, TC._Scans(scope))
    assert got == [], got  # web's record is not measured under api
    # and the record of no member is one line (F-USED)
    monkeypatch.setattr(SCK, "records", lambda root: {
        "F:stranger-1": {"repo": "", "story": ""}})
    with pytest.raises(TC.CheckFault) as excinfo:
        TC._form_used(scope, scope.config, hub, {}, TC._Scans(scope))
    assert "names no member" in str(excinfo.value)
    # F-REMOVE: the member's rows exclude the stranger, and name the record
    # of no member
    from vsdd.flags import story_checks as SCK2

    monkeypatch.setattr(SCK2, "records", records)
    rows = TC.removal(hub, scope.config, hub, repo="api")
    assert rows == [], rows
    monkeypatch.setattr(SCK2, "records", lambda root: {
        "F:stranger-1": {"repo": "", "story": "", "status": "active"}})
    with pytest.raises(SCK.FlagsUnmeasured) as excinfo:
        TC.removal(hub, scope.config, hub, repo="api")
    assert "names no member" in str(excinfo.value)


def test_head_tie_holds_the_five_strings(tmp_path):
    """f::head_tie (P1): the one hub head over every member — the members
    with a story in the cycle and those without alike. The string of
    ``SH.head_of(SH.hub_heads(...))``, of ``SH.head(sites)``, of
    ``GI.head`` and of the joined release answer are one. The survey's own
    head and the digest the verify close writes arrive with hub-state's
    round (OWED AT THE MEETING: f::head_tie's survey and verify surfaces)."""
    from vsdd.gates import gate_integration as GI
    from vsdd.gates import hubgate as GH
    from vsdd.state import hub as SH

    hub = make(tmp_path)  # no story of the cycle holds a delivery here
    sites = [SH.site(hub, "api"), SH.site(hub, "web")]
    one = SH.head_of(SH.hub_heads(hub))
    assert SH.head(sites) == one
    assert GI.head(hub, _flags_config(hub)) == one
    results = [
        {"repo": "api", "ok": True, "gate": "release", "base": _rev_parse(sites[0].git),
         "sha": _head_of_member(sites[0]), "metrics": {"required": [], "needs": {}},
         "findings": []},
        {"repo": "web", "ok": True, "gate": "release", "base": _rev_parse(sites[1].git),
         "sha": _head_of_member(sites[1]), "metrics": {"required": [], "needs": {}},
         "findings": []},
    ]
    answer = GH.joined_release(sites, results, one)
    assert answer["sha"] == one
    # the heads map counts every member: a hub where web holds no story in
    # the cycle still ties the head over both (the break drops the storyless)
    assert set(SH.hub_heads(hub)) == {"api", "web"}
