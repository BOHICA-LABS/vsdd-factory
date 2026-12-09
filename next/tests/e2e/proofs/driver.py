"""The loop that plays a proof (plan 5.2, D1 to D4; the stops of 5.1).

One loop over the table of 5.2: a snapshot is taken after the build and
after every act; ``--until`` is judged on each snapshot an act produced,
never on the build's; else the first row that applies -- a fault; an
opening row not yet done; the phase's goal; an answerable decision, typed
into the driving session by the real ``decisions`` rule (D2); a workflow
next, driven; a person's word. Before a session: the turns at
``max_turns``, and ``--total`` against the booked sum plus the turn's cap.

D1: a proof is data played by one loop -- a correction after a rehearsal is
a row of the script, never code. The driver deletes nothing and signals no
process but through ``PB.run_attempt`` (5.3). A session's prompt count is
``denials + refused_steps``, e2e-smoke D6's definition, the one there is.
"""

from __future__ import annotations

import json
import os
import pty
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from tests.e2e.probe import run_attempt
from tests.e2e.proofs.projects import Failed, Refused, check_destination, heads_of
from tests.e2e.proofs.record import KEEP, Bookkeeper
# One home (PD-4): the acts, the reserved row ids and the decision-id
# pattern live in the script loader; the driver re-exports them (WR-17
# asks for ``DR.ACTS`` by the plan's 3.3 and 4.2).
from tests.e2e.proofs.script import ACTS  # noqa: F401  (re-exported, DR.ACTS)
from tests.e2e.proofs.script import DECISION_ID_RE  # noqa: F401  (re-exported)
from tests.e2e.proofs.script import RESERVED_IDS  # noqa: F401  (re-exported)

STATUS_SECONDS = 120   # 5.1: a status that takes over 120 s is a fault
WATCH_SECONDS = 2.0    # D4: the watch's pace while a session runs

#: The id of the build's snapshot (WR-11: the build is 0, turn ``n``'s
#: snapshot is ``n``).
BUILD_SNAPSHOT = 0

#: The binary the command plays when no ``--claude`` is given.
DEFAULT_CLAUDE = "claude"

#: ORCH-417, ORCH-420 (WR-C1-1): the refusal a test meets when it would
#: play the default binary. No variable switches it off -- the real tiers
#: are played by ``run.py`` and ``tier.py`` from a shell or a workflow job,
#: never under pytest.
PYTEST_REFUSAL = ("the default claude is not played under a test: a test "
                  "passes --claude <a stand-in> and --claude-home <a temp folder>")


class Stop(Exception):
    """One stop of 5.2 or 5.1, carried out of the loop. ``answer`` carries
    the decide line a ``needs_person`` resume types again (--say)."""

    def __init__(self, reason: str, detail: str = "", answer: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail
        self.answer = answer


def is_session_turn(turn: dict) -> bool:
    """Whether one turn of the record holds a session (an attempt)."""
    return turn.get("attempt") is not None


def clean_environ() -> dict:
    """The driver's environment for a command it runs as the person: the
    caller's, less every ``VSDD_*`` and ``CLAUDE*`` variable (RD 3.1's
    terminal and commit acts; WR-22: no ``CLAUDE*`` variable is kept)."""
    return {
        key: value for key, value in os.environ.items()
        if not key.startswith("VSDD_") and not key.startswith("CLAUDE")
    }


def tools_of(word: str) -> str:
    """The tools a cap names: ``none``, ``story``, ``spike`` (D3)."""
    from tests.e2e.probes.story import ALLOWED_TOOLS, SPIKE_TOOLS

    return {"none": "", "story": ALLOWED_TOOLS, "spike": SPIKE_TOOLS}.get(word, "")


def _probe(run_dir, prompt: str, workflow: str, tools: str, budget) -> object:
    """One session's probe. Its environment is the leg ``pr``'s (the tie
    4.1 asks for): ``LG.probe_for("pr", run_dir).env`` carries
    ``GH_DOUBLE_STATE``, so a session's ``gh`` calls reach the run's test
    double whatever a login shell does (ORCH-108; WR-2). The figure is the
    cap's, with no default (WR-3): the loader refuses a cap that names no
    figure for the tier, so a session is never played with none."""
    from tests.e2e.probe import Probe
    from tests.e2e.legs import probe_for

    if budget is None:
        raise ValueError("a session plays with no cap figure: the loader "
                         "refuses a cap with no usd for the tier")
    money = float(budget)
    return Probe(
        name="proof",
        prompt=prompt,
        overlay="",
        workflow=workflow,
        allowed_tools=tools,
        budget_usd={"cheap": money, "*": money},
        timeout_minutes={"cheap": 20, "*": 20},
        agent_budget=900,
        env=dict(probe_for("pr", Path(run_dir)).env),
        checks=(),
    )


@dataclass
class Driver:
    """What one run of the command keeps: the script, the run directory and
    the state the loop and the record read."""

    script: object
    run_dir: Path
    tier: str = "cheap"
    claude_bin: str = DEFAULT_CLAUDE
    claude_home: str = ""
    total_usd: float | None = None
    until: str = ""
    #: The ``--until`` conditions as the command received them, word for
    #: word, for the never-held detail (WR-6).
    until_text: str = ""
    say: str = ""
    #: Whether ``--say`` has been typed by THIS call of the command (WR-7):
    #: a flag on the driver, not a reading of the record's rows, so a
    #: printed ``--say`` remedy is typed once per call -- a resume types it
    #: again whatever an earlier call typed.
    say_typed: bool = False
    project: Path = None  # type: ignore[assignment]
    plugin: Path = None  # type: ignore[assignment]
    double: Path = None  # type: ignore[assignment]
    project_summary: dict = field(default_factory=dict)
    script_reference: dict = field(default_factory=dict)

    #: The turn rows, in order (3.2's ``turns``).
    turns: list = field(default_factory=list)
    #: How many snapshots lie on disk; the build's is :data:`BUILD_SNAPSHOT`.
    snapshots: int = BUILD_SNAPSHOT
    #: The watch's faults, 50 at most.
    watch_faults: list = field(default_factory=list)
    #: The fingerprint of the snapshot the last act acted on, and the row
    #: kind it served (5.2's no-progress rule).
    last_fingerprint: str = ""
    last_row: str = ""
    #: The newest session that ended by itself, by its session id: what a
    #: reply resumes. A killed session is never resumed.
    newest_self_ended: str = ""
    #: The index of the phase being played.
    phase_index: int = 0
    #: Per-session largest reported figure (ORCH-189), and the refusals
    #: already counted per session (a resumed session's folder repeats its
    #: earlier records).
    book: Bookkeeper = field(default_factory=Bookkeeper)
    _refused_seen: dict = field(default_factory=dict)
    _refused_anonymous: int = 0
    #: The watch's own bookkeeping: relpath -> (size, mtime_ns).
    _kept_seen: dict = field(default_factory=dict)
    #: Caps raised on the command line (``--raise NAME=USD[,MINUTES]``): a
    #: caps name to a ``(usd, minutes)`` pair, each never lowered.
    raises: dict = field(default_factory=dict)
    #: Whether ``--until`` has held on a snapshot the run produced (WR-6).
    until_held: bool = False
    #: What the stale-lock wait read, when one was due (the launch, G(4)).
    lock_note: str = ""
    #: The interim record's write failures, each named (WR-18).
    recorder_errors: list = field(default_factory=list)
    #: Called after every act (through :meth:`snapshot`) so the record is on
    #: disk between the acts; the command sets it.
    recorder: object = None

    def cap_for(self, name: str) -> dict:
        """The caps ``name`` at this run's tier, with the command line's
        raises applied: a raise never lowers the script's cap."""
        table = self.script.cap_for(name, self.tier)
        raised = (self.raises or {}).get(name)
        if raised:
            if raised[0] and table["usd"] is not None:
                table["usd"] = max(float(table["usd"]), float(raised[0]))
            if raised[1]:
                table["minutes"] = max(int(table["minutes"] or 0), int(raised[1]))
        return table

    # ------------------------------------------------------------------
    # Phases and rows

    def phase(self):
        return self.script.phases[self.phase_index]

    def done_rows(self) -> set:
        """The opening-row ids whose act stands (5.2, row 2). The row's
        NEWEST turn that carries an attempt decides (ORCH-370;
        WR-proof-drivers-C2-1): a row reads undone only while that newest
        turn was a server-error session -- a later turn of the row that
        held ends the row's business though an earlier turn of it died on
        the platform's error, so the resume plays on and never plays the
        row again."""
        done = {str(turn.get("row", "")) for turn in self.turns}
        newest: dict = {}
        for turn in self.turns:
            row = str(turn.get("row", ""))
            if not row or turn.get("attempt") is None:
                continue
            newest[row] = turn
        for row, turn in newest.items():
            stored = Path(self.run_dir) / f"attempt-{turn['attempt']}" / "result.json"
            try:
                result = json.loads(stored.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if _api_error_status(result):
                done.discard(row)
        return done

    def next_open_row(self):
        """The first opening row of the phase that is not done (row 2)."""
        done = self.done_rows()
        for row in self.phase().open:
            if row.id not in done:
                return row
        return None

    def advance(self) -> str | None:
        """Row 3: the next phase's name, or ``None`` after the last."""
        if self.phase_index + 1 >= len(self.script.phases):
            return None
        self.phase_index += 1
        return self.phase().name

    # ------------------------------------------------------------------
    # The resume's recovery of a session a kill left behind (ORCH-677)

    def _session_started(self, attempt_dir: Path) -> bool:
        """Whether the session of ``attempt-<n>`` was started: the pid file
        stands, for run_attempt writes it right behind the start
        (ORCH-1569). A folder that holds the ``command.json`` alone was
        never started: it is no turn that happened, and its row is typed
        again by the resume."""
        return (Path(attempt_dir) / "pid").is_file()

    def _say_command_alone(self, n: int, exit_code: int | None = None,
                           recovered: bool = False) -> None:
        """The line the recovery says, on stderr, for an attempt whose
        folder holds no pid -- said only where this resume types the
        attempt's row, the caller gating the call on ``_command_row``
        naming a row that is not done (co-final-product-315-C2-2). The
        folder loop says the command-alone line (ORCH-1569); a turn the
        record already recovered says what was read, that the turn stays
        ``recovered`` (co-final-product-315-C2-2); an entry that holds an
        exit code says the session was started and ended before its pid
        was written (ORCH-1751)."""
        if exit_code is not None:
            print(f"attempt-{n} was started and ended before its pid was "
                  f"written (exit {exit_code}); its row is typed again",
                  file=sys.stderr)
        elif recovered:
            print(f"attempt-{n}: no pid, the session was never started; "
                  f"the turn stays recovered", file=sys.stderr)
        else:
            print(f"attempt-{n} holds the command alone: no pid, the "
                  f"session was never started; its row is typed again",
                  file=sys.stderr)

    def recover_killed(self) -> None:
        """A session killed together with the driver (the launcher's clock, a
        person's Ctrl-C) stands in no run.json entry and in no turn when
        its record was not yet written; played as an opening row, the
        resume typed the row a second time. Before the loop, an attempt
        folder that holds a ``command.json`` and stands in no turn and in
        no run.json entry becomes a turn ``recovered`` with ``killed``
        true and ITS ROW AND PHASE READ FROM THE COMMAND IT TYPED, and a
        turn the record already recovered (run.py's own read of the
        entries) takes its row and phase from the command too. The row is
        read among the opening rows not already done, of the phase being
        played and the phases after it, and a prompt that names no
        candidate stays ``recovered`` in the phase being played
        (co-final-product-269-C1-1). A folder is a turn that happened only
        where the session was started: ``attempt-<n>/pid`` stands
        (ORCH-1569) -- run_attempt writes it right behind the start, and a
        folder that holds the command alone is left out of the turns, its
        row typed again by this resume, said in one line where this resume
        types the row. The same gate
        holds over a turn the record already recovered: one whose folder
        holds no pid is not named by its command either, it stays
        ``recovered`` in the phase being played, and the opening row is
        typed again (co-final-product-315-C1-1). The line the recovery
        says for such a folder is said once, only where this resume in
        fact types the row, and an entry that holds an exit code names the
        session started and ended before its pid was written
        (co-final-product-315-C2-2, ORCH-1751). The phase being
        played is kept, so the opening row reads done for the purpose of
        not typing it again, while the loop's drive row takes up the run
        the status names (ORCH-677)."""
        from tests.e2e import probe as pb

        entries = pb.run_record(self.run_dir).get("attempts") or []
        entry_ns = {entry.get("n") for entry in entries if isinstance(entry, dict)}
        entry_codes = {entry.get("n"): entry.get("exit_code")
                       for entry in entries if isinstance(entry, dict)}
        seen = {turn.get("attempt") for turn in self.turns
                if turn.get("attempt") is not None}
        # The phase being played is the record's last turn that is not a
        # recovered one: run.py's resume-time recovery stamps its own turn
        # with the first phase, and a recovered turn's phase names nothing
        # the record was playing (co-final-product-269-C1-1).
        playing = ""
        for turn in reversed(self.turns):
            if turn.get("row") != "recovered":
                playing = str(turn.get("phase", ""))
                break
        done = self.done_rows()
        changed = False
        for turn in self.turns:
            if turn.get("row") != "recovered" or turn.get("attempt") is None:
                continue
            attempt_dir = Path(self.run_dir) / f"attempt-{turn['attempt']}"
            # co-final-product-315-C1-1, the second case of ORCH-1569's
            # class: a turn the record's own recovery made of an entry whose
            # session was never started -- attempt-<n>/pid missing -- is not
            # named by its command either. The turn stays `recovered`, in
            # the phase being played, and the opening row is typed again.
            started = self._session_started(attempt_dir)
            if not started:
                # co-final-product-315-C2-2: the line is said only where
                # this resume types the attempt's row -- _command_row names
                # an opening row that is not done; a row typed since, or a
                # prompt that names no opening row, says nothing.
                row_named, _row_phase = self._command_row(
                    attempt_dir, playing, done)
                if row_named:
                    self._say_command_alone(
                        turn["attempt"], recovered=True,
                        exit_code=entry_codes.get(turn["attempt"]))
                if playing and turn.get("phase") != playing:
                    turn["phase"] = playing
                    changed = True
                continue
            row_id, phase_name = self._command_row(attempt_dir, playing, done)
            if row_id:
                turn["row"], turn["phase"] = row_id, phase_name
                changed = True
            elif playing and turn.get("phase") != playing:
                # no candidate: the turn stays `recovered`, in the phase
                # that was being played
                turn["phase"] = playing
                changed = True
        for attempt_dir in pb._attempt_dirs(Path(self.run_dir)):
            n = pb._n_of(attempt_dir)
            if not (attempt_dir / "command.json").is_file() \
                    or n in seen or n in entry_ns:
                continue
            if not self._session_started(attempt_dir):
                # ORCH-1569: command.json is written before the session is
                # started and the pid right behind the start; a folder that
                # holds the command alone is no turn that happened -- its
                # row is typed again by this resume, and the driver says so
                # where this resume in fact types the row
                # (co-final-product-315-C2-2).
                candidate, _phase = self._command_row(
                    attempt_dir, playing, done)
                if candidate:
                    self._say_command_alone(n)
                continue
            self.turns.append(self._recovered_turn(attempt_dir, n, playing, done))
            changed = True
        if changed:
            # The record's phase is the last turn's phase, else the first:
            # the same rule run.py's recovery applies to the record's turns,
            # applied to the turns the recovery gained.
            names = [phase.name for phase in self.script.phases]
            last = str(self.turns[-1].get("phase", ""))
            if last in names:
                self.phase_index = names.index(last)

    def _command_row(self, attempt_dir: Path, playing: str, done: set) -> tuple:
        """The ``(row id, phase name)`` the attempt's own command.json typed:
        the prompt the session was started with is an opening row's own text
        word for word -- ``probe._command`` passes the row's text after
        ``-p`` -- so the WHOLE prompt names the row
        (co-final-product-269-C1-1: the first word alone read a killed
        drive session of a later phase as an earlier phase's opening row).
        Of the rows the prompt names -- taken among the opening rows not
        already done, of the phase being played and the phases after it --
        the one nearest the phase being played stands; a prompt no
        candidate names (a drive row, a decision) names no row, and the
        phase being played stands."""
        from tests.e2e import probe as pb

        parsed = pb._json_quiet(Path(attempt_dir) / "command.json")
        argv = parsed.get("argv") if isinstance(parsed, dict) else None
        prompt = ""
        if isinstance(argv, list):
            for index, word in enumerate(argv):
                if word == "-p" and index + 1 < len(argv):
                    prompt = str(argv[index + 1])
                    break
        if not prompt.strip():
            return "", playing
        names = [phase.name for phase in self.script.phases]
        start = names.index(playing) if playing in names else 0
        for phase in self.script.phases[start:]:
            for row in phase.open:
                if row.act in ("session", "reply") \
                        and row.id not in done \
                        and row.text == prompt:
                    return row.id, phase.name
        return "", playing

    def _recovered_turn(self, attempt_dir: Path, n: int, playing: str,
                        done: set) -> dict:
        """The turn of an attempt the record lacks: ``killed``, its row and
        phase read from the command it typed, its figures the zeros of a
        session that answered nothing the record could read. The caller
        gates on ``attempt-<n>/pid`` (ORCH-1569): the session was started
        here -- a folder that holds the command alone is no turn."""
        from tests.e2e import probe as pb

        row_id, phase_name = self._command_row(attempt_dir, playing, done)
        if not row_id:
            row_id, phase_name = "recovered", (playing or self.phase().name)
        return {
            "n": len(self.turns) + 1,
            "phase": phase_name,
            "row": row_id,
            "act": "session",
            "prompt": "(the session the last run left)",
            "into": "",
            "session_id": pb._session_id_of(attempt_dir, None),
            "attempt": n,
            "tools": "",
            "workflow": "",
            "decision": None,
            "exit_code": None,
            "killed": True,
            "seconds": 0.0,
            "cost_usd": 0.0,
            "agent_starts": 0,
            "denials": 0,
            "refused_steps": 0,
            "runs": [],
            "origin": {},
            "expect": "",
            "snapshot": self.snapshots,
        }

    # ------------------------------------------------------------------
    # Snapshots

    def snapshot(self) -> dict:
        """One snapshot of 3.2: ``vsdd status --json``, each branch and tag
        with its commit (a member's as ``<name>:<ref>``), and a fault when
        5.1 says so. Written atomically to ``snapshots/<n>.json``: the
        build's snapshot is 0, the snapshot taken after turn ``n`` is ``n``
        (WR-11). The record is not written here: the caller writes it once
        the turn's ``snapshot`` and ``expect`` stand (WR-11)."""
        n = self.snapshots
        exit_code, status_obj, fault, bare, reply = self._status()
        heads = dict(heads_of(self.project))
        for member in self.project_summary.get("members", []):
            for ref, sha in heads_of(Path(member["path"])).items():
                heads[f"{member['name']}:{ref}"] = sha
        taken = {"n": n, "at": _now(), "exit": exit_code, "status": status_obj,
                 "heads": heads, "fault": fault, "bare": bare, "reply": reply}
        directory = self.run_dir / "snapshots"
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / f"{n}.json"
        tmp = target.with_name(target.name + ".tmp")
        tmp.write_text(json.dumps(taken, indent=2), encoding="utf-8")
        os.replace(tmp, target)
        self.snapshots = n + 1
        return taken

    def record_now(self) -> None:
        """The interim record between the acts: written after the act's
        snapshot is on disk and the turn's fields stand. A failure to write
        never stops the loop, but it is reported (WR-18: the recorder
        swallows nothing silently) -- once, on standard error."""
        if self.recorder is None:
            return
        try:
            self.recorder()
        except Exception as exc:
            self.recorder_errors.append(f"{type(exc).__name__}: {exc}")
            if len(self.recorder_errors) == 1:
                print(f"warning: the interim record was not written: "
                      f"{self.recorder_errors[0]}", file=sys.stderr)

    def _status(self) -> tuple[int | None, dict | None, str, bool, str]:
        """The status call: ``(exit, object, fault, bare, reply)``. A bare
        snapshot is a project of no factory state yet -- ``status`` answers
        no object until its first session ran; the loop reads it as no
        fault and plays the project's first row (WR-19: nothing is made up
        here, the reply travels in the snapshot instead)."""
        try:
            done = subprocess.run(
                [str(self.plugin / "bin" / "vsdd"), "-C", str(self.project),
                 "status", "--json"],
                capture_output=True, text=True, timeout=STATUS_SECONDS,
                stdin=subprocess.DEVNULL, env=clean_environ(),
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return None, None, f"the status command could not be run: {exc}", False, ""
        stderr = (done.stderr or "").strip()
        if done.returncode not in (0, 1):
            # A recipe of no factory state answers "not an initialised
            # vsdd-factory project" until its first session runs: that
            # refusal is the build snapshot's bare world, not a fault --
            # the loop's first row plays `/vsdd-factory:setup` into it.
            # Every other exit-2 answer is the fault of 5.1.
            if done.returncode == 2 and "not an initialised" in stderr \
                    and not (self.project / ".factory").exists():
                return done.returncode, None, "", True, stderr
            return done.returncode, None, (
                f"status exited {done.returncode}: {stderr[:200]}"
            ), False, stderr
        try:
            status_obj = json.loads(done.stdout)
        except ValueError:
            return done.returncode, None, "status printed no JSON object", False, stderr
        if not isinstance(status_obj, dict) or "next" not in status_obj \
                or "decisions" not in status_obj:
            return (done.returncode, None,
                    "status printed no object with next and decisions", False, stderr)
        return done.returncode, status_obj, "", False, stderr

    # ------------------------------------------------------------------
    # The acts

    def _caps_of(self, row, phase) -> str:
        """The one home of a turn's caps (WR-3): the row's for an opening
        row, the phase's for the loop's rows. The loader refuses a phase
        without caps, so a session is never played without one."""
        caps = row.caps if row is not None and getattr(row, "caps", "") else phase.caps
        if not caps:
            raise Stop("terminal", f"the phase {phase.name!r} names no caps")
        return caps

    def play_row(self, row) -> None:
        """One opening row, by its act. A ``session`` or a ``reply`` is a
        turn with an attempt; ``terminal`` and ``commit`` are the person's
        own hands, with no attempt."""
        caps = self._caps_of(row, self.phase())
        if row.act in ("session", "reply"):
            self._before_session(caps)
        if row.act == "session":
            self._session_turn(row.text, row_id=row.id, caps=caps, workflow=row.workflow)
        elif row.act == "reply":
            self._session_turn(row.text, row_id=row.id, caps=caps,
                               workflow=row.workflow, resume=self.newest_self_ended)
        elif row.act == "terminal":
            self._terminal_turn(row.text, row_id=row.id)
        elif row.act == "commit":
            self._commit_turn(row.text, row_id=row.id)
        elif row.act == "edit":
            self._edit_turn(row.text, row_id=row.id, times=row.times)
        else:  # pragma: no cover - the loader refuses an unknown act
            raise Stop("terminal", f"row {row.id}: unknown act {row.act!r}")

    def _edit_turn(self, text: str, *, row_id: str, times: int | None = None) -> dict:
        """An ``edit`` row (ORCH-632, row 61's answer (a)): the person's own
        hand at the hub's ``.factory/factory.toml`` -- one exact text
        replaced by another, every occurrence, ``times`` saying how many
        the row expects. The old text not standing as many times as the
        row says, a path that leaves the project and a file the act does
        not reach are a stop ``terminal``; the edit is recorded as the
        person's own, with no attempt."""
        from tests.e2e.proofs.script import parse_edit

        parsed = parse_edit(text, f"the edit row {row_id}")
        target = self.project / parsed["path"]
        try:
            inside = target.resolve().relative_to(Path(self.project).resolve())
        except ValueError as exc:
            raise Stop("terminal",
                       f"the edit row {row_id} leaves the project: "
                       f"{parsed['path']}") from exc
        if str(inside.as_posix()) != parsed["path"]:
            raise Stop("terminal",
                       f"the edit row {row_id} reaches {parsed['path']}, "
                       f"not the project's {inside.as_posix()}")
        try:
            body = target.read_text(encoding="utf-8")
        except (OSError, ValueError) as exc:
            raise Stop("terminal",
                       f"the edit row {row_id} cannot read {parsed['path']}: "
                       f"{exc}") from exc
        stood = body.count(parsed["old"])
        if stood == 0 or (times is not None and stood != times):
            raise Stop("terminal",
                       f"the edit row {row_id}: {parsed['old']!r} stands "
                       f"{stood} time(s) in {parsed['path']}, the row says "
                       f"{times if times is not None else 'one or more'}")
        try:
            target.write_text(body.replace(parsed["old"], parsed["new"]),
                              encoding="utf-8")
        except OSError as exc:
            # ORCH-1570: the file can be read and not written -- the write
            # is a stop like the read, and the turn is made only after the
            # write stands, so no turn of an edit that did not happen is
            # left in the record.
            raise Stop("terminal",
                       f"the edit row {row_id} cannot write {parsed['path']}: "
                       f"{exc}") from exc
        turn = self._turn_from(row_id=row_id, act="edit", prompt=text, into="",
                              workflow="", decision=None, attempt=None, tools="")
        turn["exit_code"] = 0
        return turn

    def play_decide(self, decision: dict, phase) -> None:
        """Row 4: the answer typed into the driving session, with
        ``--resume`` (D2)."""
        caps = self._caps_of(None, phase)
        self._before_session(caps)
        text = f"/vsdd-factory:decide {decision['id']} {decision['words']}".rstrip()
        self._session_turn(
            text, row_id="decide", caps=caps, workflow="",
            resume=self.newest_self_ended,
            decision={"id": decision["id"], "kind": decision["kind"],
                      "choice": decision["words"].split()[0] if decision["words"] else ""},
        )

    def play_drive(self, phase, command: str) -> None:
        """Row 5: a session prompted with the phase's ``drive``, its
        ``workflow`` the ``next.command`` the status printed."""
        caps = self._caps_of(None, phase)
        self._before_session(caps)
        self._session_turn(phase.drive, row_id="drive", caps=caps,
                           workflow=command)

    def play_say(self, text: str, phase) -> None:
        """``--say TEXT``, typed once into the driving session."""
        caps = self._caps_of(None, phase)
        self._before_session(caps)
        self._session_turn(text, row_id="say", caps=caps, workflow="",
                           resume=self.newest_self_ended)

    def _before_session(self, caps: str) -> None:
        """The guards of 5.2 before a session: the turns at ``max_turns``;
        ``--total`` when the booked sum and the turn's cap pass it. The cap
        reserved is the one the turn would carry: the opening row's, or the
        phase's for a loop row (WR-3: no hard-coded 8.0)."""
        if len(self.turns) >= self.script.max_turns:
            raise Stop("turns", f"the script plays at most {self.script.max_turns} turns")
        if self.total_usd is not None:
            cap = float(self.cap_for(caps)["usd"])
            if self.book.booked + cap > float(self.total_usd):
                raise Stop(
                    "total",
                    f"{self.book.booked} booked, the next session's cap is {cap}, "
                    f"the total is {self.total_usd}",
                )

    # -- Sessions through PB ------------------------------------------------

    def _session_turn(self, prompt: str, *, row_id: str, caps: str, workflow: str,
                      resume: str = "", decision=None) -> dict:
        # ORCH-417, ORCH-420 (WR-C1-1; widen-proof-drivers-r2-C2-1): the one
        # place a session starts holds the rule whatever a break row drops
        # elsewhere, and it judges what the call was given -- a bare program
        # name, wherever it came from -- never a comparison with the
        # default's value, which a drifted default would slip past. The
        # driver's own refusal is a stop ``terminal`` -- the record is
        # written with the sentence and the command ends exit 1 -- while
        # main()'s refusal, before anything is made, answers exit 2.
        if os.environ.get("PYTEST_CURRENT_TEST") and "/" not in str(self.claude_bin):
            raise Stop("terminal", PYTEST_REFUSAL)
        options = {"claude_bin": self.claude_bin, "watch": self.watch,
                   "watch_every": WATCH_SECONDS, "extra_argv": (),
                   "workflow": workflow}
        budget, tools = None, ""
        if caps:
            table = self.cap_for(caps)
            budget = table["usd"]
            if table["minutes"]:
                options["timeout_seconds"] = float(table["minutes"]) * 60
            tools = tools_of(table["tools"])
        if budget is not None:
            options["budget_usd"] = float(budget)
        if self.total_usd is not None:
            room = max(float(self.total_usd) - self.book.booked, 0.01)
            cap = float(budget) if budget is not None else room
            options["budget_usd"] = min(cap, room)
        if self.claude_home:
            options["claude_home"] = Path(self.claude_home)
        if tools:
            options["allowed_tools"] = tools
        if resume:
            options["extra_argv"] = ("--resume", resume)
        attempt = run_attempt(_probe(self.run_dir, prompt, workflow, tools, budget),
                              self.run_dir, options)
        # D4: the watch answers once after the session, whatever its length
        # -- a session shorter than the watch's pace gets no tick inside
        # ``run_attempt``'s loop.
        self.watch(self.run_dir, self.run_dir / f"attempt-{attempt.n}")
        self._remember(attempt)
        turn = self._turn_from(row_id=row_id, act="reply" if resume else "session",
                              prompt=prompt, into=resume, workflow=workflow,
                              decision=decision, attempt=attempt, tools=tools)
        self._after_session(turn, attempt)
        return turn

    def _remember(self, attempt) -> None:
        if attempt.killed:
            return  # a killed session is never resumed (its end was not its own)
        result = attempt.result or {}
        if result.get("subtype") == "success" and not result.get("is_error"):
            if attempt.session_id:
                self.newest_self_ended = attempt.session_id

    def _after_session(self, turn: dict, attempt) -> None:
        """After one session: ``origin`` on a failed verdict; ``timeout``;
        ``session`` (5.2). The turn is recorded before the stop. A
        non-zero exit is judged before the result (WR-4: the exit code and
        the guard's last stderr line reach the detail whatever the
        result) and before the origin verdict (WR-proof-drivers-4: a
        session the guard ends at exit 97 before any run record reads
        ``failed``/``no_record`` -- its stop is ``session`` with the code
        and the guard's last stderr line, and the turn's stored origin
        stands unchanged); an answer in error stops ``session`` -- unless
        the turn typed a decision, which 5.2's row 4 answers
        ``needs_person`` with the ``--say`` remedy (WR-C1-4). A session
        the platform ended on a server error before its first model answer
        stops ``api_error`` (ORCH-370), before ``origin`` is read: the
        driver never stops ``origin`` for it."""
        entry = _attempt_entry(self.run_dir, attempt.n)
        if entry.get("timed_out"):
            raise Stop("timeout", f"attempt-{attempt.n} passed its cap")
        if attempt.killed:
            raise Stop("session", attempt.kill or f"attempt-{attempt.n} was ended")
        result = attempt.result or {}
        error = _api_error_status(result)
        if error:
            # ORCH-370: the platform's own server error, judged at the
            # first such session -- the row is played again by the --dir
            # resume, never a second time in this call.
            raise Stop("api_error",
                       f"attempt-{attempt.n} ended on a server error: {error}")
        if attempt.exit_code not in (0, None):
            raise Stop("session", _exit_detail(self.run_dir, attempt))
        if (turn.get("origin") or {}).get("state") == "failed":
            raise Stop("origin", turn["origin"].get("reason", ""))
        if not result:
            raise Stop("session", f"attempt-{attempt.n} left no result")
        subtype = str(result.get("subtype", ""))
        if result.get("is_error") or subtype != "success":
            prompt = str(turn.get("prompt", ""))
            if prompt.startswith("/vsdd-factory:decide"):
                # One home for the rule (WR-C2-4): plan 5.2 row 4's refusal
                # text, whose own fallback is the last line of the
                # attempt's standard error -- never the result's subtype.
                raise Stop("needs_person",
                           _refusal_text(self, str((turn.get("decision") or {})
                                                   .get("id", ""))),
                           answer=prompt)
            raise Stop("session", str(result.get("result") or subtype
                                      or f"attempt-{attempt.n} answered in error")[:200])

    # -- The person's own hands ---------------------------------------------

    def _terminal_turn(self, text: str, *, row_id: str) -> dict:
        words = shlex.split(text)
        if not words or words[0] != "vsdd":
            raise Stop("terminal", f"the row types vsdd, not {words[:1]}")
        argv = [str(self.plugin / "bin" / "vsdd"), "-C", str(self.project), *words[1:]]
        # The person types on a terminal (5.1 fact 1): standard input is a
        # pseudo-terminal, so a command that answers only a person runs.
        master, slave = pty.openpty()
        turn = self._turn_from(row_id=row_id, act="terminal", prompt=text, into="",
                              workflow="", decision=None, attempt=None, tools="")
        try:
            done = subprocess.run(
                argv, cwd=str(self.project), input=None, capture_output=True,
                text=True, env=clean_environ(), stdin=slave, timeout=STATUS_SECONDS,
            )
        except subprocess.TimeoutExpired as exc:
            # WR-18: a terminal command past the cap is a stop of 5.2, not
            # an exception past the loop.
            raise Stop("terminal",
                       f"the terminal command passed its {STATUS_SECONDS} s cap"
                       ) from exc
        finally:
            os.close(master)
            os.close(slave)
        turn["exit_code"] = done.returncode
        if done.returncode != 0:
            spoken = (done.stderr or done.stdout or "").strip()
            raise Stop("terminal", spoken.splitlines()[-1][:200] if spoken
                       else f"it exited {done.returncode}")
        return turn

    def _commit_turn(self, text: str, *, row_id: str) -> dict:
        """A ``commit`` row: the recipe's ``<source>.txt`` laid at the new
        path, committed and, where the branch has an upstream, pushed (3.3;
        WR-1: the row names the bare stem, :func:`PJ.commit_source` the
        file). A refusal or a failed git step is a stop ``terminal``. The
        git steps run as the person's own hands: a closed standard input
        and no ``VSDD_*`` or ``CLAUDE*`` variable reaches them (RD 3.1;
        WR-22), and a step that fails is a stop, never an escape (WR-C1-2)."""
        from tests.e2e.proofs.projects import commit_source, git

        destination, _, source = text.partition("=")
        destination, source = destination.strip(), source.strip()
        check_destination(destination, f"the commit row {row_id}")
        try:
            source_path = commit_source(self.script.recipe, source,
                                        f"the commit row {row_id}")
            target = self.project / destination
            if target.exists():
                raise Stop("terminal", f"{destination} stands already")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source_path.read_bytes())
        except (Refused, OSError) as exc:
            raise Stop("terminal", str(exc)[:200]) from exc
        turn = self._turn_from(row_id=row_id, act="commit", prompt=text, into="",
                              workflow="", decision=None, attempt=None, tools="")
        clean = clean_environ()
        try:
            git(self.project, "add", "--", destination,
                env=clean, stdin=subprocess.DEVNULL)
            git(self.project, "commit", "-q", "-m", f"Add {destination}",
                env=clean, stdin=subprocess.DEVNULL)
            upstream = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "@{u}"],
                cwd=self.project, capture_output=True, text=True,
                env=clean, stdin=subprocess.DEVNULL,
            )
            if upstream.returncode == 0:
                git(self.project, "push", "-q", env=clean,
                    stdin=subprocess.DEVNULL)
        except Failed as exc:
            # WR-C1-2: the turn's exit_code carries the failing step's
            # return code -- RD 3.1's "exit_code 0 or the failing step's".
            turn["exit_code"] = int(getattr(exc, "code", 1) or 1)
            raise Stop("terminal", f"the git step failed: {exc}") from exc
        turn["exit_code"] = 0
        return turn

    # ------------------------------------------------------------------
    # Turns

    def _turn_from(self, *, row_id: str, act: str, prompt: str, into: str, workflow: str,
                   decision, attempt, tools: str) -> dict:
        from tests.e2e import probe as pb

        turn = {
            "n": len(self.turns) + 1,
            "phase": self.phase().name,
            "row": row_id,
            "act": act,
            "prompt": prompt,
            "into": into,
            "session_id": "",
            "attempt": None,
            "tools": tools,
            "workflow": workflow,
            "decision": decision,
            "exit_code": None,
            "killed": False,
            "seconds": 0.0,
            "cost_usd": 0.0,
            "agent_starts": 0,
            "denials": 0,
            "refused_steps": 0,
            "runs": [],
            "origin": {},
            "expect": "",
            "snapshot": self.snapshots,
        }
        self.turns.append(turn)
        if attempt is None:
            return turn
        entry = _attempt_entry(self.run_dir, attempt.n)
        session_id = attempt.session_id
        turn.update({
            "session_id": session_id,
            "attempt": attempt.n,
            "exit_code": attempt.exit_code,
            "killed": bool(attempt.killed),
            "seconds": round(float(attempt.seconds or 0.0), 1),
            "cost_usd": round(
                self.book.spent(session_id, float(entry.get("cost_usd") or 0.0)), 4),
            "agent_starts": int(entry.get("agent_starts") or 0),
            "denials": len((attempt.result or {}).get("permission_denials") or []),
        })
        refused = len(pb.refused_step_calls(attempt))
        earlier = self._refused_seen.get(session_id, 0) if session_id \
            else self._refused_anonymous
        turn["refused_steps"] = max(refused - earlier, 0)
        if session_id:
            self._refused_seen[session_id] = refused
        else:
            self._refused_anonymous = refused
        origin = entry.get("origin") or {}
        turn["origin"] = {"state": str(origin.get("state", "unmeasured")),
                          "reason": str(origin.get("reason", "not_stored"))}
        turn["runs"] = [
            {"run": row.get("run", ""), "held": row.get("held"),
             "workflow": row.get("workflow", "")}
            for row in (origin.get("records") or [])
        ]
        return turn

    # ------------------------------------------------------------------
    # The stale-lock wait (the launch, G(4); ORCH-197)

    LOCK_WAIT_SECONDS = 25 * 60   # at most 25 minutes, the launch says
    LOCK_POLL_SECONDS = 30.0

    def wait_for_stale_lock(self) -> str:
        """After a stop of the driver, a run its last session died inside
        holds the workflow's lock for twenty minutes past the session's
        last sight (ORCH-197). Before the loop plays on, read ``status``
        until the lock reads stale or gone -- never release it by hand.
        What was read, word for word, goes into the record."""
        import time as _time

        limit = _time.monotonic() + self.LOCK_WAIT_SECONDS
        while True:
            taken = self._status()
            status_obj, fault = taken[1], taken[2]
            spoken = json.dumps((status_obj or {}).get("next") or {}, sort_keys=True) \
                + " " + fault
            # ORCH-197: a live lock is listed for twenty minutes past the
            # session's last sight; after that `next` names the workflow
            # again with the problem `lock_stale`. A stale lock ends the
            # wait -- the note names it (WR-5, part 6); only a live lock
            # waits.
            if "lock_stale" in spoken:
                note = "the lock reads stale: " + spoken.strip()[:200]
                self.lock_note = note
                return note
            if "lock" not in spoken.lower():
                note = "no lock is held: " + spoken.strip()[:200]
                self.lock_note = note
                return note
            if _time.monotonic() > limit:
                note = "the lock still stood after the wait: " + spoken.strip()[:200]
                self.lock_note = note
                return note
            _time.sleep(self.LOCK_POLL_SECONDS)

    # ------------------------------------------------------------------
    # The watch (D4)

    def watch(self, run_dir: Path, attempt_dir: Path) -> str:
        """While a session runs and once after it: every OPEN pull request
        of the double with no entry in ``checks`` gets ``set_checks``' pass,
        and every file of ``<project>/.factory/local/`` matching
        :data:`tests.e2e.proofs.record.KEEP` is copied under ``kept/``. A
        fault is a line in ``watch_faults``; the answer is always ``""``."""
        try:
            self._watch_pulls()
        except Exception as exc:
            self._fault(f"the double's state was unreadable: {exc}")
        try:
            self._watch_keep()
        except Exception as exc:
            self._fault(f"a file gone before its copy: {exc}")
        return ""

    def _fault(self, text: str) -> None:
        if len(self.watch_faults) < 50:
            self.watch_faults.append(text[:200])

    def _watch_pulls(self) -> None:
        from tests.doubles.gh import control

        state = control.read(self.double)
        for pull in state.get("pulls") or []:
            if str(pull.get("state", "")) != "OPEN" or pull.get("checks"):
                continue
            number = int(pull.get("number") or 0)
            control.set_checks(self.double, {number: [
                {"name": "ci", "bucket": "pass", "link": ""}]})

    def _watch_keep(self) -> None:
        base = self.project / ".factory" / "local"
        if not base.is_dir():
            return
        for pattern in KEEP:
            for path in base.glob(pattern):
                if not path.is_file():
                    continue
                relative = path.relative_to(base).as_posix()
                stamp = (path.stat().st_size, path.stat().st_mtime_ns)
                if self._kept_seen.get(relative) == stamp:
                    continue
                target = self.run_dir / "kept" / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
                self._kept_seen[relative] = stamp


# ---------------------------------------------------------------------------
# The loop of 5.2


def play(d: Driver) -> tuple[str, Stop | None]:
    """Play the script. Returns ``(state, stop)``: ``("done", None)`` or
    ``("stopped", Stop)``. The exit code and the checks are the caller's.
    A session the last call's kill left behind is recovered first, so the
    phase's opening row is never typed a second time (ORCH-677)."""
    d.recover_killed()
    try:
        return _play(d)
    except Stop as stop:
        return "stopped", stop


def _settled(d: Driver, row=None, since: int | None = None) -> dict:
    """The snapshot after one act, written atomically; the turn it acted on
    carries its ``n`` and, for an opening row, its ``expect``; then the
    interim record goes to disk (WR-11: snapshot, then record; also after
    an act that stops the run). The last turn is stamped only when THIS
    act appended it (``since`` is the turn count before the act, WR-C1-3):
    a stop before the act's turn must not write its snapshot number and
    its failed condition onto the turn before it."""
    from tests.e2e.proofs.script import all_hold

    snapshot = d.snapshot()
    if d.turns and (since is None or len(d.turns) > since):
        d.turns[-1]["snapshot"] = snapshot["n"]
        if row is not None:
            held = all_hold(row.expect, snapshot["status"] or {}) if row.expect else True
            d.turns[-1]["expect"] = "held" if held else (
                _failed_expect(row.expect, snapshot["status"] or {}))
    d.record_now()
    return snapshot


def _play(d: Driver) -> tuple[str, Stop | None]:
    from tests.e2e.proofs.script import all_hold, parse_conditions

    # ``--until`` reaches the loop parsed (WR-6: a comma list is a list of
    # conditions, judged one by one, never one condition).
    until = d.until if isinstance(d.until, list) else (
        parse_conditions(d.until, "--until") if d.until else [])
    snapshot = d.snapshot()  # the build snapshot: --until is not judged here
    d.until_held = False
    after_act = False
    while True:
        status = snapshot["status"] or {}
        # After an act, --until holding on the snapshot stops the run (5.2).
        if after_act and until and all_hold(until, status):
            d.until_held = True
            return "stopped", Stop("until")
        after_act = False
        if snapshot["fault"]:
            return "stopped", Stop("status", snapshot["fault"])
        row = d.next_open_row()
        if row is not None:
            before = len(d.turns)
            try:
                d.play_row(row)
            except Stop:
                _settled(d, row, since=before)
                raise
            # The row was the last act: the no-progress guard reads it, not
            # the decision the loop served before it.
            d.last_row, d.last_fingerprint = "", ""
            snapshot = _settled(d, row)
            if row.expect and not all_hold(row.expect, snapshot["status"] or {}):
                return "stopped", Stop(
                    "expect",
                    f"row {row.id}: {_failed_expect(row.expect, snapshot['status'] or {})}")
            after_act = True
            continue
        phase = d.phase()
        if all_hold(phase.goal, status):
            d.last_row, d.last_fingerprint = "", ""
            if d.advance() is None:
                if until and not d.until_held:
                    # WR-6: a never-held --until is the done row of 3.1 --
                    # reason empty, the detail named here and on standard
                    # error -- never the reason 'until', which is an until
                    # that held.
                    return "done", Stop("", f"--until {d.until_text} never held")
                return "done", None
            continue
        # ``--say`` types once per CALL into the driving session before the
        # loop's first row (WR-7): the flag on the driver, set by the
        # command, not a reading of the record's rows -- a printed --say
        # remedy is typed again by the resume that runs it. A text with a
        # quote is refused -- the printed resume line spells it quoted.
        if d.say and not d.say_typed:
            if "'" in d.say or '"' in d.say:
                return "stopped", Stop(
                    "needs_person",
                    "--say types one argv word without a shell: no quote in the text",
                    answer=d.say)
            before = len(d.turns)
            try:
                d.play_say(d.say, phase)
            except Stop:
                _settled(d, since=before)
                raise
            d.say_typed = True
            snapshot = _settled(d)
            after_act = True
            continue
        decision = first_answerable(d, status)
        if decision is not None:
            unverified = _release_not_verified(d, decision, status)
            if unverified:
                # ORCH-744 part (3): a proof never approves a release whose
                # decision says the cycle is not verified -- on any tree.
                # The loop stops for a person, types nothing, and the
                # proof is not passed.
                return "stopped", Stop("needs_person", unverified)
            if decision["words"] is None:  # an id outside the pattern (5.1)
                return "stopped", Stop("needs_person",
                                       f"the id of {decision['kind']} cannot be typed")
            fingerprint = _fingerprint(snapshot)
            _repeat_guard(d, "decide", fingerprint, decision)
            before = len(d.turns)
            try:
                d.play_decide(decision, phase)
            except Stop:
                _settled(d, since=before)
                raise
            d.last_fingerprint, d.last_row = fingerprint, "decide"
            snapshot = _settled(d)
            after_act = True
            continue
        nxt = status.get("next") or {}
        if str(nxt.get("kind", "")) == "workflow":
            fingerprint = _fingerprint(snapshot)
            _repeat_guard(d, "drive", fingerprint, decision)
            before = len(d.turns)
            try:
                d.play_drive(phase, str(nxt.get("command", "")))
            except Stop:
                _settled(d, since=before)
                raise
            d.last_fingerprint, d.last_row = fingerprint, "drive"
            snapshot = _settled(d)
            after_act = True
            continue
        # Row 6 (WR-20): every open decision is named -- its id and kind --
        # so a stop at an unanswered assessment is told as what it is.
        opened = ", ".join(
            f"{one.get('id', '')} ({one.get('kind', '')})"
            for one in status.get("decisions") or [])
        reason = _next_reason(nxt)
        return "stopped", Stop("needs_person",
                               reason + (f"; open decisions: {opened}" if opened else ""))


def first_answerable(d: Driver, status: dict) -> dict | None:
    """The first open decision whose kind the script answers, as ``status``
    lists them. An id outside the pattern is not typed (5.1)."""
    for row in status.get("decisions") or []:
        kind = str(row.get("kind", ""))
        words = d.script.answers.get(kind)
        if words is None:
            continue
        if not DECISION_ID_RE.fullmatch(str(row.get("id", ""))):
            return {"id": str(row.get("id", "")), "kind": kind, "words": None,
                    "answer": ""}
        return {"id": str(row.get("id", "")), "kind": kind, "words": words,
                "answer": f"/vsdd-factory:decide {row['id']} {words}"}
    return None


#: The sentence a release decision's question begins with when the cycle is
#: verified -- the product's own,
#: ``plugins/vsdd-factory/py/vsdd/state/surveys/verify.py::close_detail``
#: (a verdict that did not converge reads ``the cycle is NOT verified at
#: <commit>: ...`` there).
VERIFIED = "the cycle is verified at "

#: The packet's line for a review loop that did not converge: on a tree
#: without that second round the summary still says verified over a
#: blocked verdict, and this line is the only word of it.
NOT_CONVERGED = "- the review loop did not converge"


def _release_not_verified(d: Driver, decision: dict, status: dict) -> str:
    """Why a ``release`` decision the script would approve is left to a
    person, else ``""``: its question does not begin with the verified
    sentence, or the packet it names, read under the project, holds the
    line of a review loop that did not converge. A packet that cannot be
    read is no line: the question alone decides. The detail is the
    question, then that line without its dash; no ``answer`` is carried --
    a person decides, the script does not."""
    if decision.get("kind") != "release" \
            or not str(decision.get("words") or "").startswith("approve"):
        return ""
    row = next((one for one in status.get("decisions") or []
                if str(one.get("id", "")) == decision.get("id")), {})
    question = str(row.get("question", "") or "")
    packet = str(row.get("packet", "") or "")
    line = ""
    if packet:
        try:
            text = (Path(d.project) / packet).read_text(encoding="utf-8")
        except (OSError, ValueError):
            text = ""
        line = next((one for one in text.splitlines()
                     if one.startswith(NOT_CONVERGED)), "")
    if question.startswith(VERIFIED) and not line:
        return ""
    return "release is not answered: " + question + (f"; {line[2:]}" if line else "")


def _failed_expect(expect, status: dict) -> str:
    from tests.e2e.proofs.script import condition_holds

    for condition in expect:
        if not condition_holds(condition, status):
            return str(condition)
    return ""


def _fingerprint(snapshot: dict) -> str:
    status = snapshot["status"] or {}
    return json.dumps([
        status.get("next"),
        [row.get("id") for row in status.get("decisions") or []],
        (status.get("cycle") or {}).get("id") if status.get("cycle") else None,
        (status.get("cycle") or {}).get("waves") if status.get("cycle") else None,
        snapshot.get("heads"),
    ], sort_keys=True)


def _repeat_guard(d: Driver, row: str, fingerprint: str, decision) -> None:
    """When row 4 or 5 meets the fingerprint its last act met: after row 5
    ``no_progress``; after row 4 the rule refused the typed answer -- a
    stale digest, ``bad_key``, F-APPROVE's ``flags_needed`` --
    ``needs_person``, ``detail`` that session's result text, else the last
    line of its ``stderr.txt`` (5.2)."""
    if d.last_row != row or d.last_fingerprint != fingerprint:
        return
    if row == "drive":
        raise Stop("no_progress", "the snapshot the drive acted on answers again")
    ident = (decision or {}).get("id", "")
    raise Stop("needs_person", _refusal_text(d, ident),
               answer=f"/vsdd-factory:decide {ident} {(decision or {}).get('words', '')}".rstrip())


def _refusal_text(d: Driver, ident: str) -> str:
    """The result text of the newest attempt, else the last line of its
    standard error: what the rule answered to the typed decision."""
    from tests.e2e import probe as pb

    attempts = pb.run_record(d.run_dir).get("attempts") or []
    text = ""
    if attempts:
        entry = attempts[-1]
        result = entry.get("result") or {}
        text = str(result.get("result") or "")
        if not text:
            stderr = d.run_dir / f"attempt-{entry.get('n')}" / "stderr.txt"
            if stderr.is_file():
                lines = [line for line in stderr.read_text(encoding="utf-8").splitlines()
                         if line.strip()]
                text = lines[-1] if lines else ""
    return f"the answer to {ident} was refused: {text}" if text else \
        f"the answer to {ident} was refused"


def _next_reason(nxt: dict) -> str:
    words = ((nxt.get("args") or {}).get("reason")) if isinstance(nxt.get("args"), dict) \
        else None
    return str(words or nxt.get("command") or "the snapshot names no action")


def _api_error_status(result) -> str:
    """The mark of a session the platform ended on a server error before
    its first model answer (ORCH-370): ``terminal_reason`` ``api_error``,
    or an error result carrying an ``api_error_status`` -- and no
    ``modelUsage``, for a session that answered no model call has none to
    charge. Empty for every other shape: a session that ended on a server
    error after its run records stand is judged by its records, as today."""
    if not isinstance(result, dict) or result.get("modelUsage"):
        return ""
    if str(result.get("terminal_reason", "")) == "api_error":
        return "api_error"
    if result.get("is_error") and result.get("api_error_status"):
        return str(result.get("api_error_status"))
    return ""


def _exit_detail(run_dir: Path, attempt) -> str:
    """The detail of a session stop for a turn that exited non-zero: the
    exit code and the last line of the attempt's standard error (WR-4)."""
    stderr = run_dir / f"attempt-{attempt.n}" / "stderr.txt"
    last = ""
    if stderr.is_file():
        lines = [line for line in stderr.read_text(encoding="utf-8").splitlines()
                 if line.strip()]
        last = lines[-1] if lines else ""
    return f"attempt-{attempt.n} exited {attempt.exit_code}" + (f": {last[:180]}" if last else "")


def _attempt_entry(run_dir: Path, n: int) -> dict:
    from tests.e2e import probe as pb

    for entry in pb.run_record(run_dir).get("attempts", []):
        if entry.get("n") == n:
            return entry
    return {}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
