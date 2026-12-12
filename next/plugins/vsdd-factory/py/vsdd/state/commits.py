"""Flush: the one writer of state commits (topics/state-commits.md; plan
records.md section 3, decision D11).

Called from five places and nowhere else. It takes ``flush.lock`` (a second
flush waits up to 5 seconds and then leaves the work to the holder), checks
the mount, validates every changed file — artifacts with S1's
``check_paths``, the records themselves by schema and cap, ``factory.toml``
by the loader — stages deletions and commits with the hooks path emptied and
signing off, so the product's own hooks never run in the state tree. It
never touches a product branch, a product file or the person's index, and it
raises for nothing: every failure comes back as a result.

A flush called from a sandboxed Bash call cannot write under
``.git/worktrees/`` (the probe of 2026-11-24: Operation not permitted), so a
git failure whose cause is the sandbox comes back in ``error`` naming it; a
flush run from a hook is not sandboxed.
"""

from __future__ import annotations

import json
import os
import shlex
import stat
import time
from pathlib import Path

from .gitrun import GitError, LITERAL_PATHSPECS  # module level: _run_push must catch GitError by name
from .store import StoreBusy, StoreCorrupt, StoreRefused, read_record, root_of

__all__ = ["flush"]  # the facade lists only state-api names; the sync reads
# the public names contains, merge_base, sandbox_cause and is_commit below.


def contains(run_git, base, inner: str, outer: str) -> bool:
    """Whether the commit ``inner`` is contained in ``outer``: git's
    ``merge-base --is-ancestor`` exit 0 is yes, exit 1 is no, and a missing
    object (128) answers no, which refuses rather than pushes blind. Any
    other fault is not an answer: it rises to the caller (plan
    records-locks 5.1). The one home; the push and the sync read it."""
    try:
        run_git(base, "merge-base", "--is-ancestor", inner, outer)
        return True
    except GitError as exc:
        if exc.returncode in (1, 128):
            return False
        raise


def merge_base(run_git, base, one: str, other: str) -> str:
    """The merge base, or ``''`` for unrelated histories — git exits 1 and
    prints nothing for that and only that; any other fault rises to the
    caller, so a timeout never reads as unrelated histories (finding
    WR-records-locks-6)."""
    try:
        return run_git(base, "merge-base", one, other).strip()
    except GitError as exc:
        if exc.returncode == 1:
            return ""
        raise


def sandbox_cause(message: str, stderr: str) -> str | None:
    """The sandbox-named cause of a git fault, or ``None`` when the fault is
    not the write ban: the one home of the wording, shared by flush and the
    push (plan records-locks 3.4, promise 3.4)."""
    return _sandbox_cause(message, stderr)


def is_commit(value: str) -> bool:
    """Whether ``value`` spells a commit id (the digests' rule, one home)."""
    return _is_commit(value)

FLUSH_WAIT = 5.0

#: The whole push's budget for its network calls together (plan
#: records-locks 3.4, after the sync's 60 s inside a foreground command).
PUSH_BUDGET = 60.0

#: State paths are passed to ``git add`` / ``git rm --cached`` / ``git commit
#: --only`` as pathspecs, and git reads glob characters (``* ? [ ]``) and a
#: leading ``:`` as patterns and pathspec magic. Records carry person-chosen
#: names, so the pathspecs are literal: a valid ``[ab].md`` must not drag a
#: rejected neighbour ``a.md`` into the commit (finding
#: step3-records-fix-3-C1-1).
#:
#: Literal mode is forced on with the other three global pathspec settings
#: forced off (git reads ``0`` as off): with a person's
#: ``GIT_ICASE_PATHSPECS=1`` or ``GIT_GLOB_PATHSPECS=1`` inherited, literal
#: alone makes git exit 128 — the 'literal' pathspec setting is incompatible
#: with all other global pathspec settings — and every flush with changes
#: would fail (finding step3-records-fix-3-C2-1). The env this dict leaves
#: alone cannot bite the commands flush runs: the repository-locating
#: ``GIT_DIR`` / ``GIT_WORK_TREE`` / ``GIT_INDEX_FILE`` (and the deeper object
#: and common-dir keys) are stripped for every git call in :mod:`gitrun`;
#: ``GIT_CONFIG_*`` and the author and committer variables change only the
#: commit's metadata, which is the person's identity by design. The four
#: settings' one home is :data:`vsdd.state.gitrun.LITERAL_PATHSPECS`
#: (finding ORCH-882): this module and the flag scanner read the one
#: object, and the call carries it by ``env=``, not by the process
#: environment.
_LITERAL_PATHSPECS = LITERAL_PATHSPECS

_SANDBOX_MARKS = ("operation not permitted", "sandbox")

_CLEAN = {"ok": True, "state": "clean", "commit": "", "files": [], "rejected": [], "error": ""}


def flush(root, reason: str, *, run: str = "", paths=None) -> dict:
    """Commit the tracked state files that changed. ``ok`` is false for
    ``partial``, ``failed`` and a non-empty ``rejected``. States:
    ``committed``, ``clean``, ``partial``, ``busy``, ``failed``. Flush never
    raises (PR4C-08): every failure, seen or surprise, comes back as a
    result.

    ``paths`` (plan team-sync 3.2): the state-relative paths a partial
    flush commits, one ending ``/`` a subtree; ``None`` is the whole flush
    as always; ``()`` commits nothing and answers ``clean``. A whole flush
    leaves the leftovers row's candidates out of its commit, for every
    caller (ORCH-182): the survey's row sets them aside. When the runs tree
    cannot be read, the selection stands down to its classified half and
    the answer names the fault (fix-run-leftovers-r3-C1-2): the rest still
    commits. A whole flush leaves out, beside them, a never-committed
    record under the covers of a claim this clone's own sync reported lost
    while the claim of the scope is absent from the mount (ORCH-2251): the
    run whose claim was taken away by hand writes no more of its unit to
    the remote (T-HOLD, scenario 9). The loss is over — and the exclusion
    with it — where this clone holds a claim of the scope again, its take
    having cleared the lost list, or where this clone closes the cycle
    itself. The way back ``status`` names ``vsdd claim take``, which
    answers that the scope is free and names the workflow's start; the
    workflow started again takes the claim, and its closing checkpoint
    publishes the record with the claim's removal."""
    from .store import locked

    root = root_of(root)
    try:
        with locked(root, "flush.lock", wait=FLUSH_WAIT):
            return _flush_locked(root, reason, run=run, paths=paths)
    except StoreBusy:
        return {**_CLEAN, "state": "busy", "error": "another flush is running; it does the work"}
    except GitError as exc:
        return _failure(str(exc), exc.stderr)
    except Exception as exc:  # a surprise is a state failure, never a raise
        return _failure(f"flush failed unexpectedly: {exc!r}", "")


def _flush_locked(root: Path, reason: str, *, run: str, paths=None) -> dict:
    from ..config import ConfigError, load as load_config
    from .artifacts import changed_paths
    from .gitrun import GitError, git as run_git
    from .mount import mounted

    base = root / ".factory"
    if not mounted(root):
        return {
            **_CLEAN,
            "ok": False,
            "state": "partial",
            "error": "the state directory is not mounted on the state branch",
        }
    try:
        changed = changed_paths(root)
        # Deletions too (D11): a record deleted from the tree is staged and
        # committed like any other change. And the index's own leftovers (a
        # killed flush staged work it never committed), whose both sides a
        # staged rename carries — status pairs them into one R record, so the
        # index diff, not the status, is what lists them.
        changed = sorted(
            set(changed) | set(_deleted_paths(root)) | set(_staged_paths(root))
        )
    except GitError as exc:
        return _failure(str(exc), exc.stderr)
    if paths is None:
        # The leftovers row's candidates (ORCH-182, the round's ruling): a
        # whole flush — the survey's opening flush, the closing checkpoint,
        # the compaction flush, `vsdd status --fix`, the delivery, the cycle
        # close, the brief's checkpoint, the team sync — leaves the
        # unrecorded attempt files the next survey's row will set aside out
        # of its commit, so no caller makes one tracked before the row can
        # move it: a file of a create-only state class is committed only
        # once a done stage's record names it. A flush given ``paths=`` is
        # unchanged: its caller chose.
        #
        # A store fault stands the selection down to its classified half
        # (fix-run-leftovers-r3-C1-2): the runs tree unreadable — a run
        # record that does not parse — costs the walk
        # over the done records, never the whole flush, which commits the
        # rest and names the fault in its answer.
        from .surveys.row_leftovers import candidates as leftovers_candidates
        from .surveys.row_leftovers import classified as leftovers_classified
        from .store import StoreError

        fault = ""
        try:
            excluded = set(leftovers_candidates(root))
        except StoreError as exc:
            excluded = set(leftovers_classified(root))
            fault = f"the leftovers selection stood down to the classified half: {exc}"
        if excluded:
            changed = [
                rel for rel in changed if rel[len(".factory/"):] not in excluded
            ]
        # A claim this clone's own sync reported lost (the flush row's lost
        # list, T-HOLD): the records under its covers that no commit of the
        # state branch holds yet stay out of the commit while the claim of
        # the scope is absent from the mount — the run whose claim was taken
        # away by hand publishes nothing more of the unit behind it
        # (ORCH-2251, scenario 9). The loss is over, and the scope's entry
        # leaves the list, where this clone takes the scope's claim again
        # (claims.take's clearing) or closes the cycle itself: the close
        # clears the cycle's entries behind its first flush, its first head
        # check and the guard's ask for the cycle record's path, in
        # cycles.py::cycle_close (the ruling (P2) of
        # co-final-product-468-r2), and the whole flush it runs behind that
        # clearing commits the records this selection held back; that
        # flush's HEAD is the close's archive commit, so the close's
        # pruning removes no record that was never committed. A close
        # refused at its first flush, at its first head check or by the
        # guard keeps every entry, and the next sync publishes nothing of
        # the lost run's record; where the second flush fails the close
        # writes the entries back; a close refused behind the clearing, at
        # its second head check or at the cycle record's write (a record
        # over its cap), leaves the entries cleared and the record
        # committed, as the trunk before this cure did at the close's first
        # flush (ORCH-2418). The way back `status` names is
        # `vsdd claim take`, which answers that the scope is free and names
        # the workflow's start; the workflow started again takes the claim,
        # and its closing checkpoint publishes the record.
        lost_paths, lost_fault = _lost_claim_paths(root, base, changed)
        if lost_fault and not fault:
            fault = lost_fault
        if lost_paths:
            changed = [
                rel for rel in changed
                if rel[len(".factory/"):] not in lost_paths
            ]

        def named(answer: dict) -> dict:
            if fault and not answer.get("error"):
                return {**answer, "error": fault}
            return answer
    else:

        def named(answer: dict) -> dict:
            return answer
    if paths is not None:
        changed = _in_paths(changed, tuple(paths))  # paths are state-relative
    if not changed:
        return named(dict(_CLEAN))

    try:
        config = load_config(base / "factory.toml")
        cfg = getattr(config, "data", config)
    except ConfigError as exc:
        return named({
            **_CLEAN,
            "ok": False,
            "state": "failed",
            "rejected": [{"path": ".factory/factory.toml", "problems": [str(exc)]}],
            "error": "factory.toml does not load",
        })

    # Team use on, two added branches read sync.stamp before anything is
    # staged (plan team-sync 3.2): the clone's identity and record (M-WHO,
    # M-NOREC), and T-LOCAL's refusal of every tracked path under
    # .factory/local/ — one judgement with the rest of the flush's per-file
    # refusal, asked through refused_paths below
    # (co-final-product-43-r2-C1-1).
    stamp_text = _team_stamp(root, cfg)
    if stamp_text:
        return named({
            **_CLEAN,
            "ok": False,
            "state": "failed",
            "rejected": [],
            "error": stamp_text,
        })
    problems_by_path = refused_paths(root, changed, cfg)
    # A changed path git lists with a trailing slash is a nested repository:
    # an embedded git repository under the state tree, which no command of
    # the product makes (co-final-product-276-r2-C1-2). Handed to staging it
    # ends `git add` in its exit 128 -- a repository with no commit checked
    # out, which failed the whole flush and left even the checkpoint's own
    # record uncommitted -- or, with a commit in it, is staged as a gitlink
    # (mode 160000) a later commit of the index would take. The flush refuses
    # such a path and names it, the way the artifact-kind check names a file
    # it refuses: left uncommitted, never handed to git add, the rest
    # committed. The ask sits here, not in refused_paths: the status's
    # validate_failed check asks that function over the changed files too,
    # and its answer is held to the base.
    for rel in changed:
        if rel.endswith("/"):
            problems_by_path.setdefault(rel, []).append(
                f"nested_repository: {rel} is a nested git repository; the "
                "flush leaves it uncommitted"
            )

    rejected = [
        {"path": rel, "problems": problems_by_path[rel]}
        for rel in changed
        if rel in problems_by_path
    ]
    valid = [rel for rel in changed if rel not in problems_by_path]
    if not valid:
        return named({
            **_CLEAN,
            "ok": False,
            "state": "partial",
            "rejected": rejected,
            "error": "nothing committed; every changed file was refused"
            + _refusal_reasons(rejected, root),
        })
    try:
        trailer_run = run or _live_lock_run(root)
        # With team use on the message is built again (plan team-sync 3.2):
        # `Code-Head:` the remote-tracking head of the integration branch
        # (`-` when unread), and the trailers `Clone: <id>`, `Plugin:
        # <version>`.
        team = _team_on(cfg)
        message = _message(
            reason,
            trailer_run,
            _integration_head(run_git, root, remote_tracking=team),
            clone_id=_clone_id(root) if team else "",
            plugin_version_=_plugin_version() if team else "",
        )
        state_rels = [rel[len(".factory/") :] for rel in valid]
        # A path gone from the worktree is staged with rm --cached: add -A
        # refuses a path that is in neither the worktree nor the index, which
        # a deletion staged by a killed flush (or by an earlier flush) is.
        # The stands-ask never raises (ORCH-1382): a path behind a folder
        # that can be listed and not entered goes to the gone half — left
        # uncommitted, the answer every interpreter gives.
        existing = [rel for rel in state_rels if _stands(base / rel)]
        gone = [rel for rel in state_rels if not _stands(base / rel)]
        # A path under local/ that the index already holds is staged alone
        # with -f (co-spec-delivery-team-C1-1): git refuses an ignored path
        # otherwise, and with team use off the whole flush failed with it,
        # valid records and all. An untracked path under local/ is never
        # added: T-LOCAL's refusal runs while team use is on, and a team-off
        # flush adds none of them. A path under local/ that the index does
        # not hold — the person's own `git rm --cached`, file kept — is kept
        # out of the commit too: `commit --only` takes a named path from the
        # worktree, and the untrack would be undone at this flush and ride
        # every later push. The person's staged deletion stays in the index
        # for their own commit. That exclusion covers an EXISTING path only
        # (the ruling W4 of fix-push-rewind-r2): the deletion of a path
        # under local/ that the last commit holds is committed with the
        # records beside it, as the base committed it — a gone path is never
        # in the index's existing locals, and the tool stages no deletion
        # that it does not commit (fix-push-rewind-C2-1).
        forced: list[str] = []
        local_held: set[str] = set()
        local = [rel for rel in existing if rel.startswith("local/")]
        if local:
            local_held = set(
                run_git(base, "ls-files", "-z", "--", *local, env=_LITERAL_PATHSPECS)
                .split("\0")
            )
            forced = [rel for rel in local if rel in local_held]
            existing = [rel for rel in existing if rel not in local]
        untracked_local = {rel for rel in local if rel not in local_held}
        for start in range(0, len(existing), 40):
            chunk = existing[start : start + 40]
            run_git(base, "add", "-A", "--", *chunk, env=_LITERAL_PATHSPECS)
        for start in range(0, len(forced), 40):
            chunk = forced[start : start + 40]
            run_git(base, "add", "-f", "--", *chunk, env=_LITERAL_PATHSPECS)
        if gone:
            for start in range(0, len(gone), 40):
                chunk = gone[start : start + 40]
                run_git(
                    base, "rm", "--cached", "-q", "--ignore-unmatch", "--", *chunk,
                    env=_LITERAL_PATHSPECS,
                )
        # A new file staged by a killed flush and deleted since ('AD') is gone
        # from index and HEAD alike once staging ran, and commit --only refuses
        # a pathspec no file matches. Commit what staging left that differs
        # from HEAD — with renames off, so a delete-plus-add pair of a renamed
        # record lists both its paths and the deletion is committed with the
        # addition (S3R-records-C2-1); with rename detection git prints only
        # the new name and the old path would stay staged, wedging every
        # later flush.
        differing = set(
            run_git(base, "diff", "--cached", "--name-only", "--no-renames", "-z").split("\0")
        )
        commit_rels = [
            rel for rel in state_rels if rel in differing and rel not in untracked_local
        ]
        if not commit_rels:
            # Staging cancelled every valid change; only the rejected files,
            # unstaged, can stand between the tree and clean.
            return named({
                **_CLEAN,
                "ok": not rejected,
                "state": "partial" if rejected else "clean",
                "rejected": rejected,
                "error": "" if not rejected else "some changed files stay uncommitted"
                + _refusal_reasons(rejected, root),
            })
        # git config exits 1 when the key is unset; that is the answer, not
        # an error (the no-identity fallback must be reachable).
        identity = run_git(base, "config", "user.email", check=False).strip()
        args = [
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "--only",
            "-m",
            message,
            "--",
            *commit_rels,
        ]
        if not identity:
            args = ["-c", "user.name=vsdd-factory", "-c", "user.email=vsdd-factory@example.invalid", *args]
        run_git(base, *args, env=_LITERAL_PATHSPECS)
        commit = run_git(base, "rev-parse", "HEAD")
        return named({
            "ok": not rejected,
            "state": "partial" if rejected else "committed",
            "commit": commit,
            "files": commit_rels,
            "rejected": rejected,
            "error": "" if not rejected else "some changed files stay uncommitted"
            + _refusal_reasons(rejected, root),
        })
    except GitError as exc:
        return _failure(str(exc), exc.stderr)


def _lost_claim_paths(root: Path, base: Path, changed: list[str]) -> tuple[set[str], str]:
    """ORCH-2251's whole-flush selection: the state-relative paths of
    ``changed`` that lie under the covers of a claim this clone's own sync
    reported lost (the flush row's ``lost`` list,
    :func:`vsdd.state.claims_sync.flush_row`, T-HOLD) and whose claim is
    absent from the mount — :func:`vsdd.state.claims.read` answers ``None``
    for an absent claim file, the one reading that excludes — limited to
    the records no commit of the state branch's ``HEAD`` holds yet, so a
    record already committed publishes its later changes as any other
    change does. A claim of the scope that stands in the mount — this
    clone's or another clone's, the sync's set-asides being the base's own
    case — ends the exclusion for that flush. The scope and the cycle are
    read from the sync's lost record; the covering is the guard's own
    bound reading (:func:`vsdd.state.claims.bound_covering`). The
    exclusion's exits are the lost list's own clearings
    (:func:`vsdd.state.claims_sync.forget_lost` at the take,
    :func:`vsdd.state.claims_sync.forget_lost_cycle` at the close): the
    way back ``status`` names ``vsdd claim take``, which answers that the
    scope is free and names the workflow's start; the workflow started
    again takes the claim, and its closing checkpoint publishes the
    record. Team use off judges nothing (T-HOLD is a team check). Answers
    ``(paths, fault)``: the paths to leave out and a fault text for a
    selection that stood down (a corrupt flush row, a git that cannot
    answer), never a raise — the flush commits the rest."""
    from .claims import bound_covering, read as read_claim, team_on
    from .claims_sync import flush_row as claims_flush_row
    from .gitrun import GitError, git as run_git
    from .store import StoreCorrupt

    if not team_on(root):
        return set(), ""
    try:
        lost = claims_flush_row(root).get("lost") or []
    except StoreCorrupt as exc:
        return set(), f"the lost-claim selection stood down: {exc}"
    lost_by_scope = {}
    for entry in lost:
        scope = str((entry or {}).get("scope", "") or "")
        cycle = str((entry or {}).get("cycle", "") or "")
        if scope and cycle:
            lost_by_scope.setdefault(scope, set()).add(cycle)
    if not lost_by_scope:
        return set(), ""
    candidates: set[str] = set()
    for rel in changed:
        state_rel = rel[len(".factory/"):]
        for scope_id, cycle, _kind in bound_covering(state_rel):
            if cycle not in lost_by_scope.get(scope_id, ()):
                continue
            if read_claim(root, cycle, scope_id) is None:
                candidates.add(state_rel)
                break
    if not candidates:
        return set(), ""
    try:
        committed = set(
            run_git(base, "ls-tree", "-r", "--name-only", "-z", "HEAD").split("\0")
        )
    except GitError as exc:
        return set(), f"the lost-claim selection stood down: {exc}"
    return {rel for rel in candidates if rel not in committed}, ""


def _stands(path: Path) -> bool:
    """Whether a changed path stands, asked without raising (ORCH-1382).
    The ask is ``os.path.exists`` in a try, where ``pathlib.Path.exists``
    re-raised every OSError but ENOENT, ENOTDIR, EBADF and ELOOP until
    3.14: an OSError — a state folder that can be listed and not entered,
    whose search bit is taken away, among the causes — reads as "not there
    to commit", the answer 3.14's ``Path.exists`` gives, and the path is
    left uncommitted. The ask follows symbolic links as ``Path.exists``
    does (``os.path.lexists``, the round's first spelling, did not): a
    dangling link reads as "not there to commit" too, on every
    interpreter. On 3.11 to 3.13 the old pathlib ask made the whole flush
    die with the interpreter's ``PermissionError`` and commit nothing,
    where the page's sentence (topics/state-commits.md, "What flush
    does", point 3) has the checkpoint's own record committed. The
    leftovers selection makes the same reading for its own is-file ask
    (``vsdd.state.surveys.row_leftovers._is_file``, ORCH-1522): one
    reading, two homes, neither importing the other."""
    try:
        return os.path.exists(path)
    except OSError:
        return False


def refused_paths(root: Path, rels, cfg) -> dict[str, list[str]]:
    """The changed files the flush refuses, each with its reasons (one home
    for the flush's whole per-file refusal, co-final-product-43-r2-C1-1,
    with one exception: a nested repository — a changed path git lists
    with a trailing slash — which ``_flush_locked`` refuses beside it
    under ``nested_repository``, so that the status's ``validate_failed``
    answer keeps the base's: co-final-product-276-r2-C1-2):
    a tracked path under ``.factory/local/`` while team use is on
    (T-LOCAL), an error of ``check_paths`` with the references off, a
    record file its validator refuses (``_record_problem``) and a tracked
    record file no validator claims. ``rels`` are the changed paths as
    :func:`vsdd.state.artifacts.changed_paths` spells them
    (``.factory/``-prefixed); ``cfg`` is the loaded configuration's data.
    ``_flush_locked`` asks it with the same effect its inline judgement
    had. The status's ``validate_failed`` check asks it over the changed
    files as ``changed_paths`` reads them (state/status_checks.py) — not
    over the flush's own selection: the flush also judges the deletions
    it stages and the paths a killed flush left staged, and sets the
    leftovers row's candidates aside, so a file the flush refuses can
    stand outside the status's reading."""
    from .artifacts import check_paths

    problems: dict[str, list[str]] = {}
    if _team_on(cfg):
        for rel in rels:
            local_part = _local_path_part(rel)
            if local_part is not None:
                problems.setdefault(rel, []).append(f"local_path: {local_part}")
    # Only the changed files are checked (PL3-3), and never a deleted one: a
    # deletion has no text to judge, and capping it would stat a missing file.
    # The stands-ask never raises (ORCH-1382): a changed file behind a folder
    # that can be listed and not entered reads as absent to commit, never as
    # the interpreter's PermissionError.
    present = [rel for rel in rels if _stands(root / rel)]
    for problem in check_paths(root, present, config=cfg, references=False):
        if problem.severity == "error":
            problems.setdefault(problem.rel, []).append(f"{problem.code}: {problem.message}")
    for rel in present:
        name = rel[len(".factory/") :]
        detail = _record_problem(root, name)
        if detail is None and _record_folders(name):
            detail = [
                f"no_validator: {name} is a tracked record file no validator claims; "
                "register it in vsdd.state.commits.record_kinds (topics/state-commits.md)"
            ]
        if detail:
            problems.setdefault(rel, []).extend(detail)
    return problems


def _refusal_reasons(rejected: list[dict], root: Path) -> str:
    """The refused files each with its first problem, as the rejection rows
    carry them (ORCH-688) — a file the holdout wall keeps from a caller
    excepted (ORCH-1236), and a file whose reading crosses a link with them
    (co-final-product-154-r3, ORCH-1319): a rejected row whose path lies
    under ``.factory/holdout/`` gives the sentence nothing, neither its name
    nor a word of its problem (a problem's text carries the file's path, its
    absolute place, and may quote its content), so a flush whose refused
    files all stand inside the wall answers the base's sentence byte for
    byte, and a flush that also refuses a file outside the wall says that
    file's reason as ever. A rejected row whose file is a symbolic link, or
    stands behind one below the state directory, and a rejected row whose
    file is a regular file bearing more than one name, are silent by the
    same measure (:func:`_reads_through_a_link`: a second name of a walled
    file would otherwise say the walled file's problem under that name,
    where the base named no file), whatever the link leads to; a row whose
    file is gone at the flush keeps its reason. The one question ``is this
    path inside a wall`` is the state layer's own,
    :func:`vsdd.state.steps.under_holdout`, asked by an import inside the
    function as ``verdicts.is_walled`` asks it; the clauses are by the path
    alone, for every caller alike, the flush being handed no caller. The
    sentence a person reads names why, where it names the file, and the
    status's ``validate_failed`` line sends the reader to ``vsdd validate``
    for the rest. Empty when nothing was refused, so a flush that refuses
    nothing reads as before."""
    from .steps import under_holdout

    parts: list[str] = []
    for row in rejected:
        path = str(row.get("path", ""))
        if under_holdout(path):
            continue
        problems = row.get("problems") or []
        if _reads_through_a_link(root, path):
            continue
        first = str(problems[0]) if problems else ""
        parts.append(f"{path}: {first}" if first else path)
    return "".join(f"; {part}" for part in parts)


def _reads_through_a_link(root: Path, rel: str) -> bool:
    """Whether the file a rejection row names is a symbolic link, or stands
    behind one below the state directory, or is a regular file bearing more
    than one name (co-final-product-154-r3, ORCH-1319). The row's path is
    walked part by part below the REAL place of the state directory, each
    part asked by ``lstat``, none followed: nothing at or above the state
    directory is asked, so a project whose root is reached through a link
    is read as its own files stand — a clause that compares the whole
    path's real place with its spelling from the root would silence every
    file of such a project. Any part that is a symbolic link, the last part
    or one before it, makes the row silent, whatever the link leads to: a
    walled file, a file of another class, a place outside the state
    directory, nothing at all. A regular file whose name count is above one
    is silent too, wherever its other name stands. Nothing stands where a
    part is asked and the file is gone at that moment: the row keeps its
    reason; an ``lstat`` that fails for any other reason (a folder that
    cannot be searched) decides nothing and the row keeps its reason."""
    import os

    parts = [part for part in rel.split("/") if part and part != "."]
    if parts and parts[0] == ".factory":
        parts = parts[1:]
    here = os.path.realpath(root / ".factory")
    last = len(parts) - 1
    for index, part in enumerate(parts):
        here = os.path.join(here, part)
        try:
            infos = os.lstat(here)
        except OSError:
            # nothing stands there (gone at this moment), or the place
            # cannot be asked: the row keeps its reason
            return False
        if stat.S_ISLNK(infos.st_mode):
            return True
        if index == last and stat.S_ISREG(infos.st_mode) and infos.st_nlink > 1:
            return True
    return False


def _deleted_paths(root: Path) -> list[str]:
    """Tracked files deleted from the state worktree, as project-relative
    paths: the ``D`` records of ``git status``, which :func:`changed_paths`
    leaves out. A deletion is staged with ``rm --cached`` and committed like
    any other change (decision D11)."""
    from .gitrun import git as run_git

    raw = run_git(root / ".factory", "status", "--porcelain=v1", "-z", "-uall")
    records = raw.split("\0")
    deleted: list[str] = []
    index = 0
    while index < len(records):
        record = records[index]
        index += 1
        if not record:
            continue
        flag, name = record[:2], record[3:]
        if flag[0] in ("R", "C") and index < len(records):
            index += 1  # the paired original path follows each R/C record
        if "D" in flag and "?" not in flag:
            deleted.append(".factory/" + name)
    return deleted


def _staged_paths(root: Path) -> list[str]:
    """Paths the index already carries but HEAD does not, as project-relative
    paths: the work a killed flush staged and never committed. Status pairs a
    staged rename into one ``R`` record, which the two status readers pass
    over, so the index itself is read — with renames off, which lists the old
    and the new path of a rename both. Spaces and non-ASCII names come back
    whole: ``-z`` output is NUL-separated and never C-quoted."""
    from .gitrun import git as run_git

    raw = run_git(root / ".factory", "diff", "--cached", "--name-only", "--no-renames", "-z")
    return [".factory/" + name for name in raw.split("\0") if name]


def _failure(message: str, stderr: str) -> dict:
    return {
        **_CLEAN,
        "ok": False,
        "state": "failed",
        "error": _cause(message, stderr),
    }


def _cause(message: str, stderr: str) -> str:
    """Name the sandbox when git's failure is the Bash sandbox's write ban."""
    return _sandbox_cause(message, stderr) or message


def _sandbox_cause(message: str, stderr: str) -> str | None:
    """The sandbox-named cause of a git fault, or ``None`` when the fault is
    not the write ban: the one home of the wording, shared by flush and the
    push (plan records-locks 3.4, promise 3.4)."""
    detail = f"{message} {stderr}".lower()
    if not any(mark in detail for mark in _SANDBOX_MARKS):
        return None
    return (
        f"{message} (the Bash sandbox refuses writes under .factory/.git; run flush "
        "from a hook, which is not sandboxed, or outside the sandbox)"
    )


def record_kinds() -> list[dict]:
    """The tracked record kinds flush validates, one row per kind — the table
    beside the artifact registry (topics/state-commits.md). Each row carries
    ``kind`` (a name for the test), ``claim`` (a predicate on the
    state-relative path), ``schema`` (a shipped schema name or ``None``),
    ``cap`` (a byte cap or ``None``) and ``parse`` (whether the file must
    parse as a JSON record).

    A new tracked record kind must register its row here in the same step as
    it first lands in the state tree: flush refuses a tracked file under the
    record folders that no row claims, naming it, so a kind added later
    cannot ride into a commit unchecked (finding S3B-records-2)."""
    from .claims import CLAIM_CAP
    from .cycles import CLOSURE_CAP
    from .decisions import PACKET_CAP, RECORD_CAP
    from .gate_evidence import EVIDENCE_CAP

    def under(name: str, marker: str) -> bool:
        return name.startswith("cycles/") and marker in name

    return [
        {
            "kind": "cycle-record",
            "claim": lambda name: under(name, "/") and name.endswith("/cycle.json"),
            "schema": "cycle-record",
            "cap": None,
            "parse": True,
        },
        {
            "kind": "closure-record",
            "claim": lambda name: under(name, "/units/") and name.endswith(".json"),
            "schema": "closure-record",
            "cap": CLOSURE_CAP,
            "parse": True,
        },
        {
            "kind": "decision-record",
            "claim": lambda name: under(name, "/decisions/") and name.endswith(".json"),
            "schema": "decision-record",
            "cap": RECORD_CAP,
            "parse": True,
        },
        {
            "kind": "decision-packet",
            "claim": lambda name: under(name, "/decisions/") and name.endswith(".md"),
            "schema": None,
            "cap": PACKET_CAP,
            "parse": False,
        },
        {
            "kind": "notes",
            "claim": lambda name: name == "notes.json",
            "schema": None,
            "cap": None,
            "parse": True,
        },
        {
            "kind": "work-claim",
            "claim": lambda name: (
                name.startswith("cycles/") and "/claims/" in name
                and name.endswith(".json")
            ),
            "schema": "work-claim",
            "cap": CLAIM_CAP,
            "parse": True,
        },
        {
            "kind": "red-copy",
            "claim": lambda name: (
                name.startswith("cycles/") and "/red/" in name
                and name.endswith(".json")
            ),
            "schema": "evidence-record",
            "cap": EVIDENCE_CAP,
            "parse": True,
        },
    ]


def _record_folders(name: str) -> bool:
    """Whether ``name`` lies in a record folder whose tracked files flush
    refuses to commit unchecked: the cycles tree and the notes file. A file
    outside them is the artifact registry's or the loader's to judge."""
    return name == "notes.json" or name.startswith("cycles/")


def _claiming_row(name: str) -> dict | None:
    """The row of :func:`record_kinds` that claims ``name``, if any."""
    for row in record_kinds():
        if row["claim"](name):
            return row
    return None


def _record_problem(root: Path, name: str) -> list[str] | None:
    """Problems of a tracked record file, judged by the row that claims it;
    ``None`` when no validator claims the file. The caller turns ``None`` on
    a record-folder file into a refusal naming the file (finding
    S3B-records-2). Every other changed file — the artifacts ``check_paths``
    already judged, the tracked ``.gitignore``, the machine records under
    ``local/`` — is left alone here; ``factory.toml`` is the loader's."""
    row = _claiming_row(name)
    if row is None:
        return None
    problems: list[str] = []
    record = None
    if row["parse"]:
        try:
            record = read_record(root / ".factory" / name)
        except StoreCorrupt as exc:
            return [f"corrupt: {exc}"]
    if record is not None and row["schema"] is not None:
        problems.extend(_schema_problems(record, row["schema"]))
    if row["cap"]:
        problems.extend(_cap_problems(root, name, row["cap"]))
    return problems


def _cap_problems(root: Path, name: str, cap: int) -> list[str]:
    size = (root / ".factory" / name).stat().st_size
    if size > cap:
        return [f"over_cap: {name} is {size} bytes; the cap is {cap}"]
    return []


def _schema_problems(record: dict, schema: str) -> list[str]:
    from ..schema import validate
    from .store import schema_of

    return [str(error) for error in validate(record, schema_of(schema))[:5]]


def _live_lock_run(root: Path) -> str:
    """The one live lock's run, for the ``Run:`` trailer. More than one live
    run — a hotfix scope beside the integration one — names no single run
    and the trailer is ``-`` (plan records-locks 3.3). Flush never raises,
    so a corrupt lock.json or run.json is no live run here, not an error."""
    from .locks import lock_entries
    from .store import StoreCorrupt

    try:
        entries = lock_entries(root)
    except StoreCorrupt:
        return ""
    live: list[str] = []
    for entry in entries:
        run_id = entry.get("run", "")
        if not run_id:
            continue
        try:
            record = read_record(
                root / ".factory" / "local" / "runs" / run_id / "run.json"
            )
        except StoreCorrupt:
            continue
        if record is not None and record.get("ended", "") == "":
            live.append(run_id)
    if len(set(live)) == 1:
        return live[0]
    return ""


def _integration_head(run_git, root: Path, *, remote_tracking: bool = False) -> str:
    from ..config import ConfigError, load as load_config
    from .gitrun import GitError

    try:
        config = load_config(root / ".factory" / "factory.toml")
        data = getattr(config, "data", config)
        branches = (data.get("branches") or {}) if isinstance(data, dict) else {}
        integration = branches.get("integration", "develop")
        if remote_tracking:
            from .remotes import branch_remote

            choice = branch_remote(root, integration)
            if not choice.ok:
                return "-"
            return run_git(root, "rev-parse", "--short=12",
                           f"refs/remotes/{choice.remote}/{integration}")
        return run_git(root, "rev-parse", "--short=12", integration)
    except (GitError, ConfigError):
        return "-"


def _team_on(cfg: dict) -> bool:
    """The sync's one answer, read through the public name (finding
    WR-team-sync-18: this file kept a private duplicate)."""
    from .sync import team_on

    return team_on(cfg)


def _team_stamp(root: Path, cfg: dict) -> str:
    """The flush's team question (plan team-sync 3.2): ``sync.stamp``'s
    text — M-WHO or M-NOREC — when team use is on, ``""`` when the commit
    may be made or team use is off."""
    try:
        from .sync import stamp

        return stamp(root, cfg)
    except Exception as exc:  # the stamp's fault is a flush failure, not a raise
        return f"the team checks could not run: {exc!r}"


def _local_path_part(rel: str) -> str | None:
    """The message of a tracked changed path under ``.factory/local/`` —
    T-LOCAL's refusal, ``None`` when the path is not one."""
    marker = ".factory/local/"
    if not rel.startswith(marker):
        return None
    return f"{rel} is under .factory/local/, which never leaves the clone"


def _in_paths(changed: list[str], paths: tuple[str, ...]) -> list[str]:
    """The changed paths the partial flush commits (plan team-sync 3.2):
    a path equal to one named, or under one that ends ``/``. ``paths`` are
    state-relative — ``factory.toml``, ``cycles/<id>/`` — while ``changed``
    is project-relative (``.factory/``-prefixed)."""
    files = {p.rstrip("/") for p in paths if not p.endswith("/")}
    trees = tuple(p for p in paths if p.endswith("/"))
    out = []
    for rel in changed:
        state_rel = rel[len(".factory/"):] if rel.startswith(".factory/") else rel
        if state_rel in files:
            out.append(rel)
            continue
        for tree in trees:
            if state_rel.startswith(tree):
                out.append(rel)
                break
    return sorted(out)


def _message(reason: str, trailer_run: str, integration_head: str, *, clone_id: str = "",
             plugin_version_: str = "") -> str:
    lines = [f"factory: {reason}", "", f"Run: {trailer_run or '-'}"]
    lines.append(f"Code-Head: {integration_head or '-'}")
    if clone_id:
        lines.append(f"Clone: {clone_id}")
    if plugin_version_:
        lines.append(f"Plugin: {plugin_version_}")
    return "\n".join(lines)


def state_message(root, reason: str, *, run: str = "") -> str:
    """A team flush's message with its trailers (N1's second name,
    wave-4/ORDER.md 6.4; team-claims' hunk): the private ``_message`` as
    the flush builds it, read through the clone record and the plugin's
    version. The claim commit's builders use it — the claims ``take``
    (``claims.COMMIT_TITLE``'s commit), the opening's claim (T-OPEN) and
    the sync rows' in-place commit (``sync._inplace_claims_commit``)."""
    return _message(reason, run, "", clone_id=_clone_id(root),
                    plugin_version_=_plugin_version())


def _clone_id(root: Path) -> str:
    from .clone import clone_read

    try:
        record = clone_read(root)
    except Exception:
        return ""
    return str(record.get("id", "")) if record else ""


def _plugin_version() -> str:
    from .preflight import plugin_version

    return plugin_version() or ""


# ------------------------------------------------------------------ push ---
#
# The state push of the checkpoint (topics/state-commits.md, decision D7):
# no rebase, so no run lock, and ``flush.lock`` across no network call. One
# push carrying a lease on the head just listed, judged by comparing
# commits, never by git's text; the mount is never written; nothing raises.


def push(root, *, budget: float = PUSH_BUDGET) -> dict:
    """Push the state branch when ``state.push`` allows it (decision D7).

    One loop, twice at most, over T (the head this clone last judged — the
    clone record's `sync.remote_head`, or the solo witness
    `.factory/local/push.json` where the clone has no record), H (the
    remote's listed head) and L (the mount's head):
    H absent pushes with an
    absent lease when this clone never saw the branch there, and is
    ``missing`` when it did; H is L is ``synced``; otherwise the remote is
    fetched and judged — T not contained in H is ``rewritten``, H contained
    in L is pushed with the lease H, no merge base of L and H is ``refused``
    with the fresh-init command, and anything else is ``refused`` with the
    commits the remote holds and their authors. A push git did not report
    done lists again: L in the new head is ``synced``, the head unchanged is
    ``refused``, a moved head goes round once more. A clone whose witness is
    empty judges, once, by the head the remote-tracking ref names before the
    push's own fetch, and keeps it when the verdict is ``rewritten``; with
    neither a witness nor a tracking ref it judges no rewrite. A stored head
    that names no commit this clone holds is no witness, and the push judges
    as a clone with none. A push that
    ends ``synced``, pushed or not, leaves the witness at the head the
    remote then holds; where a record stands and its ``flush.lock`` is
    busy, that write is left to the next push that ends ``synced``.

    Never raises: a surprise is ``failed`` with its ``repr``; the budget
    spent is ``unreachable``; the configuration does not load or the mount's
    ``HEAD`` is unborn is ``failed``; the mount is not on the state branch
    is ``partial``. A git fault the Bash sandbox caused is ``failed``, named
    as flush names it (:func:`_cause`); any other listing or fetch fault did
    not reach the remote and is ``unreachable``. Holds no file lock across a
    network call.
    """
    started = time.monotonic()
    try:
        return _push(root, budget=budget, started=started)
    except StoreRefused as exc:
        return _push_result(state="failed", branch=_branch_name(), error=str(exc))
    except Exception as exc:  # a surprise is a state failure, never a raise
        return _push_result(
            state="failed", branch=_branch_name(), error=f"push failed unexpectedly: {exc!r}"
        )


def _branch_name() -> str:
    """The state branch's name, for a result built outside the body that read
    the mount — the one key a catch-all can still know."""
    try:
        from . import mount as mount_module

        return mount_module.STATE_BRANCH
    except Exception:
        return ""


def _push_result(
    *,
    state: str,
    pushed: bool = False,
    remote: str = "",
    branch: str = "",
    head: str = "",
    remote_head: str = "",
    error: str = "",
    authors=(),
) -> dict:
    """Every answer, with every key (plan records-locks 3.4)."""
    ok = state in ("off", "no_remote", "synced")
    return {
        "ok": ok,
        "pushed": bool(pushed),
        "state": state,
        "remote": str(remote),
        "branch": str(branch),
        "head": str(head),
        "remote_head": str(remote_head),
        "error": "" if ok else str(error),
        "authors": [str(name) for name in authors],
    }


def _push(root, *, budget: float, started: float) -> dict:
    from ..config import ConfigError, load as load_config
    from . import mount as mount_module
    from .gitrun import git as run_git

    branch = mount_module.STATE_BRANCH
    base = root_of(root)
    state_base = base / ".factory"

    def spent() -> dict:
        return _push_result(state="unreachable", error="the push budget is spent")

    if budget <= 0 or time.monotonic() - started >= budget:
        return spent()
    try:
        config = load_config(state_base / "factory.toml")
        data = getattr(config, "data", config)
    except ConfigError as exc:
        return _push_result(state="failed", error=f"factory.toml does not load: {exc}")

    # Hunk H, become the sync's outcome (plan team-sync, statement 4): with
    # team use on the push is the sync's, answered in this result's keys,
    # `ok` for `synced` only. The question reads sync.team_on, the one home
    # (finding WR-team-sync-18).
    from .sync import team_on

    if team_on(data):
        from .sync import sync as run_sync

        answer = run_sync(root, "checkpoint", budget=budget)
        return _push_result(
            state=str(answer.get("state", "failed")),
            pushed=bool(answer.get("pushed")),
            remote=str(answer.get("remote", "")),
            branch=branch,
            head=str(answer.get("head", "")),
            remote_head=str(answer.get("remote_head", "")),
            error=str(answer.get("error", "")),
        )
    state_section = (data.get("state") or {}) if isinstance(data, dict) else {}
    if not state_section.get("push", True):
        return _push_result(state="off", branch=branch)
    try:
        head_ref = run_git(state_base, "symbolic-ref", "--quiet", "HEAD", check=False).strip()
        mounted_head = run_git(
            state_base, "rev-parse", "--verify", "--quiet", "HEAD", check=False
        ).strip()
    except GitError as exc:
        return _push_result(state="failed", error=str(exc))
    if head_ref != f"refs/heads/{branch}":
        return _push_result(
            state="partial",
            branch=branch,
            error="the state directory is not mounted on the state branch",
        )
    if not _is_commit(mounted_head):
        return _push_result(state="failed", branch=branch, error="the state branch has no commit yet")

    # One fault handler for everything after the mount's head is read
    # (findings WR-records-locks-6, -7 and -C2-1): a git fault anywhere in
    # the measuring and pushing below is `failed` with the keys that were
    # known — the remote empty until push_remote answers — and the cause
    # from _cause, never a measured verdict over an unread answer.
    remote = ""
    last_error = ""
    try:
        try:
            remote = push_remote(base)
        except StoreRefused as exc:
            # The refusal's own message is the answer (WB-team-core-2, T-REMOTE):
            # branch_remote's remedy, the command that corrects the case it
            # names, addressed to the mount. A git fault of the readings rose
            # as GitError out of push_remote, for the one handler below.
            return _push_result(
                state="refused",
                branch=branch,
                head=mounted_head,
                error=str(exc).replace("run git config ", "run git -C .factory config "),
            )
        if not remote:
            return _push_result(state="no_remote", branch=branch, head=mounted_head)
        # The witness of the head this clone last judged (ORCH-101): the
        # record's `sync.remote_head` — T-PUSH's `reads` — or, where the
        # clone has no record (team use off), the solo witness the push
        # itself keeps — and never git's tracking ref, which every fetch and
        # push moves, the product's own fetch below among them.
        try:
            judged = _judged_head(base)
        except StoreCorrupt as exc:
            # A witness that cannot be read is a fault, not an empty answer:
            # the push never judges blind (WR-records-locks-6, effect 3). The
            # fault already carries the one sentence — the file by its path
            # and the remedy that works — so nothing is prefixed here
            # (fix-push-rewind-C2-3, the ruling W5).
            return _push_result(
                state="failed", branch=branch, remote=remote, head=mounted_head,
                error=str(exc),
            )
        # The starting witness of a clone whose stored one is empty (the
        # ruling W3 of fix-push-rewind-r2): a clone that has fetched the
        # branch before judges by what it fetched — the head the
        # remote-tracking ref names, read HERE, ONCE, before this push's own
        # fetch or lease push moves it — and keeps it when the verdict is
        # `rewritten`. A clone with neither a witness nor a tracking ref
        # judges no rewrite (T-HISTORY's unmeasured row). The ref is read at
        # no other place and is never the witness where a stored one stands
        # (ORCH-101); read again inside the loop, it would name the head the
        # push's own first fetch left there, and the removed commits would
        # ride back at the second attempt (fix-push-rewind-r2-C1-1).
        # A stored witness that names a commit this clone does not hold —
        # the record's or the solo file's, changed by hand or copied from
        # another clone (ORCH-987, the ruling X1 of fix-push-rewind-r3) —
        # is NO WITNESS: both containment reads would answer no, the
        # `rewritten` verdict would never be reached, and the push would go
        # on under a lease and put a removed commit back. Such a push judges
        # as a clone with no witness: by the starting witness read below,
        # once, and the keep-write writes what it judged by, healing the
        # store. Measured with git 2.43.0: with the ^{commit} peel, both an
        # object this store lacks and one that is no commit answer 128
        # (exit 1 comes only from the bare form); exit 128 and exit 1 read
        # as "not held", and any other fault rises to the one handler. A
        # witness that names a commit this clone HOLDS and the mount does
        # not descend from is the ruled way out (T-HISTORY's rebuild) and
        # pushes, whatever made it. The head is kept before the read: in
        # the `missing` condition below, and there alone, it still marks
        # that this clone saw the branch — the `rewritten` judgment stays
        # as X1 rules it (fix-push-rewind-r3-C1-1) — so a set-aside witness
        # with the branch deleted and the tracking ref pruned answers
        # `missing` where an empty-lease push would recreate the branch.
        stored = judged
        if judged:
            try:
                run_git(base, "cat-file", "-e", f"{judged}^{{commit}}")
            except GitError as exc:
                if exc.returncode not in (1, 128):
                    raise
                judged = ""
        start = "" if judged else _tracking_head(run_git, base, remote, branch)
        for _attempt in (1, 2):
            remaining = budget - (time.monotonic() - started)
            if remaining <= 0:
                return spent()
            try:
                listed = remote_head(base, remote, branch, timeout=max(int(remaining), 1))
            except GitError as exc:
                return _network_fault(
                    branch=branch, remote=remote, head=mounted_head, exc=exc
                )
            seen = judged or start
            if listed is None:
                # `missing` too where this clone's witness is empty but the
                # remote-tracking ref stands: this clone has fetched or
                # pushed the branch before, so a push would recreate it and
                # undo a deletion somebody made (fix-push-rewind-C1-2,
                # T-HISTORY's `missing`). The ref is read ONCE, before the
                # loop, as the starting witness of a clone whose stored
                # witness is empty — and from there it both starts the
                # judgment of `rewritten` and marks that this clone saw the
                # branch (the ruling X3 of fix-push-rewind-r3; ORCH-101):
                # the dead second read of the same ref has no other work.
                # A stored witness set aside by the X1 read above marks it
                # too (`stored`): the judgment is X1's — such a witness is
                # no witness — but the branch's having been seen is this
                # clone's own past, and only neither mark reads as a clone
                # that never saw the branch (fix-push-rewind-r3-C1-1).
                if seen or stored:
                    return _push_result(
                        state="missing",
                        branch=branch,
                        head=mounted_head,
                        remote=remote,
                        remote_head="",
                        error=(
                            f"{remote} has no state branch, though this clone saw one there. "
                            "To put it back: git -C .factory -c core.hooksPath=/dev/null push "
                            f"{remote} refs/heads/{branch}:refs/heads/{branch}"
                        ),
                    )
                outcome, last_error, fault = _run_push(
                    run_git, state_base, remote, branch, mounted_head, lease="", remaining=remaining
                )
                if fault:
                    return _push_result(
                        state="failed", branch=branch, remote=remote, head=mounted_head,
                        error=last_error,
                    )
                if outcome:
                    fault = _note_pushed(base, mounted_head)
                    return _push_result(
                        state="partial" if fault else "synced",
                        pushed=True, branch=branch, remote=remote,
                        head=mounted_head, remote_head=mounted_head, error=fault,
                    )
                # Not done and not a sandbox fault: what the remote says now
                # is the answer, git's line only the error text (finding
                # WR-records-locks-1: one rule for every push).
                verdict = _push_not_done(
                    run_git, base, remote, branch, mounted_head, listed, last_error,
                    budget=budget, started=started,
                )
                if verdict is not None:
                    return verdict
                continue  # the branch appeared under us: round once more
            if listed == mounted_head:
                # The witness never stays behind a push that ended `synced`
                # (the ruling W2 of fix-push-rewind-r2, ORCH-904): pushed or
                # not, a push that ends `synced` leaves the witness at the
                # head the remote then holds — written here where the
                # witness names another head.
                fault = _note_pushed(base, mounted_head) if judged != listed else ""
                return _push_result(
                    state="partial" if fault else "synced",
                    pushed=False, branch=branch, remote=remote,
                    head=mounted_head, remote_head=listed, error=fault,
                )
            remaining = budget - (time.monotonic() - started)
            if remaining <= 0:
                return spent()
            try:
                run_git(
                    base,
                    "fetch",
                    remote,
                    f"+refs/heads/{branch}:refs/remotes/{remote}/{branch}",
                    timeout=max(int(remaining), 1),
                )
            except GitError as exc:
                return _network_fault(
                    branch=branch, remote=remote, head=mounted_head, exc=exc
                )
            if (
                seen
                and not _contains(run_git, base, seen, listed)
                and _contains(run_git, base, seen, mounted_head)
            ):
                fault = ""
                if judged == "" and seen == start:
                    # The verdict was reached from the starting witness (W3):
                    # it is kept, so the same rewind is `rewritten` at every
                    # push and not at the first alone.
                    fault = _note_pushed(base, seen)
                error = (
                    f"the state branch on {remote} no longer contains "
                    f"{seen[:12]}, the head this clone last saw there; nothing was pushed"
                )
                if fault:
                    error = f"{error} ({fault})"
                return _push_result(
                    state="rewritten", branch=branch, remote=remote,
                    head=mounted_head, remote_head=listed, error=error,
                )
            if _contains(run_git, base, listed, mounted_head):
                remaining = budget - (time.monotonic() - started)
                if remaining <= 0:
                    return spent()
                outcome, last_error, fault = _run_push(
                    run_git,
                    state_base,
                    remote,
                    branch,
                    mounted_head,
                    lease=listed,
                    remaining=remaining,
                )
                if fault:
                    # The sandbox's write ban will not heal by listing again.
                    return _push_result(
                        state="failed", branch=branch, remote=remote, head=mounted_head,
                        error=last_error,
                    )
                if outcome:
                    fault = _note_pushed(base, mounted_head)
                    return _push_result(
                        state="partial" if fault else "synced",
                        pushed=True, branch=branch, remote=remote,
                        head=mounted_head, remote_head=mounted_head, error=fault,
                    )
                # Not done under a lease either: the same rule judges what
                # the push left behind (finding WR-records-locks-1).
                verdict = _push_not_done(
                    run_git, base, remote, branch, mounted_head, listed, last_error,
                    budget=budget, started=started,
                )
                if verdict is not None:
                    return verdict
                continue  # a moved head: round once more
            # The remote holds commits this clone lacks, or shares no history.
            names, count = _authors_behind(run_git, base, mounted_head, listed)
            merge_base = _merge_base(run_git, base, mounted_head, listed)
            if merge_base and _team_formed_remotely(run_git, base, remote, branch):
                # T-SOLO's join: a team was formed while this clone was
                # mounted. The preflight runs inside the sync; the clone
                # gets its record with how = "joined" and the sync goes on
                # as a team sync (tables/team-checks T-SOLO).
                from .sync import sync as run_sync

                answer = run_sync(root, "join", budget=budget)
                # The joining answer carries the inner sync's five person
                # facing fields beside the helper's nine: pulled (what it
                # pulled), hand_edits (what the incoming check reported),
                # aside (what it set aside), lost (the claims this clone
                # lost) and built_on (the head the clone had built on, which
                # the remedy of a rewritten answer reads). The helper's nine
                # keys stay the helper's: only a push that joined answers
                # with the five more.
                joined = _push_result(
                    state=str(answer.get("state", "failed")),
                    pushed=bool(answer.get("pushed")),
                    remote=str(answer.get("remote", "")),
                    branch=branch,
                    head=str(answer.get("head", "")),
                    remote_head=str(answer.get("remote_head", "")),
                    error=str(answer.get("error", "")),
                )
                joined["pulled"] = int(answer.get("pulled", 0))
                joined["hand_edits"] = list(answer.get("hand_edits", []))
                joined["aside"] = list(answer.get("aside", []))
                joined["lost"] = list(answer.get("lost", []))
                joined["built_on"] = str(answer.get("built_on", ""))
                return joined
            if not merge_base:
                command = shlex.join(_rc_push_command(remote))
                after = f"After vsdd init --fresh, run: {command}" if command else (
                    "After vsdd init --fresh, set the remote's old state branch aside"
                )
                return _push_result(
                    state="refused", branch=branch, remote=remote,
                    head=mounted_head, remote_head=listed, authors=names,
                    error=(
                        f"the state branch on {remote} shares no history with this clone's; "
                        f"nothing was pushed. {after}"
                    ),
                )
            return _push_result(
                state="refused", branch=branch, remote=remote,
                head=mounted_head, remote_head=listed, authors=names,
                error=(
                    f"the state branch on {remote} holds {count} commits this clone lacks, by "
                    f"{_names(names)}; nothing was pushed. If you moved between machines, run: "
                    f"git -C .factory merge refs/remotes/{remote}/{branch}, then vsdd sync. "
                    "If both will run the factory, first turn team use on, on the clone "
                    "that has the project"
                ),
            )
        return _push_result(
            state="refused", branch=branch, remote=remote, head=mounted_head,
            error=last_error or "the push was not taken",
        )
    except GitError as exc:
        # A fault of the measuring calls the judgment rests on — the
        # containment and merge-base reads, the log of the remote's commits
        # (finding WR-records-locks-6) — is `failed` with the keys that were
        # known, never M1 nor M4 over an unread answer (finding
        # WR-records-locks-7).
        return _push_result(
            state="failed", branch=branch, remote=remote, head=mounted_head,
            error=_cause(str(exc), getattr(exc, "stderr", "")),
        )


def _is_commit(value: str) -> bool:
    from .digests import COMMIT_ID_RE

    return bool(COMMIT_ID_RE.fullmatch(value or ""))


def _team_formed_remotely(run_git, base, remote: str, branch: str) -> bool:
    """Whether the fetched ``factory.toml`` — the remote's state branch —
    has team use on while this clone's mount does not (T-SOLO's join
    case). A configuration that does not load or show reads ``False``:
    T-SOLO's refusal answers instead."""
    from ..config import ConfigError, loads
    from .gitrun import git as run_git_helper

    _ = run_git
    try:
        text = run_git_helper(
            base, "show", f"refs/remotes/{remote}/{branch}:factory.toml"
        )
        data = getattr(loads(text), "data", {})
        from .sync import team_on as team_use

        return team_use(data)
    except (GitError, ConfigError, ValueError, TypeError):
        return False


def _push_not_done(
    run_git, base, remote, branch, mounted_head, listed, last_error, *, budget, started
) -> dict | None:
    """The verdict of a push git did not report done, leased or not (plan
    records-locks 5.2; finding WR-records-locks-1: one rule for every push,
    the first one included, judged by the commits and never by git's exit).
    The remote's head is listed and fetched again; L contained in the new
    head is ``synced`` ``pushed`` whatever git said, a head unchanged —
    still absent, or still the one just listed — is ``refused`` with git's
    line as the error, and a moved head gives no verdict: the caller goes
    round its second round. A listing fault here did not reach the remote
    and is ``unreachable``, the sandbox's write ban ``failed`` (finding
    WR-records-locks-2); a fault of the containment read rises to the
    caller's handler."""
    remaining = budget - (time.monotonic() - started)
    if remaining <= 0:
        return _push_result(
            state="unreachable", branch=branch, remote=remote, head=mounted_head,
            error="the push budget is spent",
        )
    try:
        again = remote_head(base, remote, branch, timeout=max(int(remaining), 1))
    except GitError as exc:
        return _network_fault(branch=branch, remote=remote, head=mounted_head, exc=exc)
    if again is not None:
        try:
            run_git(
                base,
                "fetch",
                remote,
                f"+refs/heads/{branch}:refs/remotes/{remote}/{branch}",
                timeout=max(int(budget - (time.monotonic() - started)), 1),
            )
        except GitError:
            pass  # the listing stands; the commits answer below
        if _contains(run_git, base, mounted_head, again):
            fault = _note_pushed(base, mounted_head)
            return _push_result(
                state="partial" if fault else "synced",
                pushed=True, branch=branch, remote=remote,
                head=mounted_head, remote_head=again, error=fault,
            )
    if again == listed:
        return _push_result(
            state="refused", branch=branch, remote=remote,
            head=mounted_head, remote_head=again or "", error=last_error,
        )
    return None  # a moved head, or a branch newly there: round once more


def _network_fault(*, branch: str, remote: str, head: str, exc: GitError) -> dict:
    """The answer to a git fault of the listing or the fetch: the sandbox's
    write ban is ``failed``, named as flush names it (promise 3.4, platform
    item 41); any other fault did not reach the remote and is
    ``unreachable``."""
    cause = _sandbox_cause(str(exc), getattr(exc, "stderr", ""))
    if cause is not None:
        return _push_result(state="failed", branch=branch, remote=remote, head=head, error=cause)
    return _push_result(state="unreachable", branch=branch, remote=remote, head=head, error=str(exc))


def _run_push(run_git, state_base, remote, branch, mounted_head, *, lease, remaining):
    """One push carrying its lease; ``(done, git's line, fault)`` where
    ``fault`` is ``"failed"`` when the sandbox caused the failure and ``""``
    otherwise. The product's pre-push hook never runs: the hooks path is
    emptied for this one command, and the mount itself is never written."""
    args = [
        "-c",
        "core.hooksPath=/dev/null",
        "push",
        remote,
        f"--force-with-lease=refs/heads/{branch}:{lease}",
        f"{mounted_head}:refs/heads/{branch}",
    ]
    try:
        run_git(state_base, *args, timeout=max(int(remaining), 1))
        return True, "", ""
    except GitError as exc:
        cause = _sandbox_cause(str(exc), exc.stderr)
        if cause is not None:
            return False, cause, "failed"
        return False, str(exc), ""


# Containment and merge-base readings are the public functions' — one
# implementation, aliased here for the push body's private spelling.


_contains = contains


_merge_base = merge_base


def _authors_behind(run_git, base, mounted_head, listed) -> tuple[list[str], int]:
    """The authors, in order of appearance, and the count of the commits the
    remote's head holds that the mount's does not. With no shared history,
    every commit of the remote's head counts."""
    merge_base = _merge_base(run_git, base, mounted_head, listed)
    span = f"{merge_base}..{listed}" if merge_base else listed
    out = run_git(base, "log", "--format=%an", span)
    names: list[str] = []
    for line in out.splitlines():
        name = line.strip()
        if name and name not in names:
            names.append(name)
    count = sum(1 for line in out.splitlines() if line.strip())
    return names, count


def _names(names: list[str]) -> str:
    return ", ".join(names)


def _remotes(run_git, root) -> list[str]:
    """The repository's remote names; a git fault rises, for ``no_remote``
    must mean what it says (finding WR-records-locks-6)."""
    return [name for name in run_git(root, "remote", check=True).split() if name]


def _tracking_head(run_git, root, remote, branch) -> str:
    """The remote-tracking ref's head, ``''`` when the ref is not there.

    Git's quiet exit 1 — a ref that is not there — is the one fault that
    reads as ``''``: any other fault rises to the caller's handler
    (fix-push-rewind-C2-4, the ruling W7), where a git fault of the tracking
    read is `failed`, never a silent `never tracked`."""
    try:
        out = run_git(
            root,
            "rev-parse",
            "--verify",
            "--quiet",
            f"refs/remotes/{remote}/{branch}",
            check=True,
        )
    except GitError as exc:
        if exc.returncode != 1:
            raise
        return ""
    head = out.strip()
    return head if _is_commit(head) else ""


def _solo_witness_path(root) -> Path:
    """The solo witness's one file: ``.factory/local/push.json``, holding
    ``{"remote_head": "<commit>"}`` and nothing else (fix-push-rewind-C1-1;
    the second home the orchestrating session ruled on the unit's further
    pass, its round fix-push-rewind-r2 of 2026-12-06 — by that ruling alone;
    its sentence stands in topics/state-commits.md). Under ``local/``, it
    never leaves the clone, and no team reading takes it for a clone
    record."""
    return root_of(root) / ".factory" / "local" / "push.json"


def _witness_fault(detail: str) -> StoreCorrupt:
    """The one sentence a witness that does not read answers (the ruling W5
    of fix-push-rewind-r2): the file by its path under the project, the read
    fault said once, and the remedy that works — the file is removed and the
    next push judges by what it fetches and writes the witness again."""
    return StoreCorrupt(
        "corrupt",
        "the push witness .factory/local/push.json cannot be read "
        f"({detail}): remove the file and push again; the next push judges "
        "from what it fetches and writes the witness again",
    )


def _solo_witness(root) -> str:
    """The solo witness's head, ``''`` while there is none: the file's
    absence is the normal answer of a clone that has never pushed. A file
    that is there but does not read — an OS error, bytes that do not decode,
    text that is no JSON, a value that is no object — is a fault, never an
    empty answer: the push does not judge blind (WR-records-locks-6,
    effect 3)."""
    path = _solo_witness_path(root)
    # Only a regular file is read (the ruling X2 of fix-push-rewind-r3,
    # ORCH-988): a link to one is read through; anything else that stands
    # here — a FIFO, a socket, a device, a folder — answers the one
    # sentence at once, for opening a FIFO would wait for a writer no push
    # can supply.
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        return ""  # never pushed: the absence is the normal answer
    except OSError as exc:
        raise _witness_fault(str(exc)) from exc
    if not stat.S_ISREG(mode):
        raise _witness_fault("the path holds no regular file")
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""  # never pushed: the absence is the normal answer
    except (OSError, UnicodeDecodeError) as exc:
        raise _witness_fault(str(exc)) from exc
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise _witness_fault(str(exc)) from exc
    if not isinstance(data, dict):
        raise _witness_fault("the file holds no JSON object")
    head = str(data.get("remote_head", ""))
    return head if _is_commit(head) else ""


def _judged_head(root) -> str:
    """The head of the remote this clone last judged — `sync.remote_head` of
    the clone record (T-PUSH's `reads`; T-HISTORY's one home), the solo
    witness `.factory/local/push.json` where the clone has no record, as a
    team-off clone has by design — ``''`` while neither names a head yet.
    A witness that does not read is a fault, not an empty answer: it rises,
    and the push answers ``failed`` rather than judge blind."""
    from .clone import clone_read

    record = clone_read(root)
    if record:
        head = str((record.get("sync") or {}).get("remote_head", ""))
        return head if _is_commit(head) else ""
    return _solo_witness(root)


def _note_pushed(root, head: str) -> str:
    """The accepted push's write of the witness — T-HISTORY's second place,
    after the mount holds the commit: `sync.remote_head` of the clone record
    where a record exists, the solo witness where it does not. The push
    never makes a clone record (fix-push-rewind-C1-1): the record's
    presence is team use's own reading — the stuck count that travels, the
    order of the open cycles, the switch rows and the join's ``how`` all
    read it — and a record of a solo push would turn those readings on.
    Returns ``''`` when the witness stands, else the fault's sentence — a
    witness that cannot be written is named, never silent — carried as each
    caller answers it: an accepted push's fault is its ``error`` with
    ``pushed`` true, the levelling write of a push with nothing to push is
    its ``error`` with ``pushed`` false, and the keep-write of a
    ``rewritten`` verdict is appended to the rewritten sentence. With no
    record the solo witness is written directly, whatever ``flush.lock``
    holds: it takes no lock (the ruling W2 of fix-push-rewind-r2). With a
    record whose ``flush.lock`` is busy the write is left, ``''`` answered,
    and the next push that ends ``synced`` — pushed or not, it levels the
    witness — makes the write."""
    from .clone import clone_read, clone_update

    def note(record):
        record.setdefault("sync", {})["remote_head"] = head

    try:
        if clone_read(root) is None:
            # No record: the solo witness needs no lock — the record is read
            # first, so the write never enters ``clone_update``, whose lock
            # would take it and swallow it while a flush holds
            # ``flush.lock`` (fix-push-rewind-C1-1, the ruling W2).
            return _write_solo_witness(root, head)
        clone_update(root, note)
        return ""
    except StoreRefused as exc:
        if exc.code == "no_record":
            return _write_solo_witness(root, head)
        return f"the push witness could not be written: {exc}"
    except StoreBusy:
        # A flush of this clone holds the record's lock: the write is left
        # and the answer stays `synced` (the ruling W2) — the next push that
        # ends `synced` levels the witness to the head the remote holds.
        return ""
    except Exception as exc:  # named in the answer, never silent
        return f"the push witness could not be written: {exc!r}"


def _write_solo_witness(root, head: str) -> str:
    """The witness is written whole or not at all, through the store's own
    atomic writer (the ruling W5 of fix-push-rewind-r2): a kill mid-write
    leaves the old file standing, never an empty or torn one."""
    from .store import write_via_tmp

    path = _solo_witness_path(root)
    try:
        payload = (json.dumps({"remote_head": head}) + "\n").encode("utf-8")
        write_via_tmp(path, payload)
        return ""
    except OSError as exc:
        return f"the push witness could not be written: {exc}"


def _rc_push_command(remote: str) -> list[str]:
    """The command that sets the remote's old state branch aside —
    init-detect's ``mount.rc_push_command`` (promise P7), read by
    ``getattr`` so the push works while that unit is still building; with
    none, M4 names the step in words instead of a command (finding
    WR-records-locks-7). The catch is narrow (finding WR-records-locks-C2-1):
    a result that is not iterable (``TypeError``), or one whose git run
    failed (``GitError``), degrades M4 to words; anything else is a
    surprise, and ``push`` answers ``failed``."""
    from . import mount as mount_module

    maker = getattr(mount_module, "rc_push_command", None)
    if maker is None:
        return []
    try:
        return [str(part) for part in maker(remote)]
    except (TypeError, GitError):
        return []


def push_remote(root) -> str:
    """Where the state branch is pushed: the answer of
    :func:`vsdd.state.remotes.branch_remote`, the one home of T-REMOTE's
    choice (WB-team-core-2, with the remainder of WR-records-locks-F1-5).
    ``upstream`` and ``single`` name the remote; ``none`` (no remote at
    all) is ``""``; every other answer — several remotes with no upstream,
    a name no remote lists, an upstream whose ref is not the branch's own
    name — is a ``StoreRefused`` carrying the remedy, till a person chose."""
    from . import mount as mount_module
    from .remotes import branch_remote

    branch = mount_module.STATE_BRANCH
    choice = branch_remote(root_of(root), branch)
    if choice.ok:
        return choice.remote
    if choice.status == "none":
        return ""
    if choice.status == "ambiguous":
        raise StoreRefused("remote_ambiguous", choice.message)
    # no_remote and other_ref: the remedy is the person's to run, as T-REMOTE
    # spells it (tables/sync-checks); a refusal, never a push to a name git
    # would not resolve.
    raise StoreRefused(choice.status, choice.message)


def remote_head(repo, remote, branch, *, timeout) -> str | None:
    """The remote's listed head of the branch; ``None`` when the remote has
    no such branch; :class:`GitError` otherwise. Only the whole line
    ``<40 or 64 hex><TAB>refs/heads/<branch>`` answers: a branch whose name
    merely ends with this one is not it (plan records-locks 5.4)."""
    from .gitrun import GitError, git as run_git

    try:
        raw = run_git(
            root_of(repo),
            "ls-remote",
            "--exit-code",
            remote,
            f"refs/heads/{branch}",
            timeout=max(int(timeout), 1),
        )
    except GitError as exc:
        if exc.returncode == 2:
            return None
        raise
    for line in raw.splitlines():
        hexish, _, ref = line.partition("\t")
        if ref.strip() == f"refs/heads/{branch}" and _is_commit(hexish.strip()):
            return hexish.strip()
    return None
