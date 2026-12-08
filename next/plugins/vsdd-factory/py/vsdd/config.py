"""Loads and validates the project configuration, ``.factory/factory.toml``
(state.md 2.12).

The file exists if and only if the project is initialised for 1.0. A person
edits it; code reads it. The one key list is the shipped key tables
(``spec/tables/config-keys.toml`` and its satellites); the annotated example in
``spec/topics/project-configuration.md`` shows the sections and their defaults,
it is not the list. An unknown key or a wrong type is an error, never a
relaxation: an invalid value never
loosens a gate. That includes the free-form-looking sections: ``[[component]]``,
``[[reference]]``, ``[[repo]]`` and ``[discover]`` each accept exactly the keys
the example shows, and ``[caps]`` names come from the shipped artifact registry
(``py/vsdd/policy/artifacts.toml``), which also fixes the "at most twice its
default" bound.

Standard library only (``tomllib`` is 3.11+, the floor). Behaviour notes:

- defaults: unset keys take their design default, so a project file carries
  only the keys it cares about; arrays of tables replace the default empty
  list; ``caps.waived`` survives a ``[caps]`` that does not name it,
- ranges: counts, attempts, passes and minutes are at least 1 — ``spikes.per_step``
  and ``spikes.per_run`` also take 0, where 0 means an agent starts no spike
  (decision D34, config/spikes.md); ratios
  (``holdout.*``, ``mutation.kill_rate``) lie in 0..1 — an out-of-range value
  never loosens a gate silently,
- floats: ``holdout.*`` and ``mutation.kill_rate`` accept an integer where a
  float is expected (TOML ``1`` for ``1.0``); ``schema`` must be the integer 1,
- ``[hooks]``: an unknown rule, key or bad value under ``[hooks.rules.*]`` does
  not disable anything and does not invalidate the whole file — the rule falls
  back to its built-in defaults and the problem is reported on
  :attr:`Config.hook_problems` for the runner to log as ``config.invalid``
  (hooks.md 2.6),
- ``[[repo]]`` entries may carry their own ``branches``, ``commands``,
  ``paths``, ``release`` and ``delivery`` tables, validated through the same
  code paths as the top-level sections (state.md 2.12: the same keys as the
  top level), and only in a ``layout = "hub"`` project,

The survey returns limits under the names the workflow prelude uses (blueprint
4.12); :meth:`Config.prelude_limits` is that mapping, and a test fails on an
unknown name.
"""

from __future__ import annotations

import dataclasses
import posixpath
import re
import tomllib
from pathlib import Path

__all__ = [
    "Config",
    "ConfigError",
    "DEFAULT_SCOPE",
    "DEFAULT_STRENGTH",
    "Leaf",
    "STRENGTH",
    "TEXT_KINDS",
    "absolute_path_faults",
    "is_absolute_path",
    "path_class_fault",
    "read_dot_slash_away",
    "is_table_key",
    "load",
    "loads",
    "leaf",
]

SCHEMA_VERSION = 1

# leaf kinds
STR = "str"
INT = "int"
INT0 = "int0"  # an integer of at least 0: a limit where 0 means "none" (decision D34)
INT1 = "int1"  # an integer of at least 1: a count, attempt, pass or number of minutes
FLOAT = "float"
UNIT_RATIO = "unit_ratio"  # a ratio in 0..1
BOOL = "bool"
STR_LIST = "str_list"
STRENGTH = "strength"  # a string among _HOOK_RULE_STRENGTHS (topics/rule-tuning.md)

#: The kinds whose ``config set`` value is the argument as typed, never
#: parsed as one TOML value (plan 3.2): a string, and a rule strength.
TEXT_KINDS = (STR, STRENGTH)

_COMMAND_KEYS = (
    "build",
    "test",
    "test_report",
    "lint",
    "format_check",
    "run",
    "ui_check",
    "docs_check",
    "mutation",
    "scan",
    "audit",
    "bench",
    "proofs",
    # The measured checks and their report keys (findings P3COV-04, P3OPS-11).
    "fidelity",
    "fuzz",
    "coverage",
    "integration",
    "lint_report",
    "format_report",
    "scan_report",
)

_PATH_CLASSES = ("tests", "harness", "ci", "repo_config", "manifests", "docs", "source")

_LOCKED_HOOK_RULES = (
    "read-walls",
    "write-scopes",
    "gate-guard",
    "decisions",
    "script-origin",
    "step-results",
    "session-briefing",
)

_HOOK_RULE_STRENGTHS = ("block", "advise", "off")

#: The public hook defaults (finding WR-session-rules-F2-1): the one home of
#: both. ``vsdd.hooks.model`` sets its ``DEFAULT_STRENGTH`` and
#: ``DEFAULT_SCOPE`` from these, and the loader itself falls back to them.
DEFAULT_STRENGTH = "block"
DEFAULT_SCOPE = "off"

_AUTO_ALLOW_KEYS = ("scope",)
_AUTO_ALLOW_SCOPES = ("off", "core", "extended")

# The keys a rule takes of its own (config/hooks.md); strength belongs to
# every tunable rule and is validated apart. A rule id the runner does not
# know is the hook runner's check, not the loader's.
_HOOK_RULE_OWN_KEYS: dict[str, tuple] = {
    "bash-git": (("attribution", STRENGTH),),
    "bash-destructive": (("allow_pr_close", BOOL),),
    "secrets": (("secret_globs", STR_LIST),),
    "purity-advice": (("pure_paths", STR_LIST), ("side_effect_patterns", STR_LIST)),
}


def _refresh_protected_paths(data: dict) -> None:
    """The protected-paths default follows ``[release]`` (finding AU-T2-15):
    ``.github/**``, ``.env*``, ``CODEOWNERS``, then the files ``[release]``
    names — the change log and each version file."""
    release = data["release"]
    seen: list[str] = []
    for path in (
        ".github/**",
        ".env*",
        "CODEOWNERS",
        release["changelog"],
        *[entry["path"] for entry in release["version_files"]],
    ):
        if path not in seen:
            seen.append(path)
    data["delivery"]["protected_paths"] = seen


def _sec(**keys) -> dict:
    return keys


# section -> key -> (default, kind) or (default, kind, (choices,))
SPECS: dict[str, dict[str, tuple]] = {
    "project": _sec(
        name=("", STR),
        languages=([], STR_LIST),
        ui=(False, BOOL),
        layout=("single", STR, ("single", "hub")),
    ),
    "branches": _sec(
        integration=("develop", STR),
        release=("main", STR),
        protected=(["main"], STR_LIST),
        story=("story/{id}", STR),
        spike=("spike/{name}", STR),
    ),
    "commands": _sec(**{key: ("", STR) for key in _COMMAND_KEYS}),
    "paths": _sec(**{key: ([], STR_LIST) for key in _PATH_CLASSES}),
    "delivery": _sec(
        mode=("pr", STR, ("pr", "local")),
        ci=("required", STR, ("required", "none")),
        merge=("auto", STR, ("auto", "human")),
        merge_strategy=("squash", STR),
        protected_paths=(
            [".github/**", ".env*", "CODEOWNERS", "CHANGELOG.md"],
            STR_LIST,
        ),
        dependency_changes=("human", STR, ("human", "auto")),
        ci_wait_minutes=(30, INT1),
    ),
    "convergence": _sec(passes=(3, INT1), rounds=(3, INT1)),
    "limits": _sec(
        agents_per_run=(900, INT1),
        agents_per_story=(40, INT1),
        stories_per_wave_run=(24, INT1),
        step_attempts=(2, INT1),
        delivery_rounds=(3, INT1),
        gate_minutes=(60, INT1),
        parallel_gates=(4, INT1),
        failed_runs_before_stuck=(2, INT1),
        # The fuzz time box, in seconds: the hole {seconds} of a non-empty
        # commands.fuzz is filled from it (finding P3COV-04, decision D8).
        fuzz_seconds=(300, INT1),
    ),
    "spikes": _sec(
        per_step=(2, INT0),
        per_run=(6, INT0),
        per_day=(20, INT1),
        minutes=(20, INT1),
        max_open=(3, INT1),
        retain_days=(14, INT1),
    ),
    "holdout": _sec(
        mean_min=(0.85, UNIT_RATIO),
        must_pass_min=(0.6, UNIT_RATIO),
        stddev_max=(0.15, UNIT_RATIO),
        rotation=(0.8, UNIT_RATIO),
        batch=(12, INT1),
    ),
    "mutation": _sec(
        kill_rate=({"critical": 0.95, "high": 0.90, "medium": 0.80, "low": 0.70}, "crit_floats"),
    ),
    "stops": _sec(
        plan=("auto", STR, ("auto", "always")),
        plan_ceiling_agents=(600, INT1),
    ),
    "evidence": _sec(wave_demo=(False, BOOL), final_demo=(False, BOOL)),
    "maintain": _sec(sweeps=([], STR_LIST), fixes_per_run=(10, INT1)),
    "release": _sec(
        version_files=([], "version_files"),
        changelog=("CHANGELOG.md", STR),
        tag_format=("v{version}", STR),
        publish=([], STR_LIST),
        github_release=(True, BOOL),
    ),
    "state": _sec(
        push=(True, BOOL),
        lock_stale_minutes=(20, INT1),
        retain_runs_days=(30, INT1),
        prune_closed_cycles=(True, BOOL),
    ),
    "notify": _sec(
        channel=("none", STR, ("none", "github-issue", "command")),
        command=("", STR),
    ),
    "hooks": _sec(
        main_session_wall=(True, BOOL),
        log_retention_days=(30, INT1),
        rules=({}, "hook_rules"),
    ),
    # Measured-check thresholds (finding P3COV-04, decision D8): the loader
    # hosts the keys; the checks that read them are other units'.
    "coverage": _sec(min=({}, "crit_floors")),
    "perf": _sec(regression_pct=(10, INT1)),
    "team": _sec(enabled=(False, BOOL), min_plugin=("", STR)),
}

#: The sections outside :data:`SPECS` that are still tables: whole sections
#: or lists of tables a person edits in an editor (command:config-set names
#: that remedy). ``flags`` is parsed by ``vsdd.flags.settings``, not by rows
#: of :data:`SPECS` (plan D1): two tables and an unset ``enabled`` do not fit
#: a leaf table.
_FREEFORM_SECTIONS = ("caps", "component", "reference", "repo", "discover", "flags")

_KILL_RATE_CRITICALITIES = ("critical", "high", "medium", "low")


def _defaults() -> dict:
    data: dict = {"schema": SCHEMA_VERSION}
    for section, keys in SPECS.items():
        data[section] = {key: spec[0] for key, spec in keys.items()}
    data["commands"]["env"] = {}
    data["discover"] = {"source": []}
    data["caps"] = {"waived": []}
    data["component"] = []
    data["reference"] = []
    data["repo"] = []
    return data


class ConfigError(ValueError):
    """The configuration file is outside the key table; the briefing reports it."""


def _type(value: object) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "table"
    return type(value).__name__


def _check_scalar(value: object, kind: str, where: str) -> object:
    if kind == STR:
        if not isinstance(value, str):
            raise ConfigError(f"{where} must be a string, got {_type(value)}")
        return value
    if kind == INT0:
        # 0 is a legal value where it means "agents start none" (decision D34)
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"{where} must be an integer, got {_type(value)}")
        if value < 0:
            raise ConfigError(f"{where} must be at least 0, got {value}")
        return value
    if kind == INT:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"{where} must be an integer, got {_type(value)}")
        return value
    if kind == INT1:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"{where} must be an integer, got {_type(value)}")
        if value < 1:
            raise ConfigError(f"{where} must be at least 1, got {value}")
        return value
    if kind == FLOAT:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError(f"{where} must be a number, got {_type(value)}")
        return float(value)
    if kind == UNIT_RATIO:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError(f"{where} must be a number, got {_type(value)}")
        number = float(value)
        if not 0.0 <= number <= 1.0:
            raise ConfigError(f"{where} must lie between 0 and 1, got {value}")
        return number
    if kind == BOOL:
        if not isinstance(value, bool):
            raise ConfigError(f"{where} must be a boolean, got {_type(value)}")
        return value
    if kind == STR_LIST:
        if not isinstance(value, list) or any(
            isinstance(item, bool) or not isinstance(item, str) for item in value
        ):
            raise ConfigError(f"{where} must be a list of strings, got {_type(value)}")
        return list(value)
    if kind == STRENGTH:
        if not isinstance(value, str) or value not in _HOOK_RULE_STRENGTHS:
            raise ConfigError(
                f"{where} must be one of {'|'.join(_HOOK_RULE_STRENGTHS)}, got {value!r}"
            )
        return value
    raise ConfigError(f"{where}: unknown kind {kind!r}")


def _apply_leaf(target: dict, spec: tuple, value: object, where: str) -> None:
    key = where.rsplit(".", 1)[-1]
    if len(spec) >= 3 and isinstance(spec[2], tuple):
        checked = _check_scalar(value, spec[1], where)
        if checked not in spec[2]:
            raise ConfigError(
                f"{where} must be one of {'|'.join(spec[2])}, got {checked!r}"
            )
        target[key] = checked
    else:
        target[key] = _check_scalar(value, spec[1], where)


def _composite_handlers(target: dict, section: str, problems: dict | None) -> dict:
    """The keys of ``section`` whose values are not plain leaves, with the
    container they write into (``target``), so a per-repo override and the
    top-level section validate through the same code."""
    handlers: dict[str, callable] = {}
    if section == "commands":

        def env_handler(_data, value, where):
            target["env"] = _str_table(value, where)

        handlers["env"] = env_handler
    if section == "hooks":
        handlers["rules"] = lambda _data, value, where: _apply_hook_rules(
            target, value, where, problems
        )
    if section == "release":
        handlers["version_files"] = lambda _data, value, where: target.__setitem__(
            "version_files", _version_files(value, where)
        )
    if section == "mutation":
        handlers["kill_rate"] = lambda _data, value, where: target.__setitem__(
            "kill_rate", _kill_rates(value, where)
        )
    if section == "coverage":
        handlers["min"] = lambda _data, value, where: target.__setitem__(
            "min", _crit_floors(value, where)
        )
    return handlers


def _apply_table(
    data: dict, section: str, incoming: dict, where: str, target: dict | None = None
) -> None:
    """Fold one section table in, honouring the section's composite keys.

    ``target`` redirects the writes into a per-repo dict, so an override table
    takes exactly the route the top-level section takes.
    """
    specs = SPECS[section]
    if target is None:
        target = data[section]
    problems = data.get("_hook_problems") if section == "hooks" else None
    known_extra = _composite_handlers(target, section, problems)

    for key, value in incoming.items():
        if key in known_extra:
            known_extra[key](data, value, f"{where}.{key}")
            continue
        if key not in specs:
            raise ConfigError(
                f"{where}.{key}: unknown key (known: {', '.join(sorted(specs))})"
            )
        _apply_leaf(target, specs[key], value, f"{where}.{key}")


def _str_table(incoming: object, where: str) -> dict:
    if not isinstance(incoming, dict):
        raise ConfigError(f"{where} must be a table, got {_type(incoming)}")
    table: dict = {}
    for key, value in incoming.items():
        if not isinstance(value, str):
            raise ConfigError(f"{where}.{key} must be a string, got {_type(value)}")
        table[key] = value
    return table


def _kill_rates(incoming: object, where: str) -> dict:
    if not isinstance(incoming, dict):
        raise ConfigError(f"{where} must be a table, got {_type(incoming)}")
    rates: dict = {}
    for criticality, value in incoming.items():
        if criticality not in _KILL_RATE_CRITICALITIES:
            raise ConfigError(
                f"{where}.{criticality}: unknown criticality "
                f"(known: {', '.join(_KILL_RATE_CRITICALITIES)})"
            )
        checked = _check_scalar(value, UNIT_RATIO, f"{where}.{criticality}")
        rates[criticality] = checked
    for criticality in _KILL_RATE_CRITICALITIES:
        rates.setdefault(criticality, SPECS["mutation"]["kill_rate"][0][criticality])
    return rates


def _crit_floors(incoming: object, where: str) -> dict:
    """``coverage.min``: a ratio for each criticality a person named, and
    nothing filled in (decision D8) — the design states no floor, so a
    criticality left out simply has none."""
    if not isinstance(incoming, dict):
        raise ConfigError(f"{where} must be a table, got {_type(incoming)}")
    floors: dict = {}
    for criticality, value in incoming.items():
        if criticality not in _KILL_RATE_CRITICALITIES:
            raise ConfigError(
                f"{where}.{criticality}: unknown criticality "
                f"(known: {', '.join(_KILL_RATE_CRITICALITIES)})"
            )
        floors[criticality] = _check_scalar(value, UNIT_RATIO, f"{where}.{criticality}")
    return floors


def _apply_hook_rules(container: dict, incoming: object, where: str, problems: dict | None) -> None:
    """Validate ``[hooks.rules.*]`` per rule, never for the whole file.

    The keys under a rule are closed (config/hooks.md; finding P3SEAM-06):
    ``strength``, the keys the rule takes of its own, and for ``auto-allow``
    only ``scope``. A fault under a rule costs that rule its settings only —
    it falls back to its built-in defaults, reported in ``problems`` keyed by
    rule id — while a fault in ``[hooks]`` itself is a ``ConfigError``
    (finding SL1-47, decision 6). Whether a rule id exists is the hook
    runner's check.
    """
    if not isinstance(incoming, dict):
        raise ConfigError(f"{where} must be a table, got {_type(incoming)}")
    collected = {} if problems is None else problems
    rules: dict = {}
    for name, table in incoming.items():
        problems_of_rule: list[str] = []
        if not isinstance(table, dict):
            collected[name] = [f"{where}.{name} must be a table, got {_type(table)}"]
            continue
        # Decision D36, clause 4 (D7 of the widening): the rule is locked and
        # takes no key, with strength or without — the table itself is the
        # configuration error, and nothing of it is loaded.
        if name == "script-origin":
            collected[name] = [
                f"{where}.{name}: the rule is locked and takes no key (decision D36); "
                "remove the table"
            ]
            continue
        rules_entry: dict = {}
        if name == "auto-allow":
            scope = table.get("scope", DEFAULT_SCOPE)
            if scope not in _AUTO_ALLOW_SCOPES:
                problems_of_rule.append(
                    f"{where}.{name}.scope must be one of "
                    f"{'|'.join(_AUTO_ALLOW_SCOPES)}, got {scope!r}"
                )
            for key in table:
                if key not in _AUTO_ALLOW_KEYS:
                    problems_of_rule.append(
                        f"{where}.{name}.{key}: unknown key (known: {', '.join(_AUTO_ALLOW_KEYS)})"
                    )
            if not problems_of_rule:
                rules_entry = {"scope": scope}
        else:
            own_keys = dict(_HOOK_RULE_OWN_KEYS.get(name, ()))
            strength = table.get("strength")
            if "strength" in table:
                if strength not in _HOOK_RULE_STRENGTHS:
                    problems_of_rule.append(
                        f"{where}.{name}.strength must be one of "
                        f"{'|'.join(_HOOK_RULE_STRENGTHS)}, got {strength!r}"
                    )
                if name in _LOCKED_HOOK_RULES:
                    problems_of_rule.append(
                        f"{where}.{name}: {name} is locked; setting strength is a "
                        "configuration error (hooks.md 2.6)"
                    )
            for key in table:
                if key != "strength" and key not in own_keys:
                    problems_of_rule.append(
                        f"{where}.{name}.{key}: unknown key (known: "
                        f"{', '.join(sorted({'strength', *own_keys}))})"
                    )
            if not problems_of_rule:
                if (
                    "strength" in table
                    and name not in _LOCKED_HOOK_RULES
                    and strength != DEFAULT_STRENGTH
                ):
                    rules_entry["strength"] = strength
                for key, kind in own_keys.items():
                    if key in table:
                        try:
                            rules_entry[key] = _check_scalar(
                                table[key], kind, f"{where}.{name}.{key}"
                            )
                        except ConfigError as exc:
                            problems_of_rule.append(str(exc))
        if problems_of_rule:
            collected[name] = problems_of_rule
        elif rules_entry:
            rules[name] = rules_entry
    container["rules"] = rules


def _version_files(incoming: object, where: str) -> list:
    if not isinstance(incoming, list):
        raise ConfigError(f"{where} must be a list of tables, got {_type(incoming)}")
    entries: list[dict] = []
    for index, entry in enumerate(incoming):
        item_where = f"{where}[{index}]"
        if not isinstance(entry, dict):
            raise ConfigError(f"{item_where} must be a table, got {_type(entry)}")
        for key in entry:
            if key not in ("path", "key"):
                raise ConfigError(
                    f"{item_where}.{key}: unknown key (known: path, key)"
                )
        if not isinstance(entry.get("path"), str) or not entry["path"]:
            raise ConfigError(f"{item_where}.path must be a non-empty string")
        cleaned: dict = {"path": entry["path"]}
        if "key" in entry:
            if not isinstance(entry["key"], str):
                raise ConfigError(f"{item_where}.key must be a string")
            cleaned["key"] = entry["key"]
        entries.append(cleaned)
    return entries


def _apply_hooks(data: dict, incoming: object, where: str) -> None:
    _apply_table(data, "hooks", incoming, where)


def _artifact_caps() -> dict[str, int]:
    """The size caps the artifact registry ships, as ``kind -> default bytes``.

    The registry (``py/vsdd/policy/artifacts.toml``) is the single definition of
    the cap names and defaults (state.md 2.12; the C2 policy tables). Loaded on
    first use and cached: the registry ships with the plugin and never changes
    while it runs.
    """
    global _ARTIFACT_CAPS
    if _ARTIFACT_CAPS is None:
        from .policy import load

        registry = load("artifacts")
        _ARTIFACT_CAPS = {
            kind: row["max_bytes"]
            for kind, row in registry.items()
            if isinstance(row, dict) and isinstance(row.get("max_bytes"), int)
        }
    return _ARTIFACT_CAPS


_ARTIFACT_CAPS: dict[str, int] | None = None


def _apply_caps(data: dict, incoming: object, where: str) -> None:
    if not isinstance(incoming, dict):
        raise ConfigError(f"{where} must be a table, got {_type(incoming)}")
    known = _artifact_caps()
    caps: dict = {"waived": list(data["caps"]["waived"])}
    for key, value in incoming.items():
        if key == "waived":
            caps["waived"] = _check_scalar(value, STR_LIST, f"{where}.waived")
            continue
        if key not in known:
            raise ConfigError(
                f"{where}.{key}: unknown cap; a cap names an artifact kind with a "
                f"size limit ({', '.join(sorted(known))})"
            )
        number = _check_scalar(value, INT, f"{where}.{key}")
        default = known[key]
        # A raised cap is at most twice its default and never below one byte
        # (state.md 2.12); an out-of-range value never loosens a gate silently.
        if not 1 <= number <= 2 * default:
            raise ConfigError(
                f"{where}.{key} must lie between 1 and twice its default "
                f"({2 * default}); the {key} cap defaults to {default}"
            )
        caps[key] = number
    data["caps"] = caps


def _apply_discover(data: dict, incoming: object, where: str) -> None:
    if not isinstance(incoming, dict):
        raise ConfigError(f"{where} must be a table, got {_type(incoming)}")
    known = ("source",)
    for key in incoming:
        if key not in known:
            raise ConfigError(
                f"{where}.{key}: unknown key (known: {', '.join(known)})"
            )
    source = incoming.get("source", [])
    if not isinstance(source, list):
        raise ConfigError(f"{where}.source must be a list of tables, got {_type(source)}")
    entries: list[dict] = []
    for index, entry in enumerate(source):
        item_where = f"{where}.source[{index}]"
        if not isinstance(entry, dict):
            raise ConfigError(f"{item_where} must be a table, got {_type(entry)}")
        for required in ("name", "command"):
            if not isinstance(entry.get(required), str) or not entry[required]:
                raise ConfigError(f"{item_where}.{required} must be a non-empty string")
        for key in entry:
            if key not in ("name", "command"):
                raise ConfigError(
                    f"{item_where}.{key}: unknown key (known: name, command)"
                )
        entries.append({"name": entry["name"], "command": entry["command"]})
    data["discover"]["source"] = entries


def _apply_component(data: dict, incoming: object, where: str) -> None:
    """``[[component]]``: a sub-tree with toolchain-specific commands.

    Closed keys: ``name`` (non-empty string), ``paths`` (list of strings),
    ``commands`` (a table whose keys are ``[commands]`` keys). ``[[component]]``
    is the section most able to weaken the green gate (hooks.md 2.6), so a
    misspelt command key is an error, never a silent fall-through.
    """
    if not isinstance(incoming, list):
        raise ConfigError(f"{where} must be a list of tables, got {_type(incoming)}")
    entries: list[dict] = []
    for index, entry in enumerate(incoming):
        item_where = f"{where}[{index}]"
        if not isinstance(entry, dict):
            raise ConfigError(f"{item_where} must be a table, got {_type(entry)}")
        cleaned: dict = {}
        for key, value in entry.items():
            if key == "name":
                cleaned["name"] = _check_scalar(value, STR, f"{item_where}.name")
                if not cleaned["name"]:
                    raise ConfigError(f"{item_where}.name must be a non-empty string")
            elif key == "paths":
                cleaned["paths"] = _check_scalar(value, STR_LIST, f"{item_where}.paths")
            elif key == "commands":
                if not isinstance(value, dict):
                    raise ConfigError(
                        f"{item_where}.commands must be a table, got {_type(value)}"
                    )
                commands: dict = {}
                for command_key, command_value in value.items():
                    if command_key not in _COMMAND_KEYS:
                        raise ConfigError(
                            f"{item_where}.commands.{command_key}: unknown key "
                            f"(known: {', '.join(_COMMAND_KEYS)})"
                        )
                    if not isinstance(command_value, str):
                        raise ConfigError(
                            f"{item_where}.commands.{command_key} must be a string, "
                            f"got {_type(command_value)}"
                        )
                    commands[command_key] = command_value
                cleaned["commands"] = commands
            else:
                raise ConfigError(
                    f"{item_where}.{key}: unknown key (known: commands, name, paths)"
                )
        if not isinstance(cleaned.get("name"), str) or not cleaned.get("name"):
            raise ConfigError(f"{item_where}.name must be a non-empty string")
        entries.append(cleaned)
    data["component"] = entries


def _apply_reference(data: dict, incoming: object, where: str) -> None:
    """``[[reference]]``: a repository studied during ingestion. Closed keys: ``name``, ``url``."""
    if not isinstance(incoming, list):
        raise ConfigError(f"{where} must be a list of tables, got {_type(incoming)}")
    entries: list[dict] = []
    for index, entry in enumerate(incoming):
        item_where = f"{where}[{index}]"
        if not isinstance(entry, dict):
            raise ConfigError(f"{item_where} must be a table, got {_type(entry)}")
        for key in entry:
            if key not in ("name", "url"):
                raise ConfigError(
                    f"{item_where}.{key}: unknown key (known: name, url)"
                )
        cleaned: dict = {}
        for key in ("name", "url"):
            if not isinstance(entry.get(key), str) or not entry[key]:
                raise ConfigError(f"{item_where}.{key} must be a non-empty string")
            cleaned[key] = entry[key]
        entries.append(cleaned)
    data["reference"] = entries


_REPO_OVERRIDES = ("branches", "commands", "paths", "release", "delivery")


def _apply_repo(data: dict, incoming: object, *, layout: str) -> None:
    """``[[repo]]``: one member repository of a hub.

    Closed keys: ``name``, ``path``, ``url`` and the five override tables. An
    override validates through the same code path as the top level (the same
    keys, the same composites — ``[repo.commands.env]``,
    ``[repo.release.version_files]``, ``[repo.delivery.protected_paths]`` —
    and the same ranges), so a hub project's per-repo release settings are a
    valid configuration, not one that silently drops every section to defaults.
    A name is written once per hub, and so is a path: a second entry whose
    path is another's is refused, in the reading of
    :func:`vsdd.hub.member_dir` (ORCH-711) — a leading ``./``, a trailing
    slash, a doubled slash and a ``.`` segment fold away, and a path that
    carries a ``..`` part is compared as written (ORCH-1205): member_dir
    refuses such a path itself, so the load never names it another
    member's.
    """
    if layout != "hub":
        raise ConfigError(
            "[[repo]] entries need project.layout = \"hub\"; this project is "
            f"{layout!r}"
        )
    if not isinstance(incoming, list):
        raise ConfigError(f"[[repo]] must be a list of tables, got {_type(incoming)}")
    repos: list[dict] = []
    seen: set[str] = set()
    settled_paths: dict[str, str] = {}
    for index, entry in enumerate(incoming):
        item_where = f"[[repo]][{index}]"
        if not isinstance(entry, dict):
            raise ConfigError(f"{item_where} must be a table, got {_type(entry)}")
        for required in ("name", "path", "url"):
            if not isinstance(entry.get(required), str) or not entry[required]:
                raise ConfigError(f"{item_where}.{required} must be a non-empty string")
        if entry["name"] in seen:
            raise ConfigError(f"{item_where}: duplicate repo name {entry['name']!r}")
        seen.add(entry["name"])
        # One path, one member (ORCH-711): every measure of the hub would
        # count one repository once per entry that names it. The fold is
        # member_dir's own reading of a member path against the hub root,
        # spelled lexically: a leading `./`, a trailing slash, a doubled
        # slash and a `.` segment fold away — folds that hold on every
        # disk, and the loader reads none, so a path that is another's
        # only through a link on disk is not asked here. A `..` segment
        # never folds: member_dir refuses any path with a `..` part
        # outright (bad_path), so such an entry is compared as written and
        # the load never names it another member's; member_dir itself says
        # so where the path is used (ORCH-1205).
        spelling = entry["path"]
        if ".." in spelling.split("/"):
            settled = spelling
        else:
            settled = posixpath.normpath(spelling)
        holder = settled_paths.get(settled)
        if holder is not None:
            raise ConfigError(
                f"{item_where}: the path {entry['path']} is the member {holder}'s"
            )
        settled_paths[settled] = entry["name"]
        cleaned: dict = {"name": entry["name"], "path": entry["path"], "url": entry["url"]}
        for key in entry:
            if key not in ("name", "path", "url") and key not in _REPO_OVERRIDES:
                raise ConfigError(
                    f"{item_where}.{key}: unknown key "
                    f"(known: {', '.join(('name', 'path', 'url') + _REPO_OVERRIDES)})"
                )
        for override in _REPO_OVERRIDES:
            if override not in entry:
                continue
            sub = entry[override]
            if not isinstance(sub, dict):
                raise ConfigError(f"{item_where}.{override} must be a table")
            # Seed the override with the section defaults, then fold the
            # incoming keys in through the same _apply_table route as the top
            # level: composites (env, version_files, protected_paths,
            # kill_rate) and ranges behave identically.
            target = {key: spec[0] for key, spec in SPECS[override].items()}
            if override == "commands":
                target["env"] = {}
            _apply_table(data, override, sub, f"{item_where}.{override}", target=target)
            cleaned[override] = target
        repos.append(cleaned)
    data["repo"] = repos


def _take_repo_flags(raw: dict) -> list:
    """Each ``[[repo]]`` entry's ``flags``, taken out of ``raw`` with its
    ``name`` (plan 3.3, the flags-core hunk), so the closed key check of
    ``_apply_repo`` never sees the key. Pairs whose name is no string ride
    to ``_apply_repo``'s own refusal of the entry."""
    taken: list[tuple[str, object]] = []
    entries = raw.get("repo")
    if not isinstance(entries, list):
        return taken
    for entry in entries:
        if not isinstance(entry, dict) or "flags" not in entry:
            continue
        flags = entry.pop("flags")
        name = entry.get("name")
        if isinstance(name, str) and name:
            taken.append((name, flags))
    return taken


def _flags(raw: dict, repo_tables: list, data: dict) -> dict:
    """The ``flags`` value of the merged data (plan 3.3): the raw ``[flags]``
    table, parsed by ``vsdd.flags.settings`` with the repository tables and
    the declared repository names. Imported here, so the loader carries no
    flags code on its import."""
    from .flags import settings as ST

    repos = [entry.get("name") for entry in data.get("repo", []) if isinstance(entry, dict)]
    return ST.parse(raw.get("flags", {}), repo_tables, repos, where="[flags]")


def _check_placeholders(data: dict) -> None:
    """A fuzz command that is not empty holds the ``{seconds}`` hole, in
    ``[commands]``, a component or a repo (finding P3COV-04, decision D8):
    the runner fills it from ``limits.fuzz_seconds``, and an unbounded run
    would never end."""
    places: list[tuple[str, dict]] = [("commands", data["commands"])]
    for index, entry in enumerate(data["component"]):
        places.append((f"[[component]][{index}]", entry.get("commands", {})))
    for index, entry in enumerate(data["repo"]):
        places.append((f"[[repo]][{index}]", entry.get("commands", {})))
    for where, commands in places:
        value = commands.get("fuzz", "")
        if value and "{seconds}" not in value:
            raise ConfigError(
                f"{where}.fuzz must hold {{seconds}} for limits.fuzz_seconds; "
                f"an unbounded fuzz run never ends, got {value!r}"
            )


#: The agent budget a run's close is held against (blueprint 4.12): the
#: generated `CLOSE_RESERVE` of the workflow prelude reads this one value
#: (D33-32 part 1, D5 of the prelude's plan), so `tools/build.py` is run
#: after it changes.
CLOSE_RESERVE = 30


class Config:
    """A validated project configuration; ``data`` is the merged dictionary."""

    def __init__(self, data: dict, path: Path | None = None):
        self.data = data
        self.path = path
        #: problems gathered per ``[hooks.rules.*]`` rule: the rule fell back to
        #: its defaults and the runner logs ``config.invalid`` (hooks.md 2.6).
        self.hook_problems: dict[str, list[str]] = data.pop("_hook_problems", {})

    def get(self, section: str, key: str | None = None):
        if key is None:
            return self.data[section]
        return self.data[section][key]

    def hook_rules(self) -> dict[str, dict]:
        """The validated ``[hooks.rules.*]`` tables, one entry per rule that
        left its defaults. A rule id the runner does not know is reported by
        the runner, not here."""
        return dict(self.data["hooks"]["rules"])

    def command(self, name: str) -> str:
        """One of ``[commands]``, defaulting to empty: a missing command is a state."""
        return str(self.data["commands"].get(name, ""))

    def prelude_limits(self) -> dict:
        """Limits under the names the workflow prelude uses (blueprint 4.12)."""
        limits = self.data["limits"]
        return {
            "agents": limits["agents_per_run"],
            "story_agents": limits["agents_per_story"],
            "stories_per_run": limits["stories_per_wave_run"],
            "attempts": limits["step_attempts"],
            "delivery_rounds": limits["delivery_rounds"],
            "gate_minutes": limits["gate_minutes"],
            "ci_minutes": self.data["delivery"]["ci_wait_minutes"],
            "passes": self.data["convergence"]["passes"],
            "rounds": self.data["convergence"]["rounds"],
            "spikes_per_step": self.data["spikes"]["per_step"],
            "spikes_per_run": self.data["spikes"]["per_run"],
            "spike_minutes": self.data["spikes"]["minutes"],
        }

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<Config {self.path or ''}>"


def loads(text: str, path: Path | None = None) -> Config:
    """Parse and validate the configuration ``text``."""
    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{path or 'factory.toml'}: invalid TOML: {exc}") from exc

    data = _defaults()

    schema = raw.get("schema")
    if schema is None:
        raise ConfigError("the schema key is missing (must be 1)")
    if isinstance(schema, bool) or isinstance(schema, float) or schema != SCHEMA_VERSION:
        raise ConfigError(f"schema must be the integer {SCHEMA_VERSION}, got {schema!r}")

    project_given = raw.get("project")
    layout = (
        project_given.get("layout", "single")
        if isinstance(project_given, dict)
        else "single"
    )
    repo_flags = _take_repo_flags(raw)
    protected_given = isinstance(raw.get("delivery"), dict) and "protected_paths" in raw["delivery"]
    for section, incoming in raw.items():
        if section == "schema":
            continue
        known = section in SPECS or section in _FREEFORM_SECTIONS
        if not known:
            raise ConfigError(
                f"unknown section [{section}] (known: "
                f"{', '.join(sorted(list(SPECS) + list(_FREEFORM_SECTIONS)))})"
            )
        if section in SPECS:
            if not isinstance(incoming, dict):
                raise ConfigError(f"[{section}] must be a table, got {_type(incoming)}")
            if section == "hooks":
                data.setdefault("_hook_problems", {})
            _apply_table(data, section, incoming, f"[{section}]")
        elif section == "caps":
            _apply_caps(data, incoming, "[caps]")
        elif section == "discover":
            _apply_discover(data, incoming, "[discover]")
        elif section == "component":
            _apply_component(data, incoming, "[[component]]")
        elif section == "reference":
            _apply_reference(data, incoming, "[[reference]]")
        elif section == "repo":
            _apply_repo(data, incoming, layout=layout)
    if not protected_given:
        _refresh_protected_paths(data)
    data["flags"] = _flags(raw, repo_flags, data)
    _check_placeholders(data)
    _settle_path_classes(data)
    return Config(data, path)


def load(path: str | Path) -> Config:
    """Read, parse and validate one ``factory.toml``."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"cannot read {path}: {exc}") from exc
    return loads(text, path)


# ------------------------------------------------ absolute [paths] values ---


def is_absolute_path(value: object) -> bool:
    """Whether the path or glob ``value`` is absolute: it begins with a
    slash (``/x``), a backslash (``\\x``), a tilde (``~x``, ``~user/x``), or
    a colon as its second character (a drive letter's form: ``C:/x``,
    ``C:\\x``, ``C:x``) — the law ``state.sync._local_paths_of`` holds for a
    pushed ``factory.toml``, a backslash root beside it. A leading ``./``
    is read away by :func:`read_dot_slash_away` and a glob that holds ``..``
    is its own fault kind of :func:`path_class_fault`; neither is judged
    here."""
    if not isinstance(value, str) or not value:
        return False
    if value[0] in "/~\\":
        return True
    return len(value) > 1 and value[1] == ":"


def read_dot_slash_away(value: str) -> str:
    """ORCH-915 (ii): a leading ``./``, however often, is no part of a glob
    relative to the project's root — ``./tally/**`` classes what
    ``tally/**`` classes, so the loader reads it away and every reader of
    the loaded ``[paths]`` sees the plain form. One home (the loader and the
    toolchain file's check call it; no glob compiler reads it)."""
    while value.startswith("./"):
        value = value[2:]
    return value


def path_class_fault(value: object) -> str:
    """ORCH-915 (i), the one widened predicate: the KIND of the ``[paths]``
    value that is no glob relative to the project's root, or ``""``. The
    value is read once through :func:`read_dot_slash_away` at its head, and
    every kind is asked of that reading: a spelling whose plain form is at
    fault is the same fault spelled with a leading ``./`` (the round's C1).
    A value is at fault where it is absolute (as
    :func:`is_absolute_path` reads it: a slash, a backslash, a drive
    letter, or a tilde at its start), or is empty or blank, is led by a
    blank or a tab, holds ``$`` (a variable), holds a tilde anywhere, holds
    a scheme (``name://``), or holds a ``..`` segment — any ``..`` segment,
    read after a leading ``./`` is taken off: a glob relative to the
    project's root needs none. A backslash after the value's first
    character is no fault of its own (it is no separator a glob needs, and
    it is not judged). One home: ``absolute_path_faults`` reads it, and so
    do both seats that refuse the file whole — the toolchain file's own
    check (``state.toolchain._validate``, co-final-product-62) and the
    loader's ``[paths]`` seat (``_settle_path_classes``, ORCH-847)."""
    if not isinstance(value, str):
        return ""  # the shape is another check's
    value = read_dot_slash_away(value)
    if not value.strip():
        # ORCH-996: the emptiness is asked AFTER the leading ``./`` is read
        # away — ``./`` and ``././`` alone are the empty value, the value a
        # typed one is refused for (the loader would otherwise read the
        # ``./`` away and load the class as ``''``).
        return "an empty value"
    if value[0] in " \t":
        return "a value led by a blank"
    if is_absolute_path(value):
        if len(value) > 1 and value[1] == ":":
            return "a drive letter"
        if value[0] == "~":
            return "a path that begins with a tilde"
        return "an absolute path"
    if "$" in value:
        return "a variable"
    if "~" in value:
        return "a tilde"
    if "://" in value:
        return "a scheme"
    if ".." in value.replace("\\", "/").split("/"):
        return "a path that climbs out of the project"
    return ""


def paths_sentence(where: str, kind: str) -> str:
    """The one refusal's sentence both seats raise, ORCH-847's ruling: it
    names the key (a member's override with the member's name, in
    ``where``), the value's KIND and the remedy — a glob relative to the
    project's root — never the value as typed (it can hold a person's home
    folder, D33-21). The loader's sentence carries its remedy itself: the
    team sync's ``failed`` answer has no remedy field."""
    return (f"{where} holds {kind}: a path class holds globs "
            "relative to the project's root; the file is refused whole (D9)")


def paths_sentences(faults: list) -> str:
    """ORCH-999, ruled 2026-12-06 the first way: the loader's sentence for
    EVERY ``[paths]`` key at fault, each with its kind, in the tables' own
    order, never a value. One key at fault reads as
    :func:`paths_sentence` reads — today's sentence word for word."""
    head = "; ".join(f"{where} holds {kind}" for where, kind in faults)
    return (f"{head}: a path class holds globs "
            "relative to the project's root; the file is refused whole (D9)")


def absolute_path_faults(data: dict) -> list:
    """The ``[paths]`` values of the parsed ``data`` — the top level or one
    of its ``[[repo]]`` entries — that are no glob relative to the project's
    root (:func:`path_class_fault`'s kinds, ORCH-915 (i), the widening of
    the absolute-path predicate of fix-toolchain-source-catch-all-C2-1), as
    ``(entry, key)`` pairs: ``entry`` ``""`` at the top level, else the
    entry's ``name``. Every class, a bare string or a list member. One
    predicate: both seats that refuse the file whole read it — the
    toolchain file's own check and the loader. The value itself is never
    returned: the fault's sentence names the key, and the machine's path
    stays out of the text a person approves by (D33-21)."""
    sections: list = [("", data.get("paths"))]
    repo = data.get("repo")
    for entry in (repo if isinstance(repo, list) else []):
        if isinstance(entry, dict):
            sections.append((str(entry.get("name", "")), entry.get("paths")))
    faults: list = []
    for entry, section in sections:
        if not isinstance(section, dict):
            continue
        for key, value in section.items():
            members = value if isinstance(value, list) else [value]
            if any(path_class_fault(one) for one in members):
                faults.append((entry, str(key)))
    return faults


def _settle_path_classes(data: dict) -> None:
    """ORCH-847's seat and ORCH-915 (i), (ii), in the loader: at the load, a
    ``[paths]`` value that is no glob relative to the project's root refuses
    the file whole — the top level and a ``[[repo]]`` entry's override
    alike, every class, a list member each — with the sentence
    :func:`paths_sentences` builds; and a leading ``./``, however often, is
    read away, so every reader of the loaded ``[paths]`` sees the plain
    form. ORCH-999, ruled 2026-12-06 the first way: one sentence names
    EVERY ``[paths]`` key at fault, each with its kind, in the tables' own
    order, never a value — with one key at fault today's sentence word for
    word — so a person mends two faults in one edit of the file."""
    faults: list = []
    _settle_one_paths_table(data.get("paths"), "", faults)
    repo = data.get("repo")
    for entry in (repo if isinstance(repo, list) else []):
        if isinstance(entry, dict):
            _settle_one_paths_table(
                entry.get("paths"), str(entry.get("name", "")), faults)
    if faults:
        raise ConfigError(paths_sentences(faults))


def _settle_one_paths_table(section: object, entry: str, faults: list) -> None:
    """One ``[paths]`` table — the top level's (``entry`` ``""``) or a
    member's — its faults gathered in the table's own order (one kind to a
    key: the first faulty member's) and read to the plain form."""
    if not isinstance(section, dict):
        return
    for key, value in section.items():
        if not isinstance(value, list):
            continue
        where = f"[[repo]] {entry}: [paths].{key}" if entry else f"[paths].{key}"
        for one in value:
            kind = path_class_fault(one)
            if kind:
                faults.append((where, kind))
                break
        section[key] = [
            read_dot_slash_away(one) if isinstance(one, str) else one
            for one in value
        ]


# ------------------------------------------------------- settable keys ---


@dataclasses.dataclass(frozen=True)
class Leaf:
    """One scalar key of the configuration a person can set (plan 3.2,
    decision D1): where the key sits, its leaf kind and, when the loader
    takes a choice of values, the choices."""

    key: str
    table: tuple[str, ...]
    name: str
    kind: str
    choices: tuple[str, ...] | None


_LEAF_RULE_RE = re.compile(r"[a-z][a-z0-9-]*\Z")
_LEAF_ENV_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")

#: The one environment-name pattern under its public name: the flag keys'
#: ``env`` and ``envs`` kinds check against the same leaf rule
#: (vsdd.flags.settings), and no module imports another's underscore name.
ENV_NAME_RE = _LEAF_ENV_NAME_RE


def _handled_key(section: str, name: str) -> bool:
    """Whether ``<section>.<name>`` is a composite the loader handles (a
    table, never a scalar key)."""
    return name in _composite_handlers({}, section, None)


def is_table_key(key: str) -> bool:
    """Whether ``key`` names a whole section, a handled composite or a
    free-form section — a table, never one scalar key that can be set."""
    parts = key.split(".")
    if len(parts) == 1:
        return parts[0] in SPECS or parts[0] in _FREEFORM_SECTIONS
    if len(parts) == 2:
        return _handled_key(parts[0], parts[1])
    return False


def leaf(key: str) -> Leaf | None:
    """The scalar key ``key`` names (decision D1), or ``None`` when the key
    is not one scalar key that can be set — a section, a table, a handled
    composite, a key the loader does not know. Never raises.

    Four forms answer: ``<section>.<name>``; ``hooks.rules.<rule>.<name>``;
    ``caps.waived`` and ``caps.<kind>``; ``commands.env.<NAME>`` — and the
    fifth, ``flags.<key>`` for a person's key of the flag configuration
    (plan widen/wave-3/flags-plan.md 3.5, finding FC-6): the loader takes a
    person's ``[flags]`` key and ``vsdd config set`` writes it. A proposal's
    key, and any other ``flags.*`` spelling, stays ``None``.
    """
    if not isinstance(key, str):
        return None
    parts = key.split(".")
    if len(parts) == 2 and parts[0] == "flags":
        name = parts[1]
        from .flags.settings import KEYS as _FLAG_KEYS, PERSON_KEYS

        rows = {row.name: row for row in _FLAG_KEYS}
        if name not in PERSON_KEYS or name not in rows:
            return None
        row = rows[name]
        kind = {"bool": BOOL, "int": INT, "str": STR, "env": STR, "adr": STR,
                "choice": STR, "list": STR_LIST, "patterns": STR_LIST,
                "regexes": STR_LIST, "envs": STR_LIST}.get(row.kind)
        if kind is None:
            return None
        choices = tuple(row.choices) if row.choices else None
        return Leaf(key, ("flags",), name, kind, choices)
    if len(parts) == 4 and parts[0] == "hooks" and parts[1] == "rules":
        rule, name = parts[2], parts[3]
        if not _LEAF_RULE_RE.fullmatch(rule):
            return None
        if rule == "auto-allow":
            if name != "scope":
                return None
            return Leaf(key, ("hooks", "rules", "auto-allow"), "scope", STR, _AUTO_ALLOW_SCOPES)
        if name == "strength":
            return Leaf(key, ("hooks", "rules", rule), "strength", STRENGTH, _HOOK_RULE_STRENGTHS)
        for own_name, own_kind in _HOOK_RULE_OWN_KEYS.get(rule, ()):
            if name == own_name:
                choices = _HOOK_RULE_STRENGTHS if own_kind == STRENGTH else None
                return Leaf(key, ("hooks", "rules", rule), name, own_kind, choices)
        return None
    if len(parts) == 3 and parts[0] == "commands" and parts[1] == "env":
        if not _LEAF_ENV_NAME_RE.fullmatch(parts[2]):
            return None
        return Leaf(key, ("commands", "env"), parts[2], STR, None)
    if len(parts) == 2:
        section, name = parts
        if section == "caps":
            if name == "waived":
                return Leaf(key, ("caps",), "waived", STR_LIST, None)
            if name in _artifact_caps():
                return Leaf(key, ("caps",), name, INT, None)
            return None
        spec = SPECS.get(section, {}).get(name)
        if spec is None or _handled_key(section, name):
            return None
        choices = spec[2] if len(spec) >= 3 and isinstance(spec[2], tuple) else None
        return Leaf(key, (section,), name, spec[1], choices)
    return None
