"""The delivery's trailer reader leans on git's trailer format (the r2
pass, ORCH-2134): ``%(trailers:key=Factory-Story,valueonly,separator=%x00)%x00``.
The fact, on the git at hand — it runs in the CI job ``git-floor``
(``VSDD_GIT_FLOOR=1``, the floor's git) and wherever ``tests/gitfloor`` is
named; a unit leg that plays it is a workflow line, not the unit's: the
format prints each value of the key whole, with NUL between the values,
trimmed of blanks, tabs and line ends alone — the verbatim cases below
hold the tab, the blank and tab, and the lone carriage return, the
no-break space and form feed cases hold the ``alone`` — it prints the two
lines of a folded value, and it prints no value where the message holds
no trailer of the key."""

from __future__ import annotations

import subprocess
from pathlib import Path

FORMAT = "%(trailers:key=Factory-Story,valueonly,separator=%x00)%x00"
ID = b"S-9.01"


def _git(root, *args, check=True):
    return subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                          check=check).stdout


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "r"
    repo.mkdir(parents=True)
    _git(tmp_path, "init", "-q", "-b", "main", str(repo))
    _git(repo, "config", "user.email", "facts@test")
    _git(repo, "config", "user.name", "Facts")
    (repo / "f.txt").write_bytes(b"one\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "seed")
    return repo


def _commit_message_bytes(repo: Path, message: bytes) -> str:
    """The message's exact bytes on a commit of its own, verbatim (git's
    whitespace cleanup may not touch them); the sha back. The message file
    sits under ``.git`` so the worktree stays clean."""
    mf = repo / ".git" / "fact-message.bin"
    mf.write_bytes(message)
    _git(repo, "commit", "-q", "--allow-empty", "--cleanup=verbatim",
         "-F", str(mf))
    return _git(repo, "rev-parse", "HEAD").decode().strip()


def _printed_values(repo: Path, sha: str) -> list:
    """The values git prints for the key, read the way the reader reads
    them: the output's one closing line end taken off, the rest split at
    NUL."""
    raw = _git(repo, "show", "-s", f"--format={FORMAT}", sha)
    raw = raw[:-1] if raw.endswith(b"\n") else raw
    assert raw.endswith(b"\x00"), raw
    raw = raw[:-1]
    return raw.split(b"\x00") if raw else []


def test_the_trailer_format_prints_each_value_whole(tmp_path):
    repo = _repo(tmp_path)
    # each value of the key whole: the id, nothing behind it
    sha = _commit_message_bytes(repo, b"Sub\n\nFactory-Story: S-9.01\n")
    assert _printed_values(repo, sha) == [ID]
    # a no-break space behind the id stays in the value (git trims blanks,
    # tabs and line ends alone)
    sha = _commit_message_bytes(
        repo, b"Sub\n\nFactory-Story: S-9.01\xc2\xa0\n")
    assert _printed_values(repo, sha) == [ID + b"\xc2\xa0"]
    # and a form feed behind the id stays in the value
    sha = _commit_message_bytes(
        repo, b"Sub\n\nFactory-Story: S-9.01\x0c\n")
    assert _printed_values(repo, sha) == [ID + b"\x0c"]
    # git trims the value of blanks, tabs and line ends alone (measured
    # on git 2.43.0 with --cleanup=verbatim): a blank and a tab behind
    # the id, a tab before the value and a lone carriage return behind
    # it each leave the value the id whole — the untrimmed bytes would
    # fail here
    sha = _commit_message_bytes(
        repo, b"Sub\n\nFactory-Story: S-9.01 \t\n")
    assert _printed_values(repo, sha) == [ID]
    sha = _commit_message_bytes(repo, b"Sub\n\nFactory-Story:\tS-9.01\n")
    assert _printed_values(repo, sha) == [ID]
    sha = _commit_message_bytes(repo, b"Sub\n\nFactory-Story: S-9.01\r\n")
    assert _printed_values(repo, sha) == [ID]
    # several trailers: each value, with NUL between them
    sha = _commit_message_bytes(
        repo, b"Sub\n\nFactory-Story: S-7.99\nFactory-Story: S-9.01\n")
    assert _printed_values(repo, sha) == [b"S-7.99", ID]
    # a folded value prints as its two lines
    sha = _commit_message_bytes(
        repo, b"Sub\n\nFactory-Story: S-9.01\n and the folded line\n")
    assert _printed_values(repo, sha) == [ID + b"\n and the folded line"]
    # no trailer of the key: no value
    sha = _commit_message_bytes(repo, b"Sub\n\nplain prose, no trailer\n")
    assert _printed_values(repo, sha) == []
