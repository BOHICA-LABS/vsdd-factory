"""``vsdd status`` and ``vsdd status --fix`` (commands/status.md; plan
widen/wave-2/status.md 3.2, 3.3).

Read-only: it computes the report and writes nothing. ``--fix`` also runs
the safe repairs, then flushes. The human text is the briefing, rendered
from the one object, then ``Lock:``, ``Stories:``, ``Problems:`` each with
its ``Fix:``, and ``Repairs:``. Nothing here starts a session; the caller
marker only names the session the "in this session" lines are about.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ..cli.dispatch import Command, Reply, Refuse
from . import status_report
from .callers import caller
from .store import root_of

_SUMMARY = "the read-only status report with the exact next command (--fix repairs what is safe)"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--wave", metavar="W", default="", help="report one wave's stories")
    parser.add_argument(
        "--fix", action="store_true", help="repair what is safe to repair, then flush"
    )


def run(inv, args) -> Reply:
    if args.fix and args.wave:
        raise Refuse("--fix takes no --wave: the repairs are not a wave's")
    root = _root_of(inv)
    obj = status_report.status(root, events_dir=_events_dir(inv, root))
    obj = _restore_route_fault(obj, inv)
    error = ""
    ok = True
    if obj["condition"] == "none":
        problem = (obj["problems"] or [{}])[0]
        raise Refuse(problem.get("text", "this is not an initialised vsdd-factory project"))
    if obj["condition"] in ("legacy", "unmounted"):
        problem = (obj["problems"] or [{}])[0]
        return _error_reply(obj, problem.get("text", ""))
    if args.wave and not _wave_known(obj, args.wave):
        known = ", ".join(sorted((obj.get("cycle") or {}).get("waves", {}))) or "none"
        return _error_reply(obj, f"no wave {args.wave} in the plan (waves: {known})")

    session = _session_of(inv, root)
    problems = _section_checks(root, obj, inv)
    obj["problems"].extend(problems)
    status_report.fit(obj)

    repairs: list[dict] = []
    if args.fix:
        repairs = _repairs(root, obj)
        failed = [item for item in repairs if item["state"] == "failed"]
        if failed:
            ok = False
            error = failed[0]["detail"]
    wave_view = _wave_view(root, obj, args.wave)
    # The command's own keys join the object before the last fit, so what is
    # printed is what was fitted (finding ORCH-415): the bound is the printed
    # object's — the design's "``bin/vsdd status --json`` is under
    # OBJECT_BYTES" (wave-4 RESOLUTIONS-state P7; the spec: "the rendered
    # object stays under 8,192 bytes"). The first fit above stays: the
    # repairs and the wave view read the fitted object.
    obj.update({"ok": ok, "error": error, "repairs": repairs, "wave": wave_view})
    status_report.fit(obj)
    # the rows' report verbs, before the text renders, so a faulting report
    # joins the problems the text prints (plan 3.3)
    report_lines = _section_report(obj)
    return Reply(
        ok=ok,
        data=obj,
        text=_text(obj, session, repairs, wave_view, report_lines),
    )


def _restore_route_fault(obj: dict, inv) -> dict:
    """The pass's sentence A: the object is built with the wall's word
    where the route's error names a holdout place; the command that holds
    the caller puts the full text back for a caller the wall admits. The
    full text reaches the command by :func:`status_report.take_route_fault`,
    the one-slot channel no other reader of the object is handed — the
    object this command reads carries no key — and a caller the wall does
    not admit keeps the wall's word."""
    full = status_report.take_route_fault()
    if full is None:
        return obj
    from .artifacts import reads_holdout

    if not reads_holdout(inv):
        return obj
    next_args = ((obj.get("next") or {}).get("args") or {})
    if next_args.get("reason") == full["shown_reason"]:
        next_args["reason"] = full["reason"]
    for problem in obj.get("problems", []):
        if problem.get("code") != "section_failed":
            continue
        if problem.get("text") == full["shown_text"] and (
            full["shown_detail"] is None
            or problem.get("detail") == full["shown_detail"]
        ):
            problem.clear()
            problem.update(full["problem"])
            break
    return obj


def _root_of(inv) -> Path:
    """The project root: the dispatcher's answer, else the nearest ancestor
    of the start directory holding ``.git`` — a call from a subdirectory of
    a legacy or unmounted project answers with that project's condition, not
    ``none`` (plan 3.2, finding WR-status-7). The walk stops at the home
    directory, never above it."""
    if inv.root is not None:
        return inv.root
    home = Path(str(inv.environ.get("HOME", "") or Path(inv.start).anchor)).resolve()
    current = Path(inv.start).resolve()
    while True:
        if (current / ".git").exists():
            return current
        if current == current.parent or current == home:
            # no repository anywhere above: detect answers "none" of the start
            return Path(inv.start)
        current = current.parent


def _error_reply(obj: dict, message: str) -> Reply:
    """A refused condition in text mode prints the message, not the whole
    object as JSON (finding WR-status-7)."""
    return Reply(
        ok=False,
        data={**obj, "ok": False, "error": message, "repairs": [], "wave": {}},
        text=message + "\n",
    )


def _repairs(root, obj: dict) -> list[dict]:
    out: list[dict] = []
    skipped = False
    for repair in _section_repairs():
        if skipped:
            out.append(
                {
                    "id": repair.id,
                    "state": "skipped",
                    "detail": "the mount is not repaired",
                    "removed": 0,
                }
            )
            continue
        try:
            answer = dict(repair.run(root, obj))
        except Exception as exc:
            answer = {
                "id": repair.id,
                "state": "failed",
                "detail": f"{type(exc).__name__}: {exc}",
                "removed": 0,
            }
        out.append(answer)
        if repair.id == "mount" and answer.get("state") == "failed":
            skipped = True
    _flush(root, out)
    return out


def _section_checks(root, obj: dict, inv) -> list[dict]:
    """One loop over the section rows, each in a try (plan 3.3): a row's
    ``checks`` joins the problems; a row that raises answers
    ``check_failed`` naming the section, never silence. Where the error's
    text names a place at or under the holdout, a caller the wall does not
    admit reads the wall's word through (G3)(a)'s one home (the pass's
    (G11)); every other error, and every admitted caller's error, reads
    the base's line."""
    from .status_checks import _WALL_REMEDY, _walled_error_line

    problems: list[dict] = []
    for section in status_report.SECTIONS:
        module = status_report.verbs_of(section)
        checks = getattr(module, "checks", None) if module is not None else None
        if checks is None:
            continue
        try:
            problems.extend(checks(root, obj, inv))
        except Exception as exc:
            line = _walled_error_line(exc, inv)
            if line is None:
                problems.append(
                    {
                        "code": "check_failed",
                        "text": f"the {section.id} section's checks could not run: {exc}",
                        "fix": "fix what it names, then run vsdd status again",
                    }
                )
            else:
                problems.append(
                    {
                        "code": "check_failed",
                        "text": f"the {section.id} section's checks could not run: {line}",
                        "fix": _WALL_REMEDY,
                    }
                )
    return problems


def _section_repairs() -> list:
    """The repair table of every row, in row order (the core's first)."""
    out: list = []
    for section in status_report.SECTIONS:
        module = status_report.verbs_of(section)
        repairs = getattr(module, "REPAIRS", ()) if module is not None else ()
        out.extend(repairs or ())
    return out


def _flush(root, repairs: list[dict]) -> None:
    """The one write of ``--fix``: the flush after the repairs. Skipped when
    the mount is not ready again — there is nothing sound to flush onto."""
    from ..config import ConfigError
    from .commits import flush
    from .gitrun import GitError
    from .store import StoreBusy, StoreRefused

    mount = next((item for item in repairs if item.get("id") == "mount"), None)
    if mount is not None and mount.get("state") not in ("done", "nothing"):
        return
    try:
        flush(root_of(root), "status --fix")
        repairs.append({"id": "flush", "state": "done", "detail": "", "removed": 0})
    except (StoreBusy, StoreRefused, GitError, ConfigError, OSError) as exc:
        repairs.append({"id": "flush", "state": "failed", "detail": str(exc), "removed": 0})


def _wave_known(obj: dict, wave: str) -> bool:
    cycle = obj.get("cycle") or {}
    return wave in (cycle.get("waves") or {})


def _wave_view(root, obj: dict, wave: str) -> dict:
    """The named wave's stories with their positions, straight from the plan
    closure — never a filter over the object's fitted 30 (finding
    WR-status-8). Empty when no wave is named."""
    if not wave:
        return {}
    from .cycles import closure_read
    from .story_unit import position

    cycle_id = str((obj.get("cycle") or {}).get("id", ""))
    plan = closure_read(root, cycle_id, "plan", "") or {}
    stories = list(((plan.get("waves") or {}).get(wave)) or [])
    rows = []
    for story in stories:
        try:
            pos = position(root, cycle_id, str(story))
        except Exception:
            pos = ""
        rows.append({"id": str(story), "position": pos})
    return {
        "id": wave,
        "state": (obj.get("cycle") or {}).get("waves", {}).get(wave, ""),
        "stories": rows,
    }


def _events_dir(inv, root):
    """The project's events directory, read from the invocation's
    environment and not from ``os.environ`` (finding WR-status-7)."""
    try:
        from ..events import events_dir_of

        return events_dir_of(inv.environ, root)
    except Exception:
        return None


def _session_of(inv, root) -> str:
    if not inv.caller_key:
        return ""
    try:
        marker = caller(inv.caller_key, project=root)
    except Exception:
        return ""
    return str((marker or {}).get("session_id", ""))


def _section_report(obj: dict) -> list[str]:
    """One loop over the rows' ``report`` verbs, in row order, each in a
    ``try`` (plan 3.3): a verb answers report lines; a raise is a
    ``section_failed`` that joins the problems."""
    out: list[str] = []
    for section in status_report.SECTIONS:
        module = status_report.verbs_of(section)
        if module is None:
            continue  # the object's collect loop named it; one fault, one problem
        report = getattr(module, "report", None)
        if report is None:
            continue
        try:
            out.extend(str(line) for line in report(obj))
        except Exception as exc:
            status_report.section_failed(
                obj.get("problems", []), f"the {section.id} section's report raised: {exc}"
            )
    return out


def _text(obj: dict, session: str, repairs: list[dict], wave_view: dict, report_lines: list[str]) -> str:
    lines: list[str] = [status_report.render(obj, session)]
    lines.append("")
    if wave_view:
        lines.append(f"Wave {wave_view.get('id', '')} ({wave_view.get('state', '')}):")
        for row in wave_view.get("stories", []):
            lines.append(f"  {row.get('id', '')}: {row.get('position', '')}")
    lines.append(_lock_line(obj))
    lines.append("Stories:")
    for row in obj.get("stories", []):
        lines.append(f"  {row.get('id', '')}: {row.get('position', '')}")
    more = int(obj.get("stories_more", 0))
    if more:
        lines.append(f"  …and {more} more")
    # after a --fix these are the findings from before the repairs ran
    # (finding WR-status-13): the label says so
    lines.append("Problems (found before the repairs):" if repairs else "Problems:")
    if not obj.get("problems"):
        lines.append("  none")
    for problem in obj.get("problems", []):
        lines.append(f"  [{problem.get('code', '')}] {problem.get('text', '')}")
        if problem.get("fix"):
            lines.append(f"    Fix: {problem['fix']}")
    if int(obj.get("problems_more", 0)):
        lines.append(f"  …and {obj['problems_more']} more")
    if report_lines:
        lines.append("Sections:")
        lines.extend(report_lines)
    if repairs:
        lines.append("Repairs:")
        for item in repairs:
            lines.append(
                f"  {item.get('id', '')}: {item.get('state', '')} {item.get('detail', '')}".rstrip()
            )
    return "\n".join(lines) + "\n"


def _lock_line(obj: dict) -> str:
    locks = obj.get("locks") or []
    if not locks:
        return "Lock: none"
    entry = locks[0]
    return (
        f"Lock: held by run {entry.get('run', '')} ({entry.get('workflow', '')} "
        f"{entry.get('subject', '')}), session {entry.get('session', '')}, "
        f"seen {entry.get('seen', '')}"
    )


COMMANDS = (
    Command(words=("status",), summary=_SUMMARY, run=run, configure=configure, needs="none"),
)
