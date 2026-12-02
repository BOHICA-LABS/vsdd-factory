"""The ``vsdd obs`` internals (commands/obs.md 3.3, D9 to D13).

The registry (D10), the ownership record (D11), the compose boundary, the
override writer, the lock and the telemetry edit (D12). Every failure that
leaves as exit 2 is a :class:`StackError` carrying a ``code``; the command
module turns it into the dispatcher's ``Refuse``. :class:`OSError` may also
escape: the command module catches both and nothing broader.

Nothing here starts a thread or sleeps beyond the lock's poll; the docker
run of ``up``, ``down``, ``reset`` and ``logs`` has no timeout (a pull has
no bound); the caller's kill is the stop (5.1 h, 5.2).
"""

from __future__ import annotations

import contextlib
import errno
import fcntl
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path

from ..project import is_initialised
from ..state.store import now, write_via_tmp

__all__ = [
    "PROJECT",
    "TELEMETRY_KEYS",
    "StackError",
    "cfg_dir",
    "registry_path",
    "ovr_path",
    "record_path",
    "lock_path",
    "compose_base",
    "read_registry",
    "registry_entries",
    "write_registry_line",
    "entry_state",
    "safe_name",
    "override_text",
    "read_record",
    "write_record",
    "owner",
    "listing_of",
    "compose_argv",
    "run_compose",
    "docker_compose_ls",
    "obs_lock",
    "clean_tmp",
    "telemetry_values",
    "telemetry_edit",
    "PORT_VARIABLES",
    "port_of",
    "ports",
    "events_dir_of_project",
]

#: The compose project name, always passed as ``-p observability``.
PROJECT = "observability"

#: The five environment keys ``obs telemetry`` writes, in write order (D12).
TELEMETRY_KEYS = (
    "CLAUDE_CODE_ENABLE_TELEMETRY",
    "OTEL_METRICS_EXPORTER",
    "OTEL_LOGS_EXPORTER",
    "OTEL_EXPORTER_OTLP_PROTOCOL",
    "OTEL_EXPORTER_OTLP_ENDPOINT",
)

#: The states of a registry entry in ``up``'s and ``list``'s rows (5.1 j).
ENTRY_STATES = ("mounted", "not-initialised", "missing", "invalid")

_OWNER_STATES = ("absent", "ours", "foreign", "unreadable")

_PSWQ_RE = re.compile(r"[0-9a-f]{12,64}")

_LS_TIMEOUT = 30.0
_LOCK_WAIT = 10.0


class StackError(Exception):
    """A refusal the command module passes to the dispatcher as exit 2.

    ``code`` is one slug for each refusal of 5.1 and 5.2; ``str()`` is the
    message the person sees. Messages with a remedy are spelled in the plan
    (M1 to M4) and the command module raises them through this type.
    """

    def __init__(self, code: str, message: str | None = None):
        super().__init__(message or code)
        self.code = code
        self.message = message or code


# ------------------------------------------------------------------- paths ---

def cfg_dir(home: str | None) -> Path:
    """``$HOME/.config/vssd-factory``'s directory: ``CFG``. ``HOME`` unset is
    a refusal (5.1 g)."""
    if not home:
        raise StackError("no_home", "HOME is not set; cannot find the vsdd-factory configuration")
    return Path(home) / ".config" / "vsdd-factory"


def registry_path(cfg: Path) -> Path:
    """The watched-factories registry, the old path and format (D10)."""
    return Path(cfg) / "watched-factories"


def ovr_path(cfg: Path) -> Path:
    """The generated compose override, under ``CFG/obs/`` (not inside the
    plugin directory, which an update replaces)."""
    return Path(cfg) / "obs" / "docker-compose.override.yml"


def record_path(cfg: Path) -> Path:
    """The ownership record ``stack.json`` (D11)."""
    return Path(cfg) / "obs" / "stack.json"


def lock_path(cfg: Path) -> Path:
    """The one lock of the package (5.2)."""
    return Path(cfg) / "obs" / "lock"


def compose_base(plugin_root: Path | str) -> Path:
    """The shipped ``docker-compose.yml``."""
    return Path(plugin_root) / "observability" / "docker-compose.yml"


def events_dir_of_project(root: Path | str) -> Path:
    """The events directory a project's own files spell: the mounted source
    for ``up`` — ``<root>/.factory/local/events``, spelled without the
    override. The stack reads the project's log where the project writes it;
    ``VSDD_EVENTS_DIR`` is a test convenience of the writer
    (:func:`vsdd.events.events_dir_for`) and must never redirect a mount
    (obs.md D9: never the override). One home for an override-free spelling
    in :mod:`vsdd.events` waits on OBS-2."""
    return Path(root) / ".factory" / "local" / "events"


# ---------------------------------------------------------------- registry ---

def read_registry(cfg: Path) -> list[str]:
    """The registry's lines, whatever they are, split on ``\\n`` with any
    carriage return kept on the line, so a rewrite is byte for byte (D10).
    Absent: empty. Unreadable or not UTF-8: a ``StackError`` and the file
    untouched (5.1 i)."""
    path = registry_path(cfg)
    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            text = handle.read()  # newline="": no \r\n -> \n translation
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError) as exc:
        raise StackError("registry_unreadable", f"cannot read {path}: {exc}") from exc
    if not text:
        return []
    if text.endswith("\n"):
        text = text[:-1]
    return text.split("\n")


def registry_entries(lines) -> list[str]:
    """The entry lines — not blank, not a comment (D10) — each without its
    carriage return."""
    entries = []
    for line in lines:
        core = _line_core(line)
        if core.strip() and not core.lstrip().startswith("#"):
            entries.append(core)
    return entries


def _line_core(line: str) -> str:
    """A line without its carriage return: a Windows-authored registry line
    keeps its ``\\r`` through a rewrite, and its entry still compares equal
    to the plain path."""
    return line[:-1] if line.endswith("\r") else line


def write_registry_line(cfg: Path, lines, add: str | None, drop: str | None) -> bool:
    """Rewrite the registry with one path line added or dropped, every other
    line byte for byte (5.3), carriage returns included. A file created out
    of nothing is seeded with the header comment; an existing file keeps its
    lines. True when the file changed. The caller holds the lock.

    A path with a line break cannot be one line of the registry: refused
    before anything is written, for ``up`` and ``register`` alike (5.1 l).
    A comma registers like any other character: a registered path never
    enters the ownership lookup's join (D11), whose list is the plugin's
    compose base and the override under ``$HOME`` and nothing else — while a
    legacy entry keeps its right to be dropped."""
    path = registry_path(cfg)
    if add is not None:
        if "\n" in add or "\r" in add:
            raise StackError(
                "path_line_break", f"a path with a line break cannot be registered: {add!r}"
            )
        if add in registry_entries(lines):
            return False
        new = list(lines)
        if not new:
            new = [
                "# vsdd-factory watched factories. One absolute path per line.",
                "# Lines starting with # are comments.",
            ]
        new.append(add)
    elif drop is not None:
        if "\n" in drop or "\r" in drop:
            raise StackError(
                "path_line_break", f"a path with a line break cannot be registered: {drop!r}"
            )
        new = [line for line in lines if line != drop and _line_core(line) != drop]
        if new == lines:
            return False
    else:
        return False
    data = ("\n".join(new) + "\n").encode("utf-8") if new else b""
    write_via_tmp(path, data)
    return True


def entry_state(entry: str) -> str:
    """One entry's state (5.1 j): ``invalid`` (relative or not normalised),
    ``missing`` (the directory is gone), ``not-initialised`` (no initialised
    ``.factory``), else ``mounted``."""
    if not os.path.isabs(entry) or os.path.normpath(entry) != entry:
        return "invalid"
    root = Path(entry)
    if not root.is_dir():
        return "missing"
    if not (root / ".factory").is_dir() or not is_initialised(root / ".factory"):
        return "not-initialised"
    return "mounted"


def classify(entries) -> tuple[list, list]:
    """Split entry lines into ``(mounted_roots, rows)``: the roots to mount,
    deduplicated in order, and one ``{path, name, state}`` row each."""
    rows = [(entry, entry_state(entry)) for entry in entries]
    mounted: list[Path] = []
    seen: set[str] = set()
    for entry, state in rows:
        if state != "mounted":
            continue
        if entry in seen:
            continue
        seen.add(entry)
        mounted.append(Path(entry))
    clash: dict[str, str] = {}
    for root in mounted:
        name = safe_name(root)
        previous = clash.get(name)
        if previous is not None and previous != str(root):
            raise StackError(
                "name_clash",
                f"two registered projects share the mount name {name}: "
                f"{previous} and {root}",
            )
        clash[name] = str(root)
    names = {str(root): safe_name(root) for root in mounted}
    return mounted, [
        {"path": entry, "name": names.get(entry, ""), "state": state} for entry, state in rows
    ]


def safe_name(root: Path | str) -> str:
    """The mount name (D9): the basename, each character outside
    ``[A-Za-z0-9_-]`` a ``-``, outer ``-`` stripped, ``factory`` when empty,
    then ``-`` and 8 hex digits of the path's SHA-1."""
    base = os.path.basename(str(root))
    base = "".join(ch if ch.isalnum() and ch.isascii() or ch in "-_" else "-" for ch in base)
    base = base.strip("-")
    if not base:
        base = "factory"
    digest = hashlib.sha1(str(root).encode("utf-8")).hexdigest()[:8]
    return f"{base}-{digest}"


# ---------------------------------------------------------------- override ---

_OVERRIDE_HEADER = (
    "# Generated by vsdd obs — DO NOT EDIT BY HAND.\n"
    "# Regenerated on every `vsdd obs up` from the registry at\n"
    "# ~/.config/vsdd-factory/watched-factories."
)


def _json_string(value: str) -> str:
    """A JSON string whose ``$`` compose's interpolator keeps: doubled (fact 1)."""
    return json.dumps(value.replace("$", "$$"))


def override_text(mounts) -> str:
    """The override YAML for one mount per ``{root, name}``: a long-form bind
    of the project's own events directory at ``/var/log/factory/<name>``
    (D9). Strings as JSON with ``$`` doubled, so a path with a space, an
    accent, a star, a colon, a dollar or a quote survives both compose's
    interpolation and YAML."""
    lines = [_OVERRIDE_HEADER, "services:", "  otel-collector:", "    volumes:"]
    for mount in mounts:
        source = _json_string(str(events_dir_of_project(mount["root"])))
        target = _json_string("/var/log/factory/{}".format(mount["name"]))
        lines.append(
            "      - {"
            '"type": "bind", '
            '"source": ' + source + ", "
            '"target": ' + target + ", "
            '"read_only": true}'
        )
    return "\n".join(lines) + "\n"


def write_override(cfg: Path, mounts) -> Path:
    """Write ``OVR``; refuse when it exists and is not ours to overwrite
    (5.3: absent, or its first line is the generated one)."""
    path = ovr_path(cfg)
    if path.is_file():
        try:
            first = path.read_text(encoding="utf-8").splitlines()[0]
        except (OSError, UnicodeDecodeError, IndexError):
            first = ""
        if not first.startswith("# Generated by vsdd obs"):
            raise StackError(
                "override_foreign",
                f"{path} exists and was not written by vsdd obs; remove it first",
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    write_via_tmp(path, override_text(mounts).encode("utf-8"))
    return path


# ------------------------------------------------------------------ record ---

def read_record(cfg: Path) -> dict | None:
    """The ownership record, or ``None`` when absent, not JSON or the wrong
    shape — a missing record makes a listed stack ``foreign`` (D11, 5.1 m)."""
    path = record_path(cfg)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    try:
        record = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(record, dict):
        return None
    files = record.get("config_files")
    previous = record.get("previous", [])
    if not isinstance(files, list) or not files or not all(isinstance(f, str) for f in files):
        return None
    if not isinstance(previous, list) or not all(isinstance(f, str) for f in previous):
        return None
    return record


def write_record(cfg: Path, config_files: list[str], previous: list[str]) -> dict:
    """Record the files this ``up`` ran with and the last list (D11, 5.2)."""
    record = {"config_files": list(config_files), "previous": list(previous), "written": now()}
    write_via_tmp(record_path(cfg), json.dumps(record, indent=2).encode("utf-8") + b"\n")
    return record


def owner(listing: dict | None, record: dict | None) -> str:
    """One of ``absent`` (no ``observability`` listed), ``ours`` (the listed
    ``ConfigFiles`` equal the record's ``config_files`` or its ``previous``),
    else ``foreign`` (D11).

    ``ours`` needs a non-empty listed string that equals the join of a
    non-empty list of the record: an empty ``ConfigFiles`` matches nothing,
    and an empty ``previous`` (every first ``up`` writes one) owns nothing.

    The limit of that join (D11): ``up`` records two paths only — the plugin's
    compose base and the override under ``$HOME`` — so when the plugin root or
    ``HOME`` holds a comma, a foreign observability project whose differently
    split file list joins to the same string reads ``ours``; a stack that is
    ours always reads ours, because compose and the record join with the same
    comma. No registry path enters the join.
    """
    if listing is None:
        return "absent"
    listed = listing.get("ConfigFiles") or ""
    if not listed or record is None:
        return "foreign"
    for key in ("config_files", "previous"):
        files = record.get(key) or []
        if files and listed == ",".join(files):
            return "ours"
    return "foreign"


def listing_of(stdout: str) -> dict | None:
    """Parse ``docker compose ls -a --format json`` under 5.4's grant: an
    array of objects with string ``Name`` and ``ConfigFiles``, at most one
    ``observability``. Anything outside the grant is a ``StackError``."""
    try:
        rows = json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise StackError("ls_grammar", f"docker compose ls printed no JSON array: {exc}") from exc
    if not isinstance(rows, list):
        raise StackError("ls_grammar", "docker compose ls printed no JSON array")
    found: dict | None = None
    for row in rows:
        if not isinstance(row, dict):
            raise StackError("ls_grammar", "a compose listing row is not an object")
        name = row.get("Name")
        files = row.get("ConfigFiles")
        if not isinstance(name, str) or not isinstance(files, str):
            raise StackError(
                "ls_grammar", "a compose listing row lacks string Name and ConfigFiles"
            )
        if name != PROJECT:
            continue
        if found is not None:
            raise StackError("ls_grammar", "docker compose ls lists two observability projects")
        found = row
    return found


# ----------------------------------------------------------------- compose ---

def compose_argv(extra, base: Path, ovr: Path | None) -> list[str]:
    """The exact argv of every compose call: ``docker compose -p
    observability -f BASE``, with ``-f OVR`` when it exists (3.3)."""
    argv = ["docker", "compose", "-p", PROJECT, "-f", str(base)]
    if ovr is not None and Path(ovr).exists():
        argv += ["-f", str(ovr)]
    return argv + list(extra)


def run_compose(extra, base: Path, ovr: Path | None, env, to_stderr: bool = True) -> tuple[int, str]:
    """One compose call. Docker's own output goes to descriptor 2 for
    ``up``, ``down`` and ``reset`` (``to_stderr``); captured otherwise, as
    for ``logs``. Returns ``(exit, captured)``; the capture is empty when
    the output was redirected."""
    argv = compose_argv(extra, base, ovr)
    if to_stderr:
        completed = subprocess.run(argv, stdout=2, stderr=None, env=env, cwd="/")
        return completed.returncode, ""
    completed = subprocess.run(argv, stdout=subprocess.PIPE, stderr=None, env=env, cwd="/")
    return completed.returncode, completed.stdout.decode("utf-8", "replace")


def docker_compose_ls(base: Path, ovr: Path | None, env) -> dict | None:
    """``docker compose ls -a --format json``, parsed; over 30 s or outside
    the grammar is a refusal (5.1 h)."""
    argv = compose_argv(["ls", "-a", "--format", "json"], base, ovr)
    try:
        completed = subprocess.run(
            argv, stdout=subprocess.PIPE, stderr=None, env=env, cwd="/", timeout=_LS_TIMEOUT
        )
    except subprocess.TimeoutExpired as exc:
        raise StackError("ls_timeout", f"docker compose ls did not finish in {_LS_TIMEOUT:.0f}s") from exc
    if completed.returncode != 0:
        raise StackError("ls_failed", f"docker compose ls exited {completed.returncode}")
    return listing_of(completed.stdout.decode("utf-8", "replace"))


def compose_ps_running(base: Path, ovr: Path | None, env) -> int:
    """How many containers of the project run: ``ps -q --status running``.
    A line outside ``[0-9a-f]{12,64}`` is a refusal (5.1 h)."""
    argv = compose_argv(["ps", "-q", "--status", "running"], base, ovr)
    completed = subprocess.run(argv, stdout=subprocess.PIPE, stderr=None, env=env, cwd="/")
    if completed.returncode != 0:
        raise StackError("ps_failed", f"docker compose ps exited {completed.returncode}")
    out = completed.stdout.decode("utf-8", "replace")
    running = 0
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        if _PSWQ_RE.fullmatch(line) is None:
            raise StackError("ps_grammar", f"docker compose ps printed no container id: {line!r}")
        running += 1
    return running


def compose_version(env) -> None:
    """``docker compose version`` must succeed (5.1 h)."""
    completed = subprocess.run(["docker", "compose", "version"], stdout=2, stderr=None, env=env, cwd="/")
    if completed.returncode != 0:
        raise StackError("compose_version", f"docker compose version exited {completed.returncode}")


# -------------------------------------------------------------------- lock ---

@contextlib.contextmanager
def obs_lock(cfg: Path):
    """The one lock, ``CFG/obs/lock`` (flock): held by ``up``, ``down``,
    ``reset``, ``register`` and ``unregister`` from their first read to
    their last write, the docker run included. Ten seconds, then ``busy``
    (5.2)."""
    path = lock_path(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    deadline = time.monotonic() + _LOCK_WAIT
    try:
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES, errno.EAGAIN):
                    raise
                if time.monotonic() >= deadline:
                    raise StackError("busy", f"{path} is held by another vsdd obs") from exc
                time.sleep(0.2)
        try:
            yield path
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


_TMP_RE = re.compile(r"\..+\.\d+\.[0-9a-z]{4}\.tmp")


def clean_tmp(cfg: Path) -> None:
    """Remove leftover temporary files of this package's writes, under the
    lock: ``write_via_tmp``'s own name for the override, the record and the
    registry, and nothing else (5.3)."""
    for directory, prefix in ((Path(cfg) / "obs", "."), (Path(cfg), ".watched-factories.")):
        if not directory.is_dir():
            continue
        for path in directory.iterdir():
            if not path.name.startswith(prefix):
                continue
            if not path.name.endswith(".tmp") or not _TMP_RE.fullmatch(path.name):
                continue
            with contextlib.suppress(OSError):
                path.unlink()


# --------------------------------------------------------------- telemetry ---

_ENDPOINT_DEFAULT_PORT = 4318

#: The five ``VSDD_OBS_*_PORT`` variables of the compose file and their
#: defaults, in the file's order (5.1 g; tables/environment.toml).
PORT_VARIABLES = (
    ("VSDD_OBS_GRAFANA_PORT", 3000),
    ("VSDD_OBS_LOKI_PORT", 3100),
    ("VSDD_OBS_OTLP_HTTP_PORT", 4318),
    ("VSDD_OBS_PROMETHEUS_PORT", 9090),
    ("VSDD_OBS_RENDERER_PORT", 8081),
)

#: A port is digits and nothing else: compose interpolates the raw text, so
#: ``4_318``, `` 4318``, ``+4318`` and non-ASCII digits must not pass.
_PORT_RE = re.compile(r"[0-9]{1,5}")


def port_of(environ, name: str, default: int) -> int:
    """A ``VSDD_OBS_*_PORT`` variable's integer value; unset or empty is the
    default; anything not plain digits from 1 to 65535 is a refusal
    (5.1 g)."""
    raw = environ.get(name)
    if raw is None or raw == "":
        return default
    if _PORT_RE.fullmatch(raw) is None or not 1 <= int(raw) <= 65535:
        raise StackError("port_invalid", f"{name} must be an integer from 1 to 65535, got {raw!r}")
    return int(raw)


def ports(environ) -> dict:
    """All five ``VSDD_OBS_*_PORT`` values at once (5.1 g): every variable,
    not only the one a command names, because compose interpolates all of
    them whatever the command does. Each unset or empty, else plain digits
    in 1 to 65535; anything else raises ``port_invalid``."""
    return {name: port_of(environ, name, default) for name, default in PORT_VARIABLES}


def telemetry_values(environ) -> dict:
    """The five keys and the values this run writes (D12). A tool call
    cannot set a ``VSDD_OBS_*_PORT`` variable — the shell that starts Claude
    Code can — so the port is read from the environment as the tool sees it."""
    port = port_of(environ, "VSDD_OBS_OTLP_HTTP_PORT", _ENDPOINT_DEFAULT_PORT)
    values = {
        "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
        "OTEL_METRICS_EXPORTER": "otlp",
        "OTEL_LOGS_EXPORTER": "otlp",
        "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
        "OTEL_EXPORTER_OTLP_ENDPOINT": f"http://localhost:{port}",
    }
    return values


def telemetry_edit(settings_path: Path, environ, *, off: bool = False, replace: bool = False) -> tuple:
    """The ``telemetry`` edit (D12, 5.3): read ``settings.local.json``, add,
    drop or replace the five keys in its ``env``, keep the key order and
    every other key, and write through the temporary file. Returns
    ``(path, changed, conflicts)``; while a differing value stands without
    ``--replace``, ``conflicts`` is non-empty and nothing is written — the
    command answers M4 and exit 1."""
    settings_path = Path(settings_path)
    if settings_path.is_symlink():
        raise StackError("settings_invalid", f"{settings_path} is a symlink")
    values = telemetry_values(environ)
    if settings_path.is_file():
        try:
            document = json.loads(settings_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise StackError("settings_invalid", f"cannot parse {settings_path}: {exc}") from exc
        if not isinstance(document, dict):
            raise StackError("settings_invalid", f"{settings_path} holds no JSON object")
    else:
        document = {}
    env = document.get("env", {})
    if "env" in document and not isinstance(env, dict):
        raise StackError("settings_invalid", f"the env of {settings_path} is not an object")
    conflicts = []
    changed = []
    for key in TELEMETRY_KEYS:
        wanted = values[key]
        current = env.get(key)
        if off:
            if current is not None and (current == wanted or replace):
                del env[key]
                changed.append(key)
            continue
        if current is not None and current != wanted:
            if not replace:
                conflicts.append({"key": key, "found": current})
                continue
            env[key] = wanted
            changed.append(key)
        elif current is None:
            env[key] = wanted
            changed.append(key)
    if not conflicts and changed:
        document["env"] = env
        write_via_tmp(
            settings_path, (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        )
    return settings_path, changed, conflicts


#: M4, word for word.
M4_TEMPLATE = "{KEY} is already set to {FOUND} in {FILE}; nothing was written. Re-run with --replace."


# ------------------------------------------------------------------ persons ---

#: M1, word for word (5.2's ``foreign`` row).
M1_FOREIGN = (
    f'a compose project "{PROJECT}" exists, started from {{files}}, not by vsdd obs.'
    " If it is the pre-1.0 factory stack, run in your own terminal:"
    " vsdd obs up --adopt (its data is kept)."
)

#: M2, word for word.
M2_NO_RECORD = "nothing is recorded as started by vsdd obs; run: vsdd obs up, then: vsdd obs reset"

#: M3, word for word.
M3_NO_PROJECT = "no initialised project is registered; run: vsdd obs register <path>"


def foreign_message(listing: dict | None) -> str:
    return M1_FOREIGN.format(files=(listing or {}).get("ConfigFiles") or "unknown files")
