"""The one reader of the module map (plan wave-checks.md 3.6, grammar
G-M and G-F).

The map's path is the registry cell ``glob`` of the ``module-map`` artifact
([[artifact:module-map]]), never retyped here. ``gate-plan`` reads the map
through this module too (P13, P25).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ...globs import glob_regex
from ...policy import load as load_policy

__all__ = ["Module", "ModuleMapError", "map_path", "module_of", "read"]


class ModuleMapError(ValueError):
    """The module map is outside its grammar (G-M); ``fault`` says what,
    ``path`` is set when the map the fault is in exists."""

    def __init__(self, fault: str, path: str = ""):
        super().__init__(fault)
        self.fault = fault
        self.path = path


@dataclass(frozen=True)
class Module:
    """One ``[[module]]`` row of the map: its name, its relative path globs,
    the criticality that picks its kill rate, and the ``subsystem`` cell the
    architecture method gives every row (``""`` for a row without one, or
    with a cell that is no string: never a fault of the map). The plan
    gate's fast-route check places a contract by it (ORCH-763)."""

    name: str
    paths: tuple[str, ...]
    criticality: str
    subsystem: str = ""


def map_path(root) -> Path:
    """The map's path under ``root``, from the registry cell (one home)."""
    glob = str(load_policy("artifacts")["module-map"]["glob"])
    return Path(root) / glob


def read(root) -> tuple[Module, ...]:
    """Every ``[[module]]`` row of the map, in file order. A map that is
    absent, unreadable, not TOML or outside G-M raises
    :class:`ModuleMapError`; the callers answer it as a failure, never as an
    empty map."""
    path = map_path(root)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        # an absent map carries no path, so its finding lands at the
        # project configuration
        raise ModuleMapError(str(exc.strerror or exc)) from exc
    except (OSError, UnicodeError) as exc:
        # a map that is no UTF-8 text is unreadable, it never crashes the
        # gate with a bare UnicodeDecodeError (WR-wave-checks-4); one that
        # exists but cannot be read carries its own path, and the fault is
        # the bare reason — the caller's line says ``cannot be read`` once,
        # never twice (WR-wave-checks-C1-2)
        raise ModuleMapError(getattr(exc, "strerror", None) or str(exc),
                             str(path)) from exc
    try:
        import tomllib

        data = tomllib.loads(text)
    except (ValueError, UnicodeError) as exc:
        raise ModuleMapError(f"not TOML ({exc})", str(path)) from exc
    try:
        criticalities = _criticalities(root)
    except (OSError, ValueError) as exc:
        # the configuration the rates come from: ConfigError or a load fault,
        # the documented errors only (WR-wave-checks-12)
        raise ModuleMapError(f"the kill rates cannot be read ({exc})", str(path)) from exc

    rows = data.get("module", [])
    if not isinstance(rows, list):
        raise ModuleMapError("[[module]] is not an array of tables", str(path))
    modules: list[Module] = []
    seen: set[str] = set()
    for number, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ModuleMapError(f"module {number} is not a table", str(path))
        name = row.get("name")
        if not isinstance(name, str) or not name:
            raise ModuleMapError(f"module {number} has no name", str(path))
        if name in seen:
            raise ModuleMapError(f"module {name!r} is in the map twice", str(path))
        seen.add(name)
        paths = row.get("paths")
        if not isinstance(paths, list) or not paths:
            raise ModuleMapError(f"module {name!r} has no paths", str(path))
        cleaned: list[str] = []
        for one in paths:
            if not isinstance(one, str) or not one:
                raise ModuleMapError(
                    f"module {name!r} has an empty path", str(path))
            pure = PurePosixPath(one)
            if pure.is_absolute() or ".." in pure.parts:
                raise ModuleMapError(
                    f"module {name!r} path {one!r} is not a relative path", str(path)
                )
            if any(segment in ("", ".") for segment in one.split("/")):
                # a '.' segment vanishes from the glob and matches nothing
                # (WR-wave-checks-16)
                raise ModuleMapError(
                    f"module {name!r} path {one!r} is not a relative path", str(path)
                )
            try:
                glob_regex(one)
            except ValueError as exc:
                raise ModuleMapError(
                    f"module {name!r} path {one!r} is not a glob ({exc})", str(path)
                ) from exc
            cleaned.append(one)
        criticality = row.get("criticality")
        if not isinstance(criticality, str) or criticality not in criticalities:
            raise ModuleMapError(
                f"module {name!r} criticality {criticality!r} is none of "
                + ", ".join(sorted(criticalities)),
                str(path),
            )
        subsystem = row.get("subsystem")
        modules.append(Module(name, tuple(cleaned), criticality,
                              subsystem if isinstance(subsystem, str) else ""))
    return tuple(modules)


def module_of(mods, rel: str) -> Module | None:
    """The first module, in file order, one of whose globs matches ``rel``
    fully (G-F); ``None`` when no module's glob does."""
    for module in mods:
        for glob in module.paths:
            if glob_regex(glob).fullmatch(rel):
                return module
    return None


def _criticalities(root) -> tuple:
    """The keys of ``mutation.kill_rate`` — the criticalities the map's rows
    may name, read from the project's configuration (never retyped)."""
    from ...config import load

    config = load(Path(root) / ".factory" / "factory.toml")
    rates = config.get("mutation", "kill_rate")
    return tuple(rates.keys())
