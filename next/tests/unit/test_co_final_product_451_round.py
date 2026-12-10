"""The round co-final-product-451: ORCH-2252's cure, red first by the kept
release world's measure, its narrowing cells beside it; and, in the second
pass, ORCH-2251's cure at the place its measure named.

ORCH-2252 (the first pass): the release run of the clone that holds the
cycle's claim may write the standing baseline records its own parts name,
and nothing else under ``cycles/_standing``; the twenty kept guard cells of
the co-final-product-417 report were played on this base before the change
(14 refused claim_not_held, 3 passed, 2 holder checks true) and again at
the round's return.

ORCH-2251 (the second pass): the first pass's measure through the real
launcher read (b) — the story closure record stands untracked in the mount
before the loss and the checkpoint's whole flush commits and pushes it —
so no refusal of the guard can keep the unit off the remote. The cure
stands in the flush's own selection
(``vsdd/state/commits.py::`` ``_lost_claim_paths``): a whole flush leaves
out a never-committed record under the covers of a claim this clone's own
sync reported lost while no claim of the scope stands now, and the way
back ``status`` names (``vsdd claim take``) publishes it. The s09 world
below plays it through the real launcher.
"""

from __future__ import annotations

import json
import os
import shutil
from functools import partial
from pathlib import Path

from tests.team import walk as W
from tests.team.harness import make_team
from tests.unit import release_cmd_project as RC
from tests.unit import story_ready

__all__: list[str] = []


def _gate_env(clone, tmp_path: Path) -> dict:
    """The kept probe's ``_gate_env``: this machine's uv first on the
    clone's closed PATH (the gate's sample ``commands.test`` runs it and the
    closed PATH leaves it out), beside the caller marker. ORCH-1028's form:
    uv alone linked into the test's own bin folder, never uv's own folder."""
    bin_dir = Path(tmp_path) / "uvbin"
    bin_dir.mkdir(exist_ok=True)
    uv = shutil.which("uv")
    if uv is not None and not (bin_dir / "uv").exists():
        os.symlink(Path(uv).resolve(), bin_dir / "uv")
    extra = {"PATH": os.pathsep.join([str(bin_dir), clone.env()["PATH"]])}
    from tests.unit.caller_markers import write

    key = write(clone.root, session_id=f"team-{clone.name}-release")
    extra.update({"VSDD_CALLER": key})
    return extra


def _release_setup(tmp_path: Path):
    """The kept world of the widen-proof-team-2-r4 release probe
    (``test_zz_probe2_r4_report.py``'s setup), built from this tree's own
    helpers: the release's own files committed and pushed, the release
    approved at the target's head, and the run opened by the product's own
    release survey on clone-a — the run whose record carries the cycle, and
    whose clone's claim of the cycle the remote holds (WR-proof-team-2-2(3)).
    Answers ``(team, run, hold)``."""
    team = make_team(Path(tmp_path) / "team",
                     project=partial(W.two_stories, root_name="project"),
                     team=True, root_name="project")
    try:
        W.synced(team.a)
        W.synced(team.b)
        RC.write_release_files(team.a.root)
        # the release's own files are on the branch the approval reads: the
        # digest the approval settles is the head that carries them
        team.a.git("add", "-A")
        if team.a.git("status", "--porcelain").strip():
            team.a.git("commit", "-qm", "release 1.0.0: the release's own files")
        pushed = team.a.run(["git", "push", "shared", "main"],
                            who="person", timeout=300)
        assert pushed.code == 0, pushed.err or pushed.out
        RC.config_release(team.a.root)
        digest = RC.approve(team.a.root)
        assert digest, digest
        # the product's own opening: the release survey opens the run on
        # clone-a, whose store holds the cycle claim
        started = W.survey(team.a, "release")
        run = str((started.data or {}).get("run_id") or "")
        assert run, started.data
        assert W.synced(team.a).get("state") == "synced"
        decided = W.tracked(team.a, f"cycles/{RC.CYCLE}/decisions/release.json")
        assert decided and decided.get("choice") == "approve", decided
        # the integration branch is protected from here on (PT 39)
        hold = team.remote.decline("refs/heads/main",
                                   message="451: the integration branch is protected")
        return team, run, hold
    except BaseException:
        team.close()
        raise


def test_the_teams_release_writes_its_standing_baseline(tmp_path: Path):
    """The team's own release passes its baseline part with the cycle claim
    held (ORCH-2252): no ``the baseline record was refused`` line, and the
    standing baseline summary and its first contracts page stand in the
    mount. Red on the base (the kept probe's measured answer, played on this
    base on 2026-12-10: exit 1, ``part baseline: the baseline record was
    refused: claim_not_held: cycles/_standing/units/
    baseline-page.release-contracts-001.json belongs to cycle, held by no
    clone``), green by the guard's pass alone."""
    team, run, hold = _release_setup(tmp_path)
    try:
        done = team.a.vsdd("release", "--run", run, "--wait", "240", "--json",
                           who="none", timeout=900,
                           extra=_gate_env(team.a, tmp_path))
        answer = done.data if isinstance(done.data, dict) else {}
        error = f"{answer.get('error', '')} {done.err or ''}"
        assert "the baseline record was refused" not in error, error[:600]
        standing = (Path(team.a.root) / ".factory" / "cycles" / "_standing"
                    / "units")
        assert (standing / "release.json").is_file(), error[:600]
        assert (standing / "baseline-page.release-contracts-001.json").is_file(), (
            error[:600])
        # The release's job worker is this test's to end (ORCH-2328): the
        # product's own command that the status names for jobs_running is
        # typed for the world — no signal of the test's own, and none to a
        # process id read from a record — and the closing read holds that
        # no live record of this world is left unnamed. Measured on
        # 2026-12-10: ``vsdd env stop`` ends the records of kind ``product``
        # (gates/jobs.py::stop_products walks kind ``product`` only) and
        # answers without ending the release's kind-``job`` record, whose
        # own life is the job layer's (its limit is limits.gate_minutes) —
        # so the test reads the store and holds that any record still
        # running is the release's own detached worker, named here, and
        # never a process of the harness or another world. Ending that
        # worker by a product command needs a line in gates/jobs.py or
        # gates/env.py, files off this round's lines (named in the round's
        # return, ORCH-2328's rider).
        seen_jobs = team.a.vsdd("status", "--json", who="person", timeout=300)
        assert seen_jobs.code == 0, seen_jobs.err or seen_jobs.out
        assert "jobs_running" in json.dumps(seen_jobs.data or {}), (
            json.dumps(seen_jobs.data or {})[:600])
        ended = team.a.vsdd("env", "stop", who="none", timeout=300,
                            extra=_gate_env(team.a, tmp_path))
        assert ended.code in (0, 1), ended.err or ended.out
        from vsdd.gates.jobs import list_jobs

        left = [j for j in list_jobs(team.a.root)
                if str(j.get("state", "")) == "running"]
        assert all(
            str(j.get("kind", "")) == "job"
            and str(j.get("session_id", "")) == "team-a-release"
            and "vsdd.gates.release:work" in str(j.get("work", ""))
            for j in left
        ), [(j.get("kind"), j.get("session_id")) for j in left]
    finally:
        try:
            hold.release()
        except Exception:  # noqa: BLE001 - the hold's own answer is not ours
            pass
        team.close()


def test_the_release_baseline_pass_is_narrow(tmp_path: Path):
    """The standing baseline pass's bounds, as the co-final-product-417
    report's kept cells read them: it passes only the standing baseline
    records the bound release run's own parts name, only while this clone
    holds the cycle's claim — a release run without the claim, another
    workflow's run and a path no part names stay refused with case 2's own
    sentence."""
    from vsdd.state import claims
    from vsdd.state.commits import flush
    from vsdd.state.cycles import cycle_close, cycle_read
    from vsdd.state.runs import run_open
    from vsdd.state.store import StoreRefused, write_record

    def _project(directory):
        return story_ready.make_project(directory, cycle="product-0")

    made = make_team(Path(tmp_path) / "team", project=_project, team=True)
    assert cycle_read(made.a.root, "product-0") is not None
    cycle_close(made.a.root, "product-0", version="1.2.0")
    flushed = flush(made.a.root, "plant: the closed release cycle")
    assert flushed.get("ok"), flushed
    W.synced(made.a)
    W.synced(made.b)
    cells: dict = {}
    try:
        b = made.b.root
        cyc = Path(b) / ".factory" / "cycles"

        def bind_release(tag: str) -> str:
            run = run_open(b, workflow="release", cycle="product-0",
                           session=f"451-{tag}", subject="")
            claims.bind(b, str(run.get("id", "")))
            return str(run.get("id", ""))

        def plant(run_id: str, holder_override: str = "") -> None:
            record = claims.build_record(b, scope="cycle", cycle="product-0",
                                         run=run_id, workflow="release",
                                         subject="")
            if holder_override:
                record["holder"]["clone"] = holder_override
            path = cyc / "product-0" / "claims" / "cycle.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            write_record(path, record, cap=2000, schema="work-claim")

        def summary(name: str = "release") -> None:
            record = {"schema": 1, "workflow": name, "subject": "",
                      "cycle": "_standing", "state": "open", "stages": {}}
            write_record(cyc / "_standing" / "units" / f"{name}.json", record,
                         cap=4000, schema="closure-record")

        def page_of(subject: str) -> None:
            record = {"schema": 1, "workflow": "baseline-page",
                      "subject": subject, "cycle": "_standing",
                      "state": "baseline-page", "stages": {}}
            write_record(cyc / "_standing" / "units"
                         / f"baseline-page.{subject}.json",
                         record, cap=4000, schema="closure-record")

        def page() -> None:
            page_of("release-contracts-001")

        def cycle_unit(cycle: str, name: str) -> None:
            record = {"schema": 1, "workflow": name, "subject": "",
                      "cycle": cycle, "state": "open", "stages": {}}
            write_record(cyc / cycle / "units" / f"{name}.json", record,
                         cap=4000, schema="closure-record")

        def stranger() -> None:
            record = {"schema": 1, "workflow": "open", "subject": "",
                      "cycle": "_standing", "state": "open", "stages": {}}
            write_record(cyc / "_standing" / "units" / "open.json", record,
                         cap=4000, schema="closure-record")

        def cell(write) -> str:
            try:
                write()
            except StoreRefused as exc:
                return f"refused:{exc.code}"
            return "passed"

        plant(bind_release("a"))
        cells["release run, cycle claim held: the summary"] = cell(summary)
        cells["release run, cycle claim held: the page"] = cell(page)
        # another baseline's pages: the pass names the bound workflow's own
        # records — a page of the ingest or the import baseline is a write
        # under cycles/_standing the release's own parts do not name
        cells["release run, cycle claim held: another baseline's ingest page"] = cell(
            lambda: page_of("ingest-contracts-001"))
        cells["release run, cycle claim held: another baseline's import page"] = cell(
            lambda: page_of("import-tests-001"))
        # the page number the writer spells past the three-digit padding,
        # and one it would never spell
        cells["release run, cycle claim held: page 1000"] = cell(
            lambda: page_of("release-tests-1000"))
        cells["release run, cycle claim held: a page number under three digits"] = cell(
            lambda: page_of("release-tests-01"))
        # a unit record under a cycle whose claim no clone holds: outside
        # the standing folder the pass reaches nothing
        cells["release run, cycle claim held: the release record of a cycle without a claim"] = cell(
            lambda: cycle_unit("feature-9", "release"))
        # a release run of a clone that holds no cycle claim
        (cyc / "product-0" / "claims" / "cycle.json").unlink()
        bind_release("b")
        cells["release run, cycle claim gone: the summary"] = cell(summary)
        # another workflow's run, the cycle's claim held by this clone: the
        # workflow's own gate keeps the cure to the release run — the
        # feature run may write neither the release summary ...
        feature = run_open(b, workflow="feature", cycle="product-0",
                           session="451-feature", subject="S-1")
        claims.bind(b, str(feature.get("id", "")))
        plant(str(feature.get("id", "")))
        cells["feature run, cycle claim held: the release summary"] = cell(summary)
        # ... nor a standing summary of its own workflow's name
        cells["feature run, cycle claim held: the feature summary"] = cell(
            lambda: summary("feature"))
        # the claim held by ANOTHER clone: the holder's own gate
        (cyc / "product-0" / "claims" / "cycle.json").unlink()
        bind_release("c")
        plant(bind_release("c"), holder_override="clone-other")
        cells["release run, another clone's claim: the summary"] = cell(summary)
        # and a path the release's own parts do not name
        cells["release run, cycle claim held: a path no part names"] = cell(stranger)
    finally:
        made.close()
    assert cells == {
        "release run, cycle claim held: the summary": "passed",
        "release run, cycle claim held: the page": "passed",
        "release run, cycle claim held: another baseline's ingest page":
            "refused:claim_not_held",
        "release run, cycle claim held: another baseline's import page":
            "refused:claim_not_held",
        "release run, cycle claim held: page 1000": "passed",
        "release run, cycle claim held: a page number under three digits":
            "refused:claim_not_held",
        "release run, cycle claim held: the release record of a cycle without a claim":
            "refused:claim_not_held",
        "release run, cycle claim gone: the summary": "refused:claim_not_held",
        "feature run, cycle claim held: the release summary": "refused:claim_not_held",
        "feature run, cycle claim held: the feature summary": "refused:claim_not_held",
        "release run, another clone's claim: the summary": "refused:claim_not_held",
        "release run, cycle claim held: a path no part names": "refused:claim_not_held",
    }, cells


def test_a_lost_claim_leaves_the_units_record_off_the_remote(tmp_path: Path):
    """ORCH-2251, the s09 world through the real launcher (each command the
    product's own ``vsdd`` in the clone, the kept measure of
    widen-proof-team-2-r4): A's story survey writes the story's closure
    record and it stands untracked in A's mount after A's first sync; C
    removes A's claim by a hand commit of its own; A's sync reports the
    loss; then the checkpoint of A's run answers as TC-2 says (exit 0,
    ``partial``, ``ok`` true, the sync ``synced``) and the remote's state
    branch is unchanged for the unit's record — the whole flush leaves the
    never-committed record out of its commit
    (:func:`vsdd.state.commits._lost_claim_paths`), ``vsdd status`` names
    ``claim_lost`` with its way back, and the record stays in the mount for
    it. Red without the exclusion: the checkpoint's whole flush commits the
    record and the push publishes it (the kept measure, replayed on this
    base 2026-12-10: exit 0, partial, pushed 1, the remote's
    ``factory-artifacts`` gaining ``cycles/c-1/units/story.S-1.01.json |
    16 ++++++++++++++++++``)."""
    team = make_team(Path(tmp_path) / "team",
                     project=partial(W.two_stories, root_name="project"),
                     team=True, root_name="project")
    try:
        W.synced(team.a)
        W.synced(team.b)
        started = W.survey(team.a, "story", subject="S-1.01")
        run = str((started.data or {}).get("run_id") or "")
        assert run, started.data
        first = W.synced(team.a)
        assert first.get("state") == "synced", first
        written = sorted(
            (Path(team.a.root) / ".factory" / "cycles").glob(
                "*/units/story.S-1.01.json"))
        assert written, "the story survey left no closure record in the mount"
        unit = written[0].relative_to(
            Path(team.a.root) / ".factory").as_posix()
        claim = unit.replace("/units/", "/claims/")
        porcelain = team.a.run(
            ["git", "-C", ".factory", "status", "--porcelain", "--", unit],
            who="none", timeout=120)
        assert f"?? {unit}" in porcelain.out, porcelain.out
        assert W.tracked(team.bare, unit) is None
        # C removes A's claim by a hand commit of its own (the outsider's
        # plain git, s10's door: fetch, check the state branch's head out,
        # edit, commit, push)
        team.c.git("fetch", "origin")
        team.c.git("checkout", "-q", "-B", W.F, f"origin/{W.F}")
        head = team.c.commit(W.F, {claim: None}, "hand: the claim removed")
        pushed = team.c.push(W.F, head)
        assert pushed.code == 0, pushed.err or pushed.out
        answer = W.synced(team.a)
        body = json.dumps(answer)
        assert "lost" in body and "story.S-1.01" in body, body[:600]
        seen = team.a.vsdd("status", "--json", who="person", timeout=300)
        assert seen.code == 0, seen.err or seen.out
        assert "claim_lost" in json.dumps(seen.data or {}), (
            json.dumps(seen.data or {})[:600])
        # the checkpoint of A's run, with the shipped caller's marker (a
        # command that works the product carries a verdict on which script
        # it belongs to): TC-2's answer, the remote unmoved for the unit
        from tests.unit.caller_markers import write as _marker_write

        key = _marker_write(team.a.root, session_id="team-a-451-checkpoint")
        ended = team.a.vsdd("checkpoint", "story", "--run", run, "--json",
                            who="none", timeout=900,
                            extra={"VSDD_CALLER": key})
        data = ended.data if isinstance(ended.data, dict) else {}
        assert ended.code == 0, (ended.code, ended.err or ended.out)
        assert data.get("status") == "partial", data
        assert data.get("ok") is True, data
        assert "synced" in json.dumps(data.get("sync") or {}), data
        assert W.tracked(team.bare, unit) is None, W.tracked(team.bare, unit)
        # the record stays in the mount, for the way back status names
        assert written[0].is_file()
        # --- the way back, as the report's play has it (the second pass):
        # the status, the status repair, the claim take typed as the
        # claim_lost line names it, the survey again, its closing
        # checkpoint, one sync more.
        seen_after = team.a.vsdd("status", "--json", who="person", timeout=300)
        assert seen_after.code == 0, seen_after.err or seen_after.out
        names = json.dumps(seen_after.data or {})
        assert "claim_lost" in names, names[:600]
        assert "uncommitted_state" in names, names[:600]
        fixed = team.a.vsdd("status", "--fix", "--json", who="person", timeout=300)
        assert fixed.code == 0, fixed.err or fixed.out
        assert written[0].is_file(), "the status repair removed the record"
        taken = team.a.vsdd("claim", "take", "story.S-1.01", who="person",
                            timeout=600)
        body = f"{taken.out}\n{taken.err}\n{json.dumps(taken.data or {})}"
        assert taken.code == 1, body[:600]
        assert "state: free" in body or "free" in str((taken.data or {}).get("state", "")), (
            body[:600])
        assert "start the workflow" in body, body[:600]
        # the survey again: the workflow started again takes the claim
        restarted = W.survey(team.a, "story", subject="S-1.01")
        run2 = str((restarted.data or {}).get("run_id") or "")
        assert run2, restarted.data
        assert W.synced(team.a).get("state") == "synced"
        # the claim names this clone again, in the mount and on the remote
        claim_at = Path(team.a.root) / ".factory" / claim
        assert claim_at.is_file(), "the survey again left no claim in the mount"
        assert W.tracked(team.bare, claim) is not None
        # its closing checkpoint publishes the record WITH the claim's
        # removal: one push, the record and the removal in one commit
        key2 = _marker_write(team.a.root, session_id="team-a-451-checkpoint-2")
        ended2 = team.a.vsdd("checkpoint", "story", "--run", run2, "--json",
                             who="none", timeout=900, extra={"VSDD_CALLER": key2})
        data2 = ended2.data if isinstance(ended2.data, dict) else {}
        assert ended2.code == 0, (ended2.code, ended2.err or ended2.out)
        assert data2.get("status") == "partial", data2
        assert data2.get("ok") is True, data2
        sync2 = data2.get("sync") or {}
        assert sync2.get("pushed") == 1, data2
        assert W.tracked(team.bare, unit) is not None, json.dumps(data2)[:600]
        history = team.a.run(
            ["git", "-C", ".factory", "log", "--stat", "--format=%s", "-1"],
            who="none", timeout=120)
        log = f"{history.out}\n{history.err}"
        assert unit in log and claim in log, log[:900]
        # one sync more, and the status names neither line for the unit
        assert W.synced(team.a).get("state") == "synced"
        seen_end = team.a.vsdd("status", "--json", who="person", timeout=300)
        assert seen_end.code == 0, seen_end.err or seen_end.out
        end_names = json.dumps(seen_end.data or {})
        assert "claim_lost" not in end_names, end_names[:600]
        assert "uncommitted_state" not in end_names, end_names[:600]
    finally:
        team.close()


def test_the_clone_own_close_publishes_the_lost_record(tmp_path: Path):
    """The exit at the clone's own close (the ruling (P1)(b), the kept cell
    world in process): a loss remembered for a scope of the open cycle, a
    never-committed record under its covers and no claim standing — a whole
    flush leaves the record out (the control); this clone closes the cycle;
    the close's first flush commits the record (its HEAD is the archive
    commit) and the cycle's entries have left the flush row's lost list.
    Red without the clearing at the close: the close's whole flush leaves
    the record out by the lost-claim selection and the entry stays."""
    from vsdd.state.claims_sync import flush_row, write_flush_row
    from vsdd.state.commits import flush
    from vsdd.state.cycles import cycle_close, cycle_read
    from vsdd.state.store import write_record

    def _project(directory):
        return story_ready.make_project(directory, cycle="product-0")

    made = make_team(Path(tmp_path) / "team", project=_project, team=True)
    try:
        root = made.a.root
        unit = "cycles/product-0/units/story.S-1.json"
        path = Path(root) / ".factory" / unit
        path.parent.mkdir(parents=True, exist_ok=True)
        write_record(path, {"schema": 1, "workflow": "story", "subject": "S-1",
                            "cycle": "product-0", "state": "open", "stages": {}},
                     cap=4000, schema="closure-record")
        entry = {"scope": "story.S-1", "cycle": "product-0", "commit": "",
                 "by": "Hand", "holder": "", "at": ""}
        write_flush_row(root, lambda record: record.update({"lost": [entry]}))
        # the control: a whole flush leaves the never-committed record out
        control = flush(root, "451: the control before the close")
        assert control.get("ok"), control
        assert unit not in [rel for rel in control.get("files", [])], control
        porcelain = made.a.run(["git", "-C", ".factory", "status", "--porcelain",
                                "--", unit], who="none", timeout=120)
        assert f"?? {unit}" in porcelain.out, porcelain.out
        assert any(item.get("cycle") == "product-0"
                   for item in flush_row(root).get("lost", []))
        # this clone closes the cycle: the loss is over, the record publishes
        cycle_close(root, "product-0", version="1.2.0")
        archive = str((cycle_read(root, "product-0") or {}).get("archive_commit", ""))
        assert archive, "the close left no archive commit"
        shown = made.a.run(["git", "-C", ".factory", "show", "--name-only",
                            "--format=", archive], who="none", timeout=120)
        assert unit in f"{shown.out}\n{shown.err}", shown.out[:900]
        left = [item for item in flush_row(root).get("lost", [])
                if item.get("cycle") == "product-0"]
        assert not left, left
    finally:
        made.close()


def test_the_selection_ends_where_a_claim_stands_or_head_holds(tmp_path: Path):
    """The two narrowings of the lost-claim selection, each held by its own
    reading (the ruling (P1)(d)): a claim of the scope that stands in the
    mount ends the exclusion for that whole flush — the record commits;
    and a record the state branch's HEAD already holds publishes its later
    changes behind a loss, as on the base."""
    from vsdd.state import claims
    from vsdd.state.claims_sync import write_flush_row
    from vsdd.state.commits import flush
    from vsdd.state.store import write_record

    def _project(directory):
        return story_ready.make_project(directory, cycle="product-0")

    made = make_team(Path(tmp_path) / "team", project=_project, team=True)
    try:
        root = made.a.root
        unit = "cycles/product-0/units/story.S-1.json"
        claim = "cycles/product-0/claims/story.S-1.json"
        unit_path = Path(root) / ".factory" / unit
        unit_path.parent.mkdir(parents=True, exist_ok=True)
        record = {"schema": 1, "workflow": "story", "subject": "S-1",
                  "cycle": "product-0", "state": "open", "stages": {}}
        write_record(unit_path, record, cap=4000, schema="closure-record")
        claim_path = Path(root) / ".factory" / claim
        claim_path.parent.mkdir(parents=True, exist_ok=True)
        write_record(claim_path, claims.build_record(
            root, scope="story.S-1", cycle="product-0", run="r-451",
            workflow="story", subject="S-1"), cap=2000, schema="work-claim")
        entry = {"scope": "story.S-1", "cycle": "product-0", "commit": "",
                 "by": "Hand", "holder": "", "at": ""}
        write_flush_row(root, lambda row: row.update({"lost": [entry]}))
        # (i) the claim standing in the mount ends the exclusion: the record
        # commits though the loss is remembered
        first = flush(root, "451: the claim stands again")
        assert first.get("ok"), first
        assert unit in [rel for rel in first.get("files", [])], first
        # (ii) the record HEAD already holds publishes its later changes
        # with no claim standing
        claim_path.unlink()
        record["state"] = "green"
        write_record(unit_path, record, cap=4000, schema="closure-record")
        second = flush(root, "451: the later change of a held record")
        assert second.get("ok"), second
        assert unit in [rel for rel in second.get("files", [])], second
    finally:
        made.close()
