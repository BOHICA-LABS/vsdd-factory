#!/usr/bin/env python3
"""The design's freezer (CI-F2, wave-5 ``release-tools``; plan D1, D2).

The design's six directories are read in one of two homes: the spec beside
the tree (``rewrite/spec``, before the promotion) and the copy under
``tests/design/`` (after cutover step X8, when the spec is deleted). This
tool makes the copy and holds it to its source; between X3 and X8 it is
what ``ds::real`` answers ``unfilled`` on, and ``x3`` uses to prove the
reads on a copy.

    from the tree's root: uv run --no-sync python -B tests/design/fill.py --write
    from the tree's root: uv run --no-sync python -B tests/design/fill.py --check

States: ``filled`` (the copy is the source's, or the source is gone and the
copy stands), ``unfilled`` (no copy yet, a source stands; not an error),
``lost`` (neither the spec nor a copy stands: exit 1, the remedy names the
commit that last held the spec), ``partial`` (a copy that differs from its
source: exit 1, the remedy printed) and ``unmeasured`` (a refusal: exit 2,
nothing written or removed). Standard library only.
"""

from __future__ import annotations

import argparse
import filecmp
import importlib.util
import shutil
import sys
import tomllib
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
DS = NEXT / "tests" / "design"
MANIFEST = DS / "MANIFEST.toml"

REMEDY = "run: uv run --no-sync python -B tests/design/fill.py --write"
LOST_REMEDY = (
    "neither rewrite/spec nor the copy under tests/design stands: take the spec from the commit"
    " that last held it -- git log -1 --format=%H -- rewrite/spec names the commit that last"
    " changed the folder; when that commit removed it (the cutover's removal, committed), the"
    " spec is taken from its parent: git checkout <that commit>^ -- rewrite/spec; when the"
    " removal is not committed: git checkout HEAD -- rewrite/spec"
)


def _check_tool():
    """tools/check.py loaded once by path: its SPEC_DIR is the one resolver
    of the spec's home (WR-release-tools-23)."""
    spec = importlib.util.spec_from_file_location("vsdd_check_for_fill", NEXT / "tools" / "check.py")
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _spec_home(explicit: str | None) -> Path | None:
    """The source of the copy: the given --from, else ``check.py``'s
    ``SPEC_DIR`` -- the one resolver of the spec's home -- and ``None`` when
    no spec stands there any more (as after cutover step X8)."""
    if explicit is not None:
        return Path(explicit)
    home = _check_tool().SPEC_DIR
    return home if home.is_dir() else None


def _dirs(dest: Path) -> list[str]:
    """The manifest's list, held whole: no row means the manifest is wrong."""
    rows = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))
    return [str(name) for name in rows.get("dirs", [])]


def _flat_problems(base: Path) -> str | None:
    """A listed directory holds a directory: the copies are flat (D2)."""
    for entry in sorted(base.iterdir()):
        if entry.is_dir():
            return f"{entry} is a directory: the copies are flat"
    return None


def fill(source: Path, dest: Path, dirs: list[str] | None = None) -> dict:
    """Copy every listed directory whole, flat, byte for byte; a copy the
    source lost is removed. Nothing is written on a refusal. The directories
    default to the manifest's list (plan 3.5's ``fill(source, dest)``)."""
    if dirs is None:
        dirs = _dirs(dest)
    problems: list[str] = []
    for name in dirs:
        origin = source / name
        if not origin.is_dir():
            problems.append(f"{origin} is not a directory of the spec")
            continue
        nested = _flat_problems(origin)
        if nested:
            problems.append(nested)
        copy = dest / name
        if copy.is_dir():
            nested = _flat_problems(copy)
            if nested:
                problems.append(nested)
    if problems:
        return {"state": "unmeasured", "dirs": dirs, "problems": problems}
    for name in dirs:
        origin, copy = source / name, dest / name
        copy.mkdir(parents=True, exist_ok=True)
        kept = set()
        for entry in sorted(origin.iterdir()):
            shutil.copyfile(origin / entry.name, copy / entry.name)
            kept.add(entry.name)
        if copy.is_dir():
            for entry in sorted(copy.iterdir()):
                if entry.name not in kept:
                    entry.unlink()
    return {"state": "filled", "dirs": dirs, "problems": []}


def check(source: Path | None, dest: Path, dirs: list[str] | None = None) -> dict:
    """The copy against its source, without writing: filled, unfilled,
    lost, partial or unmeasured (the states of the plan's 3.5 table). The
    directories default to the manifest's list."""
    if dirs is None:
        dirs = _dirs(dest)
    problems: list[str] = []
    if source is not None:
        missing = [name for name in dirs if not (source / name).is_dir()]
        if missing:
            return {
                "state": "unmeasured",
                "dirs": dirs,
                "problems": [f"{source / name} is not a directory of the spec"
                             for name in missing],
            }
        for name in dirs:
            nested = _flat_problems(source / name)
            if nested:
                return {"state": "unmeasured", "dirs": dirs, "problems": [nested]}
    for name in dirs:
        copy = dest / name
        if copy.is_dir():
            nested = _flat_problems(copy)
            if nested:
                return {"state": "unmeasured", "dirs": dirs, "problems": [nested]}
    present = [name for name in dirs if (dest / name).is_dir()]
    if not present:
        if source is None:
            # Neither home stands (ORCH-323): the one state that cannot be
            # repaired from the tree, so it is named and not left `unfilled`.
            return {"state": "lost", "dirs": dirs, "problems": []}
        return {"state": "unfilled", "dirs": dirs, "problems": []}
    if len(present) != len(dirs):
        missing = [name for name in dirs if name not in present]
        problems.append(
            "some of the design's directories are copied and some are not: "
            + ", ".join(sorted(missing))
        )
        return {"state": "partial", "dirs": dirs, "problems": problems}
    for name in dirs:
        copy = dest / name
        if source is not None:
            origin = source / name
            for entry in sorted(copy.iterdir()):
                twin = origin / entry.name
                if not twin.is_file():
                    problems.append(f"{entry}: the spec does not hold it")
                elif not filecmp.cmp(twin, entry, shallow=False):
                    problems.append(f"{entry} differs from the spec's {entry.name}")
            for entry in sorted(origin.iterdir()):
                if not (copy / entry.name).is_file():
                    problems.append(f"{copy / entry.name}: the copy is missing it")
    if problems:
        return {"state": "partial", "dirs": dirs, "problems": problems}
    return {"state": "filled", "dirs": dirs, "problems": []}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tests/design/fill.py",
        description="Freeze the design's directories under tests/design/",
    )
    parser.add_argument("--write", action="store_true", help="make the copy")
    parser.add_argument("--check", action="store_true", help="hold the copy to its source")
    parser.add_argument("--from", dest="source", default=None, help="the spec's home")
    parser.add_argument("--to", dest="dest", default=None, help="the copy's home")
    given = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    try:
        if not ((given.write is True) ^ (given.check is True)):
            print("usage: fill.py --write | --check [--from DIR] [--to DIR]")
            return 2
        dest = Path(given.dest) if given.dest is not None else DS
        if not MANIFEST.is_file():
            print(f"ERROR cannot measure: no manifest at {MANIFEST}")
            return 2
        dirs = _dirs(dest)
        if not dirs:
            print(f"ERROR cannot measure: {MANIFEST} lists no directories")
            return 2
        source = _spec_home(given.source)
        if given.write:
            if source is None:
                print("ERROR cannot measure: no rewrite/spec beside the tree: nothing to copy")
                return 2
            result = fill(source, dest, dirs)
        else:
            result = check(source, dest, dirs)
    except Exception as exc:  # one broad except a tool, in main (5.1)
        print(f"ERROR cannot measure: {type(exc).__name__}: {exc}")
        return 2
    for problem in result["problems"]:
        print(f"ERROR {problem}")
    print(f"fill: {result['state']}")
    if result["state"] == "partial":
        print(REMEDY)
    if result["state"] == "lost":
        print(LOST_REMEDY)
    return {"filled": 0, "unfilled": 0, "lost": 1, "partial": 1, "unmeasured": 2}[result["state"]]


if __name__ == "__main__":
    sys.exit(main())
