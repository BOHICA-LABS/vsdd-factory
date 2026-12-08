"""The close-out round co-final-product-43's own tests.

The first round's entry:

ORCH-197 (part 3)  while a run lock names a run — a live one, or a dead one
                   the lock still holds — the status line
                   ``validate_failed`` told the person to ``fix or waive the
                   files`` whose only fault is a dangling reference into a
                   stage the unfinished run has not reached (between a spec
                   run's contracts stage and its architecture stage, that is
                   every spec run). Measured before the fix (this tree,
                   2026-12-06, the command path ``cmd_status.run`` answers
                   through a real run lock of ``locks.run_begin`` on a
                   story-ready project): under a held lock, under a stale
                   one and with no lock the fix was byte for byte ``vsdd
                   validate names each one; fix or waive the files, then
                   flush``. After the fix, under a held or stale lock the
                   fix names the run and how to continue it (``a run of
                   spec is unfinished: its files are checked when it ends;
                   type /vsdd-factory:spec again to continue it``); with no
                   lock the base line stands byte for byte and no problem
                   is added or dropped.

The second round moves the three standing tests to the reference-only
story — a touched, otherwise valid story whose only fault is the dangling
reference, the one world the run's sentence is true of (U4 a) — and gives
the first round's own hard fixture (the unknown ``impl_method`` beside the
reference, which the whole flush refuses: every locking survey then stops
at its opening flush) tests of its own that assert the base line (ORCH-898).
A live row whose stamp cannot be read never goes stale, so its sentence
promises no takeover and names the hand release (C2-1); a lock row whose
workflow no survey frame bears is passed over, so a hand-written value is
never printed as a command to type (ORCH-899); and the tie: in each state
the run's sentence is printed in, a test types what the sentence says.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

#: The fix the person reads while the run lock names a stale run (ORCH-197
#: part 3, the rider's sentence with the workflow named twice): taking the
#: lock over is what typing the command does once the row is stale.
RUN_FIX = (
    "a run of spec is unfinished: its files are checked when it ends; "
    "type /vsdd-factory:spec again to continue it"
)


def _live_fix(workflow: str, stale_at: str) -> str:
    """The fix under a live row (C1-1): the row's own ``stale_at`` is named,
    the way ``route._live_lock_answer`` words the wait."""
    return (
        f"a run of {workflow} is unfinished: its files are checked when it "
        f"ends; it continues when /vsdd-factory:{workflow} is typed again "
        f"in its own session, or in any session after {stale_at}"
    )


def _stale_fix(workflow: str) -> str:
    """The fix under a stale row, for any locking workflow (ORCH-899)."""
    return (
        f"a run of {workflow} is unfinished: its files are checked when it "
        f"ends; type /vsdd-factory:{workflow} again to continue it"
    )


def _unreadable_fix(workflow: str) -> str:
    """The fix under a live row whose stamp cannot be read (C2-1): the lock
    never goes stale — ``locks.lock_is_stale`` answers False for an
    unreadable holder — so the sentence promises no takeover and names the
    hand release the same screen's ``next.reason`` names."""
    return (
        f"a run of {workflow} is unfinished: its files are checked when it "
        f"ends; it continues when /vsdd-factory:{workflow} is typed again "
        f"in its own session; the lock's stamp cannot be read, so it does "
        f"not go stale: to free it by hand: vsdd lock release --force"
    )


#: The same sentence for the round's own workflow, byte for byte.
UNREADABLE_FIX = _unreadable_fix("spec")

#: The base fix, byte for byte, with no lock row standing.
BASE_FIX = "vsdd validate names each one; fix or waive the files, then flush"


def _touched_story_project(base: Path) -> Path:
    """A story-ready project whose one changed story is touched and
    otherwise valid: its only fault is the dangling contracts reference
    into a stage the unfinished run has not reached — the world the run's
    sentence is true of (the report's play A)."""
    from tests.unit import story_ready

    root = story_ready.make_project(base / "proj")
    story = root / ".factory" / "stories" / "E-9" / "S-9.01.md"
    story.write_text(
        story.read_text(encoding="utf-8") + "\nOne more sentence.\n",
        encoding="utf-8",
    )
    return root


def _mutated_story_project(base: Path) -> Path:
    """A story-ready project whose one changed story fails its checks: the
    unknown ``impl_method`` and a dangling contracts reference — the faults
    the unfinished run itself completes at its flush. The whole flush
    refuses the file (``frontmatter_invalid`` stands without references
    too), so every locking survey stops at its opening flush (ORCH-898)."""
    from tests.unit import story_ready

    root = story_ready.make_project(base / "proj")
    story = root / ".factory" / "stories" / "E-9" / "S-9.01.md"
    lines = []
    for line in story.read_text(encoding="utf-8").splitlines():
        if line == "kind: fix":
            lines.append("kind: chore")
            lines.append("impl_method: no-such-method")
        else:
            lines.append(line)
    story.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root


def _begin_lock(
    root,
    session: str,
    *,
    old: bool = False,
    workflow: str = "spec",
    subject: str = "c-1",
) -> None:
    """A real run lock of the tree's own lock code; with ``old``, a lock
    whose holder was last seen an hour ago, past the 20 default stale
    minutes."""
    from vsdd.state import locks

    kwargs = {}
    if old:
        stamp = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        kwargs["now"] = stamp
    taken = locks.run_begin(
        root,
        scope=locks.lock_scope(root),
        workflow=workflow,
        subject=subject,
        session=session,
        cycle="c-1",
        **kwargs,
    )
    assert taken.get("ok"), taken


def _status_object(root):
    """The object as ``cmd_status.run`` builds it: the report, then the
    section checks over it — the person's ``validate_failed`` lives here."""
    from vsdd.state.cmd_status import _section_checks
    from vsdd.state.status_report import status as report_status

    obj = report_status(root)
    obj["problems"].extend(_section_checks(root, obj, None))
    return obj


def _validate_failed(obj):
    found = [problem for problem in obj["problems"] if problem["code"] == "validate_failed"]
    assert len(found) == 1, obj["problems"]
    return found[0]


def _type_the_command(root, key, *args: str):
    """Type what the status's sentence says: the survey of the lock's
    workflow through the dispatcher (in process, the caller marker's key,
    a scratch HOME) — the tie of ruling (U4 b)."""
    from tests.unit import story_ready

    return story_ready.run_vsdd(
        root, *args, environ={"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    )


def test_validate_failed_names_the_run_under_a_live_lock(tmp_path):
    """Under a held run lock the person is not sent to fix or waive the
    run's own unfinished files: the fix names the run and how to continue
    it — and, the lock being live, the row's own ``stale_at`` (C1-1), the
    moment after which another session may take the lock over."""
    root = _touched_story_project(tmp_path)
    _begin_lock(root, "sess-live")
    obj = _status_object(root)
    live = [row for row in obj["locks"] if not row["stale"]]
    assert len(live) == 1, obj["locks"]  # the fixture: the lock really is held
    row = live[0]
    assert row["stale_at"], obj["locks"]  # the fixture: the row says until when
    problem = _validate_failed(obj)
    assert problem["text"].startswith("1 changed file(s) fail their checks: "), problem
    assert problem["fix"] == _live_fix("spec", row["stale_at"]), problem


def test_validate_failed_names_the_run_under_a_stale_lock(tmp_path):
    """Under a stale lock — a session died inside the run — the fix names
    that run too: typing the workflow's command again takes the lock over,
    and the new run counts the dead run's done steps."""
    root = _touched_story_project(tmp_path)
    _begin_lock(root, "sess-gone", old=True)
    obj = _status_object(root)
    stale = [row for row in obj["locks"] if row["stale"]]
    assert len(stale) == 1, obj["locks"]  # the fixture: the lock really is stale
    problem = _validate_failed(obj)
    assert problem["text"].startswith("1 changed file(s) fail their checks: "), problem
    assert problem["fix"] == RUN_FIX, problem


def test_validate_failed_prefers_the_live_row_among_scopes(tmp_path):
    """Of several lock rows — one per scope, such as one per worktree — a
    live one wins over a stale one even when the stale row stands first
    (C1-2): the fix names the live row's workflow and its own ``stale_at``,
    never the stale row's sentence."""
    from vsdd.state import locks

    root = _touched_story_project(tmp_path)
    _begin_lock(root, "sess-gone", old=True)  # workflow spec, stale, listed first
    second = locks.lock_scope(root, branch="hotfix/widen-c12")
    taken = locks.run_begin(
        root,
        scope=second,
        workflow="plan",
        subject="c-2",
        session="sess-live",
        cycle="c-1",
    )
    assert taken.get("ok"), taken
    obj = _status_object(root)
    rows = obj["locks"]
    # the fixture: a stale spec row first, a live plan row second
    assert [(row["workflow"], row["stale"]) for row in rows] == [
        ("spec", True),
        ("plan", False),
    ], rows
    problem = _validate_failed(obj)
    assert problem["fix"] == _live_fix("plan", rows[1]["stale_at"]), problem
    assert problem["fix"] != RUN_FIX, problem


def test_validate_failed_keeps_the_base_line_without_a_lock(tmp_path):
    """With no lock row the line is byte for byte the base's: no problem
    added, none dropped (ORCH-197's bound)."""
    root = _mutated_story_project(tmp_path)
    obj = _status_object(root)
    assert obj["locks"] == []
    problem = _validate_failed(obj)
    assert problem["text"].startswith("1 changed file(s) fail their checks: "), problem
    assert problem["fix"] == BASE_FIX, problem


# ------------------------------------------------- the second round: U1 ---


def test_base_line_under_a_live_lock_when_the_flush_refuses(tmp_path):
    """Where the changed file carries an error the whole flush refuses (the
    unknown ``impl_method``), every locking survey stops at its opening
    flush, so the run's command cannot continue the run: the base line —
    the remedy that works — stands, lock or no lock (ORCH-898)."""
    root = _mutated_story_project(tmp_path)
    _begin_lock(root, "sess-live")
    obj = _status_object(root)
    assert len([row for row in obj["locks"] if not row["stale"]]) == 1, obj["locks"]
    problem = _validate_failed(obj)
    assert problem["text"].startswith("1 changed file(s) fail their checks: "), problem
    assert problem["fix"] == BASE_FIX, problem


def test_base_line_under_a_stale_lock_when_the_flush_refuses(tmp_path):
    """The stale lock's sentence would send the person to a command that
    exits 1 naming the file refused, and the status would say the same
    again — a circle: the base line stands (ORCH-898)."""
    root = _mutated_story_project(tmp_path)
    _begin_lock(root, "sess-gone", old=True)
    obj = _status_object(root)
    assert len([row for row in obj["locks"] if row["stale"]]) == 1, obj["locks"]
    problem = _validate_failed(obj)
    assert problem["fix"] == BASE_FIX, problem


def test_base_line_with_both_rows_when_the_flush_refuses(tmp_path):
    """A live row and a stale row together: the base line still stands
    where the whole flush refuses the changed file (ORCH-898)."""
    from vsdd.state import locks

    root = _mutated_story_project(tmp_path)
    _begin_lock(root, "sess-gone", old=True)  # a stale spec row, listed first
    second = locks.lock_scope(root, branch="hotfix/widen-c12")
    taken = locks.run_begin(
        root,
        scope=second,
        workflow="plan",
        subject="c-2",
        session="sess-live",
        cycle="c-1",
    )
    assert taken.get("ok"), taken
    obj = _status_object(root)
    assert [(row["workflow"], row["stale"]) for row in obj["locks"]] == [
        ("spec", True),
        ("plan", False),
    ], obj["locks"]
    problem = _validate_failed(obj)
    assert problem["fix"] == BASE_FIX, problem


def test_a_warning_alone_keeps_the_run_sentence(tmp_path, monkeypatch):
    """A changed file whose only fault is a warning — an unknown artifact
    path while the registry's ``[_unknown]`` policy is not ``block`` — is
    no error: the (U1) severity test answers it False and the run's
    sentence stands, and the whole flush commits the file, since it keeps
    errors only (C1-3: the branch no other test reaches)."""
    import dataclasses

    from tests.unit import story_ready
    from vsdd.state import artifacts

    root = _touched_story_project(tmp_path)
    (root / ".factory" / "stories" / "E-9" / "notes.txt").write_text(
        "a side note\n", encoding="utf-8"
    )
    real = artifacts.registry()
    monkeypatch.setattr(
        artifacts, "registry", lambda: dataclasses.replace(real, unknown_policy="warn")
    )
    _begin_lock(root, "sess-gone", old=True, workflow="story", subject="S-9.01")
    problem = _validate_failed(_status_object(root))
    assert "unknown_artifact_path" in problem["text"], problem
    assert problem["fix"] == _stale_fix("story"), problem
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    code, out, err = _type_the_command(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 0, err or out  # the warning alone never refuses the flush


# ---------------------------------------------- the tie (U4 b) ---


def test_the_tie_a_stale_locks_command_typed_again_takes_the_run_over(tmp_path):
    """In the state the run's sentence is printed in — the reference-only
    story under a stale lock — the command the sentence names does what it
    says: typed from another session the survey exits 0 and the run is
    begun."""
    from tests.unit import story_ready

    root = _touched_story_project(tmp_path)
    _begin_lock(root, "sess-gone", old=True, workflow="story", subject="S-9.01")
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    problem = _validate_failed(_status_object(root))
    assert problem["fix"] == _stale_fix("story"), problem
    code, out, err = _type_the_command(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 0, err or out
    import json as _json

    answer = _json.loads(out)
    assert answer.get("ok") is True, answer
    assert answer.get("run_id"), answer


def test_the_tie_the_live_locks_own_session_continues_the_run(tmp_path):
    """The stamped live sentence names the run's own session first: typed
    there, the survey exits 0 and continues the run."""
    from tests.unit import story_ready

    root = _touched_story_project(tmp_path)
    _begin_lock(root, story_ready.SESSION, workflow="story", subject="S-9.01")
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    problem = _validate_failed(_status_object(root))
    assert "/vsdd-factory:story" in problem["fix"], problem
    code, out, err = _type_the_command(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 0, err or out
    import json as _json

    answer = _json.loads(out)
    assert answer.get("ok") is True, answer
    assert answer.get("run_id"), answer


def test_the_tie_the_hard_fixture_is_refused_at_the_flush(tmp_path):
    """For the hard-failing fixture the same survey is refused at its
    opening flush — which is why the base line, not the run's sentence, is
    the true one there (U4 b)."""
    from tests.unit import story_ready

    root = _mutated_story_project(tmp_path)
    _begin_lock(root, "sess-gone", old=True, workflow="story", subject="S-9.01")
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    problem = _validate_failed(_status_object(root))
    assert problem["fix"] == BASE_FIX, problem
    code, out, err = _type_the_command(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 1, out or err
    assert "every changed file was refused" in out + err, (out, err)
    assert _validate_failed(_status_object(root))["fix"] == BASE_FIX


def test_the_unreadable_sentence_names_what_typing_does(tmp_path):
    """The (U2) sentence is a sentence a person acts on: a real story run
    begun by the survey in its own session, its stamp made unreadable,
    continues on the same run when the survey is typed again there, and the
    hand release the sentence names, typed as a person, frees the lock
    (C1-4's tie of the (U2) sentence)."""
    import json as _json

    from tests.unit import story_ready
    from vsdd.state import locks

    root = _touched_story_project(tmp_path)
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    code, out, err = _type_the_command(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 0, err or out
    begun = _json.loads(out)
    assert begun.get("ok") is True and begun.get("run_id"), begun
    # the story is touched again, and the stamp made unreadable (C2-1)
    story = root / ".factory" / "stories" / "E-9" / "S-9.01.md"
    story.write_text(story.read_text(encoding="utf-8") + "\nOne more.\n", encoding="utf-8")
    entries = locks.lock_entries(root)
    assert len(entries) == 1, entries
    entries[0]["seen"] = ""
    entries[0]["taken"] = ""
    locks._write_entries(root, entries)
    problem = _validate_failed(_status_object(root))
    assert problem["fix"] == _unreadable_fix("story"), problem
    # typed again in the run's own session: the same run continues
    code, out, err = _type_the_command(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 0, err or out
    resumed = _json.loads(out)
    assert resumed.get("ok") is True, resumed
    assert resumed.get("run_id") == begun["run_id"], (begun, resumed)
    # the hand release, typed as a person (no caller): the lock is freed
    code, out, err = story_ready.run_vsdd(
        root, "lock", "release", "--force", environ={"HOME": str(tmp_path)}
    )
    assert code == 0, err or out
    assert locks.lock_entries(root) == []


def test_the_stamped_live_sentence_holds_until_the_stamp(tmp_path):
    """The stamped live sentence promises: another session is refused
    before the row's ``stale_at`` and takes the run over after it — the
    test types the survey from another session on both sides of the stamp
    (C1-4's tie of the stamped sentence)."""
    import json as _json

    from tests.unit import story_ready
    from vsdd.state import locks

    root = _touched_story_project(tmp_path)
    _begin_lock(root, "sess-holder", workflow="story", subject="S-9.01")
    obj = _status_object(root)
    live = [row for row in obj["locks"] if not row["stale"]]
    assert len(live) == 1, obj["locks"]  # the fixture: the lock really is held
    problem = _validate_failed(obj)
    assert problem["fix"] == _live_fix("story", live[0]["stale_at"]), problem
    other = story_ready.write_caller(root, session_id="sess-other-1")
    code, out, err = _type_the_command(
        root, other, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 1, out or err  # another session is refused before the stamp
    # the holder's last sight moves past the stale minutes
    entries = locks.lock_entries(root)
    assert len(entries) == 1, entries
    entries[0]["seen"] = (
        datetime.now(timezone.utc) - timedelta(hours=1)
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    locks._write_entries(root, entries)
    code, out, err = _type_the_command(
        root, other, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 0, err or out
    answer = _json.loads(out)
    assert answer.get("ok") is True and answer.get("run_id"), answer


# ------------------------------------------------- the second round: U2 ---


def test_a_live_row_whose_stamp_cannot_be_read_promises_no_takeover(tmp_path):
    """A live row whose stamp is empty, or a text no time reads as, never
    goes stale: its sentence promises no takeover and names the hand
    release (C2-1) — the old fallback tail promised a takeover that never
    comes, and no test reached it."""
    from vsdd.state import locks

    root = _touched_story_project(tmp_path)
    _begin_lock(root, "sess-live")
    for stamp in ("", "not-a-time"):
        entries = locks.lock_entries(root)
        assert len(entries) == 1, entries
        entries[0]["seen"] = stamp
        entries[0]["taken"] = stamp
        locks._write_entries(root, entries)
        obj = _status_object(root)
        live = [row for row in obj["locks"] if not row["stale"]]
        assert len(live) == 1, obj["locks"]  # the fixture: the row is still live
        problem = _validate_failed(obj)
        assert problem["fix"] == UNREADABLE_FIX, problem
        assert "vsdd lock release --force" in problem["fix"], problem
        assert "after the lock is stale" not in problem["fix"], problem
        assert "after not-a-time" not in problem["fix"], problem


def test_an_unreadable_stamp_with_the_hard_fixture_reads_the_base_line(tmp_path):
    """Under (U1) the same unreadable stamp over the hard-failing fixture
    reads the base line byte for byte: the changed file carries an error
    the whole flush refuses, so no sentence promises anything at all
    (C2-1's other half — the hard fixture's base-line tests held stamped
    locks only)."""
    from vsdd.state import locks

    root = _mutated_story_project(tmp_path)
    _begin_lock(root, "sess-live")
    for stamp in ("", "not-a-time"):
        entries = locks.lock_entries(root)
        assert len(entries) == 1, entries
        entries[0]["seen"] = stamp
        entries[0]["taken"] = stamp
        locks._write_entries(root, entries)
        obj = _status_object(root)
        live = [row for row in obj["locks"] if not row["stale"]]
        assert len(live) == 1, obj["locks"]  # the fixture: the row is still live
        problem = _validate_failed(obj)
        assert problem["fix"] == BASE_FIX, problem


# ------------------------------------------------- the second round: U3 ---


def test_a_workflow_no_command_bears_never_reads_as_a_command(tmp_path):
    """A lock row whose workflow no survey frame bears — a lock file a
    person wrote — is passed over, and the base line stands: a value a hand
    wrote into the lock file is never printed as a command to type
    (ORCH-899). Under (U1) the hard-failing fixture reads the base line all
    the same."""
    from vsdd.state import locks

    for name, fixture in (
        ("touched", _touched_story_project),
        ("hard", _mutated_story_project),
    ):
        root = fixture(tmp_path / name)
        _begin_lock(root, "sess-gone", old=True)
        entries = locks.lock_entries(root)
        assert len(entries) == 1, entries
        entries[0]["workflow"] = "step"
        locks._write_entries(root, entries)
        obj = _status_object(root)
        assert [row["workflow"] for row in obj["locks"]] == ["step"], obj["locks"]
        problem = _validate_failed(obj)
        assert problem["fix"] == BASE_FIX, problem


def test_every_locking_frame_workflow_reads_the_run_sentence(tmp_path):
    """Every workflow whose survey frame takes the lock — read from
    ``vsdd.state.surveys.FRAMES``, the frames and no second list — keeps
    the run's sentence: the sentence names a command that exists
    (ORCH-899)."""
    from vsdd.state import locks
    from vsdd.state.surveys import FRAMES

    locking = sorted(name for name, frame in FRAMES.items() if frame.lock)
    assert locking  # the walk is never empty (ORCH-69: no count is pinned)
    assert "spec" in locking and "story" in locking  # the rows this file names
    root = _touched_story_project(tmp_path)
    seen_old = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    for name in locking:
        locks._write_entries(
            root,
            [
                {
                    "scope": locks.lock_scope(root),
                    "run": f"r-tie-{name}",
                    "workflow": name,
                    "subject": "c-1",
                    "session": "sess-gone",
                    "taken": seen_old,
                    "seen": seen_old,
                }
            ],
        )
        obj = _status_object(root)
        problem = _validate_failed(obj)
        assert problem["fix"] == _stale_fix(name), problem


def test_every_non_locking_frame_workflow_reads_the_base_line(tmp_path):
    """Every workflow whose survey frame does not take the lock — walked
    from ``vsdd.state.surveys.FRAMES``, the frames and no second list, the
    walk never empty and no count pinned — keeps the base line: a row of
    such a workflow is passed over, so its name is never printed as a
    command (the other side of the (U3) guard, C1-2)."""
    from vsdd.state import locks
    from vsdd.state.surveys import FRAMES

    unlocked = sorted(name for name, frame in FRAMES.items() if not frame.lock)
    assert unlocked  # the walk is never empty (ORCH-69: no count is pinned)
    root = _touched_story_project(tmp_path)
    seen_old = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    for name in unlocked:
        locks._write_entries(
            root,
            [
                {
                    "scope": locks.lock_scope(root),
                    "run": f"r-walk-{name}",
                    "workflow": name,
                    "subject": "c-1",
                    "session": "sess-gone",
                    "taken": seen_old,
                    "seen": seen_old,
                }
            ],
        )
        obj = _status_object(root)
        problem = _validate_failed(obj)
        assert problem["fix"] == BASE_FIX, problem


def test_the_frames_are_read_live_not_a_typed_list(monkeypatch):
    """The (U3) guard reads ``vsdd.state.surveys.FRAMES`` live: a locking
    frame demoted to ``lock=False`` loses the run's sentence, and a frame
    gained takes it on — a list of names typed into the file would miss
    both (C1-2's differential guard)."""
    import dataclasses

    from vsdd.state import surveys
    from vsdd.state.status_checks import _validate_fix

    surveys.tables()  # force the lazy load
    frames = dict(surveys._FRAMES)
    victim = next(name for name, frame in frames.items() if frame.lock)
    patched = dict(frames)
    patched[victim] = dataclasses.replace(frames[victim], lock=False)
    gained = dataclasses.replace(frames[victim], lock=True)
    gained = dataclasses.replace(gained, workflow=f"gained-{victim}")
    patched[gained.workflow] = gained
    monkeypatch.setattr(surveys, "_FRAMES", patched)

    def stale_row(workflow: str) -> dict:
        return {
            "scope": "p:develop",
            "run": "r-frames",
            "workflow": workflow,
            "subject": "c-1",
            "session": "sess-gone",
            "stale": True,
            "taken": "2026-01-01T00:00:00Z",
            "seen": "2026-01-01T00:00:00Z",
        }

    # the demoted frame's row is passed over: the base line stands
    assert _validate_fix({"locks": [stale_row(victim)]}) == BASE_FIX
    # the gained frame's row names the run: its command exists now
    assert _validate_fix({"locks": [stale_row(gained.workflow)]}) == _stale_fix(
        gained.workflow
    )


# ------------------------------- the third round: C1-1's residual (one home) ---


def _tie_world(tmp_path, files: dict[str, str] | None = None):
    """The tie's world: a story-ready project whose one changed story is
    touched (a dangling reference alone), under a stale story lock held by
    a session that is gone, with optional state files beside it that the
    flush refuses for reasons ``check_paths`` does not answer
    (co-final-product-43-r2-C1-1)."""
    root = _touched_story_project(tmp_path)
    for rel, text in (files or {}).items():
        path = root / ".factory" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _begin_lock(root, "sess-gone", old=True, workflow="story", subject="S-9.01")
    return root


def _tie_survey(tmp_path, files: dict[str, str], refused: str, reason: str) -> None:
    """The survey half of the tie: typed through the dispatcher from
    another session the story survey stops at its opening flush, exit 1,
    and its partial sentence names the refused file with the first
    problem's code (``some changed files stay uncommitted; <file>:
    <reason>:``) — the survey's half is as it was; the status half is what
    moves to meet it."""
    from tests.unit import story_ready

    root = _tie_world(tmp_path, files=files)
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    problem = _validate_failed(_status_object(root))
    assert problem["fix"] == BASE_FIX, problem
    code, out, err = _type_the_command(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 1, out or err
    answer = out + err
    assert "the files refused" in answer, answer
    assert refused in answer, answer
    assert (
        f"some changed files stay uncommitted; {refused}: {reason}:" in answer
    ), answer


def test_the_tie_beside_a_stray_file_under_the_runs_tree(tmp_path):
    """A tracked stray file under the runs' cycle tree the flush refuses
    unclaimed (``no_validator`` — a file no row claims): the status reads
    the base line there, not the run's sentence, for the survey the
    sentence names exits 1 at its opening flush (the residual of ruling
    (U1), measured and standing)."""
    _tie_survey(
        tmp_path,
        {"cycles/c-1/stray.txt": "stray\n"},
        ".factory/cycles/c-1/stray.txt",
        "no_validator",
    )


def test_the_tie_beside_a_corrupt_notes_record(tmp_path):
    """A changed ``notes.json`` that does not parse (``corrupt``): the
    flush refuses it, so the base line stands beside it too, under the
    same stale story lock."""
    _tie_survey(tmp_path, {"notes.json": "{not json"}, ".factory/notes.json", "corrupt")


def test_the_tie_beside_a_corrupt_work_claim(tmp_path):
    """A changed work-claim record that does not parse (``corrupt``): the
    flush refuses it, and the base line stands under the same stale story
    lock."""
    _tie_survey(
        tmp_path,
        {"cycles/c-1/claims/x.json": "{not json"},
        ".factory/cycles/c-1/claims/x.json",
        "corrupt",
    )


def test_the_story_alone_still_reads_the_run_sentence(tmp_path):
    """The control: the touched story alone under the same stale story
    lock — the flush commits it (the reference is no error with the
    references off), so the run's sentence stands and the survey typed
    from another session takes the run over."""
    from tests.unit import story_ready

    root = _tie_world(tmp_path)
    problem = _validate_failed(_status_object(root))
    assert problem["fix"] == _stale_fix("story"), problem
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    code, out, err = _type_the_command(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 0, err or out  # the survey continues the run
    import json as _json

    answer = _json.loads(out)
    assert answer.get("ok") is True and answer.get("run_id"), answer
