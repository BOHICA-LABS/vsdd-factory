"""A long history by one ``git fast-import`` (plan team-harness 3.5, fact
T6): ``count`` commits on ``ref``, each changing the path ``file(i)`` gives,
made by one import and no rounds of subprocesses. Every commit has one
parent: the commit before it, or the ``base`` ref for the first."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from tempfile import mkdtemp

from .harness import HAND, HarnessError, Person, closed_git_env


def long_history(repo, ref, count, *, file=None, person: Person = HAND, base="") -> str:
    """Build ``count`` commits on ``ref`` and answer the head. ``file(i)``
    answers ``(path, text)``; ``base`` names the ref the first commit is
    built on. A ``count`` below 1, or one that is no integer, is
    ``bad_count``. The import runs in a closed environment: a scratch
    ``HOME``, never the person's git configuration."""
    try:
        counted = int(count)
    except (TypeError, ValueError):
        raise HarnessError("bad_count", f"count is {count!r}, not an integer") from None
    if counted < 1:
        raise HarnessError("bad_count", f"count is {counted}, below 1")
    count = counted
    if file is None:
        def file(i):
            return (f"history/file-{i}.txt", f"commit {i}\n")

    who = f"{person.name} <{person.email}>"
    home = Path(mkdtemp(prefix="team-history-home-"))
    env = closed_git_env(home)
    try:
        return _long_history(
            repo, ref, count, file=file, base=base, who=who, env=env,
        )
    finally:
        shutil.rmtree(home, ignore_errors=True)


def _long_history(repo, ref, count, *, file, base, who, env) -> str:
    previous = _head(repo, base, env) if base else ""
    stream = []
    for i in range(count):
        path, text = file(i)
        stream.append(f"commit refs/heads/{ref}")
        stream.append(f"mark :{i + 1}")
        stream.append(f"committer {who} {_stamp(i)} +0000")
        stream.append(f"data {len(message(i).encode('utf-8'))}")
        stream.append(message(i))
        if previous:
            stream.append(f"from {previous}")
        stream.append("M 644 inline " + path)
        body = text.encode("utf-8")
        stream.append(f"data {len(body)}")
        stream.append(text)
        previous = f":{i + 1}"
    done = subprocess.run(
        ["git", "fast-import", "--quiet"],
        cwd=str(Path(repo)),
        input=("\n".join(stream) + "\n").encode("utf-8"),
        capture_output=True,
        env=env,
    )
    if done.returncode != 0:
        raise HarnessError(
            "git_failed", "fast-import: " + done.stderr.decode("utf-8", "replace")
        )
    return _head(repo, ref, env)


def message(i: int) -> str:
    return f"history commit {i}"


def _stamp(i: int) -> int:
    # Deterministic instants spread one minute apart, so no timestamp test
    # is a race with the clock (every wait of the harness is bounded).
    return 1_700_000_000 + 60 * i


def _head(repo, ref: str, env) -> str:
    done = subprocess.run(
        ["git", "rev-parse", "--verify", "-q", f"refs/heads/{ref}"],
        cwd=str(Path(repo)), capture_output=True, text=True, env=env,
    )
    if done.returncode != 0:
        raise HarnessError("git_failed", f"{ref} has no head in {repo}")
    return done.stdout.strip()
