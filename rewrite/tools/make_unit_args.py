"""Builds the launch arguments of one wave 1 unit for rewrite/workflows/widen-build-unit.js.

Usage: python3 make_unit_args.py <key> [<in-flight key> ...]
The unit's worktree must exist (rewrite/tools/unit.sh new <key> [widen/seam-1]). Prints the JSON and
saves it as rewrite/plans/widen/launch/widen-<key>.json (or under $UNIT_ARGS_DIR). The notes follow
rewrite/plans/widen/wave-1/LAUNCH-NOTES.md.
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
SEAM_UNITS = {'session-rules', 'walls-write', 'gate-guard', 'auto-allow'}

COMMON = ("Read rewrite/plans/widen/wave-1/RESOLUTIONS.md section 5 and rewrite/spec/decisions-later-2.md (decision D39) where your "
          "plan names a question for the user: the user has answered them, and the plan already carries the answers that change "
          "something. {where} The first slice's last step is being built in the main checkout while you work: you do not see it. "
          "This machine is very heavily loaded (a load average of 200 to 300): a full pytest run takes 40 to 60 minutes, so run your own test files while you work and the "
          "whole suite once before you report, and once more only after a change that could reach beyond your files. A scratch "
          "copy lives in a directory you made with mktemp -d in that call, never under a fixed name in a shared directory, and "
          "you remove only what you made: never clean or empty a directory you did not make. A command that runs longer than one Bash call may (the whole suite): start it in "
          "the background with its output in a file, then wait for it inside your turn with one foreground Bash call after "
          "another of the form until [ -s <file> ] || ! ps -p <pid> >/dev/null 2>&1; do sleep 10; done; tail -n 8 <file> (each "
          "with a timeout of 600000) until it has ended. Your turn's end is your report: the run stops there and every command "
          "you started dies with it, so never end a turn, and never answer with text alone, while a command you started is "
          "still running or a step of your task is still to do; a notification or a monitor does not bring you back.")
WHERE_SEAM = ("Your worktree is cut from widen/seam-1: it holds seam 1 (the home for cross tests, the computed wiring test, the corpus "
              "of ordinary commands in next/tests/hooks/cases/ordinary-commands.toml with its loader, and the N1 changes of the base's "
              "tests), which passed every check (30 of 30; pytest 1,552 passed, 1 skipped; node 53).")
WHERE_TRUNK = ("Your worktree is cut from the trunk commit f8db295b; the rule units of this wave are cut from another branch, which "
               "holds seam 1: you do not see it.")
PROBE = " From probe round 8, which ran after your plan was closed (rewrite/spec/topics/platform-proven-6.md of the main checkout, which your worktree does not hold): "
SPECIAL = {
    'gate-guard': PROBE + "disableAllHooks set to true in the project's .claude/settings.local.json stopped every hook of a plugin, and an env entry given by settings reached hook processes and Bash children alike (platform item 78; ledger entry PR8-7). So D6's file list and keys are built as planned. The user-level, CLAUDE_CONFIG_DIR and managed settings files, the project settings.json and enabledPlugins were not probed: they are documented, and your limit says so. The user answered that vsdd obs reset is not a person-only command, and that obs up --adopt is (decision D39): HUMAN_ONLY has seven entries, as rewrite/spec/tables/callers.toml now lists them.",
    'auto-allow': PROBE + "in default mode, headless, with no allowedTools, a PreToolUse hook's permissionDecision allow ran four calls that the paired control without the allow refused: an in-project Edit, a Write of a new file, a Read outside the project, and a compound Bash call joined by && and | with writing parts (git add and commit); a read-only compound runs without any decision (platform item 79; ledger entry PR8-5). So every row is built as planned and none is dropped; rewrite/spec/rules/auto-allow.md may note that a read-only command needs no decision in that mode.",
    'walls-read': PROBE + "a Glob run from the project root, the folder directly above the state folder, listed the state folder's files for both **/*.md and .factory/**, although .git/info/exclude lists the folder (platform item 75). So D5 and D6 take the branch the plan prepared: such a Glob is ancestor_search for a row with a state denial. D10 is unchanged: over 21 Agent-tool dispatches last_assistant_message was always present; the stops without it were workflow steps ending on StructuredOutput, which D10 leaves out (item 76; ledger entry PR8-1). A plugin hook declared onFailure \"block\" refuses a call when it outlives its timeout (item 74): the wired PreToolUse matcher must name Read, Glob and Grep under that declaration.",
    'preview': PROBE + "both ${CLAUDE_PLUGIN_ROOT} and ${CLAUDE_PLUGIN_DATA} are substituted in the body of a typed plugin skill before the model sees it; for a plugin loaded with --plugin-dir the data folder is <config>/plugins/data/<name>-inline; neither variable is set in a Bash child, and a step prompt's ${CLAUDE_PLUGIN_ROOT} is not substituted (platform item 73; ledger entry PR8-3). So the skill is built as planned, its command keeping the substituted literal path (plan 1.4). One live check belongs to your build: the preview program, given the substituted --data path, creates and writes its files there by itself. In the probe the model's own Write and mkdir into that folder were refused; a program writing there was not tried. If the program's write is refused too, stop and report: the data then go under the project's ignored local state, which is a plan change the orchestrating session makes.",
    'registers-ideas': PROBE + "a clerk step relayed a 48,500-byte payload of plain ASCII lines intact through a quoted here-document in one Bash call, in about eight minutes; a first emission failed because the step prompt named the tool by a ${CLAUDE_PLUGIN_ROOT} path, which is not substituted in a step prompt and is not set in a step's Bash (platform item 82). So the unit is built as planned, and a relay names vsdd by its bare name. Not shown: a payload with quotes, $, backslashes or characters beyond ASCII; keep your own test of those.",
    'cycles': " Decision D39, answer 1, is in your plan: vsdd cycle close closes a never-released cycle whose brief or spec decision is settled drop (D6, 1.4 row 3, T14).",
    'observe': " Decision D39 is in your plan: vsdd obs reset is not a person-only command; obs up --adopt is, and rewrite/spec/tables/callers.toml lists it.",
    'export': "",
    'ci': " Decision D39, answer 15: a workflow at the repository root that runs your jobs on pushes of the rewrite branch is added by the orchestrating session after your unit has landed; it is not yours to build, and nothing outside next/ is.",
}


def main() -> int:
    key = sys.argv[1]
    others = sys.argv[2:]
    text = (R / 'rewrite/plans/widen/wave-1/ORDER.md').read_text()
    rows = {}
    for line in text.split('\n'):
        m = re.match(r'\| `([a-z0-9-]+)` \| ([^|]+) \| ([^|]+) \|', line)
        if m:
            rows[m.group(1)] = (m.group(2).strip(), m.group(3).strip())
    packages, builds = rows[key]
    base = subprocess.run(['git', '-C', str(R), 'rev-parse', f'refs/widen/{key}/onto'], capture_output=True, text=True).stdout.strip()
    if not base:
        raise SystemExit(f'no worktree for {key}: run rewrite/tools/unit.sh new {key} first')
    seam = key in SEAM_UNITS or key == 'walls-read'
    in_flight = []
    for other in others:
        tail = '' if (other in SEAM_UNITS) == seam else ('; cut from widen/seam-1' if other in SEAM_UNITS else '; cut from the trunk, without seam 1')
        in_flight.append(f'{other} ({rows[other][0]}{tail})')
    args = {
        'key': key, 'title': builds, 'packages': packages,
        'worktree': f'{U}/{key}', 'base': base,
        'plan': f'rewrite/plans/widen/wave-1/{key}.md',
        'in_flight': in_flight,
        'base_checks': ('at 49c010cb (seam 1 on f8db295b): build --check clean; 30 of 30 checks; pytest 1,552 passed, 1 skipped; node 53; spec lint clean'
                        if base.startswith('49c010cb') else
                        f'at {base[:8]}: build --check clean; 30 of 30 checks; pytest 1,549 passed, 1 skipped; node 27 and 26; spec lint clean'),
        'notes': COMMON.format(where=WHERE_SEAM if base.startswith('49c010cb') else WHERE_TRUNK) + SPECIAL.get(key, ''),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'widen-{key}.json').write_text(json.dumps(args, indent=1))
    print(json.dumps(args))
    return 0


if __name__ == '__main__':
    sys.exit(main())
