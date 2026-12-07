"""The flag pattern scanner (package F1; config/flags.md, "Patterns").

One child process for a call (plan D10): it reads the patterns and the file
list from standard input, prints ``{"ready": true}`` once they compile, then
one JSON line a file, in order. The scan of one file is stopped after
``limit`` seconds: the parent kills the child, records the file as stopped
and starts a new child for the files after it, so the loop ends. The child
arms ``signal.alarm`` per file, so an orphan of a killed scan ends too.

A match is one of ``re.finditer`` over the file's text, no flag added, at
least one character long (plan D9). The text is the bytes decoded as UTF-8
with ``surrogateescape``. A match is added when a line from that of
``start`` to that of ``end - 1`` is in the file's set of added lines; a
newline belongs to the line it ends.

:func:`scan` never raises. :func:`added_lines` raises
:class:`~vsdd.state.gitrun.GitError`, also for output outside plan D11's
grammar, and nothing else.
"""

from __future__ import annotations

import json
import math
import os
import re
import selectors
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

__all__ = ["FILE_SECONDS", "START_SECONDS", "TEXT_MODES", "Match", "Scan", "added_lines", "entries_at", "files_at", "scan"]

#: The scan of one file is stopped after five seconds
#: (config/flags.md, "Patterns").
FILE_SECONDS = 5.0

#: How long the first answer may take to come.
START_SECONDS = 30.0

#: How the worker is started. ``-I`` keeps the worker's script directory
#: (``vsdd/flags/``) off ``sys.path``, so a later module there named like a
#: standard-library module cannot shadow the real one (plan 5.4: the tree is
#: data). Tests stand a substitute in for this one attribute (an absent
#: interpreter, a worker that exits at once, one that prints another line)
#: and put back what was there.
_BASE_CMD = (sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker")


@dataclass(frozen=True)
class Match:
    """One match of one pattern in one file: ``pattern`` an index in
    ``patterns``; ``start`` and ``end`` character offsets; ``line`` that of
    ``start``, from 1; ``groups`` each named group, ``""`` if unmatched;
    ``added`` whether the match spans a character of an added line."""

    path: str
    pattern: int
    start: int
    end: int
    line: int
    groups: dict
    added: bool


@dataclass
class Scan:
    """The answer of one :func:`scan`: the matches by file, then ``start``,
    then pattern; the files whose scan passed ``limit``; the files that
    could not be read; the reason the scan failed, ``""`` when it did not."""

    matches: tuple
    stopped: tuple
    unreadable: tuple
    failed: str

    @property
    def measured(self) -> bool:
        """False when a file was stopped, unreadable or the scan failed: a
        check that cannot measure says so (the "cannot measure" rule)."""
        return not self.stopped and not self.unreadable and not self.failed


def scan(tree, files, patterns, *, added=None, limit=FILE_SECONDS, rev="") -> Scan:
    """Match every pattern against every file of ``files``, relative to
    ``tree``; ``added`` maps a file's relative path to the lines its diff
    adds, from 1. With ``rev``, ``tree`` is any work tree of the repository
    and each file's bytes are the blob ``rev:<file>``; a path that is no
    regular blob there is ``unreadable`` (plan widen/wave-3/flags-plan.md
    3.3). Never raises."""
    tree = Path(tree)
    names = [Path(name).as_posix() for name in files]
    pattern_texts = [str(pattern) for pattern in patterns]
    matches: list[Match] = []
    stopped: list[str] = []
    unreadable: list[str] = []
    failed = ""
    added_map = added or {}
    remaining = list(names)
    blobs: dict[str, str] = {}
    if rev:
        from ..state.gitrun import GitError

        try:
            blobs = _blobs_at(tree, rev)
        except GitError as exc:
            return _result([], [], [], f"cannot measure: git failed at {rev}: {exc}")
        read_now = [name for name in remaining if name not in blobs]
        unreadable.extend(read_now)
        remaining = [name for name in remaining if name in blobs]
    while remaining and not failed:
        # only the blobs of the files this round reads cross the pipe
        # (finding WR-flags-plan-21)
        round_blobs = {name: blobs[name] for name in remaining if name in blobs}
        proc = _start(tree, remaining, pattern_texts, limit, blobs=round_blobs)
        if proc is None:
            failed = "the scanner cannot start"
            break
        try:
            ready = _ready(proc, START_SECONDS)
            if not ready[0]:
                failed = ready[1]
                continue
            index = 0
            while index < len(remaining):
                path = remaining[index]
                kind, payload = _answer(proc, time.monotonic() + limit)
                if kind == "line":
                    problem = _shape_problem(path, payload, len(pattern_texts))
                    if problem is None and payload.get("unreadable"):
                        unreadable.append(path)
                        index += 1
                        continue
                    if problem is None:
                        # the answer's rows are already shaped, so
                        # _recorded cannot raise
                        matches.extend(_recorded(tree, path, payload, added_map))
                    if problem is not None:
                        failed = problem
                        break
                    index += 1
                    continue
                if kind == "timeout":
                    _kill(proc)
                    stopped.append(path)
                    remaining = remaining[index + 1 :]
                    break
                failed = f"the scanner ended while scanning {path}"  # end of output
                break
            else:
                remaining = []
        finally:
            _kill(proc)
    return _result(matches, stopped, unreadable, failed)


def files_at(tree, rev: str) -> list[str]:
    """The regular files of ``rev``, raw names (plan flags-plan 3.3):
    every path ``ls-tree`` carries with the mode of a regular blob, a
    symbolic link's ``120000`` and git's other modes left out. ``[]`` for
    ``rev == ""``. Raises :class:`~vsdd.state.gitrun.GitError` for an
    unknown commit, a missing repository, a git that cannot run."""
    if not rev:
        return []
    return [
        os.fsdecode(name)
        for mode, _object_id, name in _ls_tree(tree, rev)
        if mode in _REGULAR_MODES
    ]


def entries_at(tree, rev: str) -> dict[str, bytes]:
    """Every entry of ``rev``, one ``ls-tree -r -z`` pass: the path mapped
    to the mode of its entry — a regular file's ``100644`` or ``100755``,
    a symbolic link's ``120000``, a gitlink's ``160000`` (the recursion
    stops at a gitlink, whose mode names it). The one home of the
    ``ls-tree`` parse (finding co-final-product-73-C2-1): the non-blob
    skip of :func:`vsdd.flags.story_checks.marked_lines` and the change of
    kind in :func:`added_lines` read it. ``{}`` for ``rev == ""``. Raises
    :class:`~vsdd.state.gitrun.GitError` for an unknown commit, a missing
    repository, a git that cannot run."""
    if not rev:
        return {}
    return {os.fsdecode(name): mode for mode, _object_id, name in _ls_tree(Path(tree), rev)}


def _ls_tree(tree: Path, rev: str) -> list[tuple[bytes, bytes, bytes]]:
    """One ``ls-tree -r -z`` pass (the plan's fact 1): every row's
    ``(mode, object id, path)``, the path raw bytes. Raises
    :class:`GitError`."""
    from ..state.gitrun import git_bytes

    raw = git_bytes(tree, "ls-tree", "-r", "-z", str(rev))
    out: list[tuple[bytes, bytes, bytes]] = []
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        meta, _, name = entry.partition(b"\t")
        if not name or not meta:
            continue
        parts = meta.split(b" ")
        if len(parts) != 3:
            continue
        out.append((parts[0], parts[2], name))
    return out


#: The modes of a regular file (the plan's fact 1): a symbolic link's
#: ``120000`` and git's stranger modes are not read.
_REGULAR_MODES = (b"100644", b"100755")

#: The entry modes whose object is text, the one table beside
#: :data:`_REGULAR_MODES` (finding co-final-product-73-C2-1): the
#: regular file's two and the symbolic link's ``120000``, whose one line
#: is read and carried like a file's. A gitlink (``160000``) is not among
#: them: its object is a commit, and ``git cat-file blob`` faults on it.
TEXT_MODES = _REGULAR_MODES + (b"120000",)


def _blobs_at(tree: Path, rev: str) -> dict[str, str]:
    """The regular files of ``rev`` mapped to their blob ids, one
    ``ls-tree`` (plan flags-plan 3.3, fact 1). Raises :class:`GitError`."""
    return {
        os.fsdecode(name): object_id.decode("ascii")
        for mode, object_id, name in _ls_tree(tree, rev)
        if mode in _REGULAR_MODES
    }


def _result(matches, stopped, unreadable, failed: str) -> Scan:
    """The one builder of a :class:`Scan` (plan 3.5): a failed scan reports
    its reason and nothing else — no match, stopped or unreadable file of
    the whole call, whatever an earlier round already answered."""
    if failed:
        return Scan((), (), (), failed)
    return Scan(tuple(matches), tuple(stopped), tuple(unreadable), "")


def _shape_problem(path: str, payload: object, pattern_count: int) -> str | None:
    """Why the answer for ``path`` is not one the path table takes, or
    ``None`` when it is: one JSON line naming the file, carrying either a
    truthy ``unreadable`` or a match list whose every row is six items --
    the pattern index within ``pattern_count`` (``0 <= pattern``), the
    start and end character offsets with ``0 <= start <= end``, the line
    and end-line numbers with ``1 <= line <= end line`` all plain ints (a
    bool is refused), and a groups mapping of str to str. The whole row
    check runs here, so :func:`_recorded` cannot raise on what survives
    it."""
    if not isinstance(payload, dict) or payload.get("path") != path:
        return f"the scanner answered out of turn for {path}"
    if payload.get("unreadable"):
        return None
    rows = payload.get("matches")
    if not isinstance(rows, list):
        return f"the scanner answered out of shape for {path}"
    for row in rows:
        if not isinstance(row, list) or len(row) != 6:
            return f"the scanner answered out of shape for {path}"
        pattern, start, end, line, end_line, groups = row
        for number in (pattern, start, end, line, end_line):
            if isinstance(number, bool) or not isinstance(number, int):
                return f"the scanner answered out of shape for {path}"
        if not 1 <= line <= end_line:
            return f"the scanner answered out of shape for {path}"
        if not isinstance(groups, dict) or not all(
            isinstance(name, str) and isinstance(text, str)
            for name, text in groups.items()
        ):
            return f"the scanner answered out of shape for {path}"
        if not 0 <= pattern < pattern_count:
            return f"the scanner answered out of shape for {path}"
        if not 0 <= start <= end:
            return f"the scanner answered out of shape for {path}"
    return None


def _start(tree: Path, files: list[str], patterns: list[str], limit: float,
           blobs: dict[str, str] | None = None):
    """The child of one round: its command, the spec on its standard input,
    unbuffered answers on its own. ``None`` when it cannot start. A
    non-empty ``blobs`` map turns the worker to the commit's blobs (plan
    flags-plan 3.3)."""
    try:
        proc = subprocess.Popen(  # noqa: S603 - the scanner's own worker, by design
            list(_BASE_CMD) + [str(tree)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        return None
    spec = json.dumps({"patterns": patterns, "files": files, "limit": limit,
                       "blobs": blobs or {}})
    try:
        proc.stdin.write(spec.encode("utf-8") + b"\n")
        proc.stdin.flush()
        proc.stdin.close()
    except OSError:
        _kill(proc)
        return None
    return proc


def _ready(proc, seconds: float) -> tuple[bool, str]:
    """``(True, "")`` once the child compiled the patterns and answered
    ready; ``(False, reason)`` when it refused them, answered anything else,
    ended, or is not ready in ``seconds``."""
    kind, payload = _answer(proc, time.monotonic() + seconds)
    if kind == "timeout":
        return False, f"the scanner is not ready in {seconds:g} s"
    if kind == "eof":
        return False, "the scanner ended before it was ready"
    if not isinstance(payload, dict) or payload.get("ready") is not True:
        detail = payload.get("error") if isinstance(payload, dict) else repr(payload)
        return False, f"the scanner did not start scanning: {detail}"
    return True, ""


def _answer(proc, deadline: float) -> tuple[str, object]:
    """One line from the child before ``deadline``: ``("line", parsed)``,
    ``("timeout", None)`` or ``("eof", None)``. Bytes read past the first
    line are kept for the next answer: a fast child may have answered the
    next file already."""
    buffer = getattr(proc, "_scan_buffer", b"")
    selector = selectors.DefaultSelector()
    selector.register(proc.stdout, selectors.EVENT_READ)
    try:
        while True:
            if b"\n" in buffer:
                line, rest = buffer.split(b"\n", 1)
                proc._scan_buffer = rest  # noqa: SLF001 - the same call's bookkeeping
                try:
                    return "line", json.loads(line.decode("utf-8", "replace"))
                except (ValueError, RecursionError):
                    # a line no JSON reader can hold is one malformed
                    # answer, never an exception out of scan
                    return "line", None
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return "timeout", None
            events = selector.select(remaining)
            if not events:
                return "timeout", None
            chunk = proc.stdout.read1(65536)
            if not chunk:
                return "eof", None
            buffer += chunk
    finally:
        selector.close()


def _recorded(tree: Path, path: str, line: dict, added_map: dict) -> list[Match]:
    """The match objects of one file's answer, each carrying whether it
    spans a character of an added line. The answer's rows are already
    shaped (:func:`_shape_problem`), so nothing here raises."""
    lines_of = added_map.get(path)
    out: list[Match] = []
    for pattern_index, start, end, lineno, end_line, groups in line.get("matches", ()):
        # the parent's work per match is O(min(span, |set|)): the walk of
        # range(lineno, end_line + 1) alone hangs on a stand-in row whose end
        # line is huge (WR-flags-core-1c), the walk of the set alone costs
        # one step per added line for every match (WR-flags-core-r3-C1-2)
        if lines_of and end_line - lineno + 1 <= len(lines_of):
            spans_added = any(
                number in lines_of for number in range(lineno, end_line + 1)
            )
        else:
            spans_added = bool(lines_of) and any(
                lineno <= number <= end_line for number in lines_of
            )
        out.append(
            Match(
                path=path,
                pattern=pattern_index,
                start=start,
                end=end,
                line=lineno,
                groups=dict(groups),
                added=spans_added,
            )
        )
    return out


def _kill(proc: subprocess.Popen) -> None:
    """End the child, whatever it is doing; reaped, never left."""
    if proc.poll() is None:
        proc.kill()
    proc.wait()


# ---------------------------------------------------------------- added lines


_HUNK_RE = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")

#: The pathspec of the per-file patch is read literally, with the other
#: three global pathspec settings forced off: the four settings' one home
#: is :data:`vsdd.state.gitrun.LITERAL_PATHSPECS`, read by this module and
#: by :mod:`vsdd.state.commits` as one object and carried by the call's
#: ``env=`` — no setting of the call is written into the process
#: environment, where another thread of the same process would see it
#: (finding ORCH-882). A file name may hold ``[ ] * ?`` and git reads those
#: as patterns, so ``-- '[ab].py'`` names ``a.py`` too and the file's patch
#: carries its neighbour's hunks. The setting is not spelled
#: ``:(literal)`` on the path: under an inherited ``GIT_LITERAL_PATHSPECS=1``
#: that prefix is read as a plain name and matches nothing (finding
#: fix-red-by-removal-C2-4).


def added_lines(tree, base: str, head: str, files=None) -> dict[str, frozenset[int]]:
    """Per file of ``head``, the lines it adds to ``base``, from 1: names
    and statuses from one ``--name-status`` pass — a change of kind among
    them (findings ORCH-937, ORCH-938): an entry of status ``T`` whose
    head entry is a regular file gives every line of its head blob as
    added, read from the blob and never from the entry's patch (a ``T``
    entry's patch holds two diffs and the patch reader would count the
    second diff's header), and a ``T`` entry whose head entry is a link
    or a gitlink gives none — each file's hunks from its
    own patch (plan D11). ``files`` limits the answer to those paths. The
    per-file call reads its paths literally, takes no textconv and pins the
    submodule form to ``short`` (findings fix-red-by-removal-C2-4,
    ORCH-881). Raises
    :class:`~vsdd.state.gitrun.GitError` for a git failure or output outside
    the grammar, and nothing else."""
    from ..state.gitrun import LITERAL_PATHSPECS, git_bytes

    tree = Path(tree)
    wanted = None if files is None else {Path(f).as_posix() for f in files}
    raw = git_bytes(tree, "diff", "--name-status", "-z", "-M", "--diff-filter=AMRT",
                    str(base), str(head))
    records = raw.split(b"\0")
    answer: dict[str, frozenset[int]] = {}
    kinds: dict[str, bytes] | None = None
    index = 0
    while index < len(records):
        status = records[index]
        if not status:
            index += 1
            continue
        code = status[:1].decode("ascii", "replace")
        index += 1
        name: bytes = records[index]
        index += 1
        if code in ("R", "C"):
            old = name
            new = records[index]
            index += 1
        else:
            old, new = b"", name
        path = os.fsdecode(new)
        if wanted is not None and path not in wanted:
            continue
        if code == "T":
            if kinds is None:
                kinds = entries_at(tree, head)
            if kinds.get(path, b"") not in _REGULAR_MODES:
                continue  # a head that is a link or a gitlink carries no text
            answer[path] = _blob_as_added(
                git_bytes(tree, "cat-file", "blob", f"{head}:{path}")
            )
            continue
        if code in ("R", "C"):
            args = [str(base), str(head), "--no-color", "--no-ext-diff", "-M", "--text",
                    "--no-textconv", "-U0", "--inter-hunk-context=0", "--", path,
                    os.fsdecode(old)]
        else:
            args = [str(base), str(head), "--submodule=short", "--no-color", "--no-ext-diff",
                    "-M", "--text", "--no-textconv", "-U0", "--inter-hunk-context=0", "--", path]
        # the settings ride the call's own environment; nothing here writes
        # the process's (finding ORCH-882)
        patch = git_bytes(tree, "diff", *args, env=LITERAL_PATHSPECS)
        answer[path] = _added_of_patch(patch)
    return answer


def _blob_as_added(raw: bytes) -> frozenset[int]:
    """Every line of one blob as added: the split on the newline a patch's
    bytes take, so a final line with no newline of its own is one."""
    lines = raw.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    return frozenset(range(1, len(lines) + 1))


def _added_of_patch(patch: bytes) -> frozenset[int]:
    """The added line numbers of one unified patch: the ``+`` lines of each
    hunk's body, counted from the hunk's new start (finding
    fix-red-by-removal-C2-4 — never the whole new range of the ``@@`` line,
    which a ``GIT_DIFF_OPTS`` in the environment stretches with context
    lines). An empty line inside a hunk is a blank context line, printed
    without its leading space under ``diff.suppressBlankEmpty=true``, and
    counts as one (co-final-product-46-C1-1). A hunk whose body the patch
    does not carry — a header with no line after it — counts the range its
    ``@@`` declares. The hunk ends where its declared old and new lines are
    read, so a second file's diff folded into the same patch — a moved
    gitlink's under a person's ``diff.submodule=diff`` — lends it no header
    line (finding ORCH-881). An ``@@`` line outside the grammar is a
    fault."""
    from ..state.gitrun import GitError

    added: set[int] = set()
    hunk: set[int] = set()  # the '+' lines of the hunk being read
    start = declare = 0  # the hunk's declared new range
    old_left = new_left = 0  # the hunk's declared lines not yet read
    new_line = 0  # the line number the next new-side line takes
    body = False  # the hunk carried at least one line of the patch
    in_hunk = False

    def close() -> None:
        if body:
            added.update(hunk)
        else:
            added.update(range(start, start + declare))

    lines = patch.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()  # the newline terminator, no line of the patch
    for line in lines:
        if line.startswith(b"@@"):
            if in_hunk:
                close()
            match = _HUNK_RE.match(line)
            if match is None:
                raise GitError(
                    f"hunk line outside the grammar: {line!r}", 0, line.decode("latin-1")
                )
            in_hunk = True
            hunk = set()
            old_left = int(match.group(2)) if match.group(2) is not None else 1
            start = int(match.group(3))
            declare = int(match.group(4)) if match.group(4) is not None else 1
            new_line = start
            new_left = declare
            body = False
            continue
        if not in_hunk:
            continue  # the preamble: the diff, index, --- and +++ lines
        # The next file's diff, once the hunk's declared lines are all read,
        # ends the hunk: a second diff folded into one patch lends the first
        # no header line (finding ORCH-881). A line that begins so while the
        # hunk still owes lines is no line of the hunk and does not end it,
        # and git prints no such line.
        if old_left <= 0 and new_left <= 0 and line.startswith(b"diff --git "):
            close()
            in_hunk = False
            continue
        if line.startswith(b"+"):
            hunk.add(new_line)
            new_line += 1
            new_left -= 1
            body = True
        elif line.startswith(b"-"):
            old_left -= 1
            body = True
        elif line.startswith(b"\\"):
            pass  # "\ No newline at end of file": an annotation, no line
        elif line.startswith(b" "):
            new_line += 1
            old_left -= 1
            new_left -= 1
            body = True
        elif line == b"":
            # a blank context line, printed without its space under
            # diff.suppressBlankEmpty=true (co-final-product-46-C1-1)
            new_line += 1
            old_left -= 1
            new_left -= 1
            body = True
    if in_hunk:
        close()
    return frozenset(added)


# --------------------------------------------------------------------- worker


def _worker() -> None:
    """The child's main: the spec's first line, ``{"ready": ...}``, then one
    answer a file in order. ``signal.alarm`` per file ends an orphan. With a
    non-empty ``blobs`` map the bytes come from one ``git cat-file
    --batch`` child by blob id, never the work tree (plan flags-plan 3.3)."""
    tree = Path(sys.argv[2])  # <scanner.py> --worker <tree>
    spec = json.loads(sys.stdin.buffer.readline().decode("utf-8"))
    limit = float(spec.get("limit", FILE_SECONDS))
    blobs: dict[str, str] = spec.get("blobs") or {}
    backstop = max(1, int(math.ceil(limit))) + 2
    compiled = []
    for index, text in enumerate(spec["patterns"]):
        try:
            compiled.append(re.compile(text))
        except (re.error, RecursionError, OverflowError) as exc:
            _say({"ready": False, "error": f"pattern {index}: {exc}"})
            return
    _say({"ready": True})
    reader = _blob_reader(tree, blobs) if blobs else None
    for path in spec["files"]:
        signal.alarm(backstop)
        data: bytes | None
        if blobs:
            if reader is None:
                _say({"path": path, "unreadable": True})
                continue
            data = reader.blob_bytes(blobs.get(path, ""))
            if data is None:
                _say({"path": path, "unreadable": True})
                continue
        else:
            try:
                data = (tree / path).read_bytes()
            except (OSError, ValueError):
                # ValueError: a name the filesystem refuses outright, a NUL
                # among them — one file's answer is unreadable, the worker
                # goes on
                _say({"path": path, "unreadable": True})
                continue
        text = data.decode("utf-8", "surrogateescape")
        _say({"path": path, "matches": _file_matches(text, compiled)})
    signal.alarm(0)
    if reader is not None:
        reader.close()


def _blob_reader(tree: Path, blobs: dict[str, str]):
    """The worker's one ``cat-file --batch`` reader, or ``None`` when git
    cannot serve it: every file then answers unreadable (5.1's last row),
    never a quiet pass."""
    try:
        return _BlobReader(tree)
    except Exception:  # noqa: BLE001 - one reader, never a worker crash
        return None


class _BlobReader:
    """One ``git cat-file --batch`` child, the ids read in order (the
    plan's fact 2). :func:`blob_bytes` answers the blob's bytes, ``None``
    for an id git calls missing or an answer outside the grammar."""

    def __init__(self, tree: Path):
        # The worker runs with -I, so the package comes in by path, not
        # by name (sys.argv[2]'s tree is the project; this file's
        # grandparents are py/).
        py_root = str(Path(__file__).resolve().parents[2])
        if py_root not in sys.path:
            sys.path.insert(0, py_root)
        from vsdd.state.gitrun import cat_file_batch

        self._proc = cat_file_batch(tree)

    def blob_bytes(self, object_id: str) -> bytes | None:
        """The bytes of one blob id, ``None`` when git lacks it."""
        if not object_id or self._proc is None:
            return None
        stdin, stdout = self._proc.stdin, self._proc.stdout
        try:
            stdin.write(object_id.encode("ascii", "replace") + b"\n")
            stdin.flush()
            header = stdout.readline()
            if not header:
                return None
            fields = header.strip().split()
            if not fields or fields[-1] == b"missing":
                return None
            size = int(fields[-1])
            data = stdout.read(size)
            tail = stdout.read(1)  # the LF that ends the blob
            if len(data) != size or tail != b"\n":
                return None
            return data
        except (OSError, ValueError):
            return None

    def close(self) -> None:
        """End the git child, reaped."""
        proc = self._proc
        try:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.close()
        except OSError:
            pass
        _kill(proc)


def _file_matches(text: str, compiled: list[re.Pattern]) -> list[list]:
    """Every match of every pattern over one file's text, by ``start`` then
    pattern; no zero-length match (plan D9)."""
    newlines = [index for index, char in enumerate(text) if char == "\n"]

    def line_of(offset: int) -> int:
        return bisect_count(newlines, offset) + 1

    found = []
    for index, pattern in enumerate(compiled):
        for match in pattern.finditer(text):
            start, end = match.span()
            if end <= start:
                continue  # a match is at least one character long
            groups = {name: match.group(name) or "" for name in pattern.groupindex}
            found.append((start, index, start, end, line_of(start), line_of(end - 1), groups))
    found.sort(key=lambda item: (item[0], item[1]))
    return [[item[1], item[2], item[3], item[4], item[5], item[6]] for item in found]


def bisect_count(newlines: list[int], offset: int) -> int:
    """How many newline offsets lie before ``offset``: the line number of
    ``offset``, from 1, minus one."""
    low, high = 0, len(newlines)
    while low < high:
        mid = (low + high) // 2
        if newlines[mid] < offset:
            low = mid + 1
        else:
            high = mid
    return low


def _say(payload: dict) -> None:
    """One JSON line to the parent, flushed: the parent's deadline is
    running."""
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()


if __name__ == "__main__":
    _worker()
