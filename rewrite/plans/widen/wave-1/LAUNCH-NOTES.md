# Wave 1: what each unit's launch notes carry

Kept by the orchestrating session. A unit's plan was closed before these were known; the plan in a unit's
worktree is the one its base commit holds, so a later correction reaches the unit through the `notes`
argument of `rewrite/workflows/widen-build-unit.js`, which the builder, the reviewer, the fixers and the
confirmers all receive. Where a note and the plan differ, the note holds.

## Every unit

"Read rewrite/plans/widen/wave-1/RESOLUTIONS.md section 5 and rewrite/spec/decisions-later-2.md (decision
D39) where your plan names a question for the user: the user has answered them, and the plan already
carries the answers that change something. This machine is loaded: a full pytest run takes 30 to 40
minutes, so run your own test files while you work and the whole suite once before you report, and once
more only after a change that could reach beyond your files. A scratch copy lives in a directory you made
with mktemp -d in that call, never under a fixed name in a shared directory, and you remove only what you
made."

## From probe round 8 (`rewrite/spike/probes-round-8/CHECK.md`; platform items 73 to 83)

| Unit | The note |
|---|---|
| `preview` | Cut and built as planned: both `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` are substituted in a typed plugin skill's body (item 73). Neither variable is set in a Bash child, so the command keeps the substituted literal path (plan 1.4). One live check in the build (`PR8-3`): the preview program, given the substituted `--data` path, creates and writes its files there by itself; the model's own Write and `mkdir` into that folder were refused in the probe. If the program's write is refused too, stop and report: the data then go under the project's ignored local state, a plan change |
| `walls-read` | D5 and D6 gain the branch the plan prepared (item 75): a `Glob` run from a directory above the state folder lists its files, so such a `Glob` is `ancestor_search` for a row with a state denial. D10 is unchanged (item 76: the stops without `last_assistant_message` were workflow steps ending on `StructuredOutput`, which D10 leaves out; `PR8-1`). The wired `PreToolUse` matcher must name `Read`, `Glob` and `Grep` with `onFailure: "block"` (item 74). **Handed on by the units it comes after** (texts in `rewrite/findings/pending/`): `widen-walls-write-r3-C2-1` and `-C2-2` (the stray-path class still open in `_forms` where the filesystem folds case; named hunks in `H/paths.py` and `tests/hooks/test_classes.py` are in `paths.txt`), `WB-walls-write-5`, `WB-gate-guard-1` with `WR-gate-guard-F2-2` (the note in `policy/walls.toml` names the code homes, `HUMAN_ONLY` in `vsdd/rules/gate_guard.py` and `GOVERNED` in `vsdd/rules/merge_guard.py`; with the note corrected, the expected-failure mark of `gate-guard`'s `tests/hooks/test_gate_guard_subcommands.py::test_s4_note_names_the_code_homes` goes, hunk line in `paths.txt`), `WB-catalogue-2` and `WR-catalogue-F1-1` (`vsdd path` of a walled id: a `[reveals]` entry or a stated limit; `commands/path.md` says the command's own wall rule, hunk line in `paths.txt`) |
| `walls-write` | D11 covers one more form (item 77): Claude Code writes a memory entry as a `Write` under `<config>/projects/<slug>/memory/` and appends its index line with a Bash `printf >>` into `memory/MEMORY.md`. The allowance for the platform's own memory and plan files (decision D39, answer 6) holds for a readable Bash write to those paths too; a test for the append |
| `auto-allow` | Rows as planned; none is dropped (item 79, `PR8-5`): in default mode a hook's `allow` ran an in-project `Edit`, a new-file `Write`, a `Read` outside the project and a compound Bash call with writing parts, each refused without it |
| `gate-guard` | D6's file list and keys as planned (item 78, `PR8-7`): `disableAllHooks` in the project's `settings.local.json` stops every plugin hook, and an `env` entry reaches hooks and Bash children; the user-level, `CLAUDE_CONFIG_DIR` and managed files are documented, not probed |
| `session-rules` | The limit sentence it writes into `rewrite/spec/topics/hook-failure.md` is narrowed (item 74, `P3OPS-18`): a plugin hook declared `onFailure: "block"` that outlives its timeout is refused at the deadline; only a hook without the key fails open. No watchdog is built. Add the lint: every wired entry of a blocking rule declares `onFailure: "block"`, is not `async`, and its matcher names every tool a registered blocking rule reads. `PreCompact` inside a step is as planned (item 83) |
| `registers-spikes` | D15 records the step's worktree (item 81, `PR8-2`): the payload `cwd` of a step that passes `isolation: 'worktree'` is `<project>/.claude/worktrees/wf_<run>-<n>` |
| `registers-ideas` | As planned (item 82): a clerk step relayed 48 KB of plain ASCII intact, in minutes; the relay names `vsdd` by its bare name, never by a `${CLAUDE_PLUGIN_ROOT}` path in a step prompt, which is not substituted |

## From the user's answers (decision D39)

| Unit | The note |
|---|---|
| `cycles` | In the plan since 2026-11-25: `vsdd cycle close` closes a never-released cycle whose `brief` or `spec` decision is settled `drop` (D6, 1.4 row 3, T14) |
| `observe` | In the plan: `vsdd obs reset` is not person-only; `obs up --adopt` is |
| `ci` | No change to the unit. After it lands the orchestrating session adds the root `.github/workflows/next.yml` |
