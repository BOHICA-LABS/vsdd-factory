"""The local-mode git of delivery (plan delivery.md 3.5, D5, D6, D10).

Git that can run a project's hooks (the merge commit, the commit of a clean
merge-in, the fast-forward in a person's checkout) goes through
:func:`hook_git` — ``ctx.run`` in the product environment under the job's
time limit. Every other git call goes through the built
:mod:`vsdd.state.gitrun`. The intent file (D5) sits at
``.factory/local/delivery/<story>.json``, present from the merge commit
until the event after the record (S4R-delivery-C1-2), and is what a killed
delivery adopts on the next call.

Paths that reach a tracked record are project-relative (D33-21): the
integration worktree is ``.worktrees/_integration`` and the main checkout is
named "the main checkout", never by its absolute path.
"""

from __future__ import annotations

import json
import math
import os
import re
import shlex
from pathlib import Path

from ..state import gitrun
from ..state.store import root_of

__all__ = ["LOCK", "TRAILER"]

#: The trailer a delivery commit carries, naming its story (AU-P2-13: the
#: one constant; the message builder and the adoption check both use it).
TRAILER = "Factory-Story"

#: The delivery file lock, around the merge, the move and the merge-in (D11).
LOCK = "deliver.lock"


def _point(name: str) -> None:
    """The kill seam of the tests (plan section 7): replaced by a raiser,
    a delivery dies at ``merged``, ``intent``, ``moved`` or ``recorded``."""


def point(name: str) -> None:
    """The public seam of ``_point`` (5.2): the tests raise at a named
    write through this one name."""
    _point(name)


# ---------------------------------------------------------------- the paths ---


def intent_path(root, story: str) -> Path:
    """``.factory/local/delivery/<story>.json`` — the intent (D5)."""
    return root_of(root) / ".factory" / "local" / "delivery" / f"{story}.json"


def relative(root, path) -> str:
    """``path`` relative to the project root; the main checkout by its name.

    The comparison is resolved on both sides (S4R-delivery-11): a symlinked
    project root would otherwise name the main checkout ``.``."""
    root = Path(root)
    path = Path(path)
    try:
        resolved = path.resolve()
    except OSError:  # pragma: no cover - an unresolvable path is its text
        resolved = path
    if resolved == _resolve(root):
        return "the main checkout"
    try:
        return resolved.relative_to(_resolve(root)).as_posix()
    except ValueError:  # outside the project: only the output sees it
        return path.as_posix()


def _resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:  # pragma: no cover
        return path


def without_root(root, text: str) -> str:
    """``text`` with this project's absolute path gone, resolved and as given
    (S4R-delivery-11, D33-21): git's own lines name git dirs and lock files
    absolutely, and a stored detail carries no path of this machine."""
    root = Path(root)
    for form in dict.fromkeys([str(root).rstrip("/"), _resolve(root).as_posix().rstrip("/")]):
        if not form or form == "/":
            continue
        text = text.replace(f"{form}/", "").replace(form, "")
    return text


def outside_holders(root) -> list[str]:
    """The spellings of the worktrees of ``root`` that lie outside it, longest
    first (S4R-delivery-C2-1): the exact paths of ``git worktree list``, with
    their resolved forms beside them, this project's own path left out. A
    holder is named in a stored detail by such an exact string, never by a
    pattern — a pattern over any absolute path also swallows git's and a
    hook's own lines (``error: /usr/local/bin/black: not found``) and stops
    at a space in a path."""
    try:
        raw = gitrun.git(root, "worktree", "list", "--porcelain")
    except gitrun.GitError:
        return []
    own = {str(Path(root)), _resolve(Path(root)).as_posix()}
    spellings: list[str] = []
    for line in raw.splitlines():
        if not line.startswith("worktree "):
            continue
        path = line[len("worktree "):].strip().rstrip("/")
        if not path or path in own:
            continue
        for form in dict.fromkeys([path, _resolve(Path(path)).as_posix()]):
            if form not in own and form not in spellings:
                spellings.append(form)
    spellings.sort(key=len, reverse=True)  # a holder inside a holder: longest first
    return spellings


def for_record(root, text: str) -> str:
    """The tracked form of an output text (D33-21): this project's absolute
    path gone, and a checkout outside the project named by its exact path —
    the spellings of :func:`outside_holders` are replaced, where they end a
    path component, with ``a checkout outside the project (<basename>)``
    (S4R-delivery-C2-1), so a holder whose path holds a space is named whole
    and under its right basename. A path that only begins with a holder's
    spelling (``<holder>-venv/bin/black``) is no mention of the checkout and
    stays as it was written (co-state-C1-5). Any other absolute path is git's
    or a hook's own line and stays as it was written (S4R-delivery-11)."""
    text = without_root(root, text)
    for holder in outside_holders(root):
        name = f"a checkout outside the project ({Path(holder).name})"
        # co-state-C1-5, third round: the rule is turned round so that it
        # fails safe (D33-21). A list of the characters that may follow a
        # holder leaves the path in the record at every character the list
        # forgot — the space alone for whitespace, and ';'. So the spelling
        # is replaced UNLESS what follows continues the path component: a
        # word character, '_' or '-', or a '.' that a word character
        # follows. Every terminator — the end of the text, a separator, a
        # quote, whitespace of every kind (a newline inside the text, a tab,
        # a carriage return), ':' ',' ';' ')' ']' '>' '|' and a '.' that
        # closes or ends a sentence — replaces; '<holder>-venv',
        # '<holder>2' and '<holder>.bak' are other paths and stay as
        # written. A plain str.replace renamed a tool path that merely
        # begins with the holder's path.
        ends_component = re.compile(re.escape(holder) + r"(?![\w\-]|\.[\w\-])")
        text = ends_component.sub(lambda _match: name, text)
    return text


def checkout_message(root, story: str, checkout: Path) -> str:
    """The ``checkout_dirty`` error (plan 3.2); the checkout named project-
    relatively or as the main checkout (D33-21)."""
    return (
        f"the merge of {story} would overwrite uncommitted changes in "
        f"{relative(root, checkout)}: commit or stash them there, then run the story again"
    )


# -------------------------------------------------------- git through hooks ---


#: A name the shell's own ``unset -v`` takes: letters, digits and the
#: underscore, no digit first (co-final-product-277-r4, ruling (S1)).
_SHELL_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

#: The first words of the git environment strip's own refusal. The strip
#: names no git and no hook, because no git child was started
#: (co-final-product-277-r4, ruling (S4); :func:`merge_refused` reads it).
_STRIP_REFUSAL = "the delivery's git environment strip"


class _StripError(RuntimeError):
    """The git environment strip of :func:`hook_git` cannot take a dropped
    name out of the child's environment: the name is no shell identifier,
    so the shell's own ``unset -v`` cannot take it out and no shell is
    started — the delivery refuses instead of starting a child that takes
    the caller's git environment (fails closed, co-final-product-277-r4,
    ruling (S1))."""


def _strip_prefix(ctx, env: dict[str, str]) -> list[str]:
    """The ``unset -v <name>`` words that take the caller's git environment
    back out of the child ``ctx.run`` starts, the shell's own builtin in
    the one command line (co-final-product-277-r3, ruling (R2): the two
    halves of one delivery read one history and one repository;
    co-final-product-277-r4, ruling (S1): no program of the child's
    ``PATH`` stands between the shell and git, and ``env`` is asked of no
    ``PATH``). The names are the one home's —
    :func:`vsdd.state.gitrun.dropped_names`, the runner's two tuples and
    its matcher as they stand — read from the environment the child would
    hold, the job's environment under this call's overlay; no name of the
    runner's lists is typed here. A dropped name that is no shell
    identifier raises :class:`_StripError`: the line stops before
    ``git`` runs. The one home's matcher is an ASCII grammar (``[0-9]``,
    and the two tuples hold fixed identifiers), so every name it answers
    is a shell identifier by construction and no environment reaches this
    branch — the guard stands to fail closed, and its tests reach it
    through a stand-in of :func:`vsdd.state.gitrun.dropped_names`
    (co-final-product-277-r4-C1-1). The three
    settings of the call (:data:`gitrun.OBJECTS_AS_HELD`, ``LC_ALL``,
    ``GIT_TERMINAL_PROMPT``) and every other variable of the person's
    environment — the identity, the editor, ``PATH`` — reach the child as
    before (D6)."""
    from ..gates.jobs import command_env

    child = command_env(ctx.root, getattr(ctx, "config", None))
    child.update(env)
    names = gitrun.dropped_names(child)
    if not names:
        return []
    strange = [name for name in names if not _SHELL_NAME.fullmatch(name)]
    if strange:
        raise _StripError(
            f"{_STRIP_REFUSAL} cannot take "
            + ", ".join(repr(one) for one in strange)
            + " out of the child's environment: the name is not one a shell"
            " can unset"
        )
    return ["unset -v " + " ".join(shlex.quote(name) for name in names) + " &&"]


def hook_git(ctx, cwd, *args: str) -> tuple[int, str]:
    """Run one git command where a project's hook may run (D6): ``ctx.run``
    with shell-quoted arguments and a pinned locale, in the product
    environment, under the job's time limit. The environment carries
    ``GIT_NO_REPLACE_OBJECTS=1`` from :data:`gitrun.OBJECTS_AS_HELD`
    beside ``LC_ALL`` and ``GIT_TERMINAL_PROMPT``
    (co-final-product-277-C1-1): the merge, the commit and the
    fast-forward read the objects as held, like every child of the
    runner, however a replacement ref that stands in the repository was
    made. The command line begins with the shell's own
    ``unset -v <name> ... &&`` for every repository-locating and shaping
    git variable the runner drops that the child's environment would hold,
    read from the one home (:func:`vsdd.state.gitrun.dropped_names`): the
    shell itself takes the names out before git runs and no program of the
    child's ``PATH`` stands between the shell and git; the two halves of
    one delivery — its checks and its merge, its commit and its
    fast-forward — read one history and one repository
    (co-final-product-277-r3, ruling (R2); the shell's own builtin by
    co-final-product-277-r4, ruling (S1)), and a hook the repository's own
    configuration names runs as before (D6). The strip fails closed: a
    dropped name the shell cannot unset stops the line before git runs,
    the answer is a refusal of the strip's own that names the variable and
    says what a person does (co-final-product-277-r4, ruling (S4)), and
    nothing is merged — never a child that takes the caller's git
    environment. Returns the exit code and the last output line. What
    git and its hooks printed is appended to the job log (S4R-delivery-7):
    row 13 names that log, and ``ctx.run`` sends the output to its own
    truncated file, so the log would otherwise hold only the command line
    and the exit code."""
    env = {"LC_ALL": "C", "GIT_TERMINAL_PROMPT": "0", **gitrun.OBJECTS_AS_HELD}
    output = Path(ctx.root) / ".factory" / "local" / "tmp" / f"{ctx.key}.git.out"
    try:
        prefix = _strip_prefix(ctx, env)
    except _StripError as exc:
        return 127, (
            f"{exc}; no git child was started and nothing was merged; "
            "unset it in the shell the factory was started from, "
            f"then deliver again; log: {relative(Path(ctx.root), ctx.log)}"
        )
    result = ctx.run(
        " ".join([*prefix, "git", *(shlex.quote(str(one)) for one in args)]),
        cwd=Path(cwd),
        env=env,
        output=output,
    )
    text = output_text(ctx)
    if text.strip():
        _log_lines(ctx.log, text)
    lines = [one for one in text.splitlines() if one.strip()]
    return result.returncode, (lines[-1] if lines else "")


def output_text(ctx) -> str:
    """The whole output of the last ``hook_git`` call (S4R-delivery-10): the
    file ``ctx.run`` wrote, truncated afresh by every call."""
    output = Path(ctx.root) / ".factory" / "local" / "tmp" / f"{ctx.key}.git.out"
    try:
        return output.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def sandbox_in(ctx, line: str) -> bool:
    """Whether the sandbox marker is in this call's output (S4R-delivery-10):
    the last line and the whole output are searched — the marker need not sit
    on the last line."""
    return "operation not permitted" in f"{line}\n{output_text(ctx)}".lower()


def _log_lines(log, text: str) -> None:
    if log is None:
        return
    try:
        with open(Path(log), "ab") as handle:
            handle.write(text.encode("utf-8"))
    except OSError:
        pass  # a log write never fails a delivery


def log_lines(log, text: str) -> None:
    """The public seam of ``_log_lines``, for the modules beside delivery."""
    _log_lines(log, text)


def hooks_of(tree) -> list[str]:
    """The project's hook scripts a delivery commit can run in ``tree``
    (ORDER.md rule 7): those of ``pre-commit``, ``prepare-commit-msg`` and
    ``commit-msg`` that are executable files of the worktree's hooks
    directory, in that order. Empty means plain ``git``."""
    names: list[str] = []
    try:
        raw = gitrun.git(tree, "rev-parse", "--git-path", "hooks").strip()
    except gitrun.GitError:
        return names
    hooks_dir = Path(raw if Path(raw).is_absolute() else Path(tree) / raw)
    for name in ("pre-commit", "prepare-commit-msg", "commit-msg"):
        path = hooks_dir / name
        if path.is_file() and os.access(path, os.X_OK):
            names.append(name)
    return names


def merge_story(ctx, tree, strategy: str, head: str) -> tuple[int, str]:
    """Bring the story commit ``head`` into the integration worktree, without
    committing (D6): ``--squash``, or ``--no-ff --no-commit`` so both
    strategies run ``pre-commit`` and ``commit-msg`` and neither runs
    ``pre-merge-commit`` (platform item 45). Conflicts leave the merge in
    progress; the caller asks the worktree."""
    if strategy == "squash":
        return hook_git(ctx, tree, "merge", "--squash", head)
    return hook_git(ctx, tree, "merge", "--no-ff", "--no-commit", head)


def commit_staged(ctx, tree, story: str, title: str) -> tuple[int, str]:
    """Commit the staged merge with the story's own message: ``<id>: <title>``,
    a blank line and the ``Factory-Story`` trailer, and nothing else (D6) —
    no squashed message and no attribution is carried over. Hooks and signing
    run as the person configured them."""
    text = f"{story}: {title}\n\n{TRAILER}: {story}\n"
    path = Path(ctx.root) / ".factory" / "local" / "tmp" / f"{ctx.key}.message"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return hook_git(ctx, tree, "commit", "-F", str(path))


def merge_in(ctx, story_tree, old: str, story: str, title: str) -> tuple[bool, str, str]:
    """The conflict merge-in (D10): ``git merge --no-ff --no-commit <old>``
    in the story worktree, which leaves the conflicts as markers with the
    merge in progress for the repair step to conclude. A clean direction is
    committed by the tool; a commit git refuses there is aborted. Returns
    ``(in_progress, detail_head, error)``: the merge waits (the caller writes
    that it is in progress and names the files), or the clean direction's
    detail, or the refusal text.

    A non-zero merge exit is the merge in progress only when git says so —
    MERGE_HEAD set or unresolved entries (S4R-delivery-10); any other refusal
    (the sandbox, an untracked file in the way) is a refusal naming its
    cause, never a phantom "in progress"."""
    code, line = hook_git(ctx, story_tree, "merge", "--no-ff", "--no-commit", old)
    if code != 0:
        if sandbox_in(ctx, line):
            return False, "", sandbox_refusal(ctx, line, tree=None)
        if merge_in_progress(story_tree):
            return True, "", ""
        return False, "", merge_refused(ctx, who_refused(line, story_tree), Path(story_tree), line)
    code, line = commit_staged(ctx, story_tree, story, title)
    if code == 0:
        return False, "the integration branch's head was merged in and committed", ""
    error = sandbox_refusal(ctx, line, tree=None) if sandbox_in(
        ctx, line
    ) else merge_refused(ctx, who_refused(line, story_tree), Path(story_tree), line)
    _abort(ctx, story_tree)
    return False, "", error


def merge_in_progress(tree) -> bool:
    """Git's own signs of a merge going on in ``tree``: MERGE_HEAD set, or
    unresolved entries in the index."""
    try:
        raw = gitrun.git(tree, "rev-parse", "--git-path", "MERGE_HEAD").strip()
    except gitrun.GitError:
        return unmerged(tree)
    path = Path(raw if Path(raw).is_absolute() else Path(tree) / raw)
    return path.is_file() or unmerged(tree)


def unmerged(tree) -> bool:
    """Whether ``tree`` holds unresolved merge entries."""
    try:
        return bool(gitrun.git(tree, "diff", "--name-only", "--diff-filter=U").strip())
    except gitrun.GitError:
        return False


def _abort(ctx, story_tree) -> None:
    try:
        hook_git(ctx, story_tree, "merge", "--abort")
    except Exception:  # noqa: BLE001 - an abort that fails is the next call's state
        pass


def who_refused(line: str, tree) -> str:
    """``git hook <names>`` when the worktree carries executable hooks, else
    plain ``git`` (ORDER.md rule 7)."""
    names = hooks_of(tree)
    return f"git hook {', '.join(names)}" if names else "git"


def sandbox_refusal(ctx, line: str, tree) -> str:
    """The row-13 refusal whose cause is the Bash sandbox (D7, ORDER.md
    rule 7): the word ``sandbox``, git's own line and the log, and nothing
    undone."""
    where = f" in {relative(Path(ctx.root), tree)}" if tree is not None else ""
    return (
        f"the sandbox refused the merge commit{where}: {line}; "
        f"log: {relative(Path(ctx.root), ctx.log)}"
    )


def merge_refused(ctx, who: str, tree, line: str) -> str:
    """The row-13 refusal: ``<git hook <names> or git> refused the merge
    commit in <path>: <last line>; log: <job log>``. A refusal of the
    delivery's git environment strip is answered as the strip's own
    sentence, unframed: no git child was started, the variable that could
    not be taken out is named, and the sentence carries the person's step
    (ORCH-1622, co-final-product-277-r4, ruling (S4))."""
    if line.startswith(_STRIP_REFUSAL):
        return line
    return (
        f"{who} refused the merge commit in {relative(Path(ctx.root), tree)}: {line}; "
        f"log: {relative(Path(ctx.root), ctx.log)}"
    )


NO_CHANGES_MARKS = ("nothing to commit", "no changes added")


# --------------------------------------------------------- the branch move ---


def move_branch(ctx, branch: str, old: str, new: str, *, home=None) -> tuple[str, str]:
    """Steps 2 to 4 of the local mode (commands/story-deliver.md; D6, VSA-10).

    The target branch moves from the head that was read and from no other.
    With the branch checked out in a worktree the tool runs ``git merge
    --ff-only <new>`` there through the hooks' path; otherwise it is the one
    ``git update-ref refs/heads/<branch> <new> <old>``, whose ``<old>``
    argument is the only guard — it moves nothing but a branch sitting at
    ``old`` (S4R-delivery-9). ``home`` is the directory the git calls run at
    (D6: ``None`` is the project root, as today). Returns ``("moved", "")``;
    ``("stale", <head now>)`` when the branch is not at ``old``, nothing
    changed; or ``("dirty", <the checkout_dirty error>)`` when git refused
    the fast-forward and the branch still sits at ``old`` — the story's
    line when the context carries a story, the page's M-DIRTY text with the
    branch in <b> (commands/release.md) when it does not: the release's
    landing. G6 calls it.
    """
    root = Path(home) if home is not None else Path(ctx.root)
    holder = _worktree_holding(root, branch, home=root)
    if holder is None:
        # S4R-delivery-9: the update-ref's last argument is the guard itself
        # — it moves nothing but a branch sitting at ``old``. There is no
        # cheaper pre-check in front of it: a move answered by a pre-check
        # would never exercise the verifier, and only the pair of them
        # together is the promised guarantee.
        try:
            gitrun.git(root, "update-ref", f"refs/heads/{branch}", new, old)
        except gitrun.GitError:
            return "stale", _branch_head(root, branch)
        return "moved", ""
    code, line = hook_git(ctx, holder, "merge", "--ff-only", new)
    now = _branch_head(root, branch)
    if code == 0:
        return "moved", ""
    if now and now != old:
        return "stale", now
    if sandbox_in(ctx, line):
        # D7: a git write of delivery the sandbox refused is named as such; the
        # caller answers refused, and nothing has moved.
        return "dirty", sandbox_refusal(ctx, line, holder)
    story = ctx.args.get("story", "")
    if story:
        return "dirty", checkout_message(root, story, holder)
    # REL-3: the release's landing (gates/release_land.py) holds no story, and
    # its _with_again appends the release's own remedy. Its answer is the page's
    # M-DIRTY text (commands/release.md) with the branch in <b>, never the
    # story's line with an empty story.
    return "dirty", (
        f"the checkout that holds {branch} has changes the release would "
        f"overwrite: commit or stash them"
    )


def _branch_head(root, branch: str) -> str:
    try:
        return gitrun.git(root, "rev-parse", f"refs/heads/{branch}")
    except gitrun.GitError:
        return ""


def _worktree_holding(root: Path, branch: str, *, home=None) -> Path | None:
    """The worktree that has ``branch`` checked out, or ``None``. ``home``
    is the directory the git call runs at (D6: ``None`` is ``root``)."""
    try:
        raw = gitrun.git(home if home is not None else root,
                         "worktree", "list", "--porcelain")
    except gitrun.GitError:
        return None
    path: Path | None = None
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("worktree "):
            path = Path(line[len("worktree "):])
        elif line.startswith("branch ") and path is not None:
            if line[len("branch "):] == f"refs/heads/{branch}":
                return path
            path = None
    return None


# ------------------------------------------------------------ the intent (D5) ---


def write_intent(root, story: str, fields: dict) -> None:
    path = intent_path(root, story)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(fields, sort_keys=True).encode("utf-8")
    from ..state.store import write_via_tmp

    write_via_tmp(path, data)


def read_intent(root, story: str) -> dict | None:
    from ..state.store import read_record

    return read_record(intent_path(root, story))


def drop_intent(root, story: str) -> None:
    try:
        intent_path(root, story).unlink()
    except OSError:
        pass


def carries_trailer(root, commit: str, story: str, *, home=None) -> bool:
    """Whether ``commit``'s message carries the story's trailer, as git
    reads a message's trailers (ORCH-1406): the key matches without case
    and with a blank before the colon, and git trims a value of blanks,
    tabs and line ends. A value adopts only where it is the story's id
    whole, byte for byte: a value that holds the id and more does not, a
    folded continuation does not, and the reader itself trims nothing.
    The values arrive NUL-separated, read as bytes. ``home`` is the
    directory the git call runs at (D6: ``None`` is the root)."""
    try:
        raw = gitrun.git_bytes(
            home if home is not None else root, "show", "-s",
            f"--format=%(trailers:key={TRAILER},valueonly,"
            f"separator=%x00)%x00", commit)
    except gitrun.GitError:
        return False
    values = raw.removesuffix(b"\n").split(b"\x00")
    return bool(story) and any(v == story.encode("utf-8") for v in values)


def trailer_commit(root, base: str, branch: str, story: str, *, home=None) -> str:
    """D5's second route: the newest commit of ``<base>..<branch>`` whose
    trailer names ``story``; empty when there is none. ``home`` is the
    directory the git call runs at (D6: ``None`` is the project root)."""
    span = f"{base}..{branch}" if base else branch
    try:
        commits = gitrun.git(home if home is not None else root,
                             "rev-list", span).splitlines()
    except gitrun.GitError:
        return ""
    for commit in commits:
        # the trailer is read where the commits were listed (ORCH-1279): at a
        # hub member that is the member's repository, whose commits are
        # unknown at the hub's root
        if carries_trailer(root, commit, story, home=home):
            return commit
    return ""


def lock_wait(ctx) -> float:
    """The delivery lock's wait (D11): what the job has left, at most 900 s."""
    return min(max(float(ctx.remaining()), 0.0), 900.0)


def lock_seconds(wait: float) -> int:
    """The whole seconds the lock wait is reported with."""
    return max(math.ceil(wait), 0)
