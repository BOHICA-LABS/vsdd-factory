"""A proof script (plan 3.3; RD 3.1): the data one command plays.

A script is TOML: the keys ``proof`` (the file's stem), ``recipe``,
``max_turns`` (60), ``[total]`` and each ``[caps.<name>]`` (``usd`` tables
of ``cheap`` and ``*`` as ``PB``'s; a cap also carries ``minutes`` and
``tools``), ``[answers]`` -- a decision kind to the words typed after the id
-- and ``[[phase]]`` rows: ``name``, ``goal``, ``drive``, ``caps`` and
opening rows ``[[phase.open]]``: ``id``, ``act``, ``text``, ``caps``,
optionally ``workflow`` and ``expect``, and ``effect`` -- the one fact
that shows a request answered, which a row that types a feature request
or queues an import must carry (ORCH-784).

:func:`load` raises :class:`ScriptError` (a ``ValueError``) for every input
the plan's 5.1 refuses: an unknown key, act, condition or caps name, a
recipe it does not name, a ``proof`` off the stem, a reserved row id, an
answer the real ``decisions`` grammar refuses, and a ``next`` command
spelled with a path or a namespace -- status prints the bare name.
"""

from __future__ import annotations

import ast
import re
import tomllib
from pathlib import Path, PurePosixPath

#: The acts of 3.3. ``session`` and ``reply`` run a session through
#: ``PB.run_attempt``; ``terminal``, ``commit`` and ``edit`` are the
#: person's own hands, with no attempt.
ACTS = ("session", "reply", "terminal", "commit", "edit")

#: The one file an ``edit`` row may lay its hands on (ORCH-632, row 61's
#: answer (a)): the hub's own factory.toml, the person's edit that
#: ``config set``'s page names for a key no form of the command reaches --
#: at a hub, a member's entry. Anything else waits for a ruling that
#: widens it.
EDIT_FILES = (".factory/factory.toml",)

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

#: The keys of a row's ``effect`` table (ORCH-784), beside ``member``: a
#: FILE form -- ``file`` with ``defines``, or ``file`` with ``table`` and
#: ``value`` -- or a TEST form -- ``module``, or ``under`` and ``find``,
#: with ``call`` and exactly one of ``equals``, ``holds`` and ``raises``
#: (``message_not_of`` only beside ``raises``). ``member`` names the
#: repository a call runs in at a hub.
#:
#: WHAT EACH FORM MEANS (the ruling's words; this comment is the grammar's
#: one home -- the two judges' readers and this suite's reader cite it, so
#: no meaning is taken from a record outside the tree): ``defines`` and
#: the definer of ``under``/``find`` are one rule -- a plain ``def``
#: statement of the module body; a name bound by import or by assignment,
#: a method, a nested def and an ``async def`` are no definer.
#: ``table``/``value``: the file, read as TOML, holds that value under
#: that table, whatever the key is called. ``equals`` is the value the
#: call answers; ``holds`` is a value among the values of the mapping the
#: call answers. ``raises`` is the class name exactly -- the name of the
#: raised exception's own class; a subclass is not met -- and the
#: failure's sentence names the class that was raised and its bases.
#: ``message_not_of``: the raised message is not the message that
#: expression raises. ``under``/``find`` is the ONE .py file under the
#: folder, at any depth, that defines the name, and none or more than one
#: is not met. A file under ``under`` that cannot be read as Python
#: source -- it does not parse, it is not UTF-8, it cannot be opened, it
#: is a folder named like a file -- or a folder under it that cannot be
#: listed -- is named and the check fails: it cannot be read to decide
#: and may be the second definer. A file of a file form that does not
#: parse as its kind fails and is named. A test's answer travels by a
#: file the reader names, never by what the project prints.
EFFECT_FILE_KEYS = frozenset({"file", "defines", "table", "value"})
EFFECT_TEST_KEYS = frozenset({"module", "under", "find", "call", "equals",
                              "holds", "raises", "message_not_of"})
EFFECT_RESULTS = ("equals", "holds", "raises")
EFFECT_MEMBER_KEY = "member"
EFFECT_VALUE_KINDS = (str, int, float, bool)

#: The name of a hub member: letters, digits, dot, underscore and dash.
MEMBER_NAME_RE = re.compile(r"[A-Za-z0-9._-]+\Z")

#: The prefix that makes a row a typed feature request: it must name its
#: effect, whatever its act (the director's term (2) on row 80).
FEATURE_PREFIX = "/vsdd-factory:feature"

#: The first two words of the terminal row that queues an import: it must
#: name its effect too (row 90, (i1)).
IMPORT_FIRST_WORDS = ("vsdd", "import")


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


def _effect_identifier(word, where: str, what: str) -> str:
    if not isinstance(word, str) or not word.isidentifier():
        raise ScriptError(f"{where}: {what} is one Python identifier, "
                          f"not {word!r}")
    return word


def _effect_module(word, where: str) -> str:
    parts = word.split(".") if isinstance(word, str) else []
    if not parts or not all(part.isidentifier() for part in parts):
        raise ScriptError(f"{where}: module is dotted Python identifiers, "
                          f"not {word!r}")
    return word


def _effect_table_name(word, where: str) -> str:
    if not isinstance(word, str) or any(not part for part in word.split(".")):
        raise ScriptError(f"{where}: table is a dotted name of non-empty "
                          f"parts, not {word!r}")
    return word


def _effect_path(word, where: str, what: str) -> str:
    """A relative path with forward slashes: not empty, not absolute, no
    ``..`` part, no backslash."""
    if not isinstance(word, str) or not word or "\\" in word:
        raise ScriptError(f"{where}: {what} is a relative path with "
                          f"forward slashes, not {word!r}")
    pure = PurePosixPath(word)
    if pure.is_absolute() or ".." in pure.parts or not pure.parts:
        raise ScriptError(f"{where}: {what} is a relative path with "
                          f"forward slashes, not {word!r}")
    return word


def _effect_expression(word, where: str, what: str) -> str:
    """One Python expression: ``ast.parse(text, mode=\"eval\")`` and
    nothing more."""
    if isinstance(word, str):
        try:
            ast.parse(word, mode="eval")
        except SyntaxError:
            pass
        else:
            return word
    raise ScriptError(f"{where}: {what} is one Python expression, "
                      f"not {word!r}")


def _effect_kind(word, where: str, what: str):
    if not isinstance(word, EFFECT_VALUE_KINDS):
        raise ScriptError(f"{where}: {what} is a string, an integer, a "
                          f"float or a boolean, not {word!r}")
    return word


def _effect_member(word, where: str):
    if word is None or (isinstance(word, str)
                        and MEMBER_NAME_RE.fullmatch(word)):
        return word
    raise ScriptError(f"{where}: member is a name of letters, digits, "
                      f"dot, underscore and dash, not {word!r}")


def _effect_table(effect, where: str):
    """One row's ``effect``, form-checked (ORCH-784): the table as data,
    or ``None`` where the row names none. The loader checks form and
    nothing else: it opens no project, imports no module of one and runs
    no call -- parsing the two expression texts is all it does with
    them."""
    if effect is None:
        return None
    if not isinstance(effect, dict):
        raise ScriptError(f"{where}: the effect is one table, not {effect!r}")
    unknown = (set(effect) - EFFECT_FILE_KEYS - EFFECT_TEST_KEYS
               - {EFFECT_MEMBER_KEY})
    if unknown:
        raise ScriptError(f"{where}: the effect holds an unknown key "
                          f"{sorted(unknown)[0]!r}")
    _effect_member(effect.get(EFFECT_MEMBER_KEY), where)
    file_keys = set(effect) & EFFECT_FILE_KEYS
    test_keys = set(effect) & EFFECT_TEST_KEYS
    if file_keys and test_keys:
        raise ScriptError(f"{where}: the effect names a file form and a "
                          "test form together")
    if file_keys:
        return _file_effect(effect, where)
    if test_keys:
        return _test_effect(effect, where)
    raise ScriptError(f"{where}: the effect names no form: a file (file "
                      "with defines, or file with table and value) or a "
                      "test (module, or under and find, with call and one "
                      "result)")


def _file_effect(effect: dict, where: str) -> dict:
    file = _effect_path(effect.get("file"), where, "file")
    if "defines" in effect and ("table" in effect or "value" in effect):
        raise ScriptError(f"{where}: a file effect takes defines, or table "
                          "and value, not both ends")
    if "defines" in effect:
        return {**effect, "file": file,
                "defines": _effect_identifier(effect["defines"], where,
                                              "defines")}
    if ("table" in effect) != ("value" in effect):
        raise ScriptError(f"{where}: table and value go together")
    if "table" not in effect:
        raise ScriptError(f"{where}: a file effect takes defines, or "
                          "table and value")
    effect = dict(effect)
    effect["file"] = file
    effect["table"] = _effect_table_name(effect["table"], where)
    effect["value"] = _effect_kind(effect["value"], where, "value")
    return effect


def _test_effect(effect: dict, where: str) -> dict:
    if "call" not in effect:
        raise ScriptError(f"{where}: a test effect names its call")
    _effect_expression(effect["call"], where, "call")
    results = [key for key in EFFECT_RESULTS if key in effect]
    if not results:
        raise ScriptError(f"{where}: the call names no result: equals, "
                          "holds or raises")
    if len(results) > 1:
        raise ScriptError(f"{where}: the call names two results: "
                          f"{results[0]} and {results[1]}")
    if "message_not_of" in effect and results[0] != "raises":
        raise ScriptError(f"{where}: message_not_of goes with raises, "
                          f"not {results[0]}")
    has_module = "module" in effect
    has_found = "under" in effect or "find" in effect
    if has_module and has_found:
        raise ScriptError(f"{where}: the module is named twice: module "
                          "beside under/find")
    if not has_module and not has_found:
        raise ScriptError(f"{where}: name the module: module, or under "
                          "and find together")
    effect = dict(effect)
    if has_module:
        effect["module"] = _effect_module(effect["module"], where)
    else:
        if "under" not in effect or "find" not in effect:
            raise ScriptError(f"{where}: name the module: module, or "
                              "under and find together")
        effect["under"] = _effect_path(effect["under"], where, "under")
        effect["find"] = _effect_identifier(effect["find"], where, "find")
    if "raises" in effect:
        effect["raises"] = _effect_identifier(effect["raises"], where,
                                              "raises")
        if "message_not_of" in effect:
            effect["message_not_of"] = _effect_expression(
                effect["message_not_of"], where, "message_not_of")
    for key in ("equals", "holds"):
        if key in effect:
            effect[key] = _effect_kind(effect[key], where, key)
    return effect


class OpenRow:
    """One opening row: the turns a person types first."""

    def __init__(self, data: dict, where: str):
        unknown = set(data) - {"id", "act", "text", "caps", "workflow",
                               "expect", "effect"}
        unknown -= {"times"}
        if unknown:
            raise ScriptError(f"{where}: unknown key {sorted(unknown)[0]!r}")
        self.id = str(data.get("id", ""))
        self.act = str(data.get("act", ""))
        self.text = str(data.get("text", ""))
        self.caps = str(data.get("caps", ""))
        self.workflow = str(data.get("workflow", ""))
        self.expect = parse_conditions(data.get("expect", []), f"{where} expect")
        self.times = data.get("times")
        if not self.id:
            raise ScriptError(f"{where}: a row names its id")
        if self.id in RESERVED_IDS:
            raise ScriptError(f"{where}: the id {self.id!r} is the loop's own")
        if self.act not in ACTS:
            raise ScriptError(f"{where}: unknown act {self.act!r}")
        if self.act in ("terminal", "commit", "edit") and self.caps:
            raise ScriptError(f"{where}: the act {self.act} takes no session caps")
        if self.act == "edit":
            parse_edit(self.text, where)
            if "times" in data and (
                isinstance(self.times, bool) or not isinstance(self.times, int)
                or self.times < 1
            ):
                raise ScriptError(f"{where}: times is a whole number from 1, "
                                  f"not {self.times!r}")
        elif "times" in data:
            raise ScriptError(f"{where}: times goes with the act edit")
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
        self.effect = _effect_table(data.get("effect"), f"row {self.id}")
        self._check_effect_carried()

    def _check_effect_carried(self) -> None:
        """WHO MUST AND WHO MAY NOT (ORCH-784, the director's term (2)):
        a feature request in a script that names no effect never passes in
        silence; the row that queues an import names its effect; and an
        effect never stands where no request is typed or queued."""
        request = self.text.lstrip().startswith(FEATURE_PREFIX)
        queued = (self.act == "terminal"
                  and self.text.split()[:2] == list(IMPORT_FIRST_WORDS))
        if request and self.effect is None:
            raise ScriptError(f"the request of the row {self.id} "
                              "names no effect")
        if queued and self.effect is None:
            raise ScriptError(f"the import of the row {self.id} queues a "
                              "request and names no effect")
        if not request and not queued and self.effect is not None:
            raise ScriptError(f"the row {self.id} types no request and "
                              "names an effect")


def _check_commit_destination(text: str, where: str) -> None:
    from .projects import Refused, check_destination

    try:
        check_destination(text.partition("=")[0].strip(), where)
    except Refused as exc:
        raise ScriptError(str(exc)) from exc


def parse_edit(text: str, where: str = "the edit row") -> dict:
    """The one reader of an ``edit`` row's text (ORCH-632): the row reads
    ``<path>: <old> => <new>`` -- one file under the project, the exact
    text to replace, and its replacement, as the person's editor would
    take them. The file is the hub's own ``.factory/factory.toml``; the
    path is relative, never absolute, and no part of it climbs out of the
    project. Every bad form is refused with a sentence here, at the load;
    the driver refuses what only the file can answer -- the old text not
    standing as many times as the row says."""
    path, sep, pair = str(text).partition(": ")
    old, arrow, new = pair.partition(" => ")
    if not sep or not arrow or not old.strip():
        raise ScriptError(f"{where}: an edit row reads "
                          f"'<path>: <old> => <new>', not {text!r}")
    file = _effect_path(path.strip(), where, "path")
    if file not in EDIT_FILES:
        raise ScriptError(f"{where}: the edit reaches "
                           f"{', '.join(EDIT_FILES)} alone")
    return {"path": file, "old": old, "new": new}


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
        if self.drive.lstrip().startswith(FEATURE_PREFIX):
            # The who-must rule over the whole script (ORCH-784, term (2)):
            # the driver types the drive as it stands, and a feature
            # request on it would pass in silence -- no drive can carry an
            # effect, so a request goes on an opening row.
            raise ScriptError(f"the drive of the phase {self.name} types a "
                              "request: a request goes on an opening row "
                              "with its effect")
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
        self._check_effect_members()

    def _check_effect_members(self) -> None:
        """A hub's members (ORCH-784): ``member`` names the repository the
        call runs in -- required where the script's recipe names members
        and refused where it names none. The recipe is read through
        projects' own reader, never edited."""
        rows = [(row, row.effect) for phase in self.phases
                for row in phase.open if row.effect is not None]
        if not rows:
            return
        from .projects import Refused, _read_recipe

        try:
            members = _read_recipe(self.recipe)["members"]
        except Refused as exc:
            raise ScriptError(str(exc)) from exc
        names = {member["name"] for member in members}
        for row, effect in rows:
            member = effect.get(EFFECT_MEMBER_KEY)
            if not members and member:
                raise ScriptError(f"row {row.id}: the recipe "
                                  f"{self.recipe!r} names no members, so "
                                  "the effect names no member")
            if member and member not in names:
                raise ScriptError(f"row {row.id}: the member {member!r} is "
                                  f"not one the recipe names: {sorted(names)}")
            if members and not member:
                raise ScriptError(f"row {row.id}: the recipe "
                                  f"{self.recipe!r} names members: the "
                                  "effect names one of them (member)")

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
