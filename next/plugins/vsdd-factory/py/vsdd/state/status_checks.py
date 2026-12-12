"""The core section of the status report (plan widen/wave-2/status.md 3.3).

The first row of ``status_report.SECTIONS``: this module defines the core
``checks`` (the command only; they may start git), the core ``brief`` (the
briefing's own lines) and the core ``REPAIRS`` (the safe repairs of plan
5.3, in ``status_fix``). A later unit adds a module and one row; nobody
edits this file for a new section.

Every check is silent when clean: it returns ``[]`` and the report carries
nothing. A check that cannot measure — it raised, it timed out, git is
missing — answers ``check_failed`` naming itself, never silence (5.1).
"""

from __future__ import annotations

from pathlib import Path

from .status_fix import REPAIRS  # noqa: F401 - the section's third verb

__all__: list[str] = []  # the facade lists only state-api names

#: Seconds one check may run (D4: the command's checks get 10 s each).
CHECK_SECONDS = 10

_CHECK_IDS = (
    "mount",
    "records",
    "validate",
    "uncommitted",
    "unpushed",
    "lock",
    "jobs",
    "spikes",
    "caps",
    "unclassed",
    "counts",
    "commands",
    "toolchain",
    "release",
)


def checks(root, obj: dict, inv) -> list[dict]:
    """The command's checks, each named, each bounded, each loud when it
    cannot measure. The problems join the object's (plan 3.2). A check
    that cannot measure because an error's text names the holdout answers
    the wall's word for a caller the wall does not admit — ``check_failed``
    with the gate's refusal line, the one home of (G3)(a) for every check
    (the pass's sentence B); every other error, and every error of a
    caller the wall admits, reads the base's line, folded where it names a
    file of a class the caller's row denies (ORCH-2288, line 3, the one
    judgment asked over each path the error names)."""
    problems: list[dict] = []
    for check_id in _CHECK_IDS:
        runner = globals()[f"_check_{check_id}"]
        try:
            found = runner(root, obj, inv)
        except Exception as exc:
            line = _walled_error_line(exc, inv)
            if line is None:
                problem = {
                    "code": "check_failed",
                    "text": f"the {check_id} check could not run: {exc}",
                    "fix": "fix what it names, then run vsdd status again",
                }
                _fold_problem_text(root, problem, exc, inv)
                found = [problem]
            else:
                found = [
                    {
                        "code": "check_failed",
                        "text": f"the {check_id} check could not run: {line}",
                        "fix": _WALL_REMEDY,
                    }
                ]
        problems.extend(found)
    # ORCH-2288, line 2: the records reader's ``unreadable`` lines fold by
    # the same judgment, on the problem as the report hands it — a file
    # whose class the caller's row denies is a count and the walls' word,
    # no place, no offending line's text. The holdout's own word in these
    # lines stays as it landed: the block beside removes it where it is the
    # double, and the fold reads the others.
    spoken = obj.get("problems") if isinstance(obj, dict) else None
    for one in spoken or []:
        if (one.get("code") == "unreadable"
                and "a file inside the holdout cannot be read"
                not in one.get("text", "")):
            _fold_problem_text(root, one, None, inv)
    # ORCH-1844: the object's part judged the spikes reading by the one
    # home; beside the check's own line that word is the double — the
    # status says the folder once, by the check's line, to every caller.
    if any(one.get("code") == "spikes_unreadable" for one in problems):
        spoken = obj.get("problems") if isinstance(obj, dict) else None
        if spoken:
            spoken[:] = [
                one for one in spoken
                if not (one.get("code") == "unreadable"
                        and "a file inside the holdout cannot be read"
                        in one.get("text", ""))
            ]
    return problems


def _problem(code: str, text: str, fix: str) -> dict:
    return {"code": code, "text": text, "fix": fix}


class _FoldRecord:
    """One record path a problem's text names, as the one judgment reads it
    (:func:`artifacts.fold_denied`): the project-relative path under
    ``rel``, the empty code — the fold's own boundary lines never stand
    here. ``entry`` carries the listing entry the path belongs to, for a
    count of entries."""

    __slots__ = ("rel", "code", "entry")

    def __init__(self, rel: str, entry: int = -1):
        self.rel = rel
        self.code = ""
        self.entry = entry


#: The characters a named path may run on: the record paths the store's
#: errors name, absolute or ``.factory``-relative, end at the colon, blank
#: or quote that follows them. A path whose name holds a blank is read up
#: to the blank — a bounded reading of a text, not a parse of a listing.
_PATH_RUN = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-+/"
)
_FACTORY_REL = ".factory/"


def _named_paths(text: str, root) -> list[str]:
    """The project-relative paths a problem's text names: spellings that
    begin at ``.factory/`` — with the caller's own absolute spelling of the
    root taken back — read once each, in order. Only paths under the
    project's state tree are judged; the values an error may quote are read
    as paths only where they begin so."""
    base = str(root).rstrip("/") + "/"
    out: list[str] = []
    index = text.find(_FACTORY_REL)
    while index >= 0:
        start = index
        if start >= len(base) and text[start - len(base):start] == base:
            start -= len(base)
        end = index + len(_FACTORY_REL)
        while end < len(text) and text[end] in _PATH_RUN:
            end += 1
        token = text[start:end].rstrip(".")
        rel = token[len(base):] if token.startswith(base) else token
        if rel.startswith(_FACTORY_REL) and rel not in out:
            out.append(rel)
        index = text.find(_FACTORY_REL, max(end, index + 1))
    return out


def _denied_words(root, text: str, inv) -> list[tuple[str, str]]:
    """The walls' words for the files of a class the caller's row denies
    that a problem's text names, in the fold's own order, a count of the
    distinct paths a bucket holds, each with the class it folds under
    (ORCH-2288): the one judgment the unit built
    (:func:`artifacts.fold_denied`), asked over each path the text names.
    Empty for a caller whose row denies none of them, and for a call with
    no caller key — the base's line, byte for byte. A classless bucket's
    class is the empty string (ORCH-2289). Of the classes a caller's row
    denies, the classes that every row of the shipped wall table denies
    are set aside (ORCH-2353): the tool's own store, whose lines keep the
    base's text and fix."""
    paths = _named_paths(text, root)
    if not paths:
        return []
    from .artifacts import class_wall_word, fold_denied

    records = [_FoldRecord(rel) for rel in paths]
    _kept, buckets = fold_denied(root, records, inv, keep_own_store=True)
    return [(cls, class_wall_word(cls, len({rec.rel for rec in items})))
            for cls, items in buckets]


def _fold_problem_text(root, problem: dict, exc, inv) -> None:
    """The fold of one printed line (ORCH-2288): where the error's text —
    the problem's own, or the exception's when the problem wraps one —
    names a file of a class the caller's row denies, the line says a count
    and the walls' word and no name, no word of its text, no value and no
    absolute place, and its fix names who runs the reader. A line nothing
    is denied of stands byte for byte. Where no class can be named the fix
    names the reader that does read the full form, a call with no caller
    key (C1-1) — no row is known to admit the reading, and the
    product-owner's own row denies a class, so its call folds the same
    file."""
    judged = _denied_words(root, str(exc) if exc is not None
                           else str(problem.get("text", "")), inv)
    if not judged:
        return
    if all(cls == "" for cls, _word in judged):
        problem["fix"] = ("a call with no caller key runs vsdd "
                          "validate, which names each one")
    else:
        problem["fix"] = ("a caller whose row admits the class runs vsdd "
                          "validate, which names each one")
    words = [word for _cls, word in judged]
    problem["text"] = f"{problem['text'].split(': ', 1)[0]}: {'. '.join(words)}" \
        if exc is not None else ". ".join(words)


# ---------------------------------------------------------------- the checks ---


def _check_mount(root, obj, inv) -> list[dict]:  # noqa: ARG001
    # The object already carries mount_broken for the partial condition, from
    # the one home _mount_problem (finding WR-status-4): the check adds it a
    # second time no more. The other conditions are answered before the
    # checks run (the command replies early).
    return []


def _check_records(root, obj, inv) -> list[dict]:  # noqa: ARG001
    from ..config import ConfigError, load
    from .cycles import closure_read, cycles_open
    from .decisions import decisions_list
    from .store import StoreCorrupt

    found: list[dict] = []
    try:
        load(root / ".factory" / "factory.toml")
    except (ConfigError, OSError) as exc:
        found.append(
            _problem(
                "records_corrupt",
                f"factory.toml does not load: {exc}",
                "fix .factory/factory.toml; built-in defaults hold until it loads",
            )
        )
    try:
        for cycle in cycles_open(root):
            cycle_id = str(cycle.get("id", ""))
            closure_read(root, cycle_id, "plan", "")
            _decisions_parse(root, decisions_list)
    except StoreCorrupt as exc:
        found.append(
            _problem(
                "records_corrupt",
                str(exc),
                "restore the record from git (git -C .factory checkout -- <path>) or fix it",
            )
        )
    return found


def _decisions_parse(root, decisions_list) -> None:
    """Touch every open decision record once, so a corrupt one is a
    ``records_corrupt`` and not a silent gap."""
    for qualified, _record in decisions_list(root):
        del qualified


#: The remedy a check's walled ``check_failed`` line carries: the folder's
#: read and search permission given back, which alone cures the fault (git
#: keeps no folder modes; C1-4 of the round-2 check).
_WALL_REMEDY = ("the product-owner gives the folder read and search "
                "permission again")


def _walled_error_line(exc, inv) -> str | None:
    """The wall's word for a measuring error that names the holdout: the
    spec gate's own refusal line asked — the error's class and the folder
    alone, no file's name, no subfolder's name, no absolute path
    (:func:`gates.gate_spec._refusal_line`, the one home of that wording;
    ORCH-1291's part the round-2 check reopened, the ``PermissionError`` of
    ``commits.refused_paths`` under 3.11 to 3.13) — asked for a caller the
    wall does not admit. ``None`` when the error names no holdout place, or
    when the caller may read behind the wall — the base's own answer
    stands, the checks' one ``check_failed`` handler."""
    from .artifacts import reads_holdout

    # one judgement for one call: ``reads_holdout`` reads ``inv is None``
    # as the terminal's own call (the in-process stand-in of a test and a
    # call with no caller at hand read as it does), so the one home answers
    # two ways for one call no more (the pass's second check, r2-C2-1)
    if reads_holdout(inv):
        return None
    return _holdout_place_line(exc)


def _holdout_place_line(exc) -> str | None:
    """The gate's refusal line when the error's text names a place at or
    under the holdout — absolute or relative, the stem as whole path parts
    (the pass's sentence C) — and ``None`` when it names none. The one
    home's place test and wording, asked with no caller at hand by the
    object's builders beside :func:`_walled_error_line` (the route's lines,
    the pass's sentence A)."""
    from .artifacts import names_holdout_place

    if not names_holdout_place(str(exc)):
        return None
    from ..gates.gate_spec import _refusal_line

    return _refusal_line(exc, {})


def _check_validate(root, obj, inv) -> list[dict]:
    from ..config import load
    from .artifacts import (changed_paths, check_paths, class_wall_word,
                            fold_behind_holdout, fold_denied, holdout_wall_word)
    from .commits import refused_paths

    config = load(root / ".factory" / "factory.toml")
    # an OSError out of ``changed_paths``, ``check_paths`` or
    # ``refused_paths`` — the check cannot measure — rises to the checks'
    # one handler (:func:`checks`): the pass's sentence B, the walled
    # caller's ``check_failed`` with the gate's refusal line the one home
    # of (G3)(a), this check's own hearing no more.
    rels = changed_paths(root)
    if not rels:
        return []
    cfg = getattr(config, "data", config)
    problems = check_paths(root, rels, config=cfg)
    if not problems:
        return []
    # ORCH-898, one home now (co-final-product-43-r2-C1-1): the flush's own
    # per-file refusal — ``commits.refused_paths``, the judgement
    # ``commits._flush_locked`` itself makes (a tracked local path while
    # team use is on, the errors of ``check_paths`` without the references,
    # a record validator's refusal, an unclaimed record file) — is asked
    # over the changed files this status reads, which is not the whole
    # flush's own selection: the flush also judges the deletions it stages
    # and the paths a killed flush left staged, and sets the leftovers
    # row's candidates aside. Where the reading names any path every
    # locking survey stops at its opening flush — the run's command cannot
    # continue the run — so the base line, the remedy that works, stands,
    # lock or no lock. A dangling reference alone never answers here.
    refused = bool(refused_paths(root, rels, cfg))
    # ORCH-962, the ruling (Y1), one cure with ORCH-1291: a changed file
    # behind the holdout wall is folded for a caller the wall does not
    # admit — counted, the wall's word, no name and no word of its checks —
    # and the others named as today. A caller the wall admits, and every
    # caller where no changed file stands behind the wall, reads what the
    # base printed, byte for byte. One home, asked with this call's caller
    # and root; the shown list keeps the base's name.
    _shown, walled = fold_behind_holdout(
        root, [(item.rel, item) for item in problems], inv)
    problems = _shown
    # ORCH-2236, way (b): the fold widened beside the holdout's own (which
    # answered just above, by its own judgment): the failing files of a
    # class the caller's row denies fold here to a count and the walls'
    # word, the walls' own judgment asked (:func:`artifacts.fold_denied`,
    # the file's classes as hooks.paths.classes_of gives them). The shown
    # files keep the base's line, and a caller no row denies anything of
    # answers byte for byte as the base does.
    problems, class_buckets = fold_denied(root, problems, inv)
    # One line per problem, as `vsdd validate` prints it (never the dataclass's
    # repr), and the count is of the distinct files (co-final-product-8-r2-O1):
    # two problems on one file are one file to fix.
    detail = "; ".join(f"{item.rel}: {item.code}: {item.message}" for item in problems[:5])
    answer = [
        _problem(
            "validate_failed",
            f"{len({item.rel for item in problems})} changed file(s) fail their "
            f"checks: {detail}",
            _VALIDATE_FIX_BASE if refused else _validate_fix(obj),
        )
    ]
    if walled:
        word = holdout_wall_word(len({item.rel for item in walled}))
        body = answer[0]["text"]
        answer[0]["text"] = f"{body}. {word}" if problems else word
        # ORCH-1650, the pass's (G7): the folded line's fix says who can
        # see the files — `vsdd validate names each one` is not so for a
        # caller the wall does not admit. An admitted caller's fix, and
        # the lock-row sentences, stay as they are. Where a walled item is
        # no standing file — a dangling link, a link loop — validate's walk
        # names it not (measured, the pass's second check on ORCH-1650's
        # neighbour): the fix then promises the reading, not the naming.
        if answer[0]["fix"] == _VALIDATE_FIX_BASE:
            answer[0]["fix"] = (
                "the product-owner runs vsdd validate, which names each "
                "one; fix or waive the files, then flush"
                if all((Path(root) / item.rel).is_file() for item in walled)
                else "the product-owner runs vsdd validate and reads the "
                "holdout; fix or waive the files, then flush")
    # ORCH-2236: the widened fold's words, appended after the holdout's own
    # word, whose line and fix stand byte for byte above. Where every
    # failing file is of a denied class the line still says that files fail
    # and who reads them; the fix names who runs the command — the reader
    # the walls admit, never a step refused to the caller it is printed to
    # (`vsdd validate` is in the walls' read group for every row).
    if class_buckets:
        for index, (cls, items) in enumerate(class_buckets):
            # no ``holdout`` word is worded here, and no holdout bucket is
            # made: a holdout file of a caller whose row denies the holdout
            # is folded by ``fold_behind_holdout`` above, before this fold
            # reads, so every bucket is another denied class (
            # test_co_final_product_443_round.py::
            # test_status_keeps_the_holdouts_word_beside_the_class_word).
            word = class_wall_word(cls, len({item.rel for item in items}))
            body = answer[0]["text"]
            if index == 0:
                # the holdout's own word may already stand here: where no
                # shown file is left, the block above answered its word
                # alone (co-final-product-443-C1-1) — the class's word is
                # added beside it, both walls' words on the line, no name
                # and no value; where nothing is folded yet the class's
                # word is the whole line, as the walls' word stands alone
                # for a world whose every failing file is of one class.
                stand = body if (problems or walled) else ""
                answer[0]["text"] = f"{stand}. {word}" if stand else word
            else:
                answer[0]["text"] = f"{body}. {word}"
        base_fix_now = answer[0]["fix"] == _VALIDATE_FIX_BASE
        if base_fix_now:
            standing = all(
                (Path(root) / item.rel).is_file()
                for _cls, items in class_buckets for item in items)
            # C1-1: where no class can be named the reader of the full form
            # is the call with no caller key — no row is known to admit the
            # reading, and the product-owner's own row denies a class, so
            # its call folds the same file. A class stands in the other
            # buckets: the classed word's reader is true there.
            reader = ("a call with no caller key"
                      if all(cls == "" for cls, _i in class_buckets)
                      else "a caller whose row admits the class")
            answer[0]["fix"] = (
                f"{reader} runs vsdd validate, which names each one; "
                "fix or waive the files, then flush" if standing else
                f"{reader} runs vsdd validate and reads them; "
                "fix or waive the files, then flush")
    return answer


#: The fix with no run lock standing (ORCH-197 part 3: the base line, byte
#: for byte, whenever no lock row names a run).
_VALIDATE_FIX_BASE = "vsdd validate names each one; fix or waive the files, then flush"


def _validate_fix(obj) -> str:
    """The fix ``validate_failed`` carries (ORCH-197, part 3): while the run
    lock names a run — a live one, or a dead one the lock still holds — the
    changed files are that run's own unfinished work; its flush checks them
    when it ends, so the fix names the run and how to continue it, never
    'fix or waive'. A live row's sentence carries the row's own ``stale_at``
    (C1-1): from another session the command typed now is refused until
    then, and ``route._live_lock_answer`` words the same wait; a live row
    whose stamp cannot be read never goes stale, and its sentence promises
    no takeover — it names the hand release (C2-1); a stale row's sentence
    keeps ``type ... again to continue it`` — taking the lock over is what
    typing does once the row is stale. Of several rows a live one wins —
    the first, the row the report's ``running`` names
    (fix-upkeep-riders-C1-2) — then the first stale row. Only a row whose
    workflow is the workflow of a survey frame that takes the lock counts
    (read from ``vsdd.state.surveys.FRAMES``, the frame's ``lock``); a row
    of any other workflow is passed over, as a row with no workflow is.
    With no row left the base line stands byte for byte and no problem is
    added or dropped. The base line also stands, lock or no lock, wherever
    the flush's own per-file refusal — ``commits.refused_paths``, one home
    with ``_flush_locked`` (ORCH-898; co-final-product-43-r2-C1-1) — names
    any changed file, and this function is asked only when that refusal is
    empty."""
    from .store import parse_time
    from .surveys import FRAMES

    locking = {name for name, frame in FRAMES.items() if frame.lock}
    rows = [
        row for row in (obj.get("locks") or []) if str(row.get("workflow", "")) in locking
    ]
    live = next((row for row in rows if not row.get("stale")), None)
    row = live if live is not None else (rows[0] if rows else None)
    if row is None:
        return _VALIDATE_FIX_BASE
    workflow = str(row.get("workflow", ""))
    if live is None:
        return (
            f"a run of {workflow} is unfinished: its files are checked when it "
            f"ends; type /vsdd-factory:{workflow} again to continue it"
        )
    # the row's own stamp, computed by the report (locks._stale_at); one
    # that cannot be read means the lock never goes stale
    # (locks.lock_is_stale answers False for an unreadable holder), so the
    # sentence promises no takeover and names the hand release (C2-1)
    tail = str(row.get("stale_at", "") or "")
    if parse_time(tail) <= 0.0:
        return (
            f"a run of {workflow} is unfinished: its files are checked when it "
            f"ends; it continues when /vsdd-factory:{workflow} is typed again "
            f"in its own session; the lock's stamp cannot be read, so it does "
            f"not go stale: to free it by hand: vsdd lock release --force"
        )
    return (
        f"a run of {workflow} is unfinished: its files are checked when it "
        f"ends; it continues when /vsdd-factory:{workflow} is typed again "
        f"in its own session, or in any session after {tail}"
    )


def _check_uncommitted(root, obj, inv) -> list[dict]:
    from .artifacts import reads_holdout, resolves_behind_holdout
    from .gitrun import git

    # a git fault raises and the check's one handler answers check_failed
    # (finding WR-status-6: a fault is never a clean answer)
    status = git(root / ".factory", "status", "--porcelain", check=True, timeout=CHECK_SECONDS)
    # ORCH-2499: the listing is split at the line feed alone — git ends each
    # line of `git status --porcelain` with a line feed and quotes a name
    # that holds one, so one entry is one line for every caller; where
    # core.quotePath is false and a printed name holds a raw U+0085, U+2028
    # or U+2029, str.splitlines' wider bounds would read one entry as two.
    lines = [line for line in status.split("\n") if line.strip()]
    # ORCH-2393: the paths the flush's own lost-claim selection holds back
    # (state/commits.py::_lost_claim_paths — read, not changed) stay off
    # this line: the repair the line names is the flush, and the flush
    # holds those paths back, so typed as printed it answered exit 0 and
    # left the record. The line leaves the path to the claim_lost line,
    # which names the way back that works. Empty unless team use is on and
    # a lost claim's covers hold a never-committed path: with no loss
    # standing the check answers byte for byte as the base does. An entry
    # git prints as a folder (a trailing slash: an untracked folder alone
    # where no commit holds a file of it) is judged by the files the
    # flush's own -uall reader names under it — held, and left to the
    # claim_lost line, only when every such file is held; a folder with one
    # unheld file keeps its line whole, and no name of the reader's is
    # printed or handed to the fold (the held folder leaves by the same
    # cut below, with its record, so a keyed caller reads one entry fewer
    # and never one more).
    total = len(lines)
    printed = lines  # the printed listing whole, before the hold-back cuts it
    keep: list[int] | None = None
    held = _lost_claim_held(root, lines)
    if held:
        # ORCH-2515: the path field is read as the laying reads it, with no
        # strip — a name with a blank outside ASCII at either end is asked
        # of the held set under its own name. It moves with the `changed`
        # list of ::_lost_claim_held, which asks the same selection.
        keep = [i for i, line in enumerate(lines)
                if _porcelain_path(line) not in held]
        if len(keep) < total:
            lines = [lines[i] for i in keep]
        else:
            keep = None
    if not lines:
        return []
    # ORCH-1291, the uncommitted line asked by the same fold, part 1 of the
    # round-2 check, the pass's ruling (G2): each ENTRY is judged by its
    # own record of `git status --porcelain=v1 -z`, parsed as
    # `artifacts.changed_paths` parses the stream — names never C-quoted,
    # an R or C record followed by the original path it is paired with —
    # and an entry folds when ANY path of its record stands behind the
    # wall by (G1)'s name-or-resolution. A quoted name, a staged rename
    # and a copy are judged by the true name. What is printed for an entry
    # shown is today's text (the printed v1 line), so a caller the wall
    # admits — and every caller in a state with no holdout entry — reads
    # the base's line byte for byte: the records are asked for every call
    # that carries a caller key, laid to the printed lines by their paths
    # (ORCH-2453: one line to the record of its own paths). The count is
    # of entries.
    fold = not reads_holdout(inv)
    records = _porcelain_records(root) if fold else None
    # ORCH-2288, line 1 (the confirming check's first part): a row may admit
    # the holdout and deny another class, and its entries are judged all the
    # same — the records are read for every call that carries a caller key.
    # A call with no caller key reads none, byte for byte the base's answer.
    if records is None and getattr(inv, "caller_key", ""):
        records = _porcelain_records(root)
    # ORCH-2453: the records are laid to the printed lines by their paths,
    # never by their place. Every line of the printed listing kept whole in
    # ``printed`` — the held entries among them — has its paths read from
    # the path field (one field, or the two round `` -> `` for a rename or
    # a copy, the new one first as the record holds them; a field in
    # double quotes read by git's C quoting; the trailing slash stripped as
    # the helper strips it; ``.factory/`` in front) and is laid to the
    # record that holds exactly those paths. The laying is counted: as
    # many lines of one path as the second listing holds records of that
    # path, each line to a record of its own and no record taken by two
    # lines — two entries of one path in one state are no mismatch (a
    # staged deletion whose file is kept, ORCH-2497). A field is read by
    # the ASCII blank alone (ORCH-2498, ORCH-2491): the path field is
    # taken as git wrote it, nothing of a name stripped away, and the
    # pattern's plain field ends at an ASCII blank — a blank outside ASCII
    # inside, before or behind a raw name is part of the name. Where a
    # field cannot be read, no record of the line's paths is left, or the
    # second listing holds another number of records than the printed
    # listing's lines, the laying is given up (the empty list) and the
    # alignment check below answers closed, as the base does where the
    # numbers disagree.
    if records is not None:
        import re

        shaped = re.compile(
            r'(?:"((?:[^"\\]|\\.)*)"|([^\x00-\x20\x7f"\\]+))'
            r'(?: -> (?:"((?:[^"\\]|\\.)*)"|([^\x00-\x20\x7f"\\]+)))?\Z')
        own: dict[tuple, list] = {}
        for record in records:
            own.setdefault(tuple(record), []).append(record)
        laid: list = []
        for line in printed:
            found = shaped.fullmatch(_porcelain_path(line))
            paths: list[str] | None = [] if found else None
            for quoted, plain in (
                    ((found.group(1), found.group(2)),
                     (found.group(3), found.group(4)))
                    if found else ()):
                if quoted is None and plain is None:
                    continue
                if quoted is None:
                    paths.append(".factory/" + plain.rstrip("/"))
                    continue
                try:
                    # git's C quoting: the escapes \a \b \f \n \r \t \v,
                    # \" and \\, and every byte above 127 as \NNN
                    paths.append(".factory/" + (
                        quoted.encode("utf-8", "surrogateescape")
                        .decode("unicode_escape")
                        .encode("latin-1")
                        .decode("utf-8", "surrogateescape")).rstrip("/"))
                except (UnicodeError, ValueError):
                    paths = None
                    break
            pool = (own.get(tuple(reversed(paths)))
                    if paths is not None else None)
            laid.append(pool.pop(0) if pool else None)
        records = (laid if len(records) == len(printed)
                   and None not in laid else [])
    # the held-back entries are gone from ``lines``: the laid records are
    # cut by the same indices, so one record answers one line still (the
    # base's own alignment condition decides: a listing that disagrees is
    # degraded as the base degrades it)
    if keep is not None and records is not None and len(records) == total:
        records = [records[i] for i in keep]
    # Fail closed (the pass's (G2), the residual check's part 1): the
    # printed listing and the -z stream answer one record a line, laid by
    # the paths above; where the listings disagree in any way the laying
    # cannot pair, no entry is judged by the wrong record — a keyed caller
    # the holdout admits reads no name either (ORCH-2480, below), and the
    # count is of entries.
    aligned = records is not None and len(records) == len(lines)
    shown: list[str] = []
    walled: list[str] = []
    # ORCH-2288, line 1: beside the holdout's own fold (which answers as it
    # landed), each ENTRY whose record names a file of a class the caller's
    # row denies is folded — the one judgment asked
    # (:func:`artifacts.fold_denied` over each record's path), the count of
    # entries, the walls' word. Every aligned entry the holdout's own fold
    # has not walled is a candidate: for a caller whose row admits the
    # holdout that is every aligned entry, holdout ones included, which the
    # judgment keeps where their class is not denied. A caller whose row
    # denies none of the records' classes, and a call with no caller key,
    # reads the base's line byte for byte. Of a record's classes the tool's
    # own store is set aside (ORCH-2353): where every class of the record
    # the caller's row denies is one every row of the shipped wall table
    # denies, the entry is shown as the base shows it.
    candidates: list[_FoldRecord] = []
    if aligned and getattr(inv, "caller_key", ""):
        for index, line in enumerate(lines):
            if fold and any(resolves_behind_holdout(root, path)
                            for path in records[index]):
                continue
            for path in records[index]:
                candidates.append(_FoldRecord(path, index))
    denied: set[int] = set()
    class_words: list[str] = []
    if candidates:
        from .artifacts import fold_denied, uncommitted_class_word

        _kept, buckets = fold_denied(root, candidates, inv, keep_own_store=True)
        denied = {rec.entry for _cls, items in buckets for rec in items}
        class_words = [
            uncommitted_class_word(cls, len({rec.entry for rec in items}))
            for cls, items in buckets
        ]
    # ORCH-2480: where the two listings could not be laid, a call that
    # carries a caller key and whose row admits the holdout reads no entry
    # by name either — every entry goes to the walls' word that names no
    # class (:func:`artifacts.uncommitted_class_word` with no class, the
    # answer the fold already gives where it holds a key and cannot judge,
    # ORCH-2289), the count of the entries left behind the hold-back. A
    # call with no caller key reads the base's line, as before, and a
    # caller whose row denies the holdout reads the closed answer the
    # alignment check above already gives.
    if not aligned and not fold and getattr(inv, "caller_key", ""):
        from .artifacts import uncommitted_class_word

        denied.update(range(len(lines)))
        class_words = [uncommitted_class_word("", len(lines))]
    for index, line in enumerate(lines):
        entry = line.strip()
        if fold and (not aligned or any(resolves_behind_holdout(root, path)
                                        for path in records[index])):
            walled.append(entry)
        elif index not in denied:
            shown.append(entry)
    detail = ", ".join(shown[:5])
    # ORCH-184: a typed settlement commits its own record, so where the
    # only change is decision records the remedy is the repair alone — no
    # command is half way through.
    only_decisions = all(
        _porcelain_path(line).startswith("cycles/")
        and "/decisions/" in _porcelain_path(line)
        for line in lines
    )
    remedy = ("/vsdd-factory:status --fix" if only_decisions else
              "/vsdd-factory:status --fix, or finish the command that stopped midway")
    text = f"the state directory holds uncommitted changes: {detail}"
    if walled:
        word = (f"{len(walled)} path(s) inside the holdout wall hold "
                "uncommitted changes; the product-owner runs: vsdd status")
        text = f"{text}. {word}" if shown else word
    # ORCH-2288, line 1: the walls' words for the entries of a denied class
    # stand beside the base's line and the holdout's own word, whose shape
    # this line keeps byte for byte; where every entry is folded the class
    # word stands alone.
    if class_words:
        word = ". ".join(class_words)
        text = f"{text}. {word}" if (shown or walled) else word
    return [
        _problem(
            "uncommitted_state",
            text,
            f"run {remedy}",
        )
    ]


def _porcelain_records(root) -> list[list[str]]:
    """The project-relative paths each entry of the state worktree's
    `git status --porcelain=v1 -z` names, the stream parsed as
    :func:`artifacts.changed_paths` parses it: records NUL-separated, names
    never C-quoted, an R or C record — in EITHER column of the XY flag, a
    worktree rename's among them (git writes `XY new\\0old\\0` where the Y
    column is R too, the pass's second check on ORCH-1291) — followed by
    the original path it is paired with. One record answers one porcelain
    line, in the same order (measured: the two listings of one state agree
    entry for entry)."""
    from .gitrun import git

    raw = git(root / ".factory", "status", "--porcelain=v1", "-z",
              check=True, timeout=CHECK_SECONDS)
    records = raw.split("\0")
    out: list[list[str]] = []
    index = 0
    while index < len(records):
        record = records[index]
        index += 1
        if not record:
            continue
        flag, name = record[:2], record[3:].rstrip("/")
        paths = [".factory/" + name]
        if ((flag[0] in ("R", "C") or flag[1] in ("R", "C"))
                and index < len(records)):
            # the paired original path follows each R or C record, whichever
            # column holds the letter
            paths.append(".factory/" + records[index].rstrip("/"))
            index += 1
        out.append(paths)
    return out


def _porcelain_path(line: str) -> str:
    """The path of one ``git status --porcelain`` line: the XY field, one
    space, then the path."""
    return line[3:] if len(line) > 3 else line.lstrip()


def _lost_claim_held(root, lines: list[str]) -> frozenset[str]:
    """ORCH-2393: of the porcelain ``lines``, the state-relative paths the
    flush's own lost-claim selection holds back
    (``state/commits.py::`` ``_lost_claim_paths``, read, not changed — the
    same selection the repair ``vsdd status --fix`` runs behind). Empty
    unless team use is on and a lost claim's covers hold a never-committed
    path, so a world with no loss standing reads this check byte for byte
    as the base does. A selection that stood down (a corrupt flush row, a
    git that cannot answer) holds nothing back, as the flush commits.

    A porcelain entry whose path ends with a slash — git prints an
    untracked folder alone where no commit of the state branch holds a file
    of it: a story's demo folder is always new for its story, and
    ``cycles/<cycle>/red`` is new at the cycle's first red record — is
    judged by the files that the flush's own reader
    (:func:`vsdd.state.artifacts.changed_paths`, the ``-uall`` reading
    ``commits._flush_locked`` itself starts from, read, not changed) names
    under that folder. The folder is held, and left to the ``claim_lost``
    line, when the reader names at least one file under it and every such
    file is in the selection's held set; a folder that also holds a file
    the selection does not hold keeps its line whole, as git prints it — no
    entry is split, expanded or worded anew, and no name of the reader's is
    printed in any line or handed to the fold. An entry under which the
    reader names no file is never held (a folder's name that git prints
    quoted does not match the reader's unquoted names, and ``every file``
    of an empty list would hold such an entry back); a name of the reader's
    that itself ends with a slash is a nested repository, which the flush
    refuses under ``nested_repository``, so a folder that holds one is
    never held. The reader is asked only where a folder entry stands and a
    loss stands (team use on and the flush row's lost list not empty); a
    reader that cannot answer holds nothing back in that call, no folder
    and no full record: the check answers as the base answers, and raises
    nowhere it does not. A flush row that cannot answer stands the whole
    selection down for the call, so nothing at all is held back, the
    entries git spelled in full among them, as the flush commits: the
    check answers as the base answers, and raises nowhere it does not."""
    from .artifacts import changed_paths
    from .claims import team_on
    from .claims_sync import flush_row as claims_flush_row
    from .commits import _lost_claim_paths
    from .gitrun import GitError
    from .store import StoreCorrupt

    changed = [".factory/" + _porcelain_path(line) for line in lines]
    folders = [rel[len(".factory/"):] for rel in changed if rel.endswith("/")]
    if not folders:
        held, _fault = _lost_claim_paths(root, root / ".factory", changed)
        return frozenset(held)
    # A folder entry stands: the selection's own first two questions are
    # asked here, before the reader, so a status with no loss standing
    # makes no call the mark does not make and a fault of the row's holds
    # nothing back.
    try:
        if not team_on(root):
            return frozenset()
        if not (claims_flush_row(root).get("lost") or []):
            return frozenset()
    except StoreCorrupt:
        return frozenset()
    try:
        reader = changed_paths(root)
    except GitError:  # a reader that cannot answer holds no folder back
        return frozenset()
    under: dict[str, list[str]] = {}
    nested: set[str] = set()
    for rel in reader:
        name = rel[len(".factory/"):]
        for folder in folders:
            if name.startswith(folder):
                if name.endswith("/"):
                    nested.add(folder)
                    break
                under.setdefault(folder, []).append(name)
                break
    ask = [rel for rel in changed if not rel.endswith("/")]
    for names in under.values():
        ask.extend(".factory/" + name for name in names)
    held, _fault = _lost_claim_paths(root, root / ".factory", ask)
    out = set(held)
    for folder in folders:
        names = under.get(folder) or []
        if not names or folder in nested:
            continue  # the reader names no file under it: never held
        if all(name in held for name in names):
            out.add(folder)
    return frozenset(out)


def _check_unpushed(root, obj, inv) -> list[dict]:  # noqa: ARG001
    from .gitrun import GitError, git

    try:
        ahead = git(
            root / ".factory",
            "rev-list",
            "--count",
            "@{upstream}..HEAD",
            check=True,
            timeout=CHECK_SECONDS,
        ).strip()
    except GitError as exc:
        message = f"{exc} {getattr(exc, 'stderr', '')}".strip()
        if "no upstream" in message:
            return []  # no upstream: nothing is unpushed, and that is clean
        return [
            _problem(
                "check_failed",
                f"the unpushed check could not run: {message}",
                "fix what it names, then run vsdd status again",
            )
        ]
    if not ahead.isdigit() or int(ahead) == 0:
        return []
    return [
        _problem(
            "unpushed_state",
            f"the state branch holds {int(ahead)} commit(s) the remote lacks",
            "the next checkpoint pushes; a person can push from their own terminal",
        )
    ]


def _check_lock(root, obj, inv) -> list[dict]:  # noqa: ARG001
    found: list[dict] = []
    for entry in obj.get("locks", []):
        if entry.get("stale"):
            found.append(
                _problem(
                    "lock_stale",
                    f"the run lock on {entry.get('scope', '')} is stale: run {entry.get('run', '')} "
                    f"last seen {entry.get('seen', '')} in session {entry.get('session', '')}",
                    "/vsdd-factory:status --fix releases it; vsdd lock release is the terminal form",
                )
            )
    return found


#: The fix the ``jobs_running`` line carries for the records of kind
#: ``product`` — the base's, byte for byte: a product a session started is
#: stopped exactly as today.
_PRODUCT_JOBS_FIX = "vsdd env stop ends them; vsdd status --fix prunes the records"

#: The fix for the records of kind ``job`` (ORCH-2328 with
#: co-final-product-451-r2-C1-3, the ruled way and no signal): ``env stop``
#: ends records of kind ``product`` only — a release's detached job worker
#: is a record of kind ``job`` — so the line names what the code does, each
#: part played through the real launcher on the base f19edc82 (2026-12-11):
#: the command typed again joins the same job (the same record, the same
#: pid); the worker ends when its work ends or its limit passes (the
#: record's ``limit_seconds``); and ``vsdd status --fix`` prunes the
#: records.
_JOB_RECORDS_FIX = ("the command typed again joins the same job; the worker ends "
                    "when its work ends or its limit passes; vsdd status --fix "
                    "prunes the records")


def _check_jobs(root, obj, inv) -> list[dict]:  # noqa: ARG001
    from ..gates.jobs import list_jobs

    running = [job for job in list_jobs(root) if str(job.get("state", "")) == "running"]
    if not running:
        return []
    job_rows = [job for job in running if str(job.get("kind", "")) == "job"]
    # every other record is the product side's: a kind the store names
    # besides these two is told the base's line, as it was
    product_rows = [job for job in running if str(job.get("kind", "")) != "job"]
    found: list[dict] = []
    for rows, fix in ((product_rows, _PRODUCT_JOBS_FIX), (job_rows, _JOB_RECORDS_FIX)):
        if not rows:
            continue
        names = ", ".join(str(job.get("key", "")) for job in rows[:5])
        found.append(
            _problem(
                "jobs_running",
                f"{len(rows)} job(s) are recorded as running: {names}",
                fix,
            )
        )
    return found


def _check_spikes(root, obj, inv) -> list[dict]:
    from ..project import main_checkout
    from .artifacts import behind_holdout, reads_holdout
    from .spikes import spikes_list, worktree_rel

    root_path = Path(root)
    found: list[dict] = []
    unreadable: list[str] = []
    for entry in spikes_list(root_path, open_only=True, named_only=True,
                             unreadable=unreadable):
        name = str(entry.get("name", "") or entry.get("id", ""))
        if not name:
            continue
        path = root_path / worktree_rel(name)
        if path.is_dir():
            continue
        if main_checkout(path) is not None:
            continue
        found.append(
            _problem(
                "spike_worktree_missing",
                f"the open spike {name} has no worktree at {worktree_rel(name)}",
                "vsdd spike close " + name,
            )
        )
    # ORCH-1383: the walled place's ask refused — the raise 3.11 to 3.13
    # answers where a folder cannot be entered — and the status manufactured
    # two problem lines of its own, the interpreter's error with the place
    # inside the holdout. The reader asks without raising and names the
    # folder once; by the same fold as the two printers (ORCH-1291) a caller
    # the wall does not admit reads the wall's word alone: no place, no
    # interpreter's error, no absolute path.
    for folder in unreadable:
        if behind_holdout(folder) and not reads_holdout(inv):
            found.append(
                _problem(
                    "spikes_unreadable",
                    "1 place inside the holdout wall cannot be read; the "
                    "product-owner runs: vsdd status",
                    "the product-owner gives the folder read and search "
                    "permission again, then runs vsdd status again",
                )
            )
        else:
            found.append(
                _problem(
                    "spikes_unreadable",
                    f"{folder} cannot be entered; the walled spikes are "
                    "not checked",
                    "give the folder read and search permission again, "
                    "then run vsdd status again",
                )
            )
    return found


def _check_caps(root, obj, inv) -> list[dict]:  # noqa: ARG001
    """A record file past the byte limit its ``[caps]`` row sets, and the
    count of the files waived past their kind's cap (plan 3.3;
    commands/status.md "reports a waived cap file count"). A ``[caps]`` row's
    key is an artifact kind, not a file: the files of a kind are the
    registry's business, never a path spelled here (finding WR-status-6)."""
    from ..config import _artifact_caps, load
    from .artifacts import glob_regex, kind_of, registry, tree_rels

    config = load(root / ".factory" / "factory.toml")
    data = getattr(config, "data", config)
    caps = data.get("caps") if isinstance(data, dict) else {}
    if not isinstance(caps, dict):
        caps = {}
    known = _artifact_caps()
    raised = {
        str(key): int(value)
        for key, value in caps.items()
        if key != "waived" and key in known and isinstance(value, int) and value > 0
    }
    waived = [str(pattern) for pattern in (caps.get("waived") or []) if str(pattern).strip()]
    if not raised and not waived:
        return []
    kinds = registry().kinds
    found: list[dict] = []
    waived_count = 0
    for rel in tree_rels(root):
        kind_name = kind_of(rel)
        if kind_name is None or kind_name == "_unknown":
            continue
        kind = kinds.get(kind_name)
        default = kind.max_bytes if kind is not None else None
        try:
            size = (Path(root) / rel).stat().st_size
        except OSError:
            continue
        inside_state = rel[len(".factory/") :] if rel.startswith(".factory/") else rel
        is_waived = any(
            glob_regex(pattern).fullmatch(rel) or glob_regex(pattern).fullmatch(inside_state)
            for pattern in waived
        )
        if is_waived:
            if default is not None and size > default:
                waived_count += 1
            continue
        if kind_name in raised and size > raised[kind_name]:
            found.append(
                _problem(
                    "cap_raised",
                    f"{rel} is {size} bytes; its [caps] row allows {raised[kind_name]}",
                    "vsdd checkpoint archives it; retire records the work is done with",
                )
            )
    if waived_count:
        found.append(
            _problem(
                "cap_waived",
                f"{waived_count} file(s) ride waived past their kind's cap",
                "shrink the files, or drop the waiver from [caps] once they fit",
            )
        )
    return found


def _check_unclassed(root, obj, inv) -> list[dict]:  # noqa: ARG001
    from ..config import load
    from .detection import unclassed_person_files

    config = load(root / ".factory" / "factory.toml")
    # The release writes the change log and the configured version files
    # itself (ORCH-638): the rule's one home is
    # detection.unclassed_person_files, which the doctor's and ``init``'s
    # path-classes check read too, so status and doctor agree.
    files = unclassed_person_files(root, config)
    if not files:
        return []
    detail = ", ".join(str(item) for item in files[:5])
    return [
        _problem(
            "unclassed_files",
            f"{len(files)} tracked file(s) fall in no path class: {detail}",
            "extend the [paths] classes in .factory/factory.toml, or waive the files",
        )
    ]


def _check_counts(root, obj, inv) -> list[dict]:  # noqa: ARG001
    """The deferred-work register over its ``max_files`` — the same bound the
    artifact registry's ``register_limit`` enforces, read from the registry
    row, never a retyped constant (finding WR-status-6); strict ``>``, like
    ``register_limit``."""
    from .artifacts import registry
    from .registers import defer_list

    kind = registry().kinds.get("deferred-item")
    limit = kind.max_files if kind is not None else None
    if not limit:
        return []
    answer = defer_list(root)
    entries = answer.get("entries", []) if isinstance(answer, dict) else []
    if len(entries) <= limit:
        return []
    return [
        _problem(
            "deferred_many",
            f"the deferred-work register holds {len(entries)} entries",
            "vsdd defer list, then retire or take the ones the work is past",
        )
    ]


def _check_commands(root, obj, inv) -> list[dict]:  # noqa: ARG001
    """ORCH-181: the problem names every unset ``[commands]`` key a
    recovered toolchain line exists for — through the one reader, so a line
    the apply would refuse prints nothing — and its fix prints the
    ``vsdd config set`` commands for those keys; where no recovered line
    exists its words stay the placeholders they were."""
    from .toolchain import commands_problem

    found = commands_problem(root)
    return [found] if found else []


def _check_toolchain(root, obj, inv) -> list[dict]:  # noqa: ARG001
    """ORCH-199: a toolchain file the apply would refuse is a problem of
    status — the reason (the key and the keys that exist, D9's whole-file
    word), the file, and the person's ``vsdd config set`` commands for the
    lines that are valid. A file that is absent, that does not parse, or
    that the apply would take is silent here. R3-C1-1, way (b): an empty
    repository's file that supplies less than the minimum is a problem of
    status too — the same report ``vsdd validate`` and the spec gate's
    S-VALID carry, and never a flush's refusal of the file."""
    from .toolchain import (
        TOOLCHAIN_REL,
        green_minimum_refusal as _green,
        toolchain_problem,
    )
    problems = []
    found = toolchain_problem(root)
    if found:
        problems.append(found)
    green = _green(root)
    if green:
        problems.append(_problem(
            "toolchain_green_refused",
            green,
            f"state what an empty repository needs in {TOOLCHAIN_REL} — "
            "[commands].test, [commands].test_report and a [paths].tests "
            "glob — or set the keys in .factory/factory.toml by hand",
        ))
    return problems


def _hub_release_head(root) -> str | None:
    """The hub head, read exactly as ``decisions.decision_status`` reads it
    (RESOLUTIONS-hub.md P2: ``head_of(hub_heads(...))``, through the public
    readers): ``None`` when the project is no hub or its configuration does
    not load — the caller takes the ref's statements then. A member whose
    head cannot be measured answers the empty head, and the release check
    prints nothing there: the member's own line names the step that works.
    :func:`decisions._release_hub_head` answers the empty head as every
    digest's other, so the decision reads stale, never approved."""
    from ..config import ConfigError, load
    from ..hub import HubError, is_hub
    from .gitrun import GitError

    try:
        config = load(Path(root) / ".factory" / "factory.toml")
    except (ConfigError, OSError):
        return None
    if not is_hub(config):
        return None
    try:
        from .hub import head_of, hub_heads

        return head_of(hub_heads(root, config))
    except (HubError, ConfigError, GitError):  # RH P2.1, P1: exactly these
        return ""


def _check_release(root, obj, inv) -> list[dict]:  # noqa: ARG001
    """ORCH-1362: a ``release`` decision that reads stale is a problem line
    with its remedy — the commit the cycle was verified at (the record's
    ``digest``) and, at a hub, the hub head the decision is measured by
    (RESOLUTIONS-hub.md P2, read as :func:`decisions.decision_status` reads
    it) or, single project, the record's ``ref`` with the commit it names
    now (:func:`digests.release_digest` of it) — then the step the route
    names: ``run /vsdd-factory:verify``, which verifies the cycle again and
    opens the decision anew.

    The check answers only where the step it names is the status's own next
    step: the object the report hands it holds a ``next`` whose kind is
    ``workflow`` and whose command is ``verify``. In every other world —
    another step, or none — it answers nothing for the decision, for the
    route's line and the other problems name what comes first
    (test_the_check_answers_only_where_verify_is_the_next_step; the played
    worlds pin the route beside the line:
    test_a_played_stale_decision_in_local_delivery_is_a_problem_line). At a
    hub whose head cannot be measured it prints nothing: the member's own
    line names the step that works
    (test_the_unmeasured_hub_is_silent_where_verify_is_the_next_step — the
    played hub tests hold the world's silence by the (N2) gate, the object
    they hand the checks, and this unit-weight test reaches the branch
    itself).

    The line names a decision of an open cycle only: the remedy is verify
    and verify takes an open cycle (the precondition ``picked_cycle_open``),
    while a released and closed cycle's decision reads stale for ever after
    the next commit on the branch — its line named a step the product
    refuses (measured through the real dispatcher on this round's base;
    test_a_closed_cycles_release_decision_prints_no_stale_line). The check
    reads only what it judges: the candidate cycles are taken from the
    release records' file names (the landed kind door's naming rule,
    WR-team-records-1), each candidate's own cycle record is read, and no
    record of another cycle is parsed, so a record of another kind that
    does not parse cannot take this check down
    (test_the_release_check_reads_release_records_only), and neither can a
    cycle record nor a release record of a cycle the check names never
    (test_the_release_check_skips_records_of_other_cycles). The body's kind
    is the check's own to trust (test_only_a_release_record_is_named).
    Which decision reads stale is the one read every reader shares,
    :func:`decisions.decision_status`; a ref git cannot resolve reads
    ``names no commit`` with the reader's code, the close's hold line's
    form (surveys.verify._binding_slip)
    (test_a_ref_git_cannot_resolve_reads_the_degraded_line), and at a hub
    whose head is measured the line names the hub head
    (test_a_hub_names_the_hub_head).

    With two cycles open the walk serves the hotfix first and the step
    carries its id in ``args.cycle`` (:func:`routes.second_cycle`): the
    line is then that cycle's alone, and its step names it —
    ``run /vsdd-factory:verify cycle=<id>`` — for the bare command typed
    as the line used to print it takes the open cycle that is no hotfix
    (:func:`surveys.pick_cycle`), which is not always the cycle the line
    spoke of (ORCH-2260, measured through the real dispatcher:
    test_two_open_cycles_the_line_names_the_cycle_the_step_takes). The
    step is the slash workflow, whose arguments are ``key=value`` words:
    the verifier takes ``cycle=<id>`` and refuses any other word before
    its first step (rewrite/spec/workflows/verify.md, "Any other word is
    refused"; the flag spelling ``--cycle <id>`` is the clerk's
    ``vsdd survey verify`` form, not the slash step's)."""
    from .cycles import cycle_read
    from .decisions import (_cycle_names, _decisions_dir, decision_status,
                            decisions_list)
    from .digests import release_digest
    from .store import StoreRefused

    found: list[dict] = []
    # (N2): the line is printed only where the step it names is the
    # status's own next step; in every other world the route's line and the
    # other problems name what comes first, and the check answers nothing
    # for the decision.
    step = obj.get("next") if isinstance(obj, dict) else None
    if not (isinstance(step, dict) and step.get("kind") == "workflow"
            and step.get("command") == "verify"):
        return found
    # ORCH-2260: with two cycles open the walk serves the hotfix first and
    # every workflow answer carries its id in args.cycle
    # (routes.second_cycle, Row 5; measured through the real dispatcher in
    # the round's played test). The step takes that cycle, so the line is
    # that cycle's alone and names it: typed as printed, the bare command
    # takes the open cycle that is no hotfix (surveys.pick_cycle), which is
    # not always the one the line speaks of. A step that names no cycle
    # takes the walk's one cycle, and every stale decision is named, as
    # before.
    takes = ""
    step_args = step.get("args")
    if isinstance(step_args, dict):
        takes = str(step_args.get("cycle", "") or "")
    named_step = (f"run /vsdd-factory:verify cycle={takes}" if takes
                  else "run /vsdd-factory:verify")
    # The check reads only what it judges (T3): the candidates come from
    # the release records' file names — the kind door's naming rule — and
    # each candidate's own cycle record is read; no record of another
    # cycle is parsed, and cycles_open is never taken over every cycle.
    judged: list[tuple[str, str, dict]] = []
    for name in _cycle_names(root):
        directory = _decisions_dir(root, name)
        if not directory.is_dir():
            continue
        wanted = any(
            (stem := path.name[: -len(".json")]) == "release"
            or stem.startswith("release.")
            for path in sorted(directory.glob("*.json")))
        if not wanted:
            continue
        own = cycle_read(root, name)
        if own is None or own.get("closed"):
            continue
        listed = decisions_list(root, cycle=name, kind="release")
        judged.extend((name, one, record) for one, record in listed)
    for name, qualified, record in judged:
        if takes and name != takes:
            # the step takes another cycle: the walk's rows run for that
            # one first, and this decision's line prints when the walk
            # serves its own cycle — the route's line and the other
            # problems name what comes first
            continue
        if record.get("kind") != "release":
            continue
        if decision_status(root, qualified) != "stale":
            continue
        verified = str(record.get("digest", "") or "")
        head = _hub_release_head(root)
        if head is not None and not head:
            # a hub whose head cannot be measured: the member's own line
            # names the step that works, and this check prints nothing
            continue
        if head is not None:
            found.append(
                _problem(
                    "release_decision_stale",
                    f"the release decision is stale: the hub head is "
                    f"{head[:12]}, the cycle was verified "
                    f"at {verified[:12]}: {named_step}",
                    f"{named_step}: it verifies the cycle again "
                    "and opens the release decision anew at the hub head",
                )
            )
            continue
        ref = str(record.get("ref", "") or "")
        try:
            named = release_digest(root, ref)
            why = ""
        except StoreRefused as exc:
            named, why = "", f" ({exc.code})"
        found.append(
            _problem(
                "release_decision_stale",
                f"the release decision is stale: {ref} names "
                f"{named[:12] or 'no commit'}{why}, the cycle was verified "
                f"at {verified[:12]}: {named_step}",
                f"{named_step}: it verifies the cycle again and "
                "opens the release decision anew at what the ref names",
            )
        )
    return found


# ------------------------------------------------------------- the briefing ---


def brief(obj: dict, session_id: str) -> list[tuple[str, str]]:
    """The core lines of the briefing, each tagged with its slot (plan 3.1)."""
    lines: list[tuple[str, str]] = []
    _brief_project(obj, lines)
    _brief_waiting(obj, lines)
    _brief_running(obj, session_id, lines)
    _brief_driver(obj, session_id, lines)
    _brief_next(obj, lines)
    if obj.get("spikes"):
        lines.append(("spikes", "Named spikes open: " + ", ".join(obj["spikes"])))
    for note in obj.get("notes", [])[-2:]:
        # the newest two (notes_list is oldest first, the newest kept last)
        lines.append(("notes", f"Note: {note.get('text', '')}"))
    # the problem lines are the renderer's (status_report.render): they are
    # built after every section's brief ran, so a brief fault is in them
    # (finding WR-status-C1-3)
    lines.append(("full", "Full report: /vsdd-factory:status"))
    return lines


def _brief_project(obj: dict, lines: list[tuple[str, str]]) -> None:
    cycle = obj.get("cycle")
    if cycle:
        head = f"vsdd-factory: {obj.get('project', '')}. Cycle {cycle.get('id', '')} ({cycle.get('kind', '')})."
        lines.append(("project", head))
        lines.extend(("position", text) for text in _position(obj, cycle))
    else:
        lines.append(("project", f"vsdd-factory: {obj.get('project', '')}. No cycle is open."))
    for other in obj.get("others", []):
        # the first character only: capitalize() would lowercase the rest of
        # the line, identifiers included (finding WR-status-2)
        lines.append(("position", other[:1].upper() + other[1:]))


def _position(obj: dict, cycle: dict) -> list[str]:
    units: dict[str, str] = cycle.get("units") or {}
    parts: list[str] = []
    wave = cycle.get("wave")
    if wave:
        parts.append(
            f"Build: wave {wave.get('id', '')}, {wave.get('delivered', 0)} of "
            f"{wave.get('stories', 0)} stories delivered, {wave.get('blocked', 0)} blocked."
        )
    tail = []
    spec = units.get("spec", "")
    plan = units.get("plan", "")
    if str(cycle.get("kind", "")) in ("maintenance", "hotfix"):
        # ORCH-303: a cycle of these kinds is cut from its tag and owes no
        # specification or plan; the position says nothing of them.
        pass
    elif wave:
        if spec == "closed" and plan == "closed":
            tail.append("Specification and plan are closed.")
    elif spec != "closed":
        parts.append("Specification is open.")
    elif plan != "closed":
        parts.append("The plan is open.")
    else:
        parts.append("Specification and plan are closed.")
    for name, state in sorted(units.items()):
        if name in ("spec", "plan") or state not in ("open", "blocked", "failed"):
            continue
        tail.append(f"{name.capitalize()} is {state}.")
    queued = obj.get("requests_queued", 0)
    if queued:
        tail.append(
            f"{queued} change request waits for the cycle to close."
            if queued == 1
            else f"{queued} change requests wait for the cycle to close."
        )
    text = " ".join(parts)
    if tail:
        text = text + " " + " ".join(tail)
    return [text]


def _brief_waiting(obj: dict, lines: list[tuple[str, str]]) -> None:
    decisions = list(obj.get("decisions", []))
    if not decisions:
        return
    more = int(obj.get("decisions_more", 0))
    count = len(decisions) + more
    listed = decisions[:3]
    names = "; ".join(f"{row.get('id', '')}  {row.get('question', '')}" for row in listed)
    if len(decisions) > len(listed) or more:
        hidden = len(decisions) - len(listed) + more
        names += f"; …and {hidden} more"
    lines.append(("waiting", f"Waiting on you ({count}): {names}"))
    for row in listed:
        lines.append(
            (
                "waiting",
                f"  Read {row.get('packet', '')}, then /vsdd-factory:decide {row.get('id', '')} <choice>",
            )
        )


def _brief_running(obj: dict, session_id: str, lines: list[tuple[str, str]]) -> None:
    running = obj.get("running")
    if not running:
        return
    started = str(running.get("started", ""))
    clock = started[11:16] if len(started) >= 16 else started
    # an empty subject leaves no stray double space (finding WR-status-13)
    what = " ".join(part for part in (str(running.get("workflow", "")), str(running.get("subject", ""))) if part)
    line = f"Running: {what}, started {clock}"
    if session_id and running.get("session", "") == session_id:
        line += " in this session"
    line += ". Do not start it again."
    lines.append(("running", line))


_DRIVER_TAIL = (
    "at a decision for a person run `vsdd driver pause <id>` and stop; at done, "
    "or after two runs with no progress, run `vsdd driver off`."
)
_DRIVER_WITH_RUN = (
    "The driver is active. When the running workflow returns, start the command "
    "in `next` with the Workflow tool and repeat; " + _DRIVER_TAIL
)
_DRIVER_WITHOUT_RUN = (
    "Start the command in `next` with the Workflow tool and repeat; " + _DRIVER_TAIL
)


def _brief_driver(obj: dict, session_id: str, lines: list[tuple[str, str]]) -> None:
    """The driver line whenever the flag names this session, with or
    without a live run (D7)."""
    driver = obj.get("driver") or {}
    if driver.get("state", "off") == "off" or driver.get("session", "") != session_id:
        return
    if driver.get("state") == "paused":
        lines.append(
            (
                "driver",
                f"The driver is paused at {driver.get('at') or '<a decision>'}. "
                "When that decision is settled, resume the driver loop.",
            )
        )
        return
    lines.append(("driver", _DRIVER_WITH_RUN if obj.get("running") else _DRIVER_WITHOUT_RUN))


def _brief_next(obj: dict, lines: list[tuple[str, str]]) -> None:
    nxt = obj.get("next") or {}
    kind = str(nxt.get("kind", ""))
    if kind == "workflow":
        # the route's command is the bare workflow name ("wave"); the plugin's
        # command is namespaced (finding WR-status-3): /vsdd-factory:wave
        command = str(nxt.get("command", "")).lstrip("/")
        prefix = "vsdd-factory:"
        if command.startswith(prefix):
            command = command[len(prefix) :]
        rendered = f"/vsdd-factory:{command}"
    elif kind == "human":
        rendered = str((nxt.get("args") or {}).get("reason", ""))
    else:
        rendered = "the work is done"
    if len(rendered) > 200:
        rendered = rendered[:199] + "…"
    lines.append(("next", f"Next: {rendered}"))
