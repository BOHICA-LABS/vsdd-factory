"""The ``[flags]`` keys: the loader's table, the checks and the readers
(package F1; config/flags.md, tables/flag-config-keys.toml).

Two tables of ``factory.toml`` hold the keys: ``[flags]``, a person's,
carrying :data:`PERSON_KEYS`; and ``[flags.approved]``, the survey's,
carrying every key but ``require``. One value for a key (plan D2): the
person's where a person wrote it, else the approved table's, else the
default; a key of :data:`REPO_KEYS` also reads the ``[[repo]]`` entry's
``flags`` first and ``[flags.approved.repo.<name>]`` second, for the member
repository ``repo``.

``check`` and ``parse`` raise :class:`~vsdd.config.ConfigError` and nothing
else; an invalid value is never silently ``off`` (plan S5). Every pattern
compiles and a read, test or definition pattern carries the named group
``key`` — :func:`pattern_problem` is the one test of a pattern, and the
loader and F-CHOICE apply it alike.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..config import ConfigError, ENV_NAME_RE

__all__ = [
    "KEYS",
    "PERSON_KEYS",
    "REPO_KEYS",
    "REQUIRE",
    "Key",
    "check",
    "compiled",
    "overrides",
    "parse",
    "pattern_problem",
    "requires_flag",
    "samples",
    "state",
    "value",
]


@dataclass(frozen=True)
class Key:
    """One row of the configuration key table
    ([[table:flag-config-keys]])."""

    name: str
    kind: str
    set_by: str
    override: bool
    default: object
    choices: tuple = ()
    repo: bool = False


_REQUIRE = ("marked", "high-risk", "existing", "all")
_REMOVAL = ("human", "auto")
_SOURCE = ("existing", "named", "researched", "home-built")
_STANDARD = ("openfeature", "partial", "none")
_CONTRACT_NAMES = ("fallback", "startup", "kill_switch", "offline")

KEYS: tuple[Key, ...] = (
    Key("enabled", "bool", "proposal", True, None),
    Key("require", "choice", "person", False, "high-risk", choices=_REQUIRE),
    Key("interface", "list", "proposal", True, ()),
    Key("read_patterns", "patterns", "proposal", True, ()),
    Key("bypass_patterns", "regexes", "proposal", True, ()),
    Key("test_patterns", "patterns", "proposal", True, ()),
    Key("definitions", "list", "proposal", True, ()),
    Key("definition_patterns", "patterns", "proposal", True, ()),
    Key("definitions_check", "str", "proposal", True, ""),
    Key("runbook", "str", "proposal", True, ""),
    Key("key_env", "envs", "proposal", True, ()),
    Key("key_patterns", "regexes", "proposal", True, ()),
    Key("override_env", "env", "proposal", True, ""),
    Key("kill_switch_seconds", "int", "proposal", True, None),
    Key("removal", "choice", "proposal", True, "human", choices=_REMOVAL),
    Key("repo", "table", "proposal", True, None, repo=True),
    Key("detected", "bool", "proposal", False, None),
    Key("declined", "str", "proposal", False, None),
    Key("source", "choice", "proposal", False, None, choices=_SOURCE),
    Key("decision", "adr", "proposal", False, None),
    Key("standard", "choice", "proposal", False, None, choices=_STANDARD),
    Key("contracts", "contracts", "proposal", False, None),
)

_BY_NAME = {key.name: key for key in KEYS}

#: The four values of ``require`` (config/flags.md); the shipped default is
#: one of them and the loader refuses a fifth.
REQUIRE = _REQUIRE

#: ``require`` and every override key but ``repo``: what a person may write
#: in ``[flags]`` (plan 3.3).
PERSON_KEYS: frozenset[str] = frozenset(
    key.name for key in KEYS if key.set_by == "person" or (key.override and not key.repo)
)

#: The eight keys a member repository may have its own values of
#: ([[table:flag-config-keys]], the row ``flags.repo.<name>``).
_REPO_KEYS: tuple[str, ...] = (
    "interface",
    "read_patterns",
    "bypass_patterns",
    "test_patterns",
    "definitions",
    "definition_patterns",
    "definitions_check",
    "runbook",
)

REPO_KEYS: frozenset[str] = frozenset(_REPO_KEYS)


def _adr_id_re() -> re.Pattern:
    """The ``id`` cell of ``[adr]``, compiled: the one home of the decision
    record's shape (plan 3.4, "One home")."""
    from ..policy import load as load_policy

    cell = load_policy("artifacts")["adr"]["id"]
    return re.compile(cell)


def samples() -> dict[str, object]:
    """For the configuration-schema parity helper (promise P10): a value the
    loader takes, dotted, for each schema path of the three tables where the
    loader is stricter than the schema node alone."""
    keyed = "(?P<key>a+)"
    plain = "a+"
    out: dict[str, object] = {
        "flags.enabled": False,
        "flags.require": "high-risk",
        "flags.interface": ["src/flags/**"],
        "flags.read_patterns": [keyed],
        "flags.bypass_patterns": [plain],
        "flags.test_patterns": [keyed],
        "flags.definition_patterns": [keyed],
        "flags.definitions": ["defs/flags/**"],
        "flags.definitions_check": "",
        "flags.runbook": "runbook.md",
        "flags.key_env": ["FLAG_SOURCE_KEY"],
        "flags.key_patterns": [plain],
        "flags.override_env": "FLAGS_OVERRIDE",
        "flags.kill_switch_seconds": 30,
        "flags.removal": "human",
        "flags.approved.enabled": True,
        "flags.approved.interface": [],
        "flags.approved.read_patterns": [keyed],
        "flags.approved.bypass_patterns": [plain],
        "flags.approved.test_patterns": [keyed],
        "flags.approved.definition_patterns": [keyed],
        "flags.approved.definitions": [],
        "flags.approved.definitions_check": "",
        "flags.approved.runbook": "",
        "flags.approved.key_env": [],
        "flags.approved.key_patterns": [plain],
        "flags.approved.override_env": "FLAGS_OVERRIDE",
        "flags.approved.kill_switch_seconds": 30,
        "flags.approved.removal": "human",
        "flags.approved.detected": True,
        "flags.approved.declined": "we do not want flags",
        "flags.approved.source": "existing",
        "flags.approved.decision": "ADR-001",
        "flags.approved.standard": "openfeature",
        "flags.approved.contracts": {
            "fallback": "BC-1.00.001",
            "startup": "BC-1.00.002",
            "kill_switch": "BC-1.00.003",
            "offline": "BC-1.00.004",
        },
        # A member of the open map flags.approved.repo.<name>: the parity
        # helper builds the member from the schema node and only the name
        # rides in the sample - the name the helper's own repo item carries.
        "flags.approved.repo.x": {},
        "repo.flags.interface": [],
        "repo.flags.read_patterns": [keyed],
        "repo.flags.bypass_patterns": [plain],
        "repo.flags.test_patterns": [keyed],
        "repo.flags.definition_patterns": [keyed],
        "repo.flags.definitions": [],
        "repo.flags.definitions_check": "",
        "repo.flags.runbook": "",
    }
    return out


# ------------------------------------------------------------------ checks ---


def _where_key(where: str, key: str) -> str:
    return f"{where}.{key}"


def _one_problem(key: Key, value, where: str):
    """The refusal of one key's value against its row, or ``None``."""
    kind = key.kind
    if kind == "bool":
        if not isinstance(value, bool):
            return f"{where} must be true or false, got {value!r}"
        return None
    if kind == "int":
        if isinstance(value, bool) or not isinstance(value, int):
            return f"{where} must be an integer, got {value!r}"
        if value < 0:
            return f"{where} must be at least 0, got {value!r}"
        return None
    if kind == "str":
        if not isinstance(value, str):
            return f"{where} must be a string, got {type(value).__name__}"
        return None
    if kind == "choice":
        if not isinstance(value, str) or value not in key.choices:
            joined = "|".join(key.choices)
            return f"{where} must be one of {joined}, got {value!r}"
        return None
    if kind == "adr":
        if value == "":
            return None  # the flat empty form: the decision is unset
        if not isinstance(value, str) or not _adr_id_re().fullmatch(value):
            return f"{where} is no decision record id (the adr id cell), got {value!r}"
        return None
    if kind == "env":
        if value == "":
            return None  # the flat empty form a writer leaves
        if not isinstance(value, str) or not ENV_NAME_RE.fullmatch(value):
            return f"{where} is no environment name, got {value!r}"
        return None
    if kind in ("list", "patterns", "regexes", "envs"):
        if value == "":
            return None  # the flat empty form a writer leaves
        if not isinstance(value, list):
            return f"{where} must be a list, got {type(value).__name__}"
        for index, item in enumerate(value):
            if kind == "envs":
                if not isinstance(item, str) or not ENV_NAME_RE.fullmatch(item):
                    return f"{where}[{index}] is no environment name, got {item!r}"
                continue
            if not isinstance(item, str):
                return f"{where}[{index}] must be a string, got {type(item).__name__}"
            if kind in ("patterns", "regexes"):
                problem = pattern_problem(key.name, item)
                if problem is not None:
                    # pattern_problem names the key; the table and the index
                    # join it here
                    return f"{where}[{index}]: {problem.split(': ', 1)[1]}"
        return None
    if kind == "contracts":
        if not isinstance(value, dict):
            return f"{where} must be a table, got {type(value).__name__}"
        for name, item in value.items():
            if name not in _CONTRACT_NAMES:
                joined = ", ".join(_CONTRACT_NAMES)
                return f"{where}.{name}: unknown contract (known: {joined})"
            if not isinstance(item, str):
                return f"{where}.{name} must be a string, got {type(item).__name__}"
        return None
    return f"{where}: unknown kind {kind!r}"


def pattern_problem(key: str, text: str) -> str | None:
    """The one test of a pattern, applied by the loader and by F-CHOICE
    alike: ``None`` when ``text`` compiles, else the reason, naming the
    key. A read, test or definition pattern must also carry the named group
    ``key`` (plan D4)."""
    try:
        pattern = re.compile(text)
    except (re.error, RecursionError, OverflowError) as exc:
        return f"{key}: the pattern does not compile: {exc}"
    if key in ("read_patterns", "test_patterns", "definition_patterns"):
        if "key" not in pattern.groupindex:
            return (
                f"{key}: the pattern has no named group `key`; "
                "write (?P<key>...)"
            )
    return None


def _membership_problem(key: str, table: str) -> str | None:
    if table == "person":
        if key not in PERSON_KEYS:
            if key in _BY_NAME and key != "require":
                return (
                    f"[flags].{key} is the survey's, in [flags.approved]; "
                    "remove the line"
                )
            return f"[flags].{key}: unknown key"
        return None
    # approved: every key but require
    if key == "require":
        return "require is a person's key; write it in [flags]"
    if key not in _BY_NAME:
        return f"[flags.approved].{key}: unknown key"
    return None


def _repo_flags_problem(flags: object, where: str) -> str | None:
    """One repository's flags table against the keys of
    :data:`REPO_KEYS` and their rows, or ``None``: the loop of
    :func:`parse`, shared with :func:`check` (a table carrying its
    ``repo`` subtable validates as written)."""
    if not isinstance(flags, dict):
        return f"{where} must be a table"
    for key in flags:
        if key not in _REPO_KEYS:
            joined = ", ".join(_REPO_KEYS)
            return f"{where}.{key}: unknown key (known: {joined})"
    for key, value in flags.items():
        problem = _one_problem(_BY_NAME[key], value, f"{where}.{key}")
        if problem:
            return problem
    return None


def check(table, role: str, where: str = "[flags]") -> dict:
    """One table as written, once valid: ``role`` ``"person"`` for
    ``[flags]``, ``"approved"`` for ``[flags.approved]``. Raises
    :class:`ConfigError` naming ``<table>.<key>``; returns the table's keys
    without the subtables, which the caller splits out. An approved table's
    ``repo`` subtable validates as written, through the loop of
    :func:`parse`."""
    if not isinstance(table, dict):
        raise ConfigError(f"{where} must be a table, got {type(table).__name__}")
    cleaned: dict = {}
    for key, value in table.items():
        if not isinstance(key, str):  # pragma: no cover - TOML keys are strings
            raise ConfigError(f"{where}.{key}: unknown key")
        membership = _membership_problem(key, role)
        if membership:
            raise ConfigError(membership)
        if role == "approved" and key == "repo":
            # the approved repository map: every member through the
            # REPO_KEYS loop, the declared names being the caller's to give
            if not isinstance(value, dict):
                raise ConfigError(f"{where}.repo must be a table of repositories")
            for name, flags in value.items():
                problem = _repo_flags_problem(flags, f"{where}.repo.{name}")
                if problem:
                    raise ConfigError(problem)
            cleaned[key] = value
            continue
        problem = _one_problem(_BY_NAME[key], value, f"{where}.{key}")
        if problem:
            raise ConfigError(problem)
        cleaned[key] = value
    return cleaned


# ------------------------------------------------------------------- parse ---


def parse(table, repo_tables, repos, where: str = "[flags]") -> dict:
    """The value of ``cfg.data["flags"]`` (plan 3.3): ``table`` the raw
    ``[flags]`` table with ``approved`` inside; ``repo_tables`` the
    ``(name, flags)`` pairs taken from the ``[[repo]]`` entries;
    ``repos`` the declared repository names. Raises
    :class:`ConfigError` and nothing else."""
    if table is None:
        table = {}
    if not isinstance(table, dict):
        raise ConfigError(f"{where} must be a table, got {type(table).__name__}")
    table = dict(table)
    approved_raw = table.pop("approved", {})
    if not isinstance(approved_raw, dict):
        raise ConfigError(f"{where}.approved must be a table")
    approved_raw = dict(approved_raw)
    approved_repo_raw = approved_raw.pop("repo", {})
    person = check(table, "person", where)
    approved = check(approved_raw, "approved", f"{where}.approved")

    repo: dict = {}
    for name, flags in repo_tables:
        problem = _repo_flags_problem(flags, f"[[repo]] {name}.flags")
        if problem:
            raise ConfigError(problem)
        repo[str(name)] = dict(flags)

    approved_repo: dict = {}
    if not isinstance(approved_repo_raw, dict):
        raise ConfigError(f"{where}.approved.repo must be a table of repositories")
    declared = set(repos)
    for name, flags in approved_repo_raw.items():
        if name not in declared:
            raise ConfigError(f"{where}.approved.repo.{name}: no repository of that name")
        problem = _repo_flags_problem(flags, f"{where}.approved.repo.{name}")
        if problem:
            raise ConfigError(problem)
        approved_repo[str(name)] = dict(flags)
    if approved_repo:
        # approved as written: no repository map is no map (plan 3.3, row 1)
        approved["repo"] = approved_repo

    values = {}
    for key in KEYS:
        if key.repo:
            continue
        values[key.name] = _project_value({"person": person, "approved": approved}, key.name)
    return {
        "state": _state_of(values, approved),
        "person": person,
        "approved": approved,
        "repo": repo,
        "values": values,
        "overrides": sorted(
            [key for key in person if key != "require"]
            + [f"repo.{name}.{key}" for name, flags in repo.items() for key in flags]
        ),
    }


def _project_value(source: dict, key: str) -> object:
    """One value for a key by plan D2: the person's where a person wrote it,
    else the approved table's, else the default. A list kind's default is
    projected as a fresh list each call (the shipped default is a tuple),
    so no two loads share one mutable object (WR-flags-core-C1-1)."""
    row = _BY_NAME[key]
    person = source.get("person", {})
    approved = source.get("approved", {})
    if key in person:
        return person[key]
    if key in approved:
        return approved[key]
    if row.kind in ("list", "patterns", "regexes", "envs"):
        return list(row.default)
    return row.default


def _state_of(values: dict, approved: dict) -> str:
    """The three states by plan D3, from the project's values."""
    if values.get("enabled") is not True:
        return "off"
    if approved.get("decision"):
        return "on"
    return "requested"


# ----------------------------------------------------------------- readers ---


def state(config: dict) -> str:
    """The project's state, ``off``, ``requested`` or ``on``, from
    ``cfg.data["flags"]`` (plan D3)."""
    return str(config.get("state", "off"))


def value(config: dict, key: str, repo: str = "") -> object:
    """One key's value by plan D2; with ``repo``, for a key of
    :data:`REPO_KEYS`, the repository's own value first, then the approved
    ``repo.<name>`` table's, then the project's."""
    if repo and key in REPO_KEYS:
        own = config.get("repo", {}).get(repo, {})
        if key in own:
            return own[key]
        approved_repo = config.get("approved", {}).get("repo", {}) or {}
        theirs = approved_repo.get(repo, {})
        if key in theirs:
            return theirs[key]
    return _project_value(config, key)


def overrides(config: dict) -> list[str]:
    """Every override in force, sorted: each key of the person's table but
    ``require``, and each repository key."""
    return sorted(
        [key for key in config.get("person", {}) if key != "require"]
        + [
            f"repo.{name}.{key}"
            for name, flags in config.get("repo", {}).items()
            for key in flags
        ]
    )


def compiled(config: dict, key: str, repo: str = "") -> tuple[re.Pattern, ...]:
    """The key's patterns, compiled: an empty tuple for an unset or empty
    key. A pattern that does not compile is a :class:`ConfigError` naming
    the key."""
    raw = value(config, key, repo)
    if raw is None or raw == "":
        return ()
    if not isinstance(raw, list):
        raw = [raw]
    out = []
    for index, text in enumerate(raw):
        problem = pattern_problem(key, str(text))
        if problem is not None:
            raise ConfigError(problem)
        try:
            out.append(re.compile(str(text)))
        except (re.error, RecursionError, OverflowError) as exc:
            raise ConfigError(f"{key}[{index}]: the pattern does not compile: {exc}") from exc
    return tuple(out)


def requires_flag(require: str, *, kind: str, criticality: str, product_exists: bool) -> bool:
    """Whether a story must ship behind a flag, by the table of
    config/flags.md. ``require`` outside :data:`REQUIRE` is a
    :class:`ValueError`."""
    if require not in _REQUIRE:
        raise ValueError(f"require must be one of {'|'.join(_REQUIRE)}, got {require!r}")
    risky = kind in ("feature", "port")
    if require == "marked":
        return False
    if require == "high-risk":
        return risky and criticality in ("critical", "high") and product_exists
    if require == "existing":
        return risky and product_exists
    return risky
