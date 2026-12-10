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
from ..config import ConfigError
from ..config import loads as config_loads
from .clone import clean_label, clone_new, default_label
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
    track_remote,
)
from .detection import check_fields, detect_and_render
from .preflight import run as run_preflight
from .store import StoreRefused
from .sync import tracked_local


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
    parser.add_argument(
        "--remote",
        default="",
        help="the remote whose state branch this clone mounts, when several hold one",
    )
    parser.add_argument(
        "--label",
        default="",
        help="the name this clone carries in its claims, 1 to 40 characters",
    )
    parser.add_argument(
        "--hub",
        action="store_true",
        help="lay the project out as a hub over member repositories",
    )
    parser.add_argument(
        "--member",
        action="append",
        default=[],
        metavar="[<name>=]<path>",
        help="one member repository of the hub (with --hub, repeatable)",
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
    """Where the state branch lives: the local branch's name."""
    if _local_branch_exists(root):
        return STATE_BRANCH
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


def _test_report_warn(root: Path) -> str:
    """The warning of WR-doctor-F1-4: a configured, readable test report
    that names no file — the gate's red record cannot say which file a
    failed case is in. The doctor's own reading, so the two cannot drift;
    anything unmeasurable here is no warning."""
    from ..config import load
    from ..doctor import proc
    from ..gates import junit
    from ..gates.gatelib import report_relative, tracked_of_class

    try:
        config = load(root / ".factory" / "factory.toml")
        relative = report_relative(config)
        if not relative:
            return ""
        path = root / relative
        if not path.is_file():
            return ""
        try:
            cases = junit.read_report(path)
        except junit.JUnitError:
            return ""
        if not cases:
            return ""
        if proc.report_names_files(cases.values(), tracked_of_class(root, config, "tests")):
            return ""
        return (
            f"the test report at {relative} does not say which file a failed "
            'case is in: record file="<path>" in the test report'
        )
    except (ConfigError, OSError, GitError):
        return ""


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
    hub=None,
) -> Reply:
    """The reply of every ``init`` path that prints an object (plan 3.1).

    ``report`` carries what this run measured, keyed as :func:`check_fields`
    returns them, plus ``trials``, and — on the ``--fresh`` create path —
    ``renamed`` and ``remote_branches``. ``None`` (the legacy path) leaves the
    eight keys empty, the checks ``unmeasured`` with the path's own message.
    ``hub`` is the reply's ``hub`` key: ``{}`` unless ``--hub`` built or
    prepared a layout (plan widen/wave-4/hub-state.md 3.3).
    """
    if report is None:
        report = check_fields(root, problem=f"{state}: nothing was measured")
    next_steps = list(next_steps)
    warned = _test_report_warn(root)
    if warned:
        next_steps.append(warned)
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
            "hub": hub or {},
        },
    )


class _Team:
    """The team join's state of one ``vsdd init`` run, and its three reply
    keys (plan 3.6): ``notice``, ``remotes`` and ``team``. Every reply of the
    command carries them; only a run that measured a team join fills them."""

    def __init__(self) -> None:
        self.notice = ""
        self.remotes: list[str] = []
        self.use = ""  # "on" | "off" | "unmeasured" once the remote file is read
        self.joined = False
        self.remote = ""
        self.label = ""
        self.clone = ""
        self.problem = ""  # why the remote's factory.toml did not load, for N2

    def fields(self) -> dict:
        return {
            "notice": self.notice,
            "remotes": list(self.remotes),
            "team": {
                "use": self.use,
                "joined": self.joined,
                "remote": self.remote,
                "label": self.label,
                "clone": self.clone,
            },
        }


#: T-JOIN with team use off: advice, never a refusal (table:team-checks).
_NOTICE_OFF = (
    "This state was written on another clone. If both will run the factory, "
    "first turn team use on, on the clone that has the project."
)

_M_LABEL = "--label: a label is 1 to 40 characters with no control character"
_M_REMOTE_HERE = "--remote chooses nothing here: run it again without --remote"


def _check_options(root: Path, args) -> None:
    """M1 to M3: the options judged before anything is measured or written
    (plan 3.6, t3)."""
    if args.label:
        try:
            clean_label(args.label)
        except StoreRefused:
            raise Refuse(_M_LABEL) from None
    if not args.remote:
        return
    if args.fresh or _local_branch_exists(root):
        raise Refuse(_M_REMOTE_HERE)
    try:
        holders = state_remotes(root)
    except GitError as exc:
        raise Refuse(f"cannot list the remotes: {exc.stderr.strip()}")
    if args.remote not in holders:
        named = ", ".join(holders) if holders else "none"
        raise Refuse(
            f"--remote {args.remote}: {args.remote} holds no state branch; "
            f"the remotes that do: {named}"
        )


def _choose_remote(root: Path, args) -> tuple[str | None, Reply | None]:
    """Which remote this run mounts from, when the state branch is not
    local (plan 3.6, t4): ``--remote``; else the only holder; a reply that
    names every holder when there are several, and ``None`` twice when
    nothing is shared."""
    if _local_branch_exists(root):
        return None, None
    try:
        holders = state_remotes(root)
    except GitError as exc:
        raise Refuse(f"cannot list the remotes: {exc.stderr.strip()}")
    if args.remote:
        return args.remote, None
    if len(holders) == 1:
        return holders[0], None
    if len(holders) > 1:
        args.team.remotes = holders
        return None, _several_reply(root, holders)
    return None, None


def _several_reply(root: Path, holders: list[str]) -> Reply:
    """The answer with the choice left to the person (T-JOIN's refusal):
    nothing mounted, one ``next`` line a holder."""
    next_steps = [shlex.join(["vsdd", "init", "--remote", name]) for name in holders]
    return _fields(root, "unmounted", False, False, {}, [], next_steps)


def _join_read(inv: Invocation, root: Path, remote: str, args) -> None:
    """Read team use from the remote's ``factory.toml``, shown out of git
    without mounting (plan 3.6, t6; T-JOIN). Off mounts with the notice;
    unmeasured mounts with the other notice and no record; on runs the
    preflight and refuses what it refuses — nothing is mounted then."""
    team = args.team
    team.remote = remote
    try:
        text = git(root, "show", f"refs/remotes/{remote}/{STATE_BRANCH}:factory.toml")
        config = config_loads(text)
    except GitError as exc:
        team.use = "unmeasured"
        team.problem = str(exc)
        return
    except ConfigError as exc:
        team.use = "unmeasured"
        team.problem = str(exc)
        return
    enabled = bool(config.data["team"]["enabled"])
    team.use = "on" if enabled else "off"
    if not enabled:
        return
    report = run_preflight(root, config, remote=remote, plugin_root=inv.plugin_root)
    bad = [
        line for line in report["lines"] if line["status"] not in ("ok", "not_asked")
    ]
    if bad:
        raise Refuse(
            f"team use is on in the state on {remote} and this clone cannot join: "
            + "; ".join(f"{line['id']}: {line['message']}" for line in bad)
            + ". Nothing was mounted."
        )


def _join_record(root: Path, args) -> None:
    """Write the clone record of the join, after the mount (plan 3.6, t8)."""
    team = args.team
    if team.use == "on":
        head = git(root / ".factory", "rev-parse", "HEAD").strip()
        record = clone_new(
            root,
            how="joined",
            label=args.label or default_label(),
            remote_head=head,
        )
        team.joined = True
        team.label = str(record["label"])
        team.clone = str(record["id"])
    elif team.use == "off":
        team.notice = _NOTICE_OFF
    elif team.use == "unmeasured":
        team.notice = (
            f"factory.toml on {team.remote} does not load ({team.problem}): "
            "team use is not measured and this clone has no record."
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
            f"or git branch -m {RC_BRANCH} <other-name> to start clean again, "
            "in your own terminal"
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
    # A project path holding a control character cannot be relayed as one
    # shell word — the caller grammar refuses every control character, inside
    # quotes too — so no run opens in one that cannot close
    # (widen-prelude-r5-C1-1): the refusal names the character.
    if bad := [c for c in str(root) if ord(c) < 0x20 or ord(c) == 0x7F]:
        raise Refuse(
            "the project path holds the control character "
            + ", ".join(f"U+{ord(c):04X} {ascii(c)}" for c in dict.fromkeys(bad))
            + "; use a project directory without control characters"
        )
    git_path = root / ".git"
    if not git_path.exists():
        raise Refuse("not a git repository; run git init first")
    if git_path.is_file():
        raise Refuse(f"{root} is a linked worktree; run vsdd init in the main checkout")
    _check_options(root, args)  # t3: M1 to M3, before anything is measured
    if getattr(args, "member", None) and not getattr(args, "hub", False):
        raise Refuse("--member needs --hub: the members of a hub are its own layout")
    if getattr(args, "hub", False):
        return _run_hub(inv, args, root)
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

    remote, several = _choose_remote(root, args)  # t4: who holds the state branch
    if several is not None:
        return several

    tip = _branch_tip(root)
    if remote is not None:  # t5: the branch as the chosen remote holds it
        tip = f"{remote}/{STATE_BRANCH}"
    created = False
    detection = None
    if tip is None:
        if condition == "unmounted":
            # Asked once more (fix-team-core-C2-2): when the file twin still
            # says a holder while git finds no branch, the two disagree and
            # there was no race — a holder that git cannot see is no holder
            # (WR-team-core-C1-1's rule), and init goes on as `none`. The
            # refusal stays for the race alone: a holder vanishing between
            # the two readings.
            if detect(root) == "unmounted":
                condition = "none"
            else:
                raise Refuse(
                    "no state branch exists although the files said there was one; "
                    "run vsdd init again"
                )
        # The identity, then detection, then the write: a refusal and a
        # finding of the environment happen before anything is written
        # (finding S3B-state-core-4). No remote holds the branch here (with
        # a holder, tip is never None), so there is no second history to
        # refuse: D8's R2 check is gone (D33-12).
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
        tracked = tracked_local(root, tip)
        if tracked:
            # T-LOCAL at the join, before the mount takes the remote's head
            # whole (fix-sync-local-arrive-C1-4): the arrival's clause names
            # the path, nothing is mounted, the remedy a commit on the
            # remote that removes it.
            raise Refuse(
                f"T-LOCAL: on the state branch {tip}, {tracked}; nothing "
                "was mounted. Remove the path there with a commit, then "
                "run vsdd init again"
            )
        if remote is not None:  # t6: the join, read from the remote's file
            _join_read(inv, root, remote, args)
    ensure_excludes(root)
    if remote is not None:  # t7: the chosen remote becomes the upstream
        try:
            track_remote(root, remote)
        except GitError as exc:
            if _local_branch_exists(root):
                # A concurrent join made the branch first (T2's "already
                # exists"): not an internal error, the next run finishes
                # this join (finding WR-team-core-12).
                raise Refuse(
                    f"git refused to set the upstream: {exc.stderr.strip()}; "
                    "run vsdd init again"
                ) from None
            raise
    mount_state(root)
    ensure_excludes(root)
    _join_record(root, args)  # t8: the record of the join, or the notice
    state = detect(root)
    if detection is None:
        # A branch this run only mounted: the checks read the mounted file.
        return _fields(root, state, created, True, {}, [], [], report=_measure(root))
    report = dict(_measure(root, detection=detection))
    report["trials"] = detection.trials
    return _fields(
        root, state, created, True, detection.detected, detection.undetected, [], report=report
    )


def _run_hub(inv, args, root: Path) -> Reply:
    """``init --hub`` (plan widen/wave-4/hub-state.md 3.3, decision D1): the
    members are validated, the project is laid out ``hub`` with a ``[[repo]]``
    entry each — written into the new state branch, or given as the text to
    paste when a configuration file is already there. Nothing of a mounted
    file is ever rewritten."""
    specs = _hub_member_specs(args, root)
    condition = detect(root)
    if condition in ("ready", "partial", "legacy"):
        _check_team_off(root)
        block = _hub_block(specs)
        return _fields(
            root, condition, False, condition == "ready", {}, [], [],
            report=_measure(root),
            hub={"members": _hub_member_rows(specs), "written": False, "block": block},
        )
    # Fresh: the same guards as _run's create path, then the hub's config.
    state_dir = root / ".factory"
    if state_dir.exists() or state_dir.is_symlink():
        empty_dir = state_dir.is_dir() and not any(state_dir.iterdir())
        if not empty_dir and not _is_interrupted_mount(state_dir):
            raise Refuse(
                f"{root}/.factory exists and is not empty, but holds no state; "
                "move it aside and run vsdd init again"
            )
    if not _identity_ok(root):
        raise Refuse(_IDENTITY_REFUSAL)
    detection = detect_and_render(root, args.auto_allow)
    text = _hub_text(detection.text, specs)
    created = _create_branch(root, text)
    mount_state(root)
    ensure_excludes(root)
    state = detect(root)
    report = dict(_measure(root, detection=detection))
    report["trials"] = detection.trials
    return _fields(
        root, state, created, True, detection.detected, detection.undetected, [],
        report=report,
        hub={"members": _hub_member_rows(specs), "written": True, "block": ""},
    )


def _check_team_off(root: Path) -> None:
    """M10: a mounted file with team use on is refused; the person turns it
    off in their own terminal (plan widen/wave-4/hub-state.md 3.3)."""
    from ..config import ConfigError, load

    try:
        config = load(root / ".factory" / "factory.toml")
    except (ConfigError, OSError):
        return  # an unreadable file is the base paths' refusal to name
    team = getattr(config, "data", {}).get("team") or {}
    if isinstance(team, dict) and team.get("enabled"):
        raise Refuse(
            "--hub: team use is on in this clone: vsdd config set team.enabled false "
            "in your own terminal, then run init again"
        )


def _hub_member_specs(args, root: Path) -> list[dict]:
    """The validated ``--member`` values (D1): ``[<name>=]<path>``, a
    directory at or under the root with a ``.git`` directory, a name of
    ``NAME_RE``, no name twice, a remote to take the url from."""
    from .. import hub as vh
    from .hub import member_is_repository, member_repository_state

    specs: list[dict] = []
    seen: set[str] = set()
    for raw in getattr(args, "member", None) or []:
        text = str(raw)
        if "=" in text:
            name, _, path = text.partition("=")
            name, path = name.strip(), path.strip()
        else:
            path = text.strip()
            name = Path(path).name
        try:
            vh.check_name(name)
        except vh.HubError as exc:
            raise Refuse(str(exc)) from exc
        if name in seen:
            raise Refuse(f"--member {name}: the name is given twice")
        seen.add(name)
        entry = {"name": name, "path": path}
        try:
            # the path's shape first (3.3, 5.4, WR-hub-state-7): ``..``,
            # an absolute path, a symlink out — nothing is written
            directory = vh.member_dir(root, entry)
        except vh.HubError as exc:
            raise Refuse(
                f"--member {name}: {exc.message}: give a relative path at or "
                "under the project root, then run init again"
            ) from exc
        if not directory.is_dir() or not (directory / ".git").is_dir():
            raise Refuse(
                f"--member {name}: {path} is not a member repository "
                "(a directory with a .git directory at or under the project root)"
            )
        if not member_is_repository(root, directory):
            # ORCH-777: the .git folder stands and git reads no repository
            # of the folder's own there — an emptied folder, an init another
            # process is still making, and a repository with no work tree is
            # no member either (ORCH-1043). Held to the member's own folder,
            # git's search stops at the root: the repository around the
            # folder — at a hub, the hub's own — never answers, and its url
            # is not written.
            _is, no_work_tree, git_line, gitdir, work_tree = (
                member_repository_state(root, directory)
            )
            if no_work_tree:
                # the bare repository git means is the git dir it found: the
                # folder itself when the bare repository stands there beside
                # a `.git` entry, the `.git` directory when that is the bare
                # repository (co-final-product-141-C1-1)
                bare = (
                    directory
                    if gitdir == directory.resolve() else directory / ".git"
                )
                raise Refuse(
                    f"--member {name}: {bare} is a git "
                    "repository with no work tree (a bare one): a member "
                    "is the top of its own work tree, a place where work "
                    "is done — move the folder aside and clone the member "
                    f"again in your own terminal: git clone <url> {directory}"
                )
            if work_tree is not None:
                # co-final-product-141-C2-1: the answer was `false` and then
                # the path — the member's own repository names its work tree
                # elsewhere, where the standing sentence's cause does not
                # hold and its `git init` loops. The path git printed rides
                # flattened and bounded from the reader, as the carried line
                # is (ORCH-990, way (A)), and the step the sentence names is
                # the person's own (ORCH-1538 with ORCH-1539, rule (Y3): the
                # walls refuse a `git config` to a session)
                raise Refuse(
                    f"--member {name}: {directory / '.git'} names its work "
                    f"tree at {work_tree}, not "
                    f"{directory}: a member is the top of its own work tree "
                    "— run git -C "
                    f"{directory} config --unset core.worktree in your own "
                    "terminal, then run the same command again"
                )
            refusal = (
                f"--member {name}: {directory / '.git'} is not a git "
                "repository: an init may be under way — run the same "
                "command again; if the folder stays so, complete it "
                f"yourself: git init {directory}"
            )
            if git_line:
                # ORCH-990, way (A): git's own reason is carried — and, where
                # it is git that refuses the member's repository, the
                # sentence around it is ORCH-1781's, for the standing cause
                # does not hold there and its `git init` loops: the settling
                # is the person's own step (rule (Y3))
                refusal = (
                    f"--member {name}: {directory / '.git'} is a git "
                    "repository, but git will not read it: settle in your "
                    "own terminal what git's line names, then run the same "
                    "command again"
                )
                refusal = f"{refusal} git says: {git_line}"
            raise Refuse(refusal)
        specs.append({"name": name, "path": path, "directory": directory})
    for spec in specs:
        spec["url"] = _member_url(root, spec["directory"], spec["name"])
    for spec in specs:
        spec["detected"] = _member_detected(spec["directory"])
    return specs


def _member_url(root: Path, directory: Path, name: str) -> str:
    """The url of the remote the member's branch tracks, else of its one
    remote (D1); M7 when git names none. Every call is held to the
    member's own folder — ``GIT_CEILING_DIRECTORIES`` naming the root,
    through :func:`vsdd.state.gitrun.git`'s ``env``, the helper
    gates/repos.py's ORCH-767 round uses — so a ``.git`` directory that
    stops reading as a repository between the callers' held test and these
    reads is never answered by the repository around the folder
    (ORCH-777)."""
    from ..gates.repos import _member_ceiling
    from .gitrun import git

    ceiling = _member_ceiling(root)

    def ask(*argv: str) -> str:
        return git(directory, *argv, check=False, env=ceiling).strip()

    upstream = ask("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}")
    candidates = [upstream.split("/", 1)[0]] if upstream and not upstream.startswith("@") else []
    names = ask("remote").split()
    if len(names) == 1:
        candidates.append(names[0])
    for remote in candidates:
        url = ask("remote", "get-url", remote)
        if url:
            return url
    raise Refuse(
        f"member {name} has no remote: git -C {directory} remote add origin <url>, "
        "then run init again"
    )


def _member_detected(directory: Path) -> dict:
    """What detection found of the four override sections at the member."""
    from .detection import detect_and_render

    wanted = ("branches", "commands", "paths", "delivery")
    try:
        detection = detect_and_render(directory)
    except OSError:
        return {}  # a file the member cannot be read at (WR-hub-state-16)
    rows: dict = {}
    for dotted, value in detection.detected.items():
        section, _, key = dotted.partition(".")
        if section not in wanted or not key:
            continue
        rows.setdefault(section, {})[key] = value
    return rows


def _hub_member_rows(specs: list[dict]) -> list[dict]:
    return [
        {
            "name": spec["name"],
            "path": spec["path"],
            "url": spec["url"],
            "detected": spec["detected"],
        }
        for spec in specs
    ]


def _hub_repo_text(specs: list[dict]) -> str:
    """The ``[[repo]]`` tables of the members, overrides as inline tables."""
    from .detection import _toml_value

    lines: list[str] = []
    for spec in specs:
        lines.append("[[repo]]")
        lines.append(f"name = {_toml_value(spec['name'])}")
        lines.append(f"path = {_toml_value(spec['path'])}")
        lines.append(f"url = {_toml_value(spec['url'])}")
        for section, keys in sorted(spec["detected"].items()):
            inner = ", ".join(
                f"{key} = {_toml_value(value)}" for key, value in sorted(keys.items())
            )
            if inner:
                lines.append(f"{section} = {{{inner}}}")
        lines.append("")
    return "\n".join(lines)


def _hub_text(rendered: str, specs: list[dict]) -> str:
    """The fresh configuration: the rendered file with the ``[project]``
    layout turned to ``hub`` and the members appended at the end."""
    import re as _re

    lines = rendered.split("\n")
    at = next((i for i, line in enumerate(lines) if line.strip() == "[project]"), None)
    if at is None:
        lines.extend(["[project]", 'layout = "hub"'])
    else:
        end = at + 1
        while end < len(lines) and not lines[end].strip().startswith("["):
            end += 1
        kept = [
            line for line in lines[at:end] if not _re.match(r"\s*layout\s*=", line)
        ]
        kept.insert(1, 'layout = "hub"')
        lines[at:end] = kept
    text = "\n".join(lines).rstrip("\n")
    return text + "\n\n" + _hub_repo_text(specs)


def _hub_block(specs: list[dict]) -> str:
    """The text to paste into a configuration that is already there (3.3):
    the layout line and the members."""
    if not specs:
        return "[project]\nlayout = \"hub\"\n"
    return "[project]\nlayout = \"hub\"\n\n" + _hub_repo_text(specs)


def _run_team(inv, args) -> Reply:
    """``init`` with the team keys laid over the reply (plan 3.6, t2)."""
    args.team = _Team()
    reply = _run(inv, args)
    reply.data.update(args.team.fields())
    return reply


COMMANDS = (
    Command(
        words=("init",),
        summary="create or mount the state branch and write factory.toml by detection",
        run=_run_team,
        configure=_configure,
        needs="none",
    ),
)
