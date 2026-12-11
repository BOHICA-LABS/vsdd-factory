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
sync reported lost while no claim of the scope stands now. The s09 world
below plays it through the real launcher.

The cure round co-final-product-468 (its ruling (P4)(b) names this file
the corner cells' home): what is measured of the way back is that
``vsdd claim take`` answers that the scope is free and names the
workflow's start; the workflow started again takes the claim, and its
closing checkpoint publishes the record with the claim's removal. The
corners below stand beside the landed cells whose world they share: the
take's exit clears every scope it carried, the wanted and the optional
(co-final-product-451-C2-1); the close's clearing runs behind the close's
first flush, its first head check and the guard's ask: a refusal at any
of those keeps every entry, a second flush that fails has the entries
written back, and a refusal behind the clearing, at the second head check
or at the cycle record's write (a record over its cap), leaves them
cleared, as the trunk before did at its first flush (ORCH-2418: held by
no test); the archive commit of a close that goes through still holds the
lost run's record (co-final-product-451-r2-C1-1); the forgetting reads the
row first, writes nothing where no entry stands and lets no busy lock's
error escape (co-final-product-451-r2-C1-2).

The levelling mark of that round's cure pass (co-final-product-468-r2-C1-2)
adds, at the end of this file, a cell for each of four conditions the
cure added, and names the two that no test holds.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from functools import partial
from pathlib import Path

from tests.team import walk as W
from tests.team.harness import make_team
from tests.unit import release_cmd_project as RC
from tests.unit import story_ready

__all__: list[str] = []


# ---------------------------------------------------------------------------
# Helpers of the corner cells (the round co-final-product-468's cure pass):
# the kept cell world in process, on the landed builders.
# ---------------------------------------------------------------------------


def _corner_project(directory):
    return story_ready.make_project(directory, cycle="product-0")


def _remember_loss(root: Path, scope: str, cycle: str, subject: str,
                   *, commit: str = "", base: str = "") -> str:
    """One loss remembered in the flush row and one never-committed record
    under its covers — on the path the story's covers reach, as the landed
    cell ``test_the_clone_own_close_publishes_the_lost_record`` has it;
    answers the record's state-relative path."""
    from vsdd.state.store import write_record

    unit = f"cycles/{cycle}/units/story.{subject}.json"
    path = Path(root) / ".factory" / unit
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"schema": 1, "workflow": "story", "subject": subject,
              "cycle": cycle, "state": "open", "stages": {}}
    if base:
        record["delivery"] = {"base": base}
    write_record(path, record, cap=4000, schema="closure-record")
    entry = {"scope": scope, "cycle": cycle, "commit": commit,
             "by": "Hand", "holder": "", "at": ""}
    from vsdd.state.claims_sync import write_flush_row
    write_flush_row(root, lambda record: record.update({"lost": [entry]}))
    return unit


def _entries_of(root: Path, cycle: str) -> list[dict]:
    from vsdd.state.claims_sync import flush_row
    return [dict(item) for item in flush_row(root).get("lost", [])
            if item.get("cycle") == cycle]


def _porcelain(team, unit: str) -> str:
    out = team.run(["git", "-C", ".factory", "status", "--porcelain", "--",
                    unit], who="none", timeout=120)
    return f"{out.out}\n{out.err}".strip()


def _head_tree(team) -> list[str]:
    """The paths HEAD's tree holds — the tree itself, not the files the
    last commit changed."""
    out = team.run(["git", "-C", ".factory", "ls-tree", "-r", "--name-only",
                    "HEAD"], who="none", timeout=120)
    return f"{out.out}\n{out.err}".split()


def _tracked(made, rel: str):
    return W.tracked(made.bare, rel) is not None


def _log(env_name: str, payload: dict) -> None:
    target = os.environ.get(env_name, "")
    if not target:
        return
    path = Path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, default=str, sort_keys=True) + "\n")


def _plant_foreign_cycle_claim(made, root: Path) -> None:
    """The cycle's claim planted for another clone, as
    test_the_release_baseline_pass_is_narrow plants it, and joined to the
    state branch by a hand commit, as the kept s09 world's outsider commits:
    a real take carries claim files behind the flush's back (the temp index
    of _claim_commit), so a planted claim that stands in the mount untracked
    would only poison the close's first flush with a rejection no real world
    meets."""
    from vsdd.state import claims
    from vsdd.state.runs import run_open
    from vsdd.state.store import write_record

    run = run_open(root, workflow="release", cycle="product-0",
                   session="468-q3", subject="")
    run_id = str(run.get("id", ""))
    claims.bind(root, run_id)
    record = claims.build_record(root, scope="cycle", cycle="product-0",
                                 run=run_id, workflow="release", subject="")
    record["holder"]["clone"] = "clone-other"
    path = Path(root) / ".factory" / "cycles" / "product-0" / "claims" / "cycle.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, record, cap=2000, schema="work-claim")
    claim = "cycles/product-0/claims/cycle.json"
    for command in (["git", "-C", ".factory", "add", "-f", claim],
                    ["git", "-C", ".factory", "-c", "user.name=vsdd-factory",
                     "-c", "user.email=vsdd-factory@example.invalid",
                     "commit", "--only", "-m",
                     "hand: the cycle claim planted", "--", claim]):
        ran = made.a.run(command, who="none", timeout=120)
        assert ran.code == 0, (command, ran.err or ran.out)


def _holder_child(py: str, root: Path, ready: Path, seconds: int):
    """The test's own child, bounded by its five-second sleep, holding
    ``.factory/local/flush.lock`` through the store's own lock, ended
    through the handle this function returns."""
    script = (
        "import sys, time\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "from vsdd.state import store\n"
        "with store.locked(sys.argv[2], 'flush.lock'):\n"
        "    open(sys.argv[3], 'w').write('ready')\n"
        "    time.sleep(float(sys.argv[4]))\n"
    )
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.Popen(
        [sys.executable, "-B", "-c", script, py, str(root), str(ready),
         str(seconds)],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    deadline = time.monotonic() + 10.0
    while not ready.exists() and time.monotonic() < deadline:
        time.sleep(0.1)
    return proc


def _stop(proc) -> None:
    """End the test's own child through its handle; no signal by a number."""
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)


def _take_with_the_want(root):
    from vsdd.state import claims
    return claims.take(root, (("story.S-1", "product-0"),), run="r-468-q4",
                       workflow="story", subject="S-1")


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
        # ORCH-2328, the test's half (the ruled way, no signal): the
        # merge-back's wait is set short in this world's own configuration,
        # so the release's detached job worker ends by itself inside the
        # test — its polls end at the deadline, the work answers, and the
        # worker is gone before the closing read below.
        from tests.unit._repo import set_keys as _set_keys

        _set_keys(team.a.root, "delivery", ci_wait_minutes=1)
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
        # The release's job worker ends by this test's own configuration (the
        # short merge-back's wait set above): the closing read holds that no
        # record of this world runs and that no process of its world stands
        # — read from the records and from /bin/ps, never by a signal to a
        # process id read from a record. (The former reading here — ``vsdd
        # env stop`` typed for the world, every record still running
        # asserted to be the release's own worker — went with the product
        # line it played: env stop ends records of kind ``product`` only,
        # and ORCH-2328's measure found the worker alive eleven minutes
        # behind this test.)
        from vsdd.gates.jobs import list_jobs

        deadline = time.monotonic() + 330.0
        running: list = []
        while True:
            running = [j for j in list_jobs(team.a.root)
                       if str(j.get("state", "")) == "running"]
            if not running or time.monotonic() > deadline:
                break
            time.sleep(5.0)
        assert not running, [(j.get("key"), j.get("state")) for j in running]
        left = [j for j in list_jobs(team.a.root) if j.get("kind") == "job"]
        assert any("vsdd.gates.release:work" in str(j.get("work", ""))
                   for j in left), [(j.get("key"), j.get("work")) for j in left]
        for record in left:
            pid = record.get("pid")
            if not pid:
                continue
            ps = subprocess.run(["/bin/ps", "-p", str(pid), "-o", "args="],
                                capture_output=True, text=True, timeout=30)
            assert str(tmp_path) not in (ps.stdout or ""), (pid, ps.stdout)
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
        # ORCH-2393: the record's path is the claim_lost line's now — the
        # uncommitted_state line leaves it there, because the repair it
        # named is the flush and the flush holds that very path back
        # (commits._lost_claim_paths): measured on the base through the real
        # launcher on 2026-12-11, ``vsdd status --fix`` typed as printed
        # answered exit 0 and left the record untracked, both lines standing
        # again. The claim_lost fix for a scope no clone holds names the
        # workflow's start, the way back that works.
        assert "uncommitted_state" not in names, names[:600]
        claimed = [p for p in (seen_after.data or {}).get("problems") or []
                   if p.get("code") == "claim_lost"]
        assert claimed and all(
            "start the workflow" in str(p.get("fix", "")) for p in claimed
        ), names[:600]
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
    the close's second whole flush, behind the clearing, commits the record
    (its HEAD is the archive commit) and the cycle's entries have left the
    flush row's lost list.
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


# ---------------------------------------------------------------------------
# Corner co-final-product-451-C2-1 (the ruling (P1), Way A): the take clears
# every scope it carried, the wanted and the optional. Behind the cure the
# take forgets the loss of each optional pair whose claim names this clone
# in the mount when the clearing reads it again, behind the final read; a
# pair whose claim does not stand there, or names another clone, keeps its
# entry.
# ---------------------------------------------------------------------------
def test_corner_ii_the_take_exit_clears_every_carried_scope(tmp_path):
    """The corner's first half: a loss remembered for a story scope, a take
    carried with that pair among its optionals and no want — the take
    answers held and no entry of the scope stands. Red on the mark
    d8f7bd95: the exit loop walked the wants alone, and this take carried
    none."""
    from vsdd.state import claims

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        unit = _remember_loss(root, "story.S-1", "product-0", "S-1")
        answer = claims.take(root, (), run="r-468-q2", workflow="wave",
                             optional=(("story.S-1", "product-0"),))
        left = _entries_of(root, "product-0")
        _log("CFP468_OUT", {"q-ii take": {
            "state": answer.get("state"), "ok": answer.get("ok"),
            "held": answer.get("held"), "error": answer.get("error"),
            "entries left": left,
            "unit tracked": _tracked(made, unit),
            "claim tracked": _tracked(
                made, "cycles/product-0/claims/story.S-1.json"),
            "porcelain": _porcelain(made.a, unit),
        }})
        # world: the carried take answers held, its claim on the remote
        assert answer.get("state") == "held" and answer.get("ok") is True, (
            "world: the carried take answers held", answer)
        # the cure: the entry of the optional scope the take carried has
        # left the flush row's lost list.
        assert not left, ("the take carried the optional scope and its loss "
                          "still stands in the flush row", left)
    finally:
        made.close()


def test_corner_ii_the_release_of_the_unbegun_scope_publishes_the_record(tmp_path):
    """The corner's second half on the covered path: the closure carries a
    delivery base and no story worktree stands, so the story is not begun
    and this clone's own release of the scope it took again as optional is
    reachable; the whole flush behind the release publishes the claim's
    removal, and the never-committed record with it — HEAD's tree holds the
    record, the status names no uncommitted_state, and the record stands on
    the remote behind the sync. Red on the mark d8f7bd95: the exit loop
    walked the wants alone, the entry stood, and the whole flush behind the
    release committed the claim's removal alone."""
    from vsdd.state import claims
    from vsdd.state.claims_sync import release_run
    from vsdd.state.commits import flush

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        base = made.a.run(["git", "rev-parse", "HEAD"], who="none",
                          timeout=120).out.strip()
        assert len(base) == 40, base
        stood = (Path(root) / ".factory" / "cycles" / "product-0" / "units"
                 / "story.S-9.01.json").exists()
        assert not stood, "world: the builder left no closure of the story"
        unit = _remember_loss(root, "story.S-9.01", "product-0", "S-9.01",
                              base=base)
        answer = claims.take(root, (), run="r-468-q2", workflow="wave",
                             optional=(("story.S-9.01", "product-0"),))
        assert answer.get("state") == "held" and answer.get("ok") is True, (
            "world: the carried take answers held", answer)
        entries_at_take_end = _entries_of(root, "product-0")
        released = release_run(root, "r-468-q2")
        whole = flush(root, "468-q2: the whole flush behind the release")
        tree = _head_tree(made.a)
        seen = made.a.vsdd("status", "--json", who="person", timeout=300)
        names = json.dumps(seen.data or {})
        synced = W.synced(made.a)
        _log("CFP468_OUT", {"q-ii release and flush": {
            "entries at take end": entries_at_take_end,
            "released": released,
            "whole": {k: whole.get(k) for k in ("ok", "state", "files", "error")},
            "HEAD's tree holds the record": unit in tree,
            "porcelain": _porcelain(made.a, unit),
            "status names claim_lost": "claim_lost" in names,
            "status names uncommitted_state": "uncommitted_state" in names,
            "next sync": {k: synced.get(k) for k in ("state", "pushed", "aside")},
            "unit on the remote behind the sync": _tracked(made, unit),
            "claim on the remote behind the sync": _tracked(
                made, "cycles/product-0/claims/story.S-9.01.json"),
        }})
        assert released == ["story.S-9.01@product-0"], (
            "world: the release of the unbegun scope is reachable", released)
        assert unit in tree, ("the whole flush behind the release left the "
                              "never-committed record out", whole)
        assert seen.code == 0 and isinstance(seen.data, dict) and seen.data, (
            "world: vsdd status --json answered", seen.code,
            (seen.err or seen.out)[:600])
        assert "uncommitted_state" not in names, names[:600]
        assert _tracked(made, unit), "the record stays off the remote"
    finally:
        made.close()


# ---------------------------------------------------------------------------
# Corner co-final-product-451-r2-C1-1 (the ruling (P2)): the clearing at the
# close runs behind the close's first flush, its first head check and the
# guard's ask; a refusal at any of those keeps every entry (the two cases
# below), a second flush that fails has the entries written back, and a
# refusal behind the clearing, at the second head check or at the cycle
# record's write (a record over its cap), leaves the entries cleared, as
# the trunk before did at its first flush (ORCH-2418: held by no test).
# The archive commit of a close that goes through still holds the lost
# run's record.
# ---------------------------------------------------------------------------
def test_corner_iii_case_i_the_close_refused_claim_not_held(tmp_path):
    from vsdd.state.store import StoreRefused
    from vsdd.state.cycles import cycle_close

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        unit = _remember_loss(root, "story.S-1", "product-0", "S-1")
        _plant_foreign_cycle_claim(made, root)
        refused = ""
        try:
            cycle_close(root, "product-0", version="1.2.0")
        except StoreRefused as exc:
            refused = exc.code
        entries = _entries_of(root, "product-0")
        head_holds = unit in _head_tree(made.a)
        seen = made.a.vsdd("status", "--json", who="person", timeout=300)
        _log("CFP468_OUT", {"q-iii(i) refused close": {
            "code": refused,
            "entries left": entries,
            "HEAD holds the record": head_holds,
            "porcelain": _porcelain(made.a, unit),
            "status names": json.dumps(seen.data or {})[:600],
        }})
        assert refused == "claim_not_held", refused
        # the cure: the loss is not over — this clone closed nothing — so
        # the entry stands and HEAD holds no record.
        assert entries, ("the close refused claim_not_held and the cycle's "
                         "loss is forgotten all the same")
        assert not head_holds, (
            "the refused close's first flush committed the lost run's record")
    finally:
        made.close()


def test_corner_iii_case_ii_the_close_refused_flush_failed(tmp_path):
    from vsdd.state.store import StoreRefused
    from vsdd.state.cycles import cycle_close

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        unit = _remember_loss(root, "story.S-1", "product-0", "S-1")
        # a record elsewhere its validator refuses: the flush's own refusal
        # (refused_paths in vsdd.state.commits) rejects it, and the flush
        # answers partial, which the close refuses flush_failed — with the
        # cycle's entries standing and the lost run's record uncommitted.
        stray = (Path(root) / ".factory" / "cycles" / "product-0" / "units"
                 / "broken.json")
        stray.write_text("{ not a record", encoding="utf-8")
        refused = ""
        try:
            cycle_close(root, "product-0", version="1.2.0")
        except StoreRefused as exc:
            refused = exc.code
        entries = _entries_of(root, "product-0")
        head = _head_tree(made.a)
        seen = made.a.vsdd("status", "--json", who="person", timeout=300)
        _log("CFP468_OUT", {"q-iii(ii) partial first flush": {
            "code": refused,
            "entries left": entries,
            "HEAD holds the record": unit in head,
            "porcelain": _porcelain(made.a, unit),
            "status names": json.dumps(seen.data or {})[:600],
        }})
        assert refused == "flush_failed", refused
        # the cure keeps the entries where the close's first flush will not
        # let the close go on.
        assert entries, ("the close refused flush_failed and the cycle's "
                         "loss is forgotten all the same")
        assert unit not in head, (
            "the refused close's first flush committed the lost run's record")
    finally:
        made.close()


# ---------------------------------------------------------------------------
# Corner co-final-product-451-r2-C1-2 (the ruling (P3)): the forgetting
# reads the row first and writes nothing where no entry of the scope stands,
# and the store's busy error does not escape it.
# ---------------------------------------------------------------------------
def test_corner_iv_a_forget_under_a_busy_lock_leaves_the_row_as_it_stands(
        tmp_path):
    from vsdd.state import claims
    from vsdd.state.claims_sync import forget_lost
    from vsdd.state.store import StoreBusy

    py = str(Path(claims.__file__).resolve().parents[2])
    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        _remember_loss(root, "story.S-1", "product-0", "S-1")
        ready = tmp_path / "ready"
        proc = _holder_child(py, root, ready, 5)
        try:
            assert ready.exists(), "world: the child took the lock"
            escaped = ""
            try:
                forget_lost(root, "story.S-1", "product-0")
            except StoreBusy as busy:
                escaped = f"{busy.code}: {busy}"
            entries = _entries_of(root, "product-0")
            _log("CFP468_OUT", {"q-iv(a) forget under a busy lock": {
                "escaped": escaped,
                "entries left": entries,
            }})
            # the cure: forget_lost is best-effort — the row is left as it
            # stands and the call does not raise.
            assert escaped == "", f"StoreBusy escaped forget_lost: {escaped}"
            assert entries, "the busy lock lost the entry of the flush row"
        finally:
            _stop(proc)
    finally:
        made.close()


def test_corner_iv_with_no_entry_the_row_is_not_rewritten(tmp_path):
    from vsdd.state.claims_sync import forget_lost

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        row = Path(root) / ".factory" / "local" / "claims.json"
        _remember_loss(root, "story.S-1", "product-0", "S-1")
        forget_lost(root, "story.S-1", "product-0")
        left = _entries_of(root, "product-0")
        assert not left, f"world: the entry is gone ({left})"
        before = (row.read_bytes(), row.stat().st_mtime_ns, row.stat().st_ino)
        time.sleep(0.05)  # one timestamp tick, so a rewrite is visible
        forget_lost(root, "story.S-2", "product-0")
        after = (row.read_bytes(), row.stat().st_mtime_ns, row.stat().st_ino)
        _log("CFP468_OUT", {"q-iv(b) no entry listed": {
            "bytes the same": before[0] == after[0],
            "time the same": before[1] == after[1],
            "inode the same": before[2] == after[2],
        }})
        # the cure: with no entry of the scope listed the row's file is not
        # written again — its bytes, its time and its inode (a write goes
        # through a temporary file and os.replace) are the same.
        assert before == after, (
            "forget_lost rewrote the flush row where no entry of the scope "
            "stood")
    finally:
        made.close()


def test_corner_iv_a_take_with_the_want_under_a_lock_held_from_the_start(
        tmp_path, monkeypatch):
    """A recording: the take carries the scope among its wants while the
    test's own child holds ``flush.lock`` from before the take; what the
    take answers and whether it reached the forgetting is logged."""
    from vsdd.state import claims, claims_sync

    py = str(Path(claims.__file__).resolve().parents[2])
    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        _remember_loss(root, "story.S-1", "product-0", "S-1")
        reached = []
        real = claims_sync.forget_lost
        monkeypatch.setattr(claims_sync, "forget_lost",
                            lambda *a, **k: (reached.append(a[1:]), real(*a, **k))[1])
        ready = tmp_path / "ready"
        proc = _holder_child(py, root, ready, 5)
        try:
            assert ready.exists(), "world: the child took the lock"
            began = time.monotonic()
            raised = ""
            answer = {}
            try:
                answer = _take_with_the_want(root)
            except Exception as exc:  # what the take does, as it is
                raised = f"{type(exc).__name__}: {exc}"
            _log("CFP468_OUT", {"q-iv(c1) want-take, lock held from the start": {
                "raised": raised, "state": answer.get("state"),
                "ok": answer.get("ok"), "error": answer.get("error"),
                "reached forget_lost": reached,
                "seconds": round(time.monotonic() - began, 1),
                "entries left": _entries_of(root, "product-0"),
            }})
            assert raised == "", f"the take raised: {raised}"
        finally:
            _stop(proc)
    finally:
        made.close()


def test_corner_iv_the_take_never_raises_under_a_busy_lock(
        tmp_path, monkeypatch):
    """The take-level half, held through a seam of the test and not through
    the commands a person types: the take carries the scope among its wants
    and the test's own child takes ``flush.lock`` between the take-in and
    the forgetting — a wrapper laid by monkeypatch on
    ``claims._held_answer``, the final read after the take-in, starts the
    child once that read found every claim in (a renamed function turns
    this cell red, not silent); the
    take answers held without raising and the entry stands. Red on the mark
    d8f7bd95: the busy lock's StoreBusy left ``forget_lost`` and with it
    the take, whose docstring promises ``Never raises`` — its cure is the
    catch of (P3)(b), and no line of ``claims.py`` changes for it."""
    from vsdd.state import claims, claims_sync

    py = str(Path(claims.__file__).resolve().parents[2])
    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        _remember_loss(root, "story.S-1", "product-0", "S-1")
        ready = tmp_path / "ready"
        held = {}
        reached = []
        real_read = claims._held_answer
        real_forget = claims_sync.forget_lost

        def read_then_lock(*args, **kwargs):
            answer = real_read(*args, **kwargs)
            if answer is None and "proc" not in held:
                held["proc"] = _holder_child(py, root, ready, 5)
            return answer

        monkeypatch.setattr(claims, "_held_answer", read_then_lock)
        monkeypatch.setattr(claims_sync, "forget_lost",
                            lambda *a, **k: (reached.append(a[1:]), real_forget(*a, **k))[1])
        try:
            raised = ""
            answer = {}
            try:
                answer = _take_with_the_want(root)
            except Exception as exc:  # the corner: StoreBusy out of the take
                raised = f"{type(exc).__name__}: {exc}"
            _log("CFP468_OUT", {"q-iv(c2) want-take, lock taken behind the take-in": {
                "raised": raised, "state": answer.get("state"),
                "ok": answer.get("ok"), "error": answer.get("error"),
                "the child took the lock": ready.exists(),
                "reached forget_lost": reached,
                "entries left": _entries_of(root, "product-0"),
            }})
            assert ready.exists(), ("world: the child took the lock behind "
                                    "the take-in", answer)
            assert reached, ("world: the take reached the forgetting", answer)
            assert raised == "", f"the busy lock left the take: {raised}"
            assert answer.get("state") == "held" and answer.get("ok") is True, answer
            assert _entries_of(root, "product-0"), (
                "the busy lock lost the entry of the flush row")
        finally:
            if "proc" in held:
                _stop(held["proc"])
    finally:
        made.close()


# ---------------------------------------------------------------------------
# The levelling mark of co-final-product-468-r2 (co-final-product-468-r2-C1-2):
# four of the six conditions the cure added, each held by a cell here and a
# row of co_final_product_451_breaks.json — (1) through the one ruled seam,
# the wrapper laid by monkeypatch on ``claims._held_answer``; (2), (3) and
# (6) by a direct call of the product's own function in the kept cell world
# (no command reaches (2) and (3): the close calls ``forget_lost_cycle``
# under its own ``flush.lock`` and only where an entry of the cycle stands).
# The two others are held by no test, and the round's record
# (rewrite/findings/outcomes/co-final-product-468-r2-levelling.json) names
# them with what each would need: (4) the entries put back behind a second
# flush of the close that is not ok, or neither committed nor clean; (5) the
# close with team use off while an entry of the cycle stands.
# ---------------------------------------------------------------------------
def test_condition_1_a_carried_optional_named_another_clone_keeps_its_entry(
        tmp_path, monkeypatch):
    """(P1)'s other side — an optional pair whose claim does not name this
    clone in the mount at the clearing's own read keeps its entry — held
    through a seam of the test and not through the commands a person types:
    the wrapper laid by monkeypatch on ``claims._held_answer`` (the final
    read after the take-in, the seam of
    ``test_corner_iv_the_take_never_raises_under_a_busy_lock``; a renamed
    function turns this cell red, not silent). A loss remembered for a
    story scope; a take carried with that pair among its optionals and no
    want; once the final read found every claim in, the wrapper writes the
    pair's claim in the mount for another clone through the store's own
    writer, as ``test_the_release_baseline_pass_is_narrow`` plants a claim;
    the take answers held and the entry of the scope stands. No command
    reaches a claim that changes hands between the take's final read and
    its clearing: that read answers ``elsewhere`` where the pair is another
    clone's at the take-in. Red with the holder's check taken out of the
    clearing (the row 451-lost-list-optional-holder-check-gone): the take
    forgets the loss of a scope whose claim names another clone."""
    from vsdd.state import claims
    from vsdd.state.store import write_record

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        _remember_loss(root, "story.S-1", "product-0", "S-1")
        claim_path = (Path(root) / ".factory" / "cycles" / "product-0"
                      / "claims" / "story.S-1.json")
        planted = []
        real_read = claims._held_answer

        def read_then_plant(*args, **kwargs):
            answer = real_read(*args, **kwargs)
            if answer is None and not planted:
                record = claims.build_record(
                    root, scope="story.S-1", cycle="product-0",
                    run="r-468-q2", workflow="story", subject="S-1")
                record["holder"]["clone"] = "clone-other"
                write_record(claim_path, record, cap=2000,
                             schema="work-claim")
                planted.append(True)
            return answer

        monkeypatch.setattr(claims, "_held_answer", read_then_plant)
        answer = claims.take(root, (), run="r-468-q2", workflow="wave",
                             optional=(("story.S-1", "product-0"),))
        left = _entries_of(root, "product-0")
        standing = claims.read(root, "product-0", "story.S-1") or {}
        _log("CFP468_OUT", {"condition 1, the optional pair named another clone": {
            "state": answer.get("state"), "ok": answer.get("ok"),
            "error": answer.get("error"), "planted": bool(planted),
            "the claim's clone in the mount": (standing.get("holder") or {}).get("clone"),
            "entries left": left,
        }})
        assert planted, ("world: the final read found every claim in and "
                         "the wrapper wrote the claim", answer)
        assert answer.get("state") == "held" and answer.get("ok") is True, (
            "world: the carried take answers held", answer)
        assert (standing.get("holder") or {}).get("clone") == "clone-other", (
            "world: the claim in the mount names another clone", standing)
        assert left, ("the take forgot the loss of an optional scope whose "
                      "claim names another clone at the clearing's own read")
    finally:
        made.close()


def test_condition_2_the_close_forgetting_with_no_entry_of_the_cycle_writes_nothing(
        tmp_path):
    """``claims_sync.forget_lost_cycle`` called directly ((P3)(a), the
    close's half; no command reaches it, the close calls the function only
    where an entry of the cycle stands): a loss of the open cycle stands in
    the flush row and no entry of the cycle the call names — the call
    returns without writing: the row's bytes, its time and its inode are
    the same, and the open cycle's entry stands. Red with the first reading
    taken out (the row 451-close-forgetting-first-reading-gone): the row's
    file is written again, its time and its inode new."""
    from vsdd.state.claims_sync import forget_lost_cycle

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        row = Path(root) / ".factory" / "local" / "claims.json"
        _remember_loss(root, "story.S-1", "product-0", "S-1")
        before = (row.read_bytes(), row.stat().st_mtime_ns, row.stat().st_ino)
        time.sleep(0.05)  # one timestamp tick, so a rewrite is visible
        forget_lost_cycle(root, "product-1")
        after = (row.read_bytes(), row.stat().st_mtime_ns, row.stat().st_ino)
        _log("CFP468_OUT", {"condition 2, no entry of the cycle listed": {
            "bytes the same": before[0] == after[0],
            "time the same": before[1] == after[1],
            "inode the same": before[2] == after[2],
            "entries of the open cycle": _entries_of(root, "product-0"),
        }})
        assert _entries_of(root, "product-0"), (
            "world: the open cycle's entry stands")
        assert before == after, (
            "forget_lost_cycle rewrote the flush row where no entry of the "
            "cycle stood")
    finally:
        made.close()


def test_condition_3_the_close_forgetting_under_a_busy_lock_leaves_the_row(
        tmp_path):
    """``claims_sync.forget_lost_cycle`` called directly ((P3)(b), the
    close's half; no command reaches it, the close calls the function under
    its own ``flush.lock``): the test's own child holds ``flush.lock`` for
    five seconds while the call runs with an entry of the cycle listed — it
    returns without raising and the entry stands. Red with the catch taken
    out (the row 451-close-forgetting-storebusy-catch-gone): StoreBusy
    leaves the call."""
    from vsdd.state import claims
    from vsdd.state.claims_sync import forget_lost_cycle
    from vsdd.state.store import StoreBusy

    py = str(Path(claims.__file__).resolve().parents[2])
    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        _remember_loss(root, "story.S-1", "product-0", "S-1")
        ready = tmp_path / "ready"
        proc = _holder_child(py, root, ready, 5)
        try:
            assert ready.exists(), "world: the child took the lock"
            escaped = ""
            try:
                forget_lost_cycle(root, "product-0")
            except StoreBusy as busy:
                escaped = f"{busy.code}: {busy}"
            entries = _entries_of(root, "product-0")
            _log("CFP468_OUT", {"condition 3, the close's forgetting under a busy lock": {
                "escaped": escaped,
                "entries left": entries,
            }})
            assert escaped == "", (
                f"StoreBusy escaped forget_lost_cycle: {escaped}")
            assert entries, "the busy lock lost the entry of the flush row"
        finally:
            _stop(proc)
    finally:
        made.close()


def test_condition_6_a_forget_with_the_scope_in_another_cycle_writes_nothing(
        tmp_path):
    """``claims_sync.forget_lost`` called directly ((P3)(a), the scope and
    the cycle both read): the flush row holds an entry of the same scope in
    another cycle only — the call for the open cycle returns without
    writing: the row's bytes, its time and its inode are the same, and the
    other cycle's entry stands. Red with the cycle left out of the first
    reading (the row 451-forgetting-first-reading-cycle-gone): the row's
    file is written again, its time and its inode new."""
    from vsdd.state.claims_sync import forget_lost, write_flush_row

    made = make_team(Path(tmp_path) / "team", project=_corner_project,
                     team=True)
    try:
        root = made.a.root
        row = Path(root) / ".factory" / "local" / "claims.json"
        entry = {"scope": "story.S-1", "cycle": "product-1", "commit": "",
                 "by": "Hand", "holder": "", "at": ""}
        write_flush_row(root, lambda record: record.update({"lost": [entry]}))
        assert _entries_of(root, "product-1"), (
            "world: the other cycle's entry is listed")
        before = (row.read_bytes(), row.stat().st_mtime_ns, row.stat().st_ino)
        time.sleep(0.05)  # one timestamp tick, so a rewrite is visible
        forget_lost(root, "story.S-1", "product-0")
        after = (row.read_bytes(), row.stat().st_mtime_ns, row.stat().st_ino)
        _log("CFP468_OUT", {"condition 6, the scope listed in another cycle only": {
            "bytes the same": before[0] == after[0],
            "time the same": before[1] == after[1],
            "inode the same": before[2] == after[2],
            "entries of the other cycle": _entries_of(root, "product-1"),
        }})
        assert _entries_of(root, "product-1"), (
            "the forgetting for one cycle cleared the scope's entry of "
            "another")
        assert before == after, (
            "forget_lost rewrote the flush row where no entry of the scope "
            "and cycle stood")
    finally:
        made.close()
