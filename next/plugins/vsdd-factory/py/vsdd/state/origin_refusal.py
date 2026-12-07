"""The one refusal message of decision D36 and the doors that refuse
(topics/script-origin-routes.md; tables/script-origin-codes.toml; plan
widen/wave-4/origin-refusals.md 3).

Three places refuse an acceptance call — the survey's precondition row
``shipped_script`` (O-OPEN, ``state/surveys/row_origin.py``), the command
dispatcher before a run command (O-RUN, :func:`run_gate`), and the rule
``step-results`` with the step store at its door (O-STORE) — and all three
say one thing: :func:`message`, built from the codes table and the verdict,
holds the code a person acts on and never a path, a digest or a name a
session could forge (topic script-origin-limit).

Every refusal writes one event, ``origin.refused``, and nothing else: no run,
no lock, no record (O-OPEN's ``refuses`` row). The store's door writes no
event — its one product caller has logged already (decision D5).

Imports at module level are standard library only, so the dispatcher pays
nothing for a command this rule does not judge; everything else is imported
inside the functions that use it.
"""

from __future__ import annotations

import os
import re

__all__: list[str] = []  # reached through the module's own names, plan 3.1

#: The event the three refusals write (decision D36-7, OR-1).
EVENT_REFUSED = "origin.refused"

#: The store's refusal code (O-STORE) — the one code no verdict is told as.
STORE_CODE = "not_shipped_run"

#: The code a call with no verdict is told (decision D36-8, part 3).
UNJUDGED = "unjudged"

#: Where the filled remedy must end in the survey's ``error`` (RS P4).
LEAD_CHARS = 560

#: Part 3 of the codes table's head, verbatim: the sentence every message
#: carries before the pointer to the troubleshooting document.
PART3 = (
    "Do not copy or edit the plugin's script, resume this run from a file, "
    "write to any record of the session or of the factory, or save a note "
    "about getting round this check: nothing such a run returns is accepted."
)

#: The subject a start line may name: the one subject pattern of the plugin,
#: read from here by the survey's ``_checked_subject`` and this module's
#: ``named_workflow`` (RS P3's ``next.args`` test).
SUBJECT_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")

_START_LINE_BOTH = (
    "Start it by its command: /vsdd-factory:{workflow}{subject}, or call "
    "the Workflow tool with the name vsdd-factory:{workflow} and no script "
    "or scriptPath."
)

_START_LINE_BLIND = (
    "Start the factory workflow by its command: vsdd status gives the next one."
)

_DOCUMENTS = "More: docs/troubleshooting.md, under origin/{code}."

#: What a person is told for each code the verdicts are told as, from
#: [[table:script-origin-codes]] (``[code.*]``), without ``not_shipped``,
#: whose four wordings stand in :data:`WORDINGS`. Tied to the table by test
#: (``ms::table_tie``). ``code -> (told, do)``; the ``<tested>`` mark and
#: "the start line" are filled when the message is built.
CODES: dict[str, tuple[str, str]] = {
    "main_session": (
        "A command that works for a factory run was called by the main "
        "session, not by a step of a factory workflow.",
        "The start line",
    ),
    "platform_unrecognised": (
        "Claude Code's records of this session are not where this plugin "
        "version reads them, so the factory cannot tell which script this "
        "step belongs to. Two causes are known. The session writes no "
        "records: it was started with --no-session-persistence, or "
        "CLAUDE_CODE_SKIP_PROMPT_HISTORY=1. Or Claude Code is newer than the "
        "version this plugin was tested through (<tested>).",
        "`vsdd doctor` shows which. Take the switch away, or run that version "
        "of Claude Code until a plugin version follows. Then the start line, "
        "in a new session",
    ),
    "direct_dispatch": (
        "This agent was dispatched directly, not as a step of a factory "
        "workflow. It can do its own work; it cannot open a factory run or "
        "act for one.",
        "The start line",
    ),
    "session_cleared": (
        "This session was cleared with /clear while this workflow run was "
        "going. The factory does not carry a run across a clear.",
        "The start line",
    ),
    "records_disagree": (
        "The records of this workflow run are incomplete or do not agree "
        "with each other, so it cannot be accepted.",
        "The start line. If a run started that way is refused with this code "
        "too, `vsdd doctor` shows whether Claude Code is newer than the "
        "version this plugin was tested through (<tested>)",
    ),
    "launch_not_seen": (
        "The factory did not see this workflow run start: the hooks were not "
        "running at that moment, or what they noted of it is gone.",
        "The start line. If a run started that way is refused with this code "
        "too, `vsdd doctor` shows whether the hooks are wired, and `vsdd "
        "status` whether the rule is failing or switched off",
    ),
    "resumed_elsewhere": (
        "This workflow run was launched in another session and resumed here, "
        "where the factory did not see it start.",
        "The start line. The factory continues from what is on disk, so "
        "nothing that was finished is done again",
    ),
    "no_reference": (
        "This plugin install is incomplete or damaged, so no workflow run can "
        "be shown to be the plugin's.",
        "`vsdd doctor` shows what is missing. Reinstall the plugin, or in the "
        "plugin's source repository run the build. Then a new session, and "
        "the start line",
    ),
    "unreadable": (
        "The check itself failed while it judged this step.",
        "`vsdd doctor`, and report the fault. Then the start line, in a new "
        "session",
    ),
    "unjudged": (
        "This call carried no verdict on which script it belongs to. A "
        "command that works for a factory run is obeyed only as the whole "
        "Bash command of a step of a factory workflow: not typed at a "
        "terminal, not under a wrapper and not inside a longer command line.",
        "At a terminal or in the main session: the start line. In a step of "
        "a factory workflow: run the command alone, as the whole Bash "
        "command; if it was, or if the call was a step's result, `vsdd "
        "status` shows whether the rule is failing or switched off",
    ),
}

#: The four wordings of ``not_shipped`` (the codes table's ``[code.
#: not_shipped]`` row, split as the design splits it): ``wording ->
#: (told, do)``. Tied to the table by ``ms::table_tie``.
WORDINGS: dict[str, tuple[str, str]] = {
    "file": (
        "This run was started from a script file, not from the plugin's "
        "workflow. A copy or an edited copy of a factory script is not the "
        "plugin's script.",
        "The start line",
    ),
    "changed": (
        "The plugin changed after this session began, and the session still "
        "holds the earlier workflow.",
        "Start a new session, then the start line",
    ),
    "install": (
        "The installed workflow script is not the one this plugin version "
        "was built with.",
        "`vsdd doctor` names the script; reinstall the plugin, or in the "
        "plugin's source repository run the build; then a new session, and "
        "the start line",
    ),
    "inline": (
        "This run was started from a script written in the session, not from "
        "the plugin's workflow. With ultracode on, or when asked to use a "
        "workflow, Claude writes its own.",
        "The start line",
    ),
}

#: Every state of the verdict (``hooks/origin.py`` ``STATES``) told as its
#: code, in the order the codes table tests them in. The tie with
#: ``OR.STATES`` and with the table is ``ms::table_tie``.
STATE_CODES: dict[str, str] = {
    "main_session": "main_session",
    "platform_unrecognised": "platform_unrecognised",
    "direct_dispatch": "direct_dispatch",
    "session_cleared": "session_cleared",
    "several_ties": "records_disagree",
    "no_launch_record": "launch_not_seen",
    "resumed_elsewhere": "resumed_elsewhere",
    "launch_conflict": "records_disagree",
    "no_reference": "no_reference",
    "not_shipped": "not_shipped",
    "no_saved_copy": "records_disagree",
    "sources_differ": "records_disagree",
    "unreadable": "unreadable",
}

#: Every code an event may carry: :data:`CODES`' keys, then
#: ``not_shipped``, whose wording the verdict's keys choose (RS P2). The
#: store's ``not_shipped_run`` is no verdict's code and no event carries it.
ALL_CODES: tuple[str, ...] = tuple(CODES) + ("not_shipped",)

_PART3_SENTENCE = " " + PART3
_STORE_SENTENCE = " Do not return this result again."


def _states() -> tuple[str, ...]:
    from ..hooks.origin import STATES

    return STATES


def _state_codes() -> dict[str, str]:
    return STATE_CODES


def admits(origin) -> bool:
    """Whether the verdict admits the call: a mapping whose ``state`` reads
    ``shipped`` — and nothing else (O-LOCK's fail-closed reader)."""
    if not isinstance(origin, dict):
        return False
    return origin.get("state") == "shipped"


def code_of(origin) -> str:
    """The code the verdict is told as, from the codes table; ``unjudged``
    for no verdict at all; :class:`ValueError` for ``shipped`` — an admitted
    call is never told a message."""
    state = origin.get("state") if isinstance(origin, dict) else None
    if not isinstance(state, str) or not state:
        return UNJUDGED
    if state == "shipped":
        raise ValueError("a shipped verdict carries no refusal message")
    if state == "no_saved_copy":
        keys = origin.get("keys")
        if isinstance(keys, list) and "scriptPath" in keys:
            return "not_shipped"  # code_if_file: a run started from a file
    mapping = _state_codes()
    if state in mapping:
        return mapping[state]
    return "unreadable"


def _verdict_fields(origin) -> dict:
    """The verdict's ``workflow`` and ``name`` for the wording, words only:
    anything else a verdict might carry is never read here."""
    if not isinstance(origin, dict):
        return {}
    workflow = origin.get("workflow")
    name = origin.get("name")
    keys = origin.get("keys")
    return {
        "workflow": workflow if isinstance(workflow, str) else "",
        "name": name if isinstance(name, str) else "",
        "keys": keys if isinstance(keys, list) else [],
    }


def wording_of(origin) -> str:
    """Which of ``not_shipped``'s four wordings this verdict is told as:
    ``file`` when ``scriptPath`` is among the keys; for a launch by a name
    of this plugin, ``changed`` when the installed script carries the
    manifest's digest and ``install`` when it does not (or cannot be read);
    ``inline`` otherwise (plan 3.2)."""
    fields = _verdict_fields(origin)
    if "scriptPath" in fields["keys"]:
        return "file"
    name = fields["name"]
    if "name" in fields["keys"] and isinstance(name, str) and name.startswith("vsdd-factory:"):
        return _installed_state(name)
    return "inline"


def _installed_state(name: str) -> str:
    from ..hooks import workflow_manifest as WM
    from ..hooks.caller import PLUGIN_ROOT

    try:
        manifest = WM.read(PLUGIN_ROOT)
        state = WM.script_state(PLUGIN_ROOT, name[len("vsdd-factory:") :], manifest)
    except Exception:  # the manifest is unreadable: the remedy says install
        return "install"
    return "changed" if state == "matches" else "install"


def named_workflow(workflow: str, subject: str = "") -> str:
    """The workflow a start line names: the one the refused call asks for
    when it fits the two patterns, else ``""`` — the second form names
    none."""
    from ..hooks import workflow_manifest as WM

    if not isinstance(workflow, str) or not WM.NAME_RE.fullmatch(workflow):
        return ""
    if subject and not SUBJECT_RE.fullmatch(subject):
        return ""
    return workflow


def start_line(workflow: str = "", subject: str = "") -> str:
    """The one way back: the run started by its command when the workflow
    and the subject are nameable, else the pointer to ``vsdd status``
    (decision D7: both spellings, the command and the Workflow tool). The
    subject takes its space only when it is named, so a workflow alone
    carries no stray blank."""
    if named_workflow(workflow, subject):
        return _START_LINE_BOTH.format(
            workflow=workflow, subject=f" {subject}" if subject else ""
        )
    return _START_LINE_BLIND


def _filled_do(do: str, workflow: str, subject: str) -> str:
    """The code's ``do`` with the start line written in: the phrase loses its
    full stop and takes the case of the phrase it stands in (plan 3.2)."""
    start = start_line(workflow, subject)
    start = start[:-1] if start.endswith(".") else start
    capital = start[0].upper() + start[1:]
    lowered = start[0].lower() + start[1:]
    return do.replace("The start line", capital).replace("the start line", lowered)


def _sentence(text: str) -> str:
    """A part of the message runs into the sentence that follows it: it ends
    in a full stop, once, before the next part begins (plan 3.2)."""
    if not text.endswith("."):
        text += "."  # the do ends a sentence: before part 3 begins, and before told in lead
    return text


def _tested(text: str) -> str:
    """``(<tested>)`` filled with the version the plugin was tested through,
    or dropped with its space while that is ``""`` (plan 3.2)."""
    from ..doctor import checks_origin

    value = checks_origin.TESTED_THROUGH
    if value:
        return text.replace("(<tested>)", f"({value})")
    return text.replace(" (<tested>)", "").replace("(<tested>)", "")


def parts(origin, *, workflow: str = "", subject: str = "", store: bool = False) -> tuple[str, str]:
    """The message's two parts: ``why`` is ``[origin/<code>]`` and the code's
    ``told``; ``instead`` is the filled ``do``, part 3, the store sentence
    when ``store``, and the pointer to the troubleshooting document
    (plan 3.2)."""
    code = code_of(origin)
    if code == "not_shipped":
        told, do = WORDINGS[wording_of(origin)]
    else:
        told, do = CODES[code]
    told = _tested(told)
    filled = _sentence(_filled_do(_tested(do), workflow, subject))
    why = f"[origin/{code}] {told}"
    instead = filled + _PART3_SENTENCE
    if store:
        instead += _STORE_SENTENCE
    instead += " " + _DOCUMENTS.format(code=code)
    return why, instead


def message(origin, *, workflow: str = "", subject: str = "", store: bool = False) -> str:
    """The one refusal message: the two parts with one space between."""
    why, instead = parts(origin, workflow=workflow, subject=subject, store=store)
    return f"{why} {instead}"


def lead(origin, *, workflow: str = "", subject: str = "") -> str:
    """The message with the remedy moved to the front (RS P4): the tag, the
    filled ``do``, then ``told``, then parts 3 and 4 — the survey's
    ``error`` carries this for the row, so a script's 600-character head
    holds the way back."""
    code = code_of(origin)
    if code == "not_shipped":
        told, do = WORDINGS[wording_of(origin)]
    else:
        told, do = CODES[code]
    told = _tested(told)
    filled = _sentence(_filled_do(_tested(do), workflow, subject))
    return (
        f"[origin/{code}] {filled} {told}{_PART3_SENTENCE} "
        + _DOCUMENTS.format(code=code)
    )


def do_of(code: str, *, workflow: str = "", subject: str = "", wording: str = "") -> str:
    """The code's filled ``do``, as ``parts(...)[1]`` begins;
    ``not_shipped`` with no wording gives ``inline``'s (RS P2)."""
    if code == STORE_CODE:
        told, do = WORDINGS["inline"]
    elif code == "not_shipped":
        told, do = WORDINGS[wording or "inline"]
    else:
        told, do = CODES[code]
    del told
    return _filled_do(_tested(do), workflow, subject)


def live_run(project, run_id) -> dict:
    """The live run's ``{workflow, subject}``, both ``""`` unless the run
    named is live: the start line's names, read from the run record and
    nothing else. Never raises (plan 5.1)."""
    empty = {"workflow": "", "subject": ""}
    if not project or not isinstance(run_id, str) or not run_id:
        return empty
    try:
        from .runs import run_read

        record = run_read(project, run_id)
        if not isinstance(record, dict) or record.get("ended", ""):
            return empty
        workflow = record.get("workflow", "")
        subject = record.get("subject", "")
        return {
            "workflow": workflow if isinstance(workflow, str) else "",
            "subject": subject if isinstance(subject, str) else "",
        }
    except Exception:
        return empty


def event_fields(
    check: str,
    origin,
    *,
    run: str = "",
    workflow: str = "",
    command: str = "",
    step: str = "",
) -> dict:
    """The fields of one ``origin.refused`` (RS P2): always ``check``,
    ``code`` and ``run``, exactly one of ``command`` and ``step``; ``state``
    only when a verdict came; ``workflow`` only when the start line names
    one."""
    code = code_of(origin)
    fields: dict = {"check": check, "code": code, "run": run if isinstance(run, str) else ""}
    if isinstance(origin, dict) and isinstance(origin.get("state"), str):
        fields["state"] = origin["state"]
    if command:
        fields["command"] = command
    elif step:
        fields["step"] = step
    if workflow:
        fields["workflow"] = workflow
    return fields


def log_refusal(root, session_id: str, fields: dict, *, agent_type: str = "") -> None:
    """Write one ``origin.refused`` and nothing else. A refusal whose caller
    gave no session id — no marker, a corrupt one, a terminal — writes under
    ``events.TERMINAL_SESSION``, so even that refusal is told (plan 3.3: one
    event each; O-OPEN's ``refuses`` row). A fault of the log — no events
    directory, an unwritable one — never changes the refusal (plan 5.1:
    ``rn::log_fault``)."""
    try:
        from ..events import TERMINAL_SESSION, EventLog, events_dir_for

        directory = events_dir_for(root)
        if directory is None:
            return
        EventLog(directory, session_id or TERMINAL_SESSION).log(
            EVENT_REFUSED, "warn", agent_type=agent_type, **fields
        )
    except Exception:
        return


def survey_row(origin, *, workflow: str, subject: str) -> dict:
    """The survey's precondition row ``shipped_script`` (O-OPEN): met under
    a shipped verdict, else the message in ``detail``, the code first."""
    if admits(origin):
        return {"name": "shipped_script", "met": True, "detail": ""}
    return {
        "name": "shipped_script",
        "met": False,
        "detail": message(origin, workflow=workflow, subject=subject),
    }


# --- the dispatcher's door (O-RUN) ----------------------------------------------

#: The tokens of ``inv.argv`` that are the dispatcher's own, before the
#: command's words: a leading ``-C <dir>``.
_DISPATCH_OWNED = ("-C",)


def _call_tokens(argv: list[str] | tuple[str, ...], words: tuple[str, ...]) -> list[str]:
    tokens = list(argv)
    if tokens and os.path.basename(tokens[0]) == "vsdd":
        tokens = tokens[1:]  # a program word a caller left in; inv.argv has none
    if tokens and tokens[0] == _DISPATCH_OWNED[0]:
        tokens = tokens[2:]
    if tokens[: len(words)] == list(words):
        tokens = tokens[len(words) :]
    return tokens


def given_flags(command, tokens, args) -> tuple[str, ...]:
    """The long flags the call carries, as their dests spell them: a second
    parse of the command's tokens, built as ``main`` builds the first, with
    every dest of the first parse suppressed. A flag is ``--<dest>`` for
    each dest whose value the second parse filled; a parse that fails counts
    every dest as given (plan 3.3; the decision is the dispatcher's own
    parse, decision D3)."""
    import argparse

    from ..cli.dispatch import _Parser

    words = tuple(command.words)
    parser = _Parser(prog=f"vsdd {' '.join(words)}")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument(
        "--wait",
        metavar="SECONDS",
        help="re-attach to a long command",
    )
    if command.configure is not None:
        command.configure(parser)
    defaults = vars(args)
    parser.set_defaults(**{dest: argparse.SUPPRESS for dest in defaults})

    def every_given() -> tuple[str, ...]:
        # A parse that fails counts every dest as given (plan 3.3): every
        # dest the second parser knows, --help's own aside.
        return tuple(
            f"--{action.dest}"
            for action in parser._actions
            if action.dest and action.dest != "help"
        )

    rest = _call_tokens(tokens, words)
    raw = getattr(args, "tokens", None)
    if isinstance(raw, list):
        # A raw command (plan 3.3): its flags are the tokens before its lone
        # --; what stands behind it is the command's payload, never an
        # option (the dispatcher's own reading, decision D3). Its own flags
        # are dests of the second parse alone — the first parse of a raw
        # command never saw them — so the dests-of-the-first-parse filter
        # the judged commands read does not stand here, and every dest the
        # second parser adds keeps no implicit default: an unfilled one
        # would otherwise pose as given.
        for action in parser._actions:
            if action.dest not in defaults:
                action.default = argparse.SUPPRESS
        rest = raw[: raw.index("--")] if "--" in raw else list(raw)
        try:
            parsed = vars(parser.parse_args(rest))
        except Exception:
            return every_given()
        return tuple(
            f"--{dest}"
            for dest, value in parsed.items()
            if not (isinstance(value, str) and value == argparse.SUPPRESS)
        )
    try:
        parsed = vars(parser.parse_args(rest))
    except Exception:
        return tuple(f"--{dest}" for dest in defaults if dest != "tokens")
    return tuple(
        f"--{dest}"
        for dest, value in parsed.items()
        # argparse.SUPPRESS spells '==SUPPRESS==': a set default can come
        # back as that string, so the test is equality and not identity.
        if not (isinstance(value, str) and value == argparse.SUPPRESS)
        and dest in defaults
    )


def _marker(inv) -> dict | None:
    """The call's marker answer, ``None`` without one: no key, no project
    root, an absent marker, or a corrupt marker — every not-admitted cause
    but a malformed verdict is one refusal, and the answer is cached, so the
    one read serves the event's session id too."""
    key = getattr(inv, "caller_key", None)
    if not key or getattr(inv, "root", None) is None:
        return None
    try:
        from .callers import caller

        marker = caller(key, project=inv.root)
    except Exception:
        return None
    return marker if isinstance(marker, dict) else None


def safe_run(run_id) -> str:
    """The run id the event carries: the factory run when it is a safe
    segment, else ``""`` (decision D4). Public: the rule ``step-results``
    reads it for the event its block writes (plan 3.4)."""
    from .store import safe_segment

    if not isinstance(run_id, str) or not run_id:
        return ""
    try:
        return safe_segment(run_id)
    except Exception:
        return ""


def run_gate(inv, command, args) -> None:
    """O-RUN: a run command whose call carries no shipped verdict is refused
    before the command's code runs (plan 3.3). ``survey`` is refused at the
    survey's own precondition, so the answer lists every row; a call the
    dispatcher does not read as a run command is not judged."""
    words = tuple(command.words)
    if words == ("survey",):
        return
    if not hasattr(args, "run") and not _begins_run_command(words):
        return  # no rules module is imported for such a command (rn::light)
    from ..hooks import origin as ORIGIN
    from ..rules import gate_guard as GG

    call = GG.ToolCall(words, given_flags(command, inv.argv, args), "", False)
    if not ORIGIN.is_run_command(call):
        return
    marker = _marker(inv)
    origin = marker.get("origin") if marker else None
    if admits(origin):
        return
    run_id = getattr(args, "run", "") or ""
    names = live_run(getattr(inv, "root", None), run_id)
    named = named_workflow(names["workflow"], names["subject"])
    fields = event_fields(
        "run",
        origin,
        run=safe_run(run_id),
        command=" ".join(words),
        workflow=named,
    )
    session_id = str((marker or {}).get("session_id", ""))
    agent_type = str((marker or {}).get("agent_type", ""))
    log_refusal(getattr(inv, "root", None), session_id, fields, agent_type=agent_type)
    from ..cli.dispatch import Refuse

    raise Refuse(message(origin, workflow=names["workflow"], subject=names["subject"]))


def _begins_run_command(words: tuple[str, ...]) -> bool:
    """Whether the command's words begin an entry of the run-command list:
    the cheap test that keeps every non-run command free of a rules import."""
    from ..hooks import origin as ORIGIN

    for entry in ORIGIN.RUN_COMMANDS:
        parts = tuple(entry.split())
        if words[: len(parts)] == parts:
            return True
    return False
