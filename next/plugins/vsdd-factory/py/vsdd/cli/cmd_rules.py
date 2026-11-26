"""``vsdd rules [--json]`` (plan 3.3; [[command:rules]]).

Prints the rule table with each rule's current strength in this project, one
row in table order, then the configuration problems: the loader's own, an
unknown rule id, and a strength set for a rule that cannot be relaxed — the
same faulty ids the session-start notice names (``tr``'s agreement test).
Reads the configuration; it writes nothing.
"""

from __future__ import annotations

import argparse

from ..hooks.model import DEFAULT_SCOPE, DEFAULT_STRENGTH, relax_class
from .dispatch import Command, Reply

_SUMMARY = "print the rule table with each rule's current strength in this project"


def _configure(parser: argparse.ArgumentParser) -> None:
    del parser  # --json is the dispatcher's own flag


def _run(inv, args: argparse.Namespace) -> Reply:
    del args
    # An invalid configuration raises the dispatcher's exit 2 on its own
    # (Invocation.config); the rows and the problems read the loaded tables.
    # Only the absent [hooks.rules] table is empty (KeyError, the ordinary
    # un-tuned project); a fault of the loaded tables is a crash (exit 2),
    # never a silently empty table (5.1).
    config = inv.config
    try:
        rules_table = config.hook_rules()
    except KeyError:
        rules_table = {}
    problems = _problems(inv, config, rules_table)

    from ..hooks import registry

    rows = []
    for entry in registry.RULES:
        table = rules_table.get(entry.id, {}) if isinstance(rules_table, dict) else {}
        rows.append(
            {
                "id": entry.id,
                "events": _events(entry),
                "tools": _tools(entry),
                "kind": entry.kind,
                "fail": entry.fail,
                "summary": entry.summary,
                "strength": _strength(entry, table),
            }
        )
    lines = [
        f"{row['id']}  {_pairs(row['events'], row['tools'])}  {row['kind']}  "
        f"{row['fail']}  {row['strength']}  {row['summary']}"
        for row in rows
    ]
    text = "\n".join(lines + problems)
    return Reply(ok=True, data={"rules": rows, "problems": problems}, text=text)


def _strength(entry, table: dict) -> str:
    """The row's current strength: ``locked`` for a locked rule, ``fixed``
    for one that cannot be relaxed (one helper with ``vsdd explain``, 5.1 of
    the widen plan), ``scope:<scope>`` for ``auto-allow``, else the
    configured ``block`` | ``advise`` | ``off``."""
    if entry.id == "auto-allow":
        scope = DEFAULT_SCOPE
        if isinstance(table, dict):
            scope = str(table.get("scope", DEFAULT_SCOPE) or DEFAULT_SCOPE)
        return f"scope:{scope}"
    relax = relax_class(entry)
    if relax != "tunable":
        return relax
    if isinstance(table, dict):
        return str(table.get("strength", DEFAULT_STRENGTH) or DEFAULT_STRENGTH)
    return DEFAULT_STRENGTH


def _events(entry) -> list[str]:
    events: list[str] = []
    for event, _atoms in entry.on:
        if event not in events:
            events.append(event)
    return events


def _tools(entry) -> list[str]:
    tools: list[str] = []
    every = False
    for _event, atoms in entry.on:
        if not atoms:
            every = True
            continue
        for atom in atoms:
            if atom not in tools:
                tools.append(atom)
    if every:
        tools.append("*")
    return tools


def _pairs(events: list[str], tools: list[str]) -> str:
    named = ", ".join(tools) if tools else ""
    return " ".join(f"{event}[{named}]" if named else event for event in events)


def _problems(inv, config, rules_table: dict) -> list[str]:
    """The configuration problems, the ids agreeing with the session-start
    notice: the loader's, unknown rule ids, and a strength on a rule whose row
    sets ``tunable=False`` (D2) — the runner ignores that strength."""
    problems: list[str] = []
    for rule_id, texts in sorted((config.hook_problems or {}).items()):
        for text in texts if isinstance(texts, list) else [texts]:
            problems.append(f"[{rule_id}] {text}")
    from ..hooks import registry

    registered = {entry.id for entry in registry.RULES}
    for rule_id in sorted(rules_table):
        if rule_id not in registered:
            problems.append(f"unknown rule {rule_id}")
    for entry in registry.RULES:
        if entry.tunable or entry.locked:
            continue
        table = rules_table.get(entry.id, {})
        if isinstance(table, dict) and "strength" in table:
            problems.append(f"[{entry.id}] takes no strength")
    return problems


COMMANDS = (
    Command(words=("rules",), summary=_SUMMARY, run=_run, configure=_configure,
            needs="initialised"),
)
