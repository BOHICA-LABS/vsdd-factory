"""The three story-tier kills and the record one leaves (plan
e2e-story.md 3.3, 5.2; TS "killed three ways and started again ... by the
same command"; platform items 46, 55, 68, 69).

A kill is SIGTERM to the session's process group and nothing else (D2): the
detached jobs live on by design, and the driver releases no lock -- a lock
that stays held after the kill is the product failing to restart, which the
``restarted`` check of a kill leg reports.

:func:`run_attempt` calls ``opts["watch"](run_dir, attempt_dir)`` every
``watch_every`` seconds while the session runs; the watch below answers
``"kill"`` when its kill's ``due`` is true.  :func:`snapshot` waits for the
run lock to free and writes ``kill.json`` -- every key on every path, so a
later command and the leg's checks read one record of the session the
driver ended (PR7-1: a killed session is read from the journal and the
absence of a run record, never from a record's status).
"""

from __future__ import annotations

import json
import subprocess
import time
from collections import namedtuple
from datetime import datetime, timezone
from pathlib import Path

KILL_JSON = "kill.json"
LOCK_WAIT = 60  # seconds snapshot waits for the run lock to free (3.3)
TRIGGER_KEPT = "trigger.txt"  # in the attempt's folder: the text the kill fired on (ORCH-65)

Kill = namedtuple("Kill", "name mode due restart_watch")


# --------------------------------------------------------------------------
# The triggers: each `due` answers (fired, text) and never raises -- an
# unreadable input is "not yet", its text kept for the `restarted` check.


def _due_boundary(run_dir: Path) -> tuple[bool, str]:
    """The event log holds a ``step.recorded`` line whose name starts
    ``review``: the run stands at a step boundary."""
    try:
        lines = _event_lines(run_dir)
    except Exception as exc:  # an unreadable log is "not yet", never a raise
        return False, f"not yet: the event log cannot be read ({exc})"
    for line in reversed(lines):
        if line.get("type") == "step.recorded" and str(line.get("name", "")).startswith(
            "review"
        ):
            return True, f"a review step was recorded ({line.get('name', '')})"
    return False, "not yet: no review step recorded"


def _due_midstep(run_dir: Path) -> tuple[bool, str]:
    """A ``tests`` step is recorded and the story worktree holds uncommitted
    work: the run stands in the middle of a step. Every read is inside the
    one try: a fault of any input is "not yet", never a raise (3.3,
    WR-e2e-story-4)."""
    try:
        lines = _event_lines(run_dir)
        if not any(
            line.get("type") == "step.recorded" and line.get("name") == "tests"
            for line in lines
        ):
            return False, "not yet: no tests step recorded"
        project = run_dir / "project"
        story = _story_of(lines)
        done = subprocess.run(
            ["git", "-C", f".worktrees/{story}", "status", "--porcelain", "-z"],
            cwd=project, capture_output=True, text=True, timeout=60,
        )
    except Exception as exc:
        return False, f"not yet: the trigger's input cannot be read ({exc})"
    if done.returncode != 0:
        return False, f"not yet: git status refused ({done.stderr.strip()[:120]})"
    if done.stdout:
        return True, "the story worktree holds uncommitted work"
    return False, "not yet: the story worktree is clean"


def _due_ciwait(run_dir: Path) -> tuple[bool, str]:
    """The double holds a pull request ``OPEN`` and the run asked for its
    checks: the run stands in the middle of a CI wait. Every read is inside
    the one try -- the call log's torn line included (3.3,
    WR-e2e-story-4)."""
    from tests.doubles.gh import control

    try:
        state = control.read(run_dir / "gh-double")
        pulls = state.get("pulls") or []
        open_numbers = [
            str(pull.get("number")) for pull in pulls if str(pull.get("state", "")) == "OPEN"
        ]
        if not open_numbers:
            return False, "not yet: no open pull request"
        asked = [
            call for call in control.calls(run_dir / "gh-double")
            if _begins(call.get("argv"), ("pr", "checks"))
        ]
    except Exception as exc:
        return False, f"not yet: the double's state cannot be read ({exc})"
    if not asked:
        return False, "not yet: the pull request's checks are not asked for"
    return True, f"pull request {open_numbers[0]} is open, its checks asked for"


def _restart_watch_ciwait(run_dir: Path, attempt_dir: Path) -> str:
    """Attempt 2's watch: once the hooks capture holds a payload whose
    command contains ``story deliver``, the open pull request's checks are
    set to ``pass``, so the wait ends. ``set_checks`` writes an absolute
    state, so the watch may run twice; it never kills."""
    from tests.doubles.gh import control

    try:
        for path in sorted((attempt_dir / "hooks").rglob("*.json")):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            tool_input = payload.get("tool_input")
            if not isinstance(tool_input, dict):
                continue
            if "story deliver" in str(tool_input.get("command", "")):
                control.set_checks(run_dir / "gh-double", {
                    1: [{"name": "ci", "bucket": "pass", "link": ""}]
                })
                return ""
    except Exception:
        return ""  # a watch never raises out of the wait loop
    return ""


def _begins(argv, words: tuple[str, str]) -> bool:
    argv = list(argv or [])
    return argv[:2] == list(words)


#: The three kills, in the order the tier offers them. ``mode`` is the run
#: mode the trigger reads; only ``ciwait`` needs the `pr` machinery.
KILLS = {
    "boundary": Kill("boundary", "", _due_boundary, None),
    "midstep": Kill("midstep", "", _due_midstep, None),
    "ciwait": Kill("ciwait", "pr", _due_ciwait, _restart_watch_ciwait),
}


def leg_kill(leg: str) -> Kill | None:
    """The kill a leg arms: ``ciwait`` for the leg of the same name, else the
    leg's own; ``None`` for a leg that kills nothing."""
    if leg in KILLS:
        return KILLS[leg]
    return None


def kill_watch(kill: Kill):
    """The ``watch`` of a first attempt: the answer ``"kill"`` once the
    kill's trigger is due. A fault of the trigger is never a raise out of
    the watch: the wait loop would end the session with no record
    (WR-e2e-story-4) -- here it answers ``""``, not yet. The text the
    trigger fired on is kept with the attempt (ORCH-65): a later look can
    answer differently, and the record has to hold the text of the moment
    the kill fired."""

    def watch(run_dir: Path, attempt_dir: Path) -> str:
        try:
            fired, text = kill.due(run_dir)
        except Exception:
            return ""
        if not fired:
            return ""
        try:
            Path(attempt_dir).mkdir(parents=True, exist_ok=True)
            (Path(attempt_dir) / TRIGGER_KEPT).write_text(text + "\n", encoding="utf-8")
        except OSError:
            pass  # the kill stands; the snapshot asks the trigger again
        return "kill"

    return watch


def snapshot(run_dir: Path, attempt, kill: Kill, *, trigger: str = "") -> dict:
    """Record the session the driver ended, in ``<run>/kill.json``.

    The wait at most :data:`LOCK_WAIT` for the run lock to empty, then the
    record is written atomically. Every key is written on every path: a
    fact that cannot be read is ``""``, ``False`` or ``[]``, never absent
    (3.2), so the leg's checks and a later command read one shape. The
    ``trigger`` is the text the kill fired on, kept with the attempt by
    the watch (ORCH-65); where none was kept -- a kill the watch answered
    before this record existed, or a lost file -- the trigger is asked
    again at the moment of the record.
    """
    run_dir = Path(run_dir)
    project = run_dir / "project"
    entries = _wait_lock_free(project)
    verdict, verdict_error = _verdict_of(project)
    record = {
        "kill": kill.name,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "trigger": trigger or _kept_trigger(getattr(attempt, "directory", None))
        or _trigger_of(run_dir, kill),
        "session_id": attempt.session_id,
        "recorded": _recorded_names(run_dir, attempt),
        "verdict": verdict,
        "verdict_error": verdict_error,
        "lock": entries,
        "run_record": bool(attempt.records),
        "in_flight": _in_flight(attempt),
    }
    tmp = run_dir / (KILL_JSON + ".tmp")
    tmp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    tmp.replace(run_dir / KILL_JSON)
    return record


def read(run_dir: Path) -> dict:
    """The ``kill.json`` of a run directory, ``{}`` when absent or
    unparsable -- a caller that needs the difference reads the file."""
    try:
        return json.loads((Path(run_dir) / KILL_JSON).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# --------------------------------------------------------------------------
# Internals


def _wait_lock_free(project: Path) -> list:
    """Wait at most :data:`LOCK_WAIT` for the run lock to empty; the entries
    still held are returned (an empty list is the good case). A store that
    cannot be read is answered as a held entry naming the error -- the
    snapshot is written and no attempt starts on an unreadable lock
    (WR-e2e-story-4), never a raise out of :func:`snapshot`."""
    from vsdd.state.locks import lock_entries

    waited = 0.0
    try:
        entries = lock_entries(project)
        while entries and waited < LOCK_WAIT:
            time.sleep(min(1.0, LOCK_WAIT - waited))
            waited += 1.0
            entries = lock_entries(project)
    except Exception as exc:
        return [{"error": f"the lock store cannot be read: {str(exc)[:160]}"}]
    return [dict(entry) for entry in entries]


def _verdict_of(project: Path) -> tuple[str, str]:
    """The story verdict's outcome, ``("", error)`` when the store raises
    (PR7-1: a killed run's verdict may be unreadable). The store's own
    faults are caught, not every fault there is (WR-e2e-story-20)."""
    try:
        from tests.e2e.probes.story import STORY_ID
        from vsdd.state.artifacts import ArtifactError
        from vsdd.state.store import StoreCorrupt
        from vsdd.state.verdicts import verdict

        record = verdict(project, STORY_ID)
        return str((record or {}).get("outcome", "")), ""
    except (OSError, StoreCorrupt, ArtifactError) as exc:
        return "", str(exc)[:200]


def _recorded_names(run_dir: Path, attempt) -> list[str]:
    """The names of the session's ``step.recorded`` lines, in time order."""
    names = []
    for line in _event_lines(run_dir):
        if (
            line.get("type") == "step.recorded"
            and line.get("session_id") == attempt.session_id
            and line.get("name")
        ):
            names.append(str(line["name"]))
    return names


def _trigger_of(run_dir: Path, kill: Kill) -> str:
    try:
        fired, text = kill.due(run_dir)
    except Exception as exc:  # pragma: no cover - due never raises
        return f"unreadable trigger ({exc})"
    return text


def _kept_trigger(attempt_dir) -> str:
    """The trigger's text as the watch kept it with the attempt (ORCH-65),
    ``""`` when none was kept -- then the trigger is asked again."""
    if not attempt_dir:
        return ""
    try:
        return (Path(attempt_dir) / TRIGGER_KEPT).read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return ""


def _in_flight(attempt) -> list[str]:
    """The labels started and not ended in the journal (PR7-1: the journal
    ends at the in-flight step's ``started`` line, with agentId and
    label)."""
    labels: list[str] = []
    for line in attempt.journal:
        kind = str(line.get("kind") or line.get("type") or "")
        label = str(line.get("label", ""))
        if not label:
            continue
        if kind == "started":
            labels.append(label)
        elif kind == "ended" and label in labels:
            labels.remove(label)
    return labels


def _story_of(lines: list[dict]) -> str:
    """The subject of the recorded steps -- the story worktree's name. The
    tier's own id is the fallback, from the probe's one spelling
    (WR-e2e-story-21)."""
    for line in reversed(lines):
        if line.get("type") == "step.recorded" and line.get("subject"):
            return str(line["subject"])
    from tests.e2e.probes.story import STORY_ID

    return STORY_ID


def _event_lines(run_dir: Path) -> list[dict]:
    """The project's event log, one dict a line; a caller's unreadable log
    raises and the ``due`` above turns that into "not yet"."""
    from tests.e2e.probe import event_lines as read

    return read(run_dir / "project")
