"""The scenario support (plan proof-team-1 3.3; ``W``).

Every command here runs through the real product — a command through
:meth:`Clone.vsdd` or :meth:`Clone.run`, a record read out of a git ref the
product itself wrote. ``W.to`` (walking a story to a position) is
``proof-team-2``'s (its 3.3); this module holds what the eight scenarios of
tree ``T0`` and the two-session run stand on.
"""

from __future__ import annotations

import json
import subprocess
import threading
import time
from pathlib import Path

from vsdd.state.mount import STATE_BRANCH as F

from .gitlog import Call  # noqa: F401 - re-exported for the scenarios' sake
from .harness import HarnessError, TESTS, closed_git_env

__all__ = [
    "TWO_STORIES",
    "F",
    "two_stories",
    "synced",
    "survey",
    "at_once",
    "tracked",
    "claims",
    "bare_env",
    "bare_git",
]

#: The two-story overlay: ``story-ready``'s files byte for byte, plus a
#: second story on files of its own, one wave holding both (3.4).
TWO_STORIES = TESTS / "fixtures" / "two-stories"

_JOIN_BOUND = 300.0
_SYNC_STEP = 1.0


def two_stories(directory, *, root_name: str = "proj") -> Path:
    """Load the two-story overlay into ``<directory>/<root_name>`` and
    answer that root: the project builder ``make_team`` is given
    (``root_name="project"``, with the same word passed to ``make_team``)."""
    from tests.e2e.fixtures.load import load

    root = Path(directory) / root_name
    load(str(TWO_STORIES), root, local=True)
    return root


def synced(clone, *, bound: float = 120.0) -> dict:
    """``vsdd sync --json`` as a person, again while the answer is
    ``pending`` (the job form's "retry: vsdd sync"), until the sync has an
    outcome of its own or ``bound`` seconds pass
    (:class:`HarnessError` ``sync_pending``). A call that timed out or
    printed no JSON is no outcome: ``sync_unanswered``, never a quiet
    ``{}``."""
    deadline = time.monotonic() + bound
    while True:
        answer = clone.vsdd("sync", "--json", who="person", timeout=bound + 60.0)
        data = answer.data if isinstance(answer.data, dict) else None
        if data is None or "state" not in data:
            raise HarnessError(
                "sync_unanswered",
                f"{clone.name}: vsdd sync gave no answer of its own "
                f"(code {getattr(answer, 'code', '?')})",
            )
        state = str(data.get("state") or "")
        if state != "pending":
            return data
        if time.monotonic() >= deadline:
            raise HarnessError(
                "sync_pending",
                f"{clone.name}: vsdd sync stayed pending for {bound:g} s",
            )
        time.sleep(_SYNC_STEP)


def survey(clone, workflow: str, subject: str = "", *, bound: float = 300.0):
    """One ``vsdd survey`` in the clone, as the caller the wall table grants
    the survey (a pipeline step): the harness's own :class:`Result`, with
    ``--json`` so ``data`` carries the survey's fields."""
    words = ["survey", workflow, "--json"]
    if subject:
        words += ["--subject", subject]
    return clone.vsdd(*words, who="agent", timeout=bound)


def at_once(*steps, bound: float = _JOIN_BOUND) -> list:
    """Run the steps at once: one thread a step, all behind one barrier, so
    the steps begin in the same beat. Answers what each step returned, in
    order, joined inside ``bound`` seconds
    (:class:`HarnessError` ``not_joined``); a step that raises hands its
    exception back to the caller."""
    barrier = threading.Barrier(max(len(steps), 1))
    answers: list = [None] * len(steps)
    failures: list = [None] * len(steps)

    def run(index: int, step):
        try:
            barrier.wait()
            answers[index] = step()
        except BaseException as exc:  # handed to the caller at the join
            failures[index] = exc
            barrier.abort()

    threads = [
        threading.Thread(target=run, args=(index, step), daemon=True)
        for index, step in enumerate(steps)
    ]
    for thread in threads:
        thread.start()
    deadline = time.monotonic() + bound
    for thread in threads:
        remaining = max(deadline - time.monotonic(), 0.0)
        thread.join(timeout=remaining)
    alive = [index for index, thread in enumerate(threads) if thread.is_alive()]
    if alive:
        raise HarnessError(
            "not_joined",
            f"step {alive[0]} of {len(threads)} did not end within {bound:g} s",
        )
    for failure in failures:
        if failure is not None:
            raise failure
    return answers


def tracked(repo, rel: str, ref: str = F) -> "dict | None":
    """One JSON record at ``<ref>:<rel>`` in ``repo`` — a clone read through
    its own :meth:`Clone.env`, the bare repository through the harness's
    closed git. ``None`` when the record is absent; ``unreadable`` when it
    holds no JSON object."""
    text = _show(repo, rel, ref)
    if text is None:
        return None
    try:
        record = json.loads(text)
    except ValueError as exc:
        raise HarnessError("unreadable", f"{ref}:{rel}: {exc}") from None
    if not isinstance(record, dict):
        raise HarnessError("unreadable", f"{ref}:{rel} holds no JSON object")
    return record


def claims(team, cycle: str) -> dict:
    """The claim files of one cycle, by ``team-claims`` 3's layout
    (``cycles/<cycle>/claims/<scope>.json``, a story's claim being
    ``story.<id>.json``), read on the remote's state branch; the dict maps
    the scope's name to its record. Empty when the cycle holds no claim
    yet."""
    prefix = f"cycles/{cycle}/claims"
    names = _ls_tree(team.bare, prefix)
    found = {}
    for name in names:
        text = _bare_show(team.bare, f"{F}:{prefix}/{name}")
        if text is None:
            continue
        try:
            record = json.loads(text)
        except ValueError as exc:
            raise HarnessError("unreadable", f"{prefix}/{name}: {exc}") from None
        found[name.removesuffix(".json")] = record
    return found


def bare_git(bare, *args: str) -> str:
    """One git of the scenarios in the team's bare repository, stdout
    whole; the harness's ``git_failed`` when it fails."""
    done = subprocess.run(
        ["git", *args],
        cwd=str(bare),
        env=bare_env(bare),
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:
        raise HarnessError(
            "git_failed", f"git {' '.join(args)}: {done.stderr.strip()}"
        )
    return done.stdout


def bare_env(bare) -> dict:
    """The closed environment of a git run in the team's bare repository:
    the harness's own door for a git outside a clone — a scratch ``HOME``
    and git configuration under the team directory, never the person's."""
    return closed_git_env(Path(bare).parent.parent / "git-home")


def _show(repo, rel: str, ref: str) -> "str | None":
    getter = getattr(repo, "git", None)
    if callable(getter) and hasattr(repo, "root"):
        return _show_in_clone(repo, rel, ref)
    return _bare_show(Path(repo), f"{ref}:{rel}")


def _show_in_clone(clone, rel: str, ref: str) -> "str | None":
    done = subprocess.run(
        ["git", "show", f"{ref}:{rel}"],
        cwd=str(clone.root),
        env=clone.env(),
        capture_output=True,
        text=True,
    )
    return _shown(f"{ref}:{rel}", done)


def _bare_show(bare: Path, spec: str) -> "str | None":
    done = subprocess.run(
        ["git", "show", spec],
        cwd=str(bare),
        env=bare_env(bare),
        capture_output=True,
        text=True,
    )
    return _shown(spec, done)


def _shown(spec: str, done) -> "str | None":
    if done.returncode == 0:
        return done.stdout
    if done.returncode == 128 and "does not exist" in done.stderr:
        return None
    raise HarnessError(
        "unreadable", f"{spec}: git show failed: {done.stderr.strip()}"
    )


def _ls_tree(bare: Path, prefix: str) -> "list[str]":
    spec = F + ":" + prefix.rstrip("/")
    # the tree is absent whenever the cycle holds no claim at all -- at
    # every scenario's start, and after each claim's removal: an empty
    # listing, not a fault (plan 3.3 promises {})
    checked = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", spec],
        cwd=str(bare),
        env=bare_env(bare),
        capture_output=True,
        text=True,
    )
    if checked.returncode == 1 and not checked.stderr.strip():
        return []
    if checked.returncode != 0:
        raise HarnessError(
            "unreadable", f"{spec}: git rev-parse failed: {checked.stderr.strip()}"
        )
    done = subprocess.run(
        ["git", "ls-tree", "--name-only", "-z", spec],
        cwd=str(bare),
        env=bare_env(bare),
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:
        raise HarnessError(
            "unreadable", f"{spec}: git ls-tree failed: {done.stderr.strip()}"
        )
    return [name for name in done.stdout.split("\0") if name]
