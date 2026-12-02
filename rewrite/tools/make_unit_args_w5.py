"""Builds the launch arguments of one wave 5 unit for rewrite/workflows/widen-build-unit.js.

Usage: python3 make_unit_args_w5.py <key> --checks "<the base's check results>" [--base <commit>]
           [--base-kind top|built|join] [--base-units "<unit> ..."] [--batches "<batch> ...|none"]
           [--base-text "<a sentence on the base>"] [--more "<pytest targets>"] [--not-landed-ok]
           [<in-flight key> ...]

The unit's worktree must exist (rewrite/tools/unit.sh new <key> <the commit of its tree>), unless --base is
given (a dry run). Prints the JSON and saves it as rewrite/plans/widen/launch/widen-<key>.json (or under
$UNIT_ARGS_DIR).

The tool of rewrite/plans/widen/wave-5/RESOLUTIONS.md section 4, on the model of make_unit_args_w4.py with
the readers of make_unit_args_w3.py (section, table_rows, after_units, notes_for, cut_items) and of
make_unit_args_w2.py (bullets, pytest_set). What differs from wave 4:

- A unit of this wave is not cut when its After units have landed. Its row of the cuts table
  (wave-5/ORDER.md, "8. The order of the cuts": Key, Cut when these builders are done, From which tree, Coded
  against a plan, Tests that skip until, Owed at the meeting) says which builders must be done (the mark
  `built`: the tool stops when one is missing), which tree it is cut from (the stack's top, one unit's built
  tree, or a join of built trees, with close-out batches on it) and which units are plans to it. The check
  against LANDED of make_unit_args_w2.py holds only for the names of the After cell's first half that are
  neither in the cuts row nor a key of this wave; such a name also passes when it is below the base (a closed
  level of the stack: its branch widen/<name> holds a commit of its own above refs/widen/<name>/onto and
  that commit is the base or an ancestor of it; or the base holds its outcome file), and when it is cut and
  still in flight (a branch widen/<name> exists, sealed or not): then it is a plan to the unit, the notes
  say so, and the tool does not stop. --not-landed-ok passes both checks (a dry run).
- The base is refs/widen/<key>/onto, the commit `unit.sh new` was given: the built tree or the join the
  row names, not the trunk. The sentence that says so is the section's, by kind of base. The kind, the
  units and the batches are read from the row; --base-kind, --base-units and --batches say what was in fact
  cut (a join that left out a unit the row names "where its builder is done by then"; a batch not on it
  yet), and --base-text adds the orchestrating session's own sentence on the base.
- The plan is rewrite/plans/widen/wave-5/<key>.md, but for hub-gates rewrite/plans/widen/wave-4/hub-gates.md.
  While the base does not hold the plan (the plans of waves 5 to 7 are in no tree a unit is cut from until
  they land), the notes send the builder to the main checkout for it, by its absolute path.
- The pytest line: pytest_set(key), the held files the section names for the key, and the files that walk
  what the unit registers (found on the base); a target that names no file of the base and is not the
  unit's own is left out and named on standard error. review_checks_pytest and confirm_checks_pytest are the
  unit's own test files. --more adds targets (the cross tests, on a tree where they can run).
- The notes also carry, word for word, the row's cells "Coded against a plan", "Tests that skip until" and
  "Owed at the meeting"; the unit's table of breaks and the tables of the units below it in whose files it
  has a hunk; the node test files the section names; and what the section says of a job and of hub-gates.

The numbered items of "For the orchestrating session at a cut" that name the unit, and what the tool could
and could not verify of the base, are printed to standard error.
"""
import fnmatch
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
W5 = R / 'rewrite/plans/widen/wave-5'
W4 = R / 'rewrite/plans/widen/wave-4'
NOTES = 'rewrite/plans/widen/wave-5/LAUNCH-NOTES.md'
ORDER5 = 'rewrite/plans/widen/wave-5/ORDER.md'
PATHS5 = 'rewrite/plans/widen/wave-5/paths.txt'
UNITS = '4. The units'
CUTS = '8. The order of the cuts'
LANDED = w2.LANDED.replace('seam 2 of this wave', 'seam 2 of wave 2')
SET_FORM = re.compile(r'[A-Za-z0-9_./*:\[\]=, -]+')
QUEUE = f'python3 -B {R}/rewrite/tools/test_slot.py --'
RUN_BREAKS = f'python3 -B {R}/rewrite/tools/run_breaks.py'

# RESOLUTIONS.md section 4, "Each unit's own tests": the held files a plan names and does not edit.
ADDED = {
    'origin-proof': ['tests/unit/test_e2e_story_driver.py', 'tests/unit/test_e2e_story_legs.py',
                     'tests/unit/test_e2e_probe.py', 'tests/unit/test_e2e_smoke_*.py'],
    'hub-gates': ['tests/cross/test_*__hub_gates.py', 'tests/unit/test_gate_red.py', 'tests/unit/test_gate_green.py',
                  'tests/unit/test_baseline_green.py', 'tests/unit/test_baseline_record.py',
                  'tests/unit/test_baseline_compare.py', 'tests/unit/test_env.py', 'tests/unit/test_cmd_env.py'],
    'hub-run': ['tests/unit/test_gate_wave_*.py'],
    'hub-deliver': ['tests/unit/test_hub_run_*.py', 'tests/unit/test_flags_lifecycle_*.py',
                    'tests/unit/test_state_decisions.py', 'tests/unit/test_delivery_*.py', 'tests/unit/test_worktrees.py'],
    'team-records': ['tests/unit/test_state_decisions.py', 'tests/unit/test_records_locks_pred.py',
                     'tests/unit/test_route.py', 'tests/unit/test_survey_plan_routes.py',
                     'tests/unit/test_survey_plan_frame.py', 'tests/unit/test_survey_plan_close.py',
                     'tests/hooks/test_rules_order_decisions.py'],
    'team-handoff': ['tests/unit/test_state_runs.py', 'tests/unit/test_verdicts.py', 'tests/unit/test_team_records_*.py',
                     'tests/unit/test_team_claims_*.py'],
    'team-mint': ['tests/unit/test_cycles_settlement.py', 'tests/unit/test_team_handoff_mint.py'],
    'flags-lifecycle': ['tests/unit/test_delivery_pr_cmd.py', 'tests/unit/test_delivery_pr_flow.py',
                        'tests/unit/test_delivery_pr_host.py', 'tests/unit/test_delivery_governed_newfix.py'],
    'flags-approve': ['tests/unit/test_flags_lifecycle_*.py', 'tests/unit/test_state_decisions.py',
                      'tests/unit/test_cycles_settlement.py', 'tests/unit/test_delivery_governed_need.py',
                      'tests/hooks/test_rules_order_decisions.py', 'tests/unit/test_no_abbrev_cli.py'],
}
# The same table's node files: run with `node --test`, beside the pytest line.
NODE = {
    'wf-release': ['tests/workflows/release.test.mjs', 'tests/workflows/universal.test.mjs'],
    'release-tools': ['tests/workflows/ingest.test.mjs', 'tests/workflows/universal.test.mjs'],
    'hub-run': ['tests/workflows/multi.test.mjs', 'tests/workflows/universal.test.mjs'],
}
# Landed test files found by a name on the unit's tree (grep -l under next/tests/unit).
GREPPED = {
    'hub-run': ['fixstories'],
    'team-mint': ['spike_open', 'register_ideas', 'request_new', 'catalogue.stamp'],
}
# "The files that walk what a unit registers."
REGISTERS_COMMAND = {'hub-run': 'gate contracts, gate integration, repos split, repos scan', 'team-handoff': 'claim release'}
VALUE_KEY = {'flags-approve': ['tests/unit/test_no_abbrev_cli.py']}
STATUS_SECTION = {'team-records': ['tests/unit/test_status_report.py', 'tests/unit/test_status_cmd.py',
                                   'tests/unit/test_doctor_table.py', 'tests/unit/test_team_sync_report.py']}
TABLE_ROW = {'wf-release', 'hub-run', 'team-handoff', 'flags-lifecycle'}
TABLE_ROW_FILES = ['tests/unit/test_survey_plan_*.py', 'tests/unit/test_survey_build_*.py']
# "A unit with a hunk in a file of a unit below it also runs that unit's table."
ALSO_BREAKS = {
    'team-handoff': ['team_records', 'team_claims', 'team_sync'],
    'team-mint': ['team_handoff'],
    'flags-approve': ['flags_lifecycle', 'team_records'],
    'hub-deliver': ['hub_run', 'flags_lifecycle'],
}
JOB = {'hub-run', 'hub-deliver', 'wf-release'}


def git(*args: str, check: bool = True) -> str:
    return subprocess.run(['git', '-C', str(R), *args], capture_output=True, text=True, check=check).stdout.strip()


def git_ok(*args: str) -> bool:
    return subprocess.run(['git', '-C', str(R), *args], capture_output=True, text=True).returncode == 0


def shared_text() -> str:
    """Wave 3's shared text, with this wave's path rules named."""
    body = w3.shared_text()
    if body.count('rewrite/plans/widen/wave-3/paths.txt') != 1:
        raise SystemExit('the shared text names the path file of wave 3 otherwise than once')
    return body.replace('rewrite/plans/widen/wave-3/paths.txt', PATHS5)


def cuts_rows() -> dict:
    """The rows of wave-5/ORDER.md section 8: key -> when, tree, plans, skip, owed (the cells as written)."""
    rows = {}
    for line in w3.section((W5 / 'ORDER.md').read_text(), CUTS).split('\n'):
        cells = [c.strip() for c in line.split(' | ')]
        m = re.match(r'\| `([a-z0-9-]+)`$', cells[0]) if cells else None
        if m and len(cells) == 6:
            rows[m.group(1)] = {'when': cells[1], 'tree': cells[2], 'plans': cells[3], 'skip': cells[4],
                                'owed': cells[5].rstrip(' |').rstrip()}
        elif m:
            raise SystemExit(f'{ORDER5} section 8: the row of {m.group(1)} has {len(cells)} cells, not six')
    return rows


def names(cell: str) -> list:
    out = []
    for n in re.findall(r'`([a-z0-9-]+)`', cell):
        if n not in out:
            out.append(n)
    return out


def listed(items: list) -> str:
    items = list(items)
    if len(items) <= 1:
        return ''.join(items)
    return ', '.join(items[:-1]) + ' and ' + items[-1]


def tree_files(base: str) -> list:
    return git('ls-tree', '-r', '--name-only', base).split('\n')


def record_of(name: str) -> tuple:
    """The outcome files a unit or a round writes in its own tree: in a base that holds one, its work stands."""
    return (f'rewrite/findings/outcomes/widen-{name}.json', f'rewrite/findings/outcomes/{name}.json')


def main() -> int:
    argv = sys.argv[1:]
    if not argv:
        raise SystemExit(__doc__)
    key = argv.pop(0)
    checks, base, not_landed_ok = '', '', False
    kind, base_units, batches, base_text, more = '', None, None, '', ''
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
        elif flag == '--base-text':
            base_text = ' '.join(argv.pop(0).split())
        elif flag == '--more':
            more = argv.pop(0)
        else:
            raise SystemExit(f'unknown option {flag}')
    others = argv
    rows = w3.table_rows(W5 / 'ORDER.md', UNITS)
    cuts = cuts_rows()
    earlier = {**w3.table_rows(w2.W2 / 'ORDER.md', '2. The units'),
               **w3.table_rows(w3.W3 / 'ORDER.md', '2. The units'),
               **w3.table_rows(W4 / 'ORDER.md', UNITS)}
    if key not in rows:
        raise SystemExit(f'{key} is no unit of {ORDER5} section 4')
    if key not in cuts:
        raise SystemExit(f'{key} has no row in {ORDER5} section 8')
    plan = f'rewrite/plans/widen/wave-4/{key}.md' if key == 'hub-gates' else f'rewrite/plans/widen/wave-5/{key}.md'
    if not (R / plan).is_file():
        raise SystemExit(f'no plan {plan}')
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

    # The cuts row: who must be built, what the base is made of, who is a plan.
    waits = [n for n in names(cut['when']) if n in both]
    tree_units, _, tree_batches = cut['tree'].partition('with the batch')
    # A unit the row names in brackets ("and of `flags-approve`, last, where its builder is done by then") is in
    # the base only when its builder is done.
    optional = [n for part in re.findall(r'\(([^)]*)\)', tree_units) for n in names(part)]
    row_units = [n for n in names(tree_units) if n in both
                 and (n not in optional or git_ok('rev-parse', '-q', '--verify', f'refs/widen/{n}/built'))]
    row_batches = names(tree_batches)
    if base_units is None:
        base_units = row_units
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

    def below(name: str) -> bool:
        """Landed; one of the built trees the base is made of; a closed level under the base (its branch has a
        commit of its own above the commit it was cut from, and that commit is the base or an ancestor of
        it: a unit cut and not yet sealed has none, its branch's head is only the commit it was cut from, and
        it is a plan to the builder); or a unit whose own outcome file the base holds (its built tree, joined
        in below one of those). The same rule as make_unit_args_w7.py."""
        if name not in held:
            head = git('rev-parse', '-q', '--verify', f'refs/heads/widen/{name}', check=False)
            onto = git('rev-parse', '-q', '--verify', f'refs/widen/{name}/onto', check=False)
            held[name] = bool(
                w3.landed(name) or name in base_units
                or (head and head != onto and git_ok('merge-base', '--is-ancestor', head, base))
                or any(f in files for f in record_of(name)))
        return held[name]

    told = []  # what the tool verified of the base, for standard error
    row_plans = [n for n in names(cut['plans']) if n in both]
    plans = [n for n in row_plans if not below(n)]
    if plans != row_plans:
        told.append('a plan by the cuts row, but in the base: ' + ', '.join(n for n in row_plans if n not in plans))
    not_built = [n for n in waits if not git_ok('rev-parse', '-q', '--verify', f'refs/widen/{n}/built')]
    if not_built and not not_landed_ok:
        raise SystemExit(f"{key} is cut when the builders of {listed(waits)} are done; no mark built yet: "
                         f"{', '.join(not_built)} (--not-landed-ok for a dry run)")
    if not_built:
        told.append(f"NOT BUILT YET (no refs/widen/<unit>/built): {', '.join(not_built)}")
    earlier_half, _, inside_half = row['after'].partition(';')
    after_all = w3.after_units(row['after'], earlier)
    in_row = set(waits) | set(row_units) | set(row_plans)
    must_stand = [n for n in w3.after_units(earlier_half, earlier) if n not in in_row and n not in rows]
    # A name that is not below the base but is being built or fixed in a worktree of its own is a plan to the
    # unit, and the tool does not stop on it (the notes say so); it stops on a name that is nowhere.
    missing = [n for n in must_stand if not below(n) and not git_ok('rev-parse', '-q', '--verify', f'refs/heads/widen/{n}')]
    if missing and not not_landed_ok:
        raise SystemExit(f"{key}: of its After cell \"{row['after']}\", neither landed, nor below the base {base[:8]}, "
                         f"nor cut as a unit, and no plan by its row of section 8: {', '.join(missing)} "
                         "(--not-landed-ok for a dry run)")
    more_plans = [n for n in after_all if n not in plans and not below(n) and n not in base_units]
    for n in base_units:
        mark = git('rev-parse', '-q', '--verify', f'refs/widen/{n}/built', check=False)
        if not mark:
            continue
        told.append(f"the base {'is' if mark == base else 'is not'} the mark built of {n} ({mark[:8]})"
                    + ('' if mark == base else f", which {'is' if git_ok('merge-base', '--is-ancestor', mark, base) else 'is not'} below it"))
    if kind == 'top':
        tops = [b for b in git('for-each-ref', '--format=%(refname:short)', 'refs/heads/widen').split('\n')
                if b and git('rev-parse', b) == base]
        told.append(f"the base {base[:8]} is the head of {listed(tops)}" if tops
                    else f"the base {base[:8]} is the head of no branch widen/<key> (the trunk, or a commit named by hand)")

    # The sentence on the base, by its kind (the section's words).
    plans_are = (f"{listed(plans)} {'is a plan' if len(plans) == 1 else 'are plans'} to you, as your row of "
                 f"{ORDER5} section 8 says") if plans else ''
    on_it = (f" (with the close-out batch{'es' if len(batches) > 1 else ''} {listed(batches)} on it)" if batches else '')
    if kind == 'top':
        where = (f"Your worktree is cut from the commit {base[:8]}, the top of the stack of closed units above the trunk: "
                 f"it holds what has landed of the widening ({LANDED}) and every closed level of the stack. No unit of "
                 f"your row of {ORDER5} section 4 that is not closed is in it"
                 + (f": {plans_are}; a test of yours that needs one of them skips, naming it, and your unit is synced "
                    "onto each when it closes." if plans else '.'))
    elif kind == 'built':
        where = (f"Your worktree is cut from the commit {base[:8]}, the built tree of {base_units[0]}{on_it}: its "
                 "builder is done and its review is not, and below it stand the units it was cut from and the stack. "
                 "Read that unit's code as your tree holds it; a name its review changes reaches you when your unit "
                 "is synced onto it at its close." + (f" {plans_are}." if plans else ''))
    else:
        where = (f"Your worktree is cut from the commit {base[:8]}, a join of the built trees of {listed(base_units)}"
                 f"{on_it}: each of those units' builders is done and its review is not. Read their code as your tree "
                 "holds it; a name a review changes reaches you when your unit is synced onto that unit at its close."
                 + (f" {plans_are}." if plans else ''))
    if more_plans:
        where += (f" Also not in your base, though your row of section 8 does not name {'it' if len(more_plans) == 1 else 'them'}: "
                  f"{listed(more_plans)}, of your After cell: {'it is a plan' if len(more_plans) == 1 else 'they are plans'} "
                  "to you likewise.")
        told.append(f"of the After cell, not below the base and not named in the cuts row (told as plans): {', '.join(more_plans)}")
    if base_text:
        where += ' ' + base_text.rstrip('.') + '.'

    # The plan's place.
    if git_ok('cat-file', '-e', f'{base}:{plan}'):
        plan_where = ''
    else:
        folder = str(R / plan).rsplit('/', 1)[0]
        plan_where = (
            f" YOUR PLAN IS NOT IN YOUR WORKTREE: the plans of this wave were closed after your base was made. Read it "
            f"in the main checkout, {R / plan}, and with it, in {W5}: ORDER.md, paths.txt, LAUNCH-NOTES.md and the "
            "RESOLUTIONS and REVIEW files your plan cites"
            + (f" (your plan itself is in {folder}, written for wave 4)" if key == 'hub-gates' else '')
            + f". Wherever this task names {plan}, {ORDER5} or {PATHS5}, or a file of that folder, it means the file "
            "in the main checkout; those files and your launch file are all you read there, and you write nothing "
            "there. Every other path of this task is a path of your worktree.")
        told.append(f'the base does not hold {plan}: the notes send the builder to the main checkout for it')
    if key == 'hub-gates':
        plan_where += (f" Your plan was written for wave 4 and cites rewrite/plans/widen/wave-4/ORDER.md: the six first "
                       f"bullets above hold over it, your lines are those of {PATHS5} (not of the path file beside your "
                       f"plan, which no longer holds them), and your wave's order is {ORDER5}.")

    # The pytest line and the two smaller sets.
    def stands(target: str) -> bool:
        return any(fnmatch.fnmatchcase(f, 'next/' + target) for f in files)

    own = []
    for path in sorted((R / 'rewrite/plans/widen').glob('wave-*/paths.txt')):
        for line in path.read_text().split('\n'):
            cells = line.split('#', 1)[0].split()
            if len(cells) == 3 and cells[0] == key and cells[1] == 'own' and cells[2].startswith('next/tests/'):
                rel = cells[2][len('next/'):]
                if rel.rsplit('/', 1)[-1].startswith('test_') and rel.endswith('.py') and rel not in own:
                    own.append(rel)
    generated = w2.pytest_set(key).split()
    walkers = []
    if key in REGISTERS_COMMAND:
        out = git('grep', '-l', '-F', 'dispatch.commands()', base, '--', 'next/tests', check=False)
        walkers += sorted(line.split(':', 1)[1][len('next/'):] for line in out.split('\n')
                          if line and line.rsplit('/', 1)[-1].startswith('test_') and line.endswith('.py'))
    walkers += VALUE_KEY.get(key, []) + STATUS_SECTION.get(key, [])
    if key in TABLE_ROW:
        walkers += TABLE_ROW_FILES
    grepped = []
    for name in GREPPED.get(key, []):
        out = git('grep', '-l', '-F', name, base, '--', 'next/tests/unit', check=False)
        grepped += sorted(line.split(':', 1)[1][len('next/'):] for line in out.split('\n')
                          if line and line.rsplit('/', 1)[-1].startswith('test_') and line.endswith('.py'))
    spine = [s for s in w2.SPINE]
    wanted = [t for t in generated if t not in spine] + ADDED.get(key, []) + grepped + walkers + more.split() + spine
    targets, dropped = [], []
    for t in wanted:
        if t in targets:
            continue
        if t in own or t.startswith('-') or stands(t) or (not t.endswith('.py') and '*' not in t and stands(t.rstrip('/') + '/*')):
            targets.append(t)
        else:
            dropped.append(t)
    folders = [t for t in targets if not t.endswith('.py') and '*' not in t and not t.startswith('-')]
    inside = [t for t in targets if any(t.startswith(f.rstrip('/') + '/') for f in folders)]
    targets = [t for t in targets if t not in inside]  # pytest collects only the file when its folder is named too
    checks_pytest = ' '.join(targets)
    review = [t for t in own if not t.startswith('tests/cross/')]
    if key == 'hub-gates':
        review.append('tests/cross/test_*__hub_gates.py')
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
    lines5 = [l.split('#', 1)[0].split() for l in (W5 / 'paths.txt').read_text().split('\n')]
    if not any(len(c) == 3 and c[0] == key and c[1] == 'own' and fnmatch.fnmatchcase(table, c[2]) for c in lines5):
        told.append(f'NO LINE of {PATHS5} gives {key} its table of breaks {table}: add `{key}  own  {table}` before the cut')
    also = ALSO_BREAKS.get(key, [])

    text = (W5 / 'LAUNCH-NOTES.md').read_text()
    every, lines = w3.notes_for(key, text)
    head = (f"For every unit of this wave, each line word for word from {NOTES}: "
            + ' '.join(f"[E{n + 1}] {bullet}" for n, bullet in enumerate(every)) + ' ' + where + plan_where + ' ')
    row_text = (
        f" YOUR ROW OF {ORDER5} SECTION 8, word for word. Cut when these builders are done: {cut['when']}. From which "
        f"tree: {cut['tree']}. Coded against a plan: {cut['plans']}. Tests that skip until: {cut['skip']}. What is "
        f"owed when you meet the units you were cut without: {cut['owed']}.")
    tests_text = (
        " YOUR TESTS. The pytest line of your checks is the set your unit is measured on (your own test files, the "
        "held files your plan names and does not edit, the files that walk what your unit registers, the spine and "
        f"the lint suite), run once, through the queue for test lines ({QUEUE} <the line>, from your worktree's "
        "next/); the reviewer and the confirmers run your unit's own test files, with every break and their own "
        "probes. A target that names no file yet is left out until the file exists. A cross test of a unit you were "
        "cut without is not in your set: it skips, naming the unit and the promise, and first runs at the meeting."
        + (f" Beside the pytest line you run: node --test {' '.join(NODE[key])} (from next/)." if key in NODE else '')
        + (f" Your unit registers a command ({REGISTERS_COMMAND[key]}): the files of your tree that walk the "
           "registered commands are in your line, and you give each the entry it asks for." if key in REGISTERS_COMMAND else '')
        + (" Your unit adds a value key to a raw command: tests/unit/test_no_abbrev_cli.py is in your line." if key in VALUE_KEY else '')
        + (" Your unit adds a status section: the files that walk the status sections are in your line." if key in STATUS_SECTION else '')
        + (" Your unit adds a row to the survey, checkpoint or packet tables: tests/unit/test_story_ready.py and the "
           "survey tests of your tree are in your line." if key in TABLE_ROW else ''))
    breaks_text = (
        f" YOUR BREAKS ARE DATA: {table}, entries {{id, file, old, new, tests, runner, why}}, one for every row of your "
        "plan's ordinary use and for each break your plan names (a node test is named with \"runner\": \"node\"); "
        f"{RUN_BREAKS} {key} <the table's path in your worktree> runs them, and your build is done when it exits 0 "
        "over the whole table (with the queue, the only tools you run from the main checkout)."
        + (" Your plan names no table: its entries are the last column of your plan's section 7." if key == 'hub-gates' else '')
        + (f" You have a hunk in files of units below you, so you also run their tables as your tree holds them, "
           f"after your hunks, and every break of them still holds: "
           + listed([f'next/tests/unit/{a}_breaks.json' for a in also]) + '.' if also else ''))
    job_text = (" Your unit ships or relays a job: a job is awaited with --wait 120 in tests and --wait 540 in a script, "
                "as your plan says." if key in JOB else '')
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
        'notes': head + shared_text() + row_text + tests_text + breaks_text + job_text + special,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'widen-{key}.json').write_text(json.dumps(args, indent=1))
    print(json.dumps(args))
    print(f"{key}: base {base[:8]} ({kind}{': ' + ', '.join(base_units) if base_units else ''}"
          f"{'; batches ' + ', '.join(batches) if batches else ''}); plans: {', '.join(plans) or 'none'}; "
          f"notes {len(args['notes'])} characters; pytest line {len(targets)} targets; own tests {len(review)}"
          + ('; a dry run' if dry else ''), file=sys.stderr)
    for line in told:
        print(f'  {line}', file=sys.stderr)
    for item in w3.cut_items(key, text):
        print(f'at this cut, check: {item}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
