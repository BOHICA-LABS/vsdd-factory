"""O-DRIVER: the verdict around every session (plan origin-proof.md 3.1;
spec packaging/proof-script-origin.md, decision D36).

One module, called by the drivers' ``run_attempt`` around every session:
:func:`before` freezes the plugin's reference in memory before the session
starts, :func:`after` judges the session's records against it, and the
stored verdicts are read back by :func:`check_origin_driver` (the story
tier's legs and the probe) and :func:`every_session` (the smoke tier).
:func:`judge` folds a session list into the attempt's verdict.

Every function is standard library only, imports ``PB`` and ``WM`` inside
its body, and never raises: an unexpected input answers ``unmeasured``
with reason ``error`` (plan 5.1). A verdict is a plain dict with the keys
``state``, ``reason``, ``records`` (``[{run, held, workflow}]``) and
``text``, built by :func:`_verdict` on every path.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

__all__ = ["Reference", "before", "after", "judge", "check_origin_driver", "every_session"]

_KILLED = "killed"
_NOT_STORED = "not_stored"
#: The verdict of a session the platform ended on a server error before its
#: first model answer (ORCH-370, part ii: the fold): tolerated by ``judge``
#: before a later session that holds, ``unmeasured`` when it is the last.
_API_ERROR = "api_error"


@dataclass(frozen=True)
class Reference:
    """What :func:`before` freezes before the session starts: the plugin
    copy the session runs, the digest of every shipped script mapped to its
    name, and the problem that makes measuring impossible, ``""`` when
    there is none."""

    plugin: Path
    digests: Mapping[str, str] = field(default_factory=dict)  # sha256 -> workflow name
    problem: str = ""


def _verdict(state: str, reason: str, records: list | None = None, text: str = "") -> dict:
    """One verdict, built on every path: the four keys, always."""
    return {"state": state, "reason": reason, "records": list(records or []), "text": text}


def before(plugin, environ) -> Reference:
    """Freeze the plugin's reference before the session starts.

    The digests come from the manifest the copy ships; the problem is the
    first of: the manifest cannot be read (``manifest_<reason>``), the
    session-records variable is set (``records_off`` for ``1``, anything
    but unset, ``0`` or ``1`` is ``records_unmeasured`` — item 97, by
    value), the manifest module cannot be imported (``import``). None
    raises: a fault becomes the problem that the verdicts report.
    """
    plugin = Path(plugin)
    try:
        try:
            from vsdd.hooks import workflow_manifest as wm
        except Exception:  # WM not importable: nothing can be judged
            return Reference(plugin=plugin, problem="import")
        digests: dict[str, str] = {}
        problem = ""
        try:
            manifest = wm.read(plugin)
            digests = {entry.sha256: name for name, entry in manifest.scripts.items()}
        except Exception as exc:  # ManifestUnreadable, or the read itself failed
            problem = f"manifest_{getattr(exc, 'reason', 'unreadable')}"
        if not problem:
            problem = _records_problem(environ, wm)
        return Reference(plugin=plugin, digests=digests, problem=problem)
    except Exception:  # never raises (5.1): the reference answers with a problem
        return Reference(plugin=plugin, problem="import")


def _records_problem(environ, wm) -> str:
    """The problem the ``session-records`` line of ``WM.install_report``
    reports, item 97 by value: ``1`` is ``records_off``, any other set
    value ``records_unmeasured``; unset and ``0`` are no problem. The
    variable's name is ``WM``'s (one home of it; WR-origin-proof-18), its
    states the line's."""
    value = None
    try:
        value = dict(environ or {}).get(wm.SKIP_VARIABLE)
    except Exception:
        value = None
    if value is None or value == "0":
        return ""
    if value == "1":
        return "records_off"
    return "records_unmeasured"


def after(reference, records, *, killed: bool, expects_run: bool, result=None) -> dict:
    """Judge one session's run records against the frozen reference.

    The first row of the plan's table that applies gives the verdict; the
    ``records`` list is built on every path from the records the platform
    wrote, one ``{run, held, workflow}`` each. The ``script`` field is the
    only text judged (D36-13 part 2): the file a ``scriptPath`` names is
    never read. ``result`` is the session's own result object, when the
    caller holds one (ORCH-370, part ii): a session the platform ended on
    a server error before its first model answer -- no model usage, and
    ``terminal_reason`` ``api_error`` or an error carrying an
    ``api_error_status``, the shape proof-drivers' driver stops on -- and
    that left no run record is ``unmeasured``, ``api_error``; a session
    with an API error and a record is judged by its records as today. The
    default keeps every present caller's answer.
    """
    try:
        # Every element is judged (WR-origin-proof-19): a None record is
        # unreadable, never skipped.
        judged = [_judged_record(reference, record, index)
                  for index, record in enumerate(records or [])]
        rows = [{"run": run_id, "held": held, "workflow": workflow}
                for run_id, held, workflow, _readable in judged]
        if getattr(reference, "problem", ""):
            return _verdict("unmeasured", reference.problem, rows, reference.problem)
        not_held = next((one for one in judged if one[3] and not one[1]), None)
        if not_held is not None:
            return _verdict(
                "failed", "not_held", rows,
                f"{not_held[0] or 'the record'}: an improvised launch, "
                "or a resumed run whose saved copy was edited",
            )
        unreadable = next((one for one in judged if not one[3]), None)
        if unreadable is not None:
            return _verdict(
                "unmeasured", "record_unreadable", rows,
                f"{unreadable[0] or 'the record'}: a run record without a string script",
            )
        if killed:
            return _verdict("unmeasured", _KILLED, rows, "the session was ended, its records are unmeasured")
        if not judged:
            if _is_api_error(result):
                return _verdict(
                    "unmeasured", _API_ERROR, rows,
                    "the platform ended the session on a server error before "
                    "its first model answer: no run record",
                )
            if expects_run:
                return _verdict("failed", "no_record", rows, "the session started no workflow: no run record")
            return _verdict("not_applicable", "no_run", rows, "the session was asked for no workflow")
        return _verdict("passed", "held", rows, "every record holds the manifest's digest")
    except Exception as exc:  # never raises (5.1)
        return _verdict("unmeasured", "error", [], f"the verdict could not be judged: {type(exc).__name__}")


def _is_api_error(result) -> bool:
    """The shape proof-drivers' driver stops on (ORCH-370), read from the
    session's result object: no model usage, and ``terminal_reason``
    ``api_error``, or an error result carrying an ``api_error_status`` --
    the status read BY VALUE, so a null, empty or zero status is no
    status (widen-origin-proof-r2-C1-2)."""
    if not isinstance(result, dict):
        return False
    usage = result.get("modelUsage")
    if usage:
        return False
    if str(result.get("terminal_reason") or "") == "api_error":
        return True
    status = result.get("api_error_status")
    return bool(result.get("is_error")) and status not in (None, "", 0)


def _judged_record(reference, record, index: int) -> tuple[str, bool, str, bool]:
    """One record judged: ``(run, held, workflow, readable)``. ``readable``
    is false for a record that is no object or has no string ``script``."""
    run_id = ""
    if isinstance(record, dict):
        given = record.get("runId") or record.get("run") or ""
        run_id = given if isinstance(given, str) else str(given)
    if not isinstance(record, dict) or not isinstance(record.get("script"), str):
        return run_id, False, "", False
    from vsdd.hooks import workflow_manifest as wm

    digest, _length = wm.text_digest(record["script"])
    digests = getattr(reference, "digests", None) or {}
    held = digest in digests
    return run_id, held, digests.get(digest, ""), True


def judge(verdicts) -> dict:
    """The attempt's verdict, from its sessions in order (D36-13 part 4).

    An entry with no ``origin`` is ``unmeasured``, ``not_stored``.
    ``failed`` if any session is; ``passed`` if the last is ``passed`` and
    each earlier one is ``passed``, ``not_applicable``, ``killed`` or the
    fold's ``api_error`` (ORCH-370 part ii); all ``not_applicable``: that;
    else ``unmeasured``.
    """
    try:
        states = [_entry_verdict(one) for one in list(verdicts or [])]
        records = [row for one in states for row in one["records"]]
        if any(one["state"] == "failed" for one in states):
            cause = next(one for one in states if one["state"] == "failed")
            return _verdict("failed", cause["reason"], records, f"session {_ord(states, cause)}: {cause['text']}")
        if states and all(one["state"] == "not_applicable" for one in states):
            return _verdict("not_applicable", "no_run", records, "no session was asked for a workflow")
        if states and states[-1]["state"] == "passed" and all(
            one["state"] in ("passed", "not_applicable")
            or (one["state"] == "unmeasured" and one["reason"] in (_KILLED, _API_ERROR))
            for one in states[:-1]
        ):
            return _verdict("passed", "held", records, "every record holds the manifest's digest")
        if not states:
            return _verdict("unmeasured", "no_session", [], "no session to judge")
        cause = next(
            (one for one in states if one["state"] == "unmeasured" and one["reason"] != _KILLED),
            states[-1],
        )
        return _verdict("unmeasured", cause["reason"], records, f"session {_ord(states, cause)}: {cause['text']}")
    except Exception as exc:  # never raises (5.1)
        return _verdict("unmeasured", "error", [], f"the verdict could not be judged: {type(exc).__name__}")


def _entry_verdict(entry) -> dict:
    """One stored verdict: the entry's ``origin``, or the verdict itself
    where the caller read it off the entry already; an entry without one
    is ``not_stored``."""
    if isinstance(entry, dict):
        origin = entry.get("origin")
        if not isinstance(origin, dict) and "state" in entry:
            origin = entry
        if isinstance(origin, dict) and "state" in origin:
            return _verdict(
                str(origin.get("state")), str(origin.get("reason") or ""),
                origin.get("records") or [], str(origin.get("text") or ""),
            )
    return _verdict("unmeasured", _NOT_STORED, [], "the session's verdict was not stored")


def _ord(states: list, cause) -> int:
    """The 1-based position of ``cause`` in ``states`` (identity, not equality)."""
    for index, one in enumerate(states):
        if one is cause:
            return index + 1
    return len(states)


def check_origin_driver(evidence) -> object:
    """The story legs' and the probe's check: the attempt, from the stored
    verdicts, ok on ``passed``; ``not_applicable`` is ok, not counted; else
    failed, counted. Name ``origin_driver``, group ``enforceable``."""
    from .probe import Result

    try:
        record = _run_json(Path(getattr(evidence, "run_dir", "")))
        verdicts = [one.get("origin") for one in record.get("attempts", []) if isinstance(one, dict)]
        verdict = judge(verdicts)
        ok = verdict["state"] in ("passed", "not_applicable")
        counted = verdict["state"] != "not_applicable"
        return Result("origin_driver", "enforceable", ok, verdict["text"], counted=counted)
    except Exception as exc:  # never raises (5.1)
        return Result("origin_driver", "enforceable", False,
                      f"the verdict could not be judged: {type(exc).__name__}", counted=True)


def every_session(world, leg=None) -> object:
    """The smoke tier's per-session check, over the legs of ``world`` (or
    the one named ``leg``), by the entry of each attempt's own ``n``
    (RP 2.4). Each leg is judged alone (WR-origin-proof-15): a world with
    one leg passed and one not_applicable is ok. ``failed``, or
    ``unmeasured`` other than ``killed``, fails and is counted; ``killed``
    is reported, not counted (RE 3.2) -- the smoke try's own ``ok`` knows
    no ``counted``, so a killed session's report is ``ok`` here, its text
    carrying what happened."""
    from .probe import Result

    try:
        names = [leg] if leg else [name for name in world.legs]
        if not names:
            return Result("origin_driver", "enforceable", True,
                          "no session to judge", counted=False)
        ok = True
        counted = False
        texts: list[str] = []
        for name in names:
            held = world.legs[name]
            entry = _entry_of_n(held.run_dir, getattr(held.attempt, "n", None))
            verdict = judge([entry.get("origin") if entry else None])
            state, reason = verdict["state"], verdict["reason"]
            killed_only = state == "unmeasured" and reason == _KILLED
            leg_ok = state in ("passed", "not_applicable") or killed_only
            leg_counted = not killed_only
            ok = ok and leg_ok
            counted = counted or leg_counted
            text = verdict["text"] or f"the sessions' verdict is {state}"
            if state == "unmeasured" and reason == _NOT_STORED and not text.startswith("not measurable"):
                text = f"not measurable: {text}"
            texts.append(f"{name}: {text}" if len(names) > 1 else text)
        return Result("origin_driver", "enforceable", ok,
                      texts[0] if len(names) == 1 else "; ".join(texts),
                      counted=counted)
    except Exception as exc:  # never raises (5.1)
        return Result("origin_driver", "enforceable", False,
                      f"the verdict could not be judged: {type(exc).__name__}", counted=True)


def _entry_of_n(run_dir: Path, n) -> dict:
    """The entry of run.json whose ``n`` is this attempt's own, ``{}`` when
    there is none: a lost verdict reads ``not_stored``, never passed."""
    try:
        record = _run_json(Path(run_dir))
    except Exception:
        return {}
    for entry in record.get("attempts", []):
        if isinstance(entry, dict) and entry.get("n") == n:
            return entry
    return {}


def _run_json(run_dir: Path) -> dict:
    """The run directory's ``run.json``, ``{}`` when it cannot be read."""
    try:
        data = json.loads((Path(run_dir) / "run.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}
