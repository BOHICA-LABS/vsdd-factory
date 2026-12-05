"""The hand commits of a target branch: the commits on its first-parent
line that no delivery and no release recorded (plan
widen/wave-6/hand-commits-1.md 3; [[topic:team-delivery]], "Commits made
by hand"; the definition is [[table:team-delivery-checks]]'s head).

Everything here reads; only the patch files ``hand.<12>.patch`` and the
two records ``noticed.json`` and ``refused.json`` beside the ``_hand``
evidence are written, each one rename (5.2, 5.3). Every public function
but four answers through its 5.1 edge and never raises — ``listing``
answers ``unmeasured``, ``packet`` and ``changelog`` the one fault line,
``review_items`` ``(None, why)``, ``unit_items`` ``[]``,
``failure_line`` ``hand commits: not measurable: <why>``. The four:
``entry`` raises (:class:`GitError`, and :class:`ConfigError` when the
project's configuration cannot be read), ``noticed`` raises on a record
that does not read (``StoreCorrupt``; its callers wrap it),
``target_branch`` raises ``ValueError`` for a hotfix id that spells no
version, and ``refuse`` raises ``StoreError`` and ``OSError`` when the
note cannot be written — a gate must learn that its refusal was not
noted (a departure from plan 3.1's never-raises table, carried to
hand-commits part 2, whose gates call it) — the rows of 3.1, each in
its docstring. The states of a listing:

- ``listed`` — measured; ``commits`` holds the entries, oldest first, at
  most :data:`LISTED`, and ``more`` counts the rest;
- ``off`` — no remote for the branch, or no cycle; nothing measured;
- ``rewritten`` — the start the last perimeter covered is no ancestor of
  the head in hand (M-REWRITTEN);
- ``unmeasured`` — git cannot answer (M-SHALLOW or git's own line), or a
  record does not read (the file and the key named).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from ..config import ConfigError
from .digests import COMMIT_ID_RE
from .gitrun import GitError, git
from .store import StoreError, root_of

__all__: list[str] = []

#: The review item of one hand commit (RT P1): ``hand:`` and the id's
#: first 12 hex. :func:`item` spells it; a script builds the same string.
ITEM = re.compile(r"hand:[0-9a-f]{12}")

#: The commit id grammar of every recorded id (RT P1): 40 or 64 lowercase
#: hex — the digests' own reader, never a restatement. Any other value in a
#: record is ``unmeasured``. Read with :meth:`~re.Pattern.fullmatch`.
ID = COMMIT_ID_RE

#: The commits of a range beyond this many are not listed; ``more`` counts
#: them, and the one item :data:`MORE` stands for them.
LISTED = 50

#: The one item for the commits beyond the 50 listed (RT P1): no reviewer
#: can mark it, so such a range runs to the cap and opens ``finding``.
MORE = "hand:more"

#: The workflows whose shipped script shows the items (RT P2; the ruling
#: that opened ``verify.js`` to team-delivery's B6).
PRESENTED = ("story", "wave", "verify")

#: The subject's cap (3.1) and the files' cap per path class (3.1).
SUBJECT_CHARS = 120
_FILES_LISTED = 20

#: The subject of the ``_hand`` evidence: the survey's and the gates'
#: notices, the patches of the listings, the noted refusals.
HAND_EVIDENCE = "_hand"

_M_SHALLOW = (
    "history_unmeasured: this clone is shallow, so {branch} cannot be "
    "measured from {start12}: run git fetch --unshallow, then the command "
    "again"
)
_M_REWRITTEN = (
    "history_rewritten: {branch} at {head12} no longer holds {start12}, the "
    "head the last perimeter covered: run git merge {start} on {branch}, "
    "then the command again"
)
_UNMEASURED = "history_unmeasured: {what}"


class _Fault(Exception):
    """One unmeasured reading; ``what`` names the file and the key (5.1)."""

    def __init__(self, what: str):
        super().__init__(what)
        self.what = what


#: The faults the public functions answer through their 5.1 edge: the
#: store's and the decisions' (:class:`~.store.StoreError` and its
#: kinds), git's, the configuration's, the filesystem's, a bad id's, and
#: the listing's own :class:`_Fault`. Never ``Exception``: an unexpected
#: error is a red to be read, not a row.
_EDGES = (StoreError, GitError, ConfigError, OSError, ValueError, _Fault)


@dataclass(frozen=True)
class Listing:
    """The answer of :func:`listing`. ``commits`` holds ``{commit, author,
    subject}`` dicts, oldest first, at most :data:`LISTED` of them;
    ``more`` counts the rest. ``error`` is ``""`` unless the state is
    ``rewritten`` or ``unmeasured``."""

    state: str
    error: str
    branch: str
    start: str
    head: str
    commits: tuple
    more: int


def item(commit: str) -> str:
    """The review item of one commit: ``hand:`` and the first 12 hex."""
    return "hand:" + str(commit or "")[:12]


def ancestry(root, older: str, younger: str) -> str:
    """``yes`` when ``older`` is an ancestor of (or is) ``younger`` — git
    exits 0; ``no`` when git exits 1; ``unknown`` for any other answer: a
    fault, or a commit git cannot place, as in a shallow clone (T5)."""
    code, _message = _ancestry(root, older, younger)
    return {0: "yes", 1: "no"}.get(code, "unknown")


def target_branch(root, config, cycle_record) -> str:
    """The branch whose hand commits a cycle's perimeters measure: a hotfix
    cycle's ``hotfix/<version>``, else ``branches.integration`` (3.4;
    ``WT.target_of``'s choice without its fetch — no network call, D6).
    A hotfix id that spells no version raises ``ValueError``, as
    ``worktrees.hotfix_branch`` does."""
    record = cycle_record or {}
    if str(record.get("kind", "")) == "hotfix":
        from .worktrees import hotfix_branch

        return hotfix_branch(str(record.get("id", "")))
    data = getattr(config, "data", config) if config is not None else {}
    if not isinstance(data, dict):
        data = {}
    branches = data.get("branches", {})
    if not isinstance(branches, dict):
        branches = {}
    return str(branches.get("integration", "develop"))


def listing(root, cycle, *, branch, head, before="", evidence="") -> Listing:
    """The hand commits of ``branch`` in ``cycle`` (3.2). ``head`` is the
    commit measured at — the caller's, never fetched here (D6). ``before``
    narrows the start to the waves closed before that wave; ``""`` for a
    release and a survey. With ``evidence``, each listed commit's patch is
    written into that subject's evidence folder as ``hand.<12>.patch``.
    Every 5.1 fault answers ``unmeasured``, its reason in ``error``; it
    never raises."""
    branch = str(branch or "")
    head = str(head or "")
    try:
        return _listing_of(root_of(root), cycle, branch=branch, head=head,
                           before=before, evidence=evidence)
    except _EDGES as exc:
        return _unmeasured(branch, head, "", str(exc))


def _listing_of(root, cycle, *, branch, head, before="", evidence="") -> Listing:
    """The measurement :func:`listing` guards: every fault of the records,
    of git and of the store is a 5.1 row here."""
    cycle = str(cycle or "")
    branch = str(branch or "")
    head = str(head or "")
    if not cycle or not branch:
        return Listing("off", "", branch, "", head, (), 0)
    from .remotes import branch_remote

    try:
        choice = branch_remote(root, branch)
    except GitError as exc:
        return _unmeasured(branch, head, "",
                           f"the remote of {branch} cannot be read: {exc}")
    if not choice.ok:
        return Listing("off", "", branch, "", head, (), 0)
    if not head:
        # An empty head is nothing measured (5.1 row 6): the branch's tip
        # cannot be read, so no range exists — answering `listed` with
        # nothing would sell the packet and the change log an empty lie.
        return _unmeasured(
            branch, head, "",
            f"the head of {branch} cannot be read: git rev-parse answers "
            "nothing",
        )
    from .store import StoreCorrupt

    try:
        recorded, record_fault = _recorded_ids(root)
        if record_fault:
            raise _Fault(record_fault)
    except GitError as exc:
        return _unmeasured(branch, head, "", str(exc))
    except _Fault as fault:
        return _unmeasured(branch, head, "", fault.what)
    try:
        start = _start(root, cycle, str(before or ""), head)
    except _Fault as fault:
        return _unmeasured(branch, head, "", fault.what)
    except StoreCorrupt as exc:
        return _unmeasured(branch, head, "", str(exc))
    if start == head:
        return Listing("listed", "", branch, start, head, (), 0)
    code, message = _ancestry(root, start, head)
    if code == 1:
        return Listing(
            "rewritten",
            _M_REWRITTEN.format(branch=branch, head12=head[:12],
                                start12=start[:12], start=start),
            branch, start, head, (), 0,
        )
    if code != 0:
        if _is_shallow(root):
            return _unmeasured(
                branch, head, start,
                _M_SHALLOW.format(branch=branch, start12=start[:12]),
            )
        return _unmeasured(
            branch, head, start,
            f"the ancestry of {branch} cannot be read: {message}",
        )
    try:
        rows = _log_range(root, start, head)
    except GitError as exc:
        return _unmeasured(branch, head, start, str(exc))
    except _Fault as fault:
        return _unmeasured(branch, head, start, fault.what)
    hand = [row for row in rows if row["commit"] not in recorded]
    if evidence:
        # 5.1: a subject whose patches cannot be written (a refused path, a
        # fault of the store, git's own) is unmeasured, the reason named —
        # a listing whose patches are missing is not a measured one.
        try:
            for row in hand[:LISTED]:
                _write_patch(root, row["commit"], evidence)
        except (GitError, OSError, StoreError) as exc:
            return _unmeasured(
                branch, head, start,
                f"the patches of {evidence} cannot be written: {exc}",
            )
    return Listing("listed", "", branch, start, head, tuple(hand[:LISTED]),
                   max(0, len(hand) - LISTED))


def entry(root, commit: str, *, evidence: str = "") -> dict:
    """One commit's own record: ``{commit, author, subject, files, patch}``
    (3.1). ``author`` is ``Name <email>``; ``subject`` is cut at 120;
    ``files`` maps a class of ``project.path_class`` (``other`` for none)
    to at most 20 paths. ``patch`` is ``""`` without ``evidence``; with
    it, the patch is written into that subject's evidence folder and its
    path is the value. Raises :class:`GitError`, and
    :class:`ConfigError` when the project's configuration cannot be read
    (the 5.1 row of ``entry``)."""
    root = root_of(root)
    commit = str(commit)
    line = git(root, "show", "-s", "--format=%H%x00%an%x00%ae%x00%s", commit)
    fields = (line.split("\0") + ["", "", ""])[:4]
    files: dict = {}
    raw_paths = _changed_paths(root, commit)
    for path in (part for part in raw_paths.split("\0") if part):
        files.setdefault(_class_of(root, path) or "other", []).append(path)
    files = {name: paths[:_FILES_LISTED] for name, paths in files.items()}
    patch = _write_patch(root, commit, evidence) if evidence else ""
    return {
        "commit": commit,
        "author": f"{fields[1]} <{fields[2]}>",
        "subject": fields[3][:SUBJECT_CHARS],
        "files": files,
        "patch": patch,
    }


def review_items(project, workflow: str, subject: str,
                 head: str) -> tuple:
    """The items a verdict of ``workflow`` must account for (3.4): the
    ``(items | None, why)`` pair part 2's ``_compute`` reads. ``story``:
    the closure's ``hand_commits`` that ``head`` holds; ``wave``: the
    listing before that wave; ``verify``: the cycle's listing; a workflow
    outside :data:`PRESENTED`: ``([] , "")``. A listing with ``more`` over
    0 adds the one item :data:`MORE`. ``None``: the listing is neither
    ``listed`` nor ``off``, or an entry has no commit id. A fault of the
    records or of the configuration is ``(None, why)`` (5.1); it never
    raises."""
    project = root_of(project)
    workflow = str(workflow)
    head = str(head or "")
    try:
        return _review_items_of(project, workflow, subject, head)
    except _EDGES as exc:
        return None, str(exc)


def _review_items_of(project, workflow: str, subject: str, head: str) -> tuple:
    """The measurement :func:`review_items` guards."""
    if workflow not in PRESENTED:
        return [], ""
    if workflow == "story":
        return _story_review_items(project, subject, head)
    return _range_review_items(project, workflow, subject, head)


def unit_items(root, cycle: str, story: str, head: str, *,
               write: bool = False) -> list:
    """The items of the story closure's ``delivery.hand_commits`` entries
    that ``head`` holds — all of them, with ``head`` ``""`` (3.1); each a
    :data:`ITEM` string, the form the verdict's ``reviewed`` items carry.
    With ``write``, each patch goes into the story's evidence folder,
    beside its diff patch. Only an unreadable entry is left out; the rest
    stand (3.4 fails the verdict through :func:`review_items`). A fault
    of the records is ``[]`` — the verdict's other readers name the why
    (5.1); it never raises."""
    root = root_of(root)
    try:
        return _unit_items_of(root, str(cycle or ""), story,
                              str(head or ""), write=write)
    except _EDGES:
        return []


def _unit_items_of(root, cycle: str, story: str, head: str, *,
                   write: bool) -> list:
    """The measurement :func:`unit_items` guards."""
    entries, _fault = _hand_entries(root, story)
    items = []
    for index, one in enumerate(entries):
        commit, _author, fault = _read_entry(one, index, story)
        if not commit:
            continue  # an unreadable entry is left out (3.1)
        try:
            if head and not _holds(root, head, commit):
                continue
            if write:
                _write_patch(root, commit, story)
        except (_Fault, GitError, OSError, StoreError):
            continue  # an entry whose placement or patch cannot be had
        items.append(item(commit))
    return items


def refuse(root, run: str, workflow: str, subject: str, error: str) -> None:
    """Note a gate's refusal of the measurement, for this ``run`` alone
    (3.3, RT P3): one rename of ``refused.json``. Raises ``StoreError``
    and ``OSError`` when the note cannot be written: a gate must learn
    that its refusal was not noted (a departure from 3.1's never-raises
    table, passed to hand-commits part 2, whose gates call refuse)."""
    record = {
        "schema": 1,
        "at": _now(),
        "run": str(run or ""),
        "workflow": str(workflow or ""),
        "subject": str(subject or ""),
        "error": str(error or ""),
    }
    _write_record(_hand_dir(root) / "refused.json", record)


def refused(root, run: str) -> str:
    """The error of a noted refusal whose ``run`` is this run (3.3):
    ``""`` when the record is absent, unreadable, or another run's — a
    fault of the read, the store's, the filesystem's or bytes that are
    not utf-8 (:class:`ValueError`), is this function's 5.1 row, never a
    raise."""
    try:
        record = _read_hand_record(root, "refused.json")
    except (StoreError, OSError, ValueError):
        return ""
    if not record:
        return ""
    if str(record.get("run", "")) != str(run or ""):
        return ""
    return str(record.get("error", ""))


def noticed(root) -> dict | None:
    """The last survey's notice (3.5): the ``noticed.json`` record, or
    ``None`` when none is there. A record that does not read raises, so a
    caller that must not fault wraps this (SH does)."""
    return _read_hand_record(root, "noticed.json")


def notice_path(root) -> Path:
    """The notice record's one path (3.5): every writer and reader names
    it here, never rebuilt beside the call."""
    return _hand_dir(root) / "noticed.json"


def changelog(root, cycle: str, *, repo: str = "") -> list:
    """The release change log's hand-commit lines (3.5, HC-5): a line a
    hand commit of the whole cycle, from the cycle's first perimeter's
    start to the release closure's ``approved``; unmeasured, one line
    saying so; with ``repo`` (a hub), ``[]`` — the members' change logs
    are their own. A fault of a record or of the configuration is the one
    fault line (5.1 row 6); it never raises."""
    try:
        return _changelog_of(root_of(root), cycle, repo)
    except _EDGES as exc:
        return _fault_line(exc)


def _changelog_of(root, cycle: str, repo: str) -> list:
    """The measurement :func:`changelog` guards."""
    if repo:
        return []
    wanted = _cycle_listing(root, cycle)
    if isinstance(wanted, str):
        return [f"- {wanted}"]
    if wanted is None or wanted.state == "off":
        return []
    if wanted.state != "listed":
        return [f"- {wanted.error}"]
    return [_changelog_line(row) for row in wanted.commits]


def packet(root, cycle: str, detail) -> list:
    """The decision packet's hand-commit lines (3.5): ``[]`` unless the
    detail names a release or a wave of the plan. A line a hand commit of
    the cycle, or of that wave; else ``no hand commit``, or the
    ``error``. At a hub, one line: no perimeter reviews the members' hand
    commits (HC-6; the default the user's question waits on) — asked
    after the kind's filter, so a detail of another kind answers ``[]``
    at a hub too. A fault of a record, of the configuration or of a
    decision is the one fault line (5.1 row 6); it never raises."""
    if not isinstance(detail, dict):
        return []
    try:
        return _packet_of(root_of(root), cycle, detail)
    except _EDGES as exc:
        return _fault_line(exc)


def _fault_line(exc: Exception) -> list:
    """5.1 row 6's one fault line of ``packet`` and ``changelog``."""
    return [f"- {exc}"]


def _packet_of(root, cycle: str, detail) -> list:
    """The measurement :func:`packet` guards."""
    kind = detail.get("_kind")
    unit = detail.get("_unit")
    wave = ""
    if kind != "release":
        wave = str(unit or "")
        if not wave or not _is_wave_of_plan(root, cycle, wave):
            return []
    if _at_hub(root):
        return ["- hand commits of the members are listed by each member's "
                "gate and reviewed at no perimeter"]
    wanted = _cycle_listing(root, cycle, wave=wave)
    if isinstance(wanted, str):
        return [f"- {wanted}"]
    if wanted is None or wanted.state == "off":
        return []
    if wanted.state != "listed":
        return [f"- {wanted.error}"]
    if not wanted.commits:
        return ["- no hand commit"]
    covered = {} if wave else _covering(root, cycle, wanted)
    gaps = _spec_gaps(root, cycle)
    lines = []
    for row in wanted.commits:
        who = wave or covered.get(row["commit"], "release")
        line = f"- {row['commit'][:12]} {row['author']}: {row['subject']} ({who}"
        # The release perimeter's own unit is the verify run, so its
        # spec-gap decision is spec-gap.verify (T-GAP). The mark prints
        # the id as ``_spec_gaps`` holds it: one ``spec-gap.``
        marks = gaps.get("verify") if who == "release" else gaps.get(who)
        if not marks:
            # A fault of the decisions' walk (the ``*`` mark) marks every
            # line that has no mark of its own (5.1 row 6).
            marks = gaps.get("*")
        if marks:
            line += f"; {marks}"
        lines.append(line + ")")
    return lines


def failure_line(root, cycle: str, story: str, head: str) -> str:
    """The green gate's line beside a failure (3.1, H9): ``""`` when the
    story's closure holds no ``delivery.hand_commits`` entry that ``head``
    holds; else ``hand commits on this branch: <12> (<author>), ...``, cut
    at 400; a closure or an entry it cannot read:
    ``hand commits: not measurable: <why>``. Never raises."""
    root = root_of(root)
    try:
        return _failure_line_of(root, cycle, story, head)
    except _EDGES as exc:
        return f"hand commits: not measurable: {exc}"


def _failure_line_of(root, cycle: str, story: str, head: str) -> str:
    """The measurement :func:`failure_line` guards."""
    from .store import DecisionRefused, StoreCorrupt

    try:
        entries, fault = _hand_entries(root, story)
        if fault:
            return f"hand commits: not measurable: {fault}"
        held = []
        for index, one in enumerate(entries):
            commit, author, entry_fault = _read_entry(one, index, story)
            if not commit:
                return (f"hand commits: not measurable: {entry_fault}")
            try:
                if head and not _holds(root, head, commit):
                    continue
            except _Fault as fault:
                return f"hand commits: not measurable: {fault.what}"
            held.append({"commit": commit, "author": author})
    except (StoreCorrupt, DecisionRefused, GitError, OSError,
            ValueError) as exc:
        return f"hand commits: not measurable: {exc}"
    if not held:
        return ""
    line = "hand commits on this branch: " + ", ".join(
        f"{one['commit'][:12]} ({one['author']})" for one in held
    )
    return line[:400]


# -------------------------------------------------------- the measurements --


def _unmeasured(branch: str, head: str, start: str, what: str) -> Listing:
    return Listing("unmeasured", _UNMEASURED.format(what=what),
                   branch, start, head, (), 0)


def _ancestry(root, older: str, younger: str) -> tuple:
    """The exit code and message of ``merge-base --is-ancestor``."""
    try:
        git(root, "merge-base", "--is-ancestor", str(older), str(younger))
    except GitError as exc:
        return exc.returncode, str(exc)
    return 0, ""


def _is_shallow(root) -> bool:
    try:
        return git(root, "rev-parse", "--is-shallow-repository").strip() == "true"
    except GitError:
        return False


def _start(root, cycle: str, before: str, head: str) -> str:
    """The commit the cycle's next perimeter measures from (3.2): the
    highest-numbered ``done`` round of the last closed wave before
    ``before``, else the baseline's head, else the cycle's stories' base,
    else the head in hand."""
    from .cycles import closure_read

    plan = closure_read(root, cycle, "plan", "") or {}
    waves = plan.get("waves")
    if waves is not None and not isinstance(waves, dict):
        raise _Fault(f"{_closure_file(cycle, 'plan')}: waves")
    start = ""
    for wave in sorted((str(one) for one in waves), key=str) if waves else []:
        if before and wave >= before:
            continue
        closure = closure_read(root, cycle, "wave", wave)
        if closure is None or closure.get("state", "") != "closed":
            continue
        start = _round_sha(root, closure, wave, cycle) or start
    if start:
        return start
    from ..gates.baseline import BaselineError
    from ..gates.baseline import load as _load

    try:
        baseline = _load(root, cycle)
    except BaselineError as exc:
        if exc.code != "no_record":
            raise _Fault(str(exc))
        baseline = None
    if baseline is not None:
        sha = str(getattr(baseline, "head", "") or "")
        if not sha:
            raise _Fault("the baseline record names no head")
        return sha
    return _stories_base(root, cycle) or head


def _round_sha(root, closure, wave: str, cycle: str) -> str:
    """The ``sha`` of the highest-numbered ``done`` round of a wave
    closure (3.2); a round entry whose shape is not the gate's is a
    fault."""
    stages = closure.get("stages")
    if stages is not None and not isinstance(stages, dict):
        raise _Fault(f"{_closure_file(cycle, 'wave', wave)}: stages")
    best = (-1, "")
    for key, one in (stages or {}).items():
        if not key.startswith("gate-r"):
            continue
        if not isinstance(one, dict):
            raise _Fault(f"{_closure_file(cycle, 'wave', wave)}: stages.{key}")
        if one.get("state", "") != "done":
            continue
        try:
            number = int(key[len("gate-r"):])
        except ValueError as exc:
            raise _Fault(
                f"{_closure_file(cycle, 'wave', wave)}: stages.{key}"
            ) from exc
        if number > best[0]:
            best = (number, str(one.get("sha", "") or ""))
    return best[1]


def _stories_base(root, cycle: str) -> str:
    """The ``delivery.base`` among the cycle's story closures that lies
    under all the others (3.2; ``GR._base_of``'s last clause without its
    head check); ``""`` with no story — the head in hand stands."""
    from .cycles import closures_list
    from .worktrees import is_ancestor

    bases = []
    for closure in closures_list(root, cycle):
        if str(closure.get("workflow", "")) != "story":
            continue
        delivery = closure.get("delivery")
        value = delivery.get("base", "") if isinstance(delivery, dict) else ""
        if value:
            bases.append(str(value))
    unique = sorted(set(bases))
    if not unique:
        return ""
    for candidate in unique:
        if all(one == candidate or is_ancestor(root, candidate, one)
               for one in unique):
            return candidate
    raise _Fault(
        "no base of the cycle's stories is an ancestor of the others: "
        + ", ".join(one[:12] for one in unique)
    )


def _recorded_ids(root) -> tuple:
    """Every commit id the records of every cycle hold (3.2, 5.4 (1)): a
    story closure's ``delivery.merged_sha`` and each id of
    ``delivery.landed``, unless ``delivery.merged_by.how`` is
    ``unreviewed``; a release closure's ``release.commit`` and each
    ``release.landed[i].commit``. Answers ``(ids, fault)``, the fault
    naming the file and the key."""
    from .cycles import cycles_dir
    from .store import StoreCorrupt, read_record

    ids: set = set()
    directory = cycles_dir(root)
    if not directory.is_dir():
        return ids, ""
    for cycle_path in sorted(directory.iterdir()):
        units = cycle_path / "units"
        if not units.is_dir():
            continue
        for path in sorted(units.glob("*.json")):
            try:
                record = read_record(path, "closure-record")
            except StoreCorrupt as exc:
                return ids, str(exc)
            if record is None:
                continue
            try:
                _record_ids_of(record, path, ids)
            except _Fault as fault:
                return ids, fault.what
    return ids, ""


def _record_ids_of(record, path: Path, ids: set) -> None:
    """One closure's recorded ids, by the grammar of RT P1; anything else
    in a named key is a fault naming the file and the key."""
    workflow = str(record.get("workflow", ""))
    if workflow == "story":
        delivery = record.get("delivery")
        if not isinstance(delivery, dict):
            return
        merged_by = delivery.get("merged_by")
        how = merged_by.get("how", "") if isinstance(merged_by, dict) else ""
        if str(how) == "unreviewed":
            return
        merged_sha = str(delivery.get("merged_sha", "") or "")
        if merged_sha and not ID.fullmatch(merged_sha):
            raise _Fault(f"{path.name}: delivery.merged_sha")
        landed = delivery.get("landed")
        if landed is None:
            landed = [merged_sha] if merged_sha else []
        if not isinstance(landed, list):
            raise _Fault(f"{path.name}: delivery.landed")
        for index, one in enumerate(landed):
            one = str(one or "")
            if not one:
                continue
            if not ID.fullmatch(one):
                raise _Fault(f"{path.name}: delivery.landed[{index}]")
            ids.add(one)
        if merged_sha and ID.fullmatch(merged_sha):
            ids.add(merged_sha)
    elif workflow == "release":
        release = record.get("release")
        if not isinstance(release, dict):
            return
        commit = str(release.get("commit", "") or "")
        if commit:
            if not ID.fullmatch(commit):
                raise _Fault(f"{path.name}: release.commit")
            ids.add(commit)
        landed = release.get("landed")
        if landed is None:
            return
        if not isinstance(landed, list):
            raise _Fault(f"{path.name}: release.landed")
        for index, one in enumerate(landed):
            if not isinstance(one, dict):
                raise _Fault(f"{path.name}: release.landed[{index}]")
            one_commit = str(one.get("commit", "") or "")
            if not one_commit:
                continue
            if not ID.fullmatch(one_commit):
                raise _Fault(f"{path.name}: release.landed[{index}].commit")
            ids.add(one_commit)


def _log_range(root, start: str, head: str) -> list:
    """The first-parent commits of ``start..head``, oldest first (3.2,
    T5): NUL between commits, a line a field; another shape is
    ``unmeasured`` (5.4 (2)). Every first-parent commit is a hand commit:
    the factory commits nothing to a product branch of its own motion, so
    no commit is excluded by its paths."""
    raw = git(root, "log", "--first-parent", "--reverse", "-z",
              "--format=%H%n%an%n%s", f"{start}..{head}")
    rows = []
    for record in raw.split("\0"):
        if not record:
            continue
        fields = record.split("\n")
        if len(fields) != 3 or not ID.fullmatch(fields[0]):
            raise GitError(
                "git log answered a shape this tool does not read (5.4): "
                + record[:80], 0, ""
            )
        rows.append({"commit": fields[0], "author": fields[1],
                     "subject": fields[2][:SUBJECT_CHARS]})
    return rows


def _cycle_listing(root, cycle: str, *, wave: str = ""):
    """The listing the packet and the change log read (3.5): the wave's
    own range for a wave; for the release packet and the change log the
    cycle's whole range, from the cycle's first perimeter's start to the
    release closure's ``approved`` (1.4 row 6, T-GAP: both list every
    hand commit of the cycle). Answers a :class:`Listing`; the fault's
    text when the measurement cannot even be begun (5.1 row 6: the packet
    and the change log print it as their one line); ``None`` when there
    is no target branch to measure. Never raises."""
    from ..config import load
    from .cycles import cycle_read
    from .store import StoreCorrupt

    try:
        config = load(root / ".factory" / "factory.toml")
        record = cycle_read(root, cycle) or {}
        branch = target_branch(root, config, record)
        if not branch:
            return None
        from .remotes import branch_remote

        if not branch_remote(root, branch).ok:
            return None
        head = _measured_head(root, config, branch)
        before = wave
        if wave:
            covered = _covered_head(root, cycle, wave)
            if covered:
                head = covered
        else:
            approved = _release_approved(root, cycle)
            if approved:
                from .worktrees import is_ancestor

                try:
                    if is_ancestor(root, approved, head):
                        head = approved
                except GitError:
                    pass
            # The whole cycle: bounded where the cycle's first perimeter
            # began, never by the wave closed last (whose round would cut
            # the earlier hand commits out of the packet and the log).
            before = _first_wave(root, cycle)
        return listing(root, cycle, branch=branch, head=head, before=before)
    except (ConfigError, GitError, _Fault, OSError, ValueError,
            StoreCorrupt) as exc:
        return str(exc)


def _measured_head(root, config, branch: str) -> str:
    """The head the packet and the change log measure (D6, no network):
    the branch's own commit in ``local`` mode; the tracking ref's in
    ``pr`` mode — the local branch is not what a delivery lands on."""
    from ..delivery.checks import delivery_mode

    if delivery_mode(config) == "pr":
        from .remotes import branch_remote

        remote = branch_remote(root, branch).remote
        if not remote:
            return ""
        return _ref_head(root, f"refs/remotes/{remote}/{branch}")
    return _ref_head(root, branch)


def _ref_head(root, ref: str) -> str:
    try:
        return git(root, "rev-parse", ref).strip()
    except GitError:
        return ""


def _first_wave(root, cycle: str) -> str:
    """The plan's first wave, whose start bounds the cycle's whole range
    (3.5): the smallest key of the plan closure's ``waves``; ``""`` with
    no waves — every wave is then past ``before``, and the start falls to
    the baseline, the stories' base or the head."""
    from .cycles import closure_read

    plan = closure_read(root, cycle, "plan", "") or {}
    waves = plan.get("waves")
    if not isinstance(waves, dict) or not waves:
        return ""
    return min((str(one) for one in waves), key=str)


def _covered_head(root, cycle: str, wave: str) -> str:
    """The commit the wave's own gate covered: its highest ``done`` round's
    ``sha``; ``""`` when the wave closure holds none. A closure whose
    rounds cannot be read faults (5.1): the fault rises to
    :func:`_cycle_listing`, whose one fault line names the file and the
    key — the packet never labels a wave's own commits by the release."""
    from .cycles import closure_read

    closure = closure_read(root, cycle, "wave", wave)
    if closure is None:
        return ""
    return _round_sha(root, closure, wave, cycle)


def _release_approved(root, cycle: str) -> str:
    """The release closure's ``approved`` commit, by the promise ``REL``
    3.4 names (3.5); ``""`` when no closure is there or it names none."""
    from .cycles import closure_read

    closure = closure_read(root, cycle, "release", "") or {}
    release = closure.get("release")
    approved = release.get("approved", "") if isinstance(release, dict) else ""
    approved = str(approved or "")
    return approved if ID.fullmatch(approved) else ""


def _covering(root, cycle: str, wanted: Listing) -> dict:
    """The wave that covered each of the listing's commits (TDC T-GAP):
    the first closed wave whose round's head holds the commit — the
    round's head is the wave's own perimeter's end, so the commit lies in
    that wave's span. A commit no round's head holds is the release
    perimeter's."""
    from .cycles import closure_read

    plan = closure_read(root, cycle, "plan", "") or {}
    waves = plan.get("waves")
    if not isinstance(waves, dict) or not wanted.commits:
        return {}
    ends: list = []
    for wave in sorted((str(one) for one in waves), key=str):
        closure = closure_read(root, cycle, "wave", wave)
        if closure is None or closure.get("state", "") != "closed":
            continue
        end = _covered_head(root, cycle, wave)
        if end:
            ends.append((wave, end))
    covers: dict = {}
    for row in wanted.commits:
        for wave, end in ends:
            # the commit lies in this wave's span when it stands at or
            # before the wave's own end: (E_previous, E_end].
            if ancestry(root, row["commit"], end) == "yes":
                covers[row["commit"]] = wave
                break
    return covers


def _spec_gaps(root, cycle: str) -> dict:
    """The ``spec-gap`` decisions of the cycle by their unit (D8): the
    newest decision of each unit, its ``<id>: <status>`` mark — a blocked
    result names no commit, so the packet ties one to a hand commit by
    its unit (T-GAP). A decision record that cannot be read is the mark
    ``spec-gap: not readable: <why>`` on the line it would have marked
    (5.1 row 6), never a faulted packet."""
    from .decisions import decision_status, decisions_list

    try:
        rows = decisions_list(root, cycle=cycle, kind="spec-gap")
    except (StoreError, OSError, ValueError) as exc:
        # The walk's fault is no unit's: it marks every line that has no
        # mark of its own — a wave's as well as the release's (5.1 row 6).
        return {"*": f"spec-gap: not readable: {exc}"}
    newest: dict = {}
    for qualified, _record in rows:
        bare = qualified.split("@", 1)[0]
        unit = bare[len("spec-gap."):] if bare.startswith("spec-gap.") else ""
        newest[unit] = bare
    out: dict = {}
    for unit, bare in newest.items():
        try:
            out[unit] = f"{bare}: {decision_status(root, bare)}"
        except (StoreError, OSError, ValueError, KeyError) as exc:
            out[unit] = f"spec-gap: not readable: {exc}"
    return out


def _is_wave_of_plan(root, cycle: str, wave: str) -> bool:
    from .cycles import closure_read

    plan = closure_read(root, cycle, "plan", "") or {}
    waves = plan.get("waves")
    return isinstance(waves, dict) and wave in waves


def _at_hub(root) -> bool:
    """Whether this project is a hub (HC-6): ``vsdd.hub.is_hub`` imported
    inside — hub-state's module beside ``vsdd.state``, not inside it —
    and absent means no hub. The promise answers from the project's
    configuration, which is read here. Only the import is guarded: the
    read's and the answer's own faults are the packet's edge (5.1), never
    a silenced no."""
    try:
        from ..hub import is_hub
    except ImportError:
        return False
    from ..config import load

    return bool(is_hub(load(Path(root) / ".factory" / "factory.toml")))


def _story_review_items(project, story: str, head: str) -> tuple:
    entries, fault = _hand_entries(project, story)
    if fault:
        return None, fault
    held = []
    for index, one in enumerate(entries):
        commit, author, entry_fault = _read_entry(one, index, story)
        if not commit:
            return None, entry_fault
        try:
            if head and not _holds(project, head, commit):
                continue
        except _Fault as fault:
            return None, fault.what
        held.append({"commit": commit, "author": author})
    return [item(one["commit"]) for one in held], ""


def _hand_entries(root, story: str) -> tuple:
    """The story closure's ``delivery.hand_commits`` entries:
    ``(entries, fault)`` — the fault names the closure when it cannot be
    read (5.1: a corrupt record, two cycles holding the subject); ``""``
    when the entries are there or the closure holds none."""
    from .cycles import closure_find
    from .store import DecisionRefused, StoreCorrupt

    try:
        closure = closure_find(root, "story", story)
    except (StoreCorrupt, DecisionRefused) as exc:
        return [], f"the story {story}'s closure cannot be read: {exc}"
    if closure is None:
        return [], ""
    delivery = closure.get("delivery")
    entries = delivery.get("hand_commits") if isinstance(delivery, dict) else None
    if entries is None:
        return [], ""
    if not isinstance(entries, list):
        return [], f"the story {story}'s closure: delivery.hand_commits"
    return entries, ""


def _read_entry(one, index: int, story: str) -> tuple:
    """One ``delivery.hand_commits`` entry read: ``(commit, author,
    fault)`` — the fault names the entry when it is no map or holds no
    commit id (RT P1, 3.4); the other fields are ``""`` then."""
    where = f"the story {story}'s closure: delivery.hand_commits[{index}]"
    if not isinstance(one, dict):
        return "", "", where
    commit = str(one.get("commit", "") or "")
    if not ID.fullmatch(commit):
        return "", "", where + " has no commit id"
    return commit, str(one.get("author", "") or ""), ""


def _range_review_items(project, workflow: str, subject: str, head: str) -> tuple:
    """The items of a wave's or the cycle's listing (3.4)."""
    from ..config import load
    from .cycles import closure_find, cycle_read
    from .store import DecisionRefused, StoreCorrupt

    try:
        closure = closure_find(project, workflow, subject)
    except (StoreCorrupt, DecisionRefused) as exc:
        return None, f"the {workflow}'s closure cannot be read: {exc}"
    cycle = str(closure.get("cycle", "")) if closure else ""
    try:
        config = load(Path(root_of(project)) / ".factory" / "factory.toml")
        record = cycle_read(project, cycle) if cycle else {}
        branch = target_branch(project, config, record)
        wanted = listing(project, cycle, branch=branch, head=head,
                         before=(subject if workflow == "wave" else ""))
    except (ConfigError, GitError, ValueError, OSError, StoreCorrupt) as exc:
        return None, str(exc)
    if wanted.state == "off":
        return [], ""
    if wanted.state != "listed":
        return None, wanted.error
    items = [item(one["commit"]) for one in wanted.commits]
    if wanted.more > 0:
        items.append(MORE)
    return items, ""


def _holds(root, head: str, commit: str) -> bool:
    """Whether a recorded commit stands on the head's line (3.2): ``yes``
    is held, ``no`` is not — and ``unknown`` is a fault, never ``no``
    (5.1: git's exit 128 is no answer, so a commit git cannot place is
    not silently dropped from the verdict)."""
    where = ancestry(root, commit, head)
    if where == "unknown":
        raise _Fault(
            f"the placement of {commit[:12]} against {head[:12]} cannot "
            "be read from git"
        )
    return where == "yes"


# ----------------------------------------------------- patches and records --


def _parent_of(root, commit: str) -> str:
    """The commit's first parent, or ``""`` for a commit with none."""
    parents = git(root, "rev-list", "--parents", "-n", "1", commit).split()
    return parents[1] if len(parents) >= 2 else ""


def _changed_paths(root, commit: str) -> str:
    """The commit's changed paths, NUL separated; for a commit with no
    parent, ``diff-tree --root`` (no SHA-1 empty-tree constant — the id
    grammar holds SHA-256 repositories too)."""
    parent = _parent_of(root, commit)
    if parent:
        return git(root, "diff", "--no-color", "--no-ext-diff",
                   "--name-only", "-z", parent, commit)
    return git(root, "diff-tree", "--root", "-r", "--no-commit-id",
               "--name-only", "-z", commit)


def _write_patch(root, commit: str, evidence: str) -> str:
    """The commit's patch, in the subject's evidence folder (D7, T5): the
    commit, author, date and subject lines, then the diff against the
    first parent — ``diff-tree --root`` for a commit with none — by
    rename. Answers the path."""
    from .gate_evidence import evidence_dir
    from .store import write_via_tmp

    root = root_of(root)
    commit = str(commit)
    parent = _parent_of(root, commit)
    head_lines = git(root, "show", "-s", "--format="
                     "commit %H%nauthor %an <%ae>%ndate %aI%nsubject %s",
                     commit)
    if parent:
        diff = git(root, "diff", "--no-color", "--no-ext-diff", parent,
                   commit)
    else:
        diff = git(root, "diff-tree", "--root", "-p", "--no-commit-id",
                   "--no-color", commit)
    target = evidence_dir(root, evidence) / f"hand.{commit[:12]}.patch"
    write_via_tmp(target, (head_lines + "\n" + diff + "\n").encode("utf-8"))
    return str(target)


def _class_of(root, path: str):
    """The product class of one changed path (3.1): ``None`` — the entry's
    ``other`` class, the 5.1 row of ``entry`` — when the path cannot be
    classed. A configuration that cannot be read is no classing (5.1):
    ``ConfigError`` rises to ``entry``, whose row it is."""
    from .. import project as project_mod

    try:
        return project_mod.path_class(str(Path(root_of(root)) / path),
                                      root=root_of(root))
    except ConfigError:
        raise  # the 5.1 row of entry: an unreadable configuration classes no path
    except (OSError, ValueError):
        return None


def _hand_dir(root) -> Path:
    from .gate_evidence import evidence_dir

    return evidence_dir(root_of(root), HAND_EVIDENCE)


def _read_hand_record(root, name: str):
    from .store import read_record

    return read_record(_hand_dir(root) / name)


def _write_record(path: Path, record: dict) -> None:
    from .store import write_via_tmp

    text = json.dumps(record, indent=2, ensure_ascii=False, sort_keys=True)
    write_via_tmp(path, (text + "\n").encode("utf-8"))


def _now() -> str:
    from .store import now

    return now()


def _closure_file(cycle: str, workflow: str, subject: str = "") -> str:
    name = workflow + (f".{subject}" if subject else "")
    return f".factory/cycles/{cycle}/units/{name}.json"


def _changelog_line(row: dict) -> str:
    return f"- {row['subject']} ({row['commit'][:12]}, by hand)"
