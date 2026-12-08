"""The step record store (records/step.md; plan records.md section 3).

``local/runs/<run-id>/steps/<workflow>/<subject>/<name>.<attempt>.json``; not
tracked; cap 64,000 bytes. Written only through :func:`store_step`, so the
path and the cap have one owner. A record is stored only for a live run, and
a second write to the same key is taken only from the same ``agent_id`` or
with identical content (decision D4): an agent whose result the platform
refused answers again with the same id, and must be able to replace it.

On the hook path: git, configuration and registry code is imported inside
functions only.
"""

from __future__ import annotations

import posixpath
import re
from pathlib import Path

from .store import (
    StoreRefused,
    _literal_segment,
    read_record,
    root_of,
    safe_segment,
    write_record,
)

__all__ = ["store_step"]  # the facade lists only state-api names

STEP_CAP = 64_000


def steps_dir(project, run_id: str) -> Path:
    return root_of(project) / ".factory" / "local" / "runs" / safe_segment(run_id) / "steps"


#: The retry suffix of the prelude's gated loop: attempt ``i`` above the
#: first is named ``<name>-retry<i - 1>`` (workflow-lib/prelude.js). ASCII
#: digits on purpose — ``\d`` in a str pattern would match other Unicode
#: digits too, and the grammar must read exactly what the prelude wrote. The
#: one home of the pattern and of the cut, which ``state/surveys/done.py``,
#: ``state/surveys/row_scan.py`` and ``state/verdicts.py`` read
#: (widen-wf-spec-r4-C1-4, WR-survey-upkeep-15).
RETRY_SUFFIX = re.compile(r"-retry[0-9]+$")


def cut_retry(name: str) -> str:
    """The step name with its ``-retry<n>`` suffix cut — the bare stage name
    (widen-wf-spec-r4-C1-4)."""
    return RETRY_SUFFIX.sub("", str(name))


def retry_number(name: str) -> int:
    """The number of the step name's ``-retry<n>`` suffix — 0 for the plain
    name, 1 for ``-retry1`` (the prelude's second attempt), and so on
    (ORCH-1187). Read from the one pattern beside :func:`cut_retry`; its
    twin is :func:`state.verdicts._retry_rank`, which parses the same
    suffix the same way for the verdicts' rank."""
    found = RETRY_SUFFIX.search(str(name))
    return int(found.group(0)[len("-retry"):]) if found else 0


def final_records(project, run_id: str) -> list:
    """The run's final records, one per step name — the highest attempt
    wins — as ``(name, record)`` pairs in the records' stored order, their
    file times, since a record's path sorts by name, which is not the order
    of the work (D1's walk). The one walk the stage readers share —
    ``state/surveys/done.py`` and ``row_scan.py``, which cut the retry
    suffix and judge the status themselves (WR-survey-upkeep-15)."""
    directory = steps_dir(project, run_id)
    if not directory.is_dir():
        return []
    found: list[tuple] = []
    for path in directory.rglob("*.json"):
        record = read_record(path, "step-record") or {}
        found.append((path.stat().st_mtime_ns, str(path), record))
    found.sort(key=lambda item: (item[0], item[1]))
    finals: dict = {}
    order: list[str] = []
    for _mtime, _path, record in found:
        name = str((record.get("step") or {}).get("name", "") or "")
        if not name:
            continue
        attempt = (record.get("step") or {}).get("attempt", 0)
        held = finals.get(name)
        if held is None or attempt >= (held.get("step") or {}).get("attempt", 0):
            if name not in finals:
                order.append(name)
            finals[name] = record
    return [(name, finals[name]) for name in order]


def _identity(result: dict) -> tuple[str, str, str, str, int]:
    """The step identity every record carries, as ``(run, workflow, subject,
    name, attempt)``; ``bad_identity`` when it is missing or mistyped."""
    step = result.get("step")
    if not isinstance(step, dict):
        raise StoreRefused("bad_identity", "a step result carries no step object")
    for key in ("run", "workflow", "name"):
        if not isinstance(step.get(key), str) or not step[key]:
            raise StoreRefused("bad_identity", f"a step result needs a {key}")
    attempt = step.get("attempt")
    if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
        raise StoreRefused("bad_identity", "a step result needs an attempt of 1 or more")
    if not isinstance(step.get("subject"), str):
        raise StoreRefused("bad_identity", "a step result needs a subject, possibly empty")
    return step["run"], step["workflow"], step["subject"], step["name"], attempt


def step_key(workflow: str, subject: str, name: str, attempt: int) -> str:
    """The key the prelude gives ``spike open --step``:
    ``<workflow>/<subject>/<name>.<attempt>``."""
    return f"{workflow}/{_literal_segment(subject)}/{name}.{attempt}"


def step_path(project, run_id: str, key: str) -> Path:
    """The path of one step record, from the key ``workflow/subject/name.attempt``."""
    parts = key.split("/")
    if len(parts) != 3:
        raise StoreRefused("bad_identity", f"a step key is workflow/subject/name.attempt: {key!r}")
    workflow, subject, rest = parts
    if "." not in rest:
        raise StoreRefused("bad_identity", f"a step key ends in name.attempt: {key!r}")
    name, _, attempt = rest.rpartition(".")
    if not name or not attempt.isdigit():
        raise StoreRefused("bad_identity", f"a step key ends in name.attempt: {key!r}")
    return steps_dir(project, run_id) / safe_segment(workflow) / _literal_segment(subject) / (
        f"{safe_segment(name)}.{int(attempt)}.json"
    )


def _under_holdout(path: str) -> bool:
    """Whether a location path lies in the holdout wall, dot segments
    normalised (``.factory/./holdout/x`` too; S4R-rules-25). One definition:
    the step-results rule and the verdict read this same predicate."""
    text = posixpath.normpath(str(path).replace("\\", "/"))
    return (
        text.startswith(".factory/holdout/")
        or text.startswith("holdout/")
        or text in (".factory/holdout", "holdout")
    )


#: The public name (interface 3.3, N3): the rules' walled-findings work reads
#: the same predicate the verdict reads.
under_holdout = _under_holdout


def live_refusal_parts(project, run_id: str) -> tuple[str | None, bool]:
    """The store's word on the run's liveness, and whether it spoke of an
    ended run: ``(None, False)`` while the run is live and takes step
    records, else the ``run_not_live`` message the store raises for it with
    the ended flag — one wording for the store and for the step-results
    rule, which answers the store's refusal before the result's content is
    read (ORCH-170) and tells the two cases apart (r3-C2-3: the unknown run
    is told to return under the live run; the ended run cannot be returned
    under at all). A record that cannot be read raises: a fault of the read
    is the store's own, not a liveness answer."""
    from . import runs as runs_store

    record = runs_store.run_read(project, run_id)
    if record is None:
        return f"no live run {run_id!r}", False
    if record.get("ended", "") != "":
        # A run the session was cleared out of says so and names the way
        # back, like run_require does (D10, PR7-3).
        from .runs import ended_message

        return ended_message(record), True
    return None, False


def live_refusal(project, run_id: str) -> str | None:
    """The store's own word on the run's liveness: ``None`` while the run is
    live and takes step records, else the ``run_not_live`` message the store
    raises for it — one wording for the store and for the step-results rule
    (:func:`live_refusal_parts` carries the ended flag beside it)."""
    refusal, _ended = live_refusal_parts(project, run_id)
    return refusal


def store_step(project, result: dict, agent_type: str, head: str, *, agent_id: str = "",
               origin=None) -> dict:
    """Store one step result with ``agent_type``, ``worktree_head = head`` and
    ``agent_id`` at the path of record step. Refuses ``bad_identity``,
    ``run_not_live``, ``schema_invalid``, ``over_cap``, ``step_exists`` and
    ``not_shipped_run`` — a verdict that is not ``shipped``, and none at all,
    stores nothing (O-STORE; the one product caller passes the verdict the
    rule read); returns the stored record. A walled finding is stored whole —
    the step record keeps its full form, and the holdout evaluation file
    carries it into the wall (topic walled-findings; the ``step-results``
    rule still blocks one until the wall's rule takes it)."""
    from . import origin_refusal as _origin
    if not _origin.admits(origin):
        step = result.get("step") if isinstance(result, dict) else None
        run_id = step.get("run", "") if isinstance(step, dict) else ""
        raise StoreRefused(
            _origin.STORE_CODE,
            _origin.message(
                origin, store=True, **_origin.live_run(project, run_id or "")
            ),
        )
    if not isinstance(agent_type, str) or not agent_type:
        raise StoreRefused("bad_identity", "store_step needs the calling agent's type")
    if not isinstance(head, str):
        raise StoreRefused("bad_identity", "worktree head must be a string")
    run_id, workflow, subject, name, attempt = _identity(result)
    # A record is stored only for a live run (topics/run-lock.md); an unknown
    # run is not a live run either, and run_not_live is a promised code.
    refusal = live_refusal(project, run_id)
    if refusal is not None:
        raise StoreRefused("run_not_live", refusal)
    _review_data_refusal(result)
    record = dict(result)
    record["agent_type"] = agent_type
    record["worktree_head"] = head
    record["agent_id"] = agent_id
    path = (
        steps_dir(project, run_id)
        / safe_segment(workflow)
        / _literal_segment(subject)
        / f"{safe_segment(name)}.{int(attempt)}.json"
    )
    stored = read_record(path, "step-record")
    if stored is not None and not _replace_ok(stored, record, agent_id):
        raise StoreRefused(
            "step_exists",
            f"step {run_id}/{workflow}/{subject}/{name}.{attempt} is already stored "
            f"by another agent",
        )
    write_record(path, record, cap=STEP_CAP, schema="step-record")
    return record


def _review_data_refusal(record: dict) -> None:
    """A ``done`` result of a review method whose data fails review-data is
    refused, the failing key named, and the agent answers again (ORCH-256 b):
    what the store takes and what the checkpoint judges are one judgement
    with the script's, whose reviewing steps hold their answers to the same
    schema. The review methods are the verdict module's own rows, typed
    nowhere twice; a ``blocked`` result is not held to it — a reviewer that
    answers blocked carries no counted coverage. The refusal order of the
    store stands (ORCH-170, part 1): the identity and the run are judged
    before this content check, as the caller's placement shows."""
    from . import verdicts

    step = record.get("step") if isinstance(record, dict) else None
    if not isinstance(step, dict):
        return
    perimeter = verdicts.WORKFLOW_PERIMETER.get(str(step.get("workflow", "") or ""))
    if perimeter is None:
        return
    row = verdicts.PERIMETERS[perimeter]
    method = str(step.get("method", "") or "")
    if method not in row.methods or str(record.get("status", "")) != "done":
        return
    data = record.get("data")
    if not isinstance(data, dict):
        raise StoreRefused(
            "schema_invalid",
            f"{step.get('name', '')}.json: fails review-data: expected an object",
        )
    from ..schema import validate
    from .store import _registry, schema_of

    problems = validate(data, schema_of("review-data"), _registry())
    if problems:
        detail = "; ".join(str(problem) for problem in problems[:5])
        raise StoreRefused(
            "schema_invalid",
            f"{step.get('name', '')}.json: fails review-data: {detail}",
        )


def _replace_ok(stored: dict, fresh: dict, agent_id: str) -> bool:
    """Decision D4: the same ``agent_id`` may replace its own step result, and
    so may a second write whose whole record is identical — every field the
    result carries (artifacts, gates, blocked, spike_request, grounded, the
    data), beside the hook's own additions, which must match too. Anyone
    else is refused."""
    if agent_id and stored.get("agent_id", "") == agent_id:
        return True
    hook = ("agent_type", "worktree_head", "agent_id")
    if all(stored.get(key) == fresh.get(key) for key in hook):
        left = {key: value for key, value in stored.items() if key not in hook}
        right = {key: value for key, value in fresh.items() if key not in hook}
        return left == right
    return False


def step_read(project, run_id: str, key: str) -> dict | None:
    """One step record by the prelude's key, or ``None``."""
    return read_record(step_path(project, run_id, key), "step-record")


def run_has_steps(project, run_id: str) -> bool:
    """True when the run holds at least one step record."""
    directory = steps_dir(project, run_id)
    if not directory.is_dir():
        return False
    return any(directory.rglob("*.json"))


def steps_list(project, run_id: str | None = None, *, workflow=None, subject=None) -> list[dict]:
    """One run's records or every run's, by run start then path; a corrupt
    record raises (nothing is silently dropped). Two runs whose ``start``
    is equal — one whole-second stamp sees both (ORCH-993;
    rewrite/spec/records/run.md) — have no defined order: the stamp is
    whole seconds and the id's last two characters are random, so within
    one second the id's random suffix decides, and a reader that keeps the
    last record of a step name answers from it differently from play to
    play."""
    from .runs import runs_list as _runs_list

    if run_id is not None:
        directory = steps_dir(project, run_id)
        if not directory.is_dir():
            return []
        return _collect(directory, workflow, subject)
    ordered: list[dict] = []
    for record in _runs_list(project):
        run_id_here = record.get("id", "")
        directory = steps_dir(project, run_id_here)
        if directory.is_dir():
            ordered.extend(_collect(directory, workflow, subject))
    return ordered


def _collect(directory: Path, workflow, subject) -> list[dict]:
    found: list[tuple[str, dict]] = []
    for path in sorted(directory.rglob("*.json")):
        relative = path.relative_to(directory)
        if workflow is not None and relative.parts[0] != workflow:
            continue
        if subject is not None and (
            len(relative.parts) < 2 or relative.parts[1] != _literal_segment(subject)
        ):
            continue
        found.append((str(relative), read_record(path, "step-record") or {}))
    return [record for _, record in sorted(found)]
