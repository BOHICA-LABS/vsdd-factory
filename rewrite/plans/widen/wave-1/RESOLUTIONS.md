# Wave 1: resolutions of the planning close

The integrating step of `rewrite/workflows/widen-plan-close.js` (Fable), 2026-11-25, on trunk
`6d2ae47e`. One line per finding of `REVIEW-cross-groups.md` (section 1) and one per finding of a
group review that its integrator did not settle (section 2). Then the three lists the orchestrating
session acts on: the spec pass (3), the probes owed before a unit is cut (4), the questions for the
user (5). Sections 6 to 8: the edits inside the fence, what changed in `../ORDER.md`, and what is
left for the orchestrating session.

"Fixed" means the plans, `ORDER.md` and `paths.txt` of this directory now say it. Written here:
the fifteen plans as far as a finding named them (each still under 28,000 bytes, in its eight
sections), `ORDER.md`, `paths.txt`, this file, one sentence each in `RESOLUTIONS-rules.md` and
`RESOLUTIONS-state.md`, and four passages of `../ORDER.md` (section 7). Nothing under `next/`,
`rewrite/spec/` or the ledger was written.

**What changed in the order of work.**

- `walls-read` comes After `session-rules`, `walls-write` and `gate-guard` and is cut from the
  stack's top. The other fourteen units are built at the same time.
- The spec pass (section 3) lands on the trunk before seam 1 is cut: `gate-guard` builds seven
  person-only entries against `SP/tables/callers.toml`.
- Seam 1 has six items, not three: N1, the corpus form and the tools' entries joined it.
- `preview` is cut after probe P8-1. Probe P8-2 is due before the stack lands.
- On the stack `init-detect` stands below `records-locks`.

## 1. The findings of the cross review

| Id | Severity | Outcome | What was done |
|---|---|---|---|
| WC1-1 | major | fixed | `ORDER.md` 3 gives seam 1 items 3 to 5. Item 3 is N1 in `gate-guard`'s words, with one addition: the lists `ALLOWED_CALLS`, `REFUSED_CALLS` and `LEDGER_BYPASS_FORMS` of `TH/test_caller.py` keep their texts, because `gate-guard` and `auto-allow` import them. Item 4 fixes the form: an array `[[entry]]` with `name`, `command`, `where` (`root`, `worktree`), `caller` (`""` for main); the placeholders `{root}`, `{wt}`, `{plugin}`, `{tmp}`; the loader `corpus(*, root=None, wt=None, plugin=None, tmp=None) -> list[dict]`, so that the `corpus()` the four rule plans call stays valid; `[[corpus_block]]` in `TH/cases/<rule>.toml`, and for the three fenced rule tables in the corpus file itself; no person-only form. Item 5 lists the tools' entries command by command, `observe` O6 without `--adopt`, `preview`'s with `{plugin}`. `paths.txt` has the four `seam-1 hunk` lines. `gate-guard` section 4 cites the item instead of asking for it; `walls-read`, `walls-write`, `observe`, `export` and `preview` point at it |
| WC1-2 | major | fixed | Spec pass item 2 adds `"obs up --adopt"` to `HUMAN_ONLY` in `SP/tables/callers.toml` with GG-2's pointer sentence, before the cuts. `gate-guard` 3.2 reads seven entries, the break of s4 is "an entry the table lacks", section 4 states the Row to `observe`, and section 8 names the entry as a precondition. `observe` D13 calls `inv.require_person("obs up --adopt")` first, before `docker` is looked for, so that `gate-guard`'s s7 meets the person-only message and not a missing-docker refusal. `ORDER.md` 6.2 has the Row (R1). Checked in `U/test_policy.py` and `tools/check.py`: the entry is in no `[callers]` group, so both stay green |
| WC1-3 | major | fixed | `registers-spikes` `seam::hook_marker` and `records-locks` `child::hook_refresh` pass `entries=()`. `observe` T13 sends a `vsdd-factory:implementer` payload with `last_assistant_message` set. `ORDER.md` 7 rule 1 states it for every unit, with one clause the review did not have: a cross test through the registry runs in a factory project, because outside one the runner is inert and the test cannot fail. `preview` test 29 was such a test (its helper builds no factory project): it now runs in `runner_helpers.make_project` beside the same write outside `tmp`, which must block |
| WC1-4 | major | fixed in the plans; a probe is owed | P8-2 is on the list of section 4, due before the stack lands. `session-rules` writes the limit into `SP/topics/hook-failure.md` ("A hook that outlives Claude Code's timeout is cancelled and the call runs, unlogged (item 71; a plugin hook: probe P8-2)"). `RESOLUTIONS-rules.md` WG1-rules-7 no longer calls `P3OPS-18` covered. On a no the watchdog is not given to `session-rules`: it belongs in the launcher `P/py/launch.sh` (package B2), which is not the hook core and which no unit of the wave owns, and that plan has no room. It is one `widen-fix-open` run, `fix-watchdog`, cut from the stack's top before the stack lands; `paths.txt` holds its two lines and `ORDER.md` 8 its bound (exit 2 with a reason before the platform's timeout for the mode). On a yes nothing is built and `P3OPS-18` closes |
| WC1-5 | minor | fixed | `walls-read` claims `P3SEAM-24` part 3 and adds T32 in `TH/test_walls_read_rule.py`: the `PreToolUse` matcher of `hooks.json` names `Read` and `Grep`, and an implementer's `Read` in the locked run's story worktree, from another session, moves the entry's `seen`; the main session's does not. The matcher clause is there because the refresh is the core's and runs whatever the rows are: without it no break in this unit could fail the test. `records-locks` section 6 names the taker. `ORDER.md` 5 records the split; the triage file keeps `records-locks` for the id |
| WC1-6 | minor | fixed | P11 in `ORDER.md` 6.1 ends: "At a `SubagentStop` that a gate blocks, no `agent.stop` is written; the agent's next stop writes it". `observe` D4 says so; `session-rules` section 4 names the promise and its 3.1 already has the rule |
| WC1-7 | minor | fixed | `ORDER.md` 7 rule 3. `session-rules`: a rule imports each `EVENT_*` by name. `observe` section 6: the scan resolves a name and a `module.NAME`, and counts only a `.log` call on `ctx`, on an `EventLog(...)` or a name bound to one, or a wrapper of such a call, so `math.log` is no emit site |
| WC1-8 | minor | fixed | P14 in `walls-write`'s words; `preview` N3 states it whole, `walls-write` section 4 states it as a promise it gives, with `auto-allow`'s (P13) |
| WC1-9 | minor | fixed (no code in wave 1) | `observe` OBS-2 now reads: H1 moves `session-rules`' `main.events_dir_of(environ, root)` into `V/events.py`, name and signature kept, and `explain` then reads through `OV.log`. Handed to `hook-core` in `ORDER.md` 9 |
| WC1-10 | minor | fixed | `ORDER.md` 7 rule 5 and the comments of `paths.txt` name the three places; `catalogue` (end of the file) and `walls-write` (in `TestPathClasses`, after its last test) say theirs. The file keeps three `hunk` lines and no owner in the wave: it is the slice's |
| WC1-11 | minor | fixed | `ci` CI-F2 names `tests/hooks/test_{gate_guard_subcommands,session_rules_core,auto_allow_inputs}.py` and "any other wave 1 test that reads `rewrite/spec`"; `ORDER.md` 7 rule 6 gives the reviewer the search |
| WC1-12 | minor | fixed | `walls-read` takes `catalogue`'s finding (c), withdraws its own S1 finding, and its limit for `SP/rules/read-walls.md` gains: "`vsdd refs`, `coverage` and `path` print the paths and titles of files in the caller's denied classes other than `holdout` and `reviews`". The stricter answer, three `[reveals]` rows, is named there and in `ORDER.md` 7. `catalogue` (c) names the taker |
| WC1-13 | minor | needs-a-person | Question 5 of section 5, default D5, unit `catalogue`; D5 in the plan states the question |
| WC1-14 | minor | fixed, but one part for the orchestrating session | `D36-15`: `auto-allow`, outcome `fixed` (its four cases). `D36-19`: `walls-write`, with the fix line for a target `workflows/scripts/*.js` from `_outside_fix`, held by `TR::test_platform_paths`. `PR7-3`: question 18 of section 5, built as today; `session-rules` names it in 1.3; the lock half goes to `status` in wave 2's triage, the verdict half to `origin-verdict` (wave 3). `S4B-delivery-1`: its ledger entry names no package, so this close assigns nothing; proposed for `verdicts-rest`, owner of `S/gate_evidence.py` (`ORDER.md` 9; `needs_owner` in the return) |
| WC1-15 | minor | fixed | `ORDER.md` 7 rule 4; `session-rules` `tc::test_flush_commits` cites it |
| WC1-16 | minor | fixed (no code in wave 1) | `export` XF6 names the three homes (`walls-write` D6, `export` D5, `preview`'s `lib/paths.mjs`); handed to `hook-core`; P8-8 asks whether the sandbox gives the hook, the tool and the Node server one `TMPDIR` |
| WC1-17 | minor | fixed | `walls-read`: its probe question is the count only (P8-4), and the `Glob` question is P8-3. `preview` Q1: proven for an agent body, a skill body open (P8-1); the unit is cut after the answer. `session-rules` names `PR7-3`. `gate-guard` cites item 67 in D7 and item 70 in 5.4 row 7; `auto-allow` D7 cites item 67. `walls-write` D11 cites item 70 and P8-5. `RESOLUTIONS-rules.md`: WC1-4 |
| WC1-18 | minor | fixed | `records-locks` 5.4, surface 2: "`False` is "not locked", never "writable": `artifacts-rule` classifies first and refuses what it cannot place". `ORDER.md` 9 hands the sentence to `artifacts-rule`. `../ORDER.md` 6 gains no row: `artifacts-rule` comes After `records-locks`, so wave 2's plan reads the built predicate |
| WC1-19 | minor | fixed | `ORDER.md` 8: `init-detect` below `records-locks`. `RESOLUTIONS-state.md` 5 is corrected to the same order |

## 2. The findings the groups left open

What each group's integrator did is in `RESOLUTIONS-<group>.md`; this is what the close added.

| Id | Outcome | What was done |
|---|---|---|
| WG1-state-11 | fixed | Done by the orchestrating session: `rewrite/plans/step-6/first-run.md` 3.2 carries `SS-01.md` and `capabilities.md` in the overlay, with a loader test that `check_paths` is empty. `catalogue` section 4 says so and its finding (a) is withdrawn |
| WG1-state-14 | fixed, but one part for the orchestrating session | `P3SEAM-24` part 3 is `walls-read`'s (WC1-5). `S4B-delivery-1` has no package in the ledger: proposed for `verdicts-rest` (WC1-14) |
| WG1-state-24 | needs-a-person | Question 2 of section 5; built: no |
| WG1-rules-2 | fixed | N1 is item 3 of seam 1, with four `seam-1 hunk` lines in `paths.txt` (WC1-1; section 6) |
| WG1-rules-3 | fixed | `walls-write hunk next/tests/hooks/cases/tests-first.toml`; `ORDER.md` 1 and section 6 record the edit and its reason |
| WG1-rules-7 | fixed in three parts; the fourth needs-a-person | The clause not taken, a stop refused when a gate crashes or times out there, is question 8 of section 5. The sentence about `P3OPS-18` is corrected (WC1-4). If the user wants it, the row field is `hook-core`'s (`ORDER.md` 9) |
| WG1-rules-9 | fixed | The corpus form is item 4 of seam 1 (WC1-1) |
| WG1-rules-10 | rejected | As the group decided: the helper merges an additive file with `git merge-file --union --diff3`, and three rows in the base's row form came out whole in the trial. Each rule plan adds one whole row before `# <<< rules` (`ORDER.md` 6.2, R6) |
| WG1-rules-13 | needs-a-person | Question 6 of section 5. Built: `walls-write` D11. Item 70 shows that nothing else walls a write outside the project; P8-5 asks whether those writes reach `PreToolUse` |
| WG1-rules-16 | fixed | `paths.txt`: `walls-read own .../py/vsdd/scenario_text.py`; `auto-allow`'s two further cross tests; seam 1's four hunks; `walls-write`'s fence hunk; `walls-read`'s one-line hunk in `U/test_policy.py`; every rule unit's spec files; no cross-test line for `walls-read`. The lines for `cases/compaction.toml` and `cases/lifecycle-log.toml` are dropped: `session-rules` writes neither (WSR-3) |
| WG1-rules-20 | fixed here; one line for the orchestrating session | The sentence for the row of `H/shell.py` in `../SHARED-FILES.md` is in `ORDER.md` 7, word for word. This close may not write that file (section 8) |
| WG1-rules-21 | fixed | `ORDER.md` 7 rule 9: the stack's check reports the median of `TH/test_latency.py` each time a rule unit goes on. The cost sentences left `walls-read` and `walls-write` for room, so the four bounds the group fixed are stated in that rule, where every builder reads them |
| WG1-rules-23 | fixed in part | As the group decided: F1 only to a row that does not deny `reviews`. The `More:` line is handed to `hook-core` (`ORDER.md` 9) |
| WG1-rules-24 | fixed | `ORDER.md` 7, the first accepted limit, in the group's words |
| WG1-tools-2 | needs-a-person | Question 12 of section 5; no option is built |
| WG1-tools-3 | fixed | `obs reset` is not person-only (the user, 2026-11-25). `obs up --adopt` is the Row R1 (WC1-2) |
| WG1-tools-4 | fixed | `preview own next/tests/unit/test_preview_*.py` |
| WG1-tools-5 | fixed | P14 and `preview own next/tests/cross/test_walls_write__preview*.py` (WC1-8, WC1-3) |
| WG1-tools-6 | fixed | Done by the orchestrating session: `--ignore-glob='tests/cross/*'` in `../ORCHESTRATION.md` 3, the two workflow scripts and seam 1's item 0. `ci` CI-F3 and `observe` say it is done |
| WG1-tools-7 | fixed | The three probes are P8-1, P8-8 and P8-14 of section 4 |
| WG1-tools-8 | fixed | P11 with its cross test; the names are in `session-rules` 3.1 and section 4; `observe own next/tests/cross/test_session_rules__observe*.py` |
| WG1-tools-9 | fixed; the "meanwhile" part stays rejected | OBS-2 reworded (WC1-9) |
| WG1-tools-10 | fixed | `ORDER.md` 7 rule 3 for every builder; the hunk of `U/test_observe_event_types.py` for `hook-core` is in `ORDER.md` 9, for wave 2's `paths.txt` |
| WG1-tools-13 | fixed | P15 and `preview own next/tests/cross/test_export__preview*.py` |
| WG1-tools-15 | fixed | `export own next/plugins/vsdd-factory/py/vsdd/export/*`: the plan's first form stands |
| WG1-tools-17 | fixed | Item 5 of seam 1 (WC1-1) |
| WG1-tools-20 | fixed | `paths.txt` has every line the four plans asked for, and their spec files |

## 3. The spec pass

Files no package implements, or that no unit of the wave can reach in time. One round on the trunk
before seam 1 and the units are cut. Each text is given word for word.

1. **`SP/conventions.md`, "Identifiers"** (`catalogue` (f); `cycles`, `AU-S2-04` part 2). After the
   first paragraph, add: "`NNN` is three digits at least: a sequence grows a fourth digit past 999
   and is never full, except where the pattern caps it: the contract number in its group, the story
   number in its epic, `SS-NN`, `CAP-NNN`, `SCR-NNN`."

2. **`SP/tables/callers.toml`** (`gate-guard` GG-2; `observe` D13). The list becomes
   `HUMAN_ONLY = ["decide", "config set", "cycle close", "lock release --force", "init --fresh", "import", "obs up --adopt"]`.
   In the comment, the sentences from "The person-only (HUMAN_ONLY) and governed (GOVERNED)
   subcommand lists are constants of the tool's code" to "neither repeats the lists." become: "The
   person-only (HUMAN_ONLY) and governed (GOVERNED) subcommand lists are constants of the tool's
   code: `HUMAN_ONLY` in `vsdd/rules/gate_guard.py`, `GOVERNED` in `vsdd/rules/merge_guard.py`. They
   change only when the tool's code changes. This file keeps the design's copy; a test holds it
   equal to the code, and it is the copy `test_policy.py` and `tools/check.py` read until they read
   the code."

3. **`SP/topics/state-api.md`** (`records-locks` D2, D8). The sentence "`guidance_locked(project)` is
   true while a cycle is open and no live run holds an amendment; it governs `conventions.md` and
   `review-rules.md`." becomes: "`guidance_locked(project)` is true when `spec_locked(project)` is
   true and a cycle is open; it governs `conventions.md` and `review-rules.md`." After the sentence
   on `spec_locked`, add: "A run holds an amendment for this only while its lock entry, or its
   parent's, is not stale."

4. **`SP/topics/spec-lock.md`** (`records-locks` D1, D8). The first sentence, "`spec_locked(project,
   path)` is true when the file is approved and no live run holds an amendment.", becomes:
   "`spec_locked(project)` is true when the latest `spec` decision is stored as approved and no live
   run holds an amendment; it takes no path. It reads the decision's stored status and not its
   digest: a file changed behind the hook makes the decision read stale and brings the stop back,
   and the set stays locked. A run counts as holding an amendment only while its lock entry, or its
   parent's, is not stale, so a killed amendment run does not leave the set unlocked."

5. **`SP/retired.toml` and `SP/decisions.md`** (`AU-P2-11` parts 2 and 3; `AU-S2-15`). In
   `retired.toml`, delete the entry whose `id` is `"BLUEPRINT.md#11.2"`. In `decisions.md`, add
   `BLUEPRINT.md#11.2` to `sources` and, as the last section, "## Open offers": "Three offers of
   the second pass are still yours to take. (1) Lock liveness by process, not by heartbeat: the run
   lock would record the Claude Code process that holds it and be stale the moment that process is
   gone; take it if probe 29 passes on macOS and Linux with the Bash sandbox on; until you say, the
   heartbeat is the design ([[topic:run-lock]]). (2) No lessons register: what a cycle taught stays
   in the retrospective, and an adopted proposal lands in the two guidance files; if you count a
   separate capped list of one-sentence rules as a capability, it returns as a register, with the
   architect folding adopted lessons into conventions at release. (3) The importer and the spike
   rule were kept as packages of their own; say so if you prefer the importer merged into the
   cutover tooling and the spike rule into the spike workflow."

6. **`SP/topics/artifact-rules.md`** (`catalogue` 3.1 and D6; the file is under no package's
   Implements, so `catalogue` does not own it). In "One registry", after "The registry needs one
   column beyond the hook design's list: `template` (the skeleton file under
   `<plugin>/templates/`).", add: "Its cells are ones a program checks. `id` is a regular expression
   the identifier matches; `mint` is a format ending in `{n}` that renders the next identifier, with
   `{group}` where the row has `group`, a regular expression for the group argument; `dir` is the
   parent directory, derived from the identifier. `frontmatter` holds one entry per allowed key:
   `"str"`, `"bool"`, `"ref:<kind>"`, `"list[str]"` or `"list[ref:<kind>]"`, optional with a final
   `?`; or the list of allowed values, optional when it holds `""`. `format` is `toml`, `json` or
   `raw`, and absent for Markdown with frontmatter: a `toml` or `json` file must parse, and a `raw`
   file is checked for its size only. `max_files` is the number of files of the kind one directory
   holds before `vsdd validate` warns. An `[[item]]` row (`id`, `pattern`, `in`, `mint`) names an
   identified item that a file of kind `in` defines with a heading `## <id>: <title>`. `_outside`
   lists paths under the state directory that are no artifact." In "Flat frontmatter", after the
   first paragraph, add: "For a kind with a `template`, a line of the frontmatter block over 200
   characters, or starting with a space or `-`, is `frontmatter_invalid`."

7. **`SP/platform.md`, item 24** (`export` XF3). The row's state and note become: "Proven on macOS |
   `npx` runs `playwright@1.65.1 pdf` and `@mermaid-js/mermaid-cli@12.2.0`; Linux open". It is
   written when `export`'s trial has run again in its build, not before.

## 4. Probes owed before a unit is cut (round 8)

Round 7 settled items 67 to 72. These are what it left. The orchestrating session runs each before
the unit that waits for it is cut; where none waits, the unit is built on what the plan assumes and
the answer changes it afterwards. No Linux machine is within reach: a Linux leg is recorded as
open, and no unit waits for it.

| # | Probe | Unit that waits | A yes | A no |
|---|---|---|---|---|
| P8-1 | Are `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` substituted in a plugin skill's body? (A typed skill of a scratch plugin holding both; the expanded text read from the transcript. Round 7 proved the first for an agent body only.) | `preview`: cut after the answer | Built as planned | A plan change before the cut: `SKILL.md` must reach the plugin and the data directory another way |
| P8-2 | A `PreToolUse` hook in a plugin's `hooks.json`, declared with `onFailure: "block"`, whose command sleeps past its `timeout`: is the call refused? (Item 71 showed a settings hook with no `onFailure`: cancelled, and the call ran.) | None at the cut. Due before the stack lands: `read-walls`, `write-scopes`, `gate-guard` fail open if not | The row of `SP/topics/hook-failure.md` stands; `session-rules`' limit sentence is narrowed to a hook without `onFailure`; `P3OPS-18` closes without a watchdog | `fix-watchdog` is run and stacked before the landing (`ORDER.md` 8); the limit sentence stays until it lands |
| P8-3 | Does the platform's `Glob`, run from a directory above `.factory/` that `.git/info/exclude` lists, list the state directory's files? (Item 14 covers `Grep`; item 44 a pattern that names `.factory`.) | `walls-read`, which is cut last in any case | One branch in its D5 and D6: such a `Glob` is `ancestor_search` for a row with a state denial | As planned |
| P8-4 | Over 20 or more `SubagentStop`s of Agent-tool dispatches, one whose reply ends after a tool call among them: is `last_assistant_message` always present? | None (`walls-read` D10 falls back to the transcript) | The fallback is rarely used | As built: with both sources empty the stop is refused `final_message_unreadable` and the agent replies again |
| P8-5 | Do Claude Code's auto-memory and plan-mode writes reach `PreToolUse` as `Write` or `Edit` calls, and under which paths? | None (`walls-write` D11's default) | D11 stays | `_platform_path` is removed: the opening outside the project is not needed |
| P8-6 | Which settings files the tested version reads (project `settings.json` and `settings.local.json`, user, `$CLAUDE_CONFIG_DIR`, managed), and whether `disableAllHooks`, `enabledPlugins` set to false or absent, and `env` `VSDD_*` take effect | None (`gate-guard` D6's default) | D6 as planned | D6's file list or keys change, in one function |
| P8-7 | In the default mode, is a hook's `permissionDecision: allow` honoured for `Edit`, `Write`, a `Read` outside the project, and a Bash call of parts joined by `&&` and `\|`? | None (`auto-allow`) | Rows as planned | The rows that cannot work are dropped, and the limit is written in `SP/rules/auto-allow.md` |
| P8-8 | With the Bash sandbox on: may a Bash call listen on loopback, leave a detached child alive, and write the plugin's data directory? Is its `TMPDIR` the hook runner's? Do `npx` with the npm cache and the two browser caches work? | None (`preview`, `export`: built for sessions with the sandbox off) | `doctor` (wave 2) gets rows in `SP/packaging/sandbox-needs.md` | The limit "sandbox off" stays in both spec files |
| P8-9 | The payload `cwd` of a workflow step that passes `isolation: 'worktree'` itself (items 11, 15) | None (`registers-spikes`) | A step-asked spike records its worktree | D15 records `""`, which is stricter |
| P8-10 | Does a clerk step relay a `vsdd idea register` command of tens of KB intact? | None (`registers-ideas`) | As planned | `wf-spike-discover` (wave 3) sends batches |
| P8-11 | Platform items 12 and 16: `PreCompact` inside a step; git in the state worktree within the limit at a real compaction | None (`session-rules`) | As planned | The fallbacks of `SP/platform.md` |
| P8-12 | The ported observability stack live beside the legacy volumes, every `factory-*` panel returning rows (`observe` Q1) | None at the cut. After the build, before the landing | As planned | A fix round in `observe` |
| P8-13 | Is Claude Code 2.1.331 installable with the pinned command, and does its `plugin validate --strict --json` carry `provides.agents`, `.skills`, `.workflows`? One full suite on Python 3.11 and on 3.15 with no global git configuration | None (`ci`) | The validate floor leg runs | The floor leg exits 2 by design; the comparison needs another source |
| P8-14 | Item 24 on Linux (`export` Q2), and the Linux leg of every item above | None: open until a Linux machine is within reach | - | - |

## 5. For the user

Every unit is built on the default; none waits. Settled and not listed: `vsdd obs reset` is not
restricted to a person (2026-11-25).

**Answered by the user on 2026-11-25 ("adopt", to the list with its two recommended changes; decision
D39, `rewrite/spec/decisions-later-2.md`):** question 1 is **yes** (a cycle whose `brief` or `spec`
decision was settled `drop` closes; written into `cycles.md` D6, 1.4 row 3, T14 and its question 1);
question 15 is **yes** (the orchestrating session adds a root `.github/workflows/next.yml` once `ci`
has landed); the other sixteen defaults stand as the table gives them.

| # | Question | Default built | Unit |
|---|---|---|---|
| 1 | May `vsdd cycle close` close a cycle that was never released (one whose brief or spec decision was settled `drop`)? | No (exit 1) | `cycles` |
| 2 | Is a `[paths]` value that detection filled "unset" for an approved toolchain? Detection always fills `paths.source` and `paths.docs`, so an approved toolchain never supplies them | No | `cycles` (cited by `init-detect` D2) |
| 3 | Is a child run (a run under its parent's lock entry) wanted in 1.0, and who calls it first? | Built in the store only; nothing calls it | `records-locks` |
| 4 | Who detects `[release]`, and for which keys? | Not detected | `init-detect` (D10) |
| 5 | May `vsdd new` stamp a skeleton into a class its caller may not `Write`, for example the main session, with its wall on, into `spec-*`? | Yes: any kind | `catalogue` (D5) |
| 6 | What may the main session write outside the project? | Claude Code's own memory (`<config>/projects/<name>/memory/`) and plan (`<config>/plans/`) files only | `walls-write` (D11) |
| 7 | Until `rules-order` builds `@<method>` grants, devops cannot create source or test files in a repo-setup chore story (`method_grant_unread`). Acceptable for that time? | Yes | `walls-write` |
| 8 | The stop check of a scenario reader: is a quote 8 consecutive words of a holdout file, so that a paraphrase passes? And is a stop whose check crashes or times out refused, or only logged? | 8 words; only logged | `walls-read` |
| 9 | Does the default of `../ORDER.md` 9.6 for rules that read shell text (an early block that passes what it cannot read) also hold for `gate-guard`'s Bash checks? | Yes | `gate-guard` |
| 10 | Should `auto-allow` approve any Bash call of a spike runner inside its own worktree? An allow-list cannot decide it | Not built | `auto-allow` |
| 11 | Should scope `core` also approve `commands.lint` and `commands.format_check`? | No: they are approved at `extended` | `auto-allow` |
| 12 | `vsdd obs up --port <service>=<n>`, so that a session can move a busy port? | No option: the port variables are set in the shell that starts Claude Code | `observe` |
| 13 | May the main session add a derived render to `.factory/specs/*/assets/` after the specification is approved? | No | `export` |
| 14 | The export engines are never downloaded by a command: the person runs a printed set-up command once (about 220 MB for PDF, about 700 MB for Mermaid). Acceptable? | As planned | `export` |
| 15 | A root `.github/workflows/next.yml` now? It spends Actions minutes on every push | Not added (it is outside `next/`) | none: the orchestrating session |
| 16 | At cutover step X4: eight required check names, or one aggregate job? | Eight | `ci` |
| 17 | A cool-down period for rejected ideas? | None: rejected and deferred are permanent | `registers-ideas` |
| 18 | A workflow that survives `/clear` (`PR7-3`, item 68): keep its lock and its launch entries across the clear, or refuse it at its next step with a message that names the clear? | As built: the lock is released at every `SessionEnd`, and the run's next step result is refused `run_not_live` | `session-rules` names it; no code in wave 1. Built in wave 2 (`status`) and wave 3 (`origin-verdict`) |

## 6. Sanctioned edits inside the fence

The slice's rules unit is closed and committed on the trunk, and no slice unit still to come writes
under `next/tests/hooks/` or `py/vsdd/rules/`. So two changes to fenced test files are given as
named hunks; the production files of the three built rules stay fenced.

- **Seam 1**: `next/tests/hooks/test_caller.py`, `fixture_cases/probe.toml`,
  `payloads/PreToolUse/bash-vsdd.json` (fenced with `H/caller.py`) and `test_liveness.py`
  (`session-rules`' file, built on seam 1's version). Reason: they send `vsdd survey` and `vsdd
  gate --run <id>` through the registered rules as callers the wall table does not grant those
  words, so with `gate-guard`'s row they fail, in every rule unit's own check. A rule unit cannot
  make the change: the files are not its own, and four units would make it four times. It belongs
  below all of them.
- **`walls-write`**: `next/tests/hooks/cases/tests-first.toml`, one key in one case's `set`. Reason:
  the case writes a test file as the implementer, whose row does not hold `tests`, so
  `write-scopes` blocks it and the fenced `test_rule_tables.py` turns red in `walls-write`'s own
  check. The verifier's row writes `tests`, and what the case proves of `tests-first` is unchanged.

## 7. What changed in `../ORDER.md`

Only what waits for what. No unit changed its wave.

| Unit | Change |
|---|---|
| `walls-read` | Still wave 1; now After `session-rules`, `walls-write` and `gate-guard`, cut from the stack's top and not from seam 1. Section 3 (the wave table's row for wave 1), section 4 (the wave 1 paragraph), section 6 (the row "The four rule units" is two rows: three units by Promise, `walls-read` After) and 9.5 item 2 (the launch order) |

## 8. Left for the orchestrating session

1. The spec pass (section 3), then seam 1 with the six items of `ORDER.md` 3, then the cuts.
2. Round 8 (section 4): P8-1 before `preview` is cut, P8-2 before the stack lands.
3. The questions of section 5, put to the user.
4. `rewrite/findings/triage/widen-wave1.json`: add `D36-15` (`auto-allow`) and `D36-19`
   (`walls-write`). `widen-wave2.json` from this close's return. The findings with no package
   (`S4B-delivery-1`, `S4B-delivery-2`, `S4R-delivery-C1-1`, `S4R-delivery-C1-2`,
   `user-answers-1125b-C2-1`) and `P3BLD-24`, whose remainder is the generation of the briefs, are
   returned under `needs_owner`.
5. `../SHARED-FILES.md`, the row of `H/shell.py`: the sentence of `ORDER.md` 7 (WG1-rules-20). The
   row "Exact paths" could also say that a test file three units change (`U/test_policy.py`) has
   its places named in the wave's `ORDER.md`.
6. Wave 2's planners read `ORDER.md` 9 with their triage file: it holds what the wave 1 plans hand
   on and no ledger entry carries yet.
7. In `paths.txt` a unit's spec files are `hunk` lines, not `own`, so that `unit.sh slip` does not
   report the orchestrating session's own spec edits. Seven spec files the wave's units edit are
   modified and uncommitted in the main checkout today (`commands/survey.md`,
   `rules/{auto-allow,lifecycle-log,write-scopes}.md`,
   `topics/{caller-identity,hook-failure,rule-model}.md`): a unit cut before they are committed
   does not see them, and meets them as a conflict at its replay.
