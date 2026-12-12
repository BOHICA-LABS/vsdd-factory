"""The judgement of a story branch at a push (plan 3.3, ``br``): the table of
:func:`vsdd.delivery.branch.bring_in` on real clones; the blocks; the proof
of 5.3; the store faults of 5.1; the remote-budget reader :func:`left`; the
kill points of 5.2; the remedies M-BLOCKED names.

Every test builds the triple of 1.4 on ``delivery_pr_fixtures``: a project
whose story is admitted, a bare repository as the remote ``up``, and the
commits a teammate pushes planted in the bare repository as a push from
another clone would plant them (the pattern of ``tu``). T-NEVER is held by
:func:`test_ff` and by the merge and put-back
cases: each hand commit's id stays on the branch afterwards.
"""

from __future__ import annotations

import subprocess
import threading
from pathlib import Path

import pytest

from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_pr_fixtures as fp
from tests.unit.test_delivery_pr_update import _git, _ctx
from vsdd.delivery import branch, checks, remote
from vsdd.state.cycles import closure_update, closure_path

STORY = fp.STORY

# A teammate's author line with a non-ASCII name and a tab inside (5.1).
TEAMMATE_NAME = "Zoë\t Bridge"


def _fake_id(nibble: str = "a") -> str:
    return nibble * 40


def _set_pushed(world, head: str) -> None:
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {}).update({"pushed": head}))


def _hand_commits(world) -> list:
    delivery = fx.closure_of(world.root, world.story).get("delivery") or {}
    return list(delivery.get("hand_commits") or [])


def _pushed_of(world) -> str:
    delivery = fx.closure_of(world.root, world.story).get("delivery") or {}
    return str(delivery.get("pushed", ""))


def _branch_head(world) -> str:
    """The live L: the story worktree's head, else the branch's."""
    out = subprocess.run(
        ["git", "-C", str(world.tree), "rev-parse", "HEAD"],
        capture_output=True, text=True)
    if out.returncode == 0:
        return out.stdout.strip()
    return _git(world, "rev-parse", f"refs/heads/story/{STORY}").strip()


def _teammate_commit(world, parents: list, message: str = "a teammate's commit") -> str:
    """A commit built in the bare repository and pushed there, as a push
    from another clone would make it exist there and nowhere else."""
    argv = ["-C", str(world.bare), "-c", f"user.name={TEAMMATE_NAME}",
            "-c", "user.email=t@example.com", "commit-tree",
            _git(world, "-C", str(world.bare), "rev-parse", "HEAD^{tree}").strip()]
    for parent in parents:
        argv += ["-p", parent]
    made = _git(world, *argv).strip()
    _plant(world, made)
    return made


def _remote_head(world) -> str:
    """The remote branch's head, as the last listing brought it."""
    return _git(world, "-C", str(world.bare),
                "rev-parse", f"refs/heads/story/{STORY}").strip()


def _plant(world, identifier: str) -> None:
    _git(world, "-C", str(world.bare), "update-ref", f"refs/heads/story/{STORY}",
         identifier)


def _bring(world, *, fetched: str, cycle=None, target: str = "develop") -> branch.Arrival:
    # the caller fetched first (T-BRANCH's runs cell): the objects the fetch
    # brought are what the table reads
    _git(world, "fetch", "-q", "up")
    return branch.bring_in(
        world.root, cycle or world.cycle, world.story,
        remote="up", fetched=fetched, target=target,
    )


def ANY_AUTHOR(identifier: str) -> str:
    return f"{TEAMMATE_NAME} <t@example.com>"


# ------------------------------------------------------------------- the table ---


@pytest.fixture()
def world(tmp_path, monkeypatch):
    built = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _git(built, "push", "-q", "up", f"story/{STORY}")
    return built


def test_table(world):
    """3.3 on real clones, the rows of `RT` T3's worked example, in order:
    `same`, `recorded`, forward, a merge, `put_back`, `drop`, `replaced`,
    `unheld` — and first match: with no R the table answers from rows 1 and 2
    alone, and row 3 never moves the branch."""
    base = world.head
    # a, a, a: same
    arrival = _bring(world, fetched=base)
    assert arrival.state == "same", arrival.detail
    # a, a-b, a-b: recorded (the remote holds what this clone lacks; L is on
    # the remote's line)
    _set_pushed(world, base)
    theirs = _teammate_commit(world, [base])
    _git(world, "fetch", "-q", "up")
    _plant(world, theirs)
    _git(world, "-C", str(world.tree), "checkout", "-q", "--detach", theirs)
    arrival = _bring(world, fetched=theirs)
    assert arrival.state == "recorded", arrival.detail
    assert _pushed_of(world) == theirs
    # reset: the branch back at `a`, the pushed record forgotten
    _plant(world, base)
    _git(world, "-C", str(world.tree), "checkout", "-q", "--detach", base)
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {}).pop("pushed"))
    # a, a, a-c: forward (row 7)
    forward = _teammate_commit(world, [base])
    arrival = _bring(world, fetched=forward)
    assert arrival.state == "brought_in", arrival.detail
    assert [commit for commit, _ in arrival.commits] == [forward]
    assert _branch_head(world) == forward
    assert _hand_commits(world) == [{"commit": forward, "author": ANY_AUTHOR(forward)}]
    # the id stays on the branch (T-NEVER)
    assert _on_branch(world, forward)

    # a, a-b, a-c: a merge brings the second hand commit in (row 8)
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "our work")
    ours = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    second = _teammate_commit(world, [forward])
    arrival = _bring(world, fetched=second)
    assert arrival.state == "brought_in", arrival.detail
    assert [commit for commit, _ in arrival.commits] == [second]
    assert _on_branch(world, second) and _on_branch(world, ours)

    # a, a, x: replaced (row 10's sibling: the remote holds neither P nor L)
    stranger = _teammate_commit(world, [])
    arrival = _bring(world, fetched=stranger)
    assert arrival.state == "replaced", arrival.detail

    # P not held, no R: unheld (rows 1 and 2)
    ghost = _fake_id("b")
    _set_pushed(world, ghost)
    arrival = _bring(world, fetched="")
    assert arrival.state == "unheld", arrival.detail
    assert "git push up story/" in arrival.detail
    _set_pushed(world, "")

    # P holds L and is not L, no R: rows 1 and 2 answer `nothing` — the
    # table's first match stops there, and row 3 moves no branch.
    moved = _teammate_commit(world, [base])
    _set_pushed(world, moved)
    _git(world, "-C", str(world.tree), "checkout", "-q", "--detach", base)
    arrival = _bring(world, fetched="")
    assert arrival.state == "nothing", arrival.detail
    assert _branch_head(world) == base


def test_table_unheld_without_a_local_branch(world):
    """3.3, first match (``br:table``): no R, no local branch and a ``pushed``
    the remote record cannot be read at is `unheld` with its remedy — row 3
    does not run to make the branch at a head nobody can read."""
    _git(world, "-C", str(world.tree), "checkout", "-q", "--detach", world.head)
    _git(world, "worktree", "remove", "--force", str(world.tree))
    _git(world, "branch", "-D", f"story/{STORY}")
    ghost = _fake_id("b")
    _set_pushed(world, ghost)
    arrival = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                              fetched="", target="develop")
    assert arrival.state == "unheld", arrival.detail
    assert "git push" in arrival.detail
    # nothing was made and nothing moved
    assert _ref_of(world, f"refs/heads/story/{STORY}") == ""


def _ref_of(world, ref: str) -> str:
    out = subprocess.run(["git", "-C", str(world.root), "rev-parse", "--verify", ref],
                         capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else ""


def _on_branch(world, identifier: str) -> bool:
    listing = _git(world, "-C", str(world.tree), "rev-list", "HEAD").splitlines()
    return identifier in listing


def _hand_ids(world) -> list:
    return [str(one.get("commit", "")) for one in _hand_commits(world)]


def _typed_remedy(detail: str) -> str:
    """The remedy line of an M-BLOCKED detail, as the person types it."""
    typed = detail.split("Nothing was merged or pushed. ", 1)[1]
    return typed.split(", then run the story again", 1)[0]


def _run_typed(command: str, cwd) -> None:
    """A remedy line run as typed, in ``cwd``; it must succeed."""
    import shlex

    out = subprocess.run(shlex.split(command), cwd=str(cwd), capture_output=True,
                         text=True)
    assert out.returncode == 0, (command, out.stdout, out.stderr)


def test_replaced_requires_both_sides_strangers(world):
    """Row 10: the remote's head holds neither ``pushed`` nor ``L`` when both
    stand: the branch was replaced there."""
    base = world.head
    ours = _teammate_commit(world, [base], "our rebase")
    _git(world, "fetch", "-q", "up")
    theirs = _teammate_commit(world, [], "a replaced branch")
    _git(world, "fetch", "-q", "up")
    _git(world, "-C", str(world.tree), "checkout", "-q", "--detach", ours)
    _set_pushed(world, base)
    arrival = _bring(world, fetched=theirs)
    assert arrival.state == "replaced", arrival.detail
    assert _branch_head(world) == ours  # nothing moved


def test_names(world):
    """5.1, ``br:names``: an author with a tab and a non-ASCII letter is read
    with ``-z`` and shown only; a branch id with an accent rides through the
    closure."""
    base = world.head
    forward = _teammate_commit(world, [base])
    arrival = _bring(world, fetched=forward)
    assert arrival.state == "brought_in", arrival.detail
    author = _hand_commits(world)[0]["author"]
    assert "Zoë" in author and "\t" in author


def test_unmeasured(world, monkeypatch):
    """5.1: a fault inside the table is `unmeasured`, M-BLOCKED's frame with
    its remedy and the fault in the detail."""
    from vsdd.state import commits as commits_mod

    base = world.head
    forward = _teammate_commit(world, [base])
    _set_pushed(world, base)

    def broken_contains(run_git, base_, inner, outer):
        raise RuntimeError("the ancestry test fell over")

    monkeypatch.setattr(commits_mod, "contains", broken_contains)
    arrival = _bring(world, fetched=forward)
    assert arrival.state == "unmeasured", arrival.detail
    assert "fell over" in arrival.detail
    # the fault row goes out through _blocked, with M-BLOCKED's frame and
    # the unmeasured remedy (WR-team-delivery-a-8)
    assert "Nothing was merged or pushed" in arrival.detail
    assert "git fetch --unshallow" in arrival.detail


def test_blocked(world):
    """5.1 (``br:blocked``): every blocked answer carries M-BLOCKED's frame —
    the cause, the commits with their authors, "Nothing was merged or
    pushed" and the remedy — and the branch stands where it was."""
    base = world.head
    _set_pushed(world, base)
    # replaced, with the commits that arrived named
    ours = _teammate_commit(world, [base], "our second")
    _git(world, "fetch", "-q", "up")
    theirs = _teammate_commit(world, [], "a replaced branch")
    _git(world, "fetch", "-q", "up")
    _git(world, "-C", str(world.tree), "checkout", "-q", "--detach", ours)
    arrival = _bring(world, fetched=theirs)
    assert arrival.state == "replaced", arrival.detail
    assert "Nothing was merged or pushed" in arrival.detail
    assert theirs[:12] in arrival.detail and "Zoë" in arrival.detail
    assert "run the story again" in arrival.detail
    assert _branch_head(world) == ours
    # unheld, no commit to name: the frame says so
    _set_pushed(world, _fake_id("c"))
    arrival = _bring(world, fetched="")
    assert arrival.state == "unheld", arrival.detail
    assert "Nothing was merged or pushed" in arrival.detail
    assert _branch_head(world) == ours


def test_store(world, monkeypatch):
    """5.1, ``br:store``: a corrupt closure, a busy store and a closure over
    its cap each block before any git write, with the store's line."""
    from vsdd.state import gitrun

    base = world.head
    forward = _teammate_commit(world, [base])
    _set_pushed(world, base)
    writes = ("branch", "update-ref", "merge", "reset", "checkout")

    def watch(cwd, *args, **kw):
        if args:
            assert args[0] not in writes, f"a git write ran: {args[0]}"
        return real(cwd, *args, **kw)

    real = gitrun.git
    monkeypatch.setattr(gitrun, "git", watch)

    # a corrupt closure: the store's read refuses with its own line, and the
    # remedy is the store's, never the unshallow fetch of row 11
    # (WR-team-delivery-a-C1-2)
    path = closure_path(world.root, world.cycle, "story", world.story)
    original = path.read_text(encoding="utf-8")
    path.write_text("{ not json", encoding="utf-8")
    try:
        arrival = _bring(world, fetched=forward)
        assert arrival.state == "unmeasured", arrival.detail
        assert "does not parse" in arrival.detail, arrival.detail
        assert "--unshallow" not in arrival.detail, arrival.detail
        assert "repair it" in arrival.detail, arrival.detail
    finally:
        path.write_text(original, encoding="utf-8")

    # a busy store: another thread holds the store's write lock until the
    # test is done with the bring-in, and the bring-in answers the store's
    # own line (nothing blocks, nothing runs)
    def hold_lock(hold_until, release):
        from vsdd.state.store import locked

        with locked(world.root, "flush.lock", wait=0.0):
            hold_until.set()
            release.wait(30.0)

    hold_until = threading.Event()
    release = threading.Event()
    holder = threading.Thread(target=hold_lock, args=(hold_until, release))
    holder.start()
    try:
        assert hold_until.wait(5.0), "the lock was never taken"
        arrival = _bring(world, fetched=forward)
        assert arrival.state == "unmeasured", arrival.detail
        assert "held by another process" in arrival.detail, arrival.detail
        assert "--unshallow" not in arrival.detail, arrival.detail
        assert "when it is free" in arrival.detail, arrival.detail
    finally:
        release.set()
        holder.join(timeout=30.0)
    monkeypatch.undo()

    # over its cap with the commits: the store refuses the hand-commits
    # write, the first write of 5.2's order, before any git write
    import vsdd.state.cycles as cycles

    monkeypatch.setattr(gitrun, "git", watch)
    monkeypatch.setattr(cycles, "CLOSURE_CAP", 40)
    try:
        arrival = _bring(world, fetched=forward)
    finally:
        monkeypatch.undo()
    assert arrival.state == "unmeasured", arrival.detail
    assert "cap" in arrival.detail, arrival.detail
    assert "--unshallow" not in arrival.detail, arrival.detail
    assert _pushed_of(world) != forward, _pushed_of(world)
    assert _branch_head(world) == base, _branch_head(world)


def test_hotfix_beside_the_product_cycle_reads_its_own_record(world):
    """widen-team-delivery-r2-C2-3: a hotfix cycle open beside the product
    cycle, the story admitted in both (the world of
    test_survey_build_frames.py): the table reads the record of the cycle
    its caller names, so ``bring_in`` answers a state of the table — here
    `same` — and never the ambiguity refusal (`has closure records in`),
    whose remedy repairs a record that is not broken and runs the story
    again twice."""
    from vsdd.state.cycles import cycle_write

    hotfix = "hotfix-1.2.1"
    cycle_write(world.root, {
        "id": hotfix, "kind": "hotfix", "title": "the hotfix", "route": "",
        "opened": "2026-12-07T00:00:00Z", "baseline": "", "request": "CR-001",
    })

    def admit_in_hotfix(record: dict) -> None:
        record.setdefault("delivery", {})["pushed"] = world.head

    closure_update(world.root, hotfix, "story", world.story, admit_in_hotfix)
    arrival = _bring(world, fetched=world.head, cycle=hotfix)
    assert arrival.state == "same", arrival.detail
    assert "has closure records in" not in arrival.detail

    # the record is really the hotfix's: with the hotfix record's pushed id
    # one this clone does not hold and nothing fetched, the table answers
    # `unheld` — the product cycle's record and no record at all answer
    # `nothing` here, so this call pins the read to the named cycle
    # (co-final-product-172-C1-1)
    def pushed_unknown_to_this_clone(record: dict) -> None:
        record["delivery"]["pushed"] = _fake_id("b")

    closure_update(world.root, hotfix, "story", world.story,
                   pushed_unknown_to_this_clone)
    arrival = _bring(world, fetched="", cycle=hotfix)
    assert arrival.state == "unheld", arrival.detail


def test_store_refused_remedy_runs_the_story_again_once(world):
    """widen-team-delivery-r2-C2-3: the store fault's remedy names the
    repair, and M-BLOCKED's frame carries the `then run the story again`
    line once — the detail holds the phrase once, not twice."""
    path = closure_path(world.root, world.cycle, "story", world.story)
    original = path.read_text(encoding="utf-8")
    path.write_text("{ not json", encoding="utf-8")
    try:
        arrival = _bring(world, fetched=world.head)
    finally:
        path.write_text(original, encoding="utf-8")
    assert arrival.state == "unmeasured", arrival.detail
    assert "repair it" in arrival.detail, arrival.detail
    assert arrival.detail.count("then run the story again") == 1, arrival.detail


def test_fault_remedies_name_the_rerun_once(world, monkeypatch):
    """co-final-product-172-C1-2: no remedy of the table's fault row names
    the rerun — M-BLOCKED's frame carries `then run the story again` once.
    One loop over the fault classes, each brought about as test_store brings
    it: a busy store, a corrupt record, a store over its cap, and a fault
    of no store."""
    import vsdd.state.cycles as cycles
    from vsdd.state import worktrees

    base = world.head
    forward = _teammate_commit(world, [base])
    _set_pushed(world, base)

    def once(label, arrival):
        assert arrival.state == "unmeasured", f"{label}: {arrival.detail}"
        assert arrival.detail.count("run the story again") == 1, \
            f"{label}: {arrival.detail}"

    def hold_lock(hold_until, release):
        from vsdd.state.store import locked

        with locked(world.root, "flush.lock", wait=0.0):
            hold_until.set()
            release.wait(30.0)

    hold_until = threading.Event()
    release = threading.Event()
    holder = threading.Thread(target=hold_lock, args=(hold_until, release))
    holder.start()
    try:
        assert hold_until.wait(5.0), "the lock was never taken"
        once("busy", _bring(world, fetched=forward))
    finally:
        release.set()
        holder.join(timeout=30.0)

    path = closure_path(world.root, world.cycle, "story", world.story)
    original = path.read_text(encoding="utf-8")
    path.write_text("{ not json", encoding="utf-8")
    try:
        once("corrupt", _bring(world, fetched=forward))
    finally:
        path.write_text(original, encoding="utf-8")

    monkeypatch.setattr(cycles, "CLOSURE_CAP", 40)
    try:
        once("refused", _bring(world, fetched=forward))
    finally:
        monkeypatch.undo()

    def explode(root, story):
        raise RuntimeError("a fault of no store")

    monkeypatch.setattr(worktrees, "story_path", explode)
    once("plain", _bring(world, fetched=forward))


def test_bring_in_without_a_cycle_answers_from_the_base(world):
    """co-final-product-172-C1-3: a caller that carries no cycle (the push
    wrappers, whose story holds no closure in any open cycle) is answered
    from the base — `nothing`, 'has no head on either side', as on the
    base 36b89b3e — and never reads the record of the empty cycle, which
    the store refuses (`path segment must not be empty`). One open cycle,
    the story's closure removed, no story worktree and no branch."""
    import shutil

    closure_path(world.root, world.cycle, "story", world.story).unlink()
    name = branch._branch_of(world.root, world.story)
    _git(world, "update-ref", "-d", f"refs/heads/{name}")
    shutil.rmtree(world.tree)
    arrival = branch.bring_in(world.root, "", world.story, remote="up",
                              fetched=_fake_id("a"), target="develop")
    assert arrival.state == "nothing", arrival.detail
    assert "has no head on either side" in arrival.detail, arrival.detail


def test_bring_in_with_no_cycle_that_writes_names_no_record_to_repair(world):
    """co-final-product-172-C2-1: a bring-in whose caller names no cycle
    writes no record at the empty segment and does not report the store's
    refusal as a record to repair. One open cycle, the story's closure
    removed, a teammate's commit forward of the branch on the remote: the
    write in row 7 is refused at the delivery's own door — `unmeasured`, the
    no-cycle remedy naming 'no open cycle holds', neither 'repair it' nor
    'path segment' in the detail, the rerun once (M-BLOCKED's frame carries
    it) — and the cause line names the story's missing record."""
    closure_path(world.root, world.cycle, "story", world.story).unlink()
    theirs = _teammate_commit(world, [world.head])
    # the caller fetched first (T-BRANCH's runs cell): the objects the fetch
    # brought are what the table reads
    _git(world, "fetch", "-q", "up")
    arrival = branch.bring_in(world.root, "", world.story, remote="up",
                              fetched=theirs, target="develop")
    assert arrival.state == "unmeasured", arrival.detail
    assert "no open cycle holds" in arrival.detail, arrival.detail
    assert "repair it" not in arrival.detail, arrival.detail
    assert "path segment" not in arrival.detail, arrival.detail
    assert arrival.detail.count("run the story again") == 1, arrival.detail
    assert f"story.{world.story} has no closure record in any open cycle" \
        in arrival.detail, arrival.detail
    # and nothing was written: no record rose in the cycle whose file the
    # world removed
    assert not closure_path(world.root, world.cycle, "story", world.story).exists()


def test_arrived_with_no_cycle_refuses_the_no_closure_cause(world):
    """co-final-product-172-C2-1 (2): the wrapper's accepted path records the
    push through _record_pushed_cause, whose guard answers the no-cycle cause
    before the store is asked. The remote equal to the head, no cycle named
    and the story's closure unlinked, `arrived` refuses naming 'story.<id>
    has no closure record in any open cycle', no 'path segment' in the error,
    and no closure file rises in the cycle."""
    closure_path(world.root, world.cycle, "story", world.story).unlink()
    answer = branch.arrived(_ctx(world), world.root, world.story, world.run,
                            f"story/{STORY}", "up", world.head, world.head,
                            line="git said: rejected")
    assert answer["state"] == "refused", answer
    assert f"story.{world.story} has no closure record in any open cycle" \
        in answer["error"], answer
    assert "path segment" not in answer["error"], answer
    assert not closure_path(world.root, world.cycle, "story", world.story).exists()


def test_orch_1163_named_cycle_holds_none_reads_the_bases_way(world):
    """co-final-product-172-r2 (ORCH-1163): the table reads the record of the
    cycle its caller names where it stands, and where that cycle holds none
    of the story — or no cycle is named at all — the base's find across the
    open cycles (36b89b3e). The story's one closure record stands in another
    open cycle: its pushed head unknown to this clone and nothing fetched,
    the base answers `unheld`; the same with that record unparsable, the
    base's fault row, the store's remedy and the rerun once; no cycle named,
    `unheld` likewise, and never the record of the empty segment. A closed
    cycle named, its own record unparsable, answers the fault row with no
    read of another cycle behind it (co-final-product-172-r2-C1-1)."""
    from vsdd.state.cycles import cycle_write

    hotfix = "hotfix-1.2.1"
    cycle_write(world.root, {
        "id": hotfix, "kind": "hotfix", "title": "the hotfix", "route": "",
        "opened": "2026-12-07T00:00:00Z", "baseline": "", "request": "CR-002",
    })

    def pushed_unknown_to_this_clone(record: dict) -> None:
        record.setdefault("delivery", {})["pushed"] = _fake_id("b")

    closure_update(world.root, hotfix, "story", world.story,
                   pushed_unknown_to_this_clone)
    closure_path(world.root, world.cycle, "story", world.story).unlink()

    arrival = _bring(world, fetched="", cycle=world.cycle)
    assert arrival.state == "unheld", arrival.detail
    assert "has closure records in" not in arrival.detail, arrival.detail

    other = closure_path(world.root, hotfix, "story", world.story)
    original = other.read_text(encoding="utf-8")
    other.write_text("{ not json", encoding="utf-8")
    try:
        arrival = _bring(world, fetched="", cycle=world.cycle)
    finally:
        other.write_text(original, encoding="utf-8")
    assert arrival.state == "unmeasured", arrival.detail
    assert "repair it" in arrival.detail, arrival.detail
    assert arrival.detail.count("then run the story again") == 1, arrival.detail

    arrival = branch.bring_in(world.root, "", world.story, remote="up",
                              fetched="", target="develop")
    assert arrival.state == "unheld", arrival.detail
    assert "path segment must not be empty" not in arrival.detail, arrival.detail

    # co-final-product-172-r2-C1-1: a named cycle outside the open list — a
    # closed one — whose own record does not parse: the raise is the fault
    # row's, with no read of another cycle behind it. The open product
    # cycle alone holds a sound record pushed at the head this clone holds,
    # so a read slipped in behind the raise would answer `nothing` here
    # instead of `unmeasured` — and only a cycle outside the open list
    # separates the two forms, for an open named cycle's fault is read
    # again by the base's find.
    _set_pushed(world, world.head)
    closed = "c-0"
    cycle_write(world.root, {
        "id": closed, "kind": "feature", "title": "the closed one", "route": "",
        "opened": "2026-12-07T00:00:00Z", "baseline": "", "request": "CR-003",
        "closed": "2026-12-07T01:00:00Z",
    })
    closure_update(world.root, closed, "story", world.story, lambda record: None)
    corrupt = closure_path(world.root, closed, "story", world.story)
    corrupt.write_text("{ not json", encoding="utf-8")
    closure_path(world.root, hotfix, "story", world.story).unlink()
    arrival = _bring(world, fetched="", cycle=closed)
    assert arrival.state == "unmeasured", arrival.detail
    assert "repair it" in arrival.detail, arrival.detail
    assert arrival.detail.count("then run the story again") == 1, arrival.detail


def _cycles_module():
    import vsdd.state.cycles as cycles

    return cycles


def test_ff(world):
    """1.4 row 4 and T-NEVER: a fetch between the two pushes; every hand
    commit's id is on the branch at the end, once, in the order brought in;
    two commits that arrive together are recorded oldest first."""
    base = world.head
    first = _teammate_commit(world, [base])
    arrival = _bring(world, fetched=first)
    assert arrival.state == "brought_in", arrival.detail
    _git(world, "fetch", "-q", "up")
    second = _teammate_commit(world, [first])
    arrival = _bring(world, fetched=second)
    assert arrival.state == "brought_in", arrival.detail
    ids = [one["commit"] for one in _hand_commits(world)]
    assert ids == [first, second], ids
    assert _on_branch(world, first) and _on_branch(world, second)
    # two at once: a teammate's two commits on the shared branch, one fetch,
    # one bring-in — recorded in the order brought in, oldest first
    third_bottom = _teammate_commit(world, [second], "a teammate's first push")
    third_top = _teammate_commit(world, [third_bottom], "a teammate's second push")
    arrival = _bring(world, fetched=third_top)
    assert arrival.state == "brought_in", arrival.detail
    ids = [one["commit"] for one in _hand_commits(world)]
    assert ids == [first, second, third_bottom, third_top], ids
    assert _on_branch(world, third_bottom) and _on_branch(world, third_top)


def test_merge(world):
    """Row 8 on its own (``br:merge``, T-NEVER): the branch and the remote
    hold the pushed head between them; a merge commit brings the hand commit
    in, its id stays on the branch, and the tool's own commits too."""
    base = world.head
    _set_pushed(world, base)
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "our work")
    ours = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    _git(world, "update-ref", f"refs/heads/story/{STORY}", ours)
    theirs = _teammate_commit(world, [base])
    arrival = _bring(world, fetched=theirs)
    assert arrival.state == "brought_in", arrival.detail
    assert [commit for commit, _ in arrival.commits] == [theirs]
    assert _on_branch(world, theirs) and _on_branch(world, ours)
    ids = [one["commit"] for one in _hand_commits(world)]
    assert ids == [theirs], ids
    heads = _git(world, "-C", str(world.tree), "rev-list", "--merges", "HEAD").splitlines()
    assert heads, "the bring-in was not a merge commit"


def test_own_rebase(world):
    """1.4 row 5 (``br:own_rebase``): A's unpushed rebase records nothing; a
    merge into the rebased branch is refused (the break), and the put-back
    leaves the holder's commit once on the branch. The rebase is the tool's
    own: its head stands on the moved target, so the branch does not hold
    the pushed head any more. The put-back records the hand commits, leaves
    the delivery's branch the target's, and records the rebase's base."""
    base = world.head
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "story work")
    pushed = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    _set_pushed(world, pushed)
    _git(world, "-C", str(world.tree), "push", "-q", "up",
         f"HEAD:refs/heads/story/{STORY}")
    # the target moved; the tool rebased the branch onto it (kept rebase)
    fx.commit_on_target(world.root, "docs/target-note.md", "the target moved\n",
                        "target side")
    _git(world, "push", "-q", "up", "develop")
    _git(world, "fetch", "-q", "up")
    onto = _git(world, "rev-parse", "refs/remotes/up/develop").strip()
    _git(world, "-C", str(world.tree), "rebase", "--onto", onto, base)
    rebased = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"rebased": {"from": pushed, "to": rebased,
                                        "base": base, "onto": onto}}))
    teammate = _teammate_commit(world, [pushed])
    delivery_before = fx.closure_of(world.root, world.story)["delivery"]
    assert delivery_before.get("branch", "develop") == "develop"
    arrival2 = _bring(world, fetched=_remote_head(world))
    assert arrival2.state == "put_back", arrival2.detail
    # the holder's history holds the pushed head once (fact 17's proof, 5.3)
    heads = _git(world, "rev-list", f"refs/heads/story/{STORY}").splitlines()
    assert heads.count(pushed) == 1
    assert [commit for commit, _ in arrival2.commits] == [teammate]
    delivery = fx.closure_of(world.root, world.story)["delivery"]
    assert "rebased" not in delivery, delivery
    # the hand commits are recorded (5.2's order), the teammate's id among
    # them (WR-team-delivery-a-4)
    assert teammate in [one["commit"] for one in delivery["hand_commits"]], delivery
    # the put-back records the target branch, never the story branch
    # (WR-team-delivery-a-2: record_base writes delivery.branch)
    assert delivery["branch"] == "develop", delivery
    assert delivery["base"] == base, delivery


def test_put_back(world):
    """5.3, ``br:proofs``: a put-back whose dropped commit's patch the pushed
    head lacks is refused `drop` — the proof of fact 17's `git cherry`."""
    base = world.head
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "story work")
    pushed = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    _set_pushed(world, pushed)
    _git(world, "-C", str(world.tree), "push", "-q", "up",
         f"HEAD:refs/heads/story/{STORY}")
    # the target moved; the rebase carries a change the pushed head does not
    # hold: git cherry marks it '+', so the proof fails.
    fx.commit_on_target(world.root, "docs/target-note.md", "the target moved\n",
                        "target side")
    _git(world, "push", "-q", "up", "develop")
    _git(world, "fetch", "-q", "up")
    onto = _git(world, "rev-parse", "refs/remotes/up/develop").strip()
    tree = Path(world.tree)
    _git(world, "-C", str(tree), "rebase", "--onto", onto, base)
    (tree / "src" / "module.py").write_text("changed by the rebase\n", encoding="utf-8")
    _git(world, "-C", str(tree), "add", "-A")
    _git(world, "-C", str(tree), "commit", "--amend", "-qm",
         "a rebase that changed a thing")
    rebased = _git(world, "-C", str(tree), "rev-parse", "HEAD").strip()
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"rebased": {"from": pushed, "to": rebased,
                                        "base": base, "onto": onto}}))
    _teammate_commit(world, [pushed])
    answer = _bring(world, fetched=_remote_head(world))
    assert answer.state == "drop", answer.detail
    assert _branch_head(world) == rebased  # nothing moved
    assert _hand_commits(world) == [], _hand_commits(world)


def _own_rebase_world(world, base):
    """The arrangement of test_own_rebase, up to the rebase record: returns
    the pushed head, the rebased head and the target's head."""
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "story work")
    pushed = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    _set_pushed(world, pushed)
    _git(world, "-C", str(world.tree), "push", "-q", "up",
         f"HEAD:refs/heads/story/{STORY}")
    fx.commit_on_target(world.root, "docs/target-note.md", "the target moved\n",
                        "target side")
    _git(world, "push", "-q", "up", "develop")
    _git(world, "fetch", "-q", "up")
    onto = _git(world, "rev-parse", "refs/remotes/up/develop").strip()
    _git(world, "-C", str(world.tree), "rebase", "--onto", onto, base)
    return pushed, _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip(), onto


def test_proofs(world):
    """5.3 (``br:proofs``): a put-back without the closure's ``rebased``
    record is refused `drop` — the base is never guessed at the pushed head
    (WR-team-delivery-a-3), and a record naming another rebase is no proof."""
    base = world.head
    pushed, rebased, onto = _own_rebase_world(world, base)
    # no record at all: the hand rebase a person made, which recorded nothing
    _teammate_commit(world, [pushed])
    answer = _bring(world, fetched=_remote_head(world))
    assert answer.state == "drop", answer.detail
    # the refusal names the missing from-side proof: the record's rebase is
    # not the pushed head (with the head-proof it would say "not the
    # branch's", so the cause is named either way the check falls)
    assert "not the pushed head" in answer.detail, answer.detail
    assert _branch_head(world) == rebased  # nothing moved, no reset at P
    assert _pushed_of(world) == pushed
    # a record naming another rebase is no proof either: the from side is
    # the pushed head, but its `to` is a commit the branch's head does not
    # hold — the record is of some other rebase
    stranger = _teammate_commit(world, [pushed], "another rebase's head")
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"rebased": {"from": pushed, "to": stranger,
                                        "base": base, "onto": onto}}))
    answer = _bring(world, fetched=_remote_head(world))
    assert answer.state == "drop", answer.detail
    assert "not the branch's" in answer.detail, answer.detail
    assert _branch_head(world) == rebased


def test_put_back_needs_a_clean_worktree(world):
    """5.3 (``br:proofs``): a put-back with uncommitted changes in the story
    worktree is refused `drop`; the reset --hard never runs (the probe of
    the finding lost exactly those changes)."""
    base = world.head
    pushed, rebased, onto = _own_rebase_world(world, base)
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"rebased": {"from": pushed, "to": rebased,
                                        "base": base, "onto": onto}}))
    _teammate_commit(world, [pushed])
    (Path(world.tree) / "src" / "uncommitted.py").write_text("keep me\n",
                                                             encoding="utf-8")
    answer = _bring(world, fetched=_remote_head(world))
    assert answer.state == "drop", answer.detail
    assert "not clean" in answer.detail, answer.detail
    # the worktree is exactly as it was: the uncommitted change survives
    got = (Path(world.tree) / "src" / "uncommitted.py").read_text(encoding="utf-8")
    assert got == "keep me\n"
    assert _pushed_of(world) == pushed


def test_diverged(world):
    """Row 8 refused by git: the merge conflicts, the abort runs, the branch
    stands where it was, and the answer is blocked `diverged`."""
    base = world.head
    _set_pushed(world, base)
    tree = Path(world.tree)
    (tree / "src" / "module.py").write_text("ours\n", encoding="utf-8")
    _git(world, "-C", str(tree), "add", "-A")
    _git(world, "-C", str(tree), "commit", "-qm", "our line")
    ours = _git(world, "-C", str(tree), "rev-parse", "HEAD").strip()
    _git(world, "update-ref", f"refs/heads/story/{STORY}", ours)
    # the teammate's tree carries the same file with another content: the
    # merge in the story worktree conflicts
    theirs_blob = subprocess.run(
        ["git", "-C", str(world.bare), "hash-object", "-w", "-t", "blob",
         "--stdin"], input="theirs\n", capture_output=True, text=True,
        check=True).stdout.strip()
    # the base's root tree, with src/module.py replaced by the new blob
    subtree = subprocess.run(
        ["git", "-C", str(world.bare), "mktree"],
        input=f"100644 blob {theirs_blob}\tmodule.py\n",
        capture_output=True, text=True, check=True).stdout.strip()
    root_entries = _tree_lines(world, base)
    root_entries = [one for one in root_entries if not one.endswith("\tsrc")]
    root_entries.append(f"040000 tree {subtree}\tsrc")
    root_tree = subprocess.run(
        ["git", "-C", str(world.bare), "mktree"],
        input="\n".join(sorted(root_entries)) + "\n",
        capture_output=True, text=True, check=True).stdout.strip()
    conflicting = _teammate_commit_tree(world, root_tree, [base])
    _plant(world, conflicting)
    arrival = _bring(world, fetched=conflicting)
    assert arrival.state == "diverged", arrival.detail
    assert _branch_head(world) == ours


def test_bringin_without_a_worktree_moves_the_ref_only(world):
    """3.5, ``br`` (WR-team-delivery-a-1): with the story worktree gone, row
    7 moves the story branch's ref alone, by compare-and-swap; the checkout
    the git calls run in — a person's, at a hub the member's — keeps its
    HEAD, its branch and its index, and rows 8 and 9 answer blocked."""
    base = world.head
    _set_pushed(world, base)
    # the checkout's state before: HEAD, branch and index
    before_head = _git(world, "rev-parse", "HEAD").strip()
    before_symbolic = _git(world, "symbolic-ref", "HEAD").strip()
    before_status = _git(world, "status", "--porcelain")
    # the story worktree is removed; the branch ref stays
    _git(world, "-C", str(world.tree), "checkout", "-q", "--detach", world.head)
    _git(world, "worktree", "remove", "--force", str(world.tree))
    teammate = _teammate_commit(world, [base])
    arrival = _bring(world, fetched=teammate)
    assert arrival.state == "brought_in", arrival.detail
    # the story branch's ref moved to what arrived
    got = _git(world, "rev-parse", f"refs/heads/story/{STORY}").strip()
    assert got == teammate, got
    # the checkout is exactly as it was: the old code fast-forwarded it
    assert _git(world, "rev-parse", "HEAD").strip() == before_head
    assert _git(world, "symbolic-ref", "HEAD").strip() == before_symbolic
    assert _git(world, "status", "--porcelain") == before_status

    # row 8 without a worktree: blocked, nothing written. The pushed head is
    # back at the base, and the remote's head and the branch's head each
    # hold it: the merge that brings the commits in needs the worktree. (The
    # remote's commit is built on its own tree, so it is not the branch's
    # commit by an accident of git's determinism.)
    blob = subprocess.run(
        ["git", "-C", str(world.bare), "hash-object", "-w", "-t", "blob",
         "--stdin"], input="another teammate's change\n", capture_output=True,
        text=True, check=True).stdout.strip()
    tree = subprocess.run(
        ["git", "-C", str(world.bare), "mktree"],
        input=f"100644 blob {blob}\tonly.md\n", capture_output=True, text=True,
        check=True).stdout.strip()
    other = _teammate_commit_tree(world, tree, [base])
    _plant(world, other)
    _git(world, "fetch", "-q", "up")
    _set_pushed(world, base)
    arrival = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                              fetched=other, target="develop")
    assert arrival.state == "unmeasured", arrival.detail
    assert "worktree" in arrival.detail, arrival.detail
    got = _git(world, "rev-parse", f"refs/heads/story/{STORY}").strip()
    assert got == teammate, got

    # row 9 without a worktree: blocked, no reset anywhere. The remote holds
    # a line of history the pushed head names and the branch's head does not
    # (the table's row 9), and the reset cannot run in a worktree that is
    # not there.
    stray = _teammate_commit(world, [], "a stray root")
    _teammate_commit(world, [stray], "a stray child")
    _set_pushed(world, stray)
    _git(world, "fetch", "-q", "up")
    arrival = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                              fetched=_remote_head(world), target="develop")
    assert arrival.state == "unmeasured", arrival.detail
    assert "worktree" in arrival.detail, arrival.detail
    got = _git(world, "rev-parse", f"refs/heads/story/{STORY}").strip()
    assert got == teammate, got


def test_arrived_accepts_only_the_pushed_head(world):
    """A2 (WR-team-delivery-a-11): a push that reported failure is accepted
    only when the remote's head is L or holds it; a hook-refused first push
    with an older branch on the remote refuses P13a and records nothing."""
    base = world.head
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "ours")
    ours = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    # the remote branch stands at an older commit: the hook refused the push
    # of L, and the remote holds an ancestor of it — nothing arrived, which
    # the table reads as `recorded`, never as an accepted push
    _plant(world, base)
    _git(world, "fetch", "-q", "up")
    out = branch.arrived(_ctx(world), world.root, world.story, world.run,
                         f"story/{STORY}", "up", ours, "",
                         cycle=world.cycle, target="develop")
    assert out["state"] == "refused", out
    assert "was not taken" in out["error"], out
    assert ours[:12] in out["error"], out
    # the push is not recorded as taken: no pushed head of ours, no hand
    # commits, the branch unmoved
    assert _pushed_of(world) != ours, _pushed_of(world)
    assert _hand_commits(world) == [], _hand_commits(world)
    assert _branch_head(world) == ours
    # and the passing case: the push lands (the remote holds L) and only its
    # answer was lost — the wrapper records the pushed head and answers
    # nothing
    _git(world, "-C", str(world.tree), "push", "-q", "up",
         f"HEAD:refs/heads/story/{STORY}")
    out = branch.arrived(_ctx(world), world.root, world.story, world.run,
                         f"story/{STORY}", "up", ours, base,
                         cycle=world.cycle, target="develop")
    assert out is None, out
    assert _pushed_of(world) == ours


def test_lost(world, monkeypatch):
    """1.4 row 6 (``br:lost``): a push whose answer and fetch were both lost
    records nothing — no pushed head, no hand commit — and the next push
    judges (the belief row measures at its push)."""
    base = world.head
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "ours")
    ours = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    theirs = _teammate_commit(world, [base])

    def lost(context, remote_name, one, **kw):
        raise remote.RemoteError("the fetch of story/x from up failed: net down")

    monkeypatch.setattr(remote, "fetch", lost)
    from vsdd.delivery import checks

    out = branch.arrived(_ctx(world), world.root, world.story, world.run,
                         f"story/{STORY}", "up", ours, base,
                         cycle=world.cycle, target="develop")
    assert out["state"] == "refused", out
    assert "unknown" in out["error"], out
    assert _pushed_of(world) == "", _pushed_of(world)
    assert _hand_commits(world) == [], _hand_commits(world)
    monkeypatch.undo()
    # the next push measures: the arrived commits are brought in
    out = branch.arrived(_ctx(world), world.root, world.story, world.run,
                         f"story/{STORY}", "up", ours, base,
                         cycle=world.cycle, target="develop")
    assert out["state"] == checks.CONFLICT, out
    assert _on_branch(world, theirs)


def _tree_lines(world, tree: str) -> list:
    return subprocess.run(
        ["git", "-C", str(world.bare), "ls-tree", tree],
        capture_output=True, text=True, check=True).stdout.splitlines()


def _teammate_commit_tree(world, tree: str, parents: list) -> str:
    argv = ["-C", str(world.bare), "-c", f"user.name={TEAMMATE_NAME}",
            "-c", "user.email=t@example.com", "commit-tree", tree]
    for parent in parents:
        argv += ["-p", parent]
    return subprocess.run(["git", *argv], capture_output=True, text=True,
                          check=True).stdout.strip()


def test_listing(world, monkeypatch):
    """3.4, ``br:listing``: `remote.heads` is tied to `commits.remote_head` —
    both read over the same listings, the same whole-line grammar and the
    same decoy: a line that is not `<id>\\trefs/heads/<a branch asked for>`
    is no answer (fact 19's peeled line among them), and a branch with no
    such line answers "" whatever else is asked (WR-team-delivery-a-10)."""
    base = world.head
    heads = remote.heads(world.root, "up", [f"story/{STORY}", "develop"])
    assert set(heads) == {f"story/{STORY}", "develop"}
    assert heads[f"story/{STORY}"] == base or len(heads[f"story/{STORY}"]) == 40
    assert heads["develop"]
    from vsdd.state import commits

    assert commits.remote_head(world.root, "up", f"story/{STORY}", timeout=5) \
        == heads[f"story/{STORY}"]
    # a branch absent from the listing answers ""
    heads = remote.heads(world.root, "up", ["story/nope"])
    assert heads == {"story/nope": ""}
    # a listing that fails raises (never an empty listing)
    with pytest.raises(remote.RemoteError):
        remote.heads(world.root, "gone-remote", [f"story/{STORY}"], timeout=5)
    # fact 19's real decoy on the bare repository: a branch whose name
    # merely ends with the asked ref is listed beside it and answers
    # nothing (WR-team-delivery-a-10)
    decoy = f"keep/refs/heads/story/{STORY}"
    _git(world, "-C", str(world.bare), "update-ref", f"refs/heads/{decoy}",
         world.head)
    heads = remote.heads(world.root, "up", [f"story/{STORY}"])
    assert heads == {f"story/{STORY}": world.head}, heads
    heads = remote.heads(world.root, "up", [f"story/{STORY}", "develop"])
    assert heads[f"story/{STORY}"] == world.head and heads["develop"], heads
    assert commits.remote_head(world.root, "up", f"story/{STORY}", timeout=5) \
        == world.head
    # the decoy alone, on the real bare repository (WR-team-delivery-a-10):
    # the asked branch is not there, git lists the decoy's one line, and the
    # branch answers "" — asked alone or beside another branch, the same
    # answer as `remote_head`'s None (T-BRANCH: no such line means the
    # branch is not there)
    _git(world, "-C", str(world.bare), "update-ref", "-d", f"refs/heads/story/{STORY}")
    listed = _git(world, "ls-remote", "up", f"refs/heads/story/{STORY}")
    assert listed.strip() == f"{world.head}\trefs/heads/{decoy}", listed
    assert commits.remote_head(world.root, "up", f"story/{STORY}", timeout=5) is None
    heads = remote.heads(world.root, "up", [f"story/{STORY}"])
    assert heads == {f"story/{STORY}": ""}, heads
    heads = remote.heads(world.root, "up", [f"story/{STORY}", "develop"])
    develop = commits.remote_head(world.root, "up", "develop", timeout=5)
    assert develop and heads == {f"story/{STORY}": "", "develop": develop}, heads
    _git(world, "-C", str(world.bare), "update-ref", f"refs/heads/story/{STORY}",
         world.head)
    # one listing, both readers, the same answer on every well-formed
    # listing with no tolerance: each branch asked answers what
    # `remote_head` answers for it, its None read as "" — whatever else is
    # asked beside it. A ref nobody asked for, fact 19's decoy line among
    # them, is no answer and no fault. A line that is no `<id>\t<ref>` (no
    # tab, an id that is no commit, a second tab) raises, and the branch
    # has no answer at all.
    from vsdd.state import gitrun

    real = gitrun.git

    def listing_of(payload):
        def run(cwd, *args, **kw):
            if args and args[0] == "ls-remote":
                return payload
            return real(cwd, *args, **kw)
        return run

    good = (f"{world.head}\trefs/heads/story/{STORY}\n"
            f"{world.head}\trefs/heads/develop\n")
    decoy_line = f"{_fake_id('c')}\trefs/heads/{decoy}"
    raises = object()  # the case's listing raises RemoteError
    for payload, asked, expect in (
        (good, [f"story/{STORY}", "develop"],
         {f"story/{STORY}": world.head, "develop": world.head}),
        ("not-a-commit\trefs/heads/story/x\n", ["story/x"], raises),
        ("line-without-a-tab\n", ["story/x"], raises),
        (f"{_fake_id('c')}\trefs/tags/v1\n", ["story/x"], {"story/x": ""}),
        (f"{_fake_id('c')}\trefs/heads/story/x\textra\n", ["story/x"], raises),
        (f"{world.head}\trefs/heads/develop\n", [f"story/{STORY}"],
         {f"story/{STORY}": ""}),
        (f"{decoy_line}\n", [f"story/{STORY}"], {f"story/{STORY}": ""}),
        (f"{decoy_line}\n", [f"story/{STORY}", "develop"],
         {f"story/{STORY}": "", "develop": ""}),
        (f"{decoy_line}\n{world.head}\trefs/heads/develop\n",
         [f"story/{STORY}", "develop"], {f"story/{STORY}": "", "develop": world.head}),
        (f"{decoy_line}\n{world.head}\trefs/heads/story/x\n",
         ["story/x"], {"story/x": world.head}),
    ):
        monkeypatch.setattr(gitrun, "git", listing_of(payload))
        got, tied = None, {}
        try:
            got = remote.heads(world.root, "up", asked)
        except remote.RemoteError:
            got = None
        finally:
            # the same listing feeds the second reader while it stands
            tied = {one: commits.remote_head(world.root, "up", one, timeout=5)
                    for one in asked}
            monkeypatch.undo()
        if expect is raises:
            # a line that is no <id>\t<ref> raises, and the second reader
            # takes no answer from it either
            assert got is None, (payload, got)
            assert all(one is None for one in tied.values()), (payload, tied)
            continue
        assert got == expect, (payload, got)
        # the two readers agree on every well-formed listing
        assert all(got[one] == (tied[one] or "") for one in asked), (payload, got, tied)


def test_remedies(world):
    """5.1, 3.7 (``br:remedies``): each M-BLOCKED remedy runs, in its own
    arrangement, as the refused caller would type it — the merge for
    `diverged` and `drop`, the person's leased push for `replaced`, the
    unshallow fetch for `unmeasured`, the pushing clone's push for
    `unheld`, and the detach of the checkout that stands on the branch for
    the `unmeasured` block of a ref move (WR-team-delivery-a-C2-3), after
    which the table moves the ref and records what arrived
    (widen-team-delivery-a-r2-C1-1)."""
    import shlex

    base = world.head
    _set_pushed(world, base)

    def run_remedy(command, cwd):
        words = shlex.split(command)
        out = subprocess.run(words, cwd=str(cwd), capture_output=True, text=True)
        assert out.returncode == 0, (command, out.stdout, out.stderr)

    # `diverged` and `drop`: the person merges the remote's story branch in
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "our work")
    _git(world, "update-ref", f"refs/heads/story/{STORY}",
         _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip())
    theirs = _teammate_commit(world, [base])
    _git(world, "fetch", "-q", "up")
    remedy = checks.bringin_remedy("diverged", world.story, "up", f"story/{STORY}",
                                   base, theirs)
    run_remedy(remedy, world.root)
    assert _on_branch(world, theirs)

    # `replaced`: the person's push names the remote's head in its lease
    friend = _teammate_commit(world, [base], "the branch replaced")
    _git(world, "fetch", "-q", "up")
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm",
         "the person's own line")
    _git(world, "update-ref", f"refs/heads/story/{STORY}",
         _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip())
    remedy = checks.bringin_remedy("replaced", world.story, "up", f"story/{STORY}",
                                   base, friend)
    assert f":{friend}" in remedy, remedy  # the lease on R, not on P
    run_remedy(remedy.replace("a person's ", ""), world.root)
    assert _remote_head(world) == _branch_head(world)

    # `unmeasured`: the unshallow fetch, on a shallow clone
    shallow = world.root.parent / "shallow"
    _git(world, "clone", "-q", "--depth", "1", f"file://{world.bare}", str(shallow))
    remedy = checks.bringin_remedy("unmeasured", world.story, "up", f"story/{STORY}",
                                   base, friend)
    assert remedy == "git fetch --unshallow"
    run_remedy(remedy, shallow)
    _git(world, "-C", str(shallow), "rev-parse", "HEAD")

    # `unheld`: the pushing clone pushes the branch the record names; this
    # clone's branch stands where the remote's is, so the plain push takes
    _git(world, "update-ref", f"refs/heads/story/{STORY}", _remote_head(world))
    remedy = checks.bringin_remedy("unheld", world.story, "up", f"story/{STORY}",
                                   base, "")
    assert remedy == "the pushing clone's git push up story/" + STORY
    run_remedy(remedy.replace("the pushing clone's ", ""), world.root)


    # `drop`, after a real drop answer: the branch was rebased — the same
    # work rebuilt at the base, off the pushed head — and the closure holds
    # no rebase record, so the put-back is refused and the remedy brings the
    # teammate's commit in (WR-team-delivery-a-8)
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "step one")
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "step two")
    _git(world, "push", "-q", "up", f"story/{STORY}")
    pushed_two = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    theirs_on_pushed = _teammate_commit(world, [pushed_two], "C's commit on P")
    _git(world, "fetch", "-q", "up")
    rebased_tree = _git(world, "-C", str(world.tree),
                        "rev-parse", "HEAD^{tree}").strip()
    rebased = _git(world, "-C", str(world.tree), "-c", "user.name=o",
                   "-c", "user.email=o@t", "commit-tree", rebased_tree,
                   "-p", base).strip()
    _git(world, "update-ref", f"refs/heads/story/{STORY}", rebased)
    _set_pushed(world, pushed_two)
    dropped = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                              fetched=theirs_on_pushed, target="develop")
    assert dropped.state == "drop", dropped.detail
    assert "the rebase record names" in dropped.detail, dropped.detail
    remedy = checks.bringin_remedy("drop", world.story, "up", f"story/{STORY}",
                                   pushed_two, theirs_on_pushed)
    assert remedy.startswith("git -C .worktrees/"), remedy
    run_remedy(remedy, world.root)
    assert _on_branch(world, theirs_on_pushed), remedy

    # a checkout on the branch, after a real block (WR-team-delivery-a-C2-3):
    # the arrangement of test_checked_out_branch_blocks_the_ref_move — the
    # story worktree gone, the person's own checkout on the story branch, a
    # teammate's commit ahead on the remote. The remedy the block names is
    # one line, run as typed: it takes the checkout off the branch, keeping
    # the commit it measured, and leaves the ref move to the table
    # (widen-team-delivery-a-r2-C1-1). The next bring-in brings the
    # teammate's commit in under its id in delivery.hand_commits — a
    # fast-forward run by hand would bring it in under no record — and the
    # commit stays on the branch (T-NEVER).
    _git(world, "worktree", "remove", "--force", str(world.tree))
    _git(world, "worktree", "prune")
    on_remote = _remote_head(world)
    _git(world, "update-ref", f"refs/heads/story/{STORY}", on_remote)
    _set_pushed(world, on_remote)
    ahead = _teammate_commit(world, [on_remote], "a teammate's commit ahead")
    _git(world, "fetch", "-q", "up")
    _git(world, "checkout", "-q", f"story/{STORY}")
    try:
        occupied = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                                   fetched=ahead, target="develop")
        assert occupied.state == "unmeasured", occupied.detail
        assert "checked out at" in occupied.detail, occupied.detail
        assert _ref_of(world, f"refs/heads/story/{STORY}") == on_remote
        typed = _typed_remedy(occupied.detail)
        assert typed.startswith("git -C "), typed
        run_remedy(typed, world.root)
        again = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                                fetched=ahead, target="develop")
        assert ahead in _hand_ids(world), _hand_commits(world)
        assert again.state == "brought_in", again.detail
        assert _pushed_of(world) == ahead, _pushed_of(world)
        # the checkout kept the commit it measured, off the branch
        assert _git(world, "rev-parse", "HEAD").strip() == on_remote
        assert _ref_of(world, f"refs/heads/story/{STORY}") == ahead
        listed = _git(world, "rev-list", f"refs/heads/story/{STORY}").split()
        assert ahead in listed and on_remote in listed
    finally:
        _git(world, "checkout", "-q", "develop")


def test_checked_out_branch_blocks_the_ref_move(world, monkeypatch):
    """WR-team-delivery-a-C1-1: with no story worktree the branch ref moves
    only when no checkout stands on it — the person's own checkout
    included. A checked-out branch answers `unmeasured`, the checkout's
    path in the detail, and nothing moves. The remedy it names, run as
    typed, takes the checkout off the branch, and the next bring-in moves
    the ref by row 3 and row 7 and records what arrived in
    delivery.hand_commits (widen-team-delivery-a-r2-C1-1)."""
    base = world.head
    forward = _teammate_commit(world, [base])
    _set_pushed(world, base)
    # the story worktree is gone, and the person's own checkout holds the
    # story branch
    _git(world, "-C", str(world.root), "worktree", "remove", "--force",
         str(world.tree))
    _git(world, "-C", str(world.root), "worktree", "prune")
    before_head = _git(world, "-C", str(world.root), "rev-parse", "HEAD").strip()
    before_status = _git(world, "-C", str(world.root), "status", "--porcelain")
    _git(world, "-C", str(world.root), "checkout", "-q", f"story/{STORY}")
    try:
        # row 7: the ref would move to the remote's head
        arrival = _bring(world, fetched=forward)
        assert arrival.state == "unmeasured", arrival.detail
        assert "story/%s" % STORY in arrival.detail, arrival.detail
        assert "checked out at" in arrival.detail, arrival.detail
        assert "Nothing was merged or pushed" in arrival.detail
        assert _pushed_of(world) == base, _pushed_of(world)
        # row 3's move forward is blocked by the same guard
        next_remote = _teammate_commit(world, [forward], "ahead on the remote")
        _git(world, "fetch", "-q", "up")
        _set_pushed(world, forward)
        blocked = branch.bring_in(world.root, world.cycle, world.story,
                                  remote="up", fetched=next_remote,
                                  target="develop")
        assert blocked.state == "unmeasured", blocked.detail
        assert _pushed_of(world) == forward, _pushed_of(world)
    finally:
        _git(world, "-C", str(world.root), "checkout", "-q", "develop")
    # nothing moved: the head, the index and the status stand
    assert _git(world, "-C", str(world.root), "rev-parse", "HEAD").strip() \
        == before_head
    assert _git(world, "-C", str(world.root), "status", "--porcelain") \
        == before_status
    assert _git(world, "-C", str(world.root), "rev-parse",
                f"refs/heads/story/{STORY}").strip() == base

    # the remedy the block names, run as typed, takes the checkout off the
    # branch and leaves the ref move to the table (widen-team-delivery-a-r2-
    # C1-1). Row 3's move forward — P holds L, R beyond P: the next bring-in
    # moves the ref to P and brings in what arrived beyond it under the ids
    # delivery.hand_commits records, where a fast-forward run by hand to R
    # would bring them in under no record
    _git(world, "-C", str(world.root), "checkout", "-q", f"story/{STORY}")
    try:
        blocked = branch.bring_in(world.root, world.cycle, world.story,
                                  remote="up", fetched=next_remote,
                                  target="develop")
        assert blocked.state == "unmeasured", blocked.detail
        _run_typed(_typed_remedy(blocked.detail), world.root)
        again = branch.bring_in(world.root, world.cycle, world.story,
                                remote="up", fetched=next_remote,
                                target="develop")
        assert next_remote in _hand_ids(world), _hand_commits(world)
        assert again.state == "brought_in", again.detail
        assert _ref_of(world, f"refs/heads/story/{STORY}") == next_remote
        assert _pushed_of(world) == next_remote, _pushed_of(world)
        # the checkout kept the commit it measured, off the branch
        assert _git(world, "-C", str(world.root), "rev-parse",
                    "HEAD").strip() == base
        # row 3's creation under a checkout on a branch yet to be born: the
        # ref is gone under the checkout, so the block names the detach at
        # P, and the next bring-in makes the branch at P and brings in what
        # arrived beyond it under recorded ids
        _git(world, "-C", str(world.root), "checkout", "-q", f"story/{STORY}")
        _git(world, "-C", str(world.root), "update-ref", "-d",
             f"refs/heads/story/{STORY}")
        beyond = _teammate_commit(world, [next_remote], "beyond the pushed head")
        _git(world, "fetch", "-q", "up")
        unborn = branch.bring_in(world.root, world.cycle, world.story,
                                 remote="up", fetched=beyond, target="develop")
        assert unborn.state == "unmeasured", unborn.detail
        assert "checked out at" in unborn.detail, unborn.detail
        assert _ref_of(world, f"refs/heads/story/{STORY}") == ""
        assert _pushed_of(world) == next_remote, _pushed_of(world)
        assert beyond not in _hand_ids(world), _hand_commits(world)
        typed = _typed_remedy(unborn.detail)
        assert typed.endswith(f" switch --detach {next_remote}"), typed
        _run_typed(typed, world.root)
        made = branch.bring_in(world.root, world.cycle, world.story,
                               remote="up", fetched=beyond, target="develop")
        assert beyond in _hand_ids(world), _hand_commits(world)
        assert made.state == "brought_in", made.detail
        assert _ref_of(world, f"refs/heads/story/{STORY}") == beyond
        assert _git(world, "-C", str(world.root), "rev-parse",
                    "HEAD").strip() == next_remote
        listed = _git(world, "rev-list", f"refs/heads/story/{STORY}").split()
        assert all(one in listed for one in (base, forward, next_remote, beyond))
    finally:
        _git(world, "-C", str(world.root), "checkout", "-q", "develop")


def test_unread_checkouts_block_the_ref_move(world, monkeypatch):
    """WR-team-delivery-a-C2-1: a guard never passes what it cannot measure.
    With no story worktree and `git worktree list` failing, the ref moves of
    rows 7 and 3 — row 3's move forward and its branch creation — answer
    the fault row — `unmeasured`, M-BLOCKED's frame and the fault in the
    detail — and the branch's ref (absent where it was absent), the
    checkout's HEAD, `delivery.pushed` and `delivery.hand_commits` stand.
    The checkouts are asked only right before a ref
    move: a bring-in that moves no ref answers as it does with the listing
    read."""
    from vsdd.state import gitrun

    base = world.head
    forward = _teammate_commit(world, [base])
    _set_pushed(world, base)
    # the story worktree is gone; no checkout stands on the story branch
    _git(world, "-C", str(world.root), "worktree", "remove", "--force",
         str(world.tree))
    _git(world, "-C", str(world.root), "worktree", "prune")
    _git(world, "fetch", "-q", "up")
    before_head = _git(world, "rev-parse", "HEAD").strip()
    before_symbolic = _git(world, "symbolic-ref", "HEAD").strip()
    before_status = _git(world, "status", "--porcelain")
    real = gitrun.git

    def unlisted(cwd, *args, **kw):
        if args[:2] == ("worktree", "list"):
            raise gitrun.GitError("git worktree list: the listing fell over", 128,
                                  "fatal: the listing fell over")
        return real(cwd, *args, **kw)

    monkeypatch.setattr(gitrun, "git", unlisted)
    # row 7: the ref would move to the remote's head
    arrival = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                              fetched=forward, target="develop")
    assert arrival.state == "unmeasured", arrival.detail
    assert "fell over" in arrival.detail, arrival.detail
    assert "Nothing was merged or pushed" in arrival.detail, arrival.detail
    assert _ref_of(world, f"refs/heads/story/{STORY}") == base
    assert _pushed_of(world) == base, _pushed_of(world)
    assert _hand_commits(world) == [], _hand_commits(world)
    # row 3's move forward: P holds L and is not L
    _set_pushed(world, forward)
    arrival = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                              fetched=forward, target="develop")
    assert arrival.state == "unmeasured", arrival.detail
    assert "fell over" in arrival.detail, arrival.detail
    assert _ref_of(world, f"refs/heads/story/{STORY}") == base
    assert _pushed_of(world) == forward, _pushed_of(world)
    # row 3's branch creation: no local branch, no checkout on it, P held and
    # a teammate's commit on P fetched — the branch would be made at P, and
    # nothing is made: the listing is asked right before the branch is made
    _git(world, "update-ref", "-d", f"refs/heads/story/{STORY}")
    _set_pushed(world, base)
    arrival = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                              fetched=forward, target="develop")
    assert arrival.state == "unmeasured", arrival.detail
    assert "fell over" in arrival.detail, arrival.detail
    assert "Nothing was merged or pushed" in arrival.detail, arrival.detail
    assert _ref_of(world, f"refs/heads/story/{STORY}") == ""
    assert _pushed_of(world) == base, _pushed_of(world)
    assert _hand_commits(world) == [], _hand_commits(world)
    _git(world, "update-ref", f"refs/heads/story/{STORY}", base)
    # no ref move, no question: R, P and L stand at one commit, and the
    # bring-in answers `same` with the listing still failing
    _set_pushed(world, base)
    arrival = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                              fetched=base, target="develop")
    assert arrival.state == "same", arrival.detail
    monkeypatch.undo()
    assert _ref_of(world, f"refs/heads/story/{STORY}") == base
    assert _pushed_of(world) == base, _pushed_of(world)
    # the checkout the git calls run in is as it was
    assert _git(world, "rev-parse", "HEAD").strip() == before_head
    assert _git(world, "symbolic-ref", "HEAD").strip() == before_symbolic
    assert _git(world, "status", "--porcelain") == before_status


def test_fetch_many(world):
    """3.4: one fetch of several refs (F2), each tracking ref moved."""
    _git(world, "push", "-q", "up", "develop")
    remote.fetch_many(world.root, "up", [f"story/{STORY}", "develop"])
    got = _git(world, "rev-parse", "refs/remotes/up/develop").strip()
    want = _git(world, "-C", str(world.bare), "rev-parse", "develop").strip()
    assert got == want
    with pytest.raises(remote.RemoteError):
        remote.fetch_many(world.root, "up", ["story/nothere"])


def test_budget(world):
    """3.3, ``br:budget``: `left` on a plain object — the deadline is set
    once and never in `measured`."""
    class Ctx:
        pass

    ctx = Ctx()
    first = branch.left(ctx)
    assert first == pytest.approx(branch.REMOTE_BUDGET, abs=1.0)
    ctx.measured = {}
    second = branch.left(ctx)
    assert second <= first
    assert ctx.measured == {}
    # the deadline stands: a second read does not renew it
    deadline = ctx.remote_deadline
    third = branch.left(ctx)
    assert ctx.remote_deadline == deadline
    assert third < branch.REMOTE_BUDGET


def test_asked(world):
    """T-BRANCH's `runs` cell read without the network: a closure with
    `pushed` asks; an upstream asks; neither does not. At ``home`` the
    upstream is read from the home checkout's own configuration."""
    base = world.head
    assert branch.asked(world.root, {"delivery": {"pushed": base}}, f"story/{STORY}")
    _git(world, "branch", "-u", f"up/story/{STORY}", f"story/{STORY}")
    assert branch.asked(world.root, {}, f"story/{STORY}")  # the upstream asks
    assert not branch.asked(world.root, {}, "story/nobody")
    closure = fx.closure_of(world.root, world.story)
    assert branch.asked(world.root, closure, f"story/{STORY}")
    # home: the read is the same when the checkout is named (a hub member's
    # own configuration), and an upstream of another checkout does not ask
    assert branch.asked(world.root, {}, f"story/{STORY}", home=world.root)
    clone = world.root.parent / "asked-clone"
    _git(world, "clone", "-q", str(world.bare), str(clone))
    assert not branch.asked(world.root, {}, f"story/{STORY}", home=clone)


def test_kill(world, monkeypatch):
    """5.2, ``br:kill``: a kill after each write, then the next run: the
    commits are recorded once, a reset made leaves L at P, a merge made
    leaves nothing arrived."""
    base = world.head
    _set_pushed(world, base)
    # kill after the hand_commits write, before the merge: the next run
    # records the id once only.
    forward = _teammate_commit(world, [base])

    def one_write(record):
        delivery = record.setdefault("delivery", {})
        delivery["hand_commits"] = [{"commit": forward,
                                     "author": "T <t@example.com>"}]

    closure_update(world.root, world.cycle, "story", world.story, one_write)
    arrival = _bring(world, fetched=forward)
    assert arrival.state == "brought_in", arrival.detail
    ids = [one["commit"] for one in _hand_commits(world)]
    assert ids.count(forward) == 1, ids
    # a kill between the pushed record and the merge: nothing is recorded as
    # pushed before the merge stands (5.2)
    _git(world, "-C", str(world.tree), "checkout", "-q", "--detach", base)
    _set_pushed(world, base)
    arrived = _teammate_commit(world, [forward])
    from vsdd.state import gitrun as _gr

    real_git = _gr.git

    def killed_merge(cwd, *args, **kw):
        if args and args[0] == "merge":
            raise _gr.GitError("killed before the merge", 124, "")
        return real_git(cwd, *args, **kw)

    monkeypatch.setattr(_gr, "git", killed_merge)
    third = _bring(world, fetched=arrived)
    monkeypatch.undo()
    assert third.state == "unmeasured", third
    assert _pushed_of(world) != arrived, _pushed_of(world)

    # kill after the reset of a put-back: L stands at P, the next run brings
    # the arrived commits in (row 7, not row 9 again). The branch is the
    # tool's rebased one; the kill's reset already put it back at P.
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "story work")
    pushed = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    _set_pushed(world, pushed)
    _git(world, "-C", str(world.tree), "push", "-q", "-f", "up",
         f"HEAD:refs/heads/story/{STORY}")
    fx.commit_on_target(world.root, "docs/target-note.md", "the target moved\n",
                        "target side")
    _git(world, "push", "-q", "up", "develop")
    _git(world, "fetch", "-q", "up")
    onto = _git(world, "rev-parse", "refs/remotes/up/develop").strip()
    _git(world, "-C", str(world.tree), "rebase", "--onto", onto, base)
    rebased = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"rebased": {"from": pushed, "to": rebased,
                                        "base": base, "onto": onto},
                            "pushed": pushed}))
    arrived = _teammate_commit(world, [pushed])
    # the kill left the branch at the pushed head: the table reads again
    _git(world, "-C", str(world.tree), "checkout", "-q", "--detach", pushed)
    arrival = _bring(world, fetched=arrived)
    assert arrival.state in ("put_back", "brought_in"), arrival.detail
    heads = _git(world, "-C", str(world.tree), "rev-list", "HEAD").splitlines()
    assert heads.count(arrived) == 1


def test_through_a_delivery_push_arrived(world):
    """1.4 row 4 (``dl:arrived`` side): a push that reported failure while
    the remote took a teammate's commit — the wrapper brings it in and the
    answer is `conflict`."""
    base = world.head
    _set_pushed(world, base)
    _git(world, "-C", str(world.tree), "commit", "--allow-empty", "-qm", "ours")
    ours = _git(world, "-C", str(world.tree), "rev-parse", "HEAD").strip()
    theirs = _teammate_commit(world, [base])
    out = branch.arrived(_ctx(world), world.root, world.story, world.run,
                         f"story/{STORY}", "up", ours, base,
                         cycle=world.cycle, target="develop")
    from vsdd.delivery import checks

    assert out["state"] == checks.CONFLICT, out
    assert theirs[:12] in out["detail"] or _on_branch(world, theirs)
    assert _on_branch(world, theirs)
    # and the tool's own rebase whose fetch was lost is judged at the next
    # push (1.4 row 6): `unmoved` answers accepted when the fetch fails.
    def broken_fetch(context, remote_name, one, **kw):
        raise remote.RemoteError("the fetch of story/x from up failed: net down")

    world.fetch_backup = remote.fetch
    saved = remote.fetch
    import vsdd.delivery.remote as remote_mod

    remote_mod.fetch = broken_fetch
    try:
        got = branch.unmoved(_ctx(world), world.root, world.story, world.run,
                             f"story/{STORY}", "up", ours, base,
                             cycle=world.cycle, target="develop")
    finally:
        remote_mod.fetch = saved
    assert got == (remote.ACCEPTED, ours), got


# ------------------------------------------------------------------------
# The second pass of co-final-product-486 (ORCH-2444): the put-back's proof
# reads its limit from the fetched target, the remote's branch as this clone
# last fetched it. The cells stand on the landed builders, by the forms the
# landed cells use; each asserts its own world by git before the answer.

_TARGET = "develop"
_REMOTE = "up"


def _probe(world, *args: str):
    """(code, stdout) of a git command in the project checkout: for the
    probes that may fail (a ref that does not resolve)."""
    done = subprocess.run(["git", *args], cwd=str(world.root),
                          capture_output=True, text=True)
    return done.returncode, done.stdout.strip()


def _tip(world, ref: str) -> str:
    code, out = _probe(world, "rev-parse", "-q", "--verify", ref)
    return out if code == 0 else ""


def _record_rebase(world, pushed: str, rebased: str, base: str, onto: str) -> None:
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"rebased": {"from": pushed, "to": rebased,
                                        "base": base, "onto": onto}}))


def _local_target_back(world, base: str) -> None:
    """The finding's world: the clone's local target put back at the old
    base behind the push of the target (the target moved on the remote
    alone). The project checkout stands on the target."""
    code, on = _probe(world, "symbolic-ref", "-q", "HEAD")
    if code == 0 and on == f"refs/heads/{_TARGET}":
        _probe(world, "reset", "-q", "--hard", base)
    else:
        _probe(world, "update-ref", f"refs/heads/{_TARGET}", base)


def _local_target_gone(world) -> None:
    """No local branch of the target: the checkout detached, the branch's
    ref taken away."""
    code, on = _probe(world, "symbolic-ref", "-q", "HEAD")
    if code == 0 and on == f"refs/heads/{_TARGET}":
        _probe(world, "checkout", "-q", "--detach")
    _probe(world, "update-ref", "-d", f"refs/heads/{_TARGET}")


def test_put_back_when_the_target_moved_on_the_remote_alone(world):
    """ORCH-2444 (T1): the target moved on the remote alone and the clone's
    local target stayed at the old base behind the tool's own rebase. The
    proof's limit reads the fetched target: the branch is put back at the
    pushed head, the teammate's commit is taken in under its own id, and
    each of the holder's commits stands once."""
    base = world.head
    pushed, rebased, onto = _own_rebase_world(world, base)
    _record_rebase(world, pushed, rebased, base, onto)
    teammate = _teammate_commit(world, [pushed])
    _local_target_back(world, base)
    # the cell's own world, by git
    assert _tip(world, f"refs/heads/{_TARGET}") == base
    assert _tip(world, f"refs/remotes/{_REMOTE}/{_TARGET}") == onto
    answer = _bring(world, fetched=_remote_head(world))
    assert answer.state == "put_back", answer.detail
    heads = _git(world, "rev-list", f"refs/heads/story/{STORY}").splitlines()
    assert heads.count(pushed) == 1, heads
    assert heads.count(rebased) == 0, heads
    assert heads.count(teammate) == 1, heads
    assert _branch_head(world) == _remote_head(world)
    delivery = fx.closure_of(world.root, world.story)["delivery"]
    assert "rebased" not in delivery, delivery
    assert [one["commit"] for one in delivery["hand_commits"]] == [teammate], delivery
    assert delivery["branch"] == _TARGET, delivery
    assert delivery["base"] == base, delivery


def test_put_back_with_no_local_branch_of_the_target(world):
    """ORCH-2444, co-final-product-486-C1-1 (T2): the world where the clone
    holds no local branch of the target at all: the put-back still reads the
    fetched target and answers as it answers in (T1)."""
    base = world.head
    pushed, rebased, onto = _own_rebase_world(world, base)
    _record_rebase(world, pushed, rebased, base, onto)
    teammate = _teammate_commit(world, [pushed])
    _local_target_gone(world)
    assert _tip(world, f"refs/heads/{_TARGET}") == ""
    assert _tip(world, f"refs/remotes/{_REMOTE}/{_TARGET}") == onto
    answer = _bring(world, fetched=_remote_head(world))
    assert answer.state == "put_back", answer.detail
    heads = _git(world, "rev-list", f"refs/heads/story/{STORY}").splitlines()
    assert heads.count(pushed) == 1, heads
    assert heads.count(rebased) == 0, heads
    assert heads.count(teammate) == 1, heads
    assert _branch_head(world) == _remote_head(world)
    delivery = fx.closure_of(world.root, world.story)["delivery"]
    assert "rebased" not in delivery, delivery
    assert [one["commit"] for one in delivery["hand_commits"]] == [teammate], delivery
    assert delivery["branch"] == _TARGET, delivery
    assert delivery["base"] == base, delivery


def test_drop_with_the_fetched_target_unreadable_local_target_at_the_onto(world):
    """ORCH-2444 (T3): the fetched target's ref cannot be read (the merge
    base raises) while the local target stands at the onto: the cherry runs
    with no limit and refuses, where the base's local read put back."""
    base = world.head
    pushed, rebased, onto = _own_rebase_world(world, base)
    _record_rebase(world, pushed, rebased, base, onto)
    _teammate_commit(world, [pushed])
    _probe(world, "fetch", "-q", _REMOTE)
    _probe(world, "update-ref", "-d", f"refs/remotes/{_REMOTE}/{_TARGET}")
    assert _tip(world, f"refs/heads/{_TARGET}") == onto
    assert _tip(world, f"refs/remotes/{_REMOTE}/{_TARGET}") == ""
    answer = branch.bring_in(world.root, world.cycle, world.story,
                             remote=_REMOTE, fetched=_remote_head(world),
                             target=_TARGET)
    assert answer.state == "drop", answer.detail
    assert _branch_head(world) == rebased
    assert _hand_commits(world) == []
    delivery = fx.closure_of(world.root, world.story)["delivery"]
    assert "rebased" in delivery
    assert _pushed_of(world) == pushed


def test_drop_with_the_fetched_target_unreadable_local_target_at_the_old_base(world):
    """ORCH-2444 (T3): the fetched target's ref cannot be read while the
    local target stayed at the old base: the cherry with no limit examines
    the target's own commit and refuses, as it refused on the base."""
    base = world.head
    pushed, rebased, onto = _own_rebase_world(world, base)
    _record_rebase(world, pushed, rebased, base, onto)
    _teammate_commit(world, [pushed])
    _probe(world, "fetch", "-q", _REMOTE)
    _probe(world, "update-ref", "-d", f"refs/remotes/{_REMOTE}/{_TARGET}")
    _local_target_back(world, base)
    assert _tip(world, f"refs/heads/{_TARGET}") == base
    assert _tip(world, f"refs/remotes/{_REMOTE}/{_TARGET}") == ""
    answer = branch.bring_in(world.root, world.cycle, world.story,
                             remote=_REMOTE, fetched=_remote_head(world),
                             target=_TARGET)
    assert answer.state == "drop", answer.detail
    assert _branch_head(world) == rebased
    assert _hand_commits(world) == []
    delivery = fx.closure_of(world.root, world.story)["delivery"]
    assert "rebased" in delivery
    assert _pushed_of(world) == pushed
