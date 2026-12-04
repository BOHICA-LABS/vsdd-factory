"""``vsdd config set <key> <value>``: one person, one scalar key of
``factory.toml`` (command:config-set, plan 3.1).

The file is written only when the new text parses to the old configuration
with that one key changed, and loads. The whole read, place, measure and
write happens inside the flush lock (plan 5.2); the write is one
``store.write_via_tmp``. No commit, no event: the next flush reports the
change like a hand edit (decision D6). Busy exits 1; every refusal exits 2.

Everything but the dispatcher's own names imports inside ``_run``: the
dispatcher imports every ``cmd_config*.py`` when it resolves any ``config``
command, and ``config --json`` stays independent of this module's imports.
"""

from __future__ import annotations

import argparse
import tomllib
from pathlib import Path

from ..cli.dispatch import Command, Invocation, Refuse, Reply

__all__ = []  # the module is found by the dispatcher, not read wholesale

_BUSY_ERROR = "state is busy; run the same command again"


def _previous_of(parse: dict, table: tuple[str, ...], name: str) -> object:
    """The file's own value at the key, or ``None`` when it is absent."""
    node = parse
    for part in table:
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    if not isinstance(node, dict) or name not in node:
        return None
    return node[name]


def _without_u007f(value: object) -> object:
    """A copy of the value with the U+007F characters taken out of the
    strings of the value and of its lists (co-late-state-C1-2): toml_value
    on it answers only the value's other faults, if it has any. A dict
    needs no copy: toml_value refuses every dict by its type
    (co-late-state-C2-1)."""
    if isinstance(value, str):
        return value.replace("\x7f", "")
    if isinstance(value, list):
        return [_without_u007f(item) for item in value]
    return value


def _value_argument(argument: str, key_leaf, config, config_edit) -> object:
    """The value as typed for a text kind, else the one TOML value it
    parses to, which must hold ``v`` alone (decision D2, fact F5)."""
    if key_leaf.kind in config.TEXT_KINDS:
        # The argument as typed — but it must still encode: a lone surrogate
        # (input the operating system decoded badly) is refused as a value,
        # before the file is read. U+007F is left to set_key_text, whose
        # bad_value refusal carries the editor remedy the placement row of
        # the command spec promises (review WR-config-set-C1-2).
        try:
            argument.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise Refuse(f"{argument!r} is not one TOML value: {exc}") from None
        return argument
    try:
        parsed = tomllib.loads("v = " + argument)
    except tomllib.TOMLDecodeError as exc:
        raise Refuse(f"{argument!r} is not one TOML value: {exc}") from None
    if set(parsed) != {"v"}:
        raise Refuse(f"{argument!r} is not one TOML value (a second statement?)")
    value = parsed["v"]
    try:
        config_edit.toml_value(value)
    except config_edit.EditRefused as exc:
        if "U+007F" in str(exc):
            # A value whose only fault is a string holding U+007F is one
            # TOML value: it is not refused here but by set_key_text, whose
            # bad_value refusal _run wraps with the editor remedy the
            # placement row of 5.1 gives (review WR-config-set-C2-2), as a
            # text kind's already is. Which member met toml_value first
            # decides nothing (co-late-state-C1-2): the value is accepted
            # only when toml_value takes the copy with the U+007F characters
            # taken out of the strings of the value and of its lists, and
            # any other fault toml_value meets (a date, a table, an integer
            # out of range) refuses
            # early, naming that fault; a fault only the loader finds, such
            # as a number in a list of strings, comes after set_key_text's
            # refusal, so such a value gets the U+007F remedy first, as a
            # text kind's does.
            try:
                config_edit.toml_value(_without_u007f(value))
            except config_edit.EditRefused as other:
                raise Refuse(f"{argument!r} is not one TOML value: {other}") from None
            return value
        raise Refuse(f"{argument!r} is not one TOML value: {exc}") from None
    return value


def _table_like(key: str, config) -> bool:
    """Whether the key names a section or a handled composite, so the remedy
    is an editor rather than a spelling."""
    return config.is_table_key(key)


def _known_rule(key_leaf, config) -> None:
    """A rule id the registry lacks is refused before the file is read
    (decision D5): the loader would only park the rule's settings."""
    table = key_leaf.table
    if len(table) != 3 or table[:2] != ("hooks", "rules"):
        return
    rule = table[2]
    if rule == "auto-allow":
        return
    from ..hooks import registry

    if rule not in {entry.id for entry in registry.RULES}:
        raise Refuse(f"unknown rule {rule}")


def _read(ft: Path) -> str:
    """The file's text, proved first (plan 5.3): a regular file, no link. The
    bytes are decoded, not read as text: universal-newline translation would
    turn the person's CRLF ends into LF (finding WR-config-set-4)."""
    if ft.is_symlink() or not ft.is_file():
        raise Refuse(f"{ft.absolute()} is not a regular file")
    try:
        return ft.read_bytes().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Refuse(f"{ft.absolute()} is not UTF-8: {exc}") from None
    except OSError as exc:
        raise Refuse(f"cannot read {ft.absolute()}: {exc}") from None


def _load_checked(new_text: str, table: tuple[str, ...], config) -> None:
    """The result must load (decision D4), and a key under
    ``hooks.rules.<rule>`` must leave that rule without a hook problem."""
    loaded = config.loads(new_text)
    if len(table) == 3 and table[:2] == ("hooks", "rules"):
        problems = loaded.hook_problems.get(table[2])
        if problems:
            raise Refuse("; ".join(problems))


def _reply(
    state: str, key: str, value: object, previous: object, path: Path, error: str = ""
) -> Reply:
    """The reply of the first three rows of plan 3.1: ``set``, ``unchanged``
    and ``busy``. A refusal raises instead; only those leave ``_run``."""
    ok = state != "busy"
    return Reply(
        ok=ok,
        code=None if ok else 1,
        data={
            "state": state,
            "key": key,
            "value": value,
            "previous": previous,
            "changed": state == "set",
            "path": str(Path(path).absolute()),
            "error": error,
        },
    )


def _run(inv: Invocation, args: argparse.Namespace) -> Reply:
    from .. import config, config_edit
    from . import store

    inv.require_person("config set")
    key = args.key
    key_leaf = config.leaf(key)
    if key_leaf is None:
        message = f"{key} is not a key that can be set"
        if _table_like(key, config):
            message += f"; edit '{(inv.root / '.factory' / 'factory.toml').absolute()}' in an editor"
        raise Refuse(message)
    _known_rule(key_leaf, config)
    value = _value_argument(args.value, key_leaf, config, config_edit)

    ft = inv.root / ".factory" / "factory.toml"
    try:
        with store.locked(inv.root):
            old_text = _read(ft)
            try:
                parse = tomllib.loads(old_text)
            except tomllib.TOMLDecodeError as exc:
                raise Refuse(f"{ft.absolute()} is not TOML: {exc}") from None
            previous = _previous_of(parse, key_leaf.table, key_leaf.name)
            # "The file holds exactly that value": equal, and of the value's
            # own kind — a file holding wave_demo = 1 does not hold true,
            # and the key being set repairs it (plan 3.1, row 7 of 1.4).
            same_kind = isinstance(value, type(previous)) and isinstance(previous, type(value))
            if same_kind and previous == value:
                # Before answering unchanged, the file must load (decision
                # D4): a file invalid in another key is refused, and a rule
                # with a hook problem does not answer unchanged either
                # (review WR-config-set-8) — nothing is written.
                _load_checked(old_text, key_leaf.table, config)
                return _reply("unchanged", key, value, previous, ft)
            try:
                new_text = config_edit.set_key_text(
                    old_text, key_leaf.table, key_leaf.name, value
                )
                _load_checked(new_text, key_leaf.table, config)
                store.write_via_tmp(ft, new_text.encode("utf-8"))
            except config_edit.EditRefused as exc:
                if exc.code == "not_toml":
                    raise Refuse(f"{ft.absolute()}: {exc}") from None
                raise Refuse(f"{key}: {exc}; edit '{ft.absolute()}' in an editor") from None
            except tomllib.TOMLDecodeError as exc:
                raise Refuse(f"{ft.absolute()}: the edit does not parse: {exc}") from None
        return _reply("set", key, value, previous, ft)
    except store.StoreBusy:
        return _reply("busy", key, value, None, ft, error=_BUSY_ERROR)
    except OSError as exc:
        # The lock or the write failed at the operating system: refused, and
        # the person's file is untouched (plan 5.1's write row; review
        # WR-config-set-3 — never the dispatcher's crash handler).
        reason = exc.strerror or str(exc)
        raise Refuse(f"cannot write {ft.absolute()}: {reason}; the old file stays") from None


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("key", metavar="KEY", help="a scalar key of factory.toml")
    parser.add_argument(
        "value", metavar="VALUE", help="the new value; one that begins with - goes after --"
    )


COMMANDS = (
    Command(
        words=("config", "set"),
        summary="set one scalar key of factory.toml; person only",
        run=_run,
        configure=configure,
        needs="initialised",
    ),
)
