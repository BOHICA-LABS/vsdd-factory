#!/usr/bin/env python3
"""Which changed paths of a unit fall outside what its wave gives it. Standard library only.

    python3 -B unit_scope.py --repo R --worktree U/<key> --key <key> --plans R/rewrite/plans/widen [--slip]

Ownership is read from every `<plans>/wave-*/paths.txt` in the main checkout (so an edit sanctioned after
the unit was cut is honoured). One rule a line, `#` starts a comment:

    <key> own  <glob>     a path the unit owns; no two units of one wave own the same path
    <key> hunk <glob>     a sanctioned edit in a file another unit owns
    *     any  <glob>     a generated file any unit may change through its generator

`*` in a glob also matches `/`. A unit may always write its own record files under rewrite/findings/.

Without --slip: prints `OUTSIDE <path>` for each path the unit changed (committed since its `onto`
commit, or uncommitted) that no rule covers; exit 1 if there is one, 2 if the unit has no rule at all.
With --slip: prints `SLIP <path>` for each path modified or untracked in the main checkout that one of
the unit's `own` globs matches (files the unit wrote in the wrong checkout); exit 1 if there is one.
"""
from __future__ import annotations

import argparse
import fnmatch
import subprocess
import sys
from pathlib import Path


def git(where: str, *args: str) -> str:
    return subprocess.run(["git", "-C", where, *args], capture_output=True, text=True, check=True).stdout


def rules(plans: Path, key: str) -> tuple[list[str], list[str]]:
    """The globs the unit may change, and the ones it owns."""
    allowed = [f"rewrite/findings/outcomes/widen-{key}*.json", f"rewrite/findings/sources/extra-widen-{key}*.json",
               f"rewrite/findings/outcomes/{key}*.json", f"rewrite/findings/sources/extra-{key}*.json"]
    owned: list[str] = []
    for file in sorted(plans.glob("wave-*/paths.txt")):
        for number, raw in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            line = raw.split("#", 1)[0].split()
            if not line:
                continue
            if len(line) != 3 or line[1] not in ("own", "hunk", "any"):
                sys.exit(f"unit_scope.py: {file}:{number}: expected '<key> own|hunk|any <glob>'")
            who, kind, glob = line
            if who == key and kind in ("own", "hunk"):
                allowed.append(glob)
                if kind == "own":
                    owned.append(glob)
            elif who == "*" and kind == "any":
                allowed.append(glob)
    return allowed, owned


def status_paths(where: str) -> list[str]:
    """Modified, added, deleted and untracked paths (not ignored ones), from `git status -z`."""
    out = git(where, "--no-optional-locks", "status", "--porcelain", "-z", "--untracked-files=all")
    entries = out.split("\0")
    paths, skip = [], False
    for entry in entries:
        if skip or not entry:
            skip = False
            continue
        paths.append(entry[3:])
        skip = entry[0] in "RC"  # the next field is the path it was renamed or copied from
    return paths


def matches(path: str, globs: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(path, glob) for glob in globs)


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("--repo", "--worktree", "--key", "--plans"):
        parser.add_argument(name, required=True)
    parser.add_argument("--slip", action="store_true")
    args = parser.parse_args()
    allowed, owned = rules(Path(args.plans), args.key)
    if args.slip:
        slips = sorted(p for p in status_paths(args.repo) if matches(p, owned))
        for path in slips:
            print(f"SLIP {path}")
        return 1 if slips else 0
    if not owned:
        print(f"unit_scope.py: no 'own' rule for {args.key} in {args.plans}/wave-*/paths.txt")
        return 2
    onto = git(args.repo, "rev-parse", f"refs/widen/{args.key}/onto").strip()
    changed = set(p for p in git(args.worktree, "diff", "--name-only", "-z", onto, "HEAD").split("\0") if p)
    changed.update(status_paths(args.worktree))
    outside = sorted(p for p in changed if not matches(p, allowed))
    for path in outside:
        print(f"OUTSIDE {path}")
    return 1 if outside else 0


if __name__ == "__main__":
    sys.exit(main())
