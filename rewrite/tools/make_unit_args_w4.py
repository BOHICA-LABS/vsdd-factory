"""Builds the launch arguments of one wave 4 unit for rewrite/workflows/widen-build-unit.js.

Usage: python3 make_unit_args_w4.py <key> --checks "<the base's check results>" [--base <commit>]
                                    [--not-landed-ok] [<in-flight key> ...]

The unit's worktree must exist (rewrite/tools/unit.sh new <key>), unless --base is given (a dry run).
Prints the JSON and saves it as rewrite/plans/widen/launch/widen-<key>.json (or under $UNIT_ARGS_DIR).

The same tool as make_unit_args_w3.py, for wave 4: the unit's row is read from section 4 of
rewrite/plans/widen/wave-4/ORDER.md (its After cell holds the earlier units, a semicolon, then the units
of this wave; "The same, and ..." takes the row above it), and the notes carry, word for word from
rewrite/plans/widen/wave-4/LAUNCH-NOTES.md: every bullet of "Every unit", and every bullet of a later
section whose head (the text before the first colon) names the unit. The numbered items of "For the
orchestrating session at a cut" that name the unit are printed to standard error.

A unit is cut when every unit of its After cell is on the trunk; a unit that is not in LANDED of
make_unit_args_w2.py stops the tool unless --not-landed-ok is given (a dry run, or a cut from the stack
of closed units that wait to land). What the machine and the session ask of every builder is the shared
text of make_unit_args_w2.py, with this wave's path file named.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_unit_args_w2 as w2  # noqa: E402  (LANDED, the shared text, bullets, pytest_set)
import make_unit_args_w3 as w3  # noqa: E402  (the readers of an ORDER.md table and of a notes file)

R = w2.R
U = w2.U
OUT = Path(os.environ.get('UNIT_ARGS_DIR') or R / 'rewrite/plans/widen/launch')
W4 = R / 'rewrite/plans/widen/wave-4'
NOTES = 'rewrite/plans/widen/wave-4/LAUNCH-NOTES.md'
UNITS = '4. The units'
LANDED = w2.LANDED.replace('seam 2 of this wave', 'seam 2 of wave 2')


def shared_text() -> str:
    """Wave 3's shared text, with this wave's path rules named."""
    body = w3.shared_text()
    if body.count('rewrite/plans/widen/wave-3/paths.txt') != 1:
        raise SystemExit('the shared text names the path file of wave 3 otherwise than once')
    return body.replace('rewrite/plans/widen/wave-3/paths.txt', 'rewrite/plans/widen/wave-4/paths.txt')


def wave_rows() -> dict:
    """The rows of wave-4/ORDER.md section 4, a cell 'The same, and ...' joined to the row above it."""
    rows = w3.table_rows(W4 / 'ORDER.md', UNITS)
    before = None
    for key, row in rows.items():
        cell = row['after']
        if cell.startswith('The same'):
            if before is None:
                raise SystemExit(f'{key}: "The same" in the first row of the units table')
            earlier, _, inside = before.partition(';')
            more, _, own_inside = cell.partition(';')
            row['after'] = f"{earlier.strip()}{more[len('The same'):]}; {(own_inside or inside).strip()}"
        before = row['after']
    return rows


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
    rows = wave_rows()
    earlier = {**w3.table_rows(w2.W2 / 'ORDER.md', '2. The units'),
               **w3.table_rows(w3.W3 / 'ORDER.md', '2. The units')}
    if key not in rows or '(wave' in key:
        raise SystemExit(f'{key} is no unit of wave-4/ORDER.md section 4')
    if not (W4 / f'{key}.md').is_file():
        raise SystemExit(f'no plan rewrite/plans/widen/wave-4/{key}.md')
    if not base:
        base = subprocess.run(['git', '-C', str(R), 'rev-parse', '--verify', '-q', f'refs/widen/{key}/onto'],
                              capture_output=True, text=True).stdout.strip()
    if not base:
        raise SystemExit(f'no worktree for {key}: run rewrite/tools/unit.sh new {key} first')
    if not checks:
        raise SystemExit('--checks "<the base\'s check results>" is required')
    row = rows[key]
    needs = w3.after_units(row['after'], earlier)
    missing = [n for n in needs if not w3.landed(n)]
    if missing and not not_landed_ok:
        raise SystemExit(f"{key} is cut After \"{row['after']}\"; not in LANDED of make_unit_args_w2.py: "
                         f"{', '.join(missing)} (--not-landed-ok for a dry run or a stacked cut)")
    text = (W4 / 'LAUNCH-NOTES.md').read_text()
    every, lines = w3.notes_for(key, text)
    where = (f"Your worktree is cut from the trunk commit {base[:8]}, which holds what has landed of the widening: {LANDED}. "
             f"What must be below you by your row of rewrite/plans/widen/wave-4/ORDER.md section 4 (\"{row['after']}\") is "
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
        'plan': f'rewrite/plans/widen/wave-4/{key}.md',
        'in_flight': [f"{other} ({both[other]['packages']})" if other in both else other for other in others],
        'base_checks': checks,
        'checks_pytest': w2.pytest_set(key),
        'notes': head + shared_text() + special,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'widen-{key}.json').write_text(json.dumps(args, indent=1))
    print(json.dumps(args))
    for item in w3.cut_items(key, text):
        print(f'at this cut, check: {item}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
