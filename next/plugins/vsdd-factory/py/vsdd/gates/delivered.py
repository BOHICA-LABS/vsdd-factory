"""Who wrote the lines a tests step took out of the story's base (ORCH-740).

The red gate's removal line names the commit that wrote those lines and,
where exactly one story's delivery record holds that commit, the story -- so
that no test-writer is sent into the history to find it. A reader of git and
of the closure records only: it judges nothing, changes nothing, and
whatever it cannot read it says in plain words. Every fault of its reads is
caught here; none of it ever raises into the gate.

One rule for every git read of the reader (fix-red-gate-packet-words-C2-1):
each read lists the answers that are its own -- an object the repository
does not hold answers ``<id> missing`` to ``git cat-file --batch-check``,
and ``merge-base``'s exit 1 says not an ancestor -- and anything else is a
fault, said as a read that failed, never stated as a fact of ancestry or of
absence.
"""

from __future__ import annotations

from pathlib import Path
import re

_HEAD = re.compile(rb"^([0-9a-f]{40}) \d+ (\d+)")
_ID = re.compile(r"[0-9a-f]{40}")

#: At most this many commits are named in one line; the rest are counted.
NAMED = 2

_COULD_NOT_READ = " (the gate could not read which commit wrote them)"
_UNREADABLE = ", its delivery record could not be read"
_CUT = ", this clone's history is cut at it and the writer cannot be read"


def _blame(tree, base: str, place: str) -> dict:
    """Line number in the base's file -> the full commit id that wrote it
    (`git blame --no-ignore-revs-file --porcelain <base> -- <place>`: the
    header line of each of the base's lines names the commit that wrote it).
    One child a place. ``--no-ignore-revs-file`` keeps the person's
    ``blame.ignoreRevsFile`` out of the gate's read: a global list this
    repository does not hold would fail the blame (git 2.43), and the gate
    is no reader of the person's blame configuration."""
    from ..state import gitrun

    raw = gitrun.git_bytes(tree, "blame", "--no-ignore-revs-file",
                           "--porcelain", base, "--", place)
    by_line: dict = {}
    for one in raw.split(b"\n"):
        if one.startswith(b"\t"):
            continue  # a line of the file's text
        head = _HEAD.match(one)
        if head is not None:
            by_line[int(head.group(2))] = head.group(1).decode("ascii")
    return by_line


def _cuts(tree) -> set:
    """The commits at which this repository's history is cut: the ids the
    ``shallow`` file names, written there by ``git clone --depth`` (ORCH-825).
    Read once a call, one child a place: ``rev-parse --path-format=absolute
    --is-shallow-repository --git-path shallow`` answers the shallowness and
    the file's absolute path together, in a main and in a linked worktree
    alike (measured on git 2.43.0). Its answers are listed: ``false`` and a
    path means no cut; ``true`` and a path names the file to read. Anything
    else is a fault, raised (a ``GitError`` of the rev-parse, an ``OSError``
    of the file): the caller says what it could not read, it states no
    writer, and a file it cannot read is never read as 'no cut'. In a
    shallow clone git blame gives every line older than the cut to the
    commit at the cut and says nothing of it in its porcelain form
    (git 2.43.0), so a commit at the cut is never named as the writer of
    the lines."""
    from ..state import gitrun

    answer = gitrun.git(tree, "rev-parse", "--path-format=absolute",
                        "--is-shallow-repository", "--git-path", "shallow")
    lines = answer.splitlines()
    if len(lines) == 2 and lines[0] == "false" and lines[1]:
        return set()  # the whole history is here: the read's own no answer
    if len(lines) != 2 or lines[0] != "true" or not lines[1]:
        raise gitrun.GitError(
            f"rev-parse --is-shallow-repository answered {answer!r}", 0, answer)
    text = Path(lines[1]).read_text(encoding="utf-8", errors="replace")
    return {one for one in text.split() if _ID.fullmatch(one)}


def _deliveries(root) -> list:
    """(story, merged commit, landed commits) of every story closure of
    every cycle of the project whose ``delivery.merged_sha`` is a whole
    commit id. Whatever ``delivery.merged_by`` says, the record holds its
    commits. A record that cannot be read raises nothing here: the caller
    catches, and each commit is then named without its story."""
    from ..state.cycles import cycles_dir
    from ..state.store import read_record

    found: list = []
    directory = cycles_dir(root)
    if not directory.is_dir():
        return found
    for cycle_path in sorted(directory.iterdir()):
        units = cycle_path / "units"
        if not units.is_dir():
            continue
        for path in sorted(units.glob("*.json")):
            record = read_record(path, "closure-record")
            if record is None or str(record.get("workflow", "")) != "story":
                continue
            delivery = record.get("delivery")
            if not isinstance(delivery, dict):
                continue
            merged = str(delivery.get("merged_sha", "") or "")
            if not _ID.fullmatch(merged):
                continue  # a descoped story holds no merged commit
            landed = delivery.get("landed")
            landed = ([str(one) for one in landed if one]
                      if isinstance(landed, list) else [])
            found.append((str(record.get("subject", "")), merged, landed))
    return found


def _held(tree, merged: str) -> bool:
    """Whether this repository holds the record's merged commit: the read
    whose answer decides absence (fix-red-gate-packet-words-C2-1).
    ``git cat-file --batch-check``, the id on standard input, answers
    ``<id> missing`` and exits 0 for an object the repository does not hold
    (measured on git 2.43.0); that answer alone is absence. A fault of the
    read (exit 128, a timeout) is raised, never read as absence."""
    from ..state import gitrun

    answer = gitrun.git(tree, "cat-file", "--batch-check", input=merged + "\n")
    return not answer.endswith(" missing")


def _holding(tree, commit: str, deliveries: list) -> set:
    """Every story whose delivery record holds ``commit``: the merged commit
    itself, a commit of ``delivery.landed``, or a commit that came in with a
    merge (an ancestor of the merged commit and not of its first parent: a
    local delivery that merges with --no-ff; a squash is the first case, and
    a hand commit that lies on the integration branch before a later story's
    merge is an ancestor of the first parent and is not that story's). A
    merged commit this repository does not hold (another member of a hub)
    is skipped, never a fault: absence is decided by the listed answer of
    :func:`_held`, ``<id> missing``. A git fault of any read -- the
    existence read, ``rev-list --parents``, ``merge-base`` (but its own exit
    1 is the answer not an ancestor) -- is raised: the caller says the
    delivery record could not be read, it does not state a fact of ancestry
    or of absence a fault took away."""
    from ..state import gitrun

    def _under(a: str, b: str) -> bool:
        try:
            gitrun.git(tree, "merge-base", "--is-ancestor", a, b)
        except gitrun.GitError as exc:
            if exc.returncode == 1:
                return False  # merge-base's own answer: not an ancestor
            raise  # a fault (128, a timeout): the caller is told
        return True

    stories: set = set()
    for story, merged, landed in deliveries:
        if commit == merged or commit in landed:
            stories.add(story)
            continue
        if not _held(tree, merged):
            continue  # <id> missing, exit 0: the record's own absence answer
        row = gitrun.git(tree, "rev-list", "--parents", "-n", "1", merged).split()
        if len(row) >= 3 and _under(commit, merged) and not _under(commit, row[1]):
            stories.add(story)
    return stories


def wrote(root, tree, base: str, place: str, lines) -> str:
    """The words, in brackets and with a leading space, that name who wrote
    ``lines`` (line numbers in the base's file) of ``place``: each commit by
    its first twelve characters and, where exactly one story's delivery
    record holds it, that story. The bracket stands directly after the
    removal line's first clause, so the cap of 400 characters cuts the
    instruction and never a name. What the reader cannot read it says; it
    never raises -- the last resort of the body answers could-not-read for
    any fault the reads below do not name themselves."""
    try:
        return _answer(root, tree, base, place, lines)
    except Exception:
        # The reader never raises into the gate (row 75's ruling, clause 7):
        # a fault here costs the bracket's words, never the gate's verdict.
        return _COULD_NOT_READ


def _answer(root, tree, base: str, place: str, lines) -> str:
    from ..state import gitrun
    from ..state.store import StoreCorrupt

    try:
        by_line = _blame(tree, base, place)
    except gitrun.GitError:
        return _COULD_NOT_READ
    commits: list = []
    for number in lines:
        commit = by_line.get(number, "")
        if commit and commit not in commits:
            commits.append(commit)
    if not commits:
        return _COULD_NOT_READ
    try:
        cuts = _cuts(tree)
    except (gitrun.GitError, OSError):
        # the shallowness read faulted (the rev-parse, or the file it named,
        # unreadable): no commit can be named as the writer (any of them
        # might stand at an unseen cut), so the bracket says what the
        # reader could not read
        return _COULD_NOT_READ
    # A record this reader cannot decode (bytes that are no UTF-8, a nesting
    # no depth of stack parses) says so all the same: the store lets
    # UnicodeDecodeError (a ValueError) and RecursionError out.
    try:
        deliveries = _deliveries(root)
    except (StoreCorrupt, OSError, ValueError, RecursionError):
        deliveries = None
    parts = []
    for commit in commits[:NAMED]:
        if commit in cuts:
            # ORCH-825: in a shallow clone the blame gives the lines older
            # than the cut to the commit at the cut; the writer cannot be
            # read there, and no story is named.
            parts.append(f"{commit[:12]}{_CUT}")
            continue
        if deliveries is None:
            parts.append(f"{commit[:12]}{_UNREADABLE}")
            continue
        try:
            stories = _holding(tree, commit, deliveries)
        except gitrun.GitError:
            # a fault of the ancestry reads is not the answer "not an
            # ancestor": the commit stays named, its record unread
            parts.append(f"{commit[:12]}{_UNREADABLE}")
            continue
        if len(stories) == 1:
            parts.append(f"{commit[:12]}, the delivery of {next(iter(stories))}")
        elif len(stories) > 1:
            parts.append(f"{commit[:12]}, a commit more than one story's delivery record holds")
        else:
            parts.append(f"{commit[:12]}, a commit no story's delivery record holds")
    more = len(commits) - NAMED
    tail = f" and {more} more" if more > 0 else ""
    return " (written by " + ", and ".join(parts) + tail + ")"
