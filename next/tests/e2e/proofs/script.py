"""A proof script (plan 3.3; RD 3.1): the data one command plays.

A script is TOML: the keys ``proof`` (the file's stem), ``recipe``,
``max_turns`` (60), ``[total]`` and each ``[caps.<name>]`` (``usd`` tables
of ``cheap`` and ``*`` as ``PB``'s; a cap also carries ``minutes`` and
``tools``), ``[answers]`` -- a decision kind to the words typed after the id
-- and ``[[phase]]`` rows: ``name``, ``goal``, ``drive``, ``caps`` and
opening rows ``[[phase.open]]``: ``id``, ``act``, ``text``, ``caps``,
optionally ``workflow`` and ``expect``.

:func:`load` raises :class:`ScriptError` (a ``ValueError``) for every input
the plan's 5.1 refuses: an unknown key, act, condition or caps name, a
recipe it does not name, a ``proof`` off the stem, a reserved row id, an
answer the real ``decisions`` grammar refuses, and a ``next`` command
spelled with a path or a namespace -- status prints the bare name.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

#: The acts of 3.3. ``session`` and ``reply`` run a session through
#: ``PB.run_attempt``; ``terminal`` and ``commit`` are the person's own
#: hands, with no attempt.
ACTS = ("session", "reply", "terminal", "commit")

#: The ids a row of a script may not take: they name the loop's own acts.
RESERVED_IDS = ("decide", "drive", "say", "recovered")

#: The tools tables a cap's ``tools`` may name, and the answer (D3).
TOOLS_NONE = "none"
TOOLS_STORY = "story"
TOOLS_SPIKE = "spike"
TOOLS_TABLES = (TOOLS_NONE, TOOLS_STORY, TOOLS_SPIKE)

#: The decision ids the loop itself may type (5.1); anything outside the
#: pattern stops ``needs_person`` instead of being typed.
DECISION_ID_RE = re.compile(r"[A-Za-z0-9._@\-]+")

#: The ``next`` kinds status prints (WR-18): the route answers ``done``
#: (routes.py, no cycle), ``workflow`` and ``human`` (route.py's guards and
#: rows); one home, read by every condition of every script.
NEXT_KINDS = ("done", "human", "workflow")

TIER_KEYS = ("cheap", "*")


class ScriptError(ValueError):
    """One refusal of :func:`load` (exit 2, nothing made)."""


def _int_of(value, where: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ScriptError(f"{where}: a number, not {value!r}") from exc


def _strings(value, where: str) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return list(value)
    raise ScriptError(f"{where}: a condition list holds strings")


def parse_condition(word: str) -> dict:
    """One condition of 3.3, as data. Unknown grammar is a refusal."""
    where = f"the condition {word!r}"
    if "=" not in word:
        raise ScriptError(f"{where}: conditions read kind=value")
    kind, _, value = word.partition("=")
    if kind == "condition":
        if not value:
            raise ScriptError(f"{where}: name the condition word")
        return {"kind": "condition", "word": value}
    if kind == "next":
        name, _, command = value.partition(":")
        if not name:
            raise ScriptError(f"{where}: name the kind next names")
        if name not in NEXT_KINDS:
            raise ScriptError(f"{where}: status prints done, human or workflow")
        if "/" in command or ":" in command:
            raise ScriptError(
                f"{where}: status prints the bare name: write next={name}:wave"
            )
        return {"kind": "next", "name": name, "command": command}
    if kind == "open":
        if not value:
            raise ScriptError(f"{where}: name the decision kind")
        return {"kind": "open", "name": value}
    if kind == "cycle" and value in ("open", "none"):
        return {"kind": "cycle", "state": value}
    if kind == "waves" and value == "passed":
        return {"kind": "waves"}
    raise ScriptError(f"{where}: unknown condition")


def parse_conditions(words, where: str) -> list[dict]:
    return [parse_condition(word) for word in _strings(words, where)]


def condition_holds(condition: dict, status: dict) -> bool:
    """One condition, read from a snapshot's ``status``."""
    kind = condition["kind"]
    if kind == "condition":
        return str(status.get("condition", "")) == condition["word"]
    if kind == "next":
        nxt = status.get("next") or {}
        if str(nxt.get("kind", "")) != condition["name"]:
            return False
        return not condition["command"] or str(nxt.get("command", "")) == condition["command"]
    if kind == "open":
        return any(
            row.get("kind") == condition["name"] for row in status.get("decisions") or []
        )
    if kind == "cycle":
        held = status.get("cycle") is not None
        return held if condition["state"] == "open" else not held
    if kind == "waves":
        waves = ((status.get("cycle") or {}).get("waves") or {})
        return bool(waves) and all(state == "passed" for state in waves.values())
    return False


def all_hold(conditions: list[dict], status: dict) -> bool:
    """A goal or an expect is a list, all holding."""
    return all(condition_holds(condition, status) for condition in conditions)


def _tier_table(table, where: str) -> dict:
    if not isinstance(table, dict):
        raise ScriptError(f"{where}: a table of tiers")
    for key in table:
        if key not in TIER_KEYS:
            raise ScriptError(f"{where}: the tiers are cheap and *")
    return dict(table)


def _tools_of(word, where: str) -> str:
    if word in TOOLS_TABLES:
        return word
    raise ScriptError(f"{where}: tools is one of none, story, spike")


class Cap:
    """One ``[caps.<name>]``: ``usd`` and ``minutes`` per tier, ``tools``."""

    def __init__(self, name: str, table: dict):
        where = f"[caps.{name}]"
        self.name = name
        self.usd = _tier_table(table.get("usd", {}), f"{where} usd")
        self.minutes = _tier_table(table.get("minutes", {}), f"{where} minutes")
        # WR-3: a cap with no figure for a tier (and for *) would play its
        # sessions with no dollars and no minutes; the loader refuses it.
        for name_, figures in (("usd", self.usd), ("minutes", self.minutes)):
            if "cheap" not in figures or "*" not in figures:
                raise ScriptError(f"{where} {name_}: a figure for cheap and for *")
        self.tools = _tools_of(table.get("tools", "none"), where)
        unknown = set(table) - {"usd", "minutes", "tools"}
        if unknown:
            raise ScriptError(f"{where}: unknown key {sorted(unknown)[0]!r}")

    def for_tier(self, table: dict, tier: str):
        if tier in table:
            return table[tier]
        return table.get("*")


def _number(table, where: str) -> dict:
    """A table whose values are numbers; a non-numeric value is the
    loader's refusal, never a bare ``ValueError`` (WR-18)."""
    for key, value in table.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ScriptError(f"{where}: {key} is a number, not {value!r}")
    return table


class OpenRow:
    """One opening row: the turns a person types first."""

    def __init__(self, data: dict, where: str):
        unknown = set(data) - {"id", "act", "text", "caps", "workflow", "expect"}
        if unknown:
            raise ScriptError(f"{where}: unknown key {sorted(unknown)[0]!r}")
        self.id = str(data.get("id", ""))
        self.act = str(data.get("act", ""))
        self.text = str(data.get("text", ""))
        self.caps = str(data.get("caps", ""))
        self.workflow = str(data.get("workflow", ""))
        self.expect = parse_conditions(data.get("expect", []), f"{where} expect")
        if not self.id:
            raise ScriptError(f"{where}: a row names its id")
        if self.id in RESERVED_IDS:
            raise ScriptError(f"{where}: the id {self.id!r} is the loop's own")
        if self.act not in ACTS:
            raise ScriptError(f"{where}: unknown act {self.act!r}")
        if self.act in ("terminal", "commit") and self.caps:
            raise ScriptError(f"{where}: the act {self.act} takes no session caps")
        if self.act == "terminal":
            words = self.text.split()
            if not words or words[0] != "vsdd":
                raise ScriptError(f"{where}: a terminal row types vsdd, not "
                                  f"{words[:1]}")
            if len(words) > 1 and words[1] == "-C":
                raise ScriptError(f"{where}: the run names -C itself: "
                                  "type the command the person types")
        if self.act == "commit":
            if "=" not in self.text:
                raise ScriptError(f"{where}: a commit row reads "
                                  "destination=source")
            _check_commit_destination(self.text, where)


def _check_commit_destination(text: str, where: str) -> None:
    from .projects import Refused, check_destination

    try:
        check_destination(text.partition("=")[0].strip(), where)
    except Refused as exc:
        raise ScriptError(str(exc)) from exc


class Phase:
    """One ``[[phase]]``: name, goal, drive, caps, opening rows."""

    def __init__(self, data: dict, index: int):
        where = f"[[phase]] {index}"
        if not isinstance(data, dict):
            raise ScriptError(f"{where}: a table")
        unknown = set(data) - {"name", "goal", "drive", "caps", "open"}
        if unknown:
            raise ScriptError(f"{where}: unknown key {sorted(unknown)[0]!r}")
        self.name = str(data.get("name", ""))
        if not self.name:
            raise ScriptError(f"{where}: a phase names itself")
        self.goal = parse_conditions(data.get("goal", []), f"{where} goal")
        self.drive = str(data.get("drive", "/vsdd-factory:drive"))
        self.caps = str(data.get("caps", ""))
        if not self.caps:
            # WR-3: the loop's rows take the phase's caps; a phase without
            # one would play its sessions uncapped.
            raise ScriptError(f"{where}: a phase names caps")
        rows = data.get("open", [])
        if not isinstance(rows, list):
            raise ScriptError(f"{where}: open holds rows")
        self.open = [OpenRow(row, f"{where} open {i}") for i, row in enumerate(rows)]


class Script:
    """A loaded script: the data :mod:`tests.e2e.proofs.driver` plays."""

    def __init__(self, path: Path, data: dict):
        path = Path(path)
        unknown = set(data) - {"proof", "recipe", "max_turns", "total", "caps", "answers",
                               "phase"}
        if unknown:
            raise ScriptError(f"{path.name}: unknown key {sorted(unknown)[0]!r}")
        self.path = path
        self.proof = str(data.get("proof", ""))
        if self.proof != path.stem:
            raise ScriptError(
                f"{path.name}: proof is {self.proof!r}, not the file's stem"
            )
        self.recipe = str(data.get("recipe", ""))
        if self.recipe not in RECIPES():
            raise ScriptError(f"{path.name}: unknown recipe {self.recipe!r}")
        self.max_turns = _int_of(data.get("max_turns", 60), "max_turns")
        self.total = _tier_table(data.get("total", {}), "[total]")
        _number(self.total, "[total]")
        caps = data.get("caps", {})
        if not isinstance(caps, dict):
            raise ScriptError("[caps]: tables")
        self.caps = {name: Cap(name, table) for name, table in caps.items()}
        for name, cap in self.caps.items():
            _number(cap.usd, f"[caps.{name}] usd")
            _number(cap.minutes, f"[caps.{name}] minutes")
        answers = data.get("answers", {})
        if not isinstance(answers, dict):
            raise ScriptError("[answers]: a table of kinds")
        self.answers = {}
        for kind, words in answers.items():
            where = f"[answers] {kind}"
            if not isinstance(words, str) or not words.strip():
                raise ScriptError(f"{where}: the words after the id")
            self.answers[kind] = words
            _check_answer(words, where)
        phases = data.get("phase", [])
        if not isinstance(phases, list) or not phases:
            raise ScriptError(f"{path.name}: a script names phases")
        self.phases = [Phase(row, i) for i, row in enumerate(phases)]
        self._check_cap_names()
        self._check_unique_ids()
        self._check_commit_sources()

    def _check_unique_ids(self) -> None:
        """A row id is unique across the script: the loop reads a done row
        by its id, and a duplicate would be silently skipped (WR-18)."""
        seen: set[str] = set()
        for phase in self.phases:
            for row in phase.open:
                if row.id in seen:
                    raise ScriptError(f"the row id {row.id!r} names two rows")
                seen.add(row.id)

    def _check_commit_sources(self) -> None:
        """Each ``commit`` row's source is a file of the recipe (WR-1): the
        loader refuses a row it cannot play."""
        from .projects import Refused as ProjectsRefused
        from .projects import commit_source

        for phase in self.phases:
            for row in phase.open:
                if row.act != "commit":
                    continue
                stem = row.text.partition("=")[2].strip()
                try:
                    commit_source(self.recipe, stem, f"row {row.id}")
                except ProjectsRefused as exc:
                    raise ScriptError(str(exc)) from exc

    def _check_cap_names(self) -> None:
        named = set(self.caps)
        for phase in self.phases:
            if phase.caps and phase.caps not in named:
                raise ScriptError(f"phase {phase.name}: unknown caps {phase.caps!r}")
            for row in phase.open:
                if row.caps and row.caps not in named:
                    raise ScriptError(f"row {row.id}: unknown caps {row.caps!r}")

    def total_for(self, tier: str) -> float | None:
        """The total at a tier; ``None`` when the script names no ``[total]``
        table and the command gave no ``--total``: the per-turn caps govern."""
        if tier in self.total:
            return float(self.total[tier])
        if "*" in self.total:
            return float(self.total["*"])
        return None

    def cap_for(self, name: str, tier: str) -> dict:
        cap = self.caps[name]
        return {"usd": cap.for_tier(cap.usd, tier), "minutes": cap.for_tier(cap.minutes, tier),
                "tools": cap.tools}


def _check_answer(words: str, where: str) -> None:
    """The words must survive the real ``decisions`` grammar: the loop types
    ``/vsdd-factory:decide <id> <words>``."""
    from vsdd.state.decisions import StoreRefused, parse_decide

    try:
        parse_decide(["<id>", *words.split()])
    except StoreRefused as exc:
        raise ScriptError(f"{where}: the answer is refused: {exc}") from exc


def RECIPES():
    """The recipe names :meth:`Script.__init__` accepts, by :class:`PJ`'s
    table (one home)."""
    from .projects import RECIPES as recipes

    return set(recipes)


def load(path) -> Script:
    """The one loader: TOML in, :class:`Script` out; every refusal of 5.1
    is a :class:`ScriptError`."""
    path = Path(path)
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ScriptError(f"{path.name}: not TOML: {exc}") from exc
    return Script(path, data)
