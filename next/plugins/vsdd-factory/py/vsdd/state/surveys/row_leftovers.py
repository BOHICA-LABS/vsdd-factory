"""The leftovers row of the survey's opening (ORCH-182; fix-run-leftovers).

A step whose agent may only create its file can be met, on the path of
ordinary use, by the file of an earlier attempt that stored no result: an
answer refused twice, or a run stopped, leaves the file in place, and the
next attempt finds it there — its write refused (the wall is create-only)
and its result tempted to name a file it did not write. Before the survey
that opens a run commits the state directory, this row sets such files
aside under ``.factory/local/leftovers/<survey stamp>/`` — the folder the
state repository never commits (its ``.gitignore`` holds ``local/``) — and
the survey's answer lists every move in its ``leftovers`` key.

The set-aside is limited, never a sweep:

- under ``.factory/analysis``, every untracked file that no stored step
  record of a done stage names in ``artifacts`` (the measured case: a
  security reviewer's audit of a run the product had already closed);
- at the other task paths, an untracked file of an artifact kind some
  agent's wall row grants ``:create`` whose writer is a workflow stage —
  today the ``analysis`` class alone (fix-run-leftovers-C1-3). The path a
  stage's own task names is written into the task's prompt by the workflow
  script (``workflows/ingest.js``: ``Write the audit at
  ${DIR}/security.md``), which no survey can read, and no per-workflow
  table of the task paths exists — the workflow scripts' ``ROLE`` maps are
  one shared table for every frame — so the width is kept under the ruling
  and said on the survey's page (``rewrite/spec/commands/survey.md``): the
  create-only grants of the walls table are the readable stand-in. The
  ``reviews`` class left the set: its only writers are the on-demand
  review skill's reports, which no stage names, so a report of ``vsdd
  review prepare`` stays at its path and is committed like any other
  unclaimed file;
- never a tracked file (changed or not), never an ignored one, and never a
  person's own new file under ``.factory/specs``: its classes grant a
  writer in place, not a creator, so it is committed by the flush as today.

The row runs before ``begin`` takes or refuses the lock, so it checks
liveness itself: it sets files aside only when no live run contests this
survey's new run — no live run at all but the run this survey ends (the
caller's own session's run of the same workflow and subject that holds
step records, which ``begin`` ends and replaces) and a stale holder the
survey takes over, whose own run is judged with its stale entry and is
no contest (fix-run-leftovers-C2-1: the entry is stale, but its run
record stays live until the takeover). A frame without a lock — discover,
spike, which run while any other workflow runs — stands down while any
run is live, and never moves a file on a re-entry; a locking survey is
contested by a live lock-free run only when the run's parent is a
non-stale entry's run, for a discover or spike run of another session
can hold no create-only file. What the row leaves in place the survey's
opening flush leaves out of its commit.

Every whole flush agrees, wherever it runs (the round's ruling, ONE
guarantee in the flush itself): ``state.commits.flush`` called without
``paths`` — the survey's opening flush, the closing checkpoint, the
compaction flush, ``vsdd status --fix``, the delivery's flush, the cycle
close, the brief's checkpoint and the team sync's flush alike — leaves
this row's candidates out of its commit, so no caller of the many makes
an unrecorded attempt's file tracked before the next survey's row can
set it aside. A flush given ``paths`` is its caller's choice and is not
touched.

A file that cannot be moved refuses the survey that names it and nothing is
half moved: every move already made is undone before the refusal raises.
"""

from __future__ import annotations

__all__: list[str] = []

#: The answer's key that lists the moves (survey.schema.json).
LEFTOVERS_SCHEMA_KEY = "leftovers"

#: The create-only classes the set-aside covers: the classes whose writer
#: is a workflow stage, which today is ``analysis`` alone (ruling 2(i) of
#: the round fix-run-leftovers-r3). The ``reviews`` class left the set
#: (fix-run-leftovers-C1-3): no stage of any workflow names a reviews file
#: — ``artifacts.toml``'s ``[review-report]`` says a review inside the
#: pipeline writes no file — so its only writers are the on-demand review
#: skill's reports, and every one was set aside although no record would
#: ever name it. Part (ii), a per-stage table of the task paths, waits for
#: such a table to exist.
_STAGE_CLASSES = frozenset({"analysis"})


def _create_only_state_classes(project) -> set[str]:
    """The state classes some agent's wall row grants ``:create`` — the
    classes whose files an agent is tasked to write anew. The question is
    the walls tables' own, through :func:`vsdd.hooks.paths.write_grants`;
    a class granted only with a method (``source:create@repo-setup``) is not
    a state task path. A table that does not load leaves the set empty —
    the row's own fall-back, said on the survey's page: the hooks surface
    the fault their own way, and the row would rather move nothing than
    refuse every survey on a fault of the tables."""
    from ...hooks import paths as hook_paths
    from ...hooks.policy import PolicyInvalid, tables

    try:
        policy = tables()
    except PolicyInvalid:
        return set()
    found: set[str] = set()
    for name, row in policy.walls.items():
        if name == "callers" or not isinstance(row, dict):
            continue
        try:
            grants = hook_paths.write_grants(row)
        except PolicyInvalid:
            continue
        for grant in grants:
            if not grant.create or grant.method:
                continue
            spec = policy.classes.get(grant.cls)
            globs = spec.get("globs") if isinstance(spec, dict) else None
            if isinstance(globs, list) and any(
                isinstance(one, str) and one.startswith(".factory/") for one in globs
            ):
                found.add(grant.cls)
    return found & _STAGE_CLASSES


def _untracked_state_files(root) -> list[str]:
    """Every untracked, not-ignored file of the state worktree, as paths
    relative to ``.factory/`` — the ``??`` records of the one status walk
    the flush's own reader takes (``state.artifacts.changed_paths``)."""
    from ..gitrun import git

    raw = git(root / ".factory", "status", "--porcelain=v1", "-z", "-uall")
    records = raw.split("\0")
    found: list[str] = []
    index = 0
    while index < len(records):
        record = records[index]
        index += 1
        if not record:
            continue
        flag, name = record[:2], record[3:]
        if flag[0] in ("R", "C") and index < len(records):
            index += 1  # the paired original path follows each R/C record
        if flag == "??":
            found.append(name)
    return found


def done_record_runs(root) -> dict[str, str]:
    """The state-relative paths (``analysis/x.md``, no ``.factory/`` prefix)
    that a stored step record of a done stage names in ``artifacts``, each
    with the id of the run whose record names it. One walk, one home
    (fix-run-leftovers-r3-C2-1): the row's protection and the step-results
    rule's done case read this mapping, so the two can never disagree. A
    corrupt record read rises (5.1), never a silent skip."""
    from ..steps import steps_list

    named: dict[str, str] = {}
    for record in steps_list(root, None):
        if record.get("status", "") != "done":
            continue
        artifacts = record.get("artifacts")
        if not isinstance(artifacts, list):
            continue
        for entry in artifacts:
            state_rel = state_relative(str(entry), root)
            if state_rel:
                named.setdefault(
                    state_rel,
                    str((record.get("step") or {}).get("run", "") or ""),
                )
    return named


def _protected_paths(root) -> set[str]:
    """The state-relative paths a stored done record names: the keys of
    :func:`done_record_runs`, the one walk (fix-run-leftovers-r3-C2-1)."""
    return set(done_record_runs(root))


def state_relative(entry: str, root) -> str:
    """One ``artifacts`` entry as a path relative to ``.factory/``, ``''``
    when it names nothing under it."""
    from pathlib import Path

    text = entry.strip()
    if not text:
        return ""
    path = Path(text)
    if not path.is_absolute():
        path = Path(root) / text
    factory = Path(root) / ".factory"
    if not _within(path, factory):
        return ""
    return path.resolve().relative_to(factory.resolve()).as_posix()


def _within(path, directory) -> bool:
    try:
        path.resolve().relative_to(directory.resolve())
    except ValueError:
        return False
    return True


def candidates(root) -> list[str]:
    """The state-relative paths of the set-aside, wherever they are read:
    untracked files of the create-only state classes that no stored step
    record of a done stage names in ``artifacts`` and that stand at their
    paths. The one selection for the row's move and for every whole
    flush's exclusions (the round's ruling), so no caller of the flush
    ever disagrees about what a leftover is."""
    from pathlib import Path

    from ...project import detect as detect_project

    root = Path(root)
    project = detect_project(root)
    if project is None:
        return []
    return _candidates(root, project)


def _candidates(root, project) -> list[str]:
    """The selection with the project detected already."""
    in_class = _classified(root, project)
    if not in_class:
        return []  # a stray untracked file never wakes the record walk
    protected = _protected_paths(root)
    return [name for name in in_class if name not in protected]


def classified(root) -> list[str]:
    """The selection's classified half, without the record walk: every
    untracked file of the create-only state classes, whether a stored done
    record names one or not. The stand-down a whole flush takes when the
    runs tree cannot be read (fix-run-leftovers-r3-C1-2): the flush commits
    the rest of the changed files instead of failing on a fault of the
    store, and the next survey's row — or a later healthy flush — settles
    the files the fuller selection would have excluded."""
    from pathlib import Path

    from ...project import detect as detect_project

    root = Path(root)
    project = detect_project(root)
    if project is None:
        return []
    return _classified(root, project)


def _is_file(path) -> bool:
    """Whether the path stands as a regular file, asked without raising
    (ORCH-1522; package S3, finding co-final-product-276-C1-3). The same
    reading the flush's own asks make at
    :func:`vsdd.state.commits._stands`: an OSError — a state folder that
    can be listed and not entered, whose search bit is taken away, among
    the causes — reads as "no file to select", the answer 3.14's
    ``pathlib.Path.is_file`` gives. Until 3.14 that pathlib ask re-raised
    the interpreter's PermissionError, and the whole close died in it
    before the flush's own asks were reached; the ask follows links as
    ``Path.is_file`` does, so a dangling link reads as "no file to
    select" too."""
    import os

    try:
        return os.path.isfile(str(path))
    except OSError:
        return False


def _classified(root, project) -> list[str]:
    """The untracked files of the create-only state classes, before any
    done record is read.

    Every candidate is judged by its real place (ORCH-1525, ruling (L1)):
    the pass-over resolves the candidate, so a state file reached through
    a link inside the project is of the state's class, as by the plain
    spelling. The candidate itself is classed as it is spelled under the
    resolved root (co-final-product-276-r2-C1-1): the walls' classifier
    joins that form with the candidate's resolved form, as it does for the
    plain spelling, so a link inside the state tree keeps the class of the
    place it stands at instead of falling to its target's classes alone. A
    candidate whose real place lies outside the state tree — a link out of
    it, to a place inside the project or outside it — is no file of a
    state class and is passed over without asking the walls' classifier;
    the flush's own judgement of a link answers for it (ORCH-1523). Only
    the link is followed to its place: no target of a link is read, listed
    or named beyond that."""
    from pathlib import Path

    from ...hooks import paths as hook_paths

    import os

    wanted = _create_only_state_classes(project)
    if not wanted:
        return []
    factory = root / ".factory"
    in_class: list[str] = []
    for name in _untracked_state_files(root):
        path = factory / name
        if not _is_file(path):
            continue  # a directory entry, or a record of a file now gone
        real = Path(os.path.realpath(str(path)))
        if not _within(real, factory):
            continue  # a link out of the state tree: no file of a state class
        # Classed as the candidate is spelled under the resolved root
        # (co-final-product-276-r2-C1-1): the classifier joins this form
        # with the candidate's resolved form, as for the plain spelling.
        anchored = Path(os.path.realpath(str(root))) / ".factory" / name
        classes = hook_paths.classes_of(str(anchored), project, where=str(root))
        if wanted & set(classes):
            in_class.append(name)
    return in_class


def _contested(root, workflow: str, subject: str, session: str, locking: bool) -> str:
    """Why the set-aside stands down, ``''`` when nothing contests it: a
    live run's files belong to that run. Read through the lock entries and
    the run records, the way ``sync._no_live_run_but`` reads them. A stale
    holder is no contest (the survey takes it over), and its run is judged
    with its entry: the record stays live until the takeover, so loop 2
    must not meet it again (fix-run-leftovers-C2-1). The caller's own
    session's run of the same workflow and subject is no contest when it
    holds step records — ``begin`` ends that one and replaces it — and a
    contest when it does not (a re-entry moves nothing). Any other live
    run whose parent is a non-stale entry's run contests, and a frame
    without a lock — discover, spike, which run while any other workflow
    runs — is contested by any live run at all: a discover or spike run of
    another session holds no create-only file, so to a locking survey it
    is no contest (its child, born under a held lock, is). A store that
    cannot be read stands the row down: moving nothing."""
    from ..locks import lock_entries, lock_is_stale
    from ..runs import run_read, runs_list
    from ..steps import run_has_steps

    entries = lock_entries(root)
    live = runs_list(root, live=True)
    named: set[str] = set()   # live runs behind a non-stale entry
    stale: set[str] = set()   # a stale holder's run, judged with its entry
    for entry in entries:
        run_id = str(entry.get("run", "") or "")
        if not run_id:
            continue
        if lock_is_stale(root, entry):
            stale.add(run_id)  # the survey takes the stale holder over
            continue
        named.add(run_id)
        if _own_run(entry, workflow, subject, session, locking):
            record = run_read(root, run_id) or {}
            if record.get("ended", "") or run_has_steps(root, run_id):
                continue  # the run this survey ends
            return f"run {run_id} of this session is live: a re-entry moves nothing"
        return f"the lock is held by a live run ({run_id})"
    for record in live:
        run_id = str(record.get("id", "") or "")
        if run_id in named or run_id in stale:
            continue  # judged with its entry above
        if _own_run(record, workflow, subject, session, locking) and run_has_steps(
            root, run_id
        ):
            continue  # the run this survey ends
        parent = str(record.get("parent", "") or "")
        if locking and parent not in named:
            continue  # a lock-free run's child only (C2-1 2)
        return f"run {run_id} of {record.get('workflow', '?')} is live"
    return ""


def _own_run(record: dict, workflow: str, subject: str, session: str, locking: bool) -> bool:
    """Whether the entry or record is the caller's own session's run of the
    same workflow and subject — the one run a locking survey may end. A
    frame without a lock takes no run over, so its answer is always no."""
    if not locking:
        return False
    return (
        str(record.get("session", "") or "") == session
        and str(record.get("workflow", "") or "") == workflow
        and str(record.get("subject", "") or "") == subject
    )


def set_aside(ctx) -> None:
    """The row: move what no done stage's record holds, list every move —
    only when no live run contests the survey's new run."""
    from pathlib import Path

    from ...project import detect as detect_project
    from ..store import StoreCorrupt

    root = Path(ctx.root)
    project = detect_project(root)
    if project is None:
        ctx.output[LEFTOVERS_SCHEMA_KEY] = []
        return
    ctx.output[LEFTOVERS_SCHEMA_KEY] = []
    try:
        contest = _contested(
            root,
            str(ctx.frame.workflow),
            str(getattr(ctx, "subject", "") or ""),
            _session(ctx),
            bool(getattr(ctx.frame, "lock", False)),
        )
    except StoreCorrupt:
        contest = "the state store could not be read: no set-aside"
    if contest:
        return  # a live run's files stay at their paths, out of the flush
    factory = root / ".factory"
    moved: list[tuple[str, Path, Path]] = []
    listed: list[dict] = []
    fault: tuple[str, str] | None = None
    folder = _folder()
    for state_rel in _candidates(root, project):
        path = factory / state_rel
        target = factory / "local" / "leftovers" / folder / state_rel
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            _move(path, target)
        except OSError as exc:
            fault = (str(path), str(exc))
            break
        moved.append((state_rel, path, target))
        listed.append({
            "from": f".factory/{state_rel}",
            "to": f".factory/local/leftovers/{folder}/{state_rel}",
        })
    if fault is not None:
        undone: list[str] = []
        for _state_rel, path, target in reversed(moved):
            try:
                _move(target, path)
            except OSError as exc:
                undone.append(f"{target}: {exc}")
        if not undone:
            _prune_empty_dirs(factory / "local" / "leftovers" / folder)
        message = f"the leftover {fault[0]} could not be moved: {fault[1]}"
        if undone:
            message += "; the moves could not be undone: " + "; ".join(undone)
        from . import Stop

        raise Stop(message)
    if moved:
        ctx.output[LEFTOVERS_SCHEMA_KEY] = listed
        ctx.errors.append(
            "the files of an earlier attempt were set aside under "
            f".factory/local/leftovers/{folder}/"
        )


def _session(ctx) -> str:
    """The calling session's id, from the marker the marker step read."""
    marker = getattr(ctx, "marker", None) or {}
    return str(marker.get("session_id", "") or "")


def _move(path, target) -> None:
    """One move: a failed move leaves the source where it was. A plain
    rename, no copy fall-back: the set-aside moves within the state
    directory, so a failure is a failure — never a copy left at the target
    beside the source, which would half move the file."""
    import os

    os.rename(str(path), str(target))


def _prune_empty_dirs(base) -> None:
    """The empty directories of an undone move set, deepest first: a
    complete undo leaves no trace under ``leftovers``."""
    for candidate in sorted(base.rglob("*"), reverse=True):
        if candidate.is_dir():
            try:
                candidate.rmdir()  # only an empty directory leaves
            except OSError:
                pass  # a directory that still holds something stays
    try:
        base.rmdir()
    except OSError:
        pass


def _folder() -> str:
    """The one folder one survey moves into: a stamp of the survey, no run
    id existing yet (the row runs before ``begin``), unique per call."""
    from ..store import now as now_stamp, random_suffix

    stamp = now_stamp()
    compact = f"{stamp[0:4]}{stamp[5:7]}{stamp[8:10]}T{stamp[11:13]}{stamp[14:16]}{stamp[17:19]}"
    return f"svy-{compact}-{random_suffix(4)}"


from . import Row  # noqa: E402

ROWS = (
    Row("survey", "waits", "leftovers", set_aside),
)
