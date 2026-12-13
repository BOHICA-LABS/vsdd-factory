"""The survey's preconditions (tables/preconditions.toml; plan survey.md 3.1,
decision D2).

One function per predicate and ``check`` over them, in the order the plan
fixes, evaluated before anything is written — an unmet precondition stops the
survey with every row listed and only the caller marker consumed. The route's
"could run" test is the same ``check`` with ``hooks_alive=None``, which leaves
that row out.
"""

from __future__ import annotations

import re

from .store import root_of

__all__: list[str] = []  # the facade lists only state-api names


#: The named rows a frame may ask for (plan survey-plan.md 3.4):
#: ``fn(root, cycle, subject) -> (met, detail)``. A frame names its rows;
#: ``COMMON`` holds those of all. One home per row.
ROWS: dict[str, object] = {}

#: The rows every frame is checked against beyond its own.
COMMON: tuple[str, ...] = ()

#: Marks a ``check`` call that judges no verdict: the row ``shipped_script``
#: stays out (the route's "could run" form leaves it out as it leaves
#: ``hooks_alive`` out; plan widen/wave-4/origin-refusals.md 2). A caller
#: that passes a verdict — the marker's ``origin``, ``None`` included —
#: gets the row.
LEFT_OUT = object()

#: What the ``hooks_alive`` row says when unmet: the survey's no-marker
#: error carries it before the ``shipped_script`` row (RS P4), so the bound
#: test builds the same prefix from this constant.
HOOKS_ALIVE_UNMET = "no caller marker: the hooks are not active for this session"

#: The record's file under the state folder, as the store's own error text
#: names it — ``<path>: does not parse: ...`` with ``path`` inside the
#: state folder. The clause names the record relative to the state
#: folder, where the named checkout runs; the path is read against the
#: project's own state folder (ORCH-1004), resolved on both sides, never
#: by the first ``.factory/`` of the text.
_STATE_FOLDER = ".factory"

#: The typed line's beginning, its 600-character bound, the cut mark and
#: the error's floor (the rulings (L1) to (L5) of co-final-product-101-r3):
#: one helper builds the whole line at every seat and the line is never
#: longer than 600 characters, so no workflow script's plain cut at 600
#: ever cuts it. Where the clause alone fits, the error is cut — with the
#: mark — to what the clause leaves; where it does not, the error keeps
#: its first 60 characters and the clause is shortened by whole files,
#: the rest counted for the next run. The floor never raises the line
#: past 600: it is kept where the clause alone does not fit what the
#: beginning leaves, and never imposed where the whole clause fits
#: (co-final-product-101-r2-2-C1-2).
_LINE_BEGIN = "the baseline cannot be judged: "
_LINE_CUT = 600
_CUT_MARK = "…"
_ERROR_KEEP = 60

#: The room the clause of the no-step agreement world takes when it lists
#: the files that differ from the last flush: the error's floor is held
#: beside it, so the line stands inside the bound whatever the error.
_AGREEMENT_ROOM = _LINE_CUT - len(_LINE_BEGIN) - _ERROR_KEEP

#: Where a named step is run (ORCH-1005): the state folder is named
#: relatively, so every command the line names belongs at the project's
#: root, and the clause says so directly before each command.
_FROM_ROOT = "from the project's root: "

#: The several-files checkout's form, word for word (the ruling (L3): the
#: files of one checkout are named once, in the command, and no word of
#: the ruling (L6) is added to this form). The shortening reads its
#: length here, so the words and the arithmetic cannot drift apart
#: (co-final-product-101-r3-C1-2).
_CHECKOUT_FORM = (f"; restore from the state folder's history, {_FROM_ROOT}"
                  f"git -C .factory checkout -- ")

#: The standing closures ``baseline_of`` reads, in its own order: the first
#: whose baseline record cannot serve is the one a ``BaselineError`` is
#: about (the gate's summary faults name no file).
_STANDING_NAMES = ("import", "ingest")

#: The clause where the record's file cannot be named from the error: no
#: step is named (a step that does not work in a world is not named for
#: that world).
_NO_RECORD = ("; the record the error is about cannot be named from the "
              "error")

#: The clause where ONE record's own clause cannot fit inside the line —
#: the record's name too long for the ruling (L5)'s never-a-cut-name,
#: never-a-folder: no step is named, the line keeps the error's
#: beginning, which names the record, and no command stands after the
#: words (the ruling (S4) of co-final-product-101-r4;
#: co-final-product-101-r3-C1-1).
_UNNAMABLE = ("; no step is named: the record's name is too long for a "
              "command inside this line: repair the file the error names "
              "where it stands")

#: The clause where a record's path fails the belt of the ruling (S1)(b)
#: of co-final-product-101-r4: no command is written for the file, its
#: name is shown nowhere in the line, and the file is counted here.
_NO_COMMAND = ("; a file of the record has a name no command can carry: "
               "repair the record's file where it stands")

#: The belt's characters (the ruling (S1)(b) of co-final-product-101-r4):
#: a record's path is written into no command where it holds a character
#: outside letters, digits, dot, underscore, dash and slash, or where a
#: path part begins with a dash.
_BELT = re.compile(r"[A-Za-z0-9._/-]+")


def _belted(record: str) -> bool:
    """Whether a record's state-relative path can stand inside a command
    (the ruling (S1)(b) of co-final-product-101-r4): every character
    among letters, digits, dot, underscore, dash and slash, and no path
    part that begins with a dash. A path that fails is written into no
    command and shown nowhere in the line (the ruling (K1))."""
    return bool(_BELT.fullmatch(record)) and not any(
        part.startswith("-") for part in record.split("/"))


def baseline_line(root, exc: BaseException) -> str:
    """The whole typed line at every seat (co-final-product-101-C2-2; the
    rulings (L1) to (L5) of co-final-product-101-r3): the beginning, then
    the error cut — with the mark — to what the clause leaves, then the
    clause whole. The line is never longer than 600 characters, so no
    workflow script's plain cut ever cuts it. Where the clause alone does
    not fit what the beginning leaves, the error keeps its first 60
    characters and the clause is shortened by whole files — the checkout
    names the first that fit whole and the clause ends with the count of
    the rest, for the next run (the rulings (L4), (L5)): never a command
    cut inside a word, never a folder or a pattern after the two dashes,
    never a file named for two commands. The floor is kept where the
    clause alone does not fit; where the whole clause fits the error is
    cut under the floor too (co-final-product-101-r2-2-C1-2). Where ONE
    record's own clause cannot fit, no step is named: the error's
    beginning stands cut, with the mark, to the room the no-step words
    leave, and the words are '; no step is named: the record's name is too
    long for a command inside this line: …' — the record's path the error
    names standing in the line while it fits (the ruling (S4) of
    co-final-product-101-r4). Where no checkout is named,
    the count of the files left promises the next run's naming only once
    the named files are repaired (co-final-product-101-r3-C1-3)."""
    return _typed_line(str(exc), _remedy_parts(root, exc))


def _typed_line(text: str, parts: tuple) -> str:
    """The line for an error's text and the clause's parts alone — no
    project, no git (the ruling (L7): the table test of the shortening
    drives this). ``parts`` is what :func:`_remedy_parts` judged: the
    whole clause of one record, the agreement world's changed files, or
    the record's damaged files as one checkout and the whole clauses of
    the files it cannot serve. A ``"whole"`` part is never handed to the
    shortening — its cuts suppose a list of files, and one record's clause
    is named whole or not at all (the rulings (L4), (L5);
    co-final-product-101-r3-C1-1)."""
    kind, first, second = parts
    clause = _full_clause(kind, first, second)
    room = _LINE_CUT - len(_LINE_BEGIN)
    if len(clause) <= room:
        budget = room - len(clause)
        if len(text) > budget:
            text = (text[:budget - 1] + _CUT_MARK) if budget >= 1 else ""
        return f"{_LINE_BEGIN}{text}{clause}"
    if kind != "many":
        # one record's own clause: there is no file list to shorten — the
        # line is built as the first branch builds it, the no-step words
        # as the clause and the error cut, with the mark, to the room
        # they leave, so the error's beginning, which names the record,
        # stands in the line (the ruling (S4) of co-final-product-101-r4;
        # the rulings (L4), (L5); co-final-product-101-r3-C1-1)
        clause = _UNNAMABLE
        budget = room - len(clause)
        if len(text) > budget:
            text = (text[:budget - 1] + _CUT_MARK) if budget >= 1 else ""
        return f"{_LINE_BEGIN}{text}{clause}"
    if len(text) > _ERROR_KEEP:
        text = text[:_ERROR_KEEP - 1] + _CUT_MARK
    clause = _spared(room - len(text), first, second)
    return f"{_LINE_BEGIN}{text}{clause}"


def _full_clause(kind: str, first, second) -> str:
    """The clause with every file named, as the record's order spells
    them — the clause the line carries where it fits the bound."""
    if kind == "agree":
        return _agreement_clause(first)
    if kind == "many":
        if not first:
            # no file a checkout can serve: no checkout is named
            return "".join(second)
        return _checkout_of(first) + "".join(second)
    return first


def _checkout_of(files: list[str]) -> str:
    """The clause's one checkout: the files named once, in the command,
    spelled out — never a glob, which would restore sound uncommitted
    pages too (the ruling (L3)); the words are the
    :data:`_CHECKOUT_FORM`'s, which the shortening's arithmetic reads.
    The belt (the ruling (S1)(b) of co-final-product-101-r4): a file
    whose path no command can carry is never written into the command —
    the no-step words stand in its place."""
    good = [one for one in files if _belted(one)]
    if len(good) != len(files):
        if not good:
            return _NO_COMMAND
        return f"{_CHECKOUT_FORM}{' '.join(good)}" + _NO_COMMAND
    return f"{_CHECKOUT_FORM}{' '.join(files)}"


def _overflow(left: int) -> str:
    """The count of the files a line leaves for the next run, where a
    checkout IS named: carried out, the next refusal names the rest (the
    ruling (L4))."""
    return (f"; {left} more files of the record cannot serve: "
            "the next run names them")


#: The count's words where NO checkout is named — the listings and the
#: no-copy clauses stand alone (co-final-product-101-r3-C1-3): a line,
#: asked again with nothing changed, answers the same words, so it
#: promises no naming of its own; the next run names the rest once the
#: named files are repaired.
_AWAIT_REPAIR = ("; the next run names the rest once the named files "
                 "are repaired")


def _leavings(left: int) -> str:
    """The count of the files the line leaves where no checkout is named
    (co-final-product-101-r3-C1-3): the files cannot serve, and no
    unconditional naming is promised."""
    return f"; {left} more files of the record cannot serve{_AWAIT_REPAIR}"


#: The agreement world's own count's words, and the room the count takes
#: at its longest — the reserve is the count's words alone, the clause it
#: ends carrying no await-repair sentence, so the clause the agreement
#: clause returns always fits the bound beside the error's floor (the
#: rulings (L2), (L4); the ruling (S3) of co-final-product-101-r4,
#: co-final-product-101-r3-C1-3).
_MORE_DIFFER = "; {} more files differ from the last flush"
_AGREEMENT_RESERVE = len(_MORE_DIFFER.format(999))


def _spared(budget: int, restorable: list[str], others: list[str]) -> str:
    """The clause where the whole of it does not fit the bound (the
    rulings (L4), (L5)): the one checkout lists the first files that fit
    WHOLE, in the record's order; the whole clauses of the files a
    checkout cannot stand while they fit; where files are left the clause
    ends with the count of them. Whole clauses only: never a command cut
    inside a word, never a folder or a pattern after the two dashes, never
    a file named for two commands. Greedy and linear
    (co-final-product-101-r3-C1-4): pass one takes the largest keep_r
    whose checkout, with the count of everything it leaves, fits — the
    shortest clause at a keep_r drops every other clause — by running
    sums; pass two takes the largest keep_o that still fits. The answers
    are the pairwise scan's, at a linear step count. A checkout of no
    files is never built: where no restorable file fits, the count of the
    whole rest stands (co-final-product-101-r3-C1-1). ONE branch keeps a
    checkout of no files out (the ruling (S2) of co-final-product-101-r4):
    the guard below, which the early return the r3-C1-1 fix added repeated
    word for word."""
    others = list(others or [])
    total = len(restorable) + len(others)
    keep_r = 0
    running = 0
    for k in range(1, len(restorable) + 1):
        # the running sum advances whatever the feasibility says: the
        # check at k judges the checkout of the FIRST k files
        running += len(restorable[k - 1]) + (1 if k > 1 else 0)
        left = total - k
        span = len(_overflow(left)) if left else 0
        if len(_CHECKOUT_FORM) + running + span <= budget:
            keep_r = k
    left = total - keep_r
    # the guard: a checkout of no files is never built — where no
    # restorable file fits, the others stand and the count says the rest
    head = _checkout_of(restorable[:keep_r]) if keep_r else ""
    count_of = _overflow if keep_r else _leavings
    kept = ""
    best: str | None = None
    for j in range(len(others) + 1):
        clause = head + kept + (count_of(left) if left else "")
        if len(clause) <= budget:
            best = clause
        if j < len(others):
            kept += others[j]
            left -= 1
    if best is not None:
        return best
    return _leavings(total) if not keep_r else _overflow(total - keep_r)


def _agreement_clause(changed: list[str]) -> str:
    """The no-step clause: every file passes its own check and the files
    do not agree — a page changed on purpose and not yet flushed is a
    person's work. The files that differ from the last flush are named,
    the first that fit whole, the rest counted as files that differ from
    the last flush — the count ends there, no sentence about a next run
    and no naming promised of a line that names no step (the ruling (S3)
    of co-final-product-101-r4); with one kept name the verb is
    ``differs``, and where not even the first name fits no name list is
    begun. A name that fails the belt is shown nowhere and counted among
    the rest (the ruling (K1))."""
    if not changed:
        return "; the baseline summary and its pages do not agree"
    named = [one for one in changed if _belted(one)]
    head = "; the baseline summary and its pages do not agree: "
    if len(named) == len(changed) == 1:
        return f"{head}{named[0]} differs from the last flush"
    if not named:
        return ("; the baseline summary and its pages do not agree"
                f"{_MORE_DIFFER.format(len(changed))}")
    room = _AGREEMENT_ROOM - _AGREEMENT_RESERVE
    kept: list[str] = []
    for one in named:
        if (len(head) + len(", ".join([*kept, one]))
                + len(" differ from the last flush") > room):
            break
        kept.append(one)
    if not kept:
        # where not even the first name fits, no name list is begun — the
        # count alone stands beside the head (the ruling (S3) of
        # co-final-product-101-r4)
        return ("; the baseline summary and its pages do not agree"
                f"{_MORE_DIFFER.format(len(changed))}")
    left = len(changed) - len(kept)
    tail = (" differs from the last flush" if len(kept) == 1
            else " differ from the last flush")
    clause = f"{head}{', '.join(kept)}{tail}"
    if left:
        clause += _MORE_DIFFER.format(left)
    return clause


def _remedy_parts(root, exc: BaseException) -> tuple:
    """The clause's parts for the error: ``("whole", clause, None)`` —
    the clause stands as it is; ``("agree", changed, None)`` — the
    agreement world's files that differ from the last flush; or
    ``("many", restorable, others)`` — the damaged files whose index copy
    judges sound, in the record's order, and the whole clauses of the
    files a checkout cannot serve."""
    from ..gates.baseline import BaselineError

    if isinstance(exc, BaselineError):
        name = _failing_standing(root)
        if not name:
            return ("whole", _NO_RECORD, None)
        files = _record_files(root, name)
        damaged = [record for record in files if not _working_sound(root, record)]
        if not damaged:
            return ("agree", _changed_files(root, files), None)
        if len(damaged) == 1:
            return ("whole", _remedy_clause(root, damaged[0]), None)
        restorable, others = _remedy_clauses(root, damaged)
        return ("many", restorable, others)
    record = _damaged_record(root, exc)
    if not record:
        return ("whole", _NO_RECORD, None)
    return ("whole", _remedy_clause(root, record), None)


def _remedy_clauses(root, damaged: list[str]) -> tuple[list[str], list[str]]:
    """The clause's parts for the record's damaged files
    (co-final-product-101-r2-C2-1): ONE checkout names every damaged file
    whose index copy judges sound — the files spelled out once, in the
    command, never a glob, which would restore sound uncommitted pages
    too — and a file that checkout cannot serve has the whole clause of
    :func:`_remedy_clause`, the listing or the no-copy words. The
    checkout is shortened whole-file by :func:`baseline_line` where the
    command does not fit the bound."""
    held: dict[str, bool] = {}
    restorable: list[str] = []
    others: list[str] = []
    for record in damaged:
        held[record] = _history_holds(root, record)
        # the belt (the ruling (S1)(b) of co-final-product-101-r4): a
        # path no command can carry is never written into one — its
        # clause is the no-step words, the file counted among the others
        if held[record] and _belted(record) and _index_sound(root, record):
            restorable.append(record)
        else:
            others.append(_remedy_clause(root, record, held[record]))
    return restorable, others


def _remedy_clause(root, record: str, held: bool | None = None) -> str:
    """The clause for one record file: the checkout from the index only
    where the index's copy judges sound (N1 ii) — the step is judged by
    what it would do, and it puts back the file's last flushed copy: a
    sound change made in THAT file before the damage and not flushed goes
    with it (the ruling (L6)) — the history's listing where it does not,
    and the no-copy words where the history never held the file or the
    state folder is no repository. Several files at one checkout are
    built by :func:`_remedy_clauses`. The belt (the ruling (S1)(b) of
    co-final-product-101-r4): a path no command can carry — a character
    outside letters, digits, dot, underscore, dash and slash, or a path
    part that begins with a dash — has the no-step words, its name shown
    nowhere in the line."""
    if not _belted(record):
        return _NO_COMMAND
    if held is None:
        held = _history_holds(root, record)
    if not held:
        return (f"; the state folder's history holds no copy of {record}: "
                "repair the record's file where it stands")
    if _index_sound(root, record):
        return (f"; restore {record} to its last flushed copy: "
                f"{_FROM_ROOT}git -C .factory checkout -- {record}")
    return (f"; the newest copy of {record} in the state folder's history "
            "is the damaged one: repair the record's file where it stands"
            f"; {_FROM_ROOT}git -C .factory log --oneline -- {record}")


def _damaged_record(root, exc: BaseException) -> str:
    """The record's file under the state folder that ``exc`` is about,
    relative to ``.factory``: the store names the path first in its own
    message, read against the project's own state folder. A
    ``BaselineError`` of the baseline gate carries no path; the record's
    files are the standing walk's (:func:`_remedy_parts`)."""
    return _state_relative(root, str(exc))


def _state_relative(root, text: str) -> str:
    """The path under this project's own state folder that ``text`` names,
    relative to it (ORCH-1004): the state folder's absolute path —
    resolved, beside the spelling the caller gave — is looked up in the
    text as it stands, and what follows it to the record's own end is the
    path. A path outside that folder names no record; a root whose own
    path holds a folder named ``.factory`` reads the state folder that is
    its own, never the first ``.factory/`` of the text."""
    state = (root_of(root) / _STATE_FOLDER).resolve()
    named = ""
    for needle in dict.fromkeys((str(state),
                                 str(root_of(root) / _STATE_FOLDER))):
        if not needle:
            continue
        start = text.find(needle)
        while start != -1:
            rest = text[start + len(needle):]
            match = re.match(r"/[^\s:;'\"']*\.json", rest)
            if match:
                candidate = match.group(0).lstrip("/")
                if len(candidate) > len(named):
                    named = candidate
            start = text.find(needle, start + 1)
    return named


def _failing_standing(root) -> str:
    """The standing closure a ``BaselineError`` is about: the first closed
    standing closure carrying a baseline record whose read cannot serve —
    the same walk ``state/surveys/feature.py::_standing_baseline`` makes.
    Never raises: a record that cannot be read here leaves the clause to
    the next name or to the no-record words."""
    from ..gates.baseline import BaselineError, read as _bl_read
    from .cycles import STANDING, closure_read
    from .store import StoreError

    for name in _STANDING_NAMES:
        try:
            closure = closure_read(root, STANDING, name, "") or {}
            if not closure or str(closure.get("state", "")) != "closed":
                continue
            if not closure.get("baseline"):
                continue
            _bl_read(root, name)
        except BaselineError:
            return name
        except StoreError:
            continue
    return ""


def _record_files(root, name: str) -> list[str]:
    """The record's files as ``gates/baseline.read`` reads them: the
    standing closure's summary and every page of it — the pages on disk
    beside the pages the state folder's index holds, one of the record's
    pages being missing (co-final-product-101-C1-1). No name is built
    from the working summary's counts: the index is asked once, and a
    listed page counts only where its number is at most the summary's
    count for its part — the clause's cost is bounded by what the index
    and the disk hold, never by a number written in the damaged file
    (co-final-product-101-r2-C1-2). A file of the folder, on disk or in
    the index, is a page of the record only where its name is the one
    the baseline's writer builds (the ruling (S1)(a) of
    co-final-product-101-r4): every other file is not judged, not named
    and not counted as damage."""
    from .cycles import STANDING

    directory = root / _STATE_FOLDER / "cycles" / STANDING / "units"
    stem = f"baseline-page.{name}-"
    on_disk: set[str] = set()
    if directory.is_dir():
        units = directory.relative_to(root / _STATE_FOLDER).as_posix()
        for path in directory.glob(f"{stem}*.json"):
            on_disk.add(f"{units}/{path.name}")
    counted = _within_the_counts(root, name, _tracked(root, stem))
    summary = f"cycles/{STANDING}/units/{name}.json"
    pages = sorted(on_disk | counted)
    return [summary, *(one for one in pages
                       if _of_the_writer(one.rsplit("/", 1)[-1], name))]


def _of_the_writer(file_name: str, name: str) -> bool:
    """Whether a page file's name is the one the baseline's writer builds
    for the standing name (the ruling (S1)(a) of co-final-product-101-r4):
    ``baseline-page.<name>-<part>-<three digits>.json``, <part> one of
    the gate's own parts or ``contracts`` — the form asked of the
    writer's own code (:func:`vsdd.gates.baseline.page_subject`, the one
    home the ruling (K2) names), never a second pattern typed here."""
    from ..gates.baseline import PARTS, page_subject

    prefix = f"baseline-page.{name}-"
    if not file_name.startswith(prefix) or not file_name.endswith(".json"):
        return False
    part, _, digits = file_name[len(prefix):-len(".json")].rpartition("-")
    if not part or not digits or not (digits.isascii() and digits.isdigit()):
        return False
    if part != "contracts" and all(row.name != part for row in PARTS):
        return False
    return (f"baseline-page.{page_subject(name, part, int(digits))}.json"
            == file_name)


def _tracked(root, stem: str) -> set[str]:
    """The record's page files the state folder's index holds, ONE
    ``ls-files`` ask with the literal pathspec — one argument whatever
    the count, never a process a page
    (co-final-product-101-r2-C1-2). The pathspec names the standing
    name's own pages: ``cycles/_standing/units/baseline-page.<name>-*``
    — the dash after the standing name keeps a hub member's own record
    (``baseline-page.ingest.<repo>-...``, whose fourth name part holds a
    dot) out of the listing, and a listed name is held beside by the
    same test."""
    from .cycles import STANDING
    from .gitrun import GitError, git as _git

    prefix = f"cycles/{STANDING}/units/{stem}"
    try:
        listed = _git(root / _STATE_FOLDER, "ls-files", "--", f"{prefix}*",
                      check=True)
    except (GitError, OSError):
        return set()
    return {line for line in listed.splitlines() if line.startswith(prefix)}


def _within_the_counts(root, name: str, listed: set[str]) -> set[str]:
    """The listed pages the working summary counts: a listed page counts
    only where its number is at most the summary's count for its part,
    the contracts pages counted whether or not ``parts`` is a dict
    (co-final-product-101-r2-C1-2). A summary that cannot be read here
    counts no pages; the pages on disk stand beside it. The work is
    bounded by what the index listed, never by a number in the file."""
    from .cycles import STANDING, closure_read
    from .store import StoreError

    try:
        closure = closure_read(root, STANDING, name, "") or {}
        baseline = closure.get("baseline")
        if not isinstance(baseline, dict):
            return set()
        parts = baseline.get("parts")
        contracts = baseline.get("contracts")
    except (StoreError, TypeError, ValueError):
        return set()
    kept: set[str] = set()
    for one in listed:
        base = one.rsplit("/", 1)[-1]
        base = base[len(f"baseline-page.{name}-"):-len(".json")]
        part, _, number = base.rpartition("-")
        try:
            if int(number) > _count_of_part(parts, contracts, part):
                continue
        except (TypeError, ValueError):
            continue
        kept.add(one)
    return kept


def _count_of_part(parts, contracts, part: str) -> int:
    """The count the working summary holds for one part: the contracts
    row read beside a ``parts`` that is no dict; a part the summary does
    not name counts none."""
    row = contracts if part == "contracts" else (
        parts.get(part) if isinstance(parts, dict) else None)
    if not isinstance(row, dict):
        return -1
    return max(int(row.get("pages", 0) or 0), 0)


def _working_sound(root, record: str) -> bool:
    """Whether the working copy passes its own check (N1): the store's
    reader, then the check of its kind — the file's own bytes, so a page
    whose copy was changed by hand is judged by the page's shape."""
    try:
        raw = (root / _STATE_FOLDER / record).read_bytes()
    except OSError:
        return False
    return _payload_sound(record, raw)


def _index_sound(root, record: str) -> bool:
    """Whether the index's copy passes the check of its kind (N1 ii) —
    ``git show :<file>`` read through the same check as the working copy."""
    from .gitrun import GitError, git_bytes as _git_bytes

    try:
        raw = _git_bytes(root / _STATE_FOLDER, "show", f":{record}")
    except (GitError, OSError):
        return False
    return _payload_sound(record, raw)


def _payload_sound(record: str, raw: bytes) -> bool:
    """The record's payload through the check of its kind (N1 ii): a page
    through the page's shape, a standing closure through the gate's own
    summary shape — a closure whose ``baseline`` is absent or empty is no
    record, and that is sound, as ``gates/baseline.read`` reads it
    (co-final-product-101-r2-C1-1) —, a decision and a cycle record
    through the schema the store reads them by
    (co-final-product-101-r2-C2-2), any other record through the store's
    plain reader. The gate's checks are called, never copied. A PAGE's
    record passes the store's own schema of the record first, as
    ``read_record`` reads it, and a summary is asked for the part rows
    the reader asks of it (the ruling (S5) of co-final-product-101-r4). A
    record of another kind is judged by its parse alone — the limit is
    this docstring's: the store reads no other record of the line's seats
    by its schema on the read."""
    import json

    try:
        payload = json.loads(raw)
    except ValueError:
        return False
    if not isinstance(payload, dict):
        return False
    from ..gates.baseline import (BaselineError, _check_part_rows,
                                  _check_summary_shape, _PAGE_ITEM_RE,
                                  _validate_against_schema)
    from ..schema import validate as _validate
    from .cycles import STANDING
    from .store import schema_of

    try:
        file_name = record.rsplit("/", 1)[-1]
        if file_name.startswith("baseline-page."):
            # the store's own check of the record — read_record's
            # closure-record ask, the conjunct of
            # co-final-product-101-r2-2-C1-1 the report measured (the
            # ruling (S5) of co-final-product-101-r4)
            if _validate(payload, schema_of("closure-record")):
                return False
            page = payload.get("baseline")
            if (payload.get("state") != "baseline-page"
                    or not isinstance(page, dict) or page.get("kind") != "page"):
                return False
            if not _page_part_agrees(file_name, page):
                return False
            _validate_against_schema(page, record)
            # the page's items through the reader's own law
            # (gates/baseline._read_part_items): a string of 1 to 24
            # characters, sorted — where the schema alone is looser, the
            # differential of co-final-product-101-r2-2-C1-1 measured the
            # difference and the judging follows the readers.
            items = page.get("items")
            if not (isinstance(items, list) and all(
                    isinstance(one, str) and _PAGE_ITEM_RE.fullmatch(one)
                    for one in items) and items == sorted(items)):
                return False
            return True
        if "/decisions/" in record:
            return not _validate(payload, schema_of("decision-record"))
        if "/units/" in record:
            if _validate(payload, schema_of("closure-record")):
                return False
            if record.startswith(f"cycles/{STANDING}/"):
                baseline = payload.get("baseline")
                if not baseline:
                    return True
                _check_summary_shape(baseline)
                # the part rows the reader asks of a summary: the reader's
                # own check called, never copied (the ruling (S5) of
                # co-final-product-101-r4) — a row gone raising 'the
                # baseline summary's <part> part is missing', a row the
                # record may predate filled as none
                _check_part_rows(baseline.get("parts"))
            return True
        if record.startswith("cycles/") and record.endswith("/cycle.json"):
            return not _validate(payload, schema_of("cycle-record"))
    except BaselineError:
        return False
    return True


def _page_part_agrees(file_name: str, page: dict) -> bool:
    """The page's ``part`` is the one its own file's name names — the
    conjunct of ``gates/baseline.read`` the differential of
    co-final-product-101-r2-2-C1-1 measured ('not a <part> page'; the
    page's part changed under its name was judged sound by the clause
    and unfaithfully said to differ from the last flush). The standing
    name holds no dot, so the part is the middle of the name."""
    match = re.fullmatch(r"baseline-page\.([^.]+)-([^-]+)-(\d+)\.json",
                         file_name)
    if not match:
        return True
    return page.get("part") == match.group(2)


def _changed_files(root, records: list[str]) -> list[str]:
    """The record's files whose working copy differs from the index or is
    gone (N1 i), one ``ls-files`` ask for the set."""
    from .gitrun import GitError, git as _git

    try:
        changed = _git(root / _STATE_FOLDER, "ls-files", "-m", "-d", "--",
                       *records, check=True)
    except (GitError, OSError):
        return []
    named = set(changed.splitlines())
    return [record for record in records if record in named]


def _history_holds(root, record: str) -> bool:
    """True when the state folder's own history can give the record's file
    back: ``git checkout -- <file>`` restores from the index, so the one
    ask is ``ls-files --error-unmatch``. A folder that is no repository
    holds no copy either."""
    from .gitrun import GitError, git as _git

    try:
        _git(root / _STATE_FOLDER, "ls-files", "--error-unmatch", record,
             check=True)
    except (GitError, OSError):
        return False
    return True


def _row_cycle_open(root, cycle: str, subject: str) -> tuple[bool, str]:
    """One open cycle, no hotfix."""
    del subject
    from .cycles import cycles_open

    try:
        open_cycles = cycles_open(root)
    except Exception as exc:
        return False, f"the cycles cannot be read: {exc}"
    if not open_cycles:
        return False, "no cycle is open"
    if len(open_cycles) > 1:
        return False, "more than one cycle is open"
    if open_cycles[0].get("kind") == "hotfix":
        return False, "a hotfix cycle is open"
    return True, ""


def _row_picked_cycle_open(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The picked cycle is an open cycle: a hotfix cycle the survey picked
    meets it too, also beside an open product cycle (D3). ``verify`` and
    ``release`` ask for it in place of ``cycle_open`` (plan survey.md 3.1 as
    widened, widen-survey-build-r4-C1-2); a frame whose row is the one open
    cycle, no hotfix, keeps ``cycle_open``."""
    del subject
    from .cycles import cycles_open

    if not cycle:
        return False, "no cycle is open"
    try:
        open_cycles = cycles_open(root)
    except Exception as exc:
        return False, f"the cycles cannot be read: {exc}"
    for record in open_cycles:
        if str(record.get("id", "")) == cycle:
            return True, ""
    return False, f"the picked cycle {cycle} is not open"


def _row_brief_approved(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The open cycle's ``brief`` decision reads ``approved``."""
    del subject
    from .decisions import decision_status, decisions_list

    try:
        for qualified, _record in decisions_list(root, cycle=cycle, kind="brief"):
            return decision_status(root, qualified) == "approved", "" if decision_status(
                root, qualified
            ) == "approved" else f"the brief decision is {decision_status(root, qualified)}"
    except Exception as exc:
        return False, f"the decisions cannot be read: {exc}"
    return False, "no brief decision is open for the cycle"


def _row_spec_approved(root, cycle: str, subject: str) -> tuple[bool, str]:
    del cycle, subject
    try:
        return _spec_approved(root)
    except Exception as exc:
        return False, f"the decisions cannot be read: {exc}"


def _row_own_spec(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The request is not ``brief``, or ``own_spec_status`` is ``approved``
    (finding CL-R2)."""
    from .cycles import cycle_read, own_spec_status

    del subject
    try:
        record = cycle_read(root, cycle) or {}
        if str(record.get("request", "")) != "brief":
            return True, ""
        return own_spec_status(root, cycle) == "approved", (
            "" if own_spec_status(root, cycle) == "approved"
            else "the cycle began with a brief and has no approved spec decision of its own"
        )
    except Exception as exc:
        return False, f"the cycle cannot be judged: {exc}"


def _row_baseline_exists(root, cycle: str, subject: str) -> tuple[bool, str]:
    del cycle, subject
    try:
        from .surveys.feature import baseline_of

        name = baseline_of(root)
    except Exception as exc:
        return False, baseline_line(root, exc)
    return bool(name), "" if name else "no baseline exists (a release, an ingest, or an import)"


def _row_gap_amended(root, cycle: str, subject: str) -> tuple[bool, str]:
    """An ``active`` amendment request, read through the one typed query
    (WR-survey-story-C1-4 part 2: ``requests.amendments_active`` over the
    frame's cycle)."""
    from .requests import amendments_active

    try:
        rows = amendments_active(root, cycle)
    except Exception as exc:
        return False, f"the requests cannot be read: {exc}"
    return bool(rows), "" if rows else "no amendment request is active"


def _row_reference_present(root, cycle: str, subject: str) -> tuple[bool, str]:
    """``.reference/<ref>`` is a git work tree; with no reference the run
    reads the project itself and the row holds. A subject naming a hub's
    member is that member's project run (WR-hub-state-C1-2): its inventory
    is the member's directory, no reference of it is read. The member rule
    is not kept here a second time: the row asks ``reference_run``, the
    rule's one home (co-final-product-63-r2-O1), with ``unread=False`` —
    where the configuration does not load the row holds and the survey's
    opening answers the configuration's own line, as ``--repo`` does
    (co-final-product-63-r2-C2-O1)."""
    del cycle
    if not subject:
        return True, ""
    from .surveys.ingest import reference_run

    if not reference_run(root, subject, unread=False):
        return True, ""
    tree = root / ".reference" / subject
    if not tree.is_dir():
        return False, f".reference/{subject} is not there"
    if not (tree / ".git").exists():
        return False, f".reference/{subject} is not a git work tree"
    return True, ""


def _row_story_admitted(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The story is in the open wave, or its closure carries
    ``admitted_by`` (decision D4, ``admission.admissible``)."""
    if not cycle:
        return False, "no cycle is open"
    return admissible_row(root, cycle, subject)


def _row_dependencies_delivered(root, cycle: str, subject: str) -> tuple[bool, str]:
    """Every ``depends_on`` story holds ``delivery.merged_sha``, or is a
    story of the cycle a person descoped (ORCH-1467)."""
    if not cycle:
        return False, "no cycle is open"
    return _dependencies(root, cycle, subject)


def _row_commands_configured(root, cycle: str, subject: str) -> tuple[bool, str]:
    """``[commands]`` names ``test`` and ``test_report`` — at a hub, the
    run's member's view (hub-state 3.6)."""
    del cycle
    return _commands(root, subject)


def _tests_class_applies(root) -> bool:
    """Whether the ``tests_class`` row judges at all (ORCH-523, the
    ruling's (Q3)): behind the specification's approval, and in a single
    project. At a hub neither seat of the row is built — the real
    ``init --hub`` writes each member's own ``paths`` table into its
    ``[[repo]]`` entry, that table replaces ``[paths]`` whole in the
    member's view, and ``vsdd config set paths.tests`` at the hub's root
    does not reach a member, so the row's remedy would name a line that
    classes nothing there. Before the approval the survey answers the
    base's rows. A state that cannot be read holds its peace: a row that
    cannot judge never refuses."""
    from pathlib import Path

    from .. import hub as vh
    from ..config import ConfigError, load
    from .decisions import spec_approved

    try:
        if vh.is_hub(load(Path(root) / ".factory" / "factory.toml")):
            return False
    except (ConfigError, OSError):
        return False
    try:
        return bool(spec_approved(root)[0])
    except Exception:  # noqa: BLE001 - an unreadable approval is no approval
        return False


def _row_tests_class(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The story's kind has a tests stage while the tests class holds no
    glob and the toolchain file's plan supplies none (ORCH-523): the story
    survey refuses the story before a run is opened — in a single project
    behind its approved specification alone (the row is listed only where
    it refuses, ``check``'s wiring). The configuration is the run's
    member's view at a hub, as ``commands_configured`` reads it. A kind
    whose shipped story-kind row carries no tests stage — a chore among
    them — is never refused: the harness chore is what writes the first
    test."""
    del cycle
    from ..config import ConfigError
    from . import hub as SH
    from .status_readiness import _empty, _planned, tests_remedy
    from .story_unit import _kind_row, story_kind

    try:
        if not _tests_class_applies(root):
            return True, ""
        config = SH.subject_config(root, subject)
        if not _empty(config, "tests"):
            return True, ""
        planned, _test = _planned(root)
        if "tests" in planned:
            return True, ""
        kind = story_kind(root, subject)
        if not str((_kind_row(kind) or {}).get("tests_agent", "") or ""):
            return True, ""
        return False, tests_remedy(config, root)
    except ConfigError as exc:
        return False, f"the configuration does not load: {exc}"
    except Exception as exc:
        return False, f"the story cannot be judged: {exc}"


def _row_tests_class_of_wave(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The wave seat of the ``tests_class`` row (ORCH-523): a wave is
    refused where a story of it that has a tests stage would be — the
    wave's units read as the route reads them, the plan's members and,
    after them, every story a run of the wave admitted, a story whose
    delivery still stands owing alone. A chore is not refused by the row,
    and neither is a wave whose every story is delivered. In a single
    project behind its approved specification alone: a wave of chores
    passes while the class is empty, and the row is listed only where it
    refuses."""
    try:
        if not _tests_class_applies(root):
            return True, ""
        from . import hub as SH
        from .cycles import closure_read
        from .status_readiness import _empty, _planned, tests_remedy
        from .story_unit import _kind_row, position, story_kind
        from .surveys.units import cycle_units

        config = SH.subject_config(root, subject)
        planned, _test = _planned(root)
        held = (not _empty(config, "tests")) or "tests" in planned
        if held:
            return True, ""
        plan = closure_read(root, cycle, "plan", "") or {}
        waves = plan.get("waves") if isinstance(plan, dict) else None
        listed = waves.get(subject) if isinstance(waves, dict) else None
        members = [str(one) for one in listed] if isinstance(listed, list) else []
        for story in cycle_units(root, cycle, "wave", subject):
            story = str(story)
            if story not in members:
                members.append(story)
        if not members:
            return True, ""
        for story in members:
            if position(root, cycle, story) == "delivered":
                continue
            kind = story_kind(root, story)
            if not str((_kind_row(kind) or {}).get("tests_agent", "") or ""):
                continue
            if not held:
                return False, tests_remedy(config, root)
        return True, ""
    except Exception as exc:
        return False, f"the wave cannot be judged: {exc}"


def _row_layout_hub(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The project's layout is ``hub`` (plan widen/wave-4/hub-state.md 3.6:
    the ``multi`` survey's own row) — the one layout test, ``VH.is_hub``
    (WR-hub-state-23)."""
    del cycle, subject
    from .. import hub as vh
    from ..config import ConfigError, load

    try:
        met = vh.is_hub(load(root / ".factory" / "factory.toml"))
    except (ConfigError, OSError) as exc:
        return False, f"the configuration does not load: {exc}"
    return met, "" if met else "the project's layout is not hub: run vsdd init --hub"


def _row_plan_ready(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The plan unit is closed and no ``plan`` decision is open — the
    routes table's "the plan is ready" (``surveys.plan.plan_ready``)."""
    del subject
    try:
        from .surveys.plan import plan_ready

        met = plan_ready(root, cycle)
    except Exception as exc:
        return False, f"the plan cannot be judged: {exc}"
    return met, "" if met else "the plan is not ready"


def _row_baseline_check(root, cycle: str, subject: str) -> tuple[bool, str]:
    """D5 (SB-F1): the plan closure carries ``waves`` — ``plan schedule``
    measures the baseline in the job that writes them and stores nothing
    else."""
    del subject
    from .cycles import closure_read

    try:
        plan = closure_read(root, cycle, "plan", "") or {}
    except Exception as exc:
        return False, f"the plan closure cannot be read: {exc}"
    waves = plan.get("waves")
    met = isinstance(waves, dict) and bool(waves)
    return met, "" if met else "the plan closure has no waves"


def _row_earlier_waves_closed(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The subject is a key of ``waves``, not closed, and each key sorting
    before it is closed (3.1). A member's part subject ``W-NN.<repo>`` reads
    as its wave — the part's run is judged by the wave it belongs to
    (WR-hub-state-1)."""
    from .admission import _wave_closed
    from .cycles import closure_read
    from ..hub import split_subject

    try:
        plan = closure_read(root, cycle, "plan", "") or {}
    except Exception as exc:
        return False, f"the plan closure cannot be read: {exc}"
    waves = plan.get("waves") or {}
    subject = split_subject(str(subject or ""))[0]
    if not subject:
        return True, ""
    if subject not in waves:
        return False, f"wave {subject!r} is not in the plan closure"
    for name in sorted(waves):
        if str(name) == subject:
            break
        try:
            closed = _wave_closed(root, cycle, str(name))
        except Exception as exc:
            return False, f"the wave closure cannot be read: {exc}"
        if not closed:
            return False, f"wave {name} is open"
    return True, ""


def _admitted_units_of(root, cycle: str) -> list:
    """The cycle's admitted, not descoped story closures."""
    from .cycles import closures_list

    units = []
    for closure in closures_list(root, cycle):
        if str(closure.get("workflow", "")) != "story":
            continue
        if closure.get("admitted_by") and not closure.get("descoped"):
            units.append(str(closure.get("subject", "")))
    return sorted(units)


def _done_or_descoped(root, cycle: str, story: str) -> bool:
    from .cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    if closure.get("descoped"):
        return True
    return bool((closure.get("delivery") or {}).get("merged_sha"))


def _amendment_hold(root, cycle: str, story: str) -> dict | None:
    """The story's hold — an amendment's or a spike's — read the
    write-free way the route reads it (:func:`surveys.settle.held_by`):
    the clause's hold cell names the hold's step as the story survey words
    it (co-final-product-418-C2-1, T2; the words themselves at their one
    home, :func:`surveys.story.hold_words`,
    co-final-product-428-C1-3). A hold the reader cannot take is no
    hold here: the row's verdict moves in no world, the line only says
    where to go."""
    from .store import StoreError

    try:
        from .surveys.settle import held_by

        return held_by(root, cycle, story)
    except StoreError:
        return None


def _open_story_clause(root, cycle: str, story: str) -> str:
    """The fast routes' refusal clause for one open admitted story
    (ORCH-1695, ruled way (a), words): the story named and — where the
    story's own run answers, the story survey handing the unit — the step
    that works there; where a decision of the story stands open to be
    settled, that decision's own commands and no story run, which waits on
    the decision (co-final-product-418-C2-1, Q2) — a blocked, finding or
    spec-gap decision its descope, a merge decision its two verbs; where
    the story waits on a request's hold — an amendment's or a spike's —
    the hold's step as the story survey words it
    (co-final-product-428-C1-3); where the story's blocking decision is
    settled
    ``rejected`` — a descope or a merge ``reject`` the person typed — the
    story's own run, whose first step takes the story out by the one
    taking-out rule (co-final-product-418-C2-1); and on a cycle whose kind
    is ``hotfix`` no story run is built, and the clause says the limit in
    plain words, the frame's two roads on the survey's own routes
    (ORCH-2358; co-final-product-418-C2-2). The
    row's verdict moves in no world: the survey is refused on, the line
    only says where to go."""
    from .cycles import cycle_read
    from .story_unit import unit_decisions

    head = (f"story {story} is admitted to the cycle and neither delivered "
            f"nor descoped: ")
    record = cycle_read(root, cycle) or {}
    if str(record.get("kind", "") or "") == "hotfix":
        # the story survey refuses a hotfix cycle outright: no run is named
        # where none runs — the clause says the limit and names what works,
        # the frame's two roads the pages hold since spec call 38
        # (ORCH-2358), the one limit the way-out line names
        # (co-final-product-418-C2-2; the differential's hotfix legs hold
        # the whole line); which of the two sentences it answers the
        # record's route says, read as the survey reads it
        # (co-final-product-492-r4: the home takes this record, which this
        # one read has already bound)
        from .surveys.verify import _hotfix_limit

        return head + _hotfix_limit(record)
    blocking = unit_decisions(root, cycle, story)["blocking"]
    if blocking is not None and blocking["status"] == "rejected":
        # the person's answer is settled: the story's own run takes the
        # story out by the one taking-out rule the verification's
        # admission uses, and the line names that run and what its first
        # step does (co-final-product-418-C2-1) — the run's own rows heal
        # a request the settle road left active before the waits row
        return head + (f"run /vsdd-factory:story {story}: its first step"
                       " takes the story out")
    held = _amendment_hold(root, cycle, story)
    if held:
        # the story waits on the request — an amendment's or a spike's:
        # the line names the hold's step as the story survey words it
        # (T2), no run, which would answer the wait; the words are the
        # one home's (surveys.story.hold_words,
        # co-final-product-428-C1-3)
        from .surveys.story import hold_words

        return head + f"the story {hold_words(root, held)}"
    if blocking is not None and blocking["status"] == "open":
        # a decision stands open: the refusal names that decision's own
        # commands and no story run, which waits on the decision
        # (co-final-product-418-C2-1, Q2)
        ident = str(blocking.get("id", "") or "")
        if str(blocking.get("kind", "") or "") == "merge":
            return head + (f"merge it (vsdd decide {ident} approve) or"
                           f" descope it (vsdd decide {ident} reject)")
        return head + f"descope it (vsdd decide {ident} descope)"
    return head + f"run /vsdd-factory:story {story}"


def _row_verify_ready(root, cycle: str, subject: str) -> tuple[bool, str]:
    """Row 17's first clause (3.6): a ``standard`` product or feature cycle
    with its plan and every wave closed; or — route ``trivial``, ``bugfix``
    or ``hotfix``, or kind ``maintenance`` — a story admitted, each admitted
    one delivered or descoped. And the release decision absent, ``stale`` or
    ``revise``: an approved one is row 18's. On the fast routes the refusal
    names each open story and the step that works there (ORCH-1695, ruled
    way (a), words); the row's verdict moves in no world."""
    del subject
    from .cycles import cycle_read
    from .decisions import decision_status
    from .surveys.verify import fast_route

    try:
        if not fast_route(cycle_read(root, cycle) or {}):
            from .admission import open_wave as _open_wave
            from .cycles import closure_read as _closure_read

            plan = _closure_read(root, cycle, "plan", "") or {}
            closed = str(plan.get("state", "")) == "closed"
            open_name = _open_wave(root, cycle)
            met = closed and not open_name
            detail = "" if closed else "the plan is not closed"
            if closed and open_name:
                detail = f"wave {open_name} is open"
        else:
            units = _admitted_units_of(root, cycle)
            met = bool(units) and all(
                _done_or_descoped(root, cycle, story) for story in units)
            detail = "" if units else "no story is admitted to the cycle"
            if units and not met:
                detail = "; ".join(
                    _open_story_clause(root, cycle, story)
                    for story in units
                    if not _done_or_descoped(root, cycle, story))
        if not met:
            return False, detail
        from .store import StoreRefused

        try:
            status = decision_status(root, f"release@{cycle}")
        except StoreRefused:
            status = ""  # no release decision yet: row 17's last clause
        if status in ("", "stale", "revise"):
            return True, ""
        return False, f"the release decision is {status}"
    except Exception as exc:
        return False, f"the cycle cannot be judged: {exc}"


def _row_release_approved(root, cycle: str, subject: str) -> tuple[bool, str]:
    """M10: the release decision reads ``approved``; the remedy is the
    decide line, and for a stale one the verify workflow."""
    del subject
    from .decisions import decision_status
    from .store import StoreRefused

    try:
        status = decision_status(root, f"release@{cycle}")
    except StoreRefused:
        return False, "no release decision is open for the cycle"
    except Exception as exc:
        return False, f"the decisions cannot be read: {exc}"
    if status == "approved":
        return True, ""
    remedy = ": /vsdd-factory:verify" if status == "stale" else (
        f": vsdd decide release@{cycle} approve")
    return False, f"decision release@{cycle} is {status or 'absent'}{remedy}"


ROWS.update(
    {
        "cycle_open": _row_cycle_open,
        "picked_cycle_open": _row_picked_cycle_open,
        "brief_approved": _row_brief_approved,
        "spec_approved": _row_spec_approved,
        "own_spec": _row_own_spec,
        "baseline_exists": _row_baseline_exists,
        "gap_amended": _row_gap_amended,
        "reference_present": _row_reference_present,
        "story_admitted": _row_story_admitted,
        "dependencies_delivered": _row_dependencies_delivered,
        "commands_configured": _row_commands_configured,
        #: ORCH-523: the wave seat of the row is
        #: :func:`_row_tests_class_of_wave`, wired by ``check`` beside the
        #: wave frame's rows — one row name, two seats.
        "tests_class": _row_tests_class,
        "plan_ready": _row_plan_ready,
        "baseline_check": _row_baseline_check,
        "earlier_waves_closed": _row_earlier_waves_closed,
        "verify_ready": _row_verify_ready,
        "release_approved": _row_release_approved,
        "layout_hub": _row_layout_hub,
    }
)


def check(root, workflow: str, *, subject: str = "", cycle: str = "", hooks_alive=None,
          origin=LEFT_OUT, row_names=None) -> list[dict]:
    """Every precondition of ``workflow`` as ``{name, met, detail}`` rows.

    ``hooks_alive=None`` leaves that row out — the route's "could run" form.
    ``story`` keeps the slice's rows; a workflow of the frame machine gets
    ``COMMON`` and the rows its frame names, and a caller that names rows —
    a frame's own preconditions step names ``COMMON`` and its frame's —
    gets exactly those. ``origin=LEFT_OUT`` leaves the row
    ``shipped_script`` out; a verdict given — the marker's ``origin``,
    ``None`` for a call that carries none — is judged and listed first with
    the rows that read only the marker (O-OPEN; decision D2).
    """
    root = root_of(root)
    rows = [_project_ready(root)]
    if hooks_alive is not None:
        rows.append(
            {
                "name": "hooks_alive",
                "met": bool(hooks_alive),
                "detail": "" if hooks_alive else HOOKS_ALIVE_UNMET,
            }
        )
    if origin is not LEFT_OUT:
        from . import origin_refusal as _origin_refusal

        rows.append(_origin_refusal.survey_row(origin, workflow=workflow, subject=subject))
    if workflow == "story":
        ok, detail = _spec_approved(root)
        rows.append({"name": "spec_approved", "met": ok, "detail": detail})
        ok, detail = admissible_row(root, cycle, subject)
        rows.append({"name": "story_admitted", "met": ok, "detail": detail})
        ok, detail = _dependencies(root, cycle, subject)
        rows.append({"name": "dependencies_delivered", "met": ok, "detail": detail})
        ok, detail = _commands(root, subject)
        rows.append({"name": "commands_configured", "met": ok, "detail": detail})
        ok, detail = _row_tests_class(root, cycle, subject)
        if not ok:
            # ORCH-523: the row is listed only where it refuses — in every
            # world the row met, the survey's rows are the base's, byte for
            # byte.
            rows.append({"name": "tests_class", "met": ok, "detail": detail})
    elif _framed(workflow):
        # WR-survey-build-1: the framed branch is kept — a caller that names
        # rows gets exactly those, and the frame machine's own steps (which
        # pass none) get ``COMMON`` and the frame's rows, as at the base.
        from .surveys import FRAMES

        names = tuple(row_names) if row_names is not None else (
            COMMON + FRAMES[workflow].preconditions
        )
        for name in names:
            fn = ROWS.get(name)
            if fn is None:
                rows.append({"name": name, "met": False,
                             "detail": "the row is not built"})
                continue
            ok, detail = fn(root, cycle, subject)
            rows.append({"name": name, "met": bool(ok), "detail": detail})
        if workflow == "wave" and "tests_class" not in names:
            # ORCH-523: the wave survey is refused where a story of it that
            # has a tests stage would be; the row's one home is this
            # module's, so the frame's tuple carries it for no frame. Listed
            # only where it refuses, as the story seat is.
            ok, detail = _row_tests_class_of_wave(root, cycle, subject)
            if not ok:
                rows.append({"name": "tests_class", "met": ok, "detail": detail})
    return rows


def _framed(workflow: str) -> bool:
    from .surveys import FRAMES

    return workflow in FRAMES


def _project_ready(root) -> dict:
    from .mount import detect

    condition = detect(root)
    met = condition == "ready"
    detail = "" if met else f"the project is {condition}"
    return {"name": "project_ready", "met": met, "detail": detail}


def _spec_approved(root) -> tuple[bool, str]:
    from .decisions import spec_approved

    try:
        return spec_approved(root)
    except Exception as exc:  # a corrupt record is an unmet row, not a crash
        return False, f"the decisions cannot be read: {exc}"


def admissible_row(root, cycle: str, story: str) -> tuple[bool, str]:
    if not cycle:
        return False, "no cycle is open"
    from .admission import admissible

    try:
        return admissible(root, cycle, story)
    except Exception as exc:
        return False, f"the story cannot be judged: {exc}"


def _dependencies(root, cycle: str, story: str) -> tuple[bool, str]:
    """The closure of every ``depends_on`` story holds ``delivery.merged_sha``,
    or the dependency is a story of the cycle a person descoped (ORCH-1467).

    The one predicate is ``decisions.story_done`` (WB-catalogue-3): a
    dependency a cycle closed earlier has delivered meets the stories that
    name it, as the plan gate and the schedule already hold
    (WR-gate-plan-4, D11). A dependency that is open, blocked, failed or not
    yet delivered still holds the story back; the one further answer is the
    descope, read by the one reader the plan gate's cover check asks
    (:func:`catalogue.story_descoped` — the closure mark the survey's
    descope writes, a merged delivery winning, every fault of the read no):
    a story of the cycle a person descoped is no longer owed by the cycle,
    and the story that names it is admitted and stands or falls by its own
    gates. A dependency whose own cycle is another answers as on the base.
    The imports sit in the function beside the file's other row imports."""
    if not cycle:
        return False, "no cycle is open"
    from .artifacts import ArtifactError, load_artifact
    from .catalogue import story_descoped
    from .decisions import story_done

    try:
        meta = load_artifact(root, story).frontmatter
    except ArtifactError:
        return True, ""  # the missing file is story_admitted's refusal to name
    waiting = []
    for dep in meta.get("depends_on") or []:
        dep = str(dep)
        if not story_done(root, dep):
            waiting.append(dep)
    # ORCH-1467 (D1), read after the base loop the row's break anchors on:
    # the one further answer is a dependency that is a story of THIS cycle
    # the person descoped — the closure mark the survey's descope writes,
    # read by the one reader the plan gate's cover check asks
    # (:func:`catalogue.story_descoped`, a merged delivery winning, every
    # fault of the read no); a dependency open, blocked, failed, not yet
    # delivered, of another cycle, or descoped without a settled decision
    # still holds the story back, as on the base.
    still = []
    for dep in waiting:
        try:
            entry = load_artifact(root, dep)
        except ArtifactError:
            entry = None
        if not (entry is not None
                and str(entry.frontmatter.get("cycle", "") or "") == str(cycle)
                and story_descoped(root, entry)):
            still.append(dep)
    if still:
        return False, "waiting on " + ", ".join(still)
    return True, ""


def _commands(root, subject: str = "") -> tuple[bool, str]:
    """``[commands]`` of the configuration the unit runs under: the member's
    view at a hub (hub-state 3.6), the project's own otherwise."""
    from ..config import ConfigError

    try:
        from . import hub as SH

        config = SH.subject_config(root, subject)
        commands = config.data["commands"]
    except ConfigError as exc:
        return False, f"the configuration does not load: {exc}"
    missing = [key for key in ("test", "test_report") if not commands.get(key)]
    if missing:
        return False, "[commands] is missing " + ", ".join(missing)
    return True, ""
