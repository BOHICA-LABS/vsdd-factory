"""The verdict of the rule ``script-origin`` (decision D36, O-VERDICT in
tables/script-origin-checks.toml).

Pure functions over the payload and the project root, one loop over
:data:`CHECKS`. The module reads no configuration, no environment variable, no
file of the plugin's ``workflows/`` directory and, on the judging path, not the
manifest; :func:`judge` never raises — a fault while judging is the state
``unreadable``, the other keys empty. Names are compared with what
``os.listdir`` returns, never by ``exists`` (fact F2 of the unit plan), so a
case difference on a case-insensitive volume cannot invent a tie.

The launch line (:func:`launch_line`) is the recorder's half: one line of
[[record:workflow-launch]] from a ``PostToolUse`` payload, carrying the
manifest's answer of the moment — the one judgement that the plugin shipped
the text. A launch by name alone carries no text; its caller reads the run's
saved copy the response names (:func:`saved_copy_text`) and hands it in.
:func:`judge` names no manifest at all: the verdict takes the run's
first entry and looks nothing up again.

Standard library only; heavy neighbours (the rule's reader, the policy tables,
the launch record) are imported inside the functions that use them.
"""

from __future__ import annotations

import os
import stat
import time

__all__ = [
    "CHECKS",
    "COPY_TEXT_MAX",
    "RUN_COMMANDS",
    "SHIPPED",
    "STATES",
    "WAIT_SECONDS",
    "WAIT_STEP",
    "is_acceptance_call",
    "is_run_command",
    "judge",
    "launch_line",
    "late_line",
    "read_capped",
    "saved_copies_of",
    "saved_copy_text",
    "step_identity",
    "verdict",
]

#: The state every reader refuses but one: only ``shipped`` admits.
SHIPPED = "shipped"

#: The states of the verdict, in the order [[table:script-origin-codes]]
#: defines them. The marker schema's ``enum`` lists these and ``shipped``; a
#: test ties the two lists.
STATES = (
    "main_session",
    "platform_unrecognised",
    "direct_dispatch",
    "session_cleared",
    "several_ties",
    "no_launch_record",
    "resumed_elsewhere",
    "launch_conflict",
    "no_reference",
    "not_shipped",
    "no_saved_copy",
    "sources_differ",
    "unreadable",
)

#: The run commands that take no ``--run`` (O-RUN in
#: tables/script-origin-checks.toml; this tuple is the list's one home in the
#: tool's code). ``survey`` refuses as a precondition of its own; the rest at
#: the dispatcher. Matched, as ``[callers]`` is, on the longest subcommand, by
#: the function ``gate-guard`` decides a subcommand with (decision D8). A
#: ``pipeline`` or ``measure`` command without ``--run`` is named here or in
#: the run-commands lint's ``ACCEPTS_NOTHING`` (finding D36-21).
RUN_COMMANDS = (
    "survey",
    "gate spec",
    "gate plan",
    "idea register",
    "discover collect",
    "repos split",
)

#: The wait before a "no entry" answer: the recorder is another process, and
#: its line may not be there yet (O-VERDICT; decision D9: the wait precedes
#: every "no entry" answer, on a monotonic clock).
WAIT_SECONDS = 1.0
WAIT_STEP = 0.05

_NAME_MAX = 200
_KEYS_MAX = 32
_KEY_MAX = 64

#: The largest saved copy the recorder reads: the platform's own limit on a
#: script's text is 524,288 characters. Measured on the copy's bytes the bound
#: bites at least as early (UTF-8 spends at least one byte a character), so a
#: copy no payload could have carried as its ``script`` is never read, and
#: its launch keeps the unread line of reason ``script``.
COPY_TEXT_MAX = 524_288

#: The begun line of a cleared session (decision D5).
_BEGAN = "began"
_UNREAD = "unread"


def _text(value) -> str:
    return value if isinstance(value, str) else ""


def verdict(state: str, run: str = "", first=None) -> dict:
    """The verdict object ``{state, run, workflow, digest, keys, name}``. The
    four run fields come from the run's first entry, empty until it is read."""
    first = first if isinstance(first, dict) else {}
    keys = first.get("keys")
    return {
        "state": state,
        "run": run if isinstance(run, str) else "",
        "workflow": _text(first.get("workflow")),
        "digest": _text(first.get("digest")),
        "keys": [key for key in keys if isinstance(key, str)] if isinstance(keys, list) else [],
        "name": _text(first.get("name")),
    }


def step_identity(tool_input) -> dict | None:
    """The call's step identity: its ``step`` object with a non-empty string
    ``run``, else ``None``. ``step_results.check`` returns before reading the
    project exactly when this is ``None`` (the seam of O-STORE); a test ties
    the two."""
    step = tool_input.get("step") if isinstance(tool_input, dict) else None
    if not isinstance(step, dict):
        return None
    run = step.get("run")
    if not isinstance(run, str) or not run:
        return None
    return step


def is_run_command(call) -> bool:
    """Whether a plain ``vsdd`` call (a :class:`gate_guard.ToolCall`) asks for
    a run command (decision D4): it carries ``--run``, or the group that holds
    its longest matching entry is :data:`RUN_COMMANDS` — no matching entry of a
    ``[callers]`` group is longer, so ``gate spec --only prd`` is the
    spec-check group's and no run command. In doubt, no: a fault of the policy
    tables is answered ``False`` — the longer entry that would spare the call
    cannot be ruled out."""
    from ..rules import gate_guard as GG

    if GG.carries(call, "--run"):
        return True
    entry = GG.longest_entry(call, RUN_COMMANDS)
    if entry is None:
        return False
    own = _tokens(entry)
    try:
        matched = _matching_callers(call)
    except Exception:
        return False  # the tables cannot be read: in doubt it does not judge
    for longer in matched:
        if _tokens(longer) > own:
            return False
    return True


def _tokens(entry: str) -> int:
    return len(entry.split())


def _matching_callers(call) -> list[str]:
    """Every entry of every ``[callers]`` group the call matches, as text. A
    fault of the policy tables raises: the caller decides the doubt."""
    from ..rules import gate_guard as GG

    from .policy import tables

    walls = tables().walls
    if not isinstance(walls, dict):
        raise ValueError("the [callers] table is not a mapping")
    callers = walls.get("callers")
    if not isinstance(callers, dict):
        raise ValueError("no [callers] table")
    matched: list[str] = []
    for entries in callers.values():
        if not isinstance(entries, list):
            continue
        longer = GG.longest_entry(call, [text for text in entries if isinstance(text, str)])
        if longer is not None:
            matched.append(longer)
    return matched


def is_acceptance_call(ctx) -> bool:
    """Whether the hook should judge this call (O-VERDICT): a plain ``vsdd``
    call of ``survey`` or a run command, or a ``StructuredOutput`` call
    carrying a step identity. Every other call, a read command included, is
    not judged: nothing is read and nothing is waited for. In doubt it does
    not judge."""
    if ctx.tool == "StructuredOutput":
        return step_identity(ctx.tool_input) is not None
    if ctx.tool != "Bash":
        return False
    command = ctx.command
    if command is None:
        return False
    from .caller import is_vsdd_call

    if not is_vsdd_call(command):
        return False
    from ..rules.gate_guard import tool_call

    call = tool_call(command.segments[0])
    if call is None:
        return False
    return is_run_command(call)


# --- the recorder's line ----------------------------------------------------


def _clean(text: str) -> str:
    """The text without lone surrogates: they are replaced, because a string
    that carries one has no strict UTF-8 encoding and a line that carries it
    is a line the writer refuses (finding WR-origin-verdict-11). The clean
    text is the identity on every string a strict encoding takes."""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return text.encode("utf-8", "replace").decode("utf-8", "replace")
    return text


def _saved_copy_path(payload) -> str:
    """The saved copy's path a launch by name alone may be read from, taken
    from the payload and never guessed: the response's ``scriptPath``, only
    when the payload itself carries no ``script``, the response names a
    ``runId``, and the path is a string that ends ``-<runId>.js`` and
    resolves inside the session's own ``workflows/scripts/`` folder — the
    session folder is ``transcript_path`` without ``.jsonl``, as the judge's
    reader takes it, and the comparison is of resolved paths, so ``..`` or a
    link never reaches outside the folder. ``""`` when nothing usable is
    named: no file is searched for and no name of the workflow is trusted."""
    tool_input = payload.get("tool_input")
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    script = tool_input.get("script")
    if isinstance(script, str) and script != "":
        return ""  # the payload carries its text; nothing is read beside it
    response = payload.get("tool_response")
    response = response if isinstance(response, dict) else {}
    run = response.get("runId")
    if not isinstance(run, str) or run == "":
        return ""
    path = response.get("scriptPath")
    if not isinstance(path, str) or path == "":
        return ""
    transcript = payload.get("transcript_path")
    if not isinstance(transcript, str) or not transcript.endswith(".jsonl"):
        return ""
    scripts = os.path.realpath(
        os.path.join(transcript[: -len(".jsonl")], "workflows", "scripts")
    )
    if os.path.dirname(os.path.realpath(path)) != scripts:
        return ""
    name = os.path.basename(path)
    suffix = f"-{run}.js"
    if not name.endswith(suffix) or len(name) <= len(suffix):
        return ""
    return path


def saved_copy_text(payload) -> str:
    """The text of the run's saved copy the payload names for a launch by
    name alone, ``""`` whenever nothing usable is named: a copy that is
    missing, no regular file, unreadable or over :data:`COPY_TEXT_MAX` reads
    as nothing. Nothing raises — the recorder is in notify mode and a launch
    is never stopped — and the read is the caller's, whose text is handed to
    :func:`launch_line` as ``saved_script``."""
    return read_capped(_saved_copy_path(payload))


def saved_copies_of(folder: str, run: str) -> list[str]:
    """The names under the session folder's ``workflows/scripts/`` that end
    ``-<run>.js``, in listing order — one listing, read by the judge's rows
    and by every reader of the run's saved copy beside them."""
    suffix = f"-{run}.js"
    try:
        names = os.listdir(os.path.join(folder, "workflows", "scripts"))
    except OSError:
        return []
    return [name for name in names if name.endswith(suffix) and len(name) > len(suffix)]


def read_capped(path: str) -> str:
    """The text of the file at ``path``, read as the recorder reads a saved
    copy: a regular file under :data:`COPY_TEXT_MAX`, decoded UTF-8 — ``""``
    whenever nothing usable is there: the file missing, not regular,
    unreadable, grown past the cap between the stat and the read, or no
    UTF-8. Nothing raises."""
    try:
        status = os.stat(path)
        if not stat.S_ISREG(status.st_mode) or status.st_size > COPY_TEXT_MAX:
            return ""
        with open(path, "rb") as handle:
            data = handle.read(COPY_TEXT_MAX + 1)
    except OSError:
        return ""
    if len(data) > COPY_TEXT_MAX:  # the copy grew between the stat and the read
        return ""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return ""


def launch_line(payload, manifest, *, ts, saved_script="") -> tuple[dict, str]:
    """The record line for one ``PostToolUse`` payload, and its kind: ``""``
    for a launch line, else what the writer could not take — ``run``,
    ``script``, ``both`` or ``line``. Pure: the manifest's reader is not
    called, only its :meth:`name_of`; ``manifest`` ``None`` reads as an
    unreadable manifest. ``saved_script`` is the text of the run's saved copy
    the caller read when the payload itself carries no ``script`` (a launch
    by name alone); the entry is then written exactly as for a script in the
    payload, and an empty ``saved_script`` is the payload's recorder of old.
    Whatever the payload held, the line returned is one
    :func:`launches.append` accepts: the names are cleaned of lone
    surrogates, the line is cut under the writer's cap, and a line the cap
    cannot hold is the unread line of reason ``line``."""
    tool_input = payload.get("tool_input")
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    response = payload.get("tool_response")
    response = response if isinstance(response, dict) else {}
    run = response.get("runId")
    run_ok = isinstance(run, str) and run != ""
    script = tool_input.get("script")
    script_ok = isinstance(script, str) and script != ""
    if not script_ok:
        script = saved_script
        script_ok = isinstance(script, str) and script != ""
    line = {
        "v": 1,
        "ts": ts,
        "session_id": (
            _clean(payload["session_id"])
            if isinstance(payload.get("session_id"), str)
            else ""
        ),
    }
    if not run_ok or not script_ok:
        if not run_ok and not script_ok:
            reason = "both"
        elif not run_ok:
            reason = "run"
        else:
            reason = "script"
        line[_UNREAD] = reason
        return line, reason
    from . import workflow_manifest as WM

    digest, size = WM.text_digest(script)
    if manifest is None:
        held, name = "unreadable", ""
    else:
        held, name = "read", manifest.name_of(digest)
    keys = sorted(key for key in tool_input if key != "script" and isinstance(key, str) and key)
    name_key = tool_input.get("name")
    line.update({
        "run": run,
        "digest": digest,
        "bytes": size,
        "manifest": held,
        "workflow": name,
        "keys": [_clean(key)[:_KEY_MAX] for key in keys[:_KEYS_MAX]],
        "name": _clean(name_key)[:_NAME_MAX] if isinstance(name_key, str) else "",
        "resume": tool_input.get("resumeFromRunId") == run,
    })
    try:
        fitted = _fit_line(line)
    except UnicodeEncodeError:
        # A field the cleaning does not reach (the run id) that no bytes
        # under the cap hold: the launch line is lost, the record still says
        # the launch could not be read.
        fitted = None
    if fitted is None:
        return {"v": 1, "ts": ts, "session_id": line["session_id"], _UNREAD: "line"}, "line"
    return fitted, ""


def _fit_line(line: dict) -> dict | None:
    """The line under the writer's cap, cut by bytes: the keys go first, then
    the name shrinks, until one write holds the line — ``None`` when nothing
    under the cap holds it and the writer would refuse it whole. The
    character caps alone bound no serialization — 200 non-ASCII characters
    are 600 bytes and more, and a refused line is a launch the record never
    sees (decision D6)."""
    from .launches import LINE_CAP, serialize

    def size(value: dict) -> int:
        return len(serialize(value))

    while size(line) >= LINE_CAP:
        if line["keys"]:
            line["keys"] = line["keys"][:-1]
            continue
        half = len(line["name"].encode("utf-8")) // 2
        if not half:
            return None  # hopeless: the writer refuses, and the line is the unread one
        line["name"] = line["name"].encode("utf-8")[:half].decode("utf-8", "ignore")
    return line


# --- the late line (ORCH-163) ---------------------------------------------------


def late_line(payload, root, *, ts) -> dict | None:
    """The launch line the recorder writes late (ORCH-163), or ``None``. A
    lost ``PostToolUse`` capture used to leave the run's record without a
    line, and every acceptance call of the run's steps was refused. At the
    first acceptance call of a run for which the record holds no line, the
    rule calls this with the payload and writes what comes back: the line
    read from the one saved copy of the run's script the session keeps, its
    digest judged against the manifest as a launch by name's is, marked
    ``late``. ``None`` when nothing is owed: a line is on the record already,
    the call names no run (no tie, or the payload's shape is amiss), or the
    copy is missing or unreadable or names no workflow of the manifest — the
    late line attests a shipped workflow's launch, and a run of any other
    copy stays with the rows' answer for a recordless run. Pure: the caller
    writes the line and never the judge. The record is read with the
    O-VERDICT wait (finding C1-1): the recorder is another process, and a
    line it is writing while the first step calls needs no late line beside
    it — answering "no line" without the wait preceded the recorder and
    made every later call of the run a launch conflict."""
    world = _World(payload, root, WAIT_SECONDS, time.sleep)
    try:
        if not world.agent_id or _payload_shape(world):
            return None
        ties = world.ties()
        if len(ties) != 1:
            return None
        world.run = ties[0]
        if world.entry_lines():
            return None  # the record holds the launch
        if _has(world.lines_now(), _UNREAD):
            return None  # an unread line is the rows' answer, not a late launch
        copies = world.saved_copies()
        if len(copies) != 1:
            return None  # the copy is missing: there is no verdict, and no line
        path = world.copy_path(copies[0])
        text = read_capped(path)
        if not text:
            return None
        from . import workflow_manifest as WM
        from .caller import PLUGIN_ROOT

        try:
            manifest = WM.read(PLUGIN_ROOT)
        except Exception:
            return None  # the manifest unreadable: no judgement of the moment is attested
        line, unread = launch_line(
            {
                "session_id": world.session_id,
                "tool_input": {},
                "tool_response": {"runId": world.run},
            },
            manifest,
            ts=ts,
            saved_script=text,
        )
        if unread:
            return None
        if not line["workflow"]:
            # The copy is no script the manifest names: no line is written,
            # and the rows answer the run with what a recordless run is
            # told — the late line attests a shipped workflow's launch, and
            # rewriting a lost record to refuse it as not shipped would
            # erase the difference.
            return None
        line["late"] = True  # [[record:workflow-launch]]: written at an acceptance call
        return line
    except Exception:
        return None


# --- the judge ----------------------------------------------------------------


class _World:
    """The facts of one judgement, computed lazily and cached; every reader
    opens no book but the session folder and the launch record."""

    def __init__(self, payload, root, wait: float, sleep):
        self.payload = payload if isinstance(payload, dict) else {}
        self.root = root
        self.wait = wait
        self.sleep = sleep
        self.agent_id = self.payload.get("agent_id")
        self.session_id = self.payload.get("session_id")
        self.transcript = self.payload.get("transcript_path")
        self.run = ""
        self._ties = None
        self._record = None
        self._polled = False

    @property
    def folder(self) -> str:
        """The session folder: ``transcript_path`` without ``.jsonl``."""
        return self.transcript[: -len(".jsonl")]

    def ties(self) -> list[str]:
        """The run directories under ``subagents/workflows/`` that hold this
        step's transcript, in listing order. A folder that is absent or cannot
        be listed ties nothing."""
        if self._ties is None:
            found = []
            for name in self._listed(os.path.join(self.folder, "subagents", "workflows")):
                run_dir = os.path.join(self.folder, "subagents", "workflows", name)
                names = self._listed(run_dir)
                if f"agent-{self.agent_id}.jsonl" in names:
                    found.append(name)
            self._ties = found
        return self._ties

    def subagents_list_agent(self) -> bool:
        """Whether ``subagents/`` lists the step's transcript: a direct
        dispatch with the Agent tool (item 56)."""
        return f"agent-{self.agent_id}.jsonl" in self._listed(
            os.path.join(self.folder, "subagents")
        )

    def record(self) -> list[dict]:
        """The launch record, read once and only after the wait of O-VERDICT
        when no entry for the run is on it (decision D9). A fault of the
        record is the caller's ``unreadable``: the read helper raises."""
        if self._record is None:
            deadline = time.monotonic() + self.wait
            while True:
                lines = self._read()
                if self._entries(lines) or time.monotonic() >= deadline:
                    self._record = lines
                    break
                self.sleep(WAIT_STEP)
            self._polled = True
        return self._record

    def lines_now(self) -> list[dict]:
        """The launch record read without the wait: the record's own answer
        for the rows that run before any entry can be expected."""
        if self._record is None:
            self._record = self._read()
        return self._record

    def entry_lines(self) -> list[dict]:
        """The record's entries for the run, in file order."""
        return self._entries(self.record())

    def first_entry(self) -> dict:
        entries = self.entry_lines()
        return entries[0] if entries else {}

    def saved_copies(self) -> list[str]:
        """The names under ``workflows/scripts/`` that end ``-<run>.js``."""
        return saved_copies_of(self.folder, self.run)

    def copy_path(self, name: str) -> str:
        return os.path.join(self.folder, "workflows", "scripts", name)

    # -- internals ---------------------------------------------------------

    def _read(self) -> list[dict]:
        from . import launches

        lines = launches.read(self.root, self.session_id)
        # The record's time is that of the session's last judged step from
        # here: the first read refreshes it ([[record:workflow-launch]]).
        launches.refresh(self.root, self.session_id)
        return lines

    def _entries(self, lines: list[dict]) -> list[dict]:
        """The record's launch entries for the run: every line whose ``run``
        is the run's id. An empty run has no entries — the launch line's
        schema forbids an empty ``run``."""
        return [
            line
            for line in lines
            if isinstance(line.get("run"), str) and line.get("run") and line.get("run") == self.run
        ]

    @staticmethod
    def _listed(directory) -> list[str]:
        try:
            return os.listdir(directory)
        except OSError:
            return []

    @property
    def polled(self) -> bool:
        return self._polled


def _has(lines: list[dict], key: str) -> bool:
    return any(key in line for line in lines)


def _payload_shape(world: _World) -> bool:
    """Row 2: a session id or transcript path that is no string; an id no safe
    segment; a path that is not absolute or does not end ``.jsonl``."""
    if not isinstance(world.session_id, str) or not world.session_id:
        return True
    if not isinstance(world.transcript, str) or not world.transcript:
        return True
    from ..state.store import safe_segment

    try:
        safe_segment(world.session_id)
    except Exception:
        return True
    if not os.path.isabs(world.transcript) or not world.transcript.endswith(".jsonl"):
        return True
    return False


def _row_direct_dispatch(world: _World):
    ties = world.ties()
    if len(ties) == 1:
        world.run = ties[0]
        return None
    if len(ties) > 1:
        return None
    if world.subagents_list_agent():
        return {}
    return None


def _row_cleared_no_tie(world: _World):
    if world.ties():
        return None
    if _has(world.lines_now(), _BEGAN):
        return {}
    return None


def _row_unrecognised_no_tie(world: _World):
    if world.ties():
        return None
    return {}


def _row_several_ties(world: _World):
    if len(world.ties()) > 1:
        return {}
    return None


def _row_unread_launch(world: _World):
    if world.entry_lines():
        return None
    if _has(world.record(), _UNREAD):
        return {"run": world.run}
    return None


def _row_cleared_record(world: _World):
    if world.entry_lines():
        return None
    if _has(world.record(), _BEGAN):
        return {"run": world.run}
    return None


def _row_no_launch_record(world: _World):
    if world.entry_lines():
        return None
    return {"run": world.run}


def _row_resumed_elsewhere(world: _World):
    entries = world.entry_lines()
    if not entries:
        return None
    if entries[0].get("resume") is True:
        return {"run": world.run, "first": entries[0]}
    return None


def _row_launch_conflict(world: _World):
    entries = world.entry_lines()
    if not entries:
        return None
    # The recorder's own line and the late line of the same launch are one
    # launch written twice, whichever stands first (C1-1, C2-1): the
    # recorder was later than the O-VERDICT wait — or its line landed inside
    # the few milliseconds between the late read of the record and the late
    # line's append — and its capture of the launch, same digest and not a
    # resume, is that launch seen again, not a second launch of the run.
    late = next((line for line in entries if line.get("late") is True), None)
    followers = entries[1:]
    if late is not None:
        followers = [
            line
            for line in followers
            if not (line.get("resume") is False and line.get("digest") == late.get("digest"))
        ]
    digests = {line.get("digest") for line in entries if isinstance(line.get("digest"), str)}
    if any(line.get("resume") is not True for line in followers) or len(digests) > 1:
        return {"run": world.run, "first": entries[0]}
    return None


def _row_no_reference(world: _World):
    first = world.first_entry()
    if not first:
        return None
    if first.get("manifest") == "unreadable":
        return {"run": world.run, "first": first}
    return None


def _row_not_shipped(world: _World):
    first = world.first_entry()
    if not first:
        return None
    if first.get("workflow") == "":
        return {"run": world.run, "first": first}
    return None


def _row_no_saved_copy(world: _World):
    first = world.first_entry()
    if not first:
        return None
    if len(world.saved_copies()) != 1:
        return {"run": world.run, "first": first}
    return None


def _row_sources_differ(world: _World):
    import hashlib

    first = world.first_entry()
    if not first:
        return None
    copies = world.saved_copies()
    if len(copies) != 1:
        return None  # row 14's answer, reached again only by a swap of rows
    path = world.copy_path(copies[0])
    try:
        status = os.stat(path)
    except OSError as exc:
        raise _Fault() from exc
    if not stat.S_ISREG(status.st_mode):
        raise _Fault()
    # The read precedes the compare (WR-origin-verdict-4): O-VERDICT reads the
    # bytes of the run's saved copy, so a copy that cannot be read is
    # ``unreadable`` wherever its size stands, as the reference of the
    # differential has it — the size answers nothing on its own.
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        raise _Fault() from exc
    if status.st_size != first.get("bytes") or hashlib.sha256(data).hexdigest() != first.get(
        "digest"
    ):
        return {"run": world.run, "first": first}
    return None


class _Fault(Exception):
    """Raised inside a row to reach :func:`judge`'s one broad except."""


# Each row: (state, predicate). The predicate answers the verdict's keyword
# arguments when the row applies — the run and, once read, the first entry —
# else ``None``. The first row that applies is the state; none of them is
# ``shipped``. A fix adds a row (decision D1).
CHECKS = (
    ("main_session", lambda world: {} if not world.agent_id else None),
    (
        "platform_unrecognised",
        lambda world: {} if _payload_shape(world) else None,
    ),
    ("direct_dispatch", _row_direct_dispatch),
    ("session_cleared", _row_cleared_no_tie),
    ("platform_unrecognised", _row_unrecognised_no_tie),
    ("several_ties", _row_several_ties),
    ("platform_unrecognised", _row_unread_launch),
    ("session_cleared", _row_cleared_record),
    ("no_launch_record", _row_no_launch_record),
    ("resumed_elsewhere", _row_resumed_elsewhere),
    ("launch_conflict", _row_launch_conflict),
    ("no_reference", _row_no_reference),
    ("not_shipped", _row_not_shipped),
    ("no_saved_copy", _row_no_saved_copy),
    ("sources_differ", _row_sources_differ),
)


def judge(payload, root, *, wait=WAIT_SECONDS, sleep=time.sleep) -> dict:
    """The verdict for one payload against the project root ``root`` — never
    raises, every path a :func:`verdict`. The first row of :data:`CHECKS` that
    applies is the state; none of them is ``shipped``; a fault anywhere is
    ``unreadable`` with the other keys empty."""
    world = _World(payload, root, wait, sleep)
    try:
        for state, applies in CHECKS:
            found = applies(world)
            if found is None:
                continue
            return verdict(state, **found)
        first = world.first_entry()
        if first:
            return verdict(SHIPPED, run=world.run, first=first)
        # No entry: nothing is proved, so nothing is admitted — a fall
        # through the whole loop with an empty first entry is the refusal
        # ``unreadable``, never a ``shipped`` with empty fields.
        return verdict("unreadable")
    except Exception:
        return verdict("unreadable")
