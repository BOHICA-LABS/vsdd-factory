"""An approved toolchain applied to ``factory.toml`` (the widen plan's 3.3,
D9 and 5.4).

The toolchain file is the architect's ``.factory/specs/architecture/
toolchain.toml``, part of what the ``spec`` decision approves. The first
survey after that approval writes its values into the ``factory.toml`` keys
that are still unset. :func:`toolchain_plan` writes nothing;
:func:`toolchain_apply` places the values, measures the result and writes
nothing when the measurement fails (A5).

Neither function raises: every refusal comes back as ``state: "refused"``
with the reason in ``error``. Detected ``[paths]`` values are not unset
(decision D39, answer 2): an approved toolchain never supplies them.
"""

from __future__ import annotations

import json
import re
import tomllib

from ..policy import load as _load_policy
from .store import StoreError, root_of

__all__: list[str] = []

#: The ``glob`` of the shipped ``[toolchain]`` policy row, read from
#: ``py/vsdd/policy/artifacts.toml`` — the one home of the path; the test T12
#: pins the two together.
TOOLCHAIN_REL = _load_policy("artifacts")["toolchain"]["glob"]

_BY_HAND = " set them by hand:"


def toolchain_plan(project) -> dict:
    """Read the toolchain file and ``factory.toml`` and return the keys to
    set: ``state``, ``lines`` (``{table, key, value}`` each), ``text`` (the
    candidate text, when a placement was made) and ``error``. Writes
    nothing."""
    try:
        return _evaluate(project)
    except _Refused as exc:
        return _result("refused", exc.lines, exc.text, exc.message)
    except StoreError as exc:
        return _result("refused", [], "", str(exc))
    except (tomllib.TOMLDecodeError, OSError, ValueError) as exc:
        return _result("refused", [], "", str(exc))


def toolchain_apply(project) -> dict:
    """Place the planned keys into ``factory.toml`` under the lock and
    measure the result (5.4): the new text parses, equals the old parse with
    exactly the planned keys set, passes the loader and keeps every other old
    line in order. A measurement that fails writes nothing; the ``error``
    ends ``set them by hand:`` and ``text`` holds the candidate."""
    from .store import StoreBusy, locked, write_via_tmp

    try:
        with locked(project, "flush.lock"):
            plan = _evaluate(project)
            if plan["state"] != "pending":
                return plan
            path = _factory_path(project)
            old_text = path.read_text(encoding="utf-8")
            old_data = tomllib.loads(old_text)
            new_text = plan["text"]
            _measure(old_text, old_data, new_text, plan["lines"])
            write_via_tmp(path, new_text.encode("utf-8"))
            return _result("applied", plan["lines"], new_text, "")
    except StoreBusy:
        return _result("refused", [], "", "the flush lock is busy; try again shortly")
    except _Refused as exc:
        return _result("refused", exc.lines, exc.text, exc.message)
    except StoreError as exc:
        return _result("refused", [], "", str(exc))
    except (tomllib.TOMLDecodeError, OSError, ValueError) as exc:
        return _result("refused", [], "", str(exc))


# ------------------------------------------------------------- evaluation ---


class _Refused(Exception):
    """One refusal: its message, the lines gathered so far, the candidate."""

    def __init__(self, message: str, lines=None, text: str = ""):
        super().__init__(message)
        self.message = message
        self.lines = list(lines or [])
        self.text = text


def _result(state: str, lines, text: str, error: str) -> dict:
    return {"state": state, "lines": list(lines), "text": text, "error": error}


def _factory_path(project):
    return root_of(project) / ".factory" / "factory.toml"


def _evaluate(project) -> dict:
    """The plan: 3.3's refusal cases in table order, then the unset keys."""
    from ..config import SPECS, ConfigError, load as load_config
    from .decisions import spec_approved
    from .digests import spec_file_set

    if TOOLCHAIN_REL not in spec_file_set(project):
        return _result("none", [], "", "")
    toolchain_text = (root_of(project) / TOOLCHAIN_REL).read_text(encoding="utf-8")
    try:
        given = tomllib.loads(toolchain_text)
    except tomllib.TOMLDecodeError as exc:
        raise _Refused(f"{TOOLCHAIN_REL}: invalid TOML: {exc}") from exc
    _validate(given, SPECS)

    approved, reason = spec_approved(project)
    if not approved:
        return _result("not_approved", [], "", reason or "the specification is not approved")

    path = _factory_path(project)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise _Refused(f"{path}: cannot be read: {exc}") from exc
    try:
        config = load_config(path)
    except ConfigError as exc:
        raise _Refused(str(exc)) from exc
    data = getattr(config, "data", config)
    if (data.get("project") or {}).get("layout", "single") == "hub":
        raise _Refused("a hub layout is not built yet; set the keys of each member by hand")

    pending = _unset_lines(data, given)
    if not pending:
        return _result("current", [], "", "")
    return _result("pending", pending, _candidate(text, pending), "")


def _validate(given: dict, SPECS: dict) -> None:
    """D9: ``[commands]`` (the loader's keys, and ``env``, a table of
    strings) and ``[paths]`` (the loader's keys); ``[flags]`` is
    ``flags-core``'s and is skipped; any other top-level key refuses. The
    planned lines are :func:`_unset_lines`'s, over the keys that survive this
    check, so it gathers nothing itself."""
    for table in ("commands", "paths"):
        section = given.get(table)
        if section is None:
            continue
        if not isinstance(section, dict):
            raise _Refused(f"[{table}] must be a table")
        known = SPECS[table]
        for key, value in section.items():
            if table == "commands" and key == "env":
                if not isinstance(value, dict) or not all(
                    isinstance(item, str) for item in value.values()
                ):
                    raise _Refused("[commands.env] must be a table of strings")
                continue
            if key not in known:
                raise _Refused(f"[{table}].{key} is not a key of the project configuration")
            if table == "commands" and not isinstance(value, str):
                raise _Refused(f"[commands].{key} must be a string, got {value!r}")
            if table == "paths" and (
                not isinstance(value, list) or not all(isinstance(item, str) for item in value)
            ):
                raise _Refused(f"[paths].{key} must be a list of strings, got {value!r}")
    for key in given:
        if key not in ("commands", "paths", "flags"):
            raise _Refused(f"the toolchain file carries the top-level key {key!r}")


def _unset_lines(data: dict, given: dict) -> list[dict]:
    """The planned lines whose ``factory.toml`` value is unset (D9): absent
    or ``""`` for a command, absent or ``[]`` for a path class, and for an
    ``env`` key only absent — a person's empty env value is a set value, the
    loaded configuration already fills defaults over the other shapes. A
    value the toolchain leaves empty plans nothing, and a detected path class
    is set, never overridden."""
    pending: list[dict] = []
    commands = data.get("commands") or {}
    paths = data.get("paths") or {}
    env = commands.get("env") if isinstance(commands.get("env"), dict) else {}
    given_commands = given.get("commands") or {}
    given_env = (
        given_commands.get("env") if isinstance(given_commands.get("env"), dict) else {}
    )
    for key, value in given_commands.items():
        if key == "env":
            continue
        if isinstance(value, str) and value and str(commands.get(key, "")) == "":
            pending.append({"table": "commands", "key": key, "value": value})
    for key, value in given_env.items():
        if isinstance(value, str) and value and key not in env:
            pending.append({"table": "commands.env", "key": key, "value": value})
    for key, value in given.get("paths", {}).items():
        if isinstance(value, list) and value and not list(paths.get(key) or []):
            pending.append({"table": "paths", "key": key, "value": value})
    return pending


# -------------------------------------------------------------- placement ---

#: An unset line in a region: ``<key> = ""`` or ``<key> = []`` (5.4).


def _render_value(value) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(json.dumps(item, ensure_ascii=False) for item in value) + "]"
    return json.dumps(value, ensure_ascii=False)


def _unset_line_re(item: dict) -> re.Pattern:
    if item["table"] == "commands.env":
        # An env key is unset only when absent (D9): no line of it is ever
        # replaced, the value goes in after the region's last non-blank line.
        return re.compile(r"(?!)")
    return re.compile(
        rf"(?P<indent>\s*){re.escape(item['key'])}\s*=\s*(?:\"\"|\[\])\s*$"
    )


def _candidate(text: str, pending: list[dict]) -> str:
    """The new text with every planned key placed by 5.4's grammar: the value
    replaces an unset line's value; a key with no line goes after the
    region's last non-blank line; a missing table is appended."""
    rows = text.split("\n")
    appended: list[str] = []
    seen_heads: set[str] = set()
    for item in pending:
        head = f"[{item['table']}]"
        start = next((i for i, row in enumerate(rows) if row.strip() == head), None)
        if start is None:
            if head not in seen_heads:
                appended.extend(["", head])
                seen_heads.add(head)
            appended.append(f"{item['key']} = {_render_value(item['value'])}")
            continue
        rows = _place_one(rows, start, item)
    return "\n".join(rows + appended) if appended else "\n".join(rows)


def _place_one(rows: list[str], start: int, item: dict) -> list[str]:
    """One key into the region that opens at ``start``: a set value replaces
    the unset line; with no line of its key, it goes after the region's last
    non-blank line."""
    end = start + 1
    while end < len(rows) and not rows[end].startswith("["):
        end += 1
    pattern = _unset_line_re(item)
    last_non_blank = start
    for index in range(start + 1, end):
        if rows[index].strip():
            last_non_blank = index
        match = pattern.match(rows[index])
        if match:
            indent = match.group("indent")
            rows[index] = f"{indent}{item['key']} = {_render_value(item['value'])}"
            return rows
    indent = ""
    if rows[last_non_blank].strip():
        line = rows[last_non_blank]
        indent = line[: len(line) - len(line.lstrip())]
    rows.insert(last_non_blank + 1, f"{indent}{item['key']} = {_render_value(item['value'])}")
    return rows


# ------------------------------------------------------------ measurement ---


def _measure(old_text: str, old_data: dict, new_text: str, pending: list[dict]) -> None:
    """5.4's guarantee, measured: the new text parses, equals the old parse
    with exactly the planned keys set, passes the loader, and keeps every
    other old line in order."""
    from ..config import ConfigError, loads as load_config

    try:
        new_data = tomllib.loads(new_text)
    except tomllib.TOMLDecodeError as exc:
        raise _Refused(f"the placed text does not parse: {exc};{_BY_HAND}", pending, new_text)
    if new_data != _expected(old_data, pending):
        raise _Refused(
            "the placed text does not equal the old parse with exactly the planned keys set;"
            + _BY_HAND,
            pending,
            new_text,
        )
    try:
        load_config(new_text)
    except ConfigError as exc:
        raise _Refused(f"the placed text does not load: {exc};{_BY_HAND}", pending, new_text)
    _lines_kept(old_text, new_text, pending, new_text)


def _expected(old_data: dict, pending: list[dict]) -> dict:
    import copy

    expected = copy.deepcopy(old_data)
    for item in pending:
        parts = item["table"].split(".")
        target = expected
        for part in parts:
            target = target.setdefault(part, {})
        target[item["key"]] = item["value"]
    return expected


def _lines_kept(old_text: str, new_text: str, pending: list[dict], candidate: str) -> None:
    """Every old line other than the replaced unset lines — blank ones
    aside — appears in the new text, in order."""
    patterns = [_unset_line_re(item) for item in pending]
    kept = [
        line
        for line in old_text.split("\n")
        if line.strip() and not any(pattern.match(line) for pattern in patterns)
    ]
    position = 0
    rows = new_text.split("\n")
    for line in kept:
        found = next(
            (index for index in range(position, len(rows)) if rows[index] == line), None
        )
        if found is None:
            raise _Refused(
                "an old line of factory.toml is gone or out of order;" + _BY_HAND,
                pending,
                candidate,
            )
        position = found + 1
