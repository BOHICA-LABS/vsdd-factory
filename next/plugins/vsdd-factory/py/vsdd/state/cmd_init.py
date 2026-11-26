"""``vsdd init``: create or mount the state branch and write factory.toml by
detection (command:init; state-core.md, decision 3).

The first commit is built with plumbing (``hash-object``, ``mktree`',
``commit-tree``, ``update-ref`` with an empty old value), so the person's
checkout, index and hooks are untouched. Converting pre-1.0 state is the
importer's job: init reports ``legacy`` and converts nothing. Repair of a
broken mount is ``/vsdd-factory:status --fix``; init reports a ``partial``
project with that as its next step.

Every step is safe to re-run: the exclusions are written before the mount and
again on the ready path, a mount killed halfway is finished (``worktree
prune``, the interrupted-pointer cleanup), and the state branch is created
with an empty old value, so a second concurrent init loses the update and
takes the mount path instead of replacing the branch.
"""

from __future__ import annotations

import shlex
from pathlib import Path

from ..cli.dispatch import Command, Invocation, Reply, Refuse
from .gitrun import GitError, git
from .mount import (
    RC_BRANCH,
    STATE_BRANCH,
    _is_interrupted_mount,
    detect,
    ensure_excludes,
    is_state_mount,
    mount_state,
    mounted,
    rc_push_command,
    state_remotes,
)
from .detection import check_fields, detect_and_render


def _configure(parser) -> None:
    parser.add_argument(
        "--auto-allow",
        choices=("off", "core", "extended"),
        default="off",
        help="the person's answer to decision D4, written once",
    )
    parser.add_argument(
        "--fresh",
        action="store_true",
        help="rename the old state branch and start a clean one; person only",
    )


def _identity_ok(root: Path) -> bool:
    email = git(root, "config", "user.email", check=False).strip()
    name = git(root, "config", "user.name", check=False).strip()
    return bool(email) and bool(name)


#: One identity refusal, spoken on both paths that create a branch (the
#: finding on the message written twice).
_IDENTITY_REFUSAL = "git has no identity (user.email, user.name); configure it in your own terminal"


def _local_branch_exists(root: Path, branch: str = STATE_BRANCH) -> bool:
    """Whether a local branch ``branch`` exists — the one local-show-ref
    test of this module (the finding on the test repeated four times)."""
    return bool(git(root, "show-ref", "--verify", f"refs/heads/{branch}", check=False).strip())


def _branch_tip(root: Path) -> str | None:
    """Where the state branch lives: the local name, else ``origin``'s."""
    if _local_branch_exists(root):
        return STATE_BRANCH
    if git(root, "show-ref", "--verify", f"refs/remotes/origin/{STATE_BRANCH}", check=False).strip():
        return f"origin/{STATE_BRANCH}"
    return None


def _branch_tree(root: Path, tip: str) -> list[str]:
    return git(root, "ls-tree", "-r", "--name-only", tip, check=False).splitlines()


def _legacy_fields(root: Path) -> Reply:
    return _fields(
        root,
        "legacy",
        False,
        False,
        {},
        [],
        ["vsdd import --dry-run", "vsdd import"],
    )


def _create_branch(root: Path, config_text: str) -> bool:
    """The orphan first commit, built with plumbing, on the state branch.

    The update carries an empty old value (decision 3): when another init has
    created the branch meanwhile, ours fails and this run mounts theirs.
    Returns ``True`` when this run created the branch.
    """
    toml_sha = git(root, "hash-object", "-w", "--stdin", input=config_text)
    notes_sha = git(root, "hash-object", "-w", "--stdin", input='{"notes": []}')
    ignore_sha = git(root, "hash-object", "-w", "--stdin", input="local/\n")
    tree = git(
        root,
        "mktree",
        input=(
            f"100644 blob {ignore_sha}\t.gitignore\n"
            f"100644 blob {toml_sha}\tfactory.toml\n"
            f"100644 blob {notes_sha}\tnotes.json\n"
        ),
    )
    commit = git(
        root,
        "commit-tree",
        tree,
        "--no-gpg-sign",
        "-m",
        "vsdd: initialise the factory state branch",
    )
    try:
        git(root, "update-ref", f"refs/heads/{STATE_BRANCH}", commit, "")
    except GitError:
        return False  # a concurrent init created it first; mount what it wrote
    return True


def _fields(
    root: Path,
    state: str,
    created: bool,
    mounted: bool,
    detected,
    undetected,
    next_steps,
    *,
    report=None,
) -> Reply:
    """The reply of every ``init`` path that prints an object (plan 3.1).

    ``report`` carries what this run measured, keyed as :func:`check_fields`
    returns them, plus ``trials``, and — on the ``--fresh`` create path —
    ``renamed`` and ``remote_branches``. ``None`` (the legacy path) leaves the
    eight keys empty, the checks ``unmeasured`` with the path's own message.
    """
    if report is None:
        report = check_fields(root, problem=f"{state}: nothing was measured")
    return Reply(
        ok=state == "ready",
        code=0 if state == "ready" else 1,
        data={
            "state": state,
            "created": created,
            "mounted": mounted,
            "root": str(root),
            "config": str(Path(root) / ".factory" / "factory.toml"),
            "detected": detected,
            "undetected": undetected,
            "next": next_steps,
            "renamed": report.get("renamed", ""),
            "remote_branches": report.get("remote_branches", []),
            "trials": report.get("trials", []),
            "checks": report.get("checks", []),
            "unclassed": report.get("unclassed", []),
            "leftovers": report.get("leftovers", []),
            "unclassed_count": report.get("unclassed_count", 0),
            "leftovers_count": report.get("leftovers_count", 0),
        },
    )


def _refuse_other_remote(root: Path) -> None:
    """Refuse to create while a remote other than ``origin`` holds the state
    branch (D8, R2): two state histories could never be joined. Until
    ``team-core`` reads every remote, ``init`` mounts ``origin``'s branch or
    a local one only.

    The rename remedy needs a free name: while an ``origin`` exists — holding
    the state branch or not — ``git remote rename <holder> origin`` fails
    with ``remote origin already exists``, so with an ``origin`` present the
    message names ``--fresh`` only."""
    try:
        holders = [name for name in state_remotes(root) if name != "origin"]
    except GitError as exc:
        raise Refuse(f"cannot list the remotes: {exc.stderr.strip()}")
    if holders:
        try:
            # A failing listing is an unverifiable name, not an empty one:
            # the fallback below must answer (the finding on check=False,
            # which turned a blind listing into the rename remedy).
            origin_exists = "origin" in git(root, "remote").split()
        except GitError:
            origin_exists = True  # an unverifiable name is not a safe remedy
        remedy = (
            "vsdd init --fresh to start clean"
            if origin_exists
            else f"git remote rename {holders[0]} origin, or vsdd init --fresh to start clean"
        )
        raise Refuse(
            f"the state branch is on the remote {', '.join(holders)}, not on origin: "
            f"run {remedy}"
        )


def _measure(root: Path, *, detection=None, problem: str = "") -> dict:
    """The checks of a reply, measured against the mounted ``factory.toml``
    (plan 3.1). A ``problem`` — the path's own reason — measures nothing."""
    if problem:
        return check_fields(root, problem=problem)
    return check_fields(root, detection=detection)


def _fresh_unmount_needed(root: Path) -> bool:
    """A state mount is unmounted; an interrupted mount is not.

    A ``.factory`` holding only its ``.git`` pointer passes
    :func:`is_state_mount`, but ``git worktree remove`` refuses it (an
    untracked file in the tree) and the refusal dead-ends ``--fresh`` in R6.
    ``mount_state`` clears a verified pointer and prunes, so the mount step
    finishes it (the finding on the interrupted mount).
    """
    return is_state_mount(root) and not _is_interrupted_mount(root / ".factory")


def _fresh_unmount(root: Path, text: str) -> None:
    git(root, "worktree", "remove", str(root / ".factory"))  # never --force (5.3)


def _fresh_rename_needed(root: Path) -> bool:
    return _local_branch_exists(root)


def _fresh_rename(root: Path, text: str) -> None:
    git(root, "branch", "-m", STATE_BRANCH, RC_BRANCH)  # never -M: RC is refused first (5.3)


def _fresh_create_needed(root: Path) -> bool:
    return not _local_branch_exists(root)


def _fresh_create(root: Path, text: str) -> bool:
    """Create the state branch; ``False`` when another init won the race —
    the caller then mounts the winner and reports ``created`` false (3.1,
    the finding on the hard-coded ``True``)."""
    return _create_branch(root, text)


def _fresh_mount_needed(root: Path) -> bool:
    return not mounted(root)


def _fresh_mount(root: Path, text: str) -> None:
    mount_state(root)


#: The ``--fresh`` loop of plan 5.2: each step runs when its ``needed`` says
#: so, so a run killed halfway is finished by the next one.
_FRESH_STEPS = (
    ("unmount", _fresh_unmount_needed, _fresh_unmount),
    ("rename", _fresh_rename_needed, _fresh_rename),
    ("create", _fresh_create_needed, _fresh_create),
    ("mount", _fresh_mount_needed, _fresh_mount),
)


def _rc_exists(root: Path) -> bool:
    return _local_branch_exists(root, RC_BRANCH)


def _check_mount_clean(root: Path) -> None:
    """R5, then R4: the mount ``--fresh`` is asked to unmount must be this
    repository's, and its status (F4) must be empty — ``--fresh`` deletes
    nothing uncommitted."""
    state_dir = root / ".factory"
    if not state_dir.exists() and not state_dir.is_symlink():
        return  # absent
    if state_dir.is_dir() and not any(state_dir.iterdir()):
        return  # empty
    if _is_interrupted_mount(state_dir):
        return  # the mount step finishes it
    if not is_state_mount(root):
        raise Refuse(
            f"{root}/.factory is not this repository's state mount; "
            "move it aside and run again"
        )
    try:
        status = git(
            root / ".factory",
            "status",
            "--porcelain",
            "-z",
            "--untracked-files=all",
            "--ignored",
        )
    except GitError as exc:
        raise Refuse(f"cannot read the state mount's status: {exc.stderr.strip()}")
    dirty = [
        entry[3:]
        for entry in status.split("\0")
        if len(entry) >= 4 and entry[2] == " " and entry[3:]
    ]
    if dirty:
        raise Refuse(
            f"{root}/.factory holds {len(dirty)} uncommitted file(s): "
            f"{', '.join(dirty[:10])}; commit, move or delete them and run "
            "vsdd init --fresh again"
        )


def _run_fresh(inv: Invocation, args, root: Path) -> Reply:
    """``init --fresh``: a clean state branch, the old one parked at
    ``{RC_BRANCH}`` (plan 1.1, D6). Person only. It deletes nothing
    uncommitted and touches no remote; it detects before its first write."""
    inv.require_person("init --fresh")
    # R3 (plan 5.2): a leftover RC blocks a fresh start only while the old
    # branch still exists — the case a run killed inside `create` leaves.
    # After a kill inside `rename` the branch is gone and RC is all there
    # is; this run then resumes with create and mount.
    if _rc_exists(root) and _local_branch_exists(root):
        raise Refuse(
            f"{RC_BRANCH} exists: run vsdd init to finish an interrupted clean start, "
            f"or git branch -m {RC_BRANCH} <other-name> to start clean again"
        )
    _check_mount_clean(root)
    if not _identity_ok(root):
        raise Refuse(_IDENTITY_REFUSAL)
    detection = detect_and_render(root, args.auto_allow)
    had_local = _local_branch_exists(root)
    created = False
    for name, needed, do in _FRESH_STEPS:
        if not needed(root):
            continue
        try:
            done = do(root, detection.text)
        except GitError as exc:
            raise Refuse(f"git refused to {name}: {exc.stderr.strip()}; run vsdd init --fresh again")
        if name == "create":
            created = bool(done)
            if not created:
                # Another init created the branch first: mount what it wrote,
                # checking the winner's tree as the plain path does (3.1:
                # created false; the finding on mounting unchecked).
                tip = _branch_tip(root)
                if tip is None or "factory.toml" not in _branch_tree(root, tip):
                    raise Refuse(
                        f"the state branch {tip} holds no factory.toml; "
                        "delete it and run vsdd init again"
                    )
    ensure_excludes(root)
    state = detect(root)
    try:
        remotes = state_remotes(root)
    except GitError as exc:
        raise Refuse(f"cannot list the remotes: {exc.stderr.strip()}")
    report = dict(_measure(root, detection=detection))
    report["trials"] = detection.trials
    report["renamed"] = RC_BRANCH if had_local else ""
    report["remote_branches"] = remotes
    return _fields(
        root,
        state,
        created,
        True,
        detection.detected,
        detection.undetected,
        [shlex.join(rc_push_command(remote)) for remote in remotes],
        report=report,
    )


def _run(inv, args) -> Reply:
    root = inv.start
    git_path = root / ".git"
    if not git_path.exists():
        raise Refuse("not a git repository; run git init first")
    if git_path.is_file():
        raise Refuse(f"{root} is a linked worktree; run vsdd init in the main checkout")
    if args.fresh:
        return _run_fresh(inv, args, root)

    condition = detect(root)
    if condition == "legacy":
        return _legacy_fields(root)
    if condition == "partial":
        return _fields(
            root,
            "partial",
            False,
            False,
            {},
            [],
            ["/vsdd-factory:status --fix"],
            report=_measure(root, problem="partial: nothing was measured"),
        )
    if condition == "ready":
        # A second run changes nothing but finishes its duties: a run killed
        # between the mount and the exclusions lands here too.
        ensure_excludes(root)
        return _fields(root, "ready", False, False, {}, [], [], report=_measure(root))

    # A .factory that is anything but an empty directory or a verified
    # interrupted mount is refused before anything is created, for both
    # `none` and `unmounted` (findings S3R-4 and S3R-state-core-C1-4): a
    # refusal must not leave a freshly created state branch behind, and a
    # plain file there used to die later in `worktree add` with exactly that
    # debris.
    state_dir = root / ".factory"
    if state_dir.exists() or state_dir.is_symlink():
        empty_dir = state_dir.is_dir() and not any(state_dir.iterdir())
        if not empty_dir and not _is_interrupted_mount(state_dir):
            raise Refuse(
                f"{root}/.factory exists and is not empty, but holds no state; "
                "move it aside and run vsdd init again"
            )

    tip = _branch_tip(root)
    created = False
    detection = None
    if tip is None:
        if condition == "unmounted":
            raise Refuse(
                "no state branch exists although the files said there was one; "
                "run vsdd init again"
            )
        # The refusal of a second, unrelated state branch (D8), then the
        # identity, then detection, then the write: a refusal and a finding
        # of the environment happen before anything is written (finding
        # S3B-state-core-4).
        _refuse_other_remote(root)
        if not _identity_ok(root):
            raise Refuse(_IDENTITY_REFUSAL)
        detection = detect_and_render(root, args.auto_allow)
        created = _create_branch(root, detection.text)
        if not created:
            # The concurrent init won the branch; mount what it wrote.
            tip = _branch_tip(root)
            names = _branch_tree(root, tip)
            if "factory.toml" not in names:
                raise Refuse(
                    f"the state branch {tip} holds no factory.toml; "
                    "delete it and run vsdd init again"
                )
    else:
        names = _branch_tree(root, tip)
        # An unmounted legacy branch is reported, never mounted: conversion
        # is the importer's job (finding S3R-5).
        if "STATE.md" in names and "factory.toml" not in names:
            return _legacy_fields(root)
        if "factory.toml" not in names:
            raise Refuse(
                f"the state branch {tip} holds neither factory.toml nor STATE.md; "
                "delete it and run vsdd init again"
            )
    ensure_excludes(root)
    mount_state(root)
    ensure_excludes(root)
    state = detect(root)
    if detection is None:
        # A branch this run only mounted: the checks read the mounted file.
        return _fields(root, state, created, True, {}, [], [], report=_measure(root))
    report = dict(_measure(root, detection=detection))
    report["trials"] = detection.trials
    return _fields(
        root, state, created, True, detection.detected, detection.undetected, [], report=report
    )


COMMANDS = (
    Command(
        words=("init",),
        summary="create or mount the state branch and write factory.toml by detection",
        run=_run,
        configure=_configure,
        needs="none",
    ),
)
