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
    pending = _unset_lines(data, given)
    hub_groups = _entry_groups(data, given)
    from .. import hub as vh

    if not vh.is_hub(config) and hub_groups:
        raise _Refused("the toolchain file names [[repo]] entries; this project is not a hub")
    for group in hub_groups:
        for item in group["items"]:
            pending.append(dict(item, repo=group["name"]))
    if not pending:
        return _result("current", [], "", "")
    candidate = _candidate(text, _top_pending(pending))
    if hub_groups:
        candidate = _entry_candidate(candidate, hub_groups)
    return _result("pending", pending, candidate, "")


def _top_pending(pending: list[dict]) -> list[dict]:
    """The rows aimed at the top level, in their order."""
    return [item for item in pending if not item.get("repo")]


def _validate(given: dict, SPECS: dict) -> None:
    """D9: ``[commands]`` (the loader's keys, and ``env``, a table of
    strings) and ``[paths]`` (the loader's keys); ``[flags]`` is
    ``flags-core``'s and is skipped; any other top-level key refuses. The
    planned lines are :func:`_unset_lines`'s, over the keys that survive this
    check, so it gathers nothing itself."""
    for table in ("commands", "paths"):
        _check_table(table, given.get(table), SPECS)
    for planned in given.get("repo") or []:
        if not isinstance(planned, dict):
            raise _Refused("[[repo]] of the toolchain file must be a table")
        name = planned.get("name")
        if not isinstance(name, str) or not name:
            raise _Refused("[[repo]] of the toolchain file needs a name")
        for table in ("commands", "paths"):
            _check_table(table, planned.get(table), SPECS)
    for key in given:
        if key not in ("commands", "paths", "flags", "repo"):
            raise _Refused(f"the toolchain file carries the top-level key {key!r}")


def _check_table(table: str, section, SPECS: dict) -> None:
    """D9's shapes of one planned table, top level or ``[[repo]]`` entry."""
    if section is None:
        return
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


def _entry_groups(data: dict, given: dict) -> list[dict]:
    """The hub's planned entries (3.9): each ``[[repo]]`` table of the
    toolchain file against its entry of the configuration, the unset keys
    measured as the top level's. ``[{"name", "items"}]``, one group an
    entry with plans; an entry named by no ``[[repo]]`` table of the
    configuration is a refusal."""
    planned_entries = given.get("repo") or []
    if not planned_entries:
        return []
    entries = [row for row in (data.get("repo") or []) if isinstance(row, dict)]
    groups = []
    for planned in planned_entries:
        name = planned.get("name", "")
        entry = next((row for row in entries if str(row.get("name", "")) == name), None)
        if entry is None:
            raise _Refused(f"[[repo]] of the toolchain file names no entry {name!r}")
        items: list[dict] = []
        commands = entry.get("commands") or {}
        paths = entry.get("paths") or {}
        given_commands = planned.get("commands") or {}
        given_env = (
            given_commands.get("env") if isinstance(given_commands.get("env"), dict) else {}
        )
        for key, value in given_commands.items():
            if key == "env":
                continue
            if isinstance(value, str) and value and str(commands.get(key, "")) == "":
                items.append({"table": "commands", "key": key, "value": value})
        for key, value in given_env.items():
            env = commands.get("env") if isinstance(commands.get("env"), dict) else {}
            if isinstance(value, str) and value and key not in env:
                items.append({"table": "commands.env", "key": key, "value": value})
        for key, value in (planned.get("paths") or {}).items():
            if isinstance(value, list) and value and not list(paths.get(key) or []):
                items.append({"table": "paths", "key": key, "value": value})
        if items:
            groups.append({"name": name, "items": items})
    return groups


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


# --------------------------------------------------- placement in an entry ---

_HEADS = ("[commands]", "[paths]", "[flags]", "[repo]")


def _entry_region(rows: list[str], name: str) -> tuple[int, int] | None:
    """The ``(start, end)`` rows of the ``[[repo]]`` entry whose ``name``
    line matches; ``end`` is the next ``[[repo]]`` or top-level table head,
    past the entry's own ``[repo.<section>]`` sub-tables (WR-hub-state-18)."""
    start = None
    for index, row in enumerate(rows):
        stripped = row.strip()
        if stripped == "[[repo]]":
            if start is not None and _region_name(rows[start:index]) == name:
                return start, index
            start = index
            continue
        if start is None or not stripped.startswith("["):
            continue
        if stripped.startswith("[repo."):
            continue  # a sub-table of the entry: inside its region
        if _region_name(rows[start:index]) == name:
            return start, index
        start = None  # the entry's region ended unmatched at this head
    if start is not None and _region_name(rows[start:]) == name:
        return start, len(rows)
    return None


def _region_name(rows: list[str]) -> str:
    import json as _json

    for row in rows:
        matched = re.match(r'\s*name\s*=\s*("(?:[^"\\]|\\.)*")', row)
        if matched:
            try:
                return str(_json.loads(matched.group(1)))
            except Exception:
                continue
    return ""


def _split_inline(inner: str) -> list[str]:
    """The top-level ``k = v`` parts of an inline table's interior."""
    parts: list[str] = []
    depth = 0
    quote = ""
    buf: list[str] = []
    for ch in inner:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = ""
            continue
        if ch in "\"'":
            quote = ch
            buf.append(ch)
            continue
        if ch in "{[(":
            depth += 1
            buf.append(ch)
            continue
        if ch in "}]":
            depth -= 1
            buf.append(ch)
            continue
        if ch == "(":
            depth += 1
            buf.append(ch)
            continue
        if ch == ")" and depth:
            depth -= 1
            buf.append(ch)
            continue
        if ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    if "".join(buf).strip():
        parts.append("".join(buf))
    return parts


def _inline_set(line: str, key: str, value) -> str:
    """The inline table of ``line`` with ``key`` set to ``value``."""
    head, _, tail = line.partition("{")
    inner, _, _sep = tail.rpartition("}")
    parts = [part for part in (one.strip() for one in _split_inline(inner)) if part]
    kept = []
    for part in parts:
        part_key = part.split("=", 1)[0].strip()
        if part_key != key:
            kept.append(part)
    kept.append(f"{key} = {_render_value(value)}")
    indent = line[: len(line) - len(line.lstrip())]
    glue = ", ".join(kept)
    name = head.strip()
    return f"{indent}{name} {{ {glue} }}"


def _entry_place(rows: list[str], start: int, end: int, item: dict) -> list[str]:
    """One key into the entry's block: an unset inline key's value replaced,
    a new key into the section's inline table, or a new inline table line
    after the block's last non-blank line (5.4's rule, inside the entry)."""
    section, _, sub = item["table"].partition(".")
    if sub == "env":
        return _entry_place_env(rows, start, end, item)
    key = item["key"]
    pattern = _unset_line_re(item)
    inline_last = None
    header_last = None
    last_non_blank = start
    for index in range(start + 1, end):
        row = rows[index]
        stripped = row.strip()
        if stripped:
            last_non_blank = index
        if stripped == f"[repo.{section}]" and header_last is None:
            header_last = index
        if stripped.startswith("[") and index > start:
            continue
        if re.match(rf"\s*{re.escape(section)}\s*=\s*\{{", row):
            inline_last = index
        if pattern.match(row):
            indent = pattern.match(row).group("indent")
            rows[index] = f"{indent}{key} = {_render_value(item['value'])}"
            return rows
    if header_last is not None:
        after = header_last + 1
        while after < end and not rows[after].strip():
            after += 1
        rows.insert(after, f"{key} = {_render_value(item['value'])}")
        return rows
    if inline_last is not None:
        rows[inline_last] = _inline_set(rows[inline_last], key, item["value"])
        return rows
    line = rows[last_non_blank]
    indent = line[: len(line) - len(line.lstrip())]
    rows.insert(
        last_non_blank + 1,
        f"{indent}{section} = {{ {key} = {_render_value(item['value'])} }}",
    )
    return rows


def _entry_place_env(rows: list[str], start: int, end: int, item: dict) -> list[str]:
    """One ``commands.env`` key inside the entry: the unset key replaced
    under ``[repo.commands.env]``, a key into the env inline of
    ``[repo.commands]`` or of the entry's inline ``commands`` table."""
    key = item["key"]
    for index in range(start + 1, end):
        if rows[index].strip() == "[repo.commands.env]":
            matched = _unset_line_re(item).match(rows[index + 1]) if index + 1 < end else None
            if matched:
                indent = matched.group("indent")
                rows[index + 1] = f"{indent}{key} = {_render_value(item['value'])}"
                return rows
            rows.insert(index + 1, f"{key} = {_render_value(item['value'])}")
            return rows
    for index in range(start + 1, end):
        if rows[index].strip() == "[repo.commands]":
            rows.insert(index + 1, f"env = {{ {key} = {_render_value(item['value'])} }}")
            return rows
    for index in range(start + 1, end):
        if re.match(r"\s*commands\s*=\s*\{", rows[index]):
            rows[index] = _inline_env_set(rows[index], key, item["value"])
            return rows
    raise _Refused(
        f"the entry holds no [commands] to place {key!r} in; write the table by hand"
    )


def _inline_env_set(line: str, key: str, value) -> str:
    """The inline ``commands = { ... }`` line with ``key`` set in its
    ``env`` inline table."""
    head, _, tail = line.partition("{")
    inner, _, _sep = tail.rpartition("}")
    env_key = ""
    env_part = ""
    parts = []
    for one in _split_inline(inner):
        stripped = one.strip()
        if not stripped:
            continue
        name = stripped.split("=", 1)[0].strip()
        parts.append((name, stripped))
        if name == "env":
            env_key, env_part = name, stripped
    if env_key:
        inner_env = env_part.partition("{")[2].rpartition("}")[0]
        env_parts = [one.strip() for one in _split_inline(inner_env) if one.strip()]
        env_parts = [
            one for one in env_parts if one.split("=", 1)[0].strip() != key
        ]
        env_parts.append(f"{key} = {_render_value(value)}")
        new_env = "env = { " + ", ".join(env_parts) + " }"
        new_parts = [stripped for name, stripped in parts if name != "env"]
        new_parts.append(new_env)
    else:
        new_parts = [stripped for _name, stripped in parts]
        new_parts.append(f"env = {{ {key} = {_render_value(value)} }}")
    indent = line[: len(line) - len(line.lstrip())]
    glue = ", ".join(new_parts)
    return f"{indent}{head.strip()}{{ {glue} }}}}"




def _entry_candidate(text: str, groups: list[dict]) -> str:
    """The new text with every planned entry key placed in its entry's
    block: the inline table's unset key replaced, a key added to it, or the
    section's inline table added (5.4's grammar, inside ``[[repo]]``)."""
    rows = text.split("\n")
    for group in groups:
        for item in group["items"]:
            region = _entry_region(rows, group["name"])
            if region is None:
                raise _Refused(
                    f"[[repo]] of factory.toml names no entry {group['name']!r} to place"
                )
            start, end = region
            rows = _entry_place(rows, start, end, item)
    return "\n".join(rows)


# ------------------------------------------------------------ measurement ---


def _by_hand(pending: list[dict]) -> str:
    """The by-hand clause with the planned keys named (WR-hub-state-18)."""
    keys = ", ".join(
        (f"[[repo]] {p.get('repo')}: " if p.get("repo") else "")
        + f"[{p.get('table', '')}] {p.get('key', '')}"
        for p in pending
    )
    return f"{_BY_HAND} {keys}" if keys else _BY_HAND


def _measure(old_text: str, old_data: dict, new_text: str, pending: list[dict]) -> None:
    """5.4's guarantee, measured: the new text parses, equals the old parse
    with exactly the planned keys set, passes the loader, and keeps every
    other old line in order."""
    from ..config import ConfigError, loads as load_config

    try:
        new_data = tomllib.loads(new_text)
    except tomllib.TOMLDecodeError as exc:
        raise _Refused(f"the placed text does not parse: {exc};{_by_hand(pending)}", pending, new_text)
    if new_data != _expected(old_data, pending):
        raise _Refused(
            "the placed text does not equal the old parse with exactly the planned keys set;"
            + _by_hand(pending),
            pending,
            new_text,
        )
    try:
        load_config(new_text)
    except ConfigError as exc:
        raise _Refused(f"the placed text does not load: {exc};{_by_hand(pending)}", pending, new_text)
    _lines_kept(old_text, new_text, pending, new_text)


def _expected(old_data: dict, pending: list[dict]) -> dict:
    import copy

    expected = copy.deepcopy(old_data)
    for item in pending:
        repo = item.get("repo", "")
        if repo:
            entry = next(
                one for one in expected.get("repo", []) if one.get("name") == repo
            )
            target = entry
        else:
            target = expected
        for part in item["table"].split("."):
            target = target.setdefault(part, {})
        target[item["key"]] = item["value"]
    return expected


def _inline_rows(old_text: str, pending: list[dict], sections: list[str]) -> set[int]:
    """The old rows an entry's inline rewrite replaced: the section's inline
    line inside a group's entry, whose keys the placement sets (5.4's keep
    holds of every other line)."""
    rows = old_text.split("\n")
    exempt: set[int] = set()
    for name in sorted({item["repo"] for item in pending if item.get("repo")}):
        region = _entry_region(rows, name)
        if region is None:
            continue
        start, end = region
        for index in range(start + 1, end):
            if any(
                re.match(rf"\s*{re.escape(section)}\s*=\s*\{{", rows[index])
                for section in sections
            ):
                exempt.add(index)
    return exempt


def _lines_kept(old_text: str, new_text: str, pending: list[dict], candidate: str) -> None:
    """Every old line other than the replaced unset lines — blank ones
    aside — appears in the new text, in order."""
    patterns = [_unset_line_re(item) for item in pending if not item.get("repo")]
    inline_sections = sorted(
        {item["table"].split(".")[0] for item in pending if item.get("repo")}
    )
    exempt = _inline_rows(old_text, pending, inline_sections)
    kept = [
        line
        for index, line in enumerate(old_text.split("\n"))
        if line.strip() and index not in exempt
        and not any(pattern.match(line) for pattern in patterns)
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
