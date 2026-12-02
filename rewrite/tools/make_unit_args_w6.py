"""Builds the launch arguments of one wave 6 unit for rewrite/workflows/widen-build-unit.js.

Usage: python3 make_unit_args_w6.py <key> --checks "<the base's check results>" [--base <commit>]
           [--base-kind top|built|join] [--base-units "<unit> ..."] [--batches "<batch or round> ...|none"]
           [--base-text "<a sentence on the base>"] [--more "<pytest targets>"] [--not-landed-ok]
           [<in-flight key> ...]

The unit's worktree must exist (rewrite/tools/unit.sh new <key> <the commit of its tree>), unless --base is
given (a dry run). Prints the JSON and saves it as rewrite/plans/widen/launch/widen-<key>.json (or under
$UNIT_ARGS_DIR).

The tool of rewrite/plans/widen/wave-6/RESOLUTIONS.md section 4, on the model of make_unit_args_w7.py: the
helpers and the reader of the cuts table are those of make_unit_args_w5.py, used by import. The keys are
eleven: lint-first, lint-close, docs-contrib, team-delivery-a, team-delivery, hand-commits-1, hand-commits,
flags-duties-a, flags-duties-b, flags-duties, proof-drivers (the last cut of a split unit keeps the unit's
name and its plan's file name).

- The plan is rewrite/plans/widen/wave-6/<key>.md. While the base does not hold it, the notes send the builder
  to the main checkout for it.
- A unit is cut when every unit of the second cell of its row of the cuts table (wave-6/ORDER.md, "THE ORDER OF
  THE CUTS") has its mark `built`; for hand-commits-1 the cell's survey-build must be closed and below the
  base. The units of the After cell that are in neither that cell nor below the base are plans, and the tool
  never stops on them.
- The base is refs/widen/<key>/onto, the commit `unit.sh new` was given: the stack's top, one unit's built
  tree or a join, as the third cell says. A close-out batch or a round the cell names after "with the batch"
  must be on it (its branch below the base, or its outcome file in the base's tree, which is how a batch
  brought into a join shows): the tool stops when one is not, unless --batches says what was in fact brought
  in or --not-landed-ok is given. lint-close is refused while rewrite/plans/widen/launch/ci-legs.json is absent.
- The sentence on the base is the section's, by kind of base; --base-text adds the orchestrating session's own
  sentence (the earlier cut's names as built, for a later cut of a unit; the answer on Landing.commit, for
  team-delivery and hand-commits; the new check names of ci.yml, for lint-close).
- The pytest line: pytest_set(key) and what the section's table adds (for lint-first and lint-close THE WIDER
  SET in place of the spine's four files), with the files that walk what the unit registers.
  review_checks_pytest and confirm_checks_pytest are the key's own test files. The node suites the section
  names are found on the base and told in the notes.
- The table of breaks is the section's (its name is not the key with underscores for six keys), with the
  tables of the units below it that the section names, where the base holds them.

The numbered items of "For the orchestrating session at a cut" that name the unit, and what the tool could
and could not verify of the base, are printed to standard error.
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
W6 = WIDEN / 'wave-6'
NOTES = 'rewrite/plans/widen/wave-6/LAUNCH-NOTES.md'
ORDER6 = 'rewrite/plans/widen/wave-6/ORDER.md'
PATHS6 = 'rewrite/plans/widen/wave-6/paths.txt'
UNITS = w5.UNITS
CUTS = 'THE ORDER OF THE CUTS'
LANDED = w5.LANDED
SET_FORM = w5.SET_FORM
QUEUE = w5.QUEUE
RUN_BREAKS = w5.RUN_BREAKS
git, git_ok, names, listed, tree_files, record_of = w5.git, w5.git_ok, w5.names, w5.listed, w5.tree_files, w5.record_of

KEYS = ('lint-first', 'lint-close', 'docs-contrib', 'team-delivery-a', 'team-delivery', 'hand-commits-1',
        'hand-commits', 'flags-duties-a', 'flags-duties-b', 'flags-duties', 'proof-drivers')
ROUNDS = ('ci-legs',)  # a round a row names in backticks beside the batches
CI_LEGS = 'rewrite/plans/widen/launch/ci-legs.json'
# RESOLUTIONS.md section 4, "Each unit's own tests": what is added to pytest_set(key).
WIDER = ['tests/hooks', 'tests/unit/test_story_ready.py', 'tests/unit/test_e2e_fixture.py',
         'tests/unit/test_session_rules_rules_cmd.py', 'tests/unit/test_observe_event_types.py',
         'tests/unit/test_catalogue_new.py', 'tests/unit/test_state_decisions.py',
         'tests/unit/test_state_gate_evidence.py', 'tests/unit/test_checkpoint_mapping.py', 'tests/lint']
SURVEY_ROWS = ['tests/unit/test_survey_plan_*.py', 'tests/unit/test_survey_build_*.py']
STATUS = ['tests/unit/test_status_report.py', 'tests/unit/test_status_cmd.py', 'tests/unit/test_doctor_table.py',
          'tests/unit/test_team_sync_report.py']
SCHEMA = ['tests/unit/test_schema_fixtures*.py']
ADDED = {
    'lint-first': [],
    'lint-close': ['tests/unit/test_release_tools_x3.py', 'tests/hooks/test_step_results.py'],
    'docs-contrib': [],
    'team-delivery-a': ['tests/unit/test_delivery_pr_*.py', 'tests/unit/test_delivery_governed_*.py',
                        'tests/unit/test_hub_deliver_*.py'] + SCHEMA,
    'team-delivery': ['tests/unit/test_team_delivery_branch.py', 'tests/unit/test_gate_wave_*.py',
                      'tests/unit/test_survey_plan_frame.py', 'tests/unit/test_worktrees.py',
                      'tests/unit/test_survey_upkeep_*.py', 'tests/unit/test_team_claims_*.py',
                      'tests/unit/test_team_handoff_*.py', 'tests/unit/test_release_*.py'] + SURVEY_ROWS + SCHEMA,
    'hand-commits-1': ['tests/unit/test_status_report.py', 'tests/unit/test_status_cmd.py',
                       'tests/unit/test_doctor_table.py'] + SURVEY_ROWS + STATUS + SCHEMA,
    'hand-commits': ['tests/unit/test_hand_commits_list.py', 'tests/unit/test_hand_commits_rows.py',
                     'tests/unit/test_verdicts.py', 'tests/unit/test_verdicts_rest_perim.py',
                     'tests/unit/test_team_handoff_*.py', 'tests/unit/test_gate_green.py',
                     'tests/unit/test_gate_wave_*.py', 'tests/unit/test_gate_release_cli.py',
                     'tests/unit/test_story_unit.py', 'tests/unit/test_status_report.py', 'tests/conformance',
                     'tests/unit/test_release_*.py'],
    'flags-duties-a': ['tests/hooks/test_skills_authoring_calls.py'],
    'flags-duties-b': [],
    'flags-duties': ['tests/unit/test_e2e_*.py', 'tests/unit/test_origin_proof_*.py'],
    'proof-drivers': ['tests/unit/test_e2e_probe.py', 'tests/unit/test_e2e_story_driver.py',
                      'tests/unit/test_origin_proof_driver.py'],
}
WIDE = ('lint-first', 'lint-close')  # THE WIDER SET in place of the spine's four files
STATIC = ('lint-first', 'lint-close', 'docs-contrib', 'flags-duties-a')  # tools/check.py static beside the line
# The node suites: named files and globs under tests/workflows, and the scripts whose suites are found on the base.
NODE = {
    'team-delivery-a': (['team_delivery.test.mjs', 'story*.test.mjs', 'universal.test.mjs'], ['story.js']),
    'team-delivery': (['flag.test.mjs', 'universal.test.mjs'], ['story.js', 'wave.js', 'verify.js']),
    'hand-commits-1': (['universal.test.mjs'], []),
    'hand-commits': (['hand_commits.test.mjs', 'team_delivery.test.mjs', 'story.test.mjs', 'wave.test.mjs',
                      'verify.test.mjs'], []),
    'flags-duties-b': (['flag.test.mjs', 'story*.test.mjs', 'plan*.test.mjs', 'spec*.test.mjs',
                        'feature*.test.mjs', 'maintain*.test.mjs'], []),
}
# "Each unit's table of breaks": the table, and the tables of units below it that it also runs.
BREAKS = {
    'lint-first': ('next/tests/lint/lint_close_breaks.json', []),
    'lint-close': ('next/tests/lint/lint_close_breaks.json', ['next/tests/unit/co_preview_lint_breaks.json']),
    'docs-contrib': ('next/tests/lint/docs_contrib_breaks.json', []),
    'team-delivery-a': ('next/tests/unit/team_delivery_breaks.json',
                        ['next/tests/unit/delivery_pr_breaks.json', 'next/tests/unit/hub_deliver_breaks.json']),
    'team-delivery': ('next/tests/unit/team_delivery_breaks.json',
                      ['next/tests/unit/delivery_pr_breaks.json', 'next/tests/unit/hub_deliver_breaks.json',
                       'next/tests/unit/wf_wave_breaks.json', 'next/tests/unit/wf_verify_breaks.json',
                       'next/tests/unit/team_handoff_breaks.json']),
    'hand-commits-1': ('next/tests/unit/hand_commits_breaks.json', []),
    'hand-commits': ('next/tests/unit/hand_commits_breaks.json',
                     ['next/tests/unit/team_delivery_breaks.json', 'next/tests/unit/team_handoff_breaks.json']),
    'flags-duties-a': ('next/tests/unit/flags_duties_breaks.json', []),
    'flags-duties-b': ('next/tests/unit/flags_duties_breaks.json', []),
    'flags-duties': ('next/tests/unit/flags_duties_breaks.json', []),
    'proof-drivers': ('next/tests/unit/proof_drivers_breaks.json', []),
}
# What the orchestrating session writes before a cut (told on standard error).
BEFORE_CUT = {
    'team-delivery': "the earlier cut's names as built (BR, TM), as a line of its bullet; the answer on Landing.commit "
                     "(RESOLUTIONS.md section 3, item 8)",
    'hand-commits': "the earlier cut's names as built (HC), as a line of its bullet; the answer on Landing.commit "
                    "(RESOLUTIONS.md section 3, item 8)",
    'flags-duties-b': "the earlier cut's names as built, as a line of its bullet",
    'flags-duties': "the earlier cut's names as built, as a line of its bullet",
    'lint-close': "the new check names of ci.yml as the round ci-legs left them",
}


def shared_text() -> str:
    """Wave 3's shared text, with this wave's path rules named."""
    body = w3.shared_text()
    if body.count('rewrite/plans/widen/wave-3/paths.txt') != 1:
        raise SystemExit('the shared text names the path file of wave 3 otherwise than once')
    return body.replace('rewrite/plans/widen/wave-3/paths.txt', PATHS6)


def cuts_rows() -> dict:
    """The rows of wave-6/ORDER.md, THE ORDER OF THE CUTS, read by the reader of make_unit_args_w5.py (its
    corrections reach this tool): key -> when, tree, plans, skip, owed."""
    saved = (w5.W5, w5.ORDER5, w5.CUTS)
    w5.W5, w5.ORDER5, w5.CUTS = W6, ORDER6, CUTS
    try:
        rows = w5.cuts_rows()
    finally:
        w5.W5, w5.ORDER5, w5.CUTS = saved
    if sorted(rows) != sorted(KEYS):
        raise SystemExit(f'{ORDER6}, {CUTS}, holds the rows {sorted(rows)}, not the eleven keys')
    return rows


def all_rows() -> tuple:
    """(the rows of this wave, the rows of every earlier wave's units table)."""
    rows = w3.table_rows(W6 / 'ORDER.md', UNITS)
    earlier = {**w3.table_rows(w2.W2 / 'ORDER.md', '2. The units'),
               **w3.table_rows(w3.W3 / 'ORDER.md', '2. The units'),
               **w3.table_rows(WIDEN / 'wave-4/ORDER.md', UNITS),
               **w3.table_rows(WIDEN / 'wave-5/ORDER.md', UNITS)}
    return rows, earlier


def is_batch(name: str) -> bool:
    return name.startswith('co-') or name in ROUNDS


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
    if key not in KEYS:
        raise SystemExit(f'{key} is no key of wave 6 ({", ".join(KEYS)})')
    rows, earlier = all_rows()
    cuts = cuts_rows()
    if key not in rows:
        raise SystemExit(f'{key} is no unit of {ORDER6} section 4')
    plan = f'rewrite/plans/widen/wave-6/{key}.md'
    if not (R / plan).is_file():
        raise SystemExit(f'no plan {plan}')
    if key == 'lint-close' and not (R / CI_LEGS).is_file() and not not_landed_ok:
        raise SystemExit(f'lint-close is refused while {CI_LEGS} is absent (the round ci-legs is not cut; '
                         '--not-landed-ok for a dry run)')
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
    closed_first = [n for n in waits if key == 'hand-commits-1' and n == 'survey-build']  # closed, on the stack
    tree_units, _, tree_batches = cut['tree'].partition('with the batch')
    row_units = [n for n in names(tree_units) if n in both]
    row_batches = [n for n in names(tree_batches) if is_batch(n)]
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
        commit of its own above the commit it was cut from, and that commit is the base or an ancestor of it);
        or a unit, a batch or a round whose own outcome file the base holds (brought into a join). The rule of
        make_unit_args_w5.py and _w7.py."""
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
    not_built = [n for n in waits if n not in closed_first
                 and not git_ok('rev-parse', '-q', '--verify', f'refs/widen/{n}/built')]
    not_closed = [n for n in closed_first if not below(n)]
    if (not_built or not_closed) and not not_landed_ok:
        raise SystemExit(
            f"{key} is cut when the builders of {listed(waits)} are done"
            + (f"; no mark built yet: {', '.join(not_built)}" if not_built else '')
            + (f"; not closed and below the base, as its row asks: {', '.join(not_closed)}" if not_closed else '')
            + ' (--not-landed-ok for a dry run)')
    if not_built:
        told.append(f"NOT BUILT YET (no refs/widen/<unit>/built): {', '.join(not_built)}")
    if not_closed:
        told.append(f"NOT CLOSED AND BELOW THE BASE, as the row asks: {', '.join(not_closed)}")
    off = [b for b in batches if not below(b)]
    for b in batches:
        there = git_ok('rev-parse', '-q', '--verify', f'refs/heads/widen/{b}')
        told.append(f"the {'round' if b in ROUNDS else 'close-out batch'} {b}: "
                    + ('its branch exists' if there else 'NO BRANCH widen/' + b)
                    + ('; it is on the base' if b not in off else '; IT IS NOT ON THE BASE'))
    if off and not not_landed_ok:
        raise SystemExit(f"{key}: its row names {listed(off)} as on its base, and the base {base[:8]} holds "
                         f"{'it' if len(off) == 1 else 'them'} not (neither the branch below it nor the outcome "
                         "file in its tree): bring it in, or say with --batches what was in fact brought in "
                         "(--not-landed-ok for a dry run)")
    if batches != row_batches:
        told.append(f"the row names on the base: {', '.join(row_batches) or 'none'}; given as in fact on it: "
                    f"{', '.join(batches) or 'none'}")
    if 'commit.made' in cut['tree']:
        told.append("the row also names the round that emits `commit.made` as on the base: say with --base-text "
                    "that it is, with its key")
    after_all = [n for n in w3.after_units(row['after'], earlier) if n in both]
    more_plans = [n for n in after_all if n not in plans and not below(n) and n not in base_units and n != key]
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
                    else f"the base {base[:8]} is the head of no branch widen/<key> (the trunk, the top with a batch "
                         "brought in, or a commit named by hand)")
    if key in BEFORE_CUT:
        told.append(f"BEFORE THIS CUT the orchestrating session writes: {BEFORE_CUT[key]} (--base-text)")

    # The sentence on the base, by its kind (the section's words).
    order_says = f"as your row of THE ORDER OF THE CUTS of {ORDER6} says"
    plans_are = (f"{listed(plans)} {'is a plan' if len(plans) == 1 else 'are plans'} to you, {order_says}") if plans else ''
    batch_names = [b for b in batches if b not in ROUNDS]
    round_names = [b for b in batches if b in ROUNDS]
    on_parts = []
    if batch_names:
        on_parts.append(f"the close-out batch{'es' if len(batch_names) > 1 else ''} {listed(batch_names)}")
    if round_names:
        on_parts.append(f"the round{'s' if len(round_names) > 1 else ''} {listed(round_names)}")
    on_it = f" (with {' and '.join(on_parts)} on it)" if on_parts else ''
    if kind == 'top':
        where = (f"Your worktree is cut from the commit {base[:8]}, the top of the stack of closed units above the "
                 f"trunk{on_it}: it holds what has landed of the widening ({LANDED}) and every closed level of the "
                 f"stack. No unit of your row of {ORDER6} section 4 that is not closed is in it"
                 + (f": {plans_are}; a test of yours that needs one of them skips, naming it, and your unit is synced "
                    "onto each when it closes." if plans else '.'))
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
        where += (f" Also not in your base, though your row does not name {'it' if len(more_plans) == 1 else 'them'} "
                  f"as a plan: {listed(more_plans)}, of your After cell: {'it is a plan' if len(more_plans) == 1 else 'they are plans'} "
                  "to you likewise.")
        told.append(f"of the After cell, not below the base and not named in the cuts row (told as plans): {', '.join(more_plans)}")
    if base_text:
        where += ' ' + base_text.rstrip('.') + '.'

    # The plan's place.
    if git_ok('cat-file', '-e', f'{base}:{plan}'):
        plan_where = ''
    else:
        plan_where = (
            f" YOUR PLAN IS NOT IN YOUR WORKTREE: the plans of this wave were closed after your base was made. Read it "
            f"in the main checkout, {R / plan}, and with it, in {W6}: ORDER.md, paths.txt, LAUNCH-NOTES.md, "
            "RESOLUTIONS.md and the RESOLUTIONS and REVIEW files of its group that your plan cites. Wherever this task "
            f"names {plan}, {ORDER6} or {PATHS6}, or a file of that folder, it means the file in the main checkout; "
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
    tail = WIDER if key in WIDE else spine
    wanted = [t for t in generated if t not in spine] + ADDED[key] + more.split() + tail
    if key == 'hand-commits':  # its two cross tests run on its base
        wanted = [t for t in own if t.startswith('tests/cross/')] + wanted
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
    review = [t for t in own if not t.startswith('tests/cross/') or key == 'hand-commits']
    review_set = ' '.join(review)
    for label, text in (('checks_pytest', checks_pytest), ('review_checks_pytest', review_set)):
        if not text or not SET_FORM.fullmatch(text):
            raise SystemExit(f'{key}: {label} is empty or holds a character the workflow refuses: {text!r}')
    if dropped:
        told.append('left out of the pytest line, no file of the base: ' + ' '.join(dropped))
    if inside:
        told.append('left out of the pytest line, inside a folder it names: ' + ' '.join(inside))

    # The node suites: the named files and globs that stand on the base (or are the key's own), and the suites of
    # the base that run a script the section names.
    node = []
    if key in NODE:
        globs, scripts = NODE[key]
        own_node = []
        for line in (W6 / 'paths.txt').read_text().split('\n'):
            cells = line.split('#', 1)[0].split()
            if len(cells) == 3 and cells[0] == key and cells[1] == 'own' and cells[2].endswith('.test.mjs'):
                own_node.append(cells[2][len('next/'):])
        suites = sorted(f[len('next/'):] for f in files if f.startswith('next/tests/workflows/') and f.endswith('.test.mjs'))
        for g in globs:
            hit = [s for s in suites + own_node if fnmatch.fnmatchcase(s, 'tests/workflows/' + g)]
            node += [s for s in hit if s not in node]
            if not hit:
                told.append(f'a node suite the section names is neither on the base nor the key\'s own: tests/workflows/{g}')
        for script in scripts:
            out = git('grep', '-l', '-F', script, base, '--', 'next/tests/workflows', check=False)
            hit = sorted(line.split(':', 1)[1][len('next/'):] for line in out.split('\n') if line.endswith('.test.mjs'))
            node += [s for s in hit if s not in node]

    # The table of breaks.
    table, wanted_also = BREAKS[key]
    lines6 = [line.split('#', 1)[0].split() for line in (W6 / 'paths.txt').read_text().split('\n')]
    if not any(len(c) == 3 and c[0] == key and c[1] in ('own', 'hunk') and fnmatch.fnmatchcase(table, c[2]) for c in lines6):
        told.append(f'NO LINE of {PATHS6} gives {key} its table of breaks {table}: add one before the cut')
    also_tables = [t for t in wanted_also if t in files]
    if wanted_also != also_tables:
        told.append("tables of units below it that the base does not hold (left out of the notes): "
                    + ' '.join(t for t in wanted_also if t not in also_tables))

    text = (W6 / 'LAUNCH-NOTES.md').read_text()
    every, lines = w3.notes_for(key, text)
    head = (f"For every unit of this wave, each line word for word from {NOTES}: "
            + ' '.join(f"[E{n + 1}] {bullet}" for n, bullet in enumerate(every)) + ' ' + where + plan_where + ' ')
    row_text = (
        f" YOUR ROW OF THE ORDER OF THE CUTS OF {ORDER6}, word for word. Cut when these builders are done: "
        f"{cut['when']}. From which tree: {cut['tree']}. Coded against a plan: {cut['plans']}. Tests that skip "
        f"until: {cut['skip']}. What is owed when you meet the units you were cut without: {cut['owed']}.")
    tests_text = (
        " YOUR TESTS. The pytest line of your checks is the set your unit is measured on (your own test files, the "
        "held files your plan names and does not edit, the files that walk what your unit registers, "
        + ("THE WIDER SET in place of the spine: tests/lint and tests/hooks whole and eight files of tests/unit"
           if key in WIDE else "the spine and the lint suite")
        + f"), run once, through the queue for test lines ({QUEUE} <the line>, from your worktree's next/); the "
        "reviewer and the confirmers run your unit's own test files, with every break and their own probes. A target "
        "that names no file yet is left out until the file exists. A cross test of a unit you were cut without is not "
        "in your set: it skips, naming the unit and the promise, and first runs at the meeting. No unit of this wave "
        "registers a command."
        + (" tests/hooks runs whole in your line because you move rows of RULES: it is long (about two and a half "
           "hours under this machine's load); start it once, in the background, and wait for it inside your turn."
           if key in WIDE else '')
        + (" Beside the pytest line you run `uv run --no-sync python tools/build.py --check` and `uv run --no-sync "
           "python tools/check.py static` (from next/), once each, never while your pytest line runs"
           + (", green but for the one SKIP line of gen_reference while tools/gen_reference.py is absent."
              if key == 'lint-close' else '.') if key in STATIC else '')
        + (f" Beside the pytest line you run, from next/: node --test {' '.join(node)}." if node else '')
        + (" Your unit adds a status section: the files that walk the status sections are in your line."
           if key == 'hand-commits-1' else '')
        + (" Your unit adds a row to the survey, checkpoint or packet tables: tests/unit/test_story_ready.py and the "
           "survey tests of your tree are in your line." if key in ('hand-commits-1', 'team-delivery') else '')
        + (" Your unit adds a row to a release table: tests/unit/test_release_*.py are in your line."
           if key in ('team-delivery', 'hand-commits') else '')
        + (" Your unit edits a schema: the schema fixture walk is in your line, and tools/build.py --check and the "
           "node suite tests/workflows/universal.test.mjs, which reads the stamped prelude, run beside it."
           if key in ('team-delivery-a', 'team-delivery', 'hand-commits-1') else '')
        + (" Your unit adds a check row ([L-FLAG]): tests/lint/test_lint_homes.py is in tests/lint, in your line."
           if key == 'flags-duties-a' else '')
        + (" Your unit adds a leg of the story tier: tests/unit/test_e2e_story_legs.py, test_e2e_story_tier.py and "
           "tests/lint/test_e2e_story_workflow.py are in your line." if key == 'flags-duties' else ''))
    first_cut = {'lint-close': 'lint-first', 'team-delivery': 'team-delivery-a', 'hand-commits': 'hand-commits-1',
                 'flags-duties-b': 'flags-duties-a', 'flags-duties': 'flags-duties-a'}
    breaks_text = (
        f" YOUR BREAKS ARE DATA: {table}, entries {{id, file, old, new, tests, runner, why}}, one for every row of your "
        "plan's ordinary use and for each break your plan names (a node test is named with \"runner\": \"node\"); "
        f"{RUN_BREAKS} {key} <the table's path in your worktree> runs them, and your build is done when it exits 0 "
        "over the whole table (with the queue, the only tools you run from the main checkout)."
        + (f" The table is the unit's one table: {first_cut[key]} created it, you add your rows, and every row of it "
           "still holds after your hunks." if key in first_cut else '')
        + (" You have a hunk in files of units below you, so you also run their tables as your tree holds them, after "
           f"your hunks, and every break of them still holds: {listed(also_tables)}." if also_tables else ''))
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
        'notes': head + shared_text() + row_text + tests_text + breaks_text + special,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'widen-{key}.json').write_text(json.dumps(args, indent=1))
    print(json.dumps(args))
    print(f"{key}: base {base[:8]} ({kind}{': ' + ', '.join(base_units) if base_units else ''}"
          f"{'; on it ' + ', '.join(batches) if batches else ''}); plans: {', '.join(plans) or 'none'}; "
          f"notes {len(args['notes'])} characters; pytest line {len(targets)} targets; own tests {len(review)}; "
          f"node suites {len(node)}; other tables of breaks {len(also_tables)}" + ('; a dry run' if dry else ''),
          file=sys.stderr)
    for line in told:
        print(f'  {line}', file=sys.stderr)
    for item in w3.cut_items(key, text):
        print(f'at this cut, check: {item}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
