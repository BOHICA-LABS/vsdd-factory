"""Builds the launch arguments of one wave 2 unit for rewrite/workflows/widen-build-unit.js.

Usage: python3 make_unit_args_w2.py <key> --checks "<the base's check results>" [--base <commit>] [--trunk] [<in-flight key> ...]
The unit's worktree must exist (rewrite/tools/unit.sh new <key> widen/<the stack's top>), unless --base
is given (a dry run). Prints the JSON and saves it as rewrite/plans/widen/launch/widen-<key>.json (or
under $UNIT_ARGS_DIR). The field checks_pytest (the set the review, fix and confirmation steps run in place
of the whole suite) is passed in the Workflow call itself, beside the short arguments: the script reads it
from its arguments, not from the launch file. The notes carry every line of rewrite/plans/widen/wave-2/LAUNCH-NOTES.md that
names the unit, word for word, so a correction made after the plan was closed reaches the builder.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

R = Path('/Users/jmagady/dev2/vsdd-factory')
U = '/Users/jmagady/dev2/vsdd-factory-units'
OUT = Path(os.environ.get('UNIT_ARGS_DIR') or R / 'rewrite/plans/widen/launch')
W2 = R / 'rewrite/plans/widen/wave-2'
# What is on the trunk; the orchestrating session extends it at each landing.
LANDED = ("seam 1 of wave 1 (the home of cross tests, the computed wiring test, the corpus of ordinary commands), init-detect, "
          "records-locks, catalogue, session-rules, walls-write, registers-spikes, registers-ideas, cycles, observe, ci, export, gate-guard, auto-allow, preview, walls-read (all of wave 1), config-set, gate-wave, team-core, schemas, hook-core, survey-plan, the round fix-gate-wave (one cutter of a finding's key, the check carried with the finding), the rounds fix-survey-plan and fix-team-core (the reader of the git configuration follows git's own), the seam fix-story-methods (two tests of the story's own harness read the story's methods and agents, not a listing of methods/ or agents/), agents-builders, agents-analysis, agents-support (the agent and method files of wave 2 but agents-product, agents-reviewers and agents-architect), the round fix-schemas, gate-plan, the rounds of fix-walls-read (an absolute Glob pattern is judged at itself; a Grep glob is a filter), delivery-pr, lint (tools/check.py's tiers and a session hook in tests/conftest.py that fails a run which wrote under the person's real cache folder), artifacts-rule (the rule artifacts in the registry, which refuses a write that breaks an artifact's form or changes a frozen one; the edit model hooks/edits.py; the lock of approved artifacts and the lock check of vsdd validate), the round fix-lint (the cache-folder check measures the run's own temporary root), the round fix-gate-plan (two subjects of a gate row are two findings with two keys, in both gates), wave-checks (the wave gate's mutation, clone-fidelity and UI checks, under gates/checks/), skills-tools of wave 3 (the skills research, retro, observe and export-pdf), the round fix-artifacts-rule (one rule over a new string's quotes in the edit model; validate's lock check per path, with deletions), baseline (gate ingest, the baseline record and its pages in gates/baseline.py, the comparison in the story gates, the flaky rerun), the round fix-walls-glob (the read-walls rule reads a Grep glob as the Grep tool splits it and refuses a search wherever ripgrep could enter the state directory; a generated differential against rg stands in tests/hooks/test_walls_read_rule.py), the round fix-skills-tools (the export set-up measured by its effect; the lint refuses every form of a plugin variable; the blocked clause of the research methods), the seam fix-gate-registry (a fixture of tests/conftest.py puts the gate registry back after every test and fails the test that left it changed: a test installs a stand-in gate with monkeypatch, never by a raw write), the round fix-plan-schedule (the schedule job judges the plan gate over the layout it is about to store and stores it only when that passes; metrics.scheduled is true only when a layout with a wave was stored), the round fix-wave-checks (a repro line of a wave check holds a project path with a space as one quoted word and removes its tree; a failure line keeps its head under the length cap; a base without a report gives the suite's judge no reference; the meaning of commands.mutation stands in the table of config keys), the round fix-paths-long (hooks/paths.py lists nothing below a path component that is not there and reads a path too long, a word below a file and a symlink loop as a missing path, so a long quoted word that holds a slash no longer crashes a wall rule; a directory that exists and cannot be listed still does, on purpose), the round fix-walls-anchor (the read-walls rule reads a Grep glob at every spelling ripgrep can match the walked paths at, by ripgrep's own strip of its working directory: the path as typed, joined, resolved and as the disk spells it, a `.` kept, a payload without a working directory failed closed; the reading is in rewrite/spec/topics/grep-glob-readings.md, and tests/hooks/test_walls_read_rule.py holds a generated differential against rg; a search root above the project in a spelling realpath does not unify is closed by the round fix-walls-identity, below), the round fix-trunk-smalls (the line-cap refusal says `body line <n>` and counts every line over the cap in one problem; methods/research.md and methods/market-intel.md name the cap of 1,000 characters a body line; a gate finding's repro over 800 characters is cut to the cap and ends in ` [cut: longer than 800 characters]`; the export engine's tests wait for a pid file's content), the round fix-walls-identity (the read walls measure containment by file identity where the resolved text fails: a search root or a working directory in another case, through the macOS Data volume or typed in another Unicode form is the directory it names; the on-disk spelling is read as getcwd reads it; worktrees are found from a spelled root; a glob component is matched in the form the disk carries; tests/hooks/test_walls_read_rule.py's tool_payload writes the working directory it is given), the round fix-driver-attribution (the driver of the real story run passes --settings with the sandbox off and the two attribution keys empty: tests/e2e/probe.py), seam 2 of this wave "
          "(rewrite/plans/widen/wave-2/ORDER.md section 3), seam 3 and the export tests round (eight tests that failed only under load, fixed), "
          "and the forty-four levels landed on 2026-12-02 (units of waves 2 to 4 and the fix rounds on them): fix-size-cap, status, verdicts-rest, survey-story, doctor, origin-manifest, flags-core, rules-order, rules-secrets, jobs-rest, delivery-governed, prelude, spike-bounds, gate-release, wf-plan, wf-ingest, fix-measured-verdicts, origin-verdict, gate-sweep, skills-authoring, wf-spec, story-rest, spike-walled, fix-gate-sweep, fix-index-wall, fix-env-head, fix-hook-caller, fix-spike-label, fix-gate-release, importer, skills-control, fix-story-resume, fix-git-forms, e2e-story, team-sync, fix-dated-tests, fix-story-pr-note, fix-no-abbrev, fix-count-pins, fix-battery-import, fix-spawn-bytecode, "
          "and the twenty-seven levels landed later that day (the close-out batches, the hosted-runner rounds, the rounds after the first landing and one unit of wave 4): "
          "co-methods, co-spec-delivery-team, co-spec-packaging, co-spec-gates, co-skills-control-tests, co-tests-small, co-preview-lint, co-skills-lint, ci-longname, "
          "fix-walls-rule, co-gate-release, co-spec-limits, fix-next-yml-tests, fix-import-titles, fix-team-notice, co-support-cmds, co-hook-core, ci-tests, ci-legs, "
          "ci-pathclass, ci-git-identity, ci-tool-path, co-spec-state, fix-spec-files, wf-spike-discover, co-load-tests, co-state, "
          "and the forty-two levels landed on 2026-12-04 (units of waves 4 to 6, the workflow units, the release line, the rounds the hosted "
          "runs and the rehearsals asked for): "
          "fix-reopen-packet, fix-ingest-verify, fix-status-standing, fix-launch-by-name, wf-release, fix-close-refusal, co-check-bound, fix-ingest-tasks, flags-duties-a, ci2-uv-python, fix-item-forms, ci2-tests, survey-build, co-importer, "
          "fix-list-forms, fix-route-waits, fix-route-row12, fix-route-revise, fix-route-blocked, wf-wave, wf-feature, wf-verify, linux-reds, team-harness, release-tools, fix-hook-limits, co-e2e, survey-upkeep, "
          "fix-feature-baseline, release, fix-cross-scan, fix-import-unkeyed, fix-method-paths, fix-validate-strict, wf-maintain, flags-story, fix-commit-made, fix-release-seam, fix-maintain-readers, fix-feature-brief, fix-dev-fd, fix-team-hosted, "
          "and the three levels landed on 2026-12-04 at 01:46 (the first levels of the stack after the forty-two): lint-first, docs-contrib, flags-jobs, "
          "and the thirteen levels landed on 2026-12-04 at 05:50 (six repairs and seven record-only sweeps): fix-sync-local-arrive, sweep-c-flows, sweep-c-tests, sweep-b-spec, fix-spec-assessments, fix-retire-physical, fix-x3-shell-lint, sweep-c-state, sweep-c-walls, sweep-a-done, fix-flags-core, sweep-a-open, fix-admission-first, "
          "and the fifteen levels landed on 2026-12-04 at 09:29 (the close-out's late rounds and three repairs of the hosted check): sweep-b-design, co-late-plugin-texts, co-spec-late, co-late-tools, co-late-hooks-gates, co-spec-sweeps, co-tests-late-b, co-tests-late-a, co-late-state, co-tests-late-3, co-tests-late-2, co-tests-sweeps, fix-flags-jobs-plugins, fix-job-limits, fix-spike-increment, "
          "and the ten levels landed on 2026-12-04 at 13:43 (the first team proof, the script-origin refusals, the smoke tier, five close-out rounds and the first user pages): proof-team-1, co-late-texts-owed, co-collect-stop, origin-refusals, e2e-smoke, fix-upkeep-riders, co-tests-sweeps-owed, fix-job-limits-owed, co-spec-riders, docs-user-1")

COMMON = (
    "The user answered the 23 questions of this wave's planning with \"adopt\" (decision D40, rewrite/spec/decisions-later-2.md): "
    "every default your plan builds stands. Your plan's base line reads the commit you are cut from, not f8db295b. {where} "
    "The first real story run has passed on the slice at both tiers; the trunk moves under you by landings you do not see, and "
    "you meet them when your unit is replayed. Where a note below and your plan differ, the note holds; the texts of the "
    "findings a note names are in rewrite/findings/pending/, rewrite/findings/results/ and rewrite/findings/sources/ of your "
    "own worktree, as your base commit holds them (look an id up there with a search); nothing is read or written outside "
    "your worktree. A file you change "
    "outside your lines of rewrite/plans/widen/wave-2/paths.txt is named in your return as a hunk, with its reason (the path "
    "rules are read from the main checkout: never edit paths.txt in your worktree; the orchestrating session decides each hunk); the check command is "
    "tools/check.py static. No builder, fixer or reviewer starts a real claude session, and none copies, changes or writes "
    "under the user's Claude Code configuration (~/.claude, ~/.claude.json, CLAUDE_CONFIG_DIR) or installs anything into it. "
    "This machine is very heavily loaded (a load average of 400 to 600): a full pytest run takes two to three hours, so run your "
    "own test files while you work and the whole suite once before you report, and once more only after a change that could "
    "reach beyond your files. Five tests of the trunk have failed only under this load and passed when run alone "
    "(tests/lint/test_check.py::TestRepositoryChecks::test_every_registered_check, by its launcher bound of 500 ms, "
    "tests/unit/test_env.py::test_stop_products_by_subject_session_and_ports, "
    "tests/unit/test_jobs.py::test_escapee_of_an_earlier_attempt_neither_delays_nor_authorises, "
    "tests/hooks/test_tests_first.py::test_heredoc_opener_line_keeps_its_tail, "
    "tests/unit/test_gate_wave_job.py::test_kill_mid_measure_is_bounded, by its window of 30 s to see both lanes) "
    "and are being fixed elsewhere: if one of them "
    "fails in your whole-suite run, run it once by itself, and if it passes, name it in your return and go on; do not edit "
    "it and do not write a finding for it. A scratch copy lives in a directory you made with mktemp -d in that call, never under a fixed "
    "name in a shared directory, and you remove only what you made: never clean or empty a directory you did not make. "
    "The scratchpad directory your session names is ONE directory shared by every agent of every workflow running now (on 2026-11-30 two confirmers wrote a file named pytest.out straight into it, and each got the other's output): never put a file directly in it; every log, clone, copy and output of yours is inside a directory your own mktemp -d call made. "
    "Remove a scratch directory only by the exact path that your own mktemp -d call printed, one path at a time: never by "
    "a wildcard, a pattern, a loop over the temp folder or a search (on 2026-11-28 a fixer removed 288 directories of "
    "other sessions that way). "
    "The same holds for processes: stop only a process whose PID your own command printed when you started it "
    "(echo $!), by kill <that pid>, and its children by pkill -P <that pid>; never by a pattern, a search or a loop "
    "(no pkill -f, no killall, no ps | grep | kill, no kill of a PID read from a listing): on 2026-11-29 a builder "
    "stopped its own test run that way and killed every pytest process on the machine, two full checks of other "
    "units among them. A run you cannot stop by its own PID is left running and named in what you return. The "
    "disk is short: before you report, remove every scratch directory you made yourself (clones, copies, logs), and nothing else. A "
    "command that runs longer than one Bash call may (the whole suite): start it in the background with its output in a file "
    "whose name only you use (under a directory you made with mktemp -d), then wait for it inside your turn with one "
    "foreground Bash call after another of the form until [ -s <file> ] || ! ps -p <pid> >/dev/null 2>&1; do sleep 10; done; "
    "tail -n 8 <file> (each with a timeout of 600000) until it has ended. Your turn's end is your report: the run stops there "
    "and every command you started dies with it, so never end a turn, and never answer with text alone, while a command you "
    "started is still running or a step of your task is still to do; a notification or a monitor does not bring you back. "
    "Python runs with -B: a __pycache__ under next/plugins makes two checks fail for everyone."
)


# What every review, fix and confirmation step runs beside the unit's own test files: the story path, the corpus
# of ordinary commands and the lint suite. The builder runs the whole suite once; the full check of the commit
# that lands is the next whole-suite run (rewrite/workflows/widen-build-unit.js, args.checks_pytest).
SPINE = ('tests/unit/test_story_ready.py', 'tests/unit/test_e2e_fixture.py', 'tests/hooks/test_step_results.py',
         'tests/hooks/test_ordinary_commands.py', 'tests/lint')


def pytest_set(key: str) -> str:
    """The pytest targets a unit is measured on after its build: the test files its lines of wave-*/paths.txt
    name (own and hunk, basename test_*.py; a cross test first runs on a stack and the lint suite is whole in
    the spine), then the spine."""
    names = []
    for path in sorted((R / 'rewrite/plans/widen').glob('wave-*/paths.txt')):
        for line in path.read_text().split('\n'):
            cells = line.split()
            if len(cells) == 3 and cells[0] == key and cells[1] in ('own', 'hunk') and cells[2].startswith('next/tests/'):
                rel = cells[2][len('next/'):]
                base = rel.rsplit('/', 1)[-1]
                if base.startswith('test_') and base.endswith('.py') and not rel.startswith(('tests/cross/', 'tests/lint/')):
                    if rel not in names:
                        names.append(rel)
    text = ' '.join(names + [s for s in SPINE if s not in names])
    if not re.fullmatch(r'[A-Za-z0-9_./*:\[\]=, -]+', text):
        raise SystemExit(f'the test paths of {key} hold a character the workflow refuses: {text}')
    return text


def unit_rows() -> dict:
    rows = {}
    for line in (W2 / 'ORDER.md').read_text().split('\n'):
        cells = [c.strip() for c in line.split(' | ')]
        m = re.match(r'\| `([a-z0-9-]+)`$', cells[0]) if cells else None
        if m and len(cells) >= 5:
            rows[m.group(1)] = {'packages': cells[1], 'builds': cells[2], 'after': cells[4].rstrip(' |')}
    return rows


def bullets(text: str) -> list:
    """The bullets of a section, each with its continuation lines joined."""
    out, cur = [], None
    for line in text.split('\n'):
        if line.startswith('- '):
            if cur is not None:
                out.append(cur)
            cur = line[2:].strip()
        elif line.startswith('  ') and cur is not None:
            cur += ' ' + line.strip()
        else:
            if cur is not None:
                out.append(cur)
            cur = None
    if cur is not None:
        out.append(cur)
    return out


def notes_for(key: str) -> list:
    text = (W2 / 'LAUNCH-NOTES.md').read_text()
    parts = re.split(r'\n## ', text)
    found = []
    for part in parts[2:]:  # the sections after "Every unit"
        title = part.split('\n', 1)[0]
        for bullet in bullets(part):
            head = bullet.split(':', 1)[0]
            named = re.findall(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)+|status|doctor|lint|schemas|prelude|baseline|importer', head)
            if key in named or f'`{key}`' in bullet:
                found.append((title, bullet))
    return found


def main() -> int:
    argv = sys.argv[1:]
    key = argv.pop(0)
    checks, base, trunk = '', '', False
    while argv and argv[0].startswith('--'):
        flag = argv.pop(0)
        if flag == '--checks':
            checks = argv.pop(0)
        elif flag == '--base':
            base = argv.pop(0)
        elif flag == '--trunk':  # a unit cut from the trunk, with no unit of the widening below it
            trunk = True
        else:
            raise SystemExit(f'unknown option {flag}')
    others = argv
    rows = unit_rows()
    if key not in rows:
        raise SystemExit(f'{key} is no unit of wave-2/ORDER.md section 2')
    if not (W2 / f'{key}.md').is_file():
        raise SystemExit(f'no plan rewrite/plans/widen/wave-2/{key}.md')
    if not base:
        base = subprocess.run(['git', '-C', str(R), 'rev-parse', f'refs/widen/{key}/onto'], capture_output=True, text=True).stdout.strip()
    if not base:
        raise SystemExit(f'no worktree for {key}: run rewrite/tools/unit.sh new {key} <base> first')
    if not checks:
        raise SystemExit('--checks "<the base\'s check results>" is required')
    row = rows[key]
    where = (f"Your worktree is cut from the trunk commit {base[:8]}, which holds what has landed of the widening: {LANDED}. "
             f"What must be below you by your row of rewrite/plans/widen/wave-2/ORDER.md section 2 (\"{row['after']}\") is "
             f"among them; a unit of wave 1 or 2 that your plan names and that is not in this list is still being built or "
             f"fixed in its own worktree, and you meet it when your unit is replayed.")
    if trunk:
        where = (f"Your worktree is cut from the trunk commit {base[:8]}: the thin slice with the fixes of the first real story "
                 f"runs and nothing of the widening. Your row of rewrite/plans/widen/wave-2/ORDER.md section 2 needs no unit "
                 f"below you (\"{row['after']}\"), and seam 2 and the units of wave 1 are not in your tree: you do not see "
                 f"the corpus of ordinary commands, any rule built in wave 1, or the home seam 1 makes for cross tests "
                 f"(write the cross test files your plan names all the same; they are not collected in your own runs and "
                 f"first run when your unit is stacked).")
    lines = notes_for(key)
    special = ''
    if lines:
        special = " What was learned after your plan was closed, each line word for word from rewrite/plans/widen/wave-2/LAUNCH-NOTES.md: " + ' '.join(
            f"[{n + 1}] ({title.split(' (')[0].strip()}) {bullet}" for n, (title, bullet) in enumerate(lines))
    args = {
        'key': key, 'title': row['builds'], 'packages': row['packages'],
        'worktree': f'{U}/{key}', 'base': base,
        'plan': f'rewrite/plans/widen/wave-2/{key}.md',
        'in_flight': [f"{other} ({rows[other]['packages']})" if other in rows else other for other in others],
        'base_checks': checks,
        'checks_pytest': pytest_set(key),
        'notes': COMMON.format(where=where) + special,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'widen-{key}.json').write_text(json.dumps(args, indent=1))
    print(json.dumps(args))
    return 0


if __name__ == '__main__':
    sys.exit(main())
