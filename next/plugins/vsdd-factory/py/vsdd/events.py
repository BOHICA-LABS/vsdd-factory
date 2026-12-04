"""The event log: the one writer and reader (hooks.md 2.12).

Daily JSONL files, one JSON object per line, in ``<project>/.factory/local/
events/<UTC date>.jsonl``; the environment variable ``VSDD_EVENTS_DIR``
overrides the directory for tests. Every line carries ``v``, ``ts`` (ISO 8601,
UTC; millisecond precision from this writer, whole seconds from the shell
launcher), ``type`` (dotted), ``severity`` (``info``, ``warn``, ``block``,
``error``) and ``session_id`` (null on a launcher-written line); lines about a
tool call add ``agent_type``, ``agent_id``, ``event``, ``tool`` and ``ms``.

Hygiene, as the design fixes it: each line is one ``write`` on a file opened
with ``O_APPEND`` so concurrent agents do not interleave; lines are capped at
4 KB by dropping optional fields, never by truncating the required five;
commands are cut to 200 characters; string fields pass through a redactor that
masks secret-shaped ``NAME=value`` pairs and common token formats; and once a
day's file passes 20 MB only ``block`` and ``error`` severities are written for
the rest of that day. ``prune`` deletes files older than the retention window
(the hook runner calls it at session end).

Calls from worktrees log to the main project's file: the caller resolves the
project root to the main checkout (``project.py``) before writing here.
"""

from __future__ import annotations

import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .schema import ValidationError, validate

__all__ = [
    "SEVERITIES",
    "EVENT_SCHEMA",
    "TERMINAL_SESSION",
    "EventError",
    "EventLog",
    "TS_READ_RE",
    "events_dir_for",
    "events_dir_of",
    "redact",
    "redact_values",
    "mask_all",
    "secret_values",
    "cut_command",
    "stamp",
    "stamp_ms",
]


def stamp() -> str:
    """The millisecond UTC stamp every event line carries (OV-5): ISO 8601
    UTC, millisecond precision, ``Z``-suffixed. This is the one home of the
    form — the writer's ``ts``, the caller marker's, the launch record's, the
    capture's and the emitters' spellings all come from here, so the five
    places cannot drift apart."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

SEVERITIES = ("info", "warn", "block", "error")

#: The session name under which a job, a state decision or a delivery with no
#: caller marker and no session logs its events (E2RUN-5): a person at a
#: terminal. One home, spelled once here; the job layer
#: (``gates.jobs._session_of``), ``state.cmd_decide`` and the delivery
#: writers import it (WR-jobs-rest-13).
TERMINAL_SESSION = "terminal"

MAX_LINE_BYTES = 4096
MAX_DAY_BYTES = 20 * 1024 * 1024
COMMAND_LIMIT = 200
DEFAULT_RETENTION_DAYS = 30

_TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z")
# The log admits both the writer's millisecond form and the shell launcher's whole-second form
# (the launcher writes runner.launch_failed and runner.disabled before any Python runs).
_TS_READ_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z")
#: The event stamp grammar a reader of the log admits, one home here: the
#: writer's millisecond form and the shell launcher's whole-second form. A
#: reader that judges events by their ``ts`` (the status rule-errors row)
#: counts only events whose stamp matches (WR-survey-story-16).
TS_READ_RE = _TS_READ_RE


def stamp_ms(ts: object) -> int | None:
    """The epoch milliseconds of one event line's ``ts`` — the reading half of
    :func:`stamp`, of the forms :data:`TS_READ_RE` admits: the writer's
    millisecond form and the shell launcher's whole-second form, each read as
    the instant it spells. ``None`` answers a ``ts`` that is no string or not
    of that form, and no exception leaves it (OV-5): a reader that judges
    events by their stamp reads an unreadable one as no stamp, never as a
    fault — the hook runner's load cause does (ORCH-201)."""
    if not isinstance(ts, str) or _TS_READ_RE.fullmatch(ts) is None:
        return None
    try:
        moment = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    return int(moment.timestamp() * 1000)


_TYPE_RE = re.compile(r"[a-z0-9][a-z0-9_-]*(\.[a-z0-9][a-z0-9_-]*)+")

# The value of a secret-shaped assignment: a quoted string with spaces, or any
# run of non-space characters. Quoted values are matched whole, so
# PASSWORD="correct horse battery staple" loses nothing but its name.
_SECRET_VALUE = r'(?:"[^"]*"|\'[^\']*\'|\S+)'

SECRET_NAME_RE = re.compile(
    rf"(?i)\b([A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTHORIZATION|COOKIE)[A-Z0-9_]*)=({_SECRET_VALUE})"
)
# "--password hunter2" (the value is the next word, quoted values included)
FLAG_SPACE_SECRET_RE = re.compile(
    rf"(?i)(--(?:password|token|secret|api-key)[-\w]*\s+){_SECRET_VALUE}"
)
# "--password=hunter2", "--api-token=hunter2": any flag whose name carries
# password, token or secret, with the value after '='.
FLAG_EQ_SECRET_RE = re.compile(
    rf"(?i)(--?[-\w]*(?:password|token|secret)[-\w]*=){_SECRET_VALUE}"
)
AUTH_USER_RE = re.compile(r"(?i)(-u\s*[^\s:@/]+:)(\S+)")
HEADER_SECRET_RE = re.compile(
    rf"(?i)((?:x-)?(?:api-key|authorization|cookie|auth-token)\s*:\s*){_SECRET_VALUE}"
)
TOKEN_PATTERNS = (
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}"),
)

#: The schema the writer validates against, loaded from the shipped file
#: ``<plugin>/schemas/event.schema.json`` so the documented schema cannot drift
#: from the code (hooks.md 2.12; the single-source schema directory). It is
#: the log's schema, so it admits what the launcher writes too: a null
#: ``session_id`` and a whole-second ``ts``. Every keyword is one the shipped
#: checker (:mod:`vsdd.schema`) enforces, and :meth:`EventLog.build` validates
#: every event against it before writing — except its own stricter millisecond
#: timestamp, which build() applies through ``_TS_RE``.
EVENT_SCHEMA_FILE = Path(__file__).resolve().parents[2] / "schemas" / "event.schema.json"
EVENT_SCHEMA = json.loads(EVENT_SCHEMA_FILE.read_text(encoding="utf-8"))

_REQUIRED = ("v", "ts", "type", "severity", "session_id")


class EventError(ValueError):
    """An event is outside the log's schema and was not written."""


def redact(text: str) -> str:
    """Mask secret-shaped assignments, flags, headers and common token formats.

    A value is matched as a quoted string (whole, spaces included) or one
    non-space run, so ``PASSWORD="correct horse battery staple"`` loses
    nothing but its name.
    """
    masked = SECRET_NAME_RE.sub(lambda m: f"{m.group(1)}=<redacted>", text)
    masked = FLAG_SPACE_SECRET_RE.sub(lambda m: f"{m.group(1)}<redacted>", masked)
    masked = FLAG_EQ_SECRET_RE.sub(lambda m: f"{m.group(1)}<redacted>", masked)
    masked = AUTH_USER_RE.sub(lambda m: f"{m.group(1)}<redacted>", masked)
    masked = HEADER_SECRET_RE.sub(lambda m: f"{m.group(1)}<redacted>", masked)
    for pattern in TOKEN_PATTERNS:
        masked = pattern.sub("<redacted>", masked)
    return masked


def redact_values(value: object, secrets) -> object:
    """Replace, in every string leaf of ``value``, each occurrence of one of
    ``secrets`` with ``<redacted>``; the longest secret first, so a value
    inside another is masked whole (finding rules-secrets D4). Numbers and
    other leaves pass through. Never raises: a fault of the walk — a structure
    nested past the interpreter's recursion limit among them — answers the
    wholesale mask of :func:`mask_all`, never the raw value
    (WR-hook-core-2)."""
    try:
        ordered = sorted(
            (secret for secret in secrets if isinstance(secret, str) and secret),
            key=len,
            reverse=True,
        )
        return _replace_values(value, ordered)
    except Exception:
        return mask_all(value)


def mask_all(value: object) -> object:
    """The wholesale mask (WR-hook-core-2): every string leaf of ``value``
    becomes ``<redacted>``, whatever nests it. Containers are rebuilt in
    post-order — a node when it is left, every child before its parent — so
    a container two paths share without a cycle keeps its own kind on every
    path, and only a container the rebuild is still inside (a cycle's back
    edge) carries the marker in its place; no masked value still reaches the
    raw one (findings widen-hook-core-r3-C1-2 and widen-hook-core-r3-C2-1).
    Walked and rebuilt with an explicit stack and no recursion, so it stands
    where the recursive walk of :func:`redact_values` faults — a list nested
    past the recursion limit among it. Dicts, lists, tuples, sets and
    frozensets come back reshaped as their own kinds, a dict's keys kept
    (they are no leaves: the walk of ``redact_values`` leaves them standing
    too); every other leaf passes through."""
    redacted = "<redacted>"
    containers = (dict, list, tuple, set, frozenset)
    if isinstance(value, str):
        return redacted
    if not isinstance(value, containers):
        return value
    rebuilt: dict[int, object] = {}
    on_path: set[int] = set()
    stack: list[tuple[bool, object]] = [(False, value)]  # (leaving, node)

    def leaf(item: object) -> object:
        if isinstance(item, str):
            return redacted
        # A container the rebuild is still inside is a back edge of a cycle:
        # it carries the marker, never the raw node — the raw secret must be
        # reachable through no path of the masked value. A container already
        # left takes its rebuilt value, its kind kept whatever path reaches
        # it (a shared container needs no marker).
        if isinstance(item, containers):
            if id(item) in on_path:
                return redacted
            return rebuilt.get(id(item), redacted)
        return item

    while stack:
        leaving, node = stack.pop()
        if not isinstance(node, containers):
            continue
        key = id(node)
        if leaving:
            on_path.discard(key)
            if isinstance(node, dict):
                rebuilt[key] = {name: leaf(item) for name, item in node.items()}
            elif isinstance(node, list):
                rebuilt[key] = [leaf(item) for item in node]
            elif isinstance(node, tuple):
                rebuilt[key] = tuple(leaf(item) for item in node)
            elif isinstance(node, frozenset):  # its own kind; alike strings collapse
                rebuilt[key] = frozenset(leaf(item) for item in node)
            else:  # set; alike strings collapse, one element stays
                rebuilt[key] = {leaf(item) for item in node}
        elif key not in rebuilt and key not in on_path:
            on_path.add(key)
            stack.append((True, node))
            children = node.values() if isinstance(node, dict) else node
            stack.extend(
                (False, child) for child in children if isinstance(child, containers)
            )
    return rebuilt[id(value)]


def _replace_values(value: object, secrets: list[str]) -> object:
    if isinstance(value, str):
        for secret in secrets:
            value = value.replace(secret, "<redacted>")
        return value
    if isinstance(value, dict):
        return {key: _replace_values(item, secrets) for key, item in value.items()}
    if isinstance(value, tuple):
        return tuple(_replace_values(item, secrets) for item in value)
    if isinstance(value, list):
        return [_replace_values(item, secrets) for item in value]
    if isinstance(value, set):
        return {_replace_values(item, secrets) for item in value}
    if isinstance(value, frozenset):
        return frozenset(_replace_values(item, secrets) for item in value)
    return value


def secret_values(env, names=()) -> list[str]:
    """The call's secret values from one environment mapping (rules-secrets
    D4): of each variable whose name fits :data:`SECRET_NAME_RE` (matched
    whole against ``NAME=x``) and whose value is 8 characters or more, the
    raw value and its percent-encoded form — a command holds both spellings.
    ``names`` plants further variable names beside them (the flag key
    variables of ``flags.key_env``, WR-rules-secrets-F2-1); each planted
    name's value rides the same two forms. Never raises
    (WR-hook-core-2): a value holding a lone surrogate — which
    ``os.environ`` hands over from a file the shell read as bytes — is
    percent-encoded through its ``surrogateescape`` bytes, not dropped with
    the whole mask."""
    values: list[str] = []
    for name, value in env.items():
        if not isinstance(value, str) or len(value) < 8:
            continue
        if SECRET_NAME_RE.fullmatch(f"{name}=x") is None:
            continue
        values.append(value)
        values.append(_percent_encode(value))
    for name in names:
        value = env.get(name)
        if not isinstance(value, str) or len(value) < 8:
            continue
        values.append(value)
        values.append(_percent_encode(value))
    return values


#: The characters ``urllib.parse.quote(value, safe="")`` leaves unescaped.
#: Spelled out because shipped Python never imports ``urllib`` (the offline
#: check of tools/check.py); tied to the standard function by test.
_ALWAYS_SAFE = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.-~"
)


def _percent_encode(value: str) -> str:
    """Exactly ``urllib.parse.quote(value, safe="")``: unreserved characters
    stand, everything else goes out as uppercase UTF-8 percent bytes. A lone
    surrogate — undecodable to strict UTF-8 — rides its
    ``surrogateescape`` byte, so the mask never raises on it
    (WR-hook-core-2); no honest shell text holds one."""
    out: list[str] = []
    for character in value:
        if character in _ALWAYS_SAFE:
            out.append(character)
        else:
            out.append("".join(f"%{byte:02X}" for byte in character.encode("utf-8", "surrogateescape")))
    return "".join(out)


def _redact_deep(value: object) -> object:
    """Redact every string leaf of a nested value (dicts, lists, scalars)."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {key: _redact_deep(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_redact_deep(item) for item in value]
    return value


def cut_command(command: str, limit: int = COMMAND_LIMIT) -> str:
    """Cut a command to the log's character budget."""
    return command if len(command) <= limit else command[: limit - 1] + "…"


def _encode(event: dict) -> str:
    return json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _fit(event: dict) -> str:
    """Build a line within the 4 KB cap: drop optional fields, then compress.

    The five required fields survive every time; if even their canonical form
    will not fit, the session id is shortened rather than the line lost.
    """
    if len(_encode(event).encode("utf-8")) <= MAX_LINE_BYTES:
        return _encode(event)
    droppable = sorted(
        (key for key in event if key not in _REQUIRED),
        key=lambda key: len(str(event[key])),
        reverse=True,
    )
    trimmed = dict(event)
    for key in droppable:
        del trimmed[key]
        encoded = _encode(trimmed)
        if len(encoded.encode("utf-8")) <= MAX_LINE_BYTES:
            return encoded
    slim = {key: trimmed[key] for key in _REQUIRED}
    slim["session_id"] = slim["session_id"][:64]  # build() guarantees a str; never str()-a None into the log
    slim["trimmed"] = True
    return _encode(slim)


class EventLog:
    """Appends events to the daily JSONL file and reads them back."""

    def __init__(self, directory: Path | str, session_id: str):
        self.directory = Path(directory)
        self.session_id = session_id

    # -- writing -----------------------------------------------------------

    def _path_for(self, day: date) -> Path:
        return self.directory / f"{day.isoformat()}.jsonl"

    def _append(self, path: Path, line: str) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        # One write on an O_APPEND handle: concurrent agents do not interleave.
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            os.write(fd, (line + "\n").encode("utf-8"))
        finally:
            os.close(fd)

    def log(self, type_: str, severity: str = "info", **fields: object) -> bool:
        """Validate, hygiene-filter and append one event. True when written.

        Raises :class:`EventError` on a malformed type or severity: a bad event
        is a programming error in the caller, and the log must not drift from
        its schema.
        """
        event = self.build(type_, severity, **fields)
        over_cap = False
        path = self._path_for(datetime.now(timezone.utc).date())
        try:
            over_cap = path.exists() and path.stat().st_size >= MAX_DAY_BYTES
        except OSError:
            pass
        if over_cap and severity not in ("block", "error"):
            return False
        self._append(path, _fit(event))
        return True

    def build(self, type_: str, severity: str = "info", **fields: object) -> dict:
        """Validate and hygiene-filter one event without writing it.

        The finished event is validated against ``EVENT_SCHEMA`` — the schema
        ``vsdd events schema`` prints — so a line in the log never fails it,
        and no field value escapes the redactor by not being a string.
        """
        problems = self.check(type_, severity)
        if not isinstance(self.session_id, str) or not self.session_id.strip():
            problems.append("session_id must be a non-empty string")
        if problems:
            raise EventError("; ".join(problems))
        event: dict = {
            "v": 1,
            "ts": stamp(),
            "type": type_,
            "severity": severity,
            "session_id": self.session_id,
        }
        for key, value in fields.items():
            if value is None:
                continue
            value = _redact_deep(value)
            if key == "command" and isinstance(value, str):
                value = cut_command(value)
            event[key] = value
        errors = validate(event, EVENT_SCHEMA)
        if _TS_RE.fullmatch(str(event["ts"])) is None:
            errors.append(ValidationError("$.ts", "ts is not ISO 8601 UTC, milliseconds"))
        if errors:
            raise EventError("; ".join(str(e) for e in errors))
        return event

    @staticmethod
    def check(type_: str, severity: str) -> list[str]:
        problems: list[str] = []
        if not _TYPE_RE.fullmatch(type_):
            problems.append(f"event type {type_!r} must be dotted (section.event)")
        if severity not in SEVERITIES:
            problems.append(f"severity {severity!r} must be one of {SEVERITIES}")
        return problems

    # -- reading -----------------------------------------------------------

    def days(self) -> list[date]:
        """The days the log holds files for, ascending (OBS-2): the regular
        ``*.jsonl`` files whose stem is an ISO date — the basic ``20200104``
        form, a sibling directory or a stray ``.txt`` is not a day
        (WR-hook-core-10). ``[]`` with no directory. Never raises."""
        try:
            days = []
            for path in self.directory.iterdir():
                if not path.is_file() or path.suffix != ".jsonl":
                    continue
                try:
                    day = date.fromisoformat(path.stem)
                except ValueError:
                    continue  # not a daily file (notes.jsonl, a stray text)
                if path.stem == day.isoformat():
                    days.append(day)
            return sorted(set(days))
        except OSError:
            return []

    def read(self, day: date | None = None) -> list[dict]:
        """Every well-formed event of one day (default: today, UTC): JSON
        objects only, a torn or hand-edited line skipped, a byte that is not
        UTF-8 replaced and a fault of the read an empty answer (OBS-2)."""
        path = self._path_for(day or datetime.now(timezone.utc).date())
        try:
            if not path.is_file():
                return []
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return []
        events: list[dict] = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue  # a torn or hand-edited line never stops the reader
            if isinstance(event, dict):
                events.append(event)
        return events

    def prune(self, retention_days: int = DEFAULT_RETENTION_DAYS) -> list[str]:
        """Delete daily files older than the retention window; return names.
        A file that cannot be deleted is named in one warn event, so a stuck
        mount never trims ``pruned`` in silence (finding WB-session-rules-2)."""
        cutoff = datetime.now(timezone.utc).date() - timedelta(days=retention_days)
        removed: list[str] = []
        refused: list[str] = []
        if not self.directory.is_dir():
            return removed
        for path in self.directory.glob("*.jsonl"):
            try:
                day = date.fromisoformat(path.stem)
            except ValueError:
                continue  # not a daily file; leave it alone
            if day < cutoff:
                try:
                    path.unlink()
                    removed.append(path.name)
                except OSError:
                    refused.append(path.name)
        if refused:
            try:
                self.log(
                    "prune.refused",
                    "warn",
                    detail=", ".join(refused),
                )
            except Exception:
                pass  # the log cannot take the prune down with it
        return removed


#: The one spelling of the log's home under a project (WR-hook-core-9); both
#: readers below name it once.
_LOG_RELATIVE = (".factory", "local", "events")


def events_dir_for(project_root: Path | str) -> Path | None:
    """The events directory for a project; ``VSDD_EVENTS_DIR`` wins for tests."""
    return events_dir_of(os.environ, project_root)


def events_dir_of(environ, project_root) -> Path | None:
    """The events directory a call logs to, read from the environment mapping
    ``environ`` and not from ``os.environ`` (OBS-2): the ``VSDD_EVENTS_DIR``
    override wins, and ``None`` without a project root — the empty string is
    no root either (WR-hook-core-15). The one home of the answer;
    ``main.events_dir_of`` is this function, and :func:`events_dir_for`
    stays for callers that read ``os.environ``."""
    override = environ.get("VSDD_EVENTS_DIR") if environ is not None else None
    if override:
        return Path(override)
    if not project_root:
        return None
    return events_dir_default(project_root)


def events_dir_default(project_root) -> Path:
    """The default events directory of a project, ``.factory/local/events``
    under its root: the one home of that path
    (widen-survey-plan-r3-C1-2), called by :func:`events_dir_of` as its
    last line and by every reader that must name the default without
    reading the environment."""
    return Path(project_root).joinpath(*_LOG_RELATIVE)
