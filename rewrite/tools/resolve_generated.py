#!/usr/bin/env python3
"""Resolve the mechanical conflicts of a unit's rebase onto the trunk. Standard library only.
Kept in rewrite/plans/widen/proto/ until the orchestrating session installs it beside rewrite/tools/unit.sh.

Run inside the unit's worktree while `git rebase <trunk>` is stopped on conflicts:

    python3 -B resolve_generated.py [--additive <repo-relative path>]...

For every conflicted path it does one of four things and stages the result:
- a wholly generated file: takes the trunk's copy (the generator rewrites it afterwards);
- a file with generated regions: merges the three versions with every generated region emptied; if
  that merge is clean the hand-written text is merged and the generator refills the regions;
- a path named with --additive: keeps the rows of both sides (git merge-file --union); a TOML file of
  `[[table]]` rows is joined by WHOLE ROWS instead (the trunk's text, a row the unit alone changed taking the
  unit's text, then every row the unit added), and no TOML file is written that does not parse (ORCH-180:
  the join by lines interleaved two rows that were added at one place);
- anything else, or a file whose hand-written text conflicts: leaves it alone and reports it.

Exit 0 when nothing is left conflicted, 1 when real conflicts remain (listed on stdout).
The caller then runs tools/build.py, `git add -A` and `git rebase --continue`.
"""
from __future__ import annotations

import fnmatch
import re
import subprocess
import sys
import tempfile
import tomllib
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


ROW = re.compile(r"^\[\[([^\]]+)\]\]\s*(#.*)?$")
NAME = re.compile(r'^name\s*=\s*"((?:[^"\\]|\\.)*)"', re.M)


def toml_rows(text: str) -> tuple[str, list[tuple[tuple[str, str], str]], str] | None:
    """The head of a TOML file, its `[[table]]` rows as (key, text) and what follows the last row. A row's text
    begins after the last line of the row before it that is neither blank nor a comment (so the comments above a
    row, a section's heading among them, are the row's), and ends at its own last such line; the first row begins
    at the comment lines directly above its `[[table]]` line. A row's key is the table with the row's `name`, or
    with the row's whole text when it has none. None when the file has no such row or a key stands twice (then
    it is no file of rows and the caller joins it by lines)."""
    lines = text.split("\n")
    starts = [i for i, line in enumerate(lines) if ROW.match(line.strip())]
    if not starts:
        return None
    ends = []
    for n, start in enumerate(starts):
        end = (starts[n + 1] if n + 1 < len(starts) else len(lines)) - 1
        while end > start and (not lines[end].strip() or lines[end].lstrip().startswith("#")):
            end -= 1
        ends.append(end)
    first = starts[0]
    while first > 0 and lines[first - 1].startswith("#"):
        first -= 1
    rows = []
    for n, start in enumerate(starts):
        begin = first if n == 0 else ends[n - 1] + 1
        body = "\n".join(lines[begin:ends[n] + 1]).strip("\n")
        table = ROW.match(lines[start].strip()).group(1).strip()
        named = NAME.search(body)
        rows.append(((table, named.group(1) if named else body), body))
    if len({key for key, _ in rows}) != len(rows):
        return None
    return "\n".join(lines[:first]), rows, "\n".join(lines[ends[-1] + 1:])


def join_rows(ours: str, base: str, theirs: str) -> tuple[str | None, str]:
    """(the joined text, how) for a TOML file of rows, or (None, why not). The trunk's text stands whole and
    first; a row the unit alone changed takes the unit's text; every row the unit added follows at the end, in
    the unit's order; a row the unit alone removed is removed. A row both sides changed in two ways (a removal
    is a change), a row both sides added under one key with two texts, and a head both sides changed cannot be
    joined: (None, the reason). A file that is no file of rows answers (None, "")."""
    split = [toml_rows(text) for text in (ours, base, theirs)]
    if None in split:
        return None, ""
    (head_o, rows_o, _), (head_b, rows_b, tail_b), (head_t, rows_t, tail_t) = split
    if tail_t.strip() != tail_b.strip():
        return None, "the unit changed the text after the last row"
    o, b, t = dict(rows_o), dict(rows_b), dict(rows_t)
    text = ours
    if head_t != head_b and head_o != head_t:
        if head_o != head_b:
            return None, "both sides changed the text above the first row"
        text = head_t + text[len(head_o):]
    changed = added = removed = 0
    for key, body in rows_b:
        if key not in t:
            if key not in o:
                continue
            if o[key] != body:
                return None, f"the unit removed the row {key[0]} {key[1][:60]!r}, which the trunk changed"
            if text.count(body) != 1:
                return None, f"the row {key[0]} {key[1][:60]!r} could not be placed"
            at = text.index(body)
            rest = text[at + len(body):]
            text = text[:at] + (rest[2:] if rest.startswith("\n\n") else rest.lstrip("\n"))
            removed += 1
            continue
        if t[key] == body or o.get(key) == t[key]:
            continue
        if key not in o or o[key] != body:
            return None, f"both sides changed the row {key[0]} {key[1][:60]!r}"
        if text.count(body) != 1:
            return None, f"the row {key[0]} {key[1][:60]!r} could not be placed"
        text = text.replace(body, t[key])
        changed += 1
    text = text.rstrip("\n")
    for key, body in rows_t:
        if key in b:
            continue
        if key in o:
            if o[key] != body:
                return None, f"both sides added the row {key[0]} {key[1][:60]!r} with two texts"
            continue
        text += "\n\n" + body
        added += 1
    text += "\n"
    try:
        tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        return None, f"the join by rows does not parse ({error})"
    again = toml_rows(text)
    if again is None or len(again[1]) != len(rows_o) + added - removed:
        return None, "the join by rows lost or doubled a row"
    return text, (f"{len(rows_o)} of the trunk, {changed} changed and {removed} removed by the unit alone, "
                  f"{added} added by the unit")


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
            joined, said = join_rows(ours, base, theirs) if path.endswith(".toml") else (None, "")
            if joined is not None:
                target.write_text(joined)
                how = f"additive file of rows, joined by whole rows: {said}"
            elif said:
                left.append(f"{path}: a file of rows that cannot be joined by rows: {said}")
                continue
            else:
                # --diff3 keeps each side's added block whole; plain --union trims the lines two blocks share
                # and splices multi-line rows into one (seen on the hook registry).
                _, marked = merge3(ours, base, theirs, "--diff3")
                if not only_additions(marked):
                    left.append(f"{path}: a side changed or removed existing lines, not only added rows")
                    continue
                code, merged = merge3(ours, base, theirs, "--union", "--diff3")
                if path.endswith(".toml"):
                    try:
                        tomllib.loads(merged)
                    except tomllib.TOMLDecodeError as error:
                        left.append(f"{path}: the join by lines does not parse ({error})")
                        continue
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
