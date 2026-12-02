#!/usr/bin/env python3
"""Resolve the mechanical conflicts of a unit's rebase onto the trunk. Standard library only.
Kept in rewrite/plans/widen/proto/ until the orchestrating session installs it beside rewrite/tools/unit.sh.

Run inside the unit's worktree while `git rebase <trunk>` is stopped on conflicts:

    python3 -B resolve_generated.py [--additive <repo-relative path>]...

For every conflicted path it does one of four things and stages the result:
- a wholly generated file: takes the trunk's copy (the generator rewrites it afterwards);
- a file with generated regions: merges the three versions with every generated region emptied; if
  that merge is clean the hand-written text is merged and the generator refills the regions;
- a path named with --additive: keeps the rows of both sides (git merge-file --union);
- anything else, or a file whose hand-written text conflicts: leaves it alone and reports it.

Exit 0 when nothing is left conflicted, 1 when real conflicts remain (listed on stdout).
The caller then runs tools/build.py, `git add -A` and `git rebase --continue`.
"""
from __future__ import annotations

import fnmatch
import subprocess
import sys
import tempfile
from pathlib import Path

WHOLLY_GENERATED = ["next/plugins/vsdd-factory/hooks/hooks.json",
                    # the manifest of the plugin's workflow scripts (decision D36; the unit origin-manifest builds it)
                    "next/plugins/vsdd-factory/py/vsdd/hooks/workflow-scripts.toml",
                    # the reference pages (wave 7; tools/gen_reference.py writes them again after every sync)
                    "next/docs/reference/*.md"]
# path pattern -> the marker pairs whose inside is generated (the pairs tools/build.py declares)
REGIONS = {
    "next/workflow-lib/prelude.js": [("// >>> generated:tables", "// <<< generated:tables"),
                                     ("// >>> generated:schemas", "// <<< generated:schemas")],
    "next/plugins/vsdd-factory/workflows/*.js": [("// >>> stamped:prelude", "// <<< stamped:prelude")],
    "next/tests/workflows/toys/*.js": [("// >>> stamped:prelude", "// <<< stamped:prelude")],
    "next/plugins/vsdd-factory/agents/*.md": [("<!-- >>> stamped:shared -->", "<!-- <<< stamped:shared -->"),
                                              ("<!-- >>> stamped:severity -->", "<!-- <<< stamped:severity -->"),
                                              ("<!-- >>> stamped:keyrule -->", "<!-- <<< stamped:keyrule -->")],
}


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=check)


def stage(path: str, number: int) -> str | None:
    """Stage 1 is the common ancestor, 2 the trunk (during a rebase), 3 the unit's commit."""
    result = git("show", f":{number}:{path}", check=False)
    return result.stdout if result.returncode == 0 else None


def emptied(text: str, pairs: list[tuple[str, str]]) -> str:
    for opening, closing in pairs:
        if text.count(opening) != 1 or text.count(closing) != 1:
            continue  # the generator's own check names a broken marker pair
        start = text.find(opening) + len(opening)
        end = text.find(closing)
        if start <= end:
            text = text[:start] + "\n" + text[end:]
    return text


def merge3(ours: str, base: str, theirs: str, *extra: str) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as tmp:
        names = []
        for label, text in (("trunk", ours), ("base", base), ("unit", theirs)):
            file = Path(tmp) / label
            file.write_text(text)
            names.append(str(file))
        result = git("merge-file", "-p", *extra, *names, check=False)
        return result.returncode, result.stdout


def only_additions(marked: str) -> bool:
    """True when, in every conflict of a diff3-style merge, the common ancestor's part is empty."""
    in_base = False
    for line in marked.split("\n"):
        if line.startswith("|||||||"):
            in_base = True
        elif line.startswith("======="):
            in_base = False
        elif in_base:
            return False
    return True


def main(argv: list[str]) -> int:
    additive = [argv[i + 1] for i, a in enumerate(argv) if a == "--additive"]
    top = Path(git("rev-parse", "--show-toplevel").stdout.strip())
    conflicted = [p for p in git("diff", "--name-only", "--diff-filter=U").stdout.split("\n") if p]
    left: list[str] = []
    for path in conflicted:
        base, ours, theirs = stage(path, 1), stage(path, 2), stage(path, 3)
        target = top / path
        pairs = next((v for k, v in REGIONS.items() if fnmatch.fnmatch(path, k)), None)
        if any(fnmatch.fnmatch(path, k) for k in WHOLLY_GENERATED) and ours is not None:
            target.write_text(ours)
            how = "generated file: trunk's copy taken, to be regenerated"
        elif base is None and ours is not None and theirs is not None:
            left.append(f"{path}: added on both sides (two units created the same file)")
            continue
        elif None in (base, ours, theirs):
            left.append(f"{path}: added or deleted on one side")
            continue
        elif pairs is not None:
            code, merged = merge3(emptied(ours, pairs), emptied(base, pairs), emptied(theirs, pairs))
            if code != 0:
                left.append(f"{path}: the hand-written text conflicts outside the generated regions")
                continue
            target.write_text(merged)
            how = "generated regions emptied, hand-written text merged cleanly, to be regenerated"
        elif path in additive:
            # --diff3 keeps each side's added block whole; plain --union trims the lines two blocks share
            # and splices multi-line rows into one (seen on the hook registry).
            _, marked = merge3(ours, base, theirs, "--diff3")
            if not only_additions(marked):
                left.append(f"{path}: a side changed or removed existing lines, not only added rows")
                continue
            code, merged = merge3(ours, base, theirs, "--union", "--diff3")
            target.write_text(merged)
            how = "additive file: the rows of both sides kept whole, trunk's first"
        else:
            left.append(f"{path}: hand-written, not listed as additive")
            continue
        git("add", "--", path)
        print(f"resolved {path} ({how})")
    for line in left:
        print(f"CONFLICT {line}")
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
