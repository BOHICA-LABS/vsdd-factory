"""The gate-guard rule ([[rule:gate-guard]]; plan
``rewrite/plans/widen/wave-1/gate-guard.md``).

Protects the gates themselves. On ``Edit``, ``Write`` and ``MultiEdit`` it
blocks a write into the installed plugin (when that lies outside the
project), into the runner's own directory, and to a Claude Code settings file
whose result switches the gates off. On ``Bash`` it holds a ``tool_only`` row
to one plain ``vsdd`` call and refuses person-only subcommands, ``vsdd``
subcommands the caller's row does not grant, a ``VSDD_*`` assignment, a
direct run of the plugin's Python, the word pairs of a ``claude`` call the
rule refuses, and shell writes to those same three places.

On Bash the rule is an early block that passes what it cannot read (decision
D3; question 9 of the wave's list, taken), except for a ``tool_only`` row,
where passing is the grant and all outside the plain call is refused. The
subcommand decision is decided by :func:`decide_tool_call`, the wave's one
reader of a ``vsdd`` call (promise P12), on the wall table's ``[callers]``
groups and the person-only list below.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping

from ..hooks import caller, policy, shell, writes
from ..hooks.model import Block, ContextUnavailable

__all__ = [
    "CODES",
    "Decision",
    "HUMAN_ONLY",
    "PLUGIN_NAME",
    "PLUGIN_ROOT",
    "SELFTEST_CASES",
    "ToolCall",
    "carries",
    "decide_tool_call",
    "is_tool_program",
    "longest_entry",
    "tool_call",
]


#: The person-only subcommands, refused for every caller including the main
#: session's model. One entry a line here and in [[table:callers]], whose
#: design copy a test holds equal to this tuple (D1: the list's home).
HUMAN_ONLY: tuple[str, ...] = (
    "decide",
    "config set",
    "cycle close",
    "lock release --force",
    "init --fresh",
    "import",
    "obs up --adopt",
    "claim take",
)

#: The plugin's name, as the manifest carries it, and the folder the hooks
#: run from: the hook core's objects under this module's names (GG-5 part 1;
#: finding WB-gate-guard-4 — one home in ``hooks/caller.py``, the rule
#: reimports them instead of spelling its own). The reader of a ``vsdd``
#: call (``tool_call`` below) joins them in the core when HC-2 lands.
PLUGIN_NAME = caller.PLUGIN_NAME

PLUGIN_ROOT: Path = caller.PLUGIN_ROOT

#: The block codes of this rule, in the order blocks are returned.
CODES: tuple[str, ...] = (
    "tool_only",
    "person_only",
    "not_granted",
    "not_alone",
    "vsdd_variable",
    "tool_bypass",
    "claude_cli",
    "plugin_write",
    "runner_write",
    "settings_disables",
    "settings_unmeasured",
)

#: The selftest case ``vsdd hooks selftest`` runs (session-rules 3.6): main's
#: Bash call of a person-only subcommand, blocked ``person_only``.
SELFTEST_CASES: tuple[dict, ...] = (
    {
        "code": "person_only",
        "payload": {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "session_id": "selftest",
            "cwd": "{root}",
            "permission_mode": "default",
            "tool_input": {"command": "vsdd decide D-1 yes"},
        },
    },
)

#: The ``Instead:`` line of each code (3.3), verbatim.
_FIX_LINES = {
    "person_only": "Ask the person to run it themselves.",
    "not_granted": "",
    # tool_only's quoting words are held verbatim by
    # tests/unit/test_co_final_product_408_round.py (WR-agents-product-F1-1,
    # widened to the whole bare-word set by co-final-product-408-C1-1).
    "tool_only": (
        "Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a "
        "space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in "
        "single quotes (a double-quoted argument is refused); no cd, pipe or "
        "redirect."
    ),
    "vsdd_variable": "Run it without that assignment.",
    "tool_bypass": "Call the tool by name: vsdd <subcommand>.",
    "claude_cli": "Tell the person what you wanted to change.",
    "plugin_write": (
        "The factory's own code is changed by its maintainers in the plugin's "
        "repository and reaches a project by a release: tell the person what "
        "failed and stop."
    ),
    "runner_write": "Only the runner writes these records.",
    "settings_disables": "Write the file without that change.",
    "settings_unmeasured": "Write the whole file with the Write tool, as valid JSON.",
}

_CASE_FOLD = sys.platform == "darwin"


# --- the reader of a vsdd call (3.2; promise P12) -------------------------------


@dataclass(frozen=True)
class ToolCall:
    """The read shape of one ``vsdd`` segment: its subcommand words, its long
    flags cut at ``=``, the option of a call with no words, and whether an
    argument the reader cannot read stood in the call."""

    words: tuple[str, ...]
    flags: tuple[str, ...]
    option: str
    cut: bool


@dataclass(frozen=True)
class Decision:
    """The verdict on one :class:`ToolCall` against one wall row."""

    verdict: str
    entry: str
    groups: tuple[str, ...]


#: "The program is the tool" (GG-5 part 1; finding WB-gate-guard-4): the
#: hook core's one home, this module's name an alias of the same function
#: under the rule's own name — the cross test with hook-core holds the
#: identity, and a second spelling of the basename rule here is the break.
is_tool_program = caller.is_tool_program


#: The marks of an argument the reader cannot read: an expansion or a glob,
#: or a leading tilde, whose expansion the parse does not follow.
_UNREADABLE = ("$", "`", "*", "?", "[")


def _word_readable(word: str) -> bool:
    """Whether the word can be read as typed: no expansion or glob mark, and
    no leading tilde, whose expansion the parse does not follow
    (fix-gate-guard-blocks-r2-C2-2)."""
    return not any(mark in word for mark in _UNREADABLE) and not word.startswith("~")


def tool_call(segment: shell.Segment) -> ToolCall | None:
    """Read one segment as a ``vsdd`` call. ``None`` only when the segment's
    program is not the tool; an opaque segment is read the same way. A
    leading ``-C <dir>`` is dropped. ``words`` end before the first unreadable
    argument, which sets ``cut``."""
    if not is_tool_program(segment.program):
        return None
    args = list(segment.args)
    if len(args) >= 2 and args[0] == "-C":
        args = args[2:]
    elif args and args[0].startswith("-C") and len(args[0]) > 2:
        args = args[1:]

    words: list[str] = []
    flags: list[str] = []
    cut = False
    past_words = False
    first_argument = args[0] if args else ""
    for arg in args:
        readable = _word_readable(arg)
        if not past_words:
            # the words end at the first argument that starts with '-' or
            # cannot be read, which sets cut (3.2)
            if readable and not arg.startswith("-"):
                words.append(arg)
                continue
            past_words = True
        if not arg.startswith("--"):
            if not readable:
                cut = True
            continue
        # a later argument that starts with -- adds its part before '=' to
        # the flags when that part can be read; otherwise it sets cut and
        # adds nothing (3.2). An unreadable value cuts the reading too, the
        # flag itself kept.
        head = arg.split("=", 1)[0]
        if any(mark in head for mark in _UNREADABLE):
            cut = True
            continue
        flags.append(head)
        if not readable:
            cut = True

    option = ""
    if not words and not cut and first_argument:
        option = first_argument.split("=", 1)[0]
    return ToolCall(tuple(words), tuple(flags), option, cut)


def carries(call: ToolCall, flag: str) -> bool:
    """Whether the call carries the entry's flag: one of its flags, three
    characters or longer, is a prefix of it — the abbreviation of D2."""
    return any(len(own) >= 3 and flag.startswith(own) for own in call.flags)


def longest_entry(call: ToolCall, entries: Iterable[str]) -> str | None:
    """The longest entry of ``entries`` that matches the call (D2), or
    ``None``. An entry's length is its token count."""
    best: str | None = None
    best_len = -1
    for text in entries:
        if not _entry_matches(_parse_entry(text), call):
            continue
        length = _entry_length(text)
        if length > best_len:
            best, best_len = text, length
    return best


@dataclass(frozen=True)
class _Entry:
    """One entry of a group or of the person-only list: words, then at most
    one flag spelled with a leading dash."""

    words: tuple[str, ...]
    flag: str


def _parse_entry(text: str) -> _Entry:
    words: list[str] = []
    flag = ""
    for token in text.split(" "):
        if not token:
            continue
        if token.startswith("-"):
            flag = token
            break  # an entry is words, then at most one flag
        words.append(token)
    return _Entry(tuple(words), flag)


def _entry_matches(entry: _Entry, call: ToolCall) -> bool:
    """D2: the entry's words are a prefix of the call's and the call carries
    its flag, if any; an entry with no words matches only a call with no
    words whose option equals it."""
    if not entry.words:
        return bool(call.option) and call.option == entry.flag
    if len(call.words) < len(entry.words):
        return False
    if call.words[: len(entry.words)] != entry.words:
        return False
    return not entry.flag or carries(call, entry.flag)


def _entry_length(text: str) -> int:
    return len([token for token in text.split(" ") if token])


# --- the decision ----------------------------------------------------------------


def decide_tool_call(call: ToolCall, row: policy.PolicyRow, walls: Mapping) -> Decision:
    """One decision from D2. Raises :class:`policy.PolicyInvalid` (a wall
    table or row that does not validate, 5.1) and nothing else."""
    callers = _callers_table(walls)
    held = _held_groups(row, callers)
    every = _every_entry(callers)
    human_entries = [(text, _parse_entry(text)) for text in HUMAN_ONLY]

    if not call.words and not call.flags and not call.option and not call.cut:
        return Decision("none", "", ())

    if call.cut:
        # an entry of [callers] or HUMAN_ONLY has more words than were read
        # and begins with them
        for _text, entry in every + human_entries:
            if len(entry.words) > len(call.words) and (
                entry.words[: len(call.words)] == call.words
            ):
                return Decision("unreadable", "", ())

    human = [
        (text, _parse_entry(text))
        for text in HUMAN_ONLY
        if _entry_matches(_parse_entry(text), call)
    ]
    if human:
        best_text, _parsed = max(human, key=lambda pair: _entry_length(pair[0]))
        longer_callers = any(
            _entry_length(text) > _entry_length(best_text)
            and _entry_matches(_parse_entry(text), call)
            for text, _entry in every
        )
        if not longer_callers:
            return Decision("person_only", best_text, ())

    restricted = {
        entry.flag
        for text, entry in every
        if entry.flag and _entry_matches(entry, call)
    }
    granting: list[str] = []
    best_grant: str | None = None
    best_grant_len = -1
    for group in held:
        grants_group = False
        for text, _parsed in callers.get(group, ()):
            entry = _parse_entry(text)
            if not _entry_matches(entry, call):
                continue
            if restricted - {entry.flag}:
                continue  # the entry does not name every restricted flag
            grants_group = True
            length = _entry_length(text)
            if length > best_grant_len:
                best_grant, best_grant_len = text, length
        if grants_group:
            granting.append(group)
    if granting:
        return Decision("granted", best_grant or "", tuple(granting))

    group_entries = [text for group in held for text, _parsed in callers.get(group, ())]
    best_match = longest_entry(call, group_entries)
    return Decision("not_granted", best_match or "", ())


def _callers_table(walls: Mapping) -> dict[str, list[tuple[str, _Entry]]]:
    """The validated ``[callers]`` table: group name to its ``(text, parsed)``
    entries. A fault raises :class:`policy.PolicyInvalid` naming the key."""
    callers = walls.get("callers") if isinstance(walls, Mapping) else None
    if not isinstance(callers, Mapping):
        raise policy.PolicyInvalid("the wall table has no [callers] table")
    parsed: dict[str, list[tuple[str, _Entry]]] = {}
    for group, entries in callers.items():
        if not isinstance(entries, list):
            raise policy.PolicyInvalid(
                f"the [callers] group {group} is no list of strings"
            )
        valid: list[tuple[str, _Entry]] = []
        for text in entries:
            if not isinstance(text, str) or not text:
                raise policy.PolicyInvalid(
                    f"the [callers] group {group} holds an entry that is not "
                    "a non-empty string"
                )
            valid.append((text, _parse_entry(text)))
        parsed[group] = valid
    return parsed


def _held_groups(row: policy.PolicyRow, callers: Mapping) -> list[str]:
    """The groups the row holds, in row order: its ``vsdd`` key, or the read
    group when the key is absent."""
    held = row.get("vsdd")
    if held is None:
        held = ["read"]
    if not isinstance(held, list) or any(not isinstance(name, str) for name in held):
        raise policy.PolicyInvalid(
            f"the wall row {row.name} has a vsdd key that is no list of strings"
        )
    for name in held:
        if name not in callers:
            raise policy.PolicyInvalid(
                f"the wall row {row.name} names the vsdd group {name}, which "
                "the [callers] table does not define"
            )
    return held


def _every_entry(callers: Mapping) -> list[tuple[str, _Entry]]:
    return [pair for group in callers for pair in callers[group]]


# --- the rule ----------------------------------------------------------------------


def check(ctx, cfg) -> list[Block] | None:
    """The rule's one entry point. Returns one block per code at most, in
    :data:`CODES` order; a ``tool_only`` block is returned alone; ``None``
    when nothing blocks."""
    if ctx.tool == "Bash":
        return _bash(ctx)
    if ctx.tool in ("Edit", "Write", "MultiEdit"):
        return _file_tool(ctx)
    return None


def _ordered(blocks: Mapping[str, Block]) -> list[Block] | None:
    out = [blocks[code] for code in CODES if code in blocks]
    return out or None


# --- file tools ----------------------------------------------------------------------


def _file_tool(ctx) -> list[Block] | None:
    """The file-tool half: the path is tested first (the wave's cost rule).
    A file tool reads no policy table, so a broken wall table still judges
    the path (5.1)."""
    target = ctx.target_literal
    if target is None:
        return None  # a file tool with no path: nothing runs or is written
    blocks: dict[str, Block] = {}
    target_forms = _form_strings(target)

    for label, place_forms, place in _plugin_places(ctx):
        if any(
            _under(target_form, place_form)
            for target_form in target_forms
            for place_form in place_forms
        ):
            blocks["plugin_write"] = Block(
                "plugin_write",
                f"{target} is in {label} ({place}); the agent cannot change "
                "the gates' own code and tables.",
                _FIX_LINES["plugin_write"],
            )
            break

    if "plugin_write" not in blocks:
        runner_forms = _runner_form_strings(ctx, target)
        if runner_forms and any(
            _under(target_form, runner_form)
            for target_form in target_forms
            for runner_form in runner_forms
        ):
            blocks["runner_write"] = Block(
                "runner_write",
                f"{target} is in the runner's own store; the runner writes its "
                "markers and records, and a write here can hide a call from "
                "the record.",
                _FIX_LINES["runner_write"],
            )

    settings = _settings_block(ctx, target)
    if settings is not None:
        blocks[settings.code] = settings
    return _ordered(blocks)


def _settings_block(ctx, target) -> Block | None:
    """The settings-file verdict for one file tool (D6): the refused key, or
    ``settings_unmeasured``, or ``None``."""
    if not _is_settings_file(Path(target), ctx.env):
        return None
    result = _settings_result(ctx, target)
    if isinstance(result, Block):
        return result
    return _settings_fault(result, target, ctx)


def _settings_result(ctx, target):
    """The result text of the write: ``content`` for Write, the built
    ``new_content`` for Edit and MultiEdit. A fault comes back as the
    ``settings_unmeasured`` block."""
    if ctx.tool == "Write":
        content = ctx.tool_input.get("content")
        if not isinstance(content, str):
            return _unmeasured(target, "the write carries no content string")
        return content
    try:
        content = ctx.new_content
    except ContextUnavailable as exc:
        return _unmeasured(target, f"the content of the edit cannot be read ({exc})")
    if not isinstance(content, str):
        return _unmeasured(target, "the content of the edit cannot be read")
    return content


def _unmeasured(target, why: str) -> Block:
    return Block(
        "settings_unmeasured",
        f"{target}: {why}; a settings write that cannot be measured may "
        "switch the hooks off for the next session.",
        _FIX_LINES["settings_unmeasured"],
    )


def _settings_fault(result: str, target, ctx) -> Block | None:
    """The first refused key of the result (D6). The result is a str here."""
    try:
        document = json.loads(result)
    except ValueError:
        return _unmeasured(target, "the result of the write is not valid JSON")
    if not isinstance(document, dict):
        return _unmeasured(target, "the result of the write is not a JSON object")

    if "disableAllHooks" in document and document["disableAllHooks"] is not False:
        return _disables(
            target,
            f"disableAllHooks set to {document['disableAllHooks']!r} would "
            "switch every hook, the gates included, off for the next session",
        )
    enabled_plugins = document.get("enabledPlugins")
    if enabled_plugins is not None and not isinstance(enabled_plugins, dict):
        return _unmeasured(target, "enabledPlugins is not a table")
    env = document.get("env")
    if env is not None and not isinstance(env, dict):
        return _unmeasured(target, "env is not a table")

    for key, value in (enabled_plugins or {}).items():
        if not isinstance(key, str):
            continue
        if key.split("@", 1)[0] == PLUGIN_NAME and value is not True:
            return _disables(
                target,
                f"enabledPlugins[{key!r}] set to {value!r} disables this "
                "plugin for the next session",
            )
    if isinstance(env, dict):
        for key in env:
            if isinstance(key, str) and key.startswith("VSDD_"):
                return _disables(
                    target,
                    f"env[{key!r}] would plant a VSDD_* variable in every "
                    "session, bending the hooks' own switches",
                )

    on_disk = _disk_enabled_keys(Path(target))
    if on_disk is None:
        # The disk file cannot be read: the write is measurable only when the
        # result enables the plugin itself, so nothing can be silently lost.
        if not _result_enables_plugin(enabled_plugins):
            return _unmeasured(
                target,
                "the settings file on disk cannot be read, so a dropped "
                "plugin entry cannot be ruled out",
            )
        return None
    dropped = on_disk - _result_enabled_keys(enabled_plugins)
    if dropped:
        return _disables(
            target,
            "the write drops this plugin's enabled entry ("
            + ", ".join(sorted(dropped))
            + ") from enabledPlugins",
        )
    return None


def _disables(target, why: str) -> Block:
    return Block(
        "settings_disables",
        f"{target}: {why}.",
        _FIX_LINES["settings_disables"],
    )


def _disk_enabled_keys(target: Path) -> set[str] | None:
    """The full ``enabledPlugins`` keys of the plugin the disk file enables,
    or ``None`` when it cannot be read. Both forms of the path are tried. A
    file that is not there is read: it enabled nothing. The whole key counts:
    a true ``vsdd-factory@real`` is not kept alive by enabling
    ``vsdd-factory@other``."""
    for form in _form_strings(target):
        try:
            document = json.loads(Path(form).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return set()
        except (OSError, ValueError):
            continue
        if not isinstance(document, dict):
            return set()
        plugins = document.get("enabledPlugins")
        if not isinstance(plugins, dict):
            return set()
        return _enabled_plugin_keys(plugins)
    return None


def _enabled_plugin_keys(plugins: dict) -> set[str]:
    """The full keys whose value is true and whose part before ``@`` is the
    plugin's name."""
    return {
        key
        for key, value in plugins.items()
        if isinstance(key, str)
        and value is True
        and key.split("@", 1)[0] == PLUGIN_NAME
    }


def _result_enables_plugin(enabled_plugins) -> bool:
    if not isinstance(enabled_plugins, dict):
        return False
    return any(
        isinstance(key, str)
        and key.split("@", 1)[0] == PLUGIN_NAME
        and enabled_plugins[key] is True
        for key in enabled_plugins
    )


def _result_enabled_keys(enabled_plugins) -> set[str]:
    if not isinstance(enabled_plugins, dict):
        return set()
    return _enabled_plugin_keys(enabled_plugins)


def _is_settings_file(path: Path, env: Mapping[str, str]) -> bool:
    """D6's file list, names case-folded, in either form of the path:
    ``settings.json`` or ``settings.local.json`` in a ``.claude`` directory
    or directly in ``$CLAUDE_CONFIG_DIR``, or ``managed-settings.json``
    anywhere."""
    return any(
        _is_settings_file_form(form, env) for form in _form_strings(str(path))
    )


def _is_settings_file_form(form: str, env: Mapping[str, str]) -> bool:
    """The file list judged on one form of the path."""
    name = os.path.basename(form).casefold()
    if name == "managed-settings.json":
        return True
    if name not in ("settings.json", "settings.local.json"):
        return False
    parent = os.path.dirname(form)
    if os.path.basename(parent).casefold() == ".claude":
        return True
    config_dir = env.get("CLAUDE_CONFIG_DIR") or ""
    if config_dir:
        return _same_path(os.path.abspath(config_dir), parent)
    return False


# --- Bash ------------------------------------------------------------------------


#: The programs whose argument may assign a variable aloud (5.4, row 3).
_EXPORT_PROGRAMS = ("export", "declare", "typeset", "readonly", "local")

#: The Python spellings D5's path resolution recognises.
_PYTHON_PROGRAMS = re.compile(r"^(?:python|python3(?:\.\d+)?|pypy3)$")

#: The programs whose ``-m``/``-c`` arguments the bypass reader reads (D5).
_MODULE_PROGRAMS = ("python", "python3", "pypy3", "uv", "uvx")

#: The import a ``-c`` code may carry (D5).
_IMPORT_CODE_RE = re.compile(r"(?:^|[;\s])(?:import|from)\s+vsdd(?:[.\s;,]|$)")

#: The three entry leaves of the plugin's ``py/`` tree (D5): the protected
#: files every argument position is read for.
_ENTRY_LEAVES = (("py", "cli.py"), ("py", "hook.py"), ("py", "launch.sh"))

#: The ``uv`` options whose value is consumed before the program word after
#: ``run`` is read (``uv run --help``).
_UV_VALUE_OPTIONS = frozenset({
    "allow-insecure-host", "cache-dir", "color", "config-file", "config-setting",
    "config-settings-package", "default-index", "directory", "env-file",
    "exclude-newer", "exclude-newer-package", "extra", "extra-index-url",
    "find-links", "fork-strategy", "group", "index", "index-strategy",
    "index-url", "keyring-provider", "link-mode", "no-binary-package",
    "no-build-isolation-package", "no-build-package", "no-editable-package",
    "no-extra", "no-group", "no-sources-package", "only-group", "package",
    "prerelease", "prerelease-package", "project", "python", "python-platform",
    "refresh-package", "reinstall-package", "resolution", "upgrade-group",
    "upgrade-package", "with", "with-editable", "with-requirements",
})

#: The ``uv run`` options with their short spellings added (``uv run
#: --help``): ``-w`` ``--with``, ``-i`` ``--index``, ``-f`` ``--find-links``,
#: ``-P`` ``--package``, ``-C`` ``--config-setting`` and ``-p``
#: ``--python``.
_UV_VALUE_OPTIONS_WITH_SHORT = frozenset(_UV_VALUE_OPTIONS | {"p", "w", "i", "f", "P", "C"})

#: The ``uvx`` (and ``uv tool run``) options whose value is consumed before
#: the program word is read: ``uv run``'s value options, short spellings
#: included, plus what ``uv tool run --help`` adds over it — ``--from``,
#: ``--constraints``, ``--build-constraints``, ``--overrides`` and
#: ``--torch-backend``, with the shorts ``-c`` and ``-b``.
_UVX_VALUE_OPTIONS_WITH_SHORT = frozenset(
    _UV_VALUE_OPTIONS_WITH_SHORT
    | {"from", "constraints", "build-constraints", "overrides", "torch-backend", "c", "b"}
)

#: The options of a Python whose separate value is consumed before the
#: script operand is read (``python3 --help``).
_PYTHON_VALUE_OPTIONS = frozenset({"-W", "-X", "--check-hash-based-pycs"})

#: Their short letters, the value letters of a Python's short groups:
#: ``-W``, ``-X``, bundled behind a value-less flag (``-bW module``,
#: ``-IX importtime``). Derived, so a letter added to the table above is
#: walked without a second edit.
_PYTHON_VALUE_SHORTS = frozenset(
    option[1] for option in _PYTHON_VALUE_OPTIONS if len(option) == 2
)

#: The options of a shell whose separate value is consumed before the script
#: operand is read (POSIX ``sh``, ``bash --help``).
_SHELL_VALUE_OPTIONS = frozenset({"-o", "-O", "+o", "+O", "--rcfile", "--init-file"})

#: The module spellings ``-m vsdd[.<x>]`` names, attached or apart.
_MODULE_RE = re.compile(r"^vsdd(?:\.[A-Za-z_]\w*)*$")

#: The bundled ``-c`` spelling of a Python: ``-c``, ``-ic``, ``-Ic``. Only
#: the flags that take no value may stand before the ``c`` — or before the
#: ``m`` of the three regexes below: a word whose first value letter is
#: ``W`` or ``X`` is that option with its value attached (``-Wmodule``,
#: ``-Xtracemalloc=5``), the value consumed, so the reading of the script
#: operand continues behind it (widen-gate-guard-r3-C2-1).
_BUNDLED_C_RE = re.compile(r"^-[bBdEhiIOPqRsSuvVx]*c$")

#: The bundled ``-c`` spelling of a shell, whose letters are not a Python's
#: (``-lc``, ``-ec``, ``-xc``, any letters): a shell takes options freely
#: around ``c``, so the class is every letter (widen-gate-guard-r4-C1-1).
_SHELL_BUNDLED_C_RE = re.compile(r"^-[A-Za-z]*c$")

#: The bundled ``-m`` spelling of a Python: ``-m``, ``-im``, ``-Im``.
_BUNDLED_M_RE = re.compile(r"^-[bBdEhiIOPqRsSuvVx]*m$")

#: The attached ``-m`` spelling, the module riding on the flag:
#: ``-mvsdd.cli``, ``-Imvsdd.cli``.
_ATTACHED_M_RE = re.compile(r"^-[bBdEhiIOPqRsSuvVx]*m(.+)$")

#: The attached ``-c`` spelling, the code riding on the flag: ``-cimport vsdd``.
_ATTACHED_C_RE = re.compile(r"^-[bBdEhiIOPqRsSuvVx]*c(.+)$")

#: The ``-m`` modules that run the script named after them (each prints
#: ``script`` in its usage), whose operand a file under ``py/vsdd/`` reaches:
#: ``python3 -m pdb <script>``.
_SCRIPT_RUNNING_MODULES = frozenset({"pdb", "profile", "cProfile", "trace"})


def _bash(ctx) -> list[Block] | None:
    row = ctx.row  # on Bash the rule reads the wall table; a fault is its crash
    tool_only = _tool_only_flag(row)
    command = ctx.command
    if tool_only:
        # Passing is the grant: everything outside one plain call is refused.
        if command is None or not caller.is_vsdd_call(command):
            return [
                Block(
                    "tool_only",
                    f"the {row.name} caller runs nothing but the tool: its "
                    "Bash call must be one plain vsdd call, alone on the "
                    "command line.",
                    _FIX_LINES["tool_only"],
                )
            ]
    if command is None:
        return None  # no string command: nothing runs
    blocks: dict[str, Block] = {}
    for segment in command.segments:
        _judge_segment(ctx, row, segment, blocks, descend=True)
        _judge_writes(ctx, segment, blocks)
    # The call-side judgments reach every segment the reader's walk gives
    # (ORCH-512): a subshell's interior, a group's, a ``$(...)`` or backtick
    # span, a ``<(...)`` and the deeper command strings, at every depth the
    # reader read, with the same grant check and the same person-only check
    # as a top-level segment. What the reader did not read passes (D39
    # question 9). Where the reader's two readings disagree it threads one
    # carrier whose interior is its own reading, quoting kept
    # (fix-shell-interior-quoting), and the walk takes that reading whole: a
    # mention inside quotes is one word of its segment and no segment of its
    # own, and a shell's quoted command string inside a subshell reaches the
    # rule as that shell's ``-c`` string. Without the carrier the command's
    # one reading is walked whole. Blocks are kept by code, so a judgment the
    # walk repeats is not a second block.
    second = shell.second_reading(command)
    walked = second if second is not None else command.segments
    for segment in shell.walk(walked):
        _judge_segment(ctx, row, segment, blocks, descend=False, walk_uv=True)
        _judge_writes(ctx, segment, blocks)
    if not tool_only and not caller.is_vsdd_call(command):
        judged = [*command.segments, *shell.walk(walked)]
        virtuals = _virtual_segments(judged)
        judged += virtuals
        # the shell string a uv runner starts is judged for not_alone as its
        # plain twin's walk is: whatever the guard judges for a program it
        # judges behind the runner (ORCH-1029; fix-gate-guard-blocks-C1-3)
        judged += [c for v in virtuals for c in shell.walk(v.inner or ())]
        _not_alone(ctx, row, judged, blocks)
    return _ordered(blocks)


def _tool_only_flag(row: policy.PolicyRow) -> bool:
    value = row.get("tool_only", False)
    if not isinstance(value, bool):
        raise policy.PolicyInvalid(
            f"the wall row {row.name} has a tool_only key that is no boolean"
        )
    return value


def _judge_segment(ctx, row, segment, blocks, descend: bool, walk_uv: bool = False) -> None:
    """The call-side judgments of one segment: the subcommand decision, the
    ``VSDD_*`` assignments, the plugin's Python, and ``claude``. ``walk_uv``
    makes the D8 reading of the shell a ``uv run`` or ``uvx`` segment runs
    for a walked segment too, which the reader gives no inner for (ORCH-512
    (2)). The program word behind a ``uv run``, ``uvx`` or ``uv tool run``
    runner's own options is judged as a segment of its own, the write check
    among its judgments (ORCH-1029)."""
    if is_tool_program(segment.program):
        call = tool_call(segment)
        if call is not None:
            decision = decide_tool_call(call, row, policy.tables().walls)
            _decision_blocks(decision, row, call, blocks)
    virtual = _uv_virtual_segment(segment)
    if virtual is not None:
        _judge_segment(ctx, row, virtual, blocks, descend=True)
        _judge_writes(ctx, virtual, blocks)
        # the interior the plain twin's walk judges (the shell string's own
        # segments) is judged here with it, writes included
        for child in shell.walk(virtual.inner or ()):
            _judge_segment(ctx, row, child, blocks, descend=False)
            _judge_writes(ctx, child, blocks)
    variable = _vsdd_assignment(segment)
    if variable is not None:
        blocks.setdefault(
            "vsdd_variable",
            Block(
                "vsdd_variable",
                f"{variable} is set in the command itself; the caller marker "
                "is the runner's to write, and a VSDD_* variable can bend the "
                "hooks' own switches.",
                _FIX_LINES["vsdd_variable"],
            ),
        )
    word = _names_tool_python(ctx, segment)
    if word:
        blocks.setdefault(
            "tool_bypass",
            Block(
                "tool_bypass",
                f"{word} reaches the tool's Python directly, so the checks on "
                "subcommands cannot see the call.",
                _FIX_LINES["tool_bypass"],
            ),
        )
    words = _claude_words(segment)
    if words:
        blocks.setdefault(
            "claude_cli",
            Block(
                "claude_cli",
                f"claude {' '.join(words)} is one of the word pairs of a "
                "claude call the rule refuses; the caller's Claude Code "
                "setup is not the agent's to manage.",
                _FIX_LINES["claude_cli"],
            ),
        )
    program = os.path.basename(segment.program) if segment.program else ""
    string = None
    walked = False
    if descend:
        if program in shell.HEREDOC_SHELL_READERS:
            string = shell.shell_command_string(list(segment.args))
        else:
            # D8's one level also for the shell that uv run or uvx runs
            string = _uv_shell_string(program, list(segment.args))
            walked = string is not None
    elif walk_uv:
        # A walked shell segment is not re-read — the reader's walk has spent
        # its depth there (D39 question 9), so a fourth -c level stays
        # unread — but a walked uv segment's shell string the reader gives
        # nothing of, and its parse is walked with the rest.
        string = _uv_shell_string(program, list(segment.args))
        walked = string is not None
    if string:
        inner = shell.parse(string, segment.where)
        found = shell.walk(inner.segments) if walked else inner.segments
        for child in found:
            _judge_segment(ctx, row, child, blocks, descend=False)


def _uv_virtual_segment(segment) -> shell.Segment | None:
    """The segment whose program is the word a ``uv run``, ``uvx`` or
    ``uv tool run`` runner's own options hand its words to (ORCH-1029, the
    ruling's reading): for ``uv run vsdd decide D-1 yes`` a segment
    ``vsdd decide D-1 yes``, judged with every judgment a top-level segment
    meets — the grant check, the person-only check, the ``VSDD_*`` check, the
    ``claude`` word pairs and the write check — each with the code its plain
    twin carries. ``None`` when the segment runs no runner or the runner's
    line starts no program word. The walk over the runner's own options is
    the one the rule has (:func:`_first_positional` over the value options of
    :func:`_uv_run_pool`): no second table of options is written. The words
    from the program word on are read as a command by the rule's one reader
    — the reader's own parse of those words, as the runner's shell string is
    read already — so a wrapper the guard unwraps for a plain segment is
    unwrapped behind the runner too and no second table of wrappers is
    written (ORCH-1196); a runner line whose words start no judged call
    answers as before, the parse of plain words being the segment the raw
    words built. Where the reader took the program word for an assignment
    or stripped it as a reserved word, the raw words are judged — the runner
    executes the word as it stands, and the parse never returns an empty
    reading (a fault is one opaque segment), so the read segment's first
    segment always stands (fix-gate-guard-blocks-r2-C1-2,
    fix-gate-guard-blocks-r2-C1-3)."""
    program = os.path.basename(segment.program) if segment.program else ""
    if program not in ("uv", "uvx"):
        return None
    opts, pool = _uv_run_pool(program, list(segment.args))
    if opts is None:
        return None
    word, rest = _first_positional(pool, opts)
    if word is None:
        return None
    words = shlex.join([word, *rest])
    parsed = shell.parse(words, segment.where).segments[0]
    if word in shell._RESERVED_WORDS or any(
            f"{key}={value}" == word for key, value in parsed.assignments):
        return shell.Segment(
            text="",
            joiner="",
            assignments=(),
            program=word,
            args=tuple(rest),
            redirects=(),
            where=segment.where,
            opaque=False,
            inner=None,
        )
    return parsed


def _virtual_segments(segments: list) -> list:
    """The segments behind a ``uv run``, ``uvx`` or ``uv tool run`` runner,
    to the depth the call-side walk follows them: a runner whose program word
    is itself a runner is followed, one walk and no second table (ORCH-1029;
    ORCH-1324), and a runner inside the shell string a collected virtual runs
    is followed the way :func:`_judge_segment` follows it there, so not_alone
    judges the segments the call side judges (the class of ORCH-1029,
    ORCH-1196 and ORCH-1324;
    fix-gate-guard-blocks-r3-C1-1)."""
    out = []
    for segment in segments:
        virtual = _uv_virtual_segment(segment)
        if virtual is not None:
            out.append(virtual)
            out.extend(_virtual_segments([virtual]))
            for child in shell.walk(virtual.inner or ()):
                out.extend(_virtual_segments([child]))
    return out


def _not_alone(ctx, row, judged: list, blocks) -> None:
    """One block a command that is not one plain call of the tool and of
    which a judged segment is a driver line the marker or the ask is owed to
    (ORCH-530 part (h); the asked driver lines since ORCH-1199, ``driver
    off`` needing no marker and spared) or a call whose plain form the runner
    would answer ``ask`` (ORCH-531): the caller's marker and the plugin's ask
    are given to one plain call only, so the joined line would run unmarked
    (the tool would refuse the driver line) or unasked (the approval would
    not be put to the person). The main session's alone: a ``tool_only`` row's
    joined command is refused ``tool_only`` and an agent's plain call the
    runner allows. A driver line is blocked only where the row grants it, as
    the ask half is (ORCH-530 (c)); the marker and the ask are not widened:
    the plain line keeps them as today. The remedy names the line as typed
    (:func:`shlex.join` of the segment's words, ORCH-530 (2)), so the line it
    names is one plain call; where a word of the segment cannot be read, it
    names the tool's subcommand words and says to run them with each
    argument written out as plain text, quoting no word it could not read
    (fix-gate-guard-blocks-C2-1, fix-gate-guard-blocks-r2-C1-4); the line it
    names is the tool's name and the call's words joined as a shell needs
    them (:func:`shlex.join`), so the words of the call survive the line's
    being typed (ORCH-1323)."""
    for segment in judged:
        call = tool_call(segment)
        if call is None or _is_help_call(segment, call):
            continue
        if call.words[:1] == ("driver",):
            granted = (
                call.words[:2] != ("driver", "off")
                and _plain_call_granted(call, row)
                and (_driver_needs_marker(call) or _asked_alone(ctx, row, call))
            )
        else:
            granted = _asked_alone(ctx, row, call)
        if not granted:
            continue
        if _segment_readable(segment):
            line = shlex.join([segment.program, *segment.args])
            remedy = (
                f"Run `{line}` as one Bash call that holds that line and "
                "nothing else, then the rest as its own call."
            )
        else:
            line = shlex.join(["vsdd", *call.words])
            remedy = (
                f"Run `{line}` with each argument written out as plain text "
                "(no `$`, backtick, glob or leading `~`) as one Bash call "
                "that holds that line and nothing else, then the rest as "
                "its own call."
            )
        blocks.setdefault(
            "not_alone",
            Block(
                "not_alone",
                f"{line} joined with the rest runs without the caller's "
                "marker and without the plugin's ask; both are given to one "
                "plain call of the tool only.",
                remedy,
            ),
        )


def _segment_readable(segment) -> bool:
    """Whether every word of the segment can be read as typed: no expansion,
    no glob and no leading tilde — the marks the reading of a call holds
    (fix-gate-guard-blocks-C2-1)."""
    return all(_word_readable(arg) for arg in (segment.program, *segment.args))


def _driver_needs_marker(call: ToolCall) -> bool:
    """The driver's lines the tool refuses without the caller's marker:
    ``driver on`` and ``driver pause`` with its id."""
    return call.words[:2] in (("driver", "on"), ("driver", "pause"))


def _plain_call_granted(call: ToolCall, row: policy.PolicyRow) -> bool:
    """Whether the gate's own decision for the call, made as one plain call,
    is granted to the caller's row (ORCH-530 (c)): a line the row does not
    grant keeps its own refusal alone, with no second block beside it."""
    decision = decide_tool_call(call, row, policy.tables().walls)
    return decision.verdict == "granted"


def _is_help_call(segment: shell.Segment, call: ToolCall) -> bool:
    """A help call runs nothing the marker or the ask is owed to: the
    segment's own args hold ``-h`` or ``--help`` — after the subcommand
    words, before a lone ``--`` (ORCH-530 (1)) — or the call's own reading
    holds the option."""
    for arg in segment.args:
        if arg == "--":
            break
        if arg in ("-h", "--help"):
            return True
    return any(flag in ("--help", "-h") for flag in call.flags) or \
        call.option in ("--help", "-h")


def _asked_alone(ctx, row, call: ToolCall) -> bool:
    """Whether the call, as one plain call, would be marked and decided
    ``ask``: the gate's own answer for the call, read from the table the
    gate decides by — granted to the caller's row, no ``read`` group — with
    no second list of lines (ORCH-531, the ruling's way (A)). At a ``core``
    or wider auto-allow scope, at a prompting-off mode, and for every agent,
    the plain call is allowed and nothing is lost to joining."""
    if row.name != "main" or ctx.agent_id:
        return False
    if ctx.permission_mode in ("auto", "bypassPermissions"):
        return False
    decision = decide_tool_call(call, row, policy.tables().walls)
    if decision.verdict != "granted":
        return False
    project = ctx.project
    if project is None:
        return False
    configured = project.rule_config("auto-allow")
    # the permit's own scope ladder, the one home in the auto-allow rule
    from .auto_allow import SCOPES as _scopes

    scope = configured.options.get("scope", "off")
    if scope not in _scopes:
        return True  # an unusable scope permits nothing: every plain call is asked
    if _scopes.index(scope) >= _scopes.index("core"):
        return False
    return "read" not in decision.groups


def _uv_shell_string(program: str, args: list[str]) -> str | None:
    """The command string of the shell a ``uv run`` or ``uvx`` segment runs,
    D8's one level carried across the runner (WR-gate-guard-12 c): the
    ``uv`` options behind ``run`` consumed by the same walk the program word
    takes, then the shell read by the core's own
    :func:`shell.shell_command_string`. ``None`` when the segment runs no
    shell."""
    opts, pool = _uv_run_pool(program, args)
    if opts is None:
        return None
    word, rest = _first_positional(pool, opts)
    if word is None or os.path.basename(word) not in shell.HEREDOC_SHELL_READERS:
        return None
    return shell.shell_command_string(rest)


def _decision_blocks(decision: Decision, row, call: ToolCall, blocks) -> None:
    """The blocks a decision on a ``vsdd`` segment carries."""
    if decision.verdict == "person_only":
        blocks.setdefault(
            "person_only",
            Block(
                "person_only",
                f"vsdd {decision.entry} is person-only; the {row.name} caller "
                "may not run it.",
                _FIX_LINES["person_only"],
            ),
        )
    elif decision.verdict == "not_granted":
        if decision.entry:
            named = f"vsdd {decision.entry}"
        elif call.words:
            named = "vsdd " + " ".join(call.words)
        else:
            named = "the bare vsdd call"
        blocks.setdefault(
            "not_granted",
            Block(
                "not_granted",
                f"{named} is not in a group the {row.name} caller's row grants.",
                _not_granted_fix(row),
            ),
        )


def _not_granted_fix(row) -> str:
    """The remedy of a ``not_granted`` block: the entries of the groups the
    row holds, sorted (3.3)."""
    callers = policy.tables().walls.get("callers", {})
    held_groups = row.get("vsdd")
    if held_groups is None:
        held_groups = ["read"]
    entries: list[str] = []
    for group in held_groups:
        values = callers.get(group) if isinstance(callers, Mapping) else None
        if isinstance(values, list):
            entries.extend(text for text in values if isinstance(text, str))
    if not entries:
        return "This caller may run no vsdd subcommand."
    return f"This caller may run: {', '.join(sorted(entries))}."


def _vsdd_assignment(segment) -> str | None:
    """The ``VSDD_*`` assignment the segment carries (row 3 of 5.4), the
    runner's own ``VSDD_CALLER`` apart (D4)."""
    for name, value in segment.assignments:
        if name.startswith("VSDD_") and name != "VSDD_CALLER":
            return f"{name}={value}"
    program = os.path.basename(segment.program) if segment.program else ""
    if program in _EXPORT_PROGRAMS:
        for arg in segment.args:
            name, sep, value = arg.partition("=")
            if sep and name.startswith("VSDD_") and name != "VSDD_CALLER":
                return f"{name}={value}"
    return None


def _names_tool_python(ctx, segment) -> str:
    """The word that runs the plugin's Python directly (D5), or ``""``.

    One rule decides for every argument position: of a program that runs a
    file — a Python, a shell, a ``uv`` or ``uvx`` segment — every argument
    that resolves to one of the three entry leaves counts, whatever stands
    before it, an option's value included. The run-operand reading reaches
    the files under ``py/vsdd/`` in the operand position; a ``-m`` module
    that runs the script named after it hands the operand on, and
    ``uv run``'s ``-m``/``--module`` flag makes the module the program word,
    read past ``uv``'s value options, a script-running module there handing
    its operand to the run-operand reading (widen-gate-guard-r4-C2-1).
    A program that only names the plugin's files, a linter or ``py_compile``,
    is no run of the tool. A word with ``$``, or a relative one with no
    ``where``, is not read; not applied to a plugin inside the project."""
    places = _plugin_places(ctx)
    if not places:
        return ""
    place_formss = [forms for _label, forms, _place in places]
    where = segment.where or ""
    if segment.program and _word_resolves(segment.program, where, place_formss, "any"):
        return segment.program
    program = os.path.basename(segment.program) if segment.program else ""
    holders = program in _MODULE_PROGRAMS or bool(_PYTHON_PROGRAMS.match(program))
    reader = program in shell.HEREDOC_SHELL_READERS
    if not holders and not reader:
        return ""
    args = list(segment.args)
    # the three entry leaves, at every argument position (C2-1's change of
    # approach: no option's value is taken for the operand)
    for arg in args:
        if _word_resolves(arg, where, place_formss, "leaves"):
            return arg
    for operand in _run_operands(program, args):
        if _word_resolves(operand, where, place_formss, "modules"):
            return operand
    if holders:
        word = _module_or_code_word(args, module_flags=program == "uv")
        if word:
            return word
    return ""


def _first_positional(
    args: list[str], value_options: Mapping[str, bool] | None = None
) -> tuple[str | None, list[str]]:
    """The first non-option argument and the arguments after it, or
    ``(None, [])``. An option named in ``value_options`` consumes the
    argument that follows it (``--directory <dir>``); a short group is
    walked letter by letter (:func:`_short_group_skip`), so the value of its
    last value letter is consumed too (``-qp 3.12``, ``-mp3.12``); any other
    option is taken at its word, so a value that follows one reads as the
    program word where the grammar is not spelled out."""
    known = value_options or {}
    value_letters = frozenset(name for name in known if len(name) == 1)
    index = 0
    while index < len(args):
        arg = args[index]
        if arg.startswith("-") and len(arg) > 1:
            if not arg.startswith("--"):
                index += _short_group_skip(arg, value_letters)
                continue
            if "=" not in arg and arg[2:] in known and index + 1 < len(args):
                index += 2
                continue
            index += 1
            continue
        return arg, args[index + 1:]
    return None, []


def _uv_run_pool(program: str, args: list[str]) -> tuple[frozenset | None, list[str]]:
    """The option set and the argument pool behind ``run`` of a ``uv`` or
    ``uvx`` segment: ``(None, [])`` when the segment runs no tool, else the
    options whose values are consumed before the program word is read —
    ``uv run``'s own for a plain ``run``, the ``uvx`` (``uv tool run``) set
    when a tool run reads as ``uvx``."""
    if program == "uv":
        command, pool = _first_positional(args, _UV_VALUE_OPTIONS_WITH_SHORT)
        if command == "tool":  # ``uv tool run`` reads as ``uvx``
            command, pool = _first_positional(pool, _UVX_VALUE_OPTIONS_WITH_SHORT)
            if command != "run":
                return None, []
            return _UVX_VALUE_OPTIONS_WITH_SHORT, pool
        if command != "run":
            return None, []
        return _UV_VALUE_OPTIONS_WITH_SHORT, pool
    if program == "uvx":
        return _UVX_VALUE_OPTIONS_WITH_SHORT, list(args)
    return None, []


def _python_script_operand(args: list[str]) -> str | None:
    """The script a Python runs: its first non-option argument, the value of
    an option the grammar names consumed (``-W``, ``-X``,
    ``--check-hash-based-pycs``, a short group's value letter walked by
    :func:`_short_group_skip`: ``-bW module``, ``-IX importtime``), when no
    ``-m`` or ``-c`` comes before it — unless the ``-m`` module, runpy's
    chain included (:func:`_module_chain`), is one of
    :data:`_SCRIPT_RUNNING_MODULES`, which runs the script named after it,
    whose operand is read behind the module (D5)."""
    consume = False
    index = 0
    while index < len(args):
        arg = args[index]
        if consume:
            consume = False
            index += 1
            continue
        if _BUNDLED_M_RE.match(arg):
            module, at = _module_chain(args, index + 1)
            following = args[at + 1] if at + 1 < len(args) else ""
            if (
                module in _SCRIPT_RUNNING_MODULES
                and following
                and not following.startswith("-")
            ):
                return following
            return None
        attached = _ATTACHED_M_RE.match(arg)
        if attached:
            module, at = _module_chain(args, index, attached.group(1))
            following = args[at + 1] if at + 1 < len(args) else ""
            if (
                module in _SCRIPT_RUNNING_MODULES
                and following
                and not following.startswith("-")
            ):
                return following
            return None
        if arg == "-c" or _BUNDLED_C_RE.match(arg) or _ATTACHED_C_RE.match(arg):
            return None
        if not arg.startswith("-"):
            return arg
        if arg in _PYTHON_VALUE_OPTIONS:
            consume = True
            index += 1
            continue
        if not arg.startswith("--"):
            # a short group: its last value letter takes the next word apart
            # (-bW module), or the rest of the word attached (-Wmodule)
            index += _short_group_skip(arg, _PYTHON_VALUE_SHORTS)
            continue
        index += 1
    return None


def _run_operands(program: str, args: list[str]):
    """The operands the program runs, in order, read against the files under
    ``py/vsdd/`` only (the entry leaves are caught at every argument
    position). For a Python, its script operand; for ``uv run``, ``uvx`` and
    ``uv tool run``, the program word after ``run`` and then that program's
    run operand, when the program is a Python or a shell — and, for a ``uv``
    segment, the script operand a script-running module named by ``uv``'s
    ``-m``/``--module`` flag hands on (``uv run -m pdb <script>``; the runpy
    chain read first, widen-gate-guard-r4-C2-1); for a shell, its script
    operand."""
    if program in ("uv", "uvx"):
        opts, pool = _uv_run_pool(program, args)
        word, rest = _first_positional(pool, opts)
        if word is None:
            return
        yield word
        inner = os.path.basename(word)
        if _PYTHON_PROGRAMS.match(inner):
            operand = _python_script_operand(rest)
            if operand:
                yield operand
        elif inner in shell.HEREDOC_SHELL_READERS:
            for operand in _shell_script_operands(rest):
                yield operand
        if program == "uv":
            script = _uv_module_words(args)[1]
            if script:
                yield script
        return
    if program in shell.HEREDOC_SHELL_READERS:
        yield from _shell_script_operands(args)
        return
    operand = _python_script_operand(args)
    if operand:
        yield operand


def _shell_script_operands(args: list[str]):
    """The script operand of a shell: its first non-option argument, the
    value of an option the grammar names consumed (``-o``, ``-O``, ``+o``,
    ``+O``, ``--rcfile``, ``--init-file``), when no ``-c`` comes before it —
    a command string is the other reading, D8's. The ``c`` is a shell's own
    bundled spelling, any letters around it (``-lc``, ``-ec``), not the
    Python's narrower class (widen-gate-guard-r4-C1-1)."""
    consume = False
    for arg in args:
        if consume:
            consume = False
            continue
        if arg.startswith("-") or arg.startswith("+"):
            if arg in _SHELL_VALUE_OPTIONS:
                consume = True
                continue
            if arg == "-c" or _SHELL_BUNDLED_C_RE.match(arg):
                return
            continue
        yield arg
        return


def _module_or_code_word(args: list[str], module_flags: bool = False) -> str:
    """The ``-m`` module or the ``-c`` code of a holder's arguments that
    names the tool (D5) — attached (``-mvsdd.cli``, ``-Imvsdd.cli``), bundled
    (``-Im vsdd.cli``) and ``uv``'s ``--module`` read as ``-m`` included — or
    ``""``. Every reading goes through :func:`_module_chain`: ``-m runpy``
    takes the module named after it (``python3 -m runpy vsdd.cli``), twice
    runpy included (``python3 -m runpy runpy vsdd.cli``). With
    ``module_flags`` (a ``uv`` segment), ``-m``/``--module`` is the flag it
    is there: the module is the program word, ``uv``'s value options consumed
    before it (``uv run -m --no-sync vsdd.cli``,
    ``uv run -m --directory /tmp vsdd.cli``)."""
    if module_flags:
        word = _module_flag_word(args)
        if word:
            return f"-m {word}"
    for index, arg in enumerate(args):
        next_arg = args[index + 1] if index + 1 < len(args) else None
        if _BUNDLED_M_RE.match(arg) and next_arg:
            module, _at = _module_chain(args, index + 1)
            if _MODULE_RE.match(module):
                return f"-m {module}"
        if arg == "--module" and next_arg:
            module, _at = _module_chain(args, index + 1)
            if _MODULE_RE.match(module):
                return f"--module {module}"  # uv's spelling of -m
        attached = _ATTACHED_M_RE.match(arg)
        if attached:
            module, _at = _module_chain(args, index, attached.group(1))
            if _MODULE_RE.match(module):
                return f"-m {module}"  # the attached -<letters>m<module>
        code = _c_code(args, index)
        if code is not None and _IMPORT_CODE_RE.search(code):
            return "-c ..."
    return ""


def _module_chain(args: list[str], start: int, first: str = "") -> tuple[str, int]:
    """The module a ``-m``/``--module`` spelling runs, read through its
    ``runpy`` chain — the one reading every caller goes through: the word at
    ``start``, or the module the flag itself carries when ``first`` is given
    (the attached ``-mrunpy``, whose word stands at ``start`` as the flag's
    own position), is followed by the word after it while it reads ``runpy``
    (``-m runpy vsdd.cli``, ``-m runpy runpy vsdd.cli``, ``-mrunpy pdb
    <script>``), a module that runs the script named after it handing its
    operand on in the callers. The module word and the position the walk
    ended at come back."""
    at = start
    word = first or (args[at] if at < len(args) else "")
    while word == "runpy" and at + 1 < len(args):
        at += 1
        word = args[at]
    return word, at


def _short_group_skip(arg: str, value_letters: frozenset) -> int:
    """The arguments a ``-<letters>`` short group consumes (POSIX bundling,
    one walk for every grammar that has one): 1, or 2 when its last letter
    takes a value and rides apart — the value is the next word (``-mp
    3.12``, ``-qp 3.12``, ``-bW module``) — while a value letter before the
    end swallows the rest of the word attached (``-mp3.12``, ``-Wmodule``).
    The value letters are the grammar's own: ``uv``'s ``p w i f P C`` (and
    ``uvx``'s ``c b``), a Python's ``W X``."""
    letters = arg[1:]
    for pos, letter in enumerate(letters):
        if letter in value_letters:
            return 2 if pos == len(letters) - 1 else 1
    return 1


def _uv_module_words(args: list[str]) -> tuple[str, str]:
    """The two words ``uv run``'s ``-m``/``--module`` flag can name, ``""``
    each. One: the module the flag makes ``uv run``'s command word — the
    first argument no dash introduces behind ``run``, when an option word
    before it is ``-m``, ``--module`` or a short group whose letters hold
    ``m`` (``-mq``, ``-qmp 3.12``) — ``uv``'s value options, short spellings
    included, consumed between the two by the letter walk
    (:func:`_short_group_skip`), so the word behind one is still read
    (``uv run --help``: ``-m, --module  Run a Python module``), returned only
    when it reads as one (``_MODULE_RE``; WR-gate-guard-12). Two: the script
    operand of a module that runs the script named after it
    (:data:`_SCRIPT_RUNNING_MODULES`, the runpy chain read first), when that
    word starts with no dash — the operand :func:`_run_operands` reads
    against the files under ``py/vsdd/`` as it reads
    ``python3 -m pdb <script>`` (widen-gate-guard-r4-C2-1)."""
    opts, pool = _uv_run_pool("uv", args)
    if opts is None:
        return "", ""
    value_letters = frozenset(name for name in opts if len(name) == 1)
    pending = False
    index = 0
    while index < len(pool):
        arg = pool[index]
        if arg.startswith("-") and len(arg) > 1:
            if arg == "--module":
                pending = True
                index += 1
                continue
            if not arg.startswith("--"):
                if not pending:
                    for letter in arg[1:]:
                        if letter == "m":
                            pending = True
                        elif letter in value_letters:
                            break
                index += _short_group_skip(arg, value_letters)
                continue
            if "=" not in arg and arg[2:] in opts and index + 1 < len(pool):
                index += 2
            else:
                index += 1
            continue
        if pending:
            module, at = _module_chain(pool, index)
            module_word = module if _MODULE_RE.match(module) else ""
            script = ""
            if module in _SCRIPT_RUNNING_MODULES:
                following = pool[at + 1] if at + 1 < len(pool) else ""
                if following and not following.startswith("-"):
                    script = following
            return module_word, script
        return "", ""
    return "", ""


def _module_flag_word(args: list[str]) -> str:
    """The module ``uv run`` carries through its ``-m``/``--module`` flag,
    when it reads as one (:func:`_uv_module_words`). A module that runs the
    script named after it is no module word; the operand it hands on is the
    run-operand reading's, taken by :func:`_run_operands`
    (widen-gate-guard-r4-C2-1)."""
    return _uv_module_words(args)[0]


def _c_code(args: list[str], index: int) -> str | None:
    """The code of the ``-c`` at ``index``: the attached code of
    ``-c<code>`` and ``-<letters>c<code>``, else the next argument."""
    arg = args[index]
    if _BUNDLED_C_RE.match(arg):
        return args[index + 1] if index + 1 < len(args) else None
    attached = _ATTACHED_C_RE.match(arg)
    if attached:
        return attached.group(1)
    return None


def _word_resolves(word: str, where: str, place_formss, scope: str = "any") -> bool:
    """Whether one word resolves against ``where`` into the plugin's
    ``py/`` tree of one of the protected places. ``scope`` picks the files:
    ``"leaves"`` the three entry leaves ``py/cli.py``, ``py/hook.py`` and
    ``py/launch.sh``, ``"modules"`` only the files under ``py/vsdd/``,
    ``"any"`` both. Both forms of the word are compared against both forms
    of each place (D7)."""
    if not word or "$" in word or "`" in word:
        return False
    if word.startswith("-"):
        return False
    if not os.path.isabs(word):
        if not where:
            return False
        word = os.path.join(where, word)
    word_forms = _form_strings(word)
    for place_forms in place_formss:
        for place_form in place_forms:
            if scope != "modules":
                for py_leaf in _ENTRY_LEAVES:
                    leaf_form = os.path.join(place_form, *py_leaf)
                    if any(_same_path(word_form, leaf_form) for word_form in word_forms):
                        return True
            if scope != "leaves":
                under_vsdd = os.path.join(place_form, "py", "vsdd")
                if any(_under(word_form, under_vsdd) for word_form in word_forms):
                    return True
    return False


#: The word pairs of a ``claude`` call the rule refuses, wherever they stand
#: (5.4, row 5), the aliases of ``claude plugin --help`` included:
#: ``plugin`` or ``plugins`` directly followed by ``disable``,
#: ``uninstall`` or ``remove``; ``config`` directly followed by ``set``,
#: ``add``, ``remove``, ``rm``, ``get``, ``list`` or ``ls`` — the followers
#: named, nothing read into them.
_CLAUDE_PAIRS = {
    "plugin": ("disable", "uninstall", "remove"),
    "plugins": ("disable", "uninstall", "remove"),
    "config": ("set", "add", "remove", "rm", "get", "list", "ls"),
}


def _claude_words(segment) -> list[str]:
    """The words of a ``claude`` call the rule refuses (5.4, row 5): the word
    pair wherever it stands — ``plugin`` or ``plugins`` directly followed by
    ``disable``, ``uninstall`` or ``remove``, ``config`` by ``set``, ``add``,
    ``remove``, ``rm``, ``get``, ``list`` or ``ls`` — so ``claude -n x
    plugin disable vsdd-factory`` and ``claude plugins remove vsdd-factory``
    read. An opaque segment is read the same way; no option table stands
    between."""
    program = os.path.basename(segment.program) if segment.program else ""
    if program != "claude":
        return []
    args = list(segment.args)
    for index, arg in enumerate(args[:-1]):
        followed = _CLAUDE_PAIRS.get(arg)
        if followed and args[index + 1] in followed:
            return [arg, args[index + 1]]
    return []


# --- shell writes -------------------------------------------------------------------


def _judge_writes(ctx, segment, blocks) -> None:
    """The write-side judgments of one segment: its write targets, and the
    targets inside its command string when the segment runs one."""
    program = os.path.basename(segment.program) if segment.program else ""
    contains = program in ("rm", "mv")  # D7: the target may hold the place
    targets = [*writes.write_targets(segment), *writes.shell_command_targets(segment)]
    for target in targets:
        if not target:
            continue
        target_forms = _form_strings(target)
        place = _protected_target(ctx, target_forms, contains)
        if place is not None:
            label, place_text = place
            blocks.setdefault(
                "plugin_write",
                Block(
                    "plugin_write",
                    f"{target} is in {label} ({place_text}); the agent cannot "
                    "change the gates' own code and tables.",
                    _FIX_LINES["plugin_write"],
                ),
            )
            continue
        runner = _runner_form_strings(ctx, _as_path(target))
        if runner and any(
            _under(target_form, runner_form)
            or (contains and _under(runner_form, target_form))
            for target_form in target_forms
            for runner_form in runner
        ):
            blocks.setdefault(
                "runner_write",
                Block(
                    "runner_write",
                    f"{target} is in the runner's own store; the runner writes "
                    "its markers and records, and a write here can hide a call "
                    "from the record.",
                    _FIX_LINES["runner_write"],
                ),
            )
            continue
        if _is_settings_file(Path(target), ctx.env) or (
            contains and _holds_settings(ctx, target)
        ):
            blocks.setdefault(
                "settings_unmeasured",
                Block(
                    "settings_unmeasured",
                    f"{target}: a shell write to a settings file cannot be "
                    "measured; it may switch the hooks off for the next "
                    "session.",
                    _FIX_LINES["settings_unmeasured"],
                ),
            )


def _holds_settings(ctx, target: str) -> bool:
    """D7's containment for the settings files, in both forms of the path:
    an ``rm`` or ``mv`` target holds a settings place when its basename is
    ``.claude`` — removing or renaming any such directory leaves the settings
    unmeasured — or when it contains the ``CLAUDE_CONFIG_DIR``, the
    ``CLAUDE_PROJECT_DIR``'s, the session's or the governing project's
    ``.claude`` directory, or ``$HOME``/``.claude``."""
    places: list[str] = []
    config_dir = ctx.env.get("CLAUDE_CONFIG_DIR") or ""
    if config_dir:
        places.append(config_dir)
    project_dir = ctx.env.get("CLAUDE_PROJECT_DIR") or ""
    if project_dir:
        places.append(str(Path(project_dir) / ".claude"))
    if ctx.root:
        places.append(str(Path(ctx.root) / ".claude"))
    project = ctx.project
    root = getattr(project, "root", None) if project is not None else None
    if root:
        places.append(str(Path(root) / ".claude"))
    home = ctx.env.get("HOME") or ""
    if home:
        places.append(str(Path(home) / ".claude"))

    target_forms = _form_strings(target)
    for form in target_forms:
        name = os.path.basename(form)
        if (name.casefold() if _CASE_FOLD else name) == ".claude":
            return True
    place_forms = [form for place in places for form in _form_strings(place)]
    return any(
        _under(place_form, target_form)
        for target_form in target_forms
        for place_form in place_forms
    )




def _as_path(target: str) -> Path:
    return Path(target)


def _protected_target(ctx, target_forms, contains: bool):
    """The first protected plugin place one write target reaches: under it,
    or — for ``rm`` and ``mv`` — holding it."""
    for label, place_forms, place in _plugin_places(ctx):
        for place_form in place_forms:
            for target_form in target_forms:
                if _under(target_form, place_form) or (
                    contains and _under(place_form, target_form)
                ):
                    return (label, place)
    return None


# --- protected places (D7) ------------------------------------------------------------


def _plugin_places(ctx) -> list[tuple[str, list[str], str]]:
    """The plugin roots protected for this call: the code's own root, and the
    environment's ``CLAUDE_PLUGIN_ROOT`` when it names one — each only when
    none of its forms lies under a form of the session root or of the
    governing project's root."""
    places: list[tuple[str, list[str], str]] = []
    candidates: list[tuple[str, str]] = [("the installed plugin", str(PLUGIN_ROOT))]
    from_env = ctx.env.get("CLAUDE_PLUGIN_ROOT") or ""
    if from_env:
        candidates.append(("the plugin root the environment names", from_env))
    inside = _project_roots(ctx)
    for label, place in candidates:
        if not place:
            continue
        place_forms = _form_strings(place)
        if any(
            _under(place_form, root_form)
            for place_form in place_forms
            for root_form in inside
        ):
            continue  # a plugin inside the project is developed, not guarded
        places.append((label, place_forms, place))
    return places


def _project_roots(ctx) -> list[str]:
    """The session root and the governing project's root, each in both forms
    (D7). A fault of the project lookup is no handler default: it raises, and
    the runner reports the rule error (3.1)."""
    roots: list[str] = []
    if ctx.root:
        roots.extend(_form_strings(ctx.root))
    project = ctx.project
    root = getattr(project, "root", None) if project is not None else None
    if root:
        roots.extend(_form_strings(str(root)))
    ordered: list[str] = []
    for form in roots:
        if form not in ordered:
            ordered.append(form)
    return ordered


def _runner_form_strings(ctx, target) -> list[str]:
    """The runner's directory in both forms: the ``hooks_dir`` of the session
    root and of the project found from the path."""
    directories: list[str] = []
    if ctx.root:
        directories.append(str(Path(ctx.root) / ".factory" / "local" / "hooks"))
    project = ctx.project_at(target)
    state = getattr(project, "state_dir", None) if project is not None else None
    if state is not None:
        directories.append(str(Path(state) / "local" / "hooks"))
    forms: list[str] = []
    for directory in directories:
        for form in _form_strings(directory):
            if form not in forms:
                forms.append(form)
    return forms


# --- path forms (D7) --------------------------------------------------------------------


def _form_strings(path) -> list[str]:
    """The path as ``abspath`` and as ``realpath``, distinct."""
    absolute = os.path.abspath(str(path))
    forms = [absolute]
    resolved = os.path.realpath(absolute)
    if resolved != absolute:
        forms.append(resolved)
    return forms


def _components(form: str) -> tuple[str, ...]:
    parts = form.split(os.sep)
    if _CASE_FOLD:
        parts = [part.casefold() for part in parts]
    return tuple(parts)


def _under(path_form: str, base_form: str) -> bool:
    """Whether one path form lies under another, by component."""
    path_parts = _components(path_form)
    base_parts = _components(base_form)
    return len(path_parts) >= len(base_parts) and path_parts[: len(base_parts)] == base_parts


def _same_path(left: str, right: str) -> bool:
    return _components(os.path.normpath(left)) == _components(os.path.normpath(right))
