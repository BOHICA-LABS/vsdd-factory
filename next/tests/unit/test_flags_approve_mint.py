"""The cleanup story's id inside a sync (plan widen/wave-5/
flags-approve.md 1.4 row 4, 3.2, 5.2; RR P3, T-MINT): two clones mint from
one fetched tree — the pre-receive hook holds the first push, B's, until
A's command is done — a lost answer is recovered by the digest of
``values``, the refusal of a mint is the line
``finding <key>: <error> <remedy>``, the claim another clone holds answers
M-HELD, and team use off is the mount's mint. A refusal test first runs its
input accepted."""

from __future__ import annotations

import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

import pytest

from .test_flags_approve_decide import BIN_VSDD, _pair as _flags_pair
from .test_flags_lifecycle_rm import _store_sweep

CYCLE = "c-1"


def _git(root, *args, check=True):
    done = subprocess.run(["git", "-C", str(root), *args], check=check,
                          capture_output=True, text=True)
    return done.stdout.strip()


def _finding(root):
    """The real flags check's ``remove-due`` finding for the fixture's flag."""
    from tests.unit.flags_jobs_project import make_scope
    from vsdd.flags import tree_checks as TC

    head = _git(root, "rev-parse", "HEAD")
    scope = make_scope(root, gate="sweep", head=head)
    outcome = TC.measure(scope)
    due = [f for f in outcome.findings
           if str(f.get("spec_ref", "")).startswith("remove-due")]
    assert due, outcome.findings
    return due[0]


def _publish(root, ident: str) -> None:
    """The closing sync of a settle: the record alone, carried and pushed."""
    from vsdd.state.sync import _decision_record_path, sync as run_sync

    answer = run_sync(root, "decide",
                      paths=(_decision_record_path(root, ident),))
    assert answer["ok"] is True, answer


def _ready_pair(tmp_path, monkeypatch):
    """The pair of ``fa``'s builder, with the removal decision approved and
    published and the run's sweep data stored: ``LC.cleanup`` writes the
    cleanup story through the mint. The take budget is fresh for every test
    (ORCH-159). The pair's pending state is flushed before the first test
    patches or races a push, so a mint's own opening sync pushes nothing."""
    from vsdd.state import claims
    from vsdd.state import decisions as DEC

    monkeypatch.setattr(claims, "_budget_until", 0.0)
    ns = _flags_pair(tmp_path)
    DEC.settle_decision(ns.origin, "merge.flag-removeme", "approve", {}, "",
                        "", person="Ada origin", clone="origin")
    _publish(ns.origin, "merge.flag-removeme")
    ns.finding = _finding(ns.origin)
    _store_sweep(ns.origin, "run-1", [ns.finding])
    from vsdd.state.sync import sync as run_sync

    flushed = run_sync(ns.origin, "sync")
    assert flushed["ok"] is True, flushed
    return ns


def _story_text(ident: str) -> str:
    return "\n".join([
        "---", f"id: {ident}", 'title: "Minted"', "status: draft",
        'cycle: "c-1"', "kind: fix", "priority: P1", "criticality: medium",
        "contracts: []", "---", "", "## Acceptance criteria", "",
        "### AC-1 (BC-1.00.001)", "", "Works.", "",
    ]) + "\n"


def _remote_files(ns, subtree: str) -> list[str]:
    from vsdd.state.mount import STATE_BRANCH

    raw = _git(ns.bare, "ls-tree", "-r", "--name-only",
               f"refs/heads/{STATE_BRANCH}", "--", subtree, check=False)
    return [one for one in raw.splitlines() if one]


def _remote_head(ns) -> str:
    """The bare's state-branch head: what a refused or lost push leaves."""
    from vsdd.state.mount import STATE_BRANCH

    return _git(ns.bare, "rev-parse", "--verify", "--quiet",
                f"refs/heads/{STATE_BRANCH}")


def _remote_show(ns, path: str) -> str:
    from vsdd.state.mount import STATE_BRANCH

    return _git(ns.bare, "show", f"refs/heads/{STATE_BRANCH}:{path}")


def _added_files(root, commit: str) -> list[str]:
    """The paths the commit adds, as the mount's git names them."""
    raw = _git(root / ".factory", "diff-tree", "-r", "--no-commit-id",
               "--name-only", "--diff-filter=A", "-z", commit)
    return [one for one in raw.split("\0") if one]


def _bin_env(root) -> dict:
    parts = ["/usr/local/bin", "/usr/bin", "/bin"]
    for tool in (shutil.which("uv"), sys.executable):
        if tool:
            parent = str(Path(tool).parent)
            if parent not in parts:
                parts.insert(0, parent)
    return {"PATH": ":".join(parts), "PYTHONDONTWRITEBYTECODE": "1",
            "HOME": str(Path(root).parent)}


def _spawn_new_fix(root):
    """``vsdd story new-fix --maintain`` as its own process: spawned, not
    waited, so the test can interleave the other clone's mint. The call
    takes a fresh caller marker (a caller's marker serves one call)."""
    from tests.unit.story_ready import write_caller

    env = _bin_env(root)
    env["VSDD_CALLER"] = write_caller(root)
    return subprocess.Popen(
        [str(BIN_VSDD), "-C", str(root), "story", "new-fix", "--maintain",
         "--run", "run-1"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        stdin=subprocess.DEVNULL, text=True, env=env)


def _await_arrivals(log: Path, count: int, *, timeout: float = 60.0) -> None:
    """Until the pre-receive hook has logged ``count`` arrivals, or
    ``AssertionError``: a file the child writes is waited on with a limit,
    never on a sleep alone."""
    deadline = time.monotonic() + timeout
    seen = ""
    while time.monotonic() < deadline:
        try:
            seen = log.read_text(encoding="utf-8")
        except FileNotFoundError:
            seen = ""
        if len([one for one in seen.splitlines() if one.strip()]) >= count:
            return
        time.sleep(0.05)
    raise AssertionError(f"the hook logged {seen!r}, wanted {count} arrivals")


# ------------------------------------------------------------ fm::two_clones


def test_two_clones(tmp_path, monkeypatch):
    """fm::two_clones — row 4: A's ``vsdd story new-fix --maintain`` writes
    the cleanup story inside a sync while B mints a fix story from the same
    fetched tree: two ids, each file once on the remote, and the clone that
    lost the race renders a second time and takes the next number. The
    pre-receive hook holds B's first push until A's command is done."""
    from tests.unit._team_sync import hook
    from vsdd.state import cycles, minting as MT, runs
    from vsdd.state.cycles import cycle_write
    from vsdd.state.runs import run_path
    from vsdd.state.store import write_record
    from vsdd.state.sync import sync as run_sync

    ns = _ready_pair(tmp_path, monkeypatch)
    root = ns.origin
    # the command serves a maintenance run where no product cycle is open:
    # the pair's two cycles close, a maintenance cycle stands open for the
    # command to join, and the run record rides no cycle
    for one in cycles.cycles_open(root):
        cycles.cycle_close(root, str(one.get("id", "")), version="1")
    cycle_write(root, {"id": "m-open", "kind": "maintenance",
                       "title": "Maintenance", "route": "standard",
                       "opened": "2026-12-04T08:00:00Z", "baseline": "",
                       "request": "brief"})
    record = runs.run_read(root, "run-1")
    record["cycle"] = ""
    write_record(run_path(root, "run-1"), record, cap=None,
                 schema="run-record")
    flushed = run_sync(root, "sync")
    assert flushed["ok"] is True, flushed

    # the hook holds the FIRST push only — B's story, whose sync and
    # next_id ran before A started; every later push (A's, then B's
    # retried one) passes
    marker = tmp_path / "hold-pushes"
    marker.write_text("hold", encoding="utf-8")
    arrivals = tmp_path / "arrivals.log"
    hook(ns.bare, "pre-receive",
         f"echo arrived >> {arrivals}\n"
         f"if [ \"$(wc -l < {arrivals})\" -le 1 ]; then\n"
         f"  while [ -f {marker} ]; do sleep 0.05; done\n"
         "fi\n")

    # B mints from the same fetched tree, in a thread of its own
    rendered = []
    answers = []

    def render(ident: str):
        rendered.append(ident)
        from vsdd.state.artifacts import path_for

        _kind, rel = path_for(ident)
        return rel, _story_text(ident).encode("utf-8")

    def b_mint():
        answers.append(MT.mint(ns.clone, "story", "0", {"title": "B's fix"},
                               render, run="run-2"))

    thread = threading.Thread(target=b_mint, daemon=True)
    thread.start()
    _await_arrivals(arrivals, 1)  # B's push, held after its sync and number

    proc = _spawn_new_fix(ns.origin)  # A: the same number, unheld
    _await_arrivals(arrivals, 2)  # A's mint push is through the gate
    outs, errs = proc.communicate(timeout=180)
    assert proc.returncode == 0, errs + outs
    marker.unlink()  # A's command is done: release B's push
    thread.join(timeout=120)
    assert not answers[0].get("error"), answers[0]
    assert answers[0]["ok"] is True and answers[0]["state"] == "minted", answers
    ident_b = answers[0]["id"]

    remote = _remote_files(ns, "stories")
    a_files = [one for one in remote if "flag: removeme" in _remote_show(ns, one)]
    b_files = [one for one in remote if 'title: "Minted"' in _remote_show(ns, one)]
    assert len(a_files) == 1 and len(b_files) == 1, remote
    ident_a = a_files[0].rsplit("/", 1)[-1][: -len(".md")]
    assert ident_a != ident_b, "two mints give two ids"
    # B's first number is the one both took from the one fetched tree; the
    # race cost B a round, and its final id is its last render's
    assert rendered[0] == "S-0.01", rendered
    assert ident_b == rendered[-1], (rendered, ident_b)
    # the claim of the fix round, asserted: B rendered twice, and its first
    # render is the id A's command took and claimed
    assert len(rendered) == 2 and ident_a == rendered[0], (rendered, ident_a)


# ------------------------------------------------------------------ fm::off


def test_off(tmp_path):
    """fm::off — team use off: ``MT.mint`` answers ``off`` and the stage-1
    mint in the mount writes the story; the caller admits it."""
    from tests.unit import flags_jobs_project as F
    from tests.unit.test_flags_lifecycle_rm import (_due, _removal,
                                                    _removal_flag_config)
    from vsdd.flags import lifecycle as LC
    from vsdd.state import minting as MT

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "auto")  # ready with no decision asked
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])
    assert MT.on(t.root) is False
    answer = MT.mint(t.root, "story", "0",
                     {"source": finding["key"], "flag": "removeme",
                      "cycle": CYCLE},
                     lambda ident: _render_story(t.root, ident, finding),
                     run="run-1")
    assert answer["ok"] is False and answer["state"] == "off", answer

    units, lines = LC.cleanup(t.root, cycle=CYCLE, run="run-1", finding=finding)
    assert units and lines == [], units
    story = _story_path(t.root, "removeme")
    assert story is not None and story.exists()


def _render_story(root, ident: str, finding):
    from vsdd.state.artifacts import path_for

    from vsdd.flags import lifecycle as LC

    _kind, rel = path_for(ident)
    return rel, LC._cleanup_text(ident, CYCLE, "removeme", finding,
                                 "").encode("utf-8")


def _story_path(root, key: str):
    hits = sorted((root / ".factory" / "stories").rglob("*.md")) \
        if (root / ".factory" / "stories").is_dir() else []
    return next((path for path in hits
                 if f"Remove flag {key}" in path.read_text(encoding="utf-8")),
                None)


# --------------------------------------------------------- the render window


def test_render_window_race(tmp_path, monkeypatch):
    """fm — WR-flags-approve-2's window: B's whole mint runs inside A's
    render, so B's push lands between A's sync and A's push's first
    listing; A's mint answers lost_race, renders a second time, and both
    files reach the remote once."""
    from vsdd.flags import lifecycle as LC
    from vsdd.state import minting as MT

    ns = _ready_pair(tmp_path, monkeypatch)
    b_answer = []
    rendered = []

    def b_render(ident: str):
        from vsdd.state.artifacts import path_for

        _kind, rel = path_for(ident)
        return rel, _story_text(ident).encode("utf-8")

    def render(ident: str):
        rendered.append(ident)
        if len(rendered) == 1:
            # B's whole mint: its push lands while A is still rendering,
            # before A's push_commit lists the remote
            b_answer.append(MT.mint(ns.clone, "story", "0",
                                    {"title": "B's fix"}, b_render,
                                    run="run-2"))
            assert b_answer[0]["ok"] is True, b_answer[0]
        from vsdd.state.artifacts import path_for

        _kind, rel = path_for(ident)
        text = LC._cleanup_text(ident, CYCLE, "removeme", ns.finding, "")
        return rel, text.encode("utf-8")

    answer = MT.mint(ns.origin, "story", "0",
                     {"source": ns.finding["key"], "flag": "removeme",
                      "cycle": CYCLE}, render, run="run-1")
    assert answer["ok"] is True and answer["state"] == "minted", answer
    assert b_answer and b_answer[0]["ok"] is True, b_answer
    assert len(rendered) == 2, rendered  # A lost the race and rendered again
    remote = _remote_files(ns, "stories")
    assert sum(1 for one in remote if answer["id"] in one) == 1, remote
    assert sum(1 for one in remote if b_answer[0]["id"] in one) == 1, remote
    assert answer["id"] != b_answer[0]["id"], rendered


# ---------------------------------------------------------------- fm::refused


def test_refused(tmp_path, monkeypatch):
    """fm::refused — 3.2's third row and 5.1's last row: a render that
    refuses, a busy mint and an offline remote are each the line
    ``finding <key>: <error> <remedy>``, no story, nothing admitted, the
    remote unchanged; then the remedy — the remote back — and the same act
    passes."""
    from vsdd.flags import lifecycle as LC
    from vsdd.state import claims

    ns = _ready_pair(tmp_path, monkeypatch)
    root = ns.origin
    head_before = _remote_head(ns)

    # the render refuses: the line, no story
    def boom(*a, **kw):
        raise ValueError("the render refuses")

    monkeypatch.setattr(LC, "_cleanup_text", boom)
    units, lines = LC.cleanup(root, cycle=CYCLE, run="run-1",
                              finding=ns.finding)
    assert units == [] and len(lines) == 1, lines
    assert lines[0].startswith(f"finding {ns.finding['key']}: "), lines
    assert "the render refuses" in lines[0]
    assert _story_path(root, "removeme") is None, "no story written"
    assert _remote_head(ns) == head_before, "a refused mint pushes nothing"
    monkeypatch.undo()
    # the undo put back the take's deadline as it stood before this test,
    # an earlier test file's (ORCH-824): it starts anew, as in _ready_pair
    monkeypatch.setattr(claims, "_budget_until", 0.0)

    # busy: five rounds each lose the race; the line again
    from vsdd.state import sync_push

    def lost(root, commit, *, built_on, remote, timeout):
        return {"verdict": "lost_race", "remote_head": built_on, "error": ""}

    monkeypatch.setattr(sync_push, "push_commit", lost)
    units, lines = LC.cleanup(root, cycle=CYCLE, run="run-1",
                              finding=ns.finding)
    assert units == [] and len(lines) == 1, lines
    assert "lost to other clones" in lines[0], lines
    assert _story_path(root, "removeme") is None
    assert _remote_head(ns) == head_before
    monkeypatch.undo()
    monkeypatch.setattr(claims, "_budget_until", 0.0)  # anew, as above

    # offline: the remote gone, the line; then the remedy — the remote
    # back — and the same act passes
    gone = ns.bare.parent / (ns.bare.name + f"-away-{uuid.uuid4().hex[:6]}")
    ns.bare.rename(gone)
    try:
        units, lines = LC.cleanup(root, cycle=CYCLE, run="run-1",
                                  finding=ns.finding)
    finally:
        gone.rename(ns.bare)
    assert units == [] and len(lines) == 1, lines
    assert lines[0].startswith(f"finding {ns.finding['key']}: "), lines
    assert _remote_head(ns) == head_before

    units, lines = LC.cleanup(root, cycle=CYCLE, run="run-1",
                              finding=ns.finding)
    assert units and lines == [], lines
    story = _story_path(root, "removeme")
    assert story is not None
    assert _remote_head(ns) != head_before, "the story is on the remote"


# ------------------------------------------------------------------ fm::lost


def test_lost(tmp_path, monkeypatch):
    """fm::lost — 5.2: a push whose answer is lost leaves the commit and its
    request in ``sync.unknown``; the next mint of the same request is
    ``recovered`` — the same id, the file in the mount; a clean run's
    ``_write_cleanup`` takes the recovered id. The interception answers
    unknown for the story's commit alone."""
    from vsdd.flags import lifecycle as LC
    from vsdd.state import minting as MT
    from vsdd.state import sync_push
    from vsdd.state.clone import clone_read

    ns = _ready_pair(tmp_path, monkeypatch)
    root = ns.origin

    real_push = sync_push.push_commit

    def pushing_then_unknown(r, commit, *, built_on, remote, timeout):
        done = real_push(r, commit, built_on=built_on, remote=remote,
                         timeout=timeout)
        if done["verdict"] != "accepted":
            return done
        added = _added_files(r, commit)
        if len(added) == 1 and added[0].startswith("stories/"):
            return {"verdict": "unknown", "remote_head": done["remote_head"],
                    "error": "the answer was lost"}
        return done

    monkeypatch.setattr(sync_push, "push_commit", pushing_then_unknown)

    real_mint = MT.mint
    mints = []

    def spying(r, kind, group, values, render, *, run=""):
        out = real_mint(r, kind, group, values, render, run=run)
        mints.append(out)
        return out

    monkeypatch.setattr(MT, "mint", spying)

    with pytest.raises(Exception) as excinfo:
        LC._write_cleanup(root, cycle=CYCLE, run="run-1", key="removeme",
                          finding=ns.finding, repo="")
    assert "vsdd sync" in str(excinfo.value), str(excinfo.value)
    first = mints[-1]
    assert first["state"] == "unpushed" and first["id"] == "", first
    commit = first["commit"]
    assert commit, first
    added = _added_files(root, commit)
    assert len(added) == 1 and added[0].startswith("stories/"), (commit, added)
    digest = MT.request_digest(
        "story", {"source": ns.finding["key"], "flag": "removeme",
                  "cycle": CYCLE})
    unknown = ((clone_read(root).get("sync") or {}).get("unknown") or [])
    assert [one.get("request") for one in unknown] == [digest], unknown
    assert [one.get("commit") for one in unknown] == [commit], unknown

    # the remedy, then the same request again: recovered, the same id
    from vsdd.state.sync import sync as run_sync

    answer = run_sync(root, "sync")
    assert answer["ok"] is True, answer
    ident = LC._write_cleanup(root, cycle=CYCLE, run="run-1",
                              key="removeme", finding=ns.finding, repo="")
    assert mints[-1]["state"] == "recovered", mints[-1]
    assert mints[-1]["id"] == ident, mints[-1]
    remote = _remote_files(ns, "stories")
    assert sum(1 for one in remote if ident in one) == 1, (ident, remote)
    story = _story_path(root, "removeme")
    assert story is not None and ident in story.name


# ------------------------------------------------------------- fm::claim_held


def test_claim_held(tmp_path, monkeypatch):
    """fm::claim_held — RR L2: the story written and admitted, B then holds
    its claim, A's next new-fix answers the line with M-HELD, whose remedy
    names ``vsdd claim release``."""
    from tests.unit._team_claims import catch_up
    from vsdd.delivery import newfix
    from vsdd.flags import lifecycle as LC

    ns = _ready_pair(tmp_path, monkeypatch)
    root = ns.origin
    units, lines = LC.cleanup(root, cycle=CYCLE, run="run-1",
                              finding=ns.finding)
    assert units and lines == [], lines
    ident = units[0]["id"]

    # B takes the claim of the minted story: A's admission holds it, and
    # the remedy M-HELD names for a gone or agreeing holder is the person's
    # takeover, `vsdd claim take`, run here as the person runs it
    catch_up(ns.clone)
    from tests.unit._team_claims import person

    code, output = person(ns.clone, "claim", "take", f"story.{ident}",
                          "--cycle", CYCLE)
    assert code == 0, output

    # A's next run: the opening sync brings B's claim in, the draft is
    # found, and the admission answers M-HELD
    catch_up(root)
    units, lines, _limit = newfix._serve(root, CYCLE, "run-1", "origin",
                                         [ns.finding], maintain=True)
    assert units == [] and len(lines) == 1, lines
    assert "is held on another clone" in lines[0], lines
    assert "vsdd claim release" in lines[0], lines
