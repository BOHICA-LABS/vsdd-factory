"""Builds the launch arguments of one wave 3 unit for rewrite/workflows/widen-build-unit.js.

Usage: python3 make_unit_args_w3.py <key> --checks "<the base's check results>" [--base <commit>]
                                    [--not-landed-ok] [<in-flight key> ...]

The unit's worktree must exist (rewrite/tools/unit.sh new <key>), unless --base is given (a dry run).
Prints the JSON and saves it as rewrite/plans/widen/launch/widen-<key>.json (or under $UNIT_ARGS_DIR).

The notes carry, word for word from rewrite/plans/widen/wave-3/LAUNCH-NOTES.md: every bullet of "Every
unit", and every bullet of a later section whose head (the text before the first colon) names the unit.
The section "For the orchestrating session at a cut" is not for a unit: its numbered items that name the
unit are printed to standard error, as what to check before the worktree is cut.

A wave 3 unit is cut when every unit of its After cell is on the trunk (ORDER.md section 2). The cell's
units are looked up in LANDED of make_unit_args_w2.py, the one list of what has landed; a unit that is
not there stops the tool unless --not-landed-ok is given (a dry run, or a stacked cut).

What the machine and the session ask of every builder (the load, the load-only tests, scratch
directories, the waiting rule) is the text of make_unit_args_w2.py from "The first real story run" on,
so that a line added there reaches both waves.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_unit_args_w2 as w2  # noqa: E402  (LANDED, the shared text, bullets)

R = w2.R
U = w2.U
OUT = Path(os.environ.get('UNIT_ARGS_DIR') or R / 'rewrite/plans/widen/launch')
W3 = R / 'rewrite/plans/widen/wave-3'
NOTES = 'rewrite/plans/widen/wave-3/LAUNCH-NOTES.md'
AT_A_CUT = 'For the orchestrating session at a cut'
# One list of what has landed, kept in the wave 2 tool; its "this wave" is wave 2.
LANDED = w2.LANDED.replace('seam 2 of this wave', 'seam 2 of wave 2')


def shared_text() -> str:
    """Wave 2's common notes after its own head, with this wave's path rules named."""
    head, sep, body = w2.COMMON.partition('{where} ')
    if not sep or not body.startswith('The first real story run'):
        raise SystemExit('make_unit_args_w2.COMMON no longer splits at "{where} The first real story run"')
    if body.count('rewrite/plans/widen/wave-2/paths.txt') != 1 or '{' in body:
        raise SystemExit('make_unit_args_w2.COMMON: the shared text names wave 2 otherwise than once, or holds a brace')
    return body.replace('rewrite/plans/widen/wave-2/paths.txt', 'rewrite/plans/widen/wave-3/paths.txt')


def section(text: str, title_start: str) -> str:
    """The body of the second-level section whose title starts with title_start, or ''."""
    for part in re.split(r'\n## ', text)[1:]:
        title, _, body = part.partition('\n')
        if title.startswith(title_start):
            return body
    return ''


def table_rows(order: Path, title_start: str) -> dict:
    """The unit rows of one section of an ORDER.md: key -> packages, builds, after."""
    rows = {}
    for line in section(order.read_text(), title_start).split('\n'):
        cells = [c.strip() for c in line.split(' | ')]
        m = re.match(r'\| `([a-z0-9-]+)`$', cells[0]) if cells else None
        if m and len(cells) >= 5:
            rows[m.group(1)] = {'packages': cells[1], 'builds': cells[2], 'after': cells[4].rstrip(' |')}
    return rows


def after_units(cell: str, earlier: dict) -> list:
    """The units an After cell names: every backticked name (a unit of any wave), and for "the
    agents" every agents unit of wave 2."""
    names = re.findall(r'`([a-z0-9-]+)`', cell)
    if re.search(r'\bthe agents\b', cell, re.I):
        names += [k for k in earlier if k.startswith('agents-')]
    seen, out = set(), []
    for n in names:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out


def landed(key: str) -> bool:
    return re.search(rf'(?<![a-z0-9-]){re.escape(key)}(?![a-z0-9-])', w2.LANDED) is not None


def notes_for(key: str, text: str) -> tuple:
    """(every-unit bullets, [(section title, bullet)] that name the key in the head)."""
    every = w2.bullets(section(text, 'Every unit'))
    if not every:
        raise SystemExit(f'{NOTES} has no bullets under "Every unit"')
    found = []
    for part in re.split(r'\n## ', text)[1:]:
        title, _, body = part.partition('\n')
        if title.startswith('Every unit') or title.startswith(AT_A_CUT):
            continue
        for bullet in w2.bullets(body):
            head = bullet.split(':', 1)[0]
            if key in re.findall(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', head):
                found.append((title, bullet))
    return every, found


def cut_items(key: str, text: str) -> list:
    """The numbered items of the at-a-cut section that name the key, each joined to one line."""
    items, cur = [], None
    for line in section(text, AT_A_CUT).split('\n'):
        if re.match(r'\d+\. ', line):
            if cur is not None:
                items.append(cur)
            cur = line.strip()
        elif line.startswith('   ') and cur is not None:
            cur += ' ' + line.strip()
        else:
            if cur is not None:
                items.append(cur)
            cur = None
    if cur is not None:
        items.append(cur)
    return [i for i in items if f'`{key}`' in i]


def main() -> int:
    argv = sys.argv[1:]
    if not argv:
        raise SystemExit(__doc__)
    key = argv.pop(0)
    checks, base, not_landed_ok = '', '', False
    while argv and argv[0].startswith('--'):
        flag = argv.pop(0)
        if flag == '--checks':
            checks = argv.pop(0)
        elif flag == '--base':
            base = argv.pop(0)
        elif flag == '--not-landed-ok':
            not_landed_ok = True
        else:
            raise SystemExit(f'unknown option {flag}')
    others = argv
    rows = table_rows(W3 / 'ORDER.md', '2. The units')
    earlier = table_rows(w2.W2 / 'ORDER.md', '2. The units')
    if key not in rows:
        raise SystemExit(f'{key} is no unit of wave-3/ORDER.md section 2')
    if not (W3 / f'{key}.md').is_file():
        raise SystemExit(f'no plan rewrite/plans/widen/wave-3/{key}.md')
    if not base:
        base = subprocess.run(['git', '-C', str(R), 'rev-parse', '--verify', '-q', f'refs/widen/{key}/onto'],
                              capture_output=True, text=True).stdout.strip()
    if not base:
        raise SystemExit(f'no worktree for {key}: run rewrite/tools/unit.sh new {key} first')
    if not checks:
        raise SystemExit('--checks "<the base\'s check results>" is required')
    row = rows[key]
    needs = after_units(row['after'], earlier)
    missing = [n for n in needs if not landed(n)]
    if missing and not not_landed_ok:
        raise SystemExit(f"{key} is cut After \"{row['after']}\"; not in LANDED of make_unit_args_w2.py: "
                         f"{', '.join(missing)} (--not-landed-ok for a dry run or a stacked cut)")
    text = (W3 / 'LAUNCH-NOTES.md').read_text()
    every, lines = notes_for(key, text)
    where = (f"Your worktree is cut from the trunk commit {base[:8]}, which holds what has landed of the widening: {LANDED}. "
             f"What must be below you by your row of rewrite/plans/widen/wave-3/ORDER.md section 2 (\"{row['after']}\") is "
             f"among them"
             + (f", but for {', '.join(missing)}, which the orchestrating session stacks or lands before your unit does" if missing else '')
             + "; a unit your plan names that is not in this list is still being built or fixed in its own worktree, and "
             "you meet it when your unit is replayed.")
    head = (f"For every unit of this wave, each line word for word from {NOTES}: "
            + ' '.join(f"[E{n + 1}] {bullet}" for n, bullet in enumerate(every)) + ' ' + where + ' ')
    special = ''
    if lines:
        special = (f" What was learned after your plan was closed, each line word for word from {NOTES}: "
                   + ' '.join(f"[{n + 1}] ({title.split(' (')[0].strip()}) {bullet}" for n, (title, bullet) in enumerate(lines)))
    both = {**earlier, **rows}
    args = {
        'key': key, 'title': row['builds'], 'packages': row['packages'],
        'worktree': f'{U}/{key}', 'base': base,
        'plan': f'rewrite/plans/widen/wave-3/{key}.md',
        'in_flight': [f"{other} ({both[other]['packages']})" if other in both else other for other in others],
        'base_checks': checks,
        'checks_pytest': w2.pytest_set(key),
        'notes': head + shared_text() + special,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'widen-{key}.json').write_text(json.dumps(args, indent=1))
    print(json.dumps(args))
    for item in cut_items(key, text):
        print(f'at this cut, check: {item}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
