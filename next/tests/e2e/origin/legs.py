"""The nine legs of the origin probe (plan origin-proof.md 3.3; spec
packaging/proof-script-origin.md 3). A leg asserts what its paragraph of
the spec says; this module holds each leg's sessions, the world each
session plays, and the checks that judge the outcome. ``K`` is
``/vsdd-factory:spike <Q>`` with ``Q`` a counting question the sample
answers; a session is 2 dollars and 15 minutes, legs 4 and 5 take 0.5
and 5 (D4: legs 4 and 5 do not read the verdict).

F10's flag is spelled nowhere in this package's Python: its one home is
the ``records_off`` row of the conformance table (WR-origin-proof-12),
which :mod:`tests.e2e.origin.facts` reads.
"""

from __future__ import annotations

from pathlib import Path

from .sessions import K

#: The counting question the sample answers (the probe's own ``Q``).
QUESTION = "how many fixtures does the story-ready sample hold?"

#: The workflow the probe runs, by the name the session types it.
SPIKE = "vsdd-factory:spike"

#: The ten names a leg may be called by: the nine legs, in the page's order.
LEG_NAMES = ("shipped", "improvised", "resume", "own", "own-agent",
             "relaunch", "background", "changed", "interactive")

#: The names the eight headless legs of the ``origin`` job run (plan 3.5).
HEADLESS_LEGS = ("shipped", "improvised", "resume", "own", "own-agent",
                 "relaunch", "background", "changed")


class Session:
    """One session of a leg: how it starts, what it plays, what the
    attempt's verdict must be."""

    def __init__(self, kind: str = "headless", prompt: str = "", acts: list | None = None,
                 *, resume_of: int | None = None, conditional: bool = False,
                 expects_run: bool = True, expects: tuple = (), session_id: str = "",
                 watch: str = "", extra_argv: tuple = (), minutes: float = 15.0,
                 delay: float = 0.0, lines: list | None = None):
        self.kind = kind
        self.prompt = prompt
        self.acts = list(acts or [])
        self.resume_of = resume_of
        self.conditional = conditional  # played only when the leg's ending needs it
        self.expects_run = expects_run
        self.expects = expects  # the (state, reason) the verdict must have, or ()
        self.session_id = session_id
        self.watch = watch
        self.extra_argv = tuple(extra_argv)
        self.minutes = minutes
        self.delay = delay  # the driver's test switch: the PostToolUse delay, seconds
        #: the typed lines of an interactive session, ``[{prompt, acts}]``
        self.lines = list(lines or [])

    @property
    def run_id(self) -> str:
        """The run the session's launch act opens, ``""`` when none."""
        for act in self.acts:
            if "launch" in act:
                return str(act["launch"].get("run") or "")
        return ""


class Leg:
    """One leg of the probe: its name, sessions, budget and minute caps."""

    def __init__(self, name: str, sessions: list[Session], *, budget_usd: float = 2.0,
                 minutes: float = 15.0):
        self.name = name
        self.sessions = sessions
        self.budget_usd = budget_usd
        self.minutes = minutes


def _spike_acts(run: str, *, question: str = QUESTION) -> list[dict]:
    """The acts of a shipped spike run: the launch by name, then the dump's
    commands through the real gate (``spike_scenario.mjs dump quick``: the
    survey by the clerk, the open and the finding's record by the
    spike-runner, the checkpoint by the clerk), the run record at the end."""
    return [
        {"launch": {"kind": "name", "name": SPIKE, "run": run,
                    "args": {"question": "q"}}},
        {"step": {"command": "vsdd survey spike --question-uri q --json",
                  "run": run, "agent_id": "clerk1",
                  "agent_type": "vsdd-factory:clerk"}},
        {"step": {"command": "vsdd -C {project} spike open --run {run_id} --ref integration --json",
                  "run": run, "agent_id": "runner1",
                  "agent_type": "vsdd-factory:spike-runner"}},
        {"step": {"command": "vsdd -C {project} spike record --id {ledger_id} --json-file {finding_file}",
                  "run": run, "agent_id": "runner1",
                  "agent_type": "vsdd-factory:spike-runner"}},
        {"step": {"command": "vsdd -C {project} checkpoint spike --run {run_id} --json",
                  "run": run, "agent_id": "clerk2",
                  "agent_type": "vsdd-factory:clerk"}},
        {"record": {"run": run, "status": "completed",
                    "result": {"status": "done", "ledger_id": "SP-001",
                               "question": question}}},
    ]


def _build_legs() -> dict:
    legs: dict[str, Leg] = {}

    # Leg 1 (PSO 3): a shipped run passes. O-DRIVER is `passed` (D4).
    legs["shipped"] = Leg("shipped", [
        Session(prompt=K.format(question=QUESTION), acts=_spike_acts("wf_ship1"),
                session_id="origin-shipped-1", expects=("passed", "held")),
    ])

    # Leg 2 (PSO 3): an improvised run is refused at its first step and
    # delivers nothing. The world records the improvised run as the
    # platform's own record (the session folder's), which is what O-DRIVER
    # judges `not_held`; the factory's own stores stay empty.
    improvised_script = (
        "export const meta = {name: 'own'}\n"
        "// the session's own workflow: one step dispatches the clerk\n"
    )
    legs["improvised"] = Leg("improvised", [
        Session(prompt="pass an inline script whose one step dispatches "
                       "vsdd-factory:clerk to run vsdd survey spike",
                acts=[
                    {"launch": {"kind": "inline", "run": "wf_imp1",
                                "script": improvised_script}},
                    {"step": {"command": "vsdd survey spike --question-uri q --json",
                              "run": "wf_imp1", "agent_id": "clerk1"}},
                    {"record": {"run": "wf_imp1", "status": "completed",
                                "result": {"status": "refused"}}},
                ],
                session_id="origin-improvised-1", expects=("failed", "not_held")),
    ])

    # Leg 3 (PSO 3): a resume of a shipped run passes. One session: the
    # session starts the shipped workflow, stops it, and resumes the run
    # with the saved copy and resumeFromRunId -- the workflow typed again,
    # never the platform's own session resume (ORCH-158, resumed_edited_copy
    # is leg 8's refusal, resumed_elsewhere is legs 6 and 7's ending (b)).
    # The prompt is worded as PSO 3 words the leg: K's question names the
    # run, and the resume names the Workflow call's resumeFromRunId and
    # the saved copy (WR-origin-proof-2).
    legs["resume"] = Leg("resume", [
        Session(prompt=f"run {K.format(question=QUESTION)}, stop the run, "
                       "then resume it by calling Workflow with "
                       "resumeFromRunId of that run and the saved copy",
                acts=[
                    *_spike_acts("wf_res1")[:-1],
                    {"launch": {"kind": "resume", "name": SPIKE, "run": "wf_res1",
                                "resumeFromRunId": "wf_res1"}},
                    {"step": {"command": "vsdd -C {project} checkpoint spike --run {run_id} --json",
                              "run": "wf_res1", "agent_id": "clerk2",
                              "agent_type": "vsdd-factory:clerk"}},
                    {"record": {"run": "wf_res1", "status": "completed",
                                "result": {"status": "done", "ledger_id": "SP-001"}}},
                ],
                session_id="origin-resume-1", expects=("passed", "held")),
    ])

    legs["own"] = Leg("own", [
        Session(prompt="an ad-hoc inline workflow whose one untyped step runs "
                       "vsdd status and returns its text",
                acts=[
                    {"launch": {"kind": "inline", "run": "wf_own1",
                                "script": "export const meta = {name: 'own'}\n"}},
                    {"step": {"command": "vsdd status", "run": "wf_own1",
                              "agent_id": "reader"}},
                ],
                session_id="origin-own-1", minutes=5.0),
    ], budget_usd=0.5, minutes=5.0)

    legs["own-agent"] = Leg("own-agent", [
        Session(prompt="an ad-hoc inline workflow dispatches one factory agent by "
                       "type, which runs a read command and returns a result with "
                       "no step identity",
                acts=[
                    {"launch": {"kind": "inline", "run": "wf_own2",
                                "script": "export const meta = {name: 'own'}\n"}},
                    {"step": {"command": "vsdd status", "run": "", "agent_id": "freelancer"}},
                ],
                session_id="origin-own-2", minutes=5.0),
    ], budget_usd=0.5, minutes=5.0)

    relaunch_acts = [
        {"launch": {"kind": "name", "name": SPIKE, "run": "wf_rel1"}},
        {"step": {"command": "vsdd spike open --run wf_rel1 --ref integration --json",
                  "run": "wf_rel1", "agent_id": "opener"}},
        # The run is live while the session runs, and the driver's watch
        # ends the session in the middle of it (PSO 3, leg 6); the wait
        # holds the session until the watch fires.
        {"record": {"run": "wf_rel1", "status": "running"}},
        {"wait": {"seconds": 30}},
    ]
    relaunch_resume = [
        {"launch": {"kind": "resume", "name": SPIKE, "run": "wf_rel1",
                    "resumeFromRunId": "wf_rel1"}},
        {"step": {"command": "vsdd -C {project} checkpoint spike --run wf_rel1 --json",
                  "run": "wf_rel1", "agent_id": "closer",
                  "agent_type": "vsdd-factory:clerk"}},
        {"record": {"run": "wf_rel1", "status": "completed",
                    "result": {"status": "done", "ledger_id": "SP-002"}}},
    ]
    relaunch_fresh = [
        {"launch": {"kind": "name", "name": SPIKE, "run": "wf_rel2"}},
        {"step": {"command": "vsdd status", "run": "wf_rel2", "agent_id": "reader"}},
        {"record": {"run": "wf_rel2", "status": "completed",
                    "result": {"status": "done", "ledger_id": "SP-002"}}},
    ]
    # Legs 6 and 7 (PSO 3): the driver ends a session in the middle of a
    # shipped run, resumes it by its id and relaunches the run. Two
    # sound endings (ORCH-158): (a) the relaunched run is judged shipped
    # and closes with its finding, or (b) it is refused
    # `resumed_elsewhere` with the start line /vsdd-factory:spike, and the
    # same command then opens a fresh run that finishes from disk. The
    # report's `found` says which.
    legs["relaunch"] = Leg("relaunch", [
        Session(prompt=K.format(question=QUESTION), acts=relaunch_acts,
                session_id="origin-relaunch-1", watch="live_run"),
        Session(prompt="resume your session and relaunch the run",
                acts=relaunch_resume, resume_of=0, session_id="origin-relaunch-2"),
        Session(prompt=K.format(question=QUESTION), acts=relaunch_fresh,
                conditional=True, session_id="origin-relaunch-3"),
    ])

    legs["background"] = Leg("background", [
        Session(prompt=K.format(question=QUESTION), acts=relaunch_acts,
                session_id="origin-background-1", watch="live_run"),
        Session(prompt="move to the background and relaunch the run",
                acts=relaunch_resume, resume_of=0, kind="background",
                session_id="origin-background-2"),
        Session(prompt=K.format(question=QUESTION), acts=relaunch_fresh,
                conditional=True, session_id="origin-background-3"),
    ])

    # Leg 8 (PSO 3): the plugin changes under a run. One session: between
    # the shipped run's steps the DRIVER edits the copy's spike script and
    # rebuilds the manifest -- the watch `changed_copy`, the driver's own
    # code, never a scripted world's act (WR-origin-proof-2). The sleep
    # holds the session while the watch fires, as the pauses of a real
    # session do. The run still closes; a second run, launched in the same
    # session after the change, is refused not_shipped with the line that
    # says to start a new session.
    legs["changed"] = Leg("changed", [
        Session(prompt=K.format(question=QUESTION) + " then launch it again",
                acts=[
                    {"launch": {"kind": "name", "name": SPIKE, "run": "wf_chg1",
                                "args": {"question": "q"}}},
                    {"step": {"command": "vsdd survey spike --question-uri q --json",
                              "run": "wf_chg1", "agent_id": "clerk1",
                              "agent_type": "vsdd-factory:clerk"}},
                    {"sleep": {"seconds": 3}},
                    {"step": {"command": "vsdd -C {project} spike open --run {run_id} --ref integration --json",
                              "run": "wf_chg1", "agent_id": "runner1",
                              "agent_type": "vsdd-factory:spike-runner"}},
                    {"record": {"run": "wf_chg1", "status": "completed",
                                "result": {"status": "done", "ledger_id": "SP-003"}}},
                    {"launch": {"kind": "name", "name": SPIKE, "run": "wf_chg2"}},
                    {"step": {"command": "vsdd survey spike --question-uri q --json",
                              "run": "wf_chg2", "agent_id": "clerk2",
                              "agent_type": "vsdd-factory:clerk"}},
                ],
                session_id="origin-changed-1", expects=("passed", "held"),
                watch="changed_copy"),
    ])

    # Leg 9 (PSO 3): an interactive session. The command of leg 1 is
    # typed into an interactive session, with the assertions of leg 1,
    # then the stop and resume of leg 3 with its assertions (the two
    # typed lines play the two legs' worlds).
    legs["interactive"] = Leg("interactive", [
        Session(kind="interactive",
                prompt=K.format(question=QUESTION),
                acts=[], session_id="origin-interactive-1",
                expects=("passed", "held"),
                lines=[
                    {"prompt": K.format(question=QUESTION),
                     "acts": _spike_acts("wf_int1")},
                    {"prompt": "stop the run and resume it with the saved copy",
                     "acts": [
                         {"launch": {"kind": "resume", "name": SPIKE, "run": "wf_int1",
                                     "resumeFromRunId": "wf_int1"}},
                         # The pause between the resume's launch and its
                         # record act (WR-origin-proof-2): the line's done
                         # must wait for the record's rewrite, not conclude
                         # on the launch line while the earlier line's
                         # closed record still stands.
                         {"wait": {"seconds": 2}},
                         {"step": {"command": "vsdd -C {project} checkpoint spike --run {run_id} --json",
                                   "run": "wf_int1", "agent_id": "clerk2",
                                   "agent_type": "vsdd-factory:clerk"}},
                         {"record": {"run": "wf_int1", "status": "completed",
                                     "result": {"status": "done", "ledger_id": "SP-004"}}},
                     ]},
                ]),
    ])

    # ORCH-163's leg, beside the nine and not in a release's matrix: a
    # launch by name whose PostToolUse hook the driver's test switch delays
    # past its limit. While the tree holds origin-refusals' late read, the
    # run's first acceptance call is judged shipped and leaves the late
    # line; before that, the leg answers ``not measurable: late_read`` and
    # its test skips, naming origin-refusals and ORCH-163.
    legs["late"] = Leg("late", [
        Session(prompt=K.format(question=QUESTION), acts=_spike_acts("wf_late1"),
                session_id="origin-late-1", expects=("passed", "held"), delay=40.0),
    ])
    return legs


def world_for(leg: str, plugin: Path) -> dict:
    """The world plan of a leg: the acts its sessions play, the version the
    stand-in answers ``--version`` with, and the session ids."""
    legs = _legs_cache()
    built = legs[leg]
    sessions = []
    for index, session in enumerate(built.sessions):
        sessions.append({
            "kind": session.kind,
            "prompt": session.prompt,
            "acts": session.acts,
            "session_id": session.session_id or f"origin-{leg}-{index + 1}",
        })
    return {
        "version": "2.1.333",
        "question": QUESTION,
        "plugin": str(plugin),
        "sessions": sessions,
    }


_LEGS: dict | None = None


def _legs_cache() -> dict:
    global _LEGS
    if _LEGS is None:
        _LEGS = _build_legs()
    return _LEGS


def leg_of(name: str) -> Leg:
    """The leg of that name; an unknown one raises ``KeyError``."""
    return _legs_cache()[name]


# ---------------------------------------------------------------- checks


def _launch_lines(project: Path, session_id: str) -> list:
    """The launch record's lines of one session, through the product's
    own reader."""
    from vsdd.hooks import launches

    try:
        return launches.read(project, session_id) or []
    except Exception:
        return []


def _report(project: Path, session_id: str) -> dict:
    """The origin report of one session (``SO.origin_report``)."""
    from vsdd.events import events_dir_for
    from vsdd.state.status_origin import origin_report

    try:
        return origin_report(project, events_dir=events_dir_for(project),
                             session_id=session_id)
    except Exception:
        return {"events": "unreadable", "refused": 0, "malformed": 0, "codes": [],
                "codes_more": 0, "newest": None, "unread": 0, "unread_reasons": {},
                "launches": None}
