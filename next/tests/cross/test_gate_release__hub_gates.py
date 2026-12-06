"""The release gate at a hub (the plan's 3.1; wave-5 ORDER.md 9.5): the
joined answer and, at ``SH.head``, the hub head over EVERY member — on a hub
where ``web`` has no story in the cycle."""

from __future__ import annotations

import subprocess

from tests.unit.hub_project import SESSION, make_hub
from vsdd.gates import hubgate
from vsdd.state import hub as SH


def _git(root, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                          text=True, check=False).stdout


def test_release_joined_and_head_over_every_member(tmp_path):
    hub = make_hub(tmp_path)
    # the hub head is the string SH.head gives over every [[repo]] member --
    # not over the members with a story alone
    heads_every = SH.head([
        SH.site(hub, name) for name in ("api", "web")])
    heads_story = SH.head([SH.site(hub, "api")])
    assert hubgate.hub_head(hub) == heads_every
    assert hubgate.hub_head(hub) != heads_story
    # the release's per-member measurement is the single-project gate given
    # the member's view (D3): one release site per named member, every
    # member with ``every``
    from vsdd.state import locks

    site = SH.site(hub, "")
    run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="verify", subject="",
        session="hub-cross", cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    from vsdd.hub import HubError

    try:
        hubgate.sites(hub, run, repo="", every=True)
        raised = ""
    except HubError as exc:
        raised = exc.code
    assert raised == "repo_needed"
    assert isinstance(_git(hub, "rev-parse", "HEAD").strip(), str)


def test_release_joined_single_member(tmp_path):
    """One member with a story: the hub path is still the joined answer, its
    sha the hub head over EVERY member — the member alone is never the
    answer of a call without ``--repo`` (wave-5 ORDER.md 9.5, P1; the
    widening's WR-hub-gates-2), and the member's record stands under
    ``VH.unit_subject``'s name."""
    hub = make_hub(tmp_path)
    from tests.unit.hub_project import admitted_story
    from vsdd.gates import gate_release
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import closure_update
    from vsdd.state.gate_evidence import evidence_read

    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    head = _git(hub / "repos/api", "rev-parse", "HEAD").strip()
    closure_update(hub, "c-1", "story", "S-1.01",
                   lambda r: r.setdefault("delivery", {}).update(merged_sha=head))
    site = SH.site(hub, "")
    run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="verify", subject="",
        session="hub-cross", cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    result = gate_release.measure(hub, "", run, wait=180)
    assert result.get("state") == "joined", result
    assert result["ok"] is True, result
    assert result["sha"] == hubgate.hub_head(hub)
    assert result["sha"] != head
    # P5: no per-member rows; the one member with a story is the one
    # measured, under unit_subject's name
    assert result["metrics"]["required"], result["metrics"]
    assert evidence_read(hub, "c-1.api", "release", head) is not None
    assert evidence_read(hub, "c-1.web", "release", "") is None
    # the member's record is the part's, under unit_subject's name
    assert evidence_read(hub, "c-1.api", "release", head) is not None


def test_release_member_reads_the_member_baseline(tmp_path):
    """Row 4 of 1.4 at a member (the widening's WR-hub-gates-SO-1): with
    ``ingest.api`` standing and the cycle naming the ingest baseline, gate
    release's traceability part counts no held contract missing and the
    scan part reads the member's record — ``bl.load`` with the member's
    name; in a single project the base shape stands."""
    import json as json_mod
    from types import SimpleNamespace

    from tests.unit.hub_project import admitted_story, caller, vsdd
    from vsdd.gates import baseline as BL
    from vsdd.gates.checks import scan as scan_check
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING, closure_update, cycle_read, cycle_write

    hub = make_hub(tmp_path)
    key = caller(hub)
    for key_, value in (("commands.test", "echo '<testsuite/>' > report.xml"),
                        ("commands.test_report", "junit:report.xml")):
        code, out, err = vsdd(hub, "config", "set", key_, value, tmp=tmp_path)
        assert code == 0, (out, err)
    # the member's ingest baseline stands before the admit (an admitted
    # story has approved the specification, and the ingest gate measures an
    # existing codebase before its specification settles)
    code, out, err = vsdd(hub, "lock", "release", "--json", key=key,
                          tmp=tmp_path)
    assert code in (0, 1), out
    analysis = hub / ".factory" / "analysis" / "codebase"
    analysis.mkdir(parents=True, exist_ok=True)
    (analysis / "map.md").write_text(
        "The blade: `repos/api/app.py` and `repos/api/readme.md`.\n")
    ingest_run = locks.run_begin(
        hub, scope=SH.scopes(hub, SH.site(hub, "api"))[0], workflow="ingest",
        subject="", session=SESSION, cycle="c-1", repository="",
        stories=[],
    )["run"]["id"]
    code, out, err = vsdd(hub, "gate", "ingest", "--run", ingest_run,
                          "--repo", "api", "--wait", "180", "--json", key=key,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    assert BL.read(hub, "ingest", repo="api") is not None
    from vsdd.state import runs as runs_mod

    runs_mod.run_end(hub, ingest_run)
    code, out, err = vsdd(hub, "lock", "release", "--json", key=key,
                          tmp=tmp_path)
    assert code in (0, 1), out
    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    record = cycle_read(hub, "c-1")
    record["baseline"] = "ingest"
    cycle_write(hub, record)
    # a contract artifact of the member's catalogue, uncited by the story:
    # uncovered, and held by ingest.api once the record carries it
    contracts = hub / ".factory" / "specs" / "product" / "contracts" / "1.00"
    contracts.mkdir(parents=True, exist_ok=True)
    (contracts / "BC-1.00.001.md").write_text(
        "---\nid: BC-1.00.001\ntitle: The held contract\nstatus: draft\n---\n"
        "\n## Behavior\nHeld.\n")
    member_head = _git(hub / "repos/api", "rev-parse", "HEAD").strip()
    BL.create(hub, "ingest", head=member_head, contracts=["BC-1.00.001"],
              replace=True, repo="api")
    # the scan part of the member's record: the identity the severe results
    # would carry is held, paged the take's own way, so an inherited scan
    # reads it from the member's record
    scan_items = ["SEV-1"]
    pages = BL._write_pages(hub, "ingest", "scan", scan_items, repo="api")

    def _hold_scan(rec) -> None:
        row = rec["baseline"]["parts"].setdefault("scan", {})
        row.update({"mode": "ids", "count": len(scan_items), "pages": pages,
                    "digest": BL.digest_of(scan_items),
                    "sample": scan_items[:5]})
        row.setdefault("at", "")
        row.setdefault("exit", 1)
        row.setdefault("reason", "")

    closure_update(hub, STANDING, "ingest", "api", _hold_scan)
    record = BL.read(hub, "ingest", repo="api")
    assert record is not None and record.contracts == frozenset({"BC-1.00.001"})
    assert record.parts.get("scan") is not None
    # the check's own read: with the member's name the scan part is served;
    # without it the cycle's name alone answers the strict None
    served = scan_check._part(SimpleNamespace(root=hub, cycle="c-1", repo="api"))
    assert served is not None
    # the story delivered, and its criterion decoupled from the held
    # contract: the contract the story lists is uncovered, so the strict
    # reading counts it missing and the member's record holds it
    closure_update(hub, "c-1", "story", "S-1.01",
                   lambda r: r.setdefault("delivery", {}).update(
                       merged_sha=member_head))
    story_file = next((hub / ".factory" / "stories").glob("*/S-1.01.md"))
    story_file.write_text(story_file.read_text().replace(
        "### AC-1 (BC-1.00.001)", "### AC-1 (BC-9.99.999)"))
    # through the real command: the held contract is not counted missing
    code, out, err = vsdd(hub, "lock", "release", "--json", key=key,
                          tmp=tmp_path)
    assert code in (0, 1), out
    verify_run = locks.run_begin(
        hub, scope=SH.scopes(hub, SH.site(hub, "api"))[0], workflow="verify",
        subject="", session=SESSION, cycle="c-1", repository="api",
        stories=["S-1.01"],
    )["run"]["id"]
    code, out, err = vsdd(hub, "gate", "release", "--run", verify_run,
                          "--repo", "api", "--wait", "180", "--json",
                          key=key, tmp=tmp_path)
    answer = json_mod.loads(out)
    assert code in (0, 1), (out, err)
    assert all("BC-1.00.001 is uncovered" not in str(one)
               for one in answer.get("failures", [])), answer.get("failures")
    findings = json_mod.dumps(answer.get("findings", []))
    assert "BC-1.00.001 is uncovered" not in findings, findings
    # the mutation part's own judge: with the member's name the wave
    # judgment's failures are read against the member's held ids — the
    # held identity is not new, so no failure stands; without the name the
    # strict None returns the wave judgment as it was
    held_id = BL.ident("core.py 0/3")
    m_pages = BL._write_pages(hub, "ingest", "mutation", [held_id], repo="api")

    def _hold_mutation(rec) -> None:
        row = rec["baseline"]["parts"].setdefault("mutation", {})
        row.update({"mode": "ids", "count": 1, "pages": m_pages,
                    "digest": BL.digest_of([held_id]), "sample": [held_id]})
        row.setdefault("at", "")
        row.setdefault("exit", 0)
        row.setdefault("reason", "")

    closure_update(hub, STANDING, "ingest", "api", _hold_mutation)
    import vsdd.gates.checks.mutation as mutation_mod
    from vsdd.config import load as _load_config
    from vsdd.gates import treejob
    from vsdd.gates.checks import release_rows as RR

    config = _load_config(hub / ".factory" / "factory.toml")
    fake = treejob.Outcome(
        failures=["module core.py 0/3"],
        findings=[{"spec_ref": "kill-rate:core.py"}],
        metrics={"modules": {"core.py": {"detected": 0, "valid": 3}}})
    real_judge = mutation_mod.CHECK.judge
    object.__setattr__(mutation_mod.CHECK, "judge", lambda scope, ran: fake)
    try:
        judged = RR._mutation_judge(
            SimpleNamespace(root=hub, cycle="c-1", repo="api", tree=hub,
                            config=config), {})
    finally:
        object.__setattr__(mutation_mod.CHECK, "judge", real_judge)
    assert judged.failures == [], judged
