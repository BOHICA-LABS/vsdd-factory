"""The release job's parts (plan widen/wave-4/release.md 3.2, 3.4, 5.1 to
5.3; the rl tests of section 7)."""

from __future__ import annotations

import subprocess

import pytest

from . import release_cmd_project as rcp
from . import survey_build_project as sb
from .delivery_fixtures import CYCLE  # noqa: F401 - re-exported
import json

from vsdd.gates import release as RL
from vsdd.state.worktrees import is_ancestor


def _git(root, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout.strip()


def _run(ns, **kw):
    return rcp.work(ns.root, ns.cycle, ns.run, **kw)


# ------------------------------------------------------------------- row 1 ---


def test_row_1_runs_to_published_locally(tmp_path):
    """Row 1: the job answers ``published``; the target branch, the release
    branch and the tag stand at the release commit; the closure holds 3.4's
    keys and the top-level version and tag, written by the last part."""
    ns = rcp.make(tmp_path)
    # before the job, the closure's top level is empty (row 1's own writes)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "1.3.0" and answer["tag"] == "v1.3.0", answer
    root = ns.root
    release_commit = rcp.release_of(root)["commit"]
    assert _git(root, "rev-parse", "refs/heads/develop") == release_commit
    assert _git(root, "rev-parse", "refs/tags/v1.3.0^{}") == release_commit
    closure = rcp.closure(root)
    release = rcp.release_of(root)
    for key in ("approved", "version", "tag", "commit", "branch", "landed",
                "published", "merge_back", "notes"):
        assert key in release, key
    assert release["commit"] == release_commit
    assert release["approved"] == ns.head
    assert closure["version"] == "1.3.0" and closure["tag"] == "v1.3.0"
    # the sample's release branch and target are the same branch (develop):
    # one landing of it, named once
    assert {entry["branch"] for entry in release["landed"]} == {"develop"}
    text = _git(root, "show", f"{release_commit}:{rcp.PACKAGE_JSON}")
    assert "1.3.0" in text
    log = _git(root, "show", f"{release_commit}:{rcp.CHANGELOG_MD}")
    assert "## 1.3.0 -" in log and "- Sample story (S-9.01)" in log
    # the tool's own branch is removed once the target holds the release
    code = subprocess.run(["git", "show-ref", "--verify", "--quiet",
                           "refs/heads/release-1.3.0"], cwd=root).returncode
    assert code == 1


def test_the_real_checkpoint_closes(tmp_path):
    """Row 1's tail: a renewed approval, then the real ``survey release``
    answers and the ``checkpoint release`` closes the cycle with the
    version (the release frame's close)."""
    ns = rcp.make(tmp_path)
    answer = _run(ns)
    assert answer["state"] == "published"
    # the decision went stale when the target moved: approve it anew (D2) —
    # a fresh release decision at the new head, then the settle
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(ns.root, cycle=ns.cycle, kind="release",
                  packet=f"# release@{ns.cycle}\n\nrenewed\n",
                  digest=_git(ns.root, "rev-parse", "develop"),
                  ref="refs/heads/develop")
    settle_decision(ns.root, f"release@{ns.cycle}", "approve", [], "",
                    session_id="")
    code, out, err = sb.vsdd(ns.root, "survey", "release", "--json")
    assert code == 0, (out, err)
    survey_run = json.loads(out).get("run_id", "")
    assert survey_run, out
    code, out, err = sb.vsdd(ns.root, "checkpoint", "release",
                             "--run", survey_run, "--json")
    assert code == 0, (out, err)
    from vsdd.state.cycles import cycle_read

    record = cycle_read(ns.root, ns.cycle)
    assert record.get("closed"), record
    assert record.get("version") == "1.3.0"


# ------------------------------------------------------------------- row 2 ---


def test_again_runs_one_commit_once(tmp_path):
    """Row 2: the job again answers the same, and nothing is written twice:
    one release commit, one tag, one line a published command. Begun, the
    version is the recorded one: a cycle the checkpoint closes between two
    calls changes no version and makes no second tag (WR-release-3)."""
    ns = rcp.make(tmp_path, publish=["echo published-one"])
    answer = _run(ns)
    assert answer["state"] == "published"
    again = _run(ns)
    assert again["state"] == "published" and again["tag"] == answer["tag"]
    assert again["version"] == answer["version"]
    published = rcp.release_of(ns.root).get("published") or []
    assert len([one for one in published if one[0] == "echo published-one"]) == 1
    assert len(RL.released(ns.root)) >= 1
    # the cycle closes between two calls, as the checkpoint closes it
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.store import now as _now

    record = cycle_read(ns.root, ns.cycle)
    record["closed"] = _now()[:10]  # the close date the checkpoint adds
    record["version"] = answer["version"]
    cycle_write(ns.root, record)
    third = _run(ns)
    assert third["state"] == "published", third
    assert third["version"] == "1.3.0" and third["tag"] == "v1.3.0", third
    out = _git(ns.root, "tag", "--list", "v1.4*")
    assert not out.strip(), "a second tag was made on the same release commit"


def test_kill_points(tmp_path):
    """5.2: the job raised at each gap runs again and answers
    ``published`` — one commit, one tag, one landing a branch, each publish
    command recorded once, and a command a kill left unrecorded runs again
    (the record is written after the command ran, REL-4)."""
    counter = tmp_path / "publish-ran.txt"
    for number, gap in enumerate(("approved", "committed", "branched",
                                  "commit_recorded", "moved", "tagged",
                                  "published_keys", "publish_ran",
                                  "publish_recorded")):
        from vsdd.gates import release as release_mod

        command = f"echo pub >> {counter}"
        ns = rcp.make(tmp_path / f"gap{number}", publish=[command])

        def boom(name, _gap=gap):
            if name == _gap:
                raise KeyboardInterrupt(f"killed at {_gap}")

        release_mod._point.replace(boom)
        with pytest.raises(KeyboardInterrupt):
            _run(ns)
        release_mod._point.replace(lambda name: None)
        answer = _run(ns)
        assert answer["state"] == "published", (gap, answer)
        published = rcp.release_of(ns.root).get("published") or []
        assert len([one for one in published if one[0] == command]) == 1
        ran = (counter.read_text(encoding="utf-8").splitlines()
               if counter.exists() else [])
        expected = 2 if gap == "publish_ran" else 1
        assert len(ran) == expected, (gap, ran)
        counter.unlink()
    assert _git(ns.root, "rev-parse", "refs/tags/v1.3.0^{}") == \
        _git(ns.root, "rev-parse", "develop")


def test_version_examples(tmp_path):
    """D4 by the rows worked by hand in RG4 section 5."""
    from vsdd.config import load

    def loader(ns):
        return load(ns.root / ".factory" / "factory.toml")

    def version_of(ns, route, kind="", cycle=None, approved=None):
        record = dict(RL._cycle_read(ns.root, cycle or ns.cycle))
        record["route"] = route
        if kind:
            record["kind"] = kind
        return RL.version_of(ns.root, loader(ns), record, approved or ns.head)

    # a first release (no baseline, none released) takes the file's version
    ns = rcp.make(tmp_path / "first", primordial=True)
    assert version_of(ns, "standard") == "1.0.0"
    # released 1.2.0, the file 1.0.0: the highest released raises
    ns = rcp.make(tmp_path / "second")
    assert version_of(ns, "standard") == "1.3.0"
    assert version_of(ns, "bugfix") == "1.2.1"
    assert version_of(ns, "trivial") == "1.2.1"
    assert version_of(ns, "") == "1.2.1"
    # a hotfix cycle takes its id's version
    hotfix_record = {"kind": "hotfix", "id": "hotfix-1.2.1",
                     "route": "standard", "baseline": "v1.2.0"}
    from vsdd.config import load as _load

    assert RL.version_of(ns.root, _load(ns.root / ".factory" / "factory.toml"),
                         hotfix_record, ns.head) == "1.2.1"
    # a route of no release: refused
    with pytest.raises(RL._files.ReleaseError):
        version_of(ns, "weird")
    # the highest released, never the newest closed
    from .survey_plan_project import release_baseline

    release_baseline(ns.root, version="1.3.0", cycle="product-13")
    release_baseline(ns.root, version="1.2.1", cycle="product-12")  # closed last
    assert version_of(ns, "trivial") == "1.3.1"
    # the route of no release names its remedy (WR-release-14)
    with pytest.raises(RL._files.ReleaseError) as route_error:
        version_of(ns, "weird")
    assert "/vsdd-factory:verify" in route_error.value.message
    # RG4's row 2: released 2.3.1, a feature's routes
    ns_two = rcp.make(tmp_path / "rg4-two", released=("2.3.1",))
    assert version_of(ns_two, "standard") == "2.4.0"
    assert version_of(ns_two, "bugfix") == "2.3.2"
    # RG4's row 2 worked rightly (WR-release-11): none released, the file at
    # the approved commit holds 2.3.1, the cycle names a baseline — no
    # first-release shortcut: standard raises the second number, bugfix the last
    ns_prim = rcp.make(tmp_path / "rg4-two-primordial", primordial=True)
    (ns_prim.root / rcp.PACKAGE_JSON).write_text(
        '{"name": "tally", "version": "2.3.1"}\n', encoding="utf-8")
    _git(ns_prim.root, "add", "-A")
    _git(ns_prim.root, "commit", "-qm", "the file at 2.3.1")
    prim_head = _git(ns_prim.root, "rev-parse", "develop")
    from vsdd.state.cycles import cycle_read, cycle_write

    prim_cycle = cycle_read(ns_prim.root, ns_prim.cycle)
    prim_cycle["baseline"] = "ingest"
    cycle_write(ns_prim.root, prim_cycle)
    assert version_of(ns_prim, "standard", approved=prim_head) == "2.4.0"
    assert version_of(ns_prim, "bugfix", approved=prim_head) == "2.3.2"
    # RG4's row 6: versions of one, two and three groups
    ns_six = rcp.make(tmp_path / "rg4-six", released=("1.2.9",))
    assert version_of(ns_six, "bugfix") == "1.2.10"
    ns_short = rcp.make(tmp_path / "rg4-short", primordial=True,
                        released=("1.2",))
    assert version_of(ns_short, "standard") == "1.3"
    ns_one = rcp.make(tmp_path / "rg4-one", primordial=True, released=("1",))
    assert version_of(ns_one, "standard") == "2"
    # RG4's row 7b: a file version that is no dotted number is refused, and
    # the route of no release stands refused beside it
    from vsdd.config import load as _load

    ns_rc = rcp.make(tmp_path / "rg4-rc", primordial=True)
    (ns_rc.root / rcp.PACKAGE_JSON).write_text('{"name": "tally", "version": '
                                              '"1.2.0-rc1"}\n', encoding="utf-8")
    _git(ns_rc.root, "add", "-A")
    _git(ns_rc.root, "commit", "-qm", "a candidate version in the file")
    head = _git(ns_rc.root, "rev-parse", "develop")
    record = dict(RL._cycle_read(ns_rc.root, ns_rc.cycle))
    record["route"] = "standard"
    with pytest.raises(RL._files.ReleaseError):
        RL.version_of(ns_rc.root, _load(ns_rc.root / ".factory" / "factory.toml"),
                      record, head)


# --------------------------------------------------------------- the refusals ---


def test_refused_stale(tmp_path):
    """D2 and 5.1: a target that is not at the approved commit refuses with
    the verify remedy, before anything moves."""
    ns = rcp.make(tmp_path)
    # the decision binds another ref that still names the approved commit;
    # the target itself moves on: T is not at the approved commit
    from vsdd.state.decisions import decision_open, settle_decision

    _git(ns.root, "branch", "-q", "anchor", ns.head)
    record = decision_open(
        ns.root, cycle=ns.cycle, kind="release",
        packet=f"# release@{ns.cycle}\n\nbound to the anchor\n",
        digest=ns.head, ref="refs/heads/anchor")
    settle_decision(ns.root, f"release@{ns.cycle}", "approve", [], "",
                    session_id="")
    _git(ns.root, "checkout", "-q", "develop")
    (ns.root / "side.txt").write_text("moved\n", encoding="utf-8")
    _git(ns.root, "add", "-A")
    _git(ns.root, "commit", "-qm", "the target moved on")
    answer = _run(ns)
    assert not answer["ok"] and answer["state"] == ""
    assert "run /vsdd-factory:verify" in answer["error"]
    assert not rcp.closure(ns.root)
    code = subprocess.run(["git", "show-ref", "--verify", "--quiet",
                           "refs/heads/release-1.3.0"],
                          cwd=ns.root).returncode
    assert code == 1
    _ = record


def test_corrupt_baseline(tmp_path):
    """5.1: a corrupt release record answers ``ok`` false, loudly."""
    ns = rcp.make(tmp_path)
    from vsdd.gates.baseline import create

    create(ns.root, "release", head=_git(ns.root, "rev-parse", "develop"))

    def corrupt(record):
        record["baseline"] = {"kind": "summary"}

    from vsdd.state.cycles import closure_update

    closure_update(ns.root, "_standing", "release", "", corrupt)
    answer = _run(ns)
    assert not answer["ok"]
    assert "baseline" in answer["error"]


def test_crash_is_loud(tmp_path, monkeypatch):
    """5.1's last row: a part that raises anything else answers
    ``part <name> crashed``; the traceback is in the job log."""
    ns = rcp.make(tmp_path)

    def explode(rel):
        raise ValueError("the part exploded")

    monkeypatch.setattr(RL, "part_tag", explode)
    answer = _run(ns)
    assert not answer["ok"]
    assert "crashed" in answer["error"] and "part" in answer["error"]


def test_a_timed_out_publish_raises_the_job_timeout(tmp_path):
    """WR-release-14: a JobTimeout raised inside a part is the job layer's
    answer — it passes as it stands, never a ``part crashed`` line."""
    from vsdd.gates.jobs import JobTimeout

    ns = rcp.make(tmp_path, publish=["sleep 30"])
    with pytest.raises(JobTimeout):
        rcp.work(ns.root, ns.cycle, ns.run, seconds=1.0)


def test_store_faults(tmp_path, monkeypatch):
    """5.1: a refused closure write answers ``ok`` false with the code."""
    ns = rcp.make(tmp_path)
    from vsdd.state.store import StoreRefused

    real = RL._release_fields

    def refusing(rel, fields):
        if "approved" in fields:
            raise StoreRefused("baseline_approved", "the specification is approved")
        return real(rel, fields)

    monkeypatch.setattr(RL, "_release_fields", refusing)
    answer = _run(ns)
    assert not answer["ok"]
    assert "store refused" in answer["error"] and "baseline_approved" in answer["error"]


# ------------------------------------------------------------- the proofs ---


def test_tag_elsewhere(tmp_path):
    """5.1: the tag at another commit refuses with M-TAG, never moves."""
    ns = rcp.make(tmp_path)
    assert _run(ns)["state"] == "published"
    _git(ns.root, "tag", "-d", "v1.3.0")
    _git(ns.root, "tag", "-a", "v1.3.0", "-m", "elsewhere",
         _git(ns.root, "rev-parse", "develop~1"))
    answer = _run(ns)
    assert not answer["ok"]
    assert "not at the release commit" in answer["error"]


def test_remote_tag_reads_the_peeled_commit(tmp_path):
    """WR-team-delivery-16: ``RL._remote_tag`` answers the commit an
    annotated tag peels to — ``ls-remote`` prints ``<sha><TAB>ref``, and the
    reading is the answer's first field, the commit (the peeled line of an
    annotated tag names the commit, never the tag object or the ref)."""
    ns = rcp.make(tmp_path, remote=True)
    remote_name = _git(ns.root, "remote").splitlines()[0].strip()
    commit = _git(ns.root, "rev-parse", "HEAD")
    _git(ns.root, "tag", "-a", "v9.0.0", "-m", "the release", commit)
    _git(ns.root, "push", "-q", remote_name, "refs/tags/v9.0.0")
    assert RL._remote_tag(ns.root, remote_name, "v9.0.0") == commit
    # a tag the remote does not hold reads empty
    assert RL._remote_tag(ns.root, remote_name, "v9.9.9") == ""


def test_branch_proofs(tmp_path):
    """5.1 and 5.3: ``W`` that holds commits this release did not make
    refuses with M-BRANCH, and nothing is adopted from it; the next run
    makes another release commit and answers ``published``."""
    from vsdd.config import load as _load
    from vsdd.gates import release as release_mod

    ns = rcp.make(tmp_path)

    def boom(name):
        if name == "committed":
            raise KeyboardInterrupt("killed at committed")

    release_mod._point.replace(boom)
    with pytest.raises(KeyboardInterrupt):
        _run(ns)
    release_mod._point.replace(lambda name: None)
    # W exists at the release commit; put a foreign commit on it
    foreign = _git(ns.root, "rev-parse", "develop~1")
    _git(ns.root, "update-ref", "refs/heads/release-1.3.0", foreign)
    ctx = rcp.job_of(ns.root, ns.run, ns.cycle)
    rel = RL.Rel(ctx=ctx, config=_load(ns.root / ".factory" / "factory.toml"),
                 cycle=ns.cycle, run_id=ns.run, session="s")
    step = RL.part_commit(rel)
    assert not step.done and "did not make" in step.error, step
    # the remedy of the message is the branch's removal; the next run then
    # makes another release commit and finishes
    _git(ns.root, "branch", "-D", "release-1.3.0")
    answer = _run(ns)
    assert answer["state"] == "published", answer


# ------------------------------------------------------------- the hotfix ---


def test_hotfix_release(tmp_path):
    """Row 3: the tag at the release commit on ``hotfix/<v>``, the release
    merged back into the integration branch, the release branch created."""
    ns = rcp.hotfix_opened(tmp_path)
    answer = rcp.work(ns.root, ns.cycle, ns.run)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "1.2.1" and answer["tag"] == "v1.2.1"
    release_commit = _git(ns.root, "rev-parse", "refs/tags/v1.2.1^{}")
    assert release_commit == _git(ns.root, "rev-parse", "refs/heads/hotfix/1.2.1")
    assert is_ancestor(ns.root, release_commit,
                       _git(ns.root, "rev-parse", "develop"))
    from vsdd.config import load

    rb = load(ns.root / ".factory" / "factory.toml").get("branches", "release")
    assert _git(ns.root, "rev-parse", f"refs/heads/{rb}") == release_commit
    assert _git(ns.root, "rev-parse", "refs/heads/develop") == release_commit
    assert rcp.release_of(ns.root, ns.cycle)["merge_back"] == "landed"


def test_hotfix_older_line_leaves_the_record(tmp_path):
    """Row 7, schedule 2 of RG4 Q2: released 1.3.0 above, the hotfix 1.2.1
    leaves the standing record and adds one note, once; the hotfix's line
    reads strict through ``BL.load``."""
    from vsdd.gates.baseline import BaselineError, load, read

    ns = rcp.hotfix_opened(tmp_path)
    root = ns.root
    from .survey_plan_project import release_baseline

    release_baseline(root, version="1.3.0", cycle="product-13")
    # the 1.3.0 line moves on while the hotfix stands: the release branch
    # carries commits the hotfix release does not hold, so D6 leaves it
    (root / "older-line.txt").write_text("the 1.3.0 line moved on\n",
                                         encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the 1.3.0 line moved on")
    head = _git(root, "rev-parse", "develop")
    from vsdd.gates.baseline import create

    create(root, "release", head=head, release_tag="v1.3.0")
    answer = rcp.work(root, ns.cycle, ns.run)
    assert answer["state"] == "published", answer
    record = read(root, "release")
    assert record.release_tag == "v1.3.0"  # the record is left
    assert record.head == head
    notes = rcp.release_of(root, ns.cycle).get("notes") or []
    assert len([one for one in notes if "older line" in one]) == 1
    # the hotfix's release branch is left: the note is the release branch's
    assert any("the release branch" in one and "no ancestor" in one
               for one in notes), notes
    # the hotfix's own line is not the record's: strict until it closes
    with pytest.raises(BaselineError):
        load(root, ns.cycle)


def test_load_serves_the_standing_record(tmp_path):
    """Schedule 3 of RG4 Q2: a cycle that is no hotfix is served the record
    whatever its baseline names; the record's parts are ``none``."""
    from vsdd.gates.baseline import load

    ns = rcp.make(tmp_path)
    answer = _run(ns)
    assert answer["state"] == "published", answer
    from vsdd.state.cycles import cycle_read, cycle_write

    cycle = cycle_read(ns.root, ns.cycle)
    cycle["baseline"] = "1.3.0"  # the version the next cycle's opening writes
    cycle_write(ns.root, cycle)
    record = load(ns.root, ns.cycle)
    assert record is not None and record.name == "release"
    assert record.head == rcp.release_of(ns.root)["commit"]
    assert all(part.mode == "none" for part in record.parts.values())


def test_schedule_1_serves_a_hotfix_on_the_records_line(tmp_path):
    """Schedule 1 of RG4 Q2 (WR-release-11): a hotfix whose baseline is the
    standing record's release_tag is served the record through ``BL.load``."""
    from vsdd.gates.baseline import create, load

    ns = rcp.hotfix_opened(tmp_path)
    root = ns.root
    create(root, "release", head=_git(root, "rev-parse", "HEAD"),
           release_tag="v1.2.0")
    record = load(root, ns.cycle)
    assert record is not None and record.name == "release", record
    assert record.release_tag == "v1.2.0"


def test_merge_back_conflict(tmp_path, monkeypatch):
    """Row 4 and D7: a conflict opens ``merge.back@<C>`` and waits; a
    ``reject`` ends the part; the published release keeps the key. One
    opening stands across the first two runs, counted at
    ``_open_merge_back`` (the stamp holds whole seconds and cannot tell)."""
    ns = rcp.hotfix_opened(tmp_path)
    root = ns.root
    (root / rcp.PACKAGE_JSON).write_text('{"version": "999.0.0"}\n',
                                         encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "a rival change on the integration branch")
    openings = []
    real_open = RL._open_merge_back

    def counted(rel):
        openings.append(1)
        return real_open(rel)

    monkeypatch.setattr(RL, "_open_merge_back", counted)
    answer = rcp.work(root, ns.cycle, ns.run)
    assert answer["ok"] and answer["state"] == "awaiting_merge", answer
    from vsdd.state.decisions import decision_read, settle_decision

    decision = decision_read(root, f"merge.back@{ns.cycle}")
    assert decision and decision.get("status") == "open"
    opened_stamp = decision.get("settled", decision.get("opened", ""))
    again = rcp.work(root, ns.cycle, ns.run)
    assert again["state"] == "awaiting_merge"
    assert len(openings) == 1, openings
    reopened = decision_read(root, f"merge.back@{ns.cycle}")
    assert reopened.get("settled", reopened.get("opened", "")) == opened_stamp
    settle_decision(root, f"merge.back@{ns.cycle}", "reject", [], "",
                    session_id="")
    answer = rcp.work(root, ns.cycle, ns.run)
    assert answer["state"] == "published", answer
    release = rcp.release_of(root, ns.cycle)
    assert release["merge_back"] == "rejected"
    release_commit = _git(root, "rev-parse", "refs/tags/v1.2.1^{}")
    assert not is_ancestor(root, release_commit,
                           _git(root, "rev-parse", "develop"))


def test_merge_back_approve_merges_again(tmp_path):
    """D7: ``approve`` means try again — the landing runs once more, and the
    release lands."""
    ns = rcp.hotfix_opened(tmp_path)
    root = ns.root
    (root / rcp.PACKAGE_JSON).write_text('{"version": "999.0.0"}\n',
                                         encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "a rival change on the integration branch")
    assert rcp.work(root, ns.cycle, ns.run)["state"] == "awaiting_merge"
    from vsdd.state.decisions import settle_decision

    settle_decision(root, f"merge.back@{ns.cycle}", "approve", [], "",
                    session_id="")
    # a hand merge: the rival change is undone at the checkout, and the
    # integration branch is set back to the hotfix's base, so the release
    # fast-forwards into it
    _git(root, "checkout", "-q", "develop")
    _git(root, "reset", "--hard", "v1.2.0")
    answer = rcp.work(root, ns.cycle, ns.run)
    assert answer["state"] == "published", answer
    assert rcp.release_of(root, ns.cycle)["merge_back"] == "landed"


def test_approval_begun_reads_the_stored_status(tmp_path):
    """D2: begun, the stored ``approved`` is enough; the release goes on
    from the recorded commit although the target's move makes the decision
    read stale."""
    from vsdd.gates import release as release_mod

    ns = rcp.make(tmp_path)

    def boom(name):
        if name == "moved":
            raise KeyboardInterrupt("killed at moved")

    release_mod._point.replace(boom)
    with pytest.raises(KeyboardInterrupt):
        _run(ns)
    release_mod._point.replace(lambda name: None)
    approved = RL.approval(ns.root, ns.cycle)
    assert approved.ok and approved.begun and approved.commit


def test_refused_begun_but_not_started(tmp_path):
    """WR-release-4: a begun release that made nothing takes the fresh
    approval's digest. Killed after ``release.approved`` was written but
    before the commit, a commit reaches the target, the person approves
    again at the new head — the run ends ``published`` with the release
    commit's parent the new head."""
    from vsdd.gates import release as release_mod

    ns = rcp.make(tmp_path)

    def boom(name):
        if name == "approved":
            raise KeyboardInterrupt("killed at approved")

    release_mod._point.replace(boom)
    with pytest.raises(KeyboardInterrupt):
        _run(ns)
    release_mod._point.replace(lambda name: None)
    release = rcp.release_of(ns.root)
    assert release.get("approved") == ns.head
    assert not release.get("commit") and release.get("version")
    # a commit reaches the target; the remedy approves the release anew there
    new_head = rcp.hs_commit(ns.root, "a commit on the target after the kill")
    rcp.approve(ns.root, commit=new_head)
    answer = _run(ns)
    assert answer["state"] == "published", answer
    release = rcp.release_of(ns.root)
    assert release["approved"] == new_head, release
    release_commit = release["commit"]
    assert _git(ns.root, "rev-parse", f"{release_commit}^") == new_head
    assert _git(ns.root, "rev-parse", "refs/tags/v1.3.0^{}") == release_commit


def test_left_carries_the_job_remaining(tmp_path):
    """WR-release-17: the git limit of a slow call is the job's remaining
    time, read from the job context the worker builds — never a constant."""
    from vsdd.config import load

    ns = rcp.make(tmp_path)
    ctx = rcp.job_of(ns.root, ns.run, ns.cycle, seconds=5000.0)
    rel = RL.Rel(ctx=ctx, config=load(ns.root / ".factory" / "factory.toml"),
                 cycle=ns.cycle, run_id=ns.run, session="s")
    left = RL._left(rel)
    assert left > 4000, left
    assert left <= 5000, left
    # a deadline already due: the floor of 30 seconds holds
    ctx = rcp.job_of(ns.root, ns.run, ns.cycle, seconds=-5.0)
    rel = RL.Rel(ctx=ctx, config=load(ns.root / ".factory" / "factory.toml"),
                 cycle=ns.cycle, run_id=ns.run, session="s")
    assert RL._left(rel) == 30


@pytest.mark.xfail(strict=True, reason="WB-release-9: row_baseline._records "
                      "serves only ingest/import; the release record's parts "
                      "wait for the survey-upkeep replay")
def test_release_baseline_take_defers(tmp_path, monkeypatch):
    """Q2's 'the parts': the real ``baseline_take`` takes the standing
    release record's ``none`` parts at the record's head, ``mutation``
    among them, for the cycle whose baseline names the release."""
    root = rcp.make(tmp_path).root
    from vsdd.state.cycles import cycle_read, cycle_write

    cycle = cycle_read(root, CYCLE)
    cycle["baseline"] = "1.3.0"  # the version the release wrote
    cycle_write(root, cycle)
    seen = {}
    from vsdd.gates import baseline as bl

    def fake_take_job(project, name, commit, *, wait=None, retry="",
                      session_id=None):
        seen["args"] = (project, name, commit)
        return {"ok": True, "state": "done"}

    monkeypatch.setattr(bl, "take_job", fake_take_job)
    from vsdd.state.surveys import FRAMES
    from vsdd.state.surveys.row_baseline import baseline_take

    ctx = type("Ctx", (), {})()
    ctx.root = root
    ctx.frame = FRAMES["feature"]
    ctx.cycle = CYCLE
    ctx.subject = ""
    ctx.run_id = ""
    ctx.inv = None
    ctx.errors = []
    ctx.hold = []
    ctx.output = {"ok": False, "config": {"notes": []}}
    ctx.measured = {}
    baseline_take(ctx)
    assert seen.get("args", ("", "", ""))[1] == "release", seen
    from vsdd.state.cycles import closure_read

    stored = closure_read(root, "_standing", "release", "") or {}
    _ = stored


# ------------------------------------------------- conflict, wait, remedies ---


def test_conflict_on_the_target_is_an_error(tmp_path):
    """WR-release-6: a conflict landing the target branch answers ``ok``
    false with M-CONFLICT, and the state is ``""`` — the wait belongs to
    ``merge_back`` alone. The remedy is the hand merge, and the release
    publishes after it. A begun release goes on from its recorded approval
    (D2), so the rival commit lands on the target while the release is
    begun: the target's head and the release commit diverge."""
    ns = rcp.make(tmp_path)
    root = ns.root
    from vsdd.gates import release as release_mod

    def boom(name):
        if name == "commit_recorded":
            raise KeyboardInterrupt("killed at commit_recorded")

    release_mod._point.replace(boom)
    with pytest.raises(KeyboardInterrupt):
        _run(ns)
    release_mod._point.replace(lambda name: None)
    # the begun release stands; a rival change reaches the target
    (root / "rival.txt").write_text("a rival change\n", encoding="utf-8")
    (root / rcp.PACKAGE_DIR / "package.json").write_text('{"version": "rival"}\n',
                                                         encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "a rival change on the target")
    answer = _run(ns)
    assert not answer["ok"], answer
    assert answer["state"] == "", answer
    assert "does not merge into develop" in answer["error"], answer
    assert "merge it by hand" in answer["error"], answer
    # the remedy: the person merges by hand, keeping the release's files,
    # and the release goes on
    done = subprocess.run(["git", "merge", "--no-edit", "release-1.3.0"],
                          cwd=root, capture_output=True, text=True)
    assert done.returncode != 0  # the person resolves the conflict
    (root / rcp.PACKAGE_DIR / "package.json").write_text(
        '{"name": "tally", "version": "1.3.0"}\n', encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the hand merge of the release")
    answer = _run(ns)
    assert answer["state"] == "published", answer


def test_merge_back_approved_and_still_conflicting(tmp_path):
    """D7's answer: ``approve`` tries the landing again; a branch still
    conflicting waits again, the decision opened anew; ``vsdd status``
    lists the open decision."""
    ns = rcp.hotfix_opened(tmp_path)
    root = ns.root
    (root / rcp.PACKAGE_JSON).write_text('{"version": "999.0.0"}\n',
                                         encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "a rival change on the integration branch")
    assert rcp.work(root, ns.cycle, ns.run)["state"] == "awaiting_merge"
    from vsdd.state.decisions import decision_read, settle_decision

    settle_decision(root, f"merge.back@{ns.cycle}", "approve", [], "",
                    session_id="")
    answer = rcp.work(root, ns.cycle, ns.run)
    assert answer["state"] == "awaiting_merge", answer
    decision = decision_read(root, f"merge.back@{ns.cycle}")
    assert decision and decision.get("status") == "open", decision
    import json as _json

    code, out, err = sb.vsdd(root, "status", "--json")
    assert code == 0, (out, err)
    report = _json.loads(out)
    listed = [str(one.get("id", "")) for one in report.get("decisions", [])]
    assert any(one.startswith("merge.back") for one in listed), listed


def test_measured_never_remembered(tmp_path):
    """D1: the parts are measured from git, never remembered from the
    closure: the tag removed after a published release is made again by the
    next call (the skip-a-part-by-a-stored-flag break)."""
    ns = rcp.make(tmp_path)
    assert _run(ns)["state"] == "published"
    _git(ns.root, "tag", "-d", "v1.3.0")
    answer = _run(ns)
    assert answer["state"] == "published", answer
    assert _git(ns.root, "rev-parse", "refs/tags/v1.3.0^{}") == \
        _git(ns.root, "rev-parse", "develop")


def test_remedies_run_and_publish(tmp_path, monkeypatch):
    """``rl::remedies`` (3.7): the refusal's remedy, typed as the message
    names it, carries the release to ``published`` - M-TAG's tag removal,
    M-BRANCH's branch removal, M-PUBLISH's mended command and M-HOST's
    config set."""
    # M-TAG: a tag at another commit is removed, then the release stands
    ns = rcp.make(tmp_path / "mtag")
    assert _run(ns)["state"] == "published"
    _git(ns.root, "tag", "-d", "v1.3.0")
    _git(ns.root, "tag", "-a", "v1.3.0", "-m", "elsewhere",
         _git(ns.root, "rev-parse", "develop~1"))
    answer = _run(ns)
    assert "remove it (git tag -d v1.3.0)" in answer["error"], answer
    _git(ns.root, "tag", "-d", "v1.3.0")
    assert _run(ns)["state"] == "published"

    # M-BRANCH: W with a foreign commit is removed, the release remakes it
    from vsdd.gates import release as release_mod

    ns = rcp.make(tmp_path / "mbranch")

    def boom(name):
        if name == "committed":
            raise KeyboardInterrupt("killed at committed")

    release_mod._point.replace(boom)
    with pytest.raises(KeyboardInterrupt):
        _run(ns)
    release_mod._point.replace(lambda name: None)
    foreign = _git(ns.root, "rev-parse", "develop~1")
    _git(ns.root, "update-ref", "refs/heads/release-1.3.0", foreign)
    answer = _run(ns)
    assert "git branch -D release-1.3.0" in answer["error"], answer
    _git(ns.root, "branch", "-D", "release-1.3.0")
    assert _run(ns)["state"] == "published"

    # M-PUBLISH: a failed command is never recorded; the mended command
    # runs once and is recorded
    from ._repo import set_keys

    ns = rcp.make(tmp_path / "mpublish", publish=["false"])
    answer = _run(ns)
    assert not answer["ok"] and "publish command 1 failed" in answer["error"], answer
    assert not (rcp.release_of(ns.root).get("published") or [])
    # the target is unmoved: the branch that is the target moves at the
    # target part, which comes after the publish (WR-release-7)
    assert _git(ns.root, "rev-parse", "develop") == ns.head
    set_keys(ns.root, "release", publish=["echo remedied"])
    assert _run(ns)["state"] == "published"
    published = rcp.release_of(ns.root).get("published") or []
    assert [one[0] for one in published] == ["echo remedied"]

    # M-HOST: the remedy is the config set the message names, on a pty as
    # test_config_set_cmd runs it, and the release then publishes in pr mode
    import os
    from pathlib import Path

    from ._repo import set_keys
    from .test_config_set_cmd import _run_bin
    from tests.doubles.gh import control

    ns = rcp.make(tmp_path / "mhost", mode="pr", remote=True)
    # The landed assertion this leg pinned moved with the page's part
    # (REL-5, the join's ruling): a pr-mode release in a single project no
    # longer refuses with the host-page line. The part `page` runs; with
    # the double's page unreadable its own fault is the answer, and the
    # remedy below -- the config set the message names -- cures it.
    bare = ns.root.parent / "remote.git"
    state_dir = tmp_path / "gh-double-mhost"
    control.seed(state_dir, bare)
    from tests.doubles.gh import gh_double as _gh_double

    _gh_double.update_state(state_dir, lambda s: {**s, "view": {"url": ""}})
    double_dir = Path(__file__).resolve().parents[1] / "doubles" / "gh"
    monkeypatch.setenv("PATH", f"{double_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    answer = _run(ns)
    assert not answer["ok"] and "part page" in answer["error"], answer
    assert "answered no page" in answer["error"], answer
    # the release record exists (the parts before the page ran; the remedy
    # resumes it), and it records no page
    assert not (rcp.closure(ns.root).get("release") or {}).get("page", ""), \
        rcp.closure(ns.root)
    proc = _run_bin(ns.root, "config", "set", "release.github_release", "false",
                    "--json")
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    set_keys(ns.root, "delivery", ci="none")
    bare = ns.root.parent / "remote.git"
    state_dir = tmp_path / "gh-double-mhost"
    control.seed(state_dir, bare)
    double_dir = Path(__file__).resolve().parents[1] / "doubles" / "gh"
    monkeypatch.setenv("PATH", f"{double_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    answer = _run(ns)
    assert answer["state"] == "published", answer

    # M-STAGE (WR-release-14): the staging refusal names its remedy — fix the
    # commit hook, then run the release again; the mended hook publishes
    from vsdd.delivery import local as local_mod

    ns = rcp.make(tmp_path / "mstage")
    real_hook_git = local_mod.hook_git
    calls = {"n": 0}

    def failing_stage(ctx, cwd, *words):
        calls["n"] += 1
        if calls["n"] == 1:
            return 1, "the staged tree is read-only"
        return real_hook_git(ctx, cwd, *words)

    monkeypatch.setattr(local_mod, "hook_git", failing_stage)
    answer = _run(ns)
    assert not answer["ok"], answer
    assert "could not be staged" in answer["error"], answer
    assert "fix the commit hook" in answer["error"], answer
    assert "release again" in answer["error"], answer
    monkeypatch.setattr(local_mod, "hook_git", real_hook_git)
    assert _run(ns)["state"] == "published"


def test_faults_are_answered_before_any_write(tmp_path):
    """WR-release-4: the version file's faults are read at the approved
    commit before anything is written - the closure stays empty - and the
    remedy (the key committed on the target, approved again) publishes."""
    ns = rcp.make(tmp_path)
    (ns.root / rcp.PACKAGE_JSON).write_text('{"name": "tally"}\n', encoding="utf-8")
    _git(ns.root, "add", "-A")
    _git(ns.root, "commit", "-qm", "the key is gone")
    rcp.approve(ns.root, commit=_git(ns.root, "rev-parse", "develop"))
    answer = _run(ns)
    assert not answer["ok"], answer
    assert "release.version_files" in answer["error"], answer
    assert not rcp.closure(ns.root), "the approval was written under the fault"
    # the remedy: the key returns on the target, and the release is approved
    # at the new head
    (ns.root / rcp.PACKAGE_JSON).write_text('{"name": "tally", "version": "1.0.0"}\n',
                                            encoding="utf-8")
    _git(ns.root, "add", "-A")
    _git(ns.root, "commit", "-qm", "the key is back")
    rcp.approve(ns.root, commit=_git(ns.root, "rev-parse", "develop"))
    answer = _run(ns)
    assert answer["state"] == "published", answer


def test_paths_through_a_symbolic_link_are_refused(tmp_path):
    """WR-release-18: a version file, or the change log, reached through a
    committed symbolic link is refused with M-FILE before any write, and
    the file outside the project is not touched."""
    ns = rcp.make(tmp_path)
    root = ns.root
    outside = tmp_path / "outside-the-project"
    outside.mkdir()
    (outside / "package.json").write_text('{"version": "untouched"}\n',
                                          encoding="utf-8")
    link = root / "linked"
    link.symlink_to(outside)
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "a link outside the project")
    from ._repo import set_keys

    set_keys(root, "release", version_files=[
        {"path": "linked/package.json", "key": "version"},
    ])
    rcp.approve(root, commit=_git(root, "rev-parse", "develop"))
    answer = _run(ns)
    assert not answer["ok"], answer
    assert "symbolic link" in answer["error"], answer
    assert not rcp.closure(root), "the approval was written under the fault"
    assert '{"version": "untouched"}' in (outside / "package.json").read_text(
        encoding="utf-8")
    # the change log is guarded the same way, before any write too
    set_keys(root, "release", version_files=[
        {"path": rcp.PACKAGE_JSON, "key": "version"},
    ], changelog="linked/CHANGE LOG.md")
    rcp.approve(root, commit=_git(root, "rev-parse", "develop"))
    answer = _run(ns)
    assert not answer["ok"], answer
    assert "symbolic link" in answer["error"], answer
    assert not rcp.closure(root), "the approval was written under the fault"
    assert not (outside / "CHANGE LOG.md").exists()


def test_tree_path_refuses_a_link_inside_the_detached_tree(tmp_path):
    """WR-release-18: ``_tree_path`` alone — a symbolic link made inside the
    detached tree refuses a path that crosses it, and a path that resolves
    outside the tree; a plain path answers the tree's own."""
    tree = tmp_path / "tree"
    (tree / "sub").mkdir(parents=True)
    (tree / "sub" / "real.json").write_text("{}", encoding="utf-8")
    (tree / "sub" / "link.json").symlink_to(tree / "sub" / "real.json")
    assert RL._tree_path(tree, "sub/real.json") == tree / "sub" / "real.json"
    with pytest.raises(RL._files.ReleaseFileError) as inside:
        RL._tree_path(tree, "sub/link.json")
    assert "symbolic link" in inside.value.message
    with pytest.raises(RL._files.ReleaseFileError) as relative:
        RL._tree_path(tree, "../outside.json")
    assert "relative path" in relative.value.message


def test_work_branch_removed_only_when_the_target_holds_the_release(tmp_path,
                                                                   monkeypatch):
    """5.3: ``W`` is removed only when the target holds the release
    (WR-release-11, the w-removed-without-r break)."""
    from vsdd.config import load as _load
    from vsdd.gates import release as release_mod

    ns = rcp.make(tmp_path)

    def boom(name):
        if name == "published_keys":
            raise KeyboardInterrupt("killed at published_keys")

    release_mod._point.replace(boom)
    with pytest.raises(KeyboardInterrupt):
        _run(ns)
    release_mod._point.replace(lambda name: None)
    ctx = rcp.job_of(ns.root, ns.run, ns.cycle)
    rel = release_mod.Rel(ctx=ctx, config=_load(ns.root / ".factory"
                                                / "factory.toml"),
                          cycle=ns.cycle, run_id=ns.run, session="s")
    assert _git(ns.root, "rev-parse", "refs/heads/release-1.3.0")
    # a target that does not hold the release: the branch stands
    _git(ns.root, "branch", "stranger", ns.head)
    monkeypatch.setattr(release_mod, "_target_of_safe",
                        lambda rel: ("stranger", _git(ns.root, "rev-parse",
                                                      "stranger")))
    release_mod.part_published(rel)
    assert _git(ns.root, "rev-parse", "refs/heads/release-1.3.0")
    # the target holds the release: the branch is removed
    monkeypatch.setattr(release_mod, "_target_of_safe",
                        lambda rel: ("develop", _git(ns.root, "rev-parse",
                                                     "develop")))
    release_mod.part_published(rel)
    code = subprocess.run(["git", "show-ref", "--verify", "--quiet",
                           "refs/heads/release-1.3.0"],
                          cwd=ns.root).returncode
    assert code == 1
