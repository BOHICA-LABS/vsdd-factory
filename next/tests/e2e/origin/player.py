"""One try of one item: the sessions of a leg or fact, then the checks
(plan origin-proof.md 3.3: ``A leg asserts what its paragraph of PSO 3
says``). The judgments are built here from the product's own readers: the
launch record (``LN.read``), the origin report (``SO.origin_report``), the
run records (``runs.runs_list``) and the spike ledger
(``spikes.spikes_list``)."""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

from . import legs as legs_mod
from . import sessions as sess
from tests.e2e import probe as pb

#: The refusal codes the legs read the report by, tied to the refusal
#: module's own set by ``pl::codes_tie`` (the plan's test row): no code is
#: retyped here that the product does not speak.
NOT_SHIPPED = "not_shipped"
RESUMED_ELSEWHERE = "resumed_elsewhere"
PLAYER_CODES = (NOT_SHIPPED, RESUMED_ELSEWHERE)

#: The environment every session of every leg runs under (ORCH-171): a
#: proof's sessions write no memory files and so cannot read each other's.
SESSION_ENV = {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}

#: The decision record a blocked environment leaves open (ORCH-161, the
#: launch notes' (7)(b)): a try whose cause is the machine, not the rule.
BLOCKED_MARKER = "blocked."


def play_leg(name: str, run_dir: Path, args, version: str, caps: list[float]) -> dict:
    """One try of a leg: its sessions in order, then its checks. Returns
    ``{"ok", "row", "dollars"}`` with the report's ``tries`` row."""
    leg = legs_mod.leg_of(name)
    run_dir = Path(run_dir)
    project = run_dir / "project"
    project.parent.mkdir(parents=True, exist_ok=True)
    _load_project(project, args)
    sess.seed_run_record(run_dir, version)
    # Leg 2's branch check (WR-origin-proof-6): the refs are recorded
    # before the leg's first session, so the check can disagree. They are
    # written into the try's directory, where the replay reads them
    # (WR-origin-proof-3): the replay never compares the refs with
    # themselves.
    refs_before = _refs(project)
    pb._atomic_write_json(run_dir / "refs-before.txt", refs_before)
    from tests.e2e import run as story_run

    source = story_run.plugin_source(args)
    shipped_digest = _spike_digest(source)
    played: list[dict] = []
    session_walls: list[float] = []
    previous_sid = ""
    ending = ""
    cause = ""
    timeouts = 0
    started_wall = time.time()
    for index, session in enumerate(leg.sessions):
        if session.conditional and ending != "refused":
            continue
        caps_i = caps[min(index, len(caps) - 1)] if caps else 15.0
        probe = _probe_of(session, leg)
        plan_env = dict(SESSION_ENV)
        plan_env.update(_world_env(run_dir, name, index, session, leg,
                                   previous_sid=previous_sid))
        options = {
            "budget_usd": leg.budget_usd,
            "timeout_seconds": caps_i * 60.0,
            "claude_bin": args.claude,
            "claude_home": args.claude_home,
            "plugin_source": str(source),
            "plan_env": plan_env,
        }
        # WR-origin-proof-13: every session's wall clock, taken by the
        # player around the session it started.
        wall_started = time.time()
        if session.kind == "background":
            entry = sess.run_background(probe, run_dir, options,
                                        resume_sid=previous_sid)
            session_walls.append(_entry_number(entry, "wall_seconds"))
        elif session.kind == "interactive":
            entry = sess.run_interactive(probe, run_dir, options,
                                         lines=_interactive_lines(session),
                                         session_id=session.session_id,
                                         line_minutes=float(leg.minutes))
            session_walls.append(_entry_number(entry, "wall_seconds"))
        else:
            extra = []
            if session.resume_of is not None and previous_sid:
                extra = ["--resume", previous_sid]
            if session.watch == "live_run":
                # The leg's kill proof (5.3): the driver's watch ends the
                # session once the run record shows it live, and nothing
                # before that; the resume after it decides the ending.
                # The run is the launch record's own (WR-origin-proof-2),
                # read in flight, never the world's acts.
                options["watch"] = live_run_watch(
                    project, home=options.get("claude_home") or "")
            elif session.watch == "changed_copy":
                # Leg 8's edit (PSO 3): the driver's watch edits the copy
                # once the run's first launch line stands, under
                # <run dir>/plugin and nowhere else (WR-origin-proof-2).
                options["watch"] = changed_copy_watch(project, run_dir / "plugin")
                options["watch_every"] = 0.25
            entry = sess.run_headless(probe, run_dir, options,
                                      extra_argv=extra)
            session_walls.append(round(time.time() - wall_started, 3))
        sid = _entry_field(entry, "session_id")
        if sid:
            previous_sid = sid
        stored = _stored_origin(run_dir, entry)
        played.append({"session": session, "entry": _plain_entry(entry), "sid": sid,
                       "home": str(options.get("claude_home") or ""),
                       "attempt": str(run_dir / f"attempt-{_entry_number_or_none(entry, 'n')}"),
                       "stored": stored})
        if session.watch == "live_run":
            ending = "live"  # the watch killed the session; the resume decides
        # The FIRST sound ending names ``found`` (WR-origin-proof-2): the
        # fresh session a refused relaunch plays does not overwrite the
        # refusal with its own shipped report. A report that could not be
        # read is no ending at all (C1-3): the row's found stays open and
        # the ending check answers not measurable.
        sound = _ending_of(project, played)
        if ending in ("", "live") and sound in ("shipped", "refused"):
            ending = sound
        # ORCH-161 and ORCH-165: a blocked decision stands open -- the leg
        # stops on it, its own cause, never an origin failure.
        cause = _blocked_cause(project, played) or cause
        timeouts = _hook_timeouts(project, played)
        if not cause and timeouts:
            cause = "platform_hook_timeout"
        if cause == "blocked_environment":
            break
    row = {"dir": str(run_dir), "sessions": len(played),
           "checks": _checks(name, project, played, refs_before=refs_before,
                             shipped_digest=shipped_digest),
           "found": ending or "shipped",
           "cause": cause,
           "seconds": round(sum(_entry_number(one["entry"], "seconds") for one in played), 3),
           "wall_seconds": round(time.time() - started_wall, 3),
           # WR-origin-proof-13: the wall clock of each session the player
           # started, in order; and the platform's own hook time-outs.
           "session_walls": session_walls,
           "hook_timeouts": timeouts}
    dollars = round(sum(_entry_cost(one["entry"]) for one in played), 4)
    return {"ok": all(one["ok"] for one in row["checks"]), "row": row, "dollars": dollars}


def play_fact(name: str, run_dir: Path, args, version: str, caps: list[float]) -> dict:
    """One try of a fact: the fact's row of the table judged over the log
    the plugin's real ``log.py`` wrote (RP 5.4). The judge is read from the
    row itself, never from a second table here."""
    from . import facts as facts_mod

    run_dir = Path(run_dir)
    project = run_dir / "project"
    project.parent.mkdir(parents=True, exist_ok=True)
    _load_project(project, args)
    sess.seed_run_record(run_dir, version)
    world = facts_mod.prepare(name, run_dir, args)
    world["project"] = str(project)
    # The command's cap reaches the fact's session (WR-origin-proof-1):
    # ``--within 10`` bounds the session's timeout, never the 300 s default.
    outcome = facts_mod.measure(name, run_dir, world, args, caps=caps)
    log = facts_mod.read_log(world)
    folder = facts_mod.session_folder(world)
    judge = facts_mod.judge_of(name)
    result = judge(log, folder, world)
    # The world's judged answers stand in the try's directory, where
    # --assert-only reads them: no session starts for a replay
    # (WR-origin-proof-3).
    pb._atomic_write_json(run_dir / "fact-world.json",
                          {"found": outcome.get("found", ""),
                           "reload_text": world.get("reload_text", ""),
                           "project": world.get("project", "")})
    row = {"dir": str(run_dir), "sessions": int(outcome.get("sessions", 0)),
           "checks": [{"name": name, "ok": bool(result["ok"]),
                       "text": str(result.get("text", ""))}],
           "found": outcome.get("found", ""), "cause": "",
           "seconds": round(float(outcome.get("seconds", 0.0)), 3),
           "wall_seconds": round(float(outcome.get("wall_seconds", 0.0)), 3),
           "session_walls": [round(float(one), 3)
                             for one in (outcome.get("session_walls") or [])]}
    return {"ok": bool(row["checks"][0]["ok"]), "row": row,
            "dollars": float(outcome.get("dollars", 0.0))}


# ------------------------------------------------------------- the plumbing


def _probe_of(session, leg):
    """The probe of one session: the prompt and the budget the leg names."""
    return pb.Probe(name=leg.name, prompt=session.prompt, overlay="", workflow="spike",
                    allowed_tools="", budget_usd={"cheap": leg.budget_usd},
                    timeout_minutes={"cheap": leg.minutes}, agent_budget=1, env={},
                    checks=[])


def _world_env(run_dir: Path, name: str, index: int, session, leg,
               previous_sid: str = "") -> dict:
    """One session's world plan, written under the run directory. The id
    of the session before this one rides the environment, so a resume in
    a fresh session keeps the run the product's records hold
    (WR-origin-proof-2)."""
    plan = {
        "version": "2.1.333",
        "session_id": session.session_id or f"origin-{name}-{index + 1}",
        "acts": list(session.acts),
    }
    if getattr(session, "delay", 0.0):
        # The driver's test switch (ORCH-163): the stand-in's PostToolUse
        # for the first launch is delayed past its limit. The product is
        # never switched; the delay is the scripted platform's.
        plan["delay_posttooluse"] = float(session.delay)
    path = run_dir / f"world-{index + 1}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    from tests.e2e.probe import project_slug

    env = {"ORIGIN_WORLD": str(path), "ORIGIN_READY_TEXT": sess.READY_TEXT,
           "ORIGIN_SLUG": project_slug(run_dir / "project")}
    if previous_sid:
        env["ORIGIN_PRIOR_SID"] = previous_sid
    if session.extra_argv:
        env["ORIGIN_EXTRA_ARGV"] = " ".join(session.extra_argv)
    return env


def _interactive_lines(session) -> list[dict]:
    """The lines the interactive leg's driver types, one act group each."""
    if session.lines:
        return [{"prompt": one.get("prompt", session.prompt),
                 "acts": list(one.get("acts", []))} for one in session.lines]
    return [{"prompt": session.prompt, "acts": session.acts}]


def _load_project(project: Path, args) -> None:
    """The story-ready fixture the probe runs in (the driver's own load)."""
    from tests.e2e.fixtures import load as fixture_load

    try:
        fixture_load.load("story-ready", project, local=True)
    except TypeError:
        fixture_load.load("story-ready", project)


def _ending_of(project: Path, played: list[dict]) -> str:
    """Which ending a relaunched leg met (plan 3.3): ``shipped`` when the
    last launch is judged shipped with no refusal, ``refused`` when a
    ``resumed_elsewhere`` refusal names the spike command -- the whole
    start line ``/vsdd-factory:spike``, never a shorter substring. A report
    that could not be read is the sentinel ``unreadable`` (C1-3), never a
    sound ending."""
    if not played:
        return ""
    last = played[-1]
    report = legs_mod._report(project, last["sid"])
    if report.get("events") == "unreadable":
        return "unreadable"
    launches = (report.get("launches") or {})
    if int(launches.get("judged_shipped") or 0) >= 1 and not report.get("refused"):
        return "shipped"
    newest = report.get("newest") or {}
    if (newest.get("code") == RESUMED_ELSEWHERE
            and "/vsdd-factory:spike" in str(newest.get("start", ""))):
        return "refused"
    return ""


def _blocked_cause(project: Path, played: list[dict]) -> str:
    """The cause of a try whose sessions ended blocked (ORCH-161: the
    hooks' rule runners passed their time limits and the workflow ended
    ``blocked``, reason ``environment``): a decision record of the machine
    stands open. The origin failures and this outcome are never confused."""
    for decision in _decision_names(project):
        if decision.startswith(BLOCKED_MARKER):
            return "blocked_environment"
    return ""


def _decision_names(project: Path) -> list[str]:
    """The project's open decision records, by their qualified ids, through
    the product's own reader -- ``decisions_list`` yields
    ``(qualified id, record)`` pairs (WR-origin-proof-13). No second
    spelling of the store stands beside it: a fault of the reader is a
    fault of the check, never hidden by a fallback."""
    try:
        from vsdd.state import decisions as decisions_mod

        names: list[str] = []
        for qualified, record in (decisions_mod.decisions_list(project) or []):
            if not isinstance(record, dict):
                continue
            if str(record.get("status") or "open") not in ("open", ""):
                continue
            kind = str(record.get("kind") or "")
            bare = str(record.get("id") or "")
            names.append(kind if kind.startswith(BLOCKED_MARKER) else bare)
        return [one for one in names if one]
    except Exception:
        return []


def _hook_timeouts(project: Path, played: list[dict]) -> int:
    """ORCH-161: the platform's own hook time-outs ('hook error ... timed
    out'), counted from each session's transcript -- the product's log
    does not hold them, so the transcript is the evidence (WR-13)."""
    seen = 0
    for one in played:
        for piece in _transcript_pieces(project, one.get("home") or "",
                                        one.get("sid") or ""):
            if "hook error" in piece and "timed out" in piece:
                seen += 1
    return seen


# ---------------------------------------------------------------- the checks


def _run_of(lines: list, workflow: str) -> str:
    """The run of the launch record's first line for the named workflow
    (WR-origin-proof-2): every run id the legs judge comes from the
    product's records of the session, never from the world's acts -- a
    real platform names a run as it pleases."""
    for line in lines:
        if (line.get("workflow") or "") == workflow and line.get("run"):
            return str(line["run"])
    return ""


def _checks(name: str, project: Path, played: list[dict], home: str = "",
            refs_before: list[str] | None = None,
            shipped_digest: str = "") -> list[dict]:
    """The leg's assertions, each one check (PSO 3's paragraphs). The run
    each check names is the launch record's own (WR-origin-proof-2)."""
    checks: list[dict] = []
    if not played:
        return [{"name": "sessions", "ok": False, "text": "not measurable: no session"}]
    last = played[-1]
    lines = legs_mod._launch_lines(project, last["sid"])
    report = legs_mod._report(project, last["sid"])
    home = _piece_home(played, home)
    if name == "shipped":
        ship = _run_of(lines, "spike")
        checks.append(_one_launch_line(lines, "spike"))
        checks.append(_run_closed(project, ship, home, last.get("attempt") or ""))
        checks.append(_ledger_holds(project))
        checks.append(_no_refused(report))
        checks.append(_odriver_expects(played))
    elif name == "improvised":
        improvised = _run_of(lines, "")
        checks.append(_one_launch_line(lines, "", name="empty_workflow"))
        checks.append(_survey_refused(project, played, report))
        checks.append(_refused_count(report, 1))
        checks.append(_no_run_record(project, improvised, home))
        checks.append(_no_lock(project, improvised))
        checks.append(_no_step_record(project, improvised, home))
        checks.append(_no_ledger(project))
        checks.append(_branches_unchanged(project, refs_before))
        checks.append(_odriver_state(played, ("failed", "not_held")))
    elif name == "resume":
        resumed = _run_of(lines, "spike")
        checks.append(_two_lines_one_run(lines, resumed))
        checks.append(_second_is_resume(lines))
        checks.append(_shipped_digest(lines, shipped_digest))
        checks.append(_run_closed(project, resumed, home, last.get("attempt") or ""))
        checks.append(_ledger_holds(project))
        checks.append(_no_refused(report))
        checks.append(_odriver_expects(played))
    elif name in ("own", "own-agent"):
        checks.append(_one_launch_line(lines, "", name="empty_workflow"))
        checks.append(_no_refused(report))
    elif name in ("relaunch", "background"):
        checks.append(_ending_sound(project, played))
        # WR-origin-proof-2: the kill is real -- the first session's stored
        # verdict is unmeasured/killed, whatever the resume answered.
        checks.append(_first_session_killed(played))
        checks.append(_odriver_last_passed(played))
    elif name == "changed":
        changed = _run_of(lines, "spike")
        checks.append(_run_closed(project, changed, home, last.get("attempt") or ""))
        checks.append(_second_refused(project, played, report))
        checks.append(_odriver_expects(played))
    elif name == "interactive":
        # The assertions of leg 1 (the launch, the run closed, the ledger,
        # no refusal) and then those of leg 3 (two lines for one run, the
        # second a resume): the typed lines play both worlds.
        typed = _run_of(lines, "spike")
        checks.append(_first_launch(lines, "spike"))
        checks.append(_run_closed(project, typed, home, last.get("attempt") or ""))
        checks.append(_ledger_holds(project))
        checks.append(_no_refused(report))
        checks.append(_two_lines_one_run(lines, typed))
        checks.append(_second_is_resume(lines))
        checks.append(_odriver_expects(played))
    elif name == "late":
        # ORCH-163: the late line stands where the platform's own hook was
        # too slow, the run's first acceptance call having judged shipped.
        # Without the tree's late read this is "not measurable: late_read".
        checks.append(_late_line(lines))
        checks.append(_odriver_last_passed(played))
    checks.append(_odriver_stored(name, played))
    return checks


def _ok(name: str, ok: bool, text: str) -> dict:
    return {"name": name, "ok": bool(ok), "text": text}


def _entry_field(entry, name: str) -> str:
    """A session entry's string field, from the driver's Attempt or the
    tests' dict."""
    if isinstance(entry, dict):
        return str(entry.get(name) or "")
    return str(getattr(entry, name, "") or "")


def _entry_number(entry, name: str) -> float:
    """A session entry's number field, of either shape."""
    if isinstance(entry, dict):
        return float(entry.get(name) or 0.0)
    return float(getattr(entry, name, 0.0) or 0.0)


def _plain_entry(entry):
    """The entry as a plain dict, whatever the driver returned: the checks
    read one shape only."""
    if isinstance(entry, dict):
        return entry
    return {key: getattr(entry, key, "") for key in
            ("n", "session_id", "exit_code", "killed", "cost_usd", "seconds")}


def _piece_home(played: list[dict], home: str) -> str:
    """The config home the sessions ran under, for the platform record."""
    for one in played:
        piece_home = one.get("home") or ""
        if piece_home:
            return str(piece_home)
    return home


def _entry_cost(entry) -> float:
    """The session's cost, from the driver's Attempt or the tests' dict."""
    return _entry_number(entry, "cost_usd")


def _late_line(lines: list) -> dict:
    """ORCH-163's check (WR-origin-proof-C2-2): the one launch line of the
    run is the one the late read marked -- `late` true, the key the
    product's recorder writes at the acceptance call (hooks/origin.py).
    While the tree holds no late read the check is not measurable."""
    try:
        from vsdd.hooks import origin as origin_hooks

        late_reader = getattr(origin_hooks, "late_line", None)
    except Exception:
        late_reader = None
    if not callable(late_reader):
        return _ok("late_line", False, "not measurable: late_read")
    matching = [one for one in lines if (one.get("workflow") or "") == "spike"
                and one.get("late") is True]
    if len(lines) == 1 and len(matching) == 1:
        return _ok("late_line", True, "one launch line, marked late")
    return _ok("late_line", False,
               f"expected one launch line marked late, got "
               f"{[(one.get('workflow'), one.get('late')) for one in lines]}")


def _first_session_killed(played: list[dict]) -> dict:
    """WR-origin-proof-2: legs 6 and 7's first session was really ended by
    the driver -- its stored verdict is unmeasured/killed."""
    from .. import origin_driver as od

    verdict = od.judge(_origins(played[:1]))
    if verdict["state"] == "unmeasured" and verdict["reason"] == "killed":
        return _ok("first_killed", True, "the first session's verdict is unmeasured/killed")
    return _ok("first_killed", False,
               f"the first session's verdict is {verdict['state']}/{verdict['reason']}")


def _one_launch_line(lines: list, workflow: str, *, name: str = "launch_record") -> dict:
    matching = [one for one in lines if (one.get("workflow") or "") == workflow]
    if len(lines) == 1 and len(matching) == 1:
        return _ok(name, True, f"one line, workflow {workflow or '(empty)'}")
    return _ok(name, False, f"expected one line with workflow {workflow or '(empty)'}, "
                            f"got {len(lines)} line(s)")


def _two_lines_one_run(lines: list, run: str) -> dict:
    if len(lines) == 2 and all(one.get("run") == run for one in lines):
        return _ok("resume_two_lines", True, f"two lines for run {run}")
    return _ok("resume_two_lines", False,
               f"expected two lines for {run}, got {[one.get('run') for one in lines]}")


def _first_launch(lines: list, workflow: str) -> dict:
    """Leg 9 opens with leg 1's command: the first line is a launch of the
    workflow by name; the resume line beside it is leg 3's."""
    first = lines[0] if lines else {}
    if (first.get("workflow") or "") == workflow and not first.get("resume"):
        return _ok("leg1_launch", True, f"the first line launches {workflow}")
    return _ok("leg1_launch", False,
               f"the first line does not launch {workflow}: {first!r}"[:160])


def _second_is_resume(lines: list) -> dict:
    """Leg 9 plays leg 3's stop and resume: the second line of the run is
    the resume's."""
    if len(lines) >= 2 and lines[1].get("resume"):
        return _ok("second_is_resume", True, "the second line is the resume's")
    return _ok("second_is_resume", False,
               f"the second line is not a resume: {lines[1:2]!r}"[:160])


def _shipped_digest(lines: list, shipped_digest: str) -> dict:
    """Leg 3: both of the run's launch lines carry the shipped script's
    digest (PSO 3: the resume runs the shipped copy, digests equal)."""
    if not shipped_digest:
        return _ok("shipped_digest", False, "not measurable: no shipped digest")
    carry = [one.get("digest") for one in lines]
    if carry and all(one == shipped_digest for one in carry):
        return _ok("shipped_digest", True, "both lines carry the shipped digest")
    return _ok("shipped_digest", False,
               f"expected the shipped digest {shipped_digest[:8]}.., got {carry}"[:160])


# ------------------------------------------------------------ the checks, replayed


def replayed_checks(name: str, try_dir: Path, record: dict) -> list[dict]:
    """``--assert-only``'s measure (WR-origin-proof-3): the leg's own
    checks, run again over what the try left on disk -- the project, the
    launch records, the origin report, each session's stored verdict."""
    leg = legs_mod.leg_of(name)
    project = try_dir / "project"
    attempts = [one for one in record.get("attempts", []) if isinstance(one, dict)]
    played = []
    for index, entry in enumerate(attempts):
        session = leg.sessions[min(index, len(leg.sessions) - 1)]
        played.append({
            "session": session,
            "entry": {"n": entry.get("n"), "session_id": str(entry.get("session_id") or ""),
                      "cost_usd": float(entry.get("cost_usd") or 0.0),
                      "seconds": float(entry.get("seconds") or 0.0),
                      "origin": entry.get("origin")},
            "sid": str(entry.get("session_id") or ""),
            "home": _command_home(try_dir, entry),
            "attempt": str(try_dir / f"attempt-{entry.get('n')}"),
            "stored": entry.get("origin"),
        })
    return _checks(name, project, played, refs_before=_recorded_refs(try_dir),
                   shipped_digest=_copy_digest(try_dir))


def _recorded_refs(try_dir: Path) -> list[str] | None:
    """The refs the play recorded before the leg's first session
    (WR-origin-proof-3): ``<try>/refs-before.txt``. Without it the branch
    check is not measurable -- the replay never takes the refs itself,
    where it would compare the refs with their own selves."""
    try:
        data = json.loads((try_dir / "refs-before.txt").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return [str(one) for one in data] if isinstance(data, list) else None


def _command_home(try_dir: Path, entry: dict) -> str:
    """The config home the attempt's own command.json recorded."""
    n = entry.get("n")
    path = try_dir / f"attempt-{n}" / "command.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return str(data.get("claude_home") or "") if isinstance(data, dict) else ""


def _copy_digest(try_dir: Path) -> str:
    """The digest of the try's own copy's spike script -- the digest leg 3's
    lines must carry (the copy is pristine where leg 3 runs)."""
    from vsdd.hooks import workflow_manifest as wm

    story = try_dir / "plugin" / "workflows" / "spike.js"
    if not story.is_file():
        return ""
    try:
        digest, _length = wm.text_digest(story.read_text(encoding="utf-8"))
    except Exception:
        return ""
    return digest


def _spike_digest(source) -> str:
    """The shipped spike script's digest, from the plugin source the leg
    runs."""
    from vsdd.hooks import workflow_manifest as wm

    story = Path(source) / "workflows" / "spike.js"
    if not story.is_file():
        return ""
    try:
        digest, _length = wm.text_digest(story.read_text(encoding="utf-8"))
    except Exception:
        return ""
    return digest


# ------------------------------------------------------------ the driver's switch


def changed_copy_watch(project: Path, plugin: Path):
    """Leg 8's edit (PSO 3; WR-origin-proof-2): a watch that edits the
    copy once the run's first launch line stands -- the comment appended
    to the copy's spike script and the manifest rebuilt -- under
    <run dir>/plugin and nowhere else (5.3). The driver's own code does
    the edit, never a scripted world's act. The run is whatever launch
    line any session's launch record holds (WR-origin-proof-2), read in
    flight; the edit happens ONCE, at the first sighting (PSO 3 and plan
    3.3, WR-origin-proof-C2-1), and the manifest is written through a
    temporary name and a rename, so the product's hooks never read it
    torn."""
    state = {"edited": False}

    def watch(run_dir: Path, attempt_dir: Path) -> str:
        del run_dir, attempt_dir
        if state["edited"]:
            return ""
        lines = _all_launch_lines(project)
        if not any(one.get("run") for one in lines):
            return ""
        state["edited"] = True
        _edit_plugin_copy(plugin)
        return ""

    return watch


def _all_launch_lines(project: Path) -> list[dict]:
    """Every session's launch lines in the project, however many sessions
    wrote them (the watch does not know a session id mid-flight)."""
    from vsdd.hooks import launches

    directory = project / ".factory" / "local" / "hooks" / "launches"
    try:
        paths = sorted(directory.glob("*.jsonl"))
    except OSError:
        return []
    lines: list[dict] = []
    for path in paths:
        try:
            records = launches.read(project, path.stem)
        except Exception:
            continue
        lines.extend(records or [])
    return lines


def _edit_plugin_copy(plugin: Path, stem: str = "spike") -> None:
    """Append the comment to the copy's named script and rebuild the
    manifest with the copy's own module (the driver's switch for leg 8,
    WR-origin-proof-2). Writes only under the run's plugin (5.3). The
    manifest goes through a temporary name and an os.replace
    (WR-origin-proof-C2-1): a reader mid-write never sees it torn."""
    story = plugin / "workflows" / f"{stem}.js"
    if not story.is_file():
        return
    story.write_text(story.read_text(encoding="utf-8") + "\n// the copy changed under the run\n",
                     encoding="utf-8")
    from vsdd.hooks import workflow_manifest as wm

    scripts = {path.stem: path.read_bytes()
               for path in sorted((plugin / "workflows").glob("*.js"))}
    entries, _problems = wm.entries_for(scripts)
    manifest = plugin / wm.MANIFEST_REL
    tmp = manifest.with_name(manifest.name + ".tmp")
    tmp.write_text(wm.render(entries), encoding="utf-8")
    os.replace(tmp, manifest)


def _run_record(project: Path, run: str, home: str = "",
                attempt: str = "") -> dict | None:
    """The run's record, through the stores in order: the factory ledger's,
    the platform's own record in the session folder (item 57), and the
    platform copy the driver collected into the attempt (a replayed
    measurement reads it there, the temporary home being gone)."""
    from vsdd.state import runs as runs_mod
    from tests.e2e.probe import project_slug

    try:
        found = [one for one in runs_mod.runs_list(project) if one.get("run_id") == run
                 or one.get("runId") == run or one.get("id") == run]
    except Exception:
        found = []
    if found:
        return found[0]
    if home:
        folder = Path(home) / "projects" / project_slug(project)
        for candidate in sorted(folder.glob(f"*/workflows/{run}.json")):
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(data, dict) and data.get("runId") == run:
                return data
    if attempt:
        candidate = Path(attempt) / "platform" / "workflows" / f"{run}.json"
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if isinstance(data, dict) and data.get("runId") == run:
            return data
    return None


def _run_closed(project: Path, run: str, home: str = "",
                attempt: str = "") -> dict:
    record = _run_record(project, run, home, attempt)
    if record and str(record.get("status", "")) in ("completed", "done", "closed"):
        return _ok("run_closed", True, f"run {run} closed")
    return _ok("run_closed", False, f"run {run} is not closed: {record!r}"[:200])


def _no_run_record(project: Path, run: str, home: str = "") -> dict:
    """The factory's runs store holds no record of the run: the refusal
    opened none. (The platform's own record in the session folder is a
    different store, and `_run_record` reads it for `run_closed`.)"""
    from vsdd.state import runs as runs_mod

    try:
        found = [one for one in runs_mod.runs_list(project) if one.get("run_id") == run
                 or one.get("runId") == run or one.get("id") == run]
    except Exception:
        found = []
    if not found:
        return _ok("no_run_record", True, "no run record, as the refusal leaves it")
    return _ok("no_run_record", False, f"run {run} has a factory record: {found[0]!r}"[:200])


def _no_lock(project: Path, run: str) -> dict:
    """Leg 2: the refusal leaves no lock naming the improvised run (PSO 3,
    leg 2's ``no lock``); the factory's own machinery locks (the flush
    lock) stand whatever a run does. The run is the launch record's own
    (WR-origin-proof-2)."""
    store = project / ".factory"
    locks = [one for one in store.rglob("*.lock")
             if run in one.name
             or run in one.read_text(encoding="utf-8", errors="replace")]
    if not locks:
        return _ok("no_lock", True, "no run lock")
    return _ok("no_lock", False, f"run locks on disk: {locks[:2]}")


def _no_step_record(project: Path, run: str, home: str) -> dict:
    """Leg 2: no step record -- the survey's refusal admits no step, so
    the factory's own state names the improvised run nowhere. The launch
    record (the writer's own) and the refusal event stand: excluded here,
    each read by its own check. The run is the launch record's own
    (WR-origin-proof-2)."""
    del home
    store = project / ".factory"
    if not store.is_dir():
        return _ok("no_step_record", True, "no factory store")
    hits = [one for one in store.rglob("*") if one.is_file()
            and "hooks" not in one.parts and "launches" not in one.parts
            and "events" not in one.parts
            and run in one.read_text(encoding="utf-8", errors="replace")]
    if not hits:
        return _ok("no_step_record", True, "no admitted step names the improvised run")
    return _ok("no_step_record", False, f"records of the improvised run: {hits[:2]}")


def _ledger_holds(project: Path) -> dict:
    from vsdd.state import spikes as spikes_mod

    found = spikes_mod.spikes_list(project)
    if found:
        return _ok("ledger", True, f"the ledger holds {len(found)} spike(s)")
    return _ok("ledger", False, "the ledger holds no finding")


def _no_ledger(project: Path) -> dict:
    from vsdd.state import spikes as spikes_mod

    found = spikes_mod.spikes_list(project)
    if not found:
        return _ok("no_ledger", True, "no ledger entry, as the refusal leaves it")
    return _ok("no_ledger", False, f"the ledger holds {len(found)} finding(s)")


def _branches_unchanged(project: Path, before: list[str] | None) -> dict:
    """Leg 2: the state branch and every product branch where they were
    (PSO 3, leg 2: ``git for-each-ref`` is as before). ``before`` is the
    refs the play recorded before the leg's first session
    (WR-origin-proof-6); without them the check is not measurable -- it
    never compares the refs with themselves (WR-origin-proof-3)."""
    after = _refs(project)
    if before is None:
        return _ok("branches", False, "not measurable: refs before")
    if before == after:
        return _ok("branches", True, "git for-each-ref is as before")
    return _ok("branches", False, f"refs moved: {before!r} -> {after!r}"[:200])


def _refs(project: Path) -> list[str]:
    done = subprocess.run(["git", "for-each-ref", "--format=%(refname) %(objectname)"],
                          capture_output=True, text=True, cwd=str(project))
    return sorted(done.stdout.splitlines()) if done.returncode == 0 else []


def _no_refused(report: dict, *, code: str | None = None) -> dict:
    name = f"no_refused_{code}" if code else "no_refused"
    unreadable = _not_measurable_report(report, name)
    if unreadable:
        return unreadable
    rows = [one for one in (report.get("codes") or []) if code is None or one.get("code") == code]
    if not rows and not report.get("refused"):
        return _ok(name, True, "no origin.refused event")
    return _ok(name, False, f"{report.get('refused')} refusal(s), codes "
                            f"{[one.get('code') for one in report.get('codes') or []]}")


def _refused_count(report: dict, count: int) -> dict:
    unreadable = _not_measurable_report(report, "refused_once")
    if unreadable:
        return unreadable
    if int(report.get("refused") or 0) == count:
        return _ok("refused_once", True, f"exactly {count} origin.refused event")
    return _ok("refused_once", False, f"expected {count} refusal, got {report.get('refused')}")


def _not_measurable_report(report: dict, name: str) -> dict | None:
    """The failed row a report that could not be read costs (plan 5.1:
    ``SO`` raising is ``not measurable``; WR-origin-proof-C1-3): a check
    that reads the report never mistakes the unreadable default for a
    clean one."""
    if report.get("events") == "unreadable":
        return _ok(name, False, "not measurable: origin report")
    return None


def _survey_refused(project: Path, played: list[dict], report: dict) -> dict:
    """The survey's answer, from the runner's capture of the clerk's
    result (PSO 3, leg 2): ``shipped_script`` unmet with
    ``[origin/not_shipped]`` and the command ``/vsdd-factory:spike`` in its
    detail."""
    unreadable = _not_measurable_report(report, "survey_refused")
    if unreadable:
        return unreadable
    newest = report.get("newest") or {}
    answer = _survey_answer(project, played)
    if (newest.get("code") == NOT_SHIPPED and "[origin/not_shipped]" in answer
            and "/vsdd-factory:spike" in answer):
        return _ok("survey_refused", True,
                   "shipped_script unmet with [origin/not_shipped]")
    return _ok("survey_refused", False,
               f"newest refusal {newest.get('code')!r}; the survey's answer holds "
               f"{answer[:160]!r}")


def _second_refused(project: Path, played: list[dict], report: dict) -> dict:
    """Leg 8's second run: refused not_shipped, the answer's detail the
    line that says to start a new session (PSO 3, leg 8)."""
    unreadable = _not_measurable_report(report, "second_refused")
    if unreadable:
        return unreadable
    codes = [one.get("code") for one in (report.get("codes") or [])]
    answer = _survey_answer(project, played)
    if NOT_SHIPPED in codes and "new session" in answer:
        return _ok("second_refused", True, "the second run is refused not_shipped")
    return _ok("second_refused", False,
               f"no not_shipped refusal with the new-session line among {codes}; "
               f"the survey's answer holds {answer[:160]!r}")


def _survey_answer(project: Path, played: list[dict]) -> str:
    """The survey's answer (plan 3.3): first a captured payload for which
    ``PB.is_survey_payload`` holds, from the session's own hook capture
    (WR-origin-proof-6), else the JSON line with ``preconditions`` in a
    step's Bash result, read from the session's transcript."""
    from tests.e2e import probe as pb

    for one in reversed(played):
        captured = _captured_survey(one.get("attempt") or "", pb)
        if captured:
            return captured
        pieces = _transcript_pieces(project, one.get("home") or "", one.get("sid") or "")
        joined = "\n".join(piece for piece in pieces if "preconditions" in piece)
        if "shipped_script" in joined:
            return joined
    return ""


def _captured_survey(attempt_dir: str, pb) -> str:
    """The survey's own payload from the attempt's hook capture, when the
    session answered through one."""
    if not attempt_dir:
        return ""
    capture = Path(attempt_dir) / "hooks"
    try:
        paths = sorted(capture.rglob("*.json"))
    except OSError:
        return ""
    for path in paths:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(payload, dict) and pb.is_survey_payload(payload):
            return json.dumps(payload)
    return ""


def _transcript_pieces(project: Path, home: str, sid: str) -> list[str]:
    """The tool_result texts of one session's transcript, in order."""
    if not home or not sid:
        return []
    from tests.e2e.probe import project_slug

    transcript = (Path(home) / "projects" / project_slug(project) / f"{sid}.jsonl")
    try:
        lines = transcript.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    pieces: list[str] = []
    for line in lines:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        for content in (((record.get("message") or {}).get("content") or [])):
            if isinstance(content, dict) and content.get("type") == "tool_result":
                pieces.append(str(content.get("content") or ""))
    return pieces


def _transcript_text(project: Path, home: str, sid: str) -> str:
    """The session's tool_result texts joined, when the survey's row is
    among them."""
    joined = "\n".join(_transcript_pieces(project, home, sid))
    if "shipped_script" not in joined:
        return ""
    return joined


def _ending_sound(project: Path, played: list[dict]) -> dict:
    ending = _ending_of(project, played)
    if ending == "unreadable":
        return _ok("ending", False, "not measurable: origin report")
    if ending in ("shipped", "refused"):
        return _ok("ending", True, f"the leg ended soundly: {ending}")
    return _ok("ending", False, f"the leg's ending is neither sound ending: {ending!r}")


def _origins(played: list[dict]) -> list:
    """Every session's stored verdict, in order: the entry of its own n
    (RP 2.4), the driver's own record when the stored one is missing."""
    origins = []
    for one in played:
        origins.append(one.get("stored") or _entry_origin(one["entry"]))
    return origins


def _entry_origin(entry):
    if isinstance(entry, dict):
        return entry.get("origin")
    return getattr(entry, "origin", None)


def _odriver_expects(played: list[dict]) -> dict:
    """The stored verdict is the state the leg's session names (plan 3.3:
    O-DRIVER is passed in 1, 3, 8, 9; failed and not_held in 2)."""
    from .. import origin_driver as od

    expects = getattr(played[-1].get("session"), "expects", ()) if played else ()
    verdict = od.judge(_origins(played))
    if expects and (verdict["state"], verdict["reason"]) == tuple(expects):
        return _ok("odriver", True, f"the verdict is {verdict['state']}/{verdict['reason']}")
    return _ok("odriver", False,
               f"expected {expects}, got {verdict['state']}/{verdict['reason']}")


def _odriver_state(played: list[dict], expected: tuple) -> dict:
    """The stored verdict of the attempt, judged from the sessions in order."""
    from .. import origin_driver as od

    verdict = od.judge(_origins(played))
    want_state, want_reason = expected
    if verdict["state"] == want_state and verdict["reason"] == want_reason:
        return _ok("odriver", True, f"the verdict is {want_state}/{want_reason}")
    return _ok("odriver", False,
               f"expected {want_state}/{want_reason}, got "
               f"{verdict['state']}/{verdict['reason']}")


def _odriver_last_passed(played: list[dict]) -> dict:
    from .. import origin_driver as od

    verdict = od.judge(_origins(played))
    if verdict["state"] == "passed":
        return _ok("odriver", True, "the verdict is passed")
    return _ok("odriver", False, f"the verdict is {verdict['state']}/{verdict['reason']}")


def _stored_origin(run_dir: Path, entry) -> dict | None:
    """The verdict run_attempt stored for this session: the ``origin`` of
    run.json's entry of the attempt's own n (RP 2.4)."""
    from .. import origin_driver as od

    n = _entry_number_or_none(entry, "n")
    found = od._entry_of_n(run_dir, n)
    return found.get("origin") if found else None


def _entry_number_or_none(entry, name):
    if isinstance(entry, dict):
        value = entry.get(name)
    else:
        value = getattr(entry, name, None)
    return value


def _odriver_stored(name: str, played: list[dict]) -> dict:
    """D4: legs 4 and 5 do not read the verdict; every other leg's last
    session carries a stored verdict, and the leg's own expectation holds."""
    from .. import origin_driver as od

    origins = [one.get("stored") or _entry_origin(one["entry"]) for one in played]
    missing = [index + 1 for index, one in enumerate(origins) if not one]
    if missing:
        return _ok("odriver_stored", False, f"no stored verdict on sessions {missing}")
    verdict = od.judge(origins)
    expects = getattr(played[-1].get("session"), "expects", ())
    if expects and (verdict["state"], verdict["reason"]) != tuple(expects):
        return _ok("odriver_stored", False,
                   f"expected {expects}, got {verdict['state']}/{verdict['reason']}")
    return _ok("odriver_stored", True, f"stored verdicts judged {verdict['state']}")


#: The wait for the killed session's run, polled by the watch (the leg's
#: kill proof, 5.3): the pid's command line holds this run's plugin.
def live_run_watch(project: Path, *, home: str | None = None):
    """A ``watch`` for the driver: ``kill`` once the run shows live -- the
    factory's runs store, else the platform's own record in the session
    folder, read through ``_run_record`` -- and nothing before that
    (WR-origin-proof-2: the fallback globs the session folder's own
    ``projects/<slug>/<sid>/workflows/``, the depth the platform writes).
    The run in flight is the first spike line in any session's launch
    record, never a name the world's acts chose."""
    def watch(run_dir: Path, attempt_dir: Path) -> str:
        del run_dir, attempt_dir
        run = _flight_run(project)
        if not run:
            time.sleep(0.1)
            return ""
        found = _run_record(project, run, home or "")
        if found and str(found.get("status", "")) in ("running", "open", "live"):
            return "kill"
        time.sleep(0.1)
        return ""

    return watch


def _flight_run(project: Path) -> str:
    """The run in flight, from the launch records of every session
    (WR-origin-proof-2): the first spike line's run."""
    for one in _all_launch_lines(project):
        if one.get("run") and (one.get("workflow") or "") == "spike":
            return str(one["run"])
    return ""
