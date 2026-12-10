"""The evidence store and the per-gate lookup (records/evidence.md,
topics/evidence-lookup.md; plan records.md section 3).

``local/evidence/<subject>/<gate>.<sha12>.json``, written once per gate and
commit by rename — under ``flush.lock`` for the ``seq`` that orders
same-second records — with the raw output (``.log``, cut to the last 256 KB),
the JUnit report or the diff patch beside it. The lookup is per gate:
``red`` the latest passing or re-freeze record on a commit of the story branch
since its base; ``green`` and ``demo`` the passing record for the head or one
with the head's patch id; ``review`` what ``vsdd.state.verdicts.covering``
answers: the verdict computed from the stored passes when it covers the head,
else the closure's stored verdict when that covers it. Gate modules register
their measuring functions here at import (the survey imports no gate package).
"""

from __future__ import annotations

import hashlib
import importlib
import re
import shutil
from pathlib import Path

from .store import (
    StoreCorrupt,
    StoreRefused,
    locked,
    now as now_stamp,
    read_record,
    root_of,
    safe_segment,
    write_record,
    write_via_tmp,
)

__all__ = ["evidence"]  # the facade lists only state-api names

EVIDENCE_CAP = 8_000
LOG_CUT = 256 * 1024
EVIDENCE_LOCK_WAIT = 2.0
_LOOKUPS = ("red", "green", "demo", "review")
#: How far the ``red`` patch-id walk goes (decision D5, plan widen wave-2
#: verdicts-rest.md): the lookup walks at most this many commits of
#: ``git rev-list --first-parent <base>..<head>`` looking for a record whose
#: patch id matches the branch's diff at one of them.
RED_WALK = 30
#: The public gate list (wave 2 ORDER section 3, item 4): the gate names
#: ``evidence_write`` admits, in the design's order. A gate whose lookup module
#: is not built yet stores evidence and answers no lookup — ``_LOOKUPS`` holds
#: the built lookups, and ``evidence`` refuses the others with
#: ``gate_lookup_not_built``.
GATES: tuple[str, ...] = (
    "red",
    "green",
    "demo",
    "spec",
    "plan",
    "wave",
    "release",
    "ingest",
    "contracts",
    "integration",
    "sweep",
    "review",
    "route",
)
_REGISTERED: dict[str, object] = {}


def evidence_dir(project, subject: str) -> Path:
    """``local/evidence/<subject>`` — ``_base`` holds the base reports beside
    the records and is a subject like any other."""
    return root_of(project) / ".factory" / "local" / "evidence" / safe_segment(subject)


def evidence_drop(project, subject: str) -> None:
    """Remove the subject's evidence directory; the unit closed."""
    directory = evidence_dir(project, subject)
    if directory.is_dir():
        shutil.rmtree(directory)


def evidence_records(project, subject: str, gate: str | None = None) -> list[dict]:
    directory = evidence_dir(project, subject)
    if not directory.is_dir():
        return []
    found: list[tuple[str, dict]] = []
    for path in sorted(directory.glob("*.json" if gate is None else f"{safe_segment(gate)}.*.json")):
        record = read_record(path, "evidence-record")
        if record is None:
            continue
        found.append((path.name, record))
    found.sort(
        key=lambda pair: (pair[1].get("seq", 0), pair[1].get("at", ""), pair[0]),
    )
    return [record for _, record in found]


#: The former private name of :func:`evidence_records` (WR-team-handoff-13:
#: the reader the hand-off and the unit's outcome read is public).
_evidence_records = evidence_records


def evidence_write(project, record: dict, *, log: str | None = None, report=None) -> dict:
    """Stamp ``schema``, ``at`` and ``seq``, validate, and write the record —
    replacing that gate and commit's record — with the last 256 KB of the
    text ``log`` as ``.log`` and a copy of the file ``report`` as ``.xml``. A
    passing ``red`` record needs ``frozen``, ``tests`` and ``criteria``, and
    a ``refreeze`` record must list every file the latest earlier ``red``
    record froze (``refreeze_incomplete``). Raises ``StoreBusy`` when
    ``flush.lock`` is not had within ``EVIDENCE_LOCK_WAIT`` seconds: the
    sequence number is taken under that lock, so two records of one
    whole-second ``at`` stamp order by the write's order, not the file name
    (finding S3B-records-1)."""
    record = dict(record)
    record.setdefault("schema", 1)
    record["at"] = record.get("at") or now_stamp()
    gate = record.get("gate", "")
    subject = record.get("subject", "")
    sha = str(record.get("sha", ""))
    if gate not in GATES:
        raise StoreRefused("schema_invalid", f"{gate!r} is not a gate with evidence")
    if not gate or len(sha) < 12:
        raise StoreRefused("schema_invalid", "an evidence record needs a gate and a sha")
    if gate == "red" and record.get("passed"):
        for key in ("frozen", "tests", "criteria"):
            if key not in record:
                raise StoreRefused(
                    "refreeze_incomplete",
                    f"a passing red record carries {key}; the frozen set is complete or nothing",
                )
        frozen_files = {entry.get("file") for entry in record["frozen"]}
        if any(not item for item in frozen_files):
            raise StoreRefused("refreeze_incomplete", "a frozen entry names its file")
        if len(frozen_files) != len(record["frozen"]):
            raise StoreRefused("refreeze_incomplete", "a frozen file is listed twice")
    if gate == "red" and record.get("refreeze"):
        frozen_files = {entry.get("file") for entry in record.get("frozen", [])}
        for earlier in reversed(evidence_records(project, subject, "red")):
            if not (earlier.get("passed") or earlier.get("refreeze")):
                continue  # a failing red froze nothing to re-freeze
            for entry in earlier.get("frozen", []):
                if entry.get("file") not in frozen_files:
                    raise StoreRefused(
                        "refreeze_incomplete",
                        f"the re-freeze does not list {entry.get('file')!r}, "
                        "which the earlier red record froze",
                    )
            break  # the latest earlier red that passed or re-froze holds
    directory = evidence_dir(project, subject)
    directory.mkdir(parents=True, exist_ok=True)
    stem = f"{safe_segment(gate)}.{sha[:12]}"
    # The order is total and independent of the clock's whole-second stamp
    # (S3B-records-1): the sequence number is one more than the highest in
    # the subject's directory, taken under the store's lock together with the
    # write it numbers. ``at`` stays for people.
    with locked(project, "flush.lock", wait=EVIDENCE_LOCK_WAIT):
        record["seq"] = _next_seq(directory)
        # Written once, by rename, like the step records: a measuring command
        # never waits on a flush of its own making (decision D1). The side
        # files go through the temporary directory too, so a reader never sees
        # a truncated one.
        write_record(
            directory / f"{stem}.json", record, cap=EVIDENCE_CAP, schema="evidence-record"
        )
    if log is not None:
        text = str(log)
        if len(text) > LOG_CUT:
            text = text[-LOG_CUT:]
        write_via_tmp(directory / f"{stem}.log", text.encode("utf-8"))
    if report is not None:
        source = Path(report)
        if source.is_file():
            write_via_tmp(directory / f"{stem}.xml", source.read_bytes())
    return record


def _next_seq(directory: Path) -> int:
    """One more than the highest sequence number in the directory, so every
    rewrite and every new record orders after what is there. A file that
    does not parse counts as nothing: its replacement is being written."""
    highest = 0
    for path in directory.glob("*.json"):
        try:
            record = read_record(path)
        except StoreCorrupt:
            continue
        value = record.get("seq", 0) if record else 0
        if isinstance(value, int) and value > highest:
            highest = value
    return highest + 1


def evidence_read(project, subject: str, gate: str, sha: str) -> dict | None:
    """That commit's record, for the ``step-results`` rule."""
    if len(str(sha)) < 12:
        return None
    path = evidence_dir(project, subject) / f"{safe_segment(gate)}.{str(sha)[:12]}.json"
    return read_record(path, "evidence-record")


#: The id's configuration pins (ORCH-1868): ``git diff``'s bytes would
#: otherwise move with the person's own configuration and the caller's
#: environment. ``core.quotePath`` quotes the non-ASCII names of a ``diff
#: --git`` line, ``diff.suppressBlankEmpty`` takes the space behind ``---``
#: and ``+++`` of an emptied line, ``diff.submodule`` words a submodule's
#: section, ``diff.orderFile`` orders the sections: each is pinned, so two
#: trees over one base read the same words on every machine.
_PATCH_CONFIG = (
    "-c", "core.quotePath=true",
    "-c", "diff.suppressBlankEmpty=false",
    "-c", "diff.submodule=short",
    "-c", "diff.orderFile=/dev/null",
)
#: The id's fixed words: no rename detection, the index line's blob ids
#: whole, a fixed context and hunk splitting, the default algorithm and
#: indentation heuristic, fixed prefixes — ``--ignore-submodules=none``, so
#: the repository's ``diff.ignoreSubmodules`` and a committed ``.gitmodules``
#: ``ignore`` fold no submodule's commit away — and ``--no-textconv``, so no
#: diff driver or attribute of the tree stands between git's bytes and the
#: patch (the readers' rule of ``gates/diffpatch.py::read_patch``).
_DIFF_WORDS = (
    "diff", "--no-color", "--no-ext-diff", "--no-renames", "--full-index",
    "--unified=3", "--diff-algorithm=myers", "--indent-heuristic",
    "--inter-hunk-context=0", "--src-prefix=a/", "--dst-prefix=b/",
    "--ignore-submodules=none", "--no-textconv",
)
_PATCH_ID_BASE_ARGV = _PATCH_CONFIG + _DIFF_WORDS
_PATCH_ID_TEXT_ARGV = _PATCH_ID_BASE_ARGV + ("--text",)


def patch_id(tree, base: str, head: str) -> str:
    """The id of the bytes git would apply going ``base`` to ``head``: the
    configuration-proof diff read through
    :func:`gates.diffpatch.read_patch` in fixed words that no
    configuration and no attribute moves, hashed with its whitespace kept
    by :func:`patch_id_of` (ORCH-1868 — git's ``patch-id`` alone is blind
    to a change of whitespace and to what a textconv view hides, so a
    verdict, the green and demo evidence and a merge approval covered a
    later commit they never saw). The diff is of a tree, so each text
    hunk's header carries besides the place's count of the base's file
    (:func:`_tree_patch_id`): a change moved to another place between the
    same neighbours takes its own id. Empty when there is no diff."""
    from ..gates.diffpatch import read_patch
    from .gitrun import GitError

    try:
        diff = read_patch(
            tree,
            _PATCH_ID_BASE_ARGV + (base, head),
            _PATCH_ID_TEXT_ARGV + (base, head),
        )
    except GitError as exc:
        # The store's one rule (store.git): git trouble at the home's door
        # is a refusal, the shape the lookups and the delivery wrap.
        raise StoreRefused("git_failed", str(exc)) from exc
    if not diff.strip():
        return ""
    return _tree_patch_id(diff, tree)


def patch_id_of(patch: bytes) -> str:
    """The id of one diff's bytes — the home's own primitive. The rebase
    check's second seat is :func:`delivery.pr._home_id_of`, which reads
    :func:`patch_id` of each commit against its parent (ORCH-2162);
    :func:`delivery.pr.subprocess_patch_id` asks this function of the
    bytes it is handed (ORCH-1868) and stands for its landed tests, with
    no product caller. The product's own hash
    (co-final-product-369-C1-1): a SHA-256 of the bytes after a cut of what
    a clean rebase alone moves — the preamble before the first ``diff
    --git `` line (``git show``'s one-line report among it), the hunk
    headers' line numbers and tails, the ``index`` line of a text section —
    with every other byte kept: whitespace, CR, NUL, the ``\\ No newline``
    marker, and a binary section's whole ``index <old>..<new>`` line, where
    two of its contents differ at (its body is git's one ``Binary files
    ... differ`` line). ``git patch-id`` is not asked: its ``--stable``
    ignores every change of whitespace, and its ``--verbatim`` is missing
    at the product's floor of git (2.34, ``preflight.GIT_FLOOR``; CI's
    ubuntu:22.04 carries 2.34.1) — on such a git the former child answered
    an empty id for every diff. Empty when there is no diff and no
    section."""
    if not patch.strip():
        return ""
    body = bytearray()
    pending: bytes | None = None  # a section's index line, kept for a binary one
    raw = patch.split(b"\n")
    last = len(raw) - 1  # raw[last] is b'' when the patch ends with its newline
    for position, line in enumerate(raw):
        end = b"\n" if position < last else b""
        if position == last and not line:
            continue  # the final terminator stands by the last line's own end
        if line.startswith(b"diff --git "):
            body += line + end
            continue
        if not body:
            continue  # the preamble before the first section
        if pending is not None:
            if line.startswith(b"Binary files "):
                body += pending + b"\n"  # the binary section keeps its blob ids
            pending = None
        if line.startswith(b"Binary files "):
            body += line + end
        elif line.startswith(b"index "):
            pending = line
        elif line.startswith(b"@@"):
            body += b"@@" + end  # the hunk header's numbers a rebase moves
        else:
            body += line + end
    if not body:
        return ""
    return hashlib.sha256(bytes(body)).hexdigest()


def _place_counts(patch: bytes, tree) -> dict[int, int]:
    """The place's count of each text hunk header, keyed by the header's
    line position in ``patch.split(b"\\n")`` (co-final-product-369-C2-3,
    ruling (T1)): how many places of the base's file stand before the
    hunk's own and hold lines equal to the hunk's old side, the lines
    exactly as the fixed words print them. The base's file is read by the
    blob id of the section's ``index`` line — the fixed words carry
    ``--full-index`` — through the runner's ``git cat-file --batch``
    child, one per call, asked only where a hunk of the section needs the
    file; an all-zero id (a section whose old side is empty, a new file)
    and a section with no hunk and no text — a submodule's, a binary
    one — read nothing. The count answers only where it has measured
    (co-final-product-369-r2-C1-1): a blob no gitlink's section names and
    git answers ``missing`` for, a header of no ``<oid> <type> <size>``
    or ``<oid> missing`` shape, a body shorter than its header's size
    and a child that exits non-zero each refuse — the count is read from
    a gitlink's absent commit alone, which the section's own lines name
    (an ``index`` line with the 160000 mode, ``new file mode``,
    ``deleted file mode``, ``old mode`` or ``new mode`` naming it), never
    a substring. A section whose ``index`` line is no full pair leaves
    its hunks uncounted. A count of nought is kept in the answer: the
    caller hashes such a header as :func:`patch_id_of` does. Git trouble
    rises as :class:`~.gitrun.GitError`; the home wraps it in its one
    refusal. The base file's lines are indexed once a blob (a line's
    bytes to its sorted places, co-final-product-369-r2-C1-2) and a
    hunk's block compared only at the places of its first line."""
    from bisect import bisect_left

    from .gitrun import GitError, cat_file_batch

    counts: dict[int, int] = {}
    oid: bytes | None = None
    gitlink = False  # the section's own lines name the 160000 mode
    lines_of: list[bytes] | None = None  # the section's base file, on the ask
    answered: dict[bytes, list[bytes] | None] = {}
    places_of: dict[bytes, dict[bytes, list[int]]] = {}
    batch = None
    try:
        batch = cat_file_batch(tree)
        stdin, stdout = batch.stdin, batch.stdout

        def blob_lines(of: bytes) -> list[bytes] | None:
            """The base file's lines by its blob id, ``None`` where git
            answers ``missing`` — the one answer a gitlink's absent commit
            may have. A header of no known form, a short body and a
            missing answer elsewhere are git trouble."""
            if of not in answered:
                stdin.write(of + b"\n")
                stdin.flush()
                header = stdout.readline()
                fields = header.strip().split() if header else []
                if len(fields) == 2 and fields[1] == b"missing":
                    answered[of] = None
                elif len(fields) == 3 and fields[2].isdigit():
                    size = int(fields[2])
                    data = stdout.read(size)
                    tail = stdout.read(1)  # the LF that ends the blob
                    if len(data) != size or tail != b"\n":
                        raise GitError(
                            "git cat-file --batch answered short", 128, "")
                    answered[of] = data.split(b"\n")
                else:
                    raise GitError(
                        "git cat-file --batch answered a header of no "
                        f"known form: {header!r}", 128, "")
            return answered[of]

        raw = patch.split(b"\n")
        for position, line in enumerate(raw):
            if line.startswith(b"diff --git "):
                oid = lines_of = None
                gitlink = False
            elif line.startswith(b"index "):
                oid = lines_of = None
                stamped = re.match(rb"index ([0-9a-f]{40}|[0-9a-f]{64})\.\.", line)
                if stamped is not None and set(stamped.group(1)) != {ord("0")}:
                    oid = stamped.group(1)
                if re.match(rb"index [0-9a-f]{40,64}\.\.[0-9a-f]{40,64} 160000", line):
                    gitlink = True
            elif line in (b"deleted file mode 160000", b"new file mode 160000",
                          b"old mode 160000", b"new mode 160000"):
                gitlink = True
            elif line.startswith(b"@@"):
                opened = re.match(rb"@@ -(\d+)", line)
                if opened is None:
                    continue
                if lines_of is None:
                    if oid is None:
                        continue  # no base blob id stands: the header stays bare
                    lines_of = blob_lines(oid)
                    if lines_of is None:
                        if gitlink:
                            continue  # a gitlink's commit may be absent
                        raise GitError(
                            "git cat-file --batch answered "
                            f"{oid.decode('ascii', 'replace')} missing", 128, "")
                block: list[bytes] = []
                walk = position + 1
                while walk < len(raw) and not raw[walk].startswith(
                        (b"@", b"diff --git ")):
                    if raw[walk][:1] in (b" ", b"-"):
                        block.append(raw[walk][1:])
                    walk += 1
                count = 0
                if block:
                    # the header's line number is 1-based; earlier places
                    # only, the hunk's own place stands out of the count
                    own = max(int(opened.group(1)) - 1, 0)
                    places = places_of.get(oid)
                    if places is None:
                        places = {}
                        for spot, text in enumerate(lines_of):
                            places.setdefault(text, []).append(spot)
                        places_of[oid] = places
                    starts = places.get(block[0], ())
                    below = starts[:bisect_left(starts, own)]
                    count = sum(1 for p in below
                                if lines_of[p:p + len(block)] == block)
                counts[position] = count
        stdin.close()
        if batch.wait() != 0:
            raise GitError(
                f"git cat-file --batch exited {batch.returncode}",
                batch.returncode, "")
    except (OSError, ValueError) as exc:
        raise GitError(f"git cat-file --batch failed: {exc}", 128, str(exc)) from exc
    finally:
        proc = batch
        if proc is not None:
            try:
                if proc.stdin and not proc.stdin.closed:
                    proc.stdin.close()
                if proc.stdout and not proc.stdout.closed:
                    proc.stdout.close()
                proc.wait()
            except OSError:
                pass
    return counts


def _tree_patch_id(patch: bytes, tree) -> str:
    """The id of a diff read between its trees: :func:`patch_id_of`'s cut of
    the bytes, where each text hunk's header carries the place's count
    (:func:`_place_counts`) instead of standing bare — a change moved to
    another place between the same neighbours above and below takes its
    own id. The count is one part of the id's price and the hashed bytes
    the other: a rebase onto a target that changed how many earlier
    places of the file hold lines equal to a hunk's whole old side, or
    any byte of the lines a hunk stands on (its old side and its context,
    whitespace among them), or put a line among them or took one away,
    moves the id, and at a head judged by this id the gate and the review
    are asked again; lines added above that make no such place and touch
    no such line keep the id. The pull-request delivery's own rebase is
    judged first by its second seat, which compares commit by commit in
    these very words, place count and all (delivery/pr.py::_rebase_kept,
    ORCH-2162); a later call judges the rebased head by this id.
    ONE RULE IN ONE HOME: the cut here is :func:`patch_id_of`'s own, and
    the two answers are of one shape wherever no old side repeats above
    the hunk — the second seat's pair check and every lookup read answers
    of this one home, so no seat compares one kind with the other. A hunk
    counted nought keeps the header exactly as :func:`patch_id_of` hashes
    it."""
    from .gitrun import GitError

    if not patch.strip():
        return ""
    try:
        counts = _place_counts(patch, tree)
    except GitError as exc:
        # the home's one rule, as at the diff's own door above: worded beside
        # :func:`patch_id`'s raise, whose line a break row anchors
        refused = StoreRefused("git_failed", str(exc))
        raise refused from exc
    body = bytearray()
    pending: bytes | None = None  # a section's index line, kept for a binary one
    raw = patch.split(b"\n")
    last = len(raw) - 1  # raw[last] is b'' when the patch ends with its newline
    for position, line in enumerate(raw):
        end = b"\n" if position < last else b""
        if position == last and not line:
            continue  # the final terminator stands by the last line's own end
        if line.startswith(b"diff --git "):
            body += line + end
            continue
        if not body:
            continue  # the preamble before the first section
        if pending is not None:
            if line.startswith(b"Binary files "):
                body += pending + b"\n"  # the binary section keeps its blob ids
            pending = None
        if line.startswith(b"Binary files "):
            body += line + end
        elif line.startswith(b"index "):
            pending = line
        elif line.startswith(b"@@"):
            counted = counts.get(position, 0)
            body += (b"@@ %d" % counted if counted else b"@@") + end
        else:
            body += line + end  # the tree form keeps the byte as the bytes rule does
    if not body:
        return ""
    digest = hashlib.sha256(bytes(body)).hexdigest()
    return digest


def _worktree_of(project, subject: str) -> Path | None:
    """The subject's worktree: ``.worktrees/<subject>``, or the named spike
    ``.worktrees/spike-<subject>``; ``None`` without one."""
    root = root_of(project)
    for name in (subject, f"spike-{subject}"):
        candidate = root / ".worktrees" / safe_segment(name)
        if candidate.is_dir():
            return candidate
    return None


def _head_of(project, subject: str) -> str | None:
    from .store import git

    tree = _worktree_of(project, subject)
    if tree is None or not tree.is_dir():
        return None
    try:
        return git(tree, "rev-parse", "HEAD")
    except StoreRefused:
        return None


def _base_of(project, subject: str) -> str | None:
    from .cycles import closures_list, cycles_open

    names = [record["id"] for record in cycles_open(project)]
    if "_standing" not in names:
        names.append("_standing")
    for cycle in names:
        for record in closures_list(project, cycle):
            if record.get("subject", "") != subject:
                continue
            base = (record.get("delivery") or {}).get("base", "")
            if base:
                return base
    return None


def _is_ancestor(tree: Path, older: str, younger: str) -> bool:
    from .store import git

    try:
        git(tree, "merge-base", "--is-ancestor", older, younger)
        return True
    except StoreRefused:
        return False


_HEX_COMMIT = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")


def _branch_patch_ids(tree, base: str, head: str) -> list[str]:
    """The patch ids of the story's diff at the first ``RED_WALK`` commits of
    ``git rev-list --first-parent <base>..<head>``, newest first (decision
    D5): the walk is bounded by commits, not by ids found. Git's lines are
    held to 40- or 64-character hex (5.4 (3)); git trouble and an unknowable
    id are not lookup faults: they leave the walk empty."""
    from .gitrun import GitError
    from .store import git

    try:
        out = git(tree, "rev-list", "--first-parent", f"{base}..{head}")
    except (GitError, StoreRefused):
        return []
    commits = [c for c in out.split() if _HEX_COMMIT.fullmatch(c)][:RED_WALK]
    ids: list[str] = []
    for commit in commits:
        try:
            mark = patch_id(tree, base, commit)
        except (GitError, StoreRefused):
            continue
        if mark:
            ids.append(mark)
    return ids


def _red_by_patch_id(tree, base: str, head: str, records: list[dict]) -> dict | None:
    """D5's second pass, after the record-by-commit loop: the latest passing
    or re-freeze record whose ``patch_id`` equals the story's diff at a commit
    of the branch — the same change committed again, as after a message-only
    amend or a clean rebase. No candidate record, no walk (5.1: the lookup
    costs nothing on a red miss with nothing to match). No hash condition
    stands beside it: a frozen file the rebase changed must reach
    ``gate red --refreeze``, which refuses without a record."""
    candidates = [
        record
        for record in reversed(records)
        if (record.get("passed") or record.get("refreeze")) and record.get("patch_id", "")
    ]
    if not candidates:
        return None
    ids = _branch_patch_ids(tree, base, head)
    for record in candidates:
        mark = record.get("patch_id", "")
        if mark and mark in ids:
            return record
    return None


def evidence(project, gate: str, subject: str) -> dict | None:
    """The per-gate lookup; ``None`` when nothing covers the head, or without
    a worktree or a base. Any other gate refuses ``gate_lookup_not_built``
    after the first lookup has imported the gate modules that are built."""
    if gate not in _LOOKUPS:
        _ensure_gates_loaded()
        raise StoreRefused("gate_lookup_not_built", f"no evidence lookup for gate {gate!r}")
    head = _head_of(project, subject)
    if head is None:
        return None
    base = _base_of(project, subject)
    if not base:
        return None
    tree = _worktree_of(project, subject)
    records = evidence_records(project, subject, gate)
    if gate == "red" and not records:
        # D33-11: a clone with no local red record reads the tracked copy
        # the hand-off wrote, under the rule a local record is read under.
        from . import handoff

        records = handoff.travelled(project, subject)
    if gate == "red":
        for record in reversed(records):
            if not (record.get("passed") or record.get("refreeze")):
                continue
            sha = record.get("sha", "")
            if not sha:
                continue
            if sha == head or _is_ancestor(tree, sha, head):
                if sha == base or _is_ancestor(tree, base, sha):
                    return record
        return _red_by_patch_id(tree, base, head, records)
    if gate in ("green", "demo"):
        current = patch_id(tree, base, head)
        for record in reversed(records):
            if not record.get("passed"):
                continue
            if record.get("sha", "") == head:
                return record
        for record in reversed(records):
            if not record.get("passed"):
                continue
            mark = record.get("patch_id", "")
            if mark and mark == current:
                return record
        return None
    return _review_lookup(project, subject)


def _review_lookup(project, subject: str) -> dict | None:
    """The ``review`` gate's lookup (PL4-2): the verdict the tool computes
    from the stored passes when it covers the head, else the converged
    closure verdict that does — ``vsdd.state.verdicts.covering``, which reads
    the closure itself, so there is no cycle."""
    from .verdicts import covering

    return covering(project, subject)


def register_gate(name: str, fn) -> None:
    """Register a gate's measuring function under its gate name; a
    ``gate_<name>.py`` module calls this at import."""
    _REGISTERED[name] = fn


def registered_gate(name: str):
    """The measuring function registered for ``name``, importing the gate
    modules once; ``None`` when no gate module built it."""
    if name not in _REGISTERED:
        _ensure_gates_loaded()
    return _REGISTERED.get(name)


_GATES_LOADED = False
_GATES_LOADING = False


def _ensure_gates_loaded() -> None:
    """Import each ``vsdd.gates.gate_*`` module once, so the gate modules'
    registrations land. Only a missing ``vsdd.gates`` is swallowed: a gate
    module that fails is loud, and the loaded mark is set after the imports
    succeed, so a failure never leaves later lookups silently empty."""
    global _GATES_LOADED, _GATES_LOADING
    if _GATES_LOADED or _GATES_LOADING:
        return
    _GATES_LOADING = True
    try:
        try:
            package = importlib.import_module("vsdd.gates")
        except ModuleNotFoundError as exc:
            if exc.name == "vsdd.gates":
                _GATES_LOADED = True  # no gates package shipped: nothing to load
                return
            raise
        base = Path(getattr(package, "__file__", "")).parent
        if base.is_dir():
            for path in sorted(base.glob("gate_*.py")):
                importlib.import_module(f"vsdd.gates.{path.stem}")
        _GATES_LOADED = True
    finally:
        _GATES_LOADING = False
