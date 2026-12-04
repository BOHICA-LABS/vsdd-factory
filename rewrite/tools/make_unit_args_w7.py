"""Builds the launch arguments of one wave 7 unit for rewrite/workflows/widen-build-unit.js.

Usage: python3 make_unit_args_w7.py <key> --checks "<the base's check results>" [--base <commit>]
           [--base-kind top|built|join] [--base-units "<unit> ..."] [--batches "<batch> ...|none"]
           [--as "<name in the row>=<key as cut>[,<key>]"]... [--also "<key> ..."]
           [--base-text "<a sentence on the base>"] [--more "<pytest targets>"] [--not-landed-ok]
           [<in-flight key> ...]

The unit's worktree must exist (rewrite/tools/unit.sh new <key> <the commit of its tree>), unless --base is
given (a dry run). Prints the JSON and saves it as rewrite/plans/widen/launch/widen-<key>.json (or under
$UNIT_ARGS_DIR).

The tool of rewrite/plans/widen/wave-7/RESOLUTIONS.md section 5: the tool of wave 5 (make_unit_args_w5.py,
whose helpers and whose reader of the cuts table are used here by import) with the paths of wave 7 and the
tables of that section. The keys are eight: proof-green, proof-brown, proof-team-1, proof-team-2,
proof-team-3, docs-user-1, docs-user-2, docs-user-3 (proof-team.md and docs-user.md are maps, no keys).

- The plan is rewrite/plans/widen/wave-7/<key>.md, and with it the resolutions file of its group
  (RESOLUTIONS-proofs.md, RESOLUTIONS-teamproof.md, RESOLUTIONS-docs.md) is given as part of the plan. While
  the base does not hold the plan, the notes send the builder to the main checkout for both.
- A unit is cut when every unit of the second cell of its row of the cuts table (wave-7/ORDER.md, "8. The
  order of the cuts") has its mark `built`; the tool stops when one is missing, and never on a unit of the
  After cell that is neither in that cell nor on the stack. A close-out batch a row names (co-e2e,
  co-skills-control-tests) is no unit: the tool says whether its branch exists and whether it is below the
  base. Two things a row names without a key are fitted by the orchestrating session: --as gives the key (or
  keys) a name of the row was in fact cut as ("team-delivery=team-delivery-b"; wave 6's close cuts some of
  its units in parts), --also adds keys that must be built and on the base ("the units that build HC-2 and
  HC-4", "the round that builds PT-3").
- The base is refs/widen/<key>/onto, the commit `unit.sh new` was given: the stack's top, one unit's built
  tree or a join, as the third cell says. proof-team-3 and docs-user-3 are refused while
  next/tests/team/PASSED is no file of the base (--not-landed-ok passes it, for a dry run).
- The sentence on the base is the section's, by kind of base; --base-text adds the orchestrating session's
  own sentence (for proof-team-3 the section's sentence on PASSED is the default).
- The pytest line: pytest_set(key) and what the section's table adds; for the three keys of proof-team the
  folder tests/team, which is outside testpaths and is named by its path (the files inside it are then left
  out of the line). review_checks_pytest and confirm_checks_pytest are the key's own test files as the
  section lists them.
- The notes also carry the row's cells, the key's table of breaks with the tables of the units below it in
  whose files it has a hunk (where the base holds them), that no agent starts a real session, and the
  sections of ORDER.md 10 the section names for the key.

The numbered items of "For the orchestrating session at a cut" that name the unit, and what the tool could
and could not verify of the base, are printed to standard error. Section 9 of ORDER.md (the order of the runs)
is the orchestrating session's and goes into no builder's notes.
"""
import fnmatch
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_unit_args_w2 as w2  # noqa: E402  (the shared text, bullets, pytest_set, the spine)
import make_unit_args_w3 as w3  # noqa: E402  (the readers of an ORDER.md table and of a notes file)
import make_unit_args_w5 as w5  # noqa: E402  (git, names, listed, tree_files, record_of, the cuts table's reader)

R = w2.R
U = w2.U
OUT = Path(os.environ.get('UNIT_ARGS_DIR') or R / 'rewrite/plans/widen/launch')
WIDEN = R / 'rewrite/plans/widen'
W7 = WIDEN / 'wave-7'
NOTES = 'rewrite/plans/widen/wave-7/LAUNCH-NOTES.md'
ORDER7 = 'rewrite/plans/widen/wave-7/ORDER.md'
PATHS7 = 'rewrite/plans/widen/wave-7/paths.txt'
UNITS = w5.UNITS
LANDED = w5.LANDED
SET_FORM = w5.SET_FORM
QUEUE = w5.QUEUE
RUN_BREAKS = w5.RUN_BREAKS
git, git_ok, names, listed, tree_files, record_of = w5.git, w5.git_ok, w5.names, w5.listed, w5.tree_files, w5.record_of

KEYS = ('proof-green', 'proof-brown', 'proof-team-1', 'proof-team-2', 'proof-team-3',
        'docs-user-1', 'docs-user-2', 'docs-user-3')
TP = 'next/tests/team/PASSED'
NEEDS_TP = ('proof-team-3', 'docs-user-3')
# The units of wave 6 the rows of this wave name, for as long as wave-6/ORDER.md has no section 4 (its close
# writes it); a part of one of them is given with --as.
WAVE6 = ('team-delivery', 'hand-commits', 'lint-close', 'docs-contrib', 'flags-duties', 'proof-drivers')
GROUP = {'proof-green': 'RESOLUTIONS-proofs.md', 'proof-brown': 'RESOLUTIONS-proofs.md',
         'proof-team-1': 'RESOLUTIONS-teamproof.md', 'proof-team-2': 'RESOLUTIONS-teamproof.md',
         'proof-team-3': 'RESOLUTIONS-teamproof.md',
         'docs-user-1': 'RESOLUTIONS-docs.md', 'docs-user-2': 'RESOLUTIONS-docs.md', 'docs-user-3': 'RESOLUTIONS-docs.md'}
# RESOLUTIONS.md section 5, "Each unit's own tests": what is added to pytest_set(key).
GEN = ['tests/unit/test_gen_reference_pages.py', 'tests/unit/test_gen_reference_cmd.py']
ADDED = {
    'proof-team-1': ['tests/team', 'tests/unit/test_e2e_story_driver.py'],
    'proof-team-2': ['tests/team', 'tests/unit/test_e2e_story_legs.py', 'tests/unit/test_e2e_story_driver.py'],
    'proof-team-3': ['tests/team'],
    'proof-green': ['tests/cross/test_proof_drivers__proof_green.py'],
    'proof-brown': ['tests/cross/test_proof_drivers__proof_brown.py'],
    'docs-user-1': [],
    'docs-user-2': GEN,
    'docs-user-3': GEN + ['tests/cross/test_proof_team__docs_user.py'],
}
# The same table: the reviewer's and the confirmers' set, where it is not simply the key's own test files.
REVIEW = {
    'proof-team-1': ['tests/team/test_proof_team_base.py', 'tests/team/test_proof_team_tools.py',
                     'tests/team/test_proof_team_run.py'],
    'proof-team-3': ['tests/team/test_proof_team_passage.py', 'tests/lint/test_proof_team_passage.py'],
}
REVIEW_MORE = {  # beside the key's own test files
    'proof-green': ['tests/cross/test_proof_drivers__proof_green.py'],
    'proof-brown': ['tests/cross/test_proof_drivers__proof_brown.py'],
    'docs-user-3': GEN + ['tests/cross/test_proof_team__docs_user.py'],
}
# "A key with a hunk in a file of a unit below it also runs that unit's table" (run where the base holds it).
ALSO_BREAKS = {
    'proof-team-1': ['team_harness'],
    'proof-team-2': ['proof_team_1', 'e2e_story', 'skills_control'],
    'proof-team-3': ['e2e_story', 'skills_control'],
    'docs-user-2': ['docs_user_1'],
    'docs-user-3': ['docs_user_1', 'docs_user_2'],
}
# The sections of ORDER.md 10 a key is told to read as part of its plan.
READ_ALSO = {
    'proof-team-1': '10.1 to 10.4', 'proof-team-2': '10.1 to 10.4', 'proof-team-3': '10.1 to 10.4',
    'proof-green': '10.6 and 10.7', 'proof-brown': '10.6 and 10.7',
}
TP_TEXT = ("It holds next/tests/team/PASSED: the three proofs passed on the commit that file names. Below you stand "
           "proof-team-2, the round that built PT-3, hub-run and the batch co-skills-control-tests; nothing on your "
           "base is a plan to you.")


def shared_text() -> str:
    """Wave 3's shared text, with this wave's path rules named."""
    body = w3.shared_text()
    if body.count('rewrite/plans/widen/wave-3/paths.txt') != 1:
        raise SystemExit('the shared text names the path file of wave 3 otherwise than once')
    return body.replace('rewrite/plans/widen/wave-3/paths.txt', PATHS7)


def cuts_rows() -> dict:
    """The rows of wave-7/ORDER.md section 8, read by the reader of make_unit_args_w5.py (its corrections
    reach this tool): key -> when, tree, plans, skip, owed."""
    saved = (w5.W5, w5.ORDER5)
    w5.W5, w5.ORDER5 = W7, ORDER7
    try:
        rows = w5.cuts_rows()
    finally:
        w5.W5, w5.ORDER5 = saved
    if sorted(rows) != sorted(KEYS):
        raise SystemExit(f'{ORDER7} section 8 holds the rows {sorted(rows)}, not the eight keys')
    return rows


def all_rows() -> tuple:
    """(the rows of this wave, the rows of every earlier wave's units table)."""
    rows = w3.table_rows(W7 / 'ORDER.md', UNITS)
    earlier = {**w3.table_rows(w2.W2 / 'ORDER.md', '2. The units'),
               **w3.table_rows(w3.W3 / 'ORDER.md', '2. The units'),
               **w3.table_rows(WIDEN / 'wave-4/ORDER.md', UNITS),
               **w3.table_rows(WIDEN / 'wave-5/ORDER.md', UNITS)}
    six = w3.table_rows(WIDEN / 'wave-6/ORDER.md', UNITS)
    for name in WAVE6:  # until wave 6's close has written its section 4, or where it cut the unit in parts
        six.setdefault(name, {'packages': 'wave 6', 'builds': '', 'after': ''})
    return rows, {**earlier, **six}


def is_batch(name: str) -> bool:
    return name.startswith('co-')


def main() -> int:
    argv = sys.argv[1:]
    if not argv:
        raise SystemExit(__doc__)
    key = argv.pop(0)
    checks, base, not_landed_ok = '', '', False
    kind, base_units, batches, base_text, more = '', None, None, '', ''
    cut_as, also = {}, []
    while argv and argv[0].startswith('--'):
        flag = argv.pop(0)
        if flag == '--checks':
            checks = argv.pop(0)
        elif flag == '--base':
            base = argv.pop(0)
        elif flag == '--not-landed-ok':
            not_landed_ok = True
        elif flag == '--base-kind':
            kind = argv.pop(0)
            if kind not in ('top', 'built', 'join'):
                raise SystemExit('--base-kind is top, built or join')
        elif flag == '--base-units':
            base_units = argv.pop(0).split()
        elif flag == '--batches':
            value = argv.pop(0)
            batches = [] if value == 'none' else value.split()
        elif flag == '--as':
            name, _, keys = argv.pop(0).partition('=')
            if not name or not keys:
                raise SystemExit('--as takes "<name in the row>=<key as cut>[,<key>]"')
            cut_as[name] = keys.split(',')
        elif flag == '--also':
            also += argv.pop(0).split()
        elif flag == '--base-text':
            base_text = ' '.join(argv.pop(0).split())
        elif flag == '--more':
            more = argv.pop(0)
        else:
            raise SystemExit(f'unknown option {flag}')
    others = argv
    if key not in KEYS:
        raise SystemExit(f'{key} is no key of wave 7 ({", ".join(KEYS)}); proof-team and docs-user are maps')
    rows, earlier = all_rows()
    cuts = cuts_rows()
    if key not in rows:
        raise SystemExit(f'{key} is no unit of {ORDER7} section 4')
    plan = f'rewrite/plans/widen/wave-7/{key}.md'
    group = f'rewrite/plans/widen/wave-7/{GROUP[key]}'
    for path in (plan, group):
        if not (R / path).is_file():
            raise SystemExit(f'no file {path}')
    dry = bool(base)
    if not base:
        base = git('rev-parse', '--verify', '-q', f'refs/widen/{key}/onto', check=False)
    if not base:
        raise SystemExit(f'no worktree for {key}: run rewrite/tools/unit.sh new {key} <the commit of its tree> first')
    base = git('rev-parse', '--verify', base + '^{commit}')
    if not checks:
        raise SystemExit('--checks "<the base\'s check results>" is required')
    row, cut = rows[key], cuts[key]
    both = {**earlier, **rows}

    def fitted(found: list) -> list:
        """The names of a cell as the units were in fact cut (--as), each once."""
        out = []
        for n in found:
            for k in cut_as.get(n, [n]):
                if k not in out:
                    out.append(k)
        return out

    def known(n: str) -> bool:
        return n in both or n in cut_as or any(n in keys for keys in cut_as.values()) or n in also

    # The cuts row: who must be built, what the base is made of, who is a plan.
    when_names = names(cut['when'])
    waits = fitted([n for n in when_names if known(n) and not is_batch(n)]) + [a for a in also]
    wait_batches = [n for n in when_names if is_batch(n)]
    tree_units, _, tree_batches = cut['tree'].partition('with the batch')
    row_units = fitted([n for n in names(tree_units) if known(n) and not is_batch(n)])
    row_batches = [n for n in names(tree_batches) if is_batch(n)]
    if base_units is None:
        base_units = row_units + [a for a in also if a not in row_units]
    if batches is None:
        batches = row_batches
    if not kind:
        kind = 'top' if cut['tree'].startswith("The stack's top") else ('built' if len(base_units) == 1 else 'join')
    if kind == 'built' and len(base_units) != 1:
        raise SystemExit(f'--base-kind built needs one unit, got {base_units}')
    if kind == 'join' and len(base_units) < 2:
        raise SystemExit(f'--base-kind join needs two units or more, got {base_units}')
    if kind == 'top':
        base_units = []
    files = tree_files(base)
    held = {}
    # A landed unit is below the base only when the base stands on the pushed trunk (2026-12-04: a tree cut from the
    # preview of survey-build holds nothing that landed after it, whatever LANDED says; for such a base a landed
    # unit counts only by its outcome file or by its branch, as any other).
    pushed = git('rev-parse', '-q', '--verify', 'refs/remotes/origin/rewrite/v1', check=False)
    on_trunk = bool(pushed) and git_ok('merge-base', '--is-ancestor', pushed, base)

    def below(name: str) -> bool:
        """Landed, where the base stands on the pushed trunk; one of the built trees the base is made of; a
        closed level under the base (its branch has a commit of its own and is an ancestor of the base: a unit
        cut and not yet sealed has none, and its branch's head is only the commit it was cut from); or a unit or
        a round whose own outcome file the base holds."""
        if name not in held:
            head = git('rev-parse', '-q', '--verify', f'refs/heads/widen/{name}', check=False)
            onto = git('rev-parse', '-q', '--verify', f'refs/widen/{name}/onto', check=False)
            held[name] = bool(
                (w3.landed(name) and on_trunk) or name in base_units
                or (head and head != onto and git_ok('merge-base', '--is-ancestor', head, base))
                or any(f in files for f in record_of(name)))
        return held[name]

    told = []  # what the tool verified of the base, for standard error
    row_plans = fitted([n for n in names(cut['plans']) if known(n)])
    plans = [n for n in row_plans if not below(n)]
    if plans != row_plans:
        told.append('a plan by the cuts row, but in the base: ' + ', '.join(n for n in row_plans if n not in plans))
    not_built = [n for n in waits if not git_ok('rev-parse', '-q', '--verify', f'refs/widen/{n}/built')]
    if not_built and not not_landed_ok:
        raise SystemExit(f"{key} is cut when the builders of {listed(waits)} are done; no mark built yet: "
                         f"{', '.join(not_built)} (--as fits a name of the row to the key it was cut as; "
                         "--not-landed-ok for a dry run)")
    if not_built:
        told.append(f"NOT BUILT YET (no refs/widen/<unit>/built): {', '.join(not_built)}")
    for b in dict.fromkeys(wait_batches + batches):
        there = git_ok('rev-parse', '-q', '--verify', f'refs/heads/widen/{b}')
        told.append(f"the close-out batch {b}: " + ('its branch exists' if there else 'NO BRANCH widen/' + b)
                    + ('; it is below the base' if below(b) else '; IT IS NOT BELOW THE BASE'))
    if 'the units that build HC-2 and HC-4' in cut['when']:
        # rewrite/plans/widen/wave-6/RESOLUTIONS.md section 3, item 10: they are team-delivery (HC-2, its B6) and
        # hand-commits (HC-4, its H9), each the key of its unit's last cut, and both are already in the row.
        told.append('"the units that build HC-2 and HC-4" of the row are team-delivery and hand-commits (wave 6\'s '
                    'close), both named in the row: no --also is needed for them')
    if 'PT-3' in row['after'] and not also:
        told.append('the After cell names "the round that builds PT-3" without a key: give its key with --also')
    if key in NEEDS_TP:
        if TP not in files and not not_landed_ok:
            raise SystemExit(f'{key} is refused: {TP} is no file of the base {base[:8]} (the three proofs have not '
                             'passed on it; --not-landed-ok for a dry run)')
        told.append(f"{TP} {'is' if TP in files else 'IS NOT'} a file of the base")
    after_all = fitted([n for n in w3.after_units(row['after'], earlier) if not is_batch(n)])
    more_plans = [n for n in after_all if n not in plans and not below(n) and n not in base_units and n != key]
    for n in base_units:
        mark = git('rev-parse', '-q', '--verify', f'refs/widen/{n}/built', check=False)
        if not mark:
            continue
        told.append(f"the base {'is' if mark == base else 'is not'} the mark built of {n} ({mark[:8]})"
                    + ('' if mark == base else f", which {'is' if git_ok('merge-base', '--is-ancestor', mark, base) else 'is not'} below it"))
    if key == 'proof-team-1':
        told.append("its base is T0, the tree of team-harness AFTER ITS FIX PASS (the mark of its last fix, not the "
                    "mark built): say so with --base-text")
    if kind == 'top':
        tops = [b for b in git('for-each-ref', '--format=%(refname:short)', 'refs/heads/widen').split('\n')
                if b and git('rev-parse', b) == base]
        told.append(f"the base {base[:8]} is the head of {listed(tops)}" if tops
                    else f"the base {base[:8]} is the head of no branch widen/<key> (the trunk, or a commit named by hand)")

    # The sentence on the base, by its kind (the section's words).
    plans_are = (f"{listed(plans)} {'is a plan' if len(plans) == 1 else 'are plans'} to you, as your row of "
                 f"{ORDER7} section 8 says") if plans else ''
    on_it = (f" (with the close-out batch{'es' if len(batches) > 1 else ''} {listed(batches)} on it)" if batches else '')
    if kind == 'top':
        where = (f"Your worktree is cut from the commit {base[:8]}, the top of the stack of closed units above the "
                 f"trunk (or the trunk, once that stack has landed): it holds what has landed of the widening "
                 f"({LANDED}) and every closed level of the stack.")
        if plans:
            where += (f" No unit of waves 5 and 6 is in it: {plans_are}; a test of yours that needs one of them "
                      "skips, naming it, and your unit is synced onto each when it closes.")
        if key == 'proof-team-3' and not base_text:
            base_text = TP_TEXT
    elif kind == 'built':
        where = (f"Your worktree is cut from the commit {base[:8]}, the built tree of {base_units[0]}{on_it}: its "
                 "builder is done and its review is not, and below it stand the units it was cut from and the stack. "
                 "Read that unit's code as your tree holds it; a name its review changes reaches you when your unit "
                 "is synced onto it at its close." + (f" {plans_are[0].upper() + plans_are[1:]}." if plans else ''))
    else:
        where = (f"Your worktree is cut from the commit {base[:8]}, a join of the built trees of {listed(base_units)}"
                 f"{on_it}: each of those units' builders is done and its review may not be. Read their code as your "
                 "tree holds it; a name a review changes reaches you when your unit is synced onto that unit at its "
                 "close." + (f" {plans_are[0].upper() + plans_are[1:]}." if plans else ''))
    if more_plans:
        where += (f" Also not in your base, though your row of section 8 does not name {'it' if len(more_plans) == 1 else 'them'} "
                  f"as a plan: {listed(more_plans)}, of your After cell: {'it is a plan' if len(more_plans) == 1 else 'they are plans'} "
                  "to you likewise.")
        told.append(f"of the After cell, not below the base and not named in the cuts row (told as plans): {', '.join(more_plans)}")
    if base_text:
        where += ' ' + base_text.rstrip('.') + '.'

    # The plan's place: the plan and, as part of it, its group's resolutions file.
    part_of = (f" The resolutions file your plan names, {group}, is part of your plan"
               + (f", and so are the sections {READ_ALSO[key]} of {ORDER7}" if key in READ_ALSO else '') + '.')
    if git_ok('cat-file', '-e', f'{base}:{plan}'):
        plan_where = part_of
    else:
        plan_where = (
            f" YOUR PLAN IS NOT IN YOUR WORKTREE: the plans of this wave were closed after your base was made. Read it "
            f"in the main checkout, {R / plan}, and with it, in {W7}: {GROUP[key]} (part of your plan), ORDER.md"
            + (f" (its sections {READ_ALSO[key]} are part of your plan too)" if key in READ_ALSO else '')
            + ", paths.txt, LAUNCH-NOTES.md, RESOLUTIONS.md and the REVIEW files your plan cites. Wherever this task "
            f"names {plan}, {ORDER7} or {PATHS7}, or a file of that folder, it means the file in the main checkout; "
            "those files and your launch file are all you read there, and you write nothing there. Every other path "
            "of this task is a path of your worktree.")
        told.append(f'the base does not hold {plan}: the notes send the builder to the main checkout for it')

    # The pytest line and the two smaller sets.
    def stands(target: str) -> bool:
        return any(fnmatch.fnmatchcase(f, 'next/' + target) for f in files)

    own = []
    for path in sorted(WIDEN.glob('wave-*/paths.txt')):
        for line in path.read_text().split('\n'):
            cells = line.split('#', 1)[0].split()
            if len(cells) == 3 and cells[0] == key and cells[1] == 'own' and cells[2].startswith('next/tests/'):
                rel = cells[2][len('next/'):]
                if rel.rsplit('/', 1)[-1].startswith('test_') and rel.endswith('.py') and rel not in own:
                    own.append(rel)
    generated = w2.pytest_set(key).split()
    spine = [s for s in w2.SPINE]
    wanted = [t for t in generated if t not in spine] + ADDED[key] + more.split() + spine
    targets, dropped = [], []
    for t in wanted:
        if t in targets:
            continue
        folder = not t.endswith('.py') and '*' not in t and not t.startswith('-')
        if (t in own or t.startswith('-') or stands(t) or (folder and stands(t.rstrip('/') + '/*'))
                or (folder and any(o.startswith(t.rstrip('/') + '/') for o in own))):
            targets.append(t)
        else:
            dropped.append(t)
    folders = [t for t in targets if not t.endswith('.py') and '*' not in t and not t.startswith('-')]
    inside = [t for t in targets if any(t.startswith(f.rstrip('/') + '/') for f in folders)]
    targets = [t for t in targets if t not in inside]  # pytest collects only the file when its folder is named too
    checks_pytest = ' '.join(targets)
    if key in REVIEW:
        review = list(REVIEW[key])
        stray = [t for t in review if t not in own]
        if stray:
            raise SystemExit(f"{key}: the reviewer's set names a file that is no `own` line of the key: {stray}")
    else:
        review = [t for t in own if not t.startswith('tests/cross/')] + REVIEW_MORE.get(key, [])
    review = list(dict.fromkeys(review))
    review_set = ' '.join(review)
    for label, text in (('checks_pytest', checks_pytest), ('review_checks_pytest', review_set)):
        if not text or not SET_FORM.fullmatch(text):
            raise SystemExit(f'{key}: {label} is empty or holds a character the workflow refuses: {text!r}')
    if dropped:
        told.append('left out of the pytest line, no file of the base: ' + ' '.join(dropped))
    if inside:
        told.append('left out of the pytest line, inside a folder it names: ' + ' '.join(inside))

    # The table of breaks.
    table = f"next/tests/unit/{key.replace('-', '_')}_breaks.json"
    lines7 = [line.split('#', 1)[0].split() for line in (W7 / 'paths.txt').read_text().split('\n')]
    if not any(len(c) == 3 and c[0] == key and c[1] == 'own' and fnmatch.fnmatchcase(table, c[2]) for c in lines7):
        told.append(f'NO LINE of {PATHS7} gives {key} its table of breaks {table}: add `{key}  own  {table}` before the cut')
    # A table of a unit below stands under tests/unit, but for team-harness, which keeps its own in tests/team.
    wanted_also = [next((t for t in (f'next/tests/unit/{a}_breaks.json', f'next/tests/team/{a}_breaks.json') if t in files),
                        f'next/tests/unit/{a}_breaks.json') for a in ALSO_BREAKS.get(key, [])]
    also_tables = [t for t in wanted_also if t in files]
    if wanted_also != also_tables:
        told.append("tables of units below it that the base does not hold (left out of the notes): "
                    + ' '.join(t for t in wanted_also if t not in also_tables))

    text = (W7 / 'LAUNCH-NOTES.md').read_text()
    every, lines = w3.notes_for(key, text)
    head = (f"For every unit of this wave, each line word for word from {NOTES}: "
            + ' '.join(f"[E{n + 1}] {bullet}" for n, bullet in enumerate(every)) + ' ' + where + plan_where + ' ')
    row_text = (
        f" YOUR ROW OF {ORDER7} SECTION 8, word for word. Cut when these builders are done: {cut['when']}. From which "
        f"tree: {cut['tree']}. Coded against a plan: {cut['plans']}. Tests that skip until: {cut['skip']}. What is "
        f"owed when you meet the units you were cut without: {cut['owed']}.")
    team = key.startswith('proof-team-')
    tests_text = (
        " YOUR TESTS. The pytest line of your checks is the set your unit is measured on (your own test files, the "
        "held files your plan names and does not edit, the spine and the lint suite), run once, through the queue for "
        f"test lines ({QUEUE} <the line>, from your worktree's next/); the reviewer and the confirmers run your "
        "unit's own test files, with every break and their own probes. A target that names no file yet is left out "
        "until the file exists. A cross test of a unit you were cut without is not in your set: it skips, naming the "
        "unit and the promise, and first runs at the meeting. No unit of this wave registers a command, adds an "
        "option, a schema, a hook rule, a status section or a table row: no file that walks such a registry is in "
        "your line."
        + (" THE FOLDER tests/team IS OUTSIDE testpaths AND IS NAMED BY ITS PATH in your line, so that the "
           "harness's own tests and the earlier parts' scenarios run with yours; run the line with --durations=0, "
           "and outside the Bash sandbox for scenario 16 (a loopback bind)." if team else '')
        + (" The held files of e2e-story in your line (tests/unit/test_e2e_story_legs.py, "
           "tests/unit/test_e2e_story_driver.py) are held unedited; tests/unit/test_e2e_story_tier.py is in your line "
           "by your hunk." if key == 'proof-team-2' else '')
        + (" tests/unit/test_e2e_story_driver.py is in your line, held, for R1." if key == 'proof-team-1' else '')
        + (" Beside the pytest line you run `uv run --no-sync python tools/check.py static` (from next/), whose "
           "gen_reference step no longer skips on your tree, and `uv run --no-sync python tools/gen_reference.py "
           "--check`." if key == 'docs-user-1' else '')
        + (" The two test files of docs-user-1 (tests/unit/test_gen_reference_pages.py, "
           "tests/unit/test_gen_reference_cmd.py) are in your line by name: you have no line for them and edit "
           "neither." if key in ('docs-user-2', 'docs-user-3') else '')
        + (" tests/cross/test_proof_green__proof_brown.py first runs at the meeting with proof-green."
           if key == 'proof-brown' else ''))
    breaks_text = (
        f" YOUR BREAKS ARE DATA: {table}, entries {{id, file, old, new, tests, runner, why}}, one for every row of your "
        "plan's ordinary use and for each break your plan names (a node test is named with \"runner\": \"node\"); "
        f"{RUN_BREAKS} {key} <the table's path in your worktree> runs them, and your build is done when it exits 0 "
        "over the whole table (with the queue, the only tools you run from the main checkout)."
        + (" You have a hunk in files of units below you, so you also run their tables as your tree holds them, after "
           f"your hunks, and every break of them still holds: {listed(also_tables)}." if also_tables else ''))
    session_text = (
        " NO REAL SESSION. No builder, fixer, reviewer or test of this wave starts a real `claude` session, the "
        "Workflow tool or a proof's driver against the real platform; the checks of the two proofs and of the team "
        "run are tested on a stand-in's records (`--claude <stand-in>`). Every real run is a leg of the order of the "
        "runs and the orchestrating session's.")
    special = ''
    if lines:
        special = (f" What was learned after your plan was closed, each line word for word from {NOTES}: "
                   + ' '.join(f"[{n + 1}] ({title.split(' (')[0].strip()}) {bullet}" for n, (title, bullet) in enumerate(lines)))
    args = {
        'key': key, 'title': row['builds'], 'packages': row['packages'],
        'worktree': f'{U}/{key}', 'base': base,
        'plan': plan,
        'in_flight': [f"{other} ({both[other]['packages']})" if other in both else other for other in others],
        'base_checks': checks,
        'checks_pytest': checks_pytest,
        'checks_pytest_from': 'build',
        'review_checks_pytest': review_set,
        'confirm_checks_pytest': review_set,
        'notes': head + shared_text() + row_text + tests_text + breaks_text + session_text + special,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'widen-{key}.json').write_text(json.dumps(args, indent=1))
    print(json.dumps(args))
    print(f"{key}: base {base[:8]} ({kind}{': ' + ', '.join(base_units) if base_units else ''}"
          f"{'; batches ' + ', '.join(batches) if batches else ''}); plans: {', '.join(plans) or 'none'}; "
          f"notes {len(args['notes'])} characters; pytest line {len(targets)} targets; own tests {len(review)}; "
          f"other tables of breaks {len(also_tables)}" + ('; a dry run' if dry else ''), file=sys.stderr)
    for line in told:
        print(f'  {line}', file=sys.stderr)
    for item in w3.cut_items(key, text):
        print(f'at this cut, check: {item}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
