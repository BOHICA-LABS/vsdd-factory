# Unit plan: `wf-spike-discover` (wave 3, workflows group)

Packages W1 (`spike`) and W10 (`discover`); briefs `rewrite/spec/packages/{W1,W10}.md`. Spec (`SP` =
`rewrite/spec`): `SP/workflows/{spike,discover}.md`; `SP/topics/{spikes,named-spikes,prelude-run-spike,
workflow-shape,workflow-arguments}.md`; `SP/commands/{spike-open,spike-record,spike-close,discover-collect,
idea-register}.md`; `SP/packaging/tests-workflows.md`. Base: trunk `8e1bbf81`.

**Planned against code** at the base: `PRE` = `next/workflow-lib/prelude.js`, `SJ` = `WF/story.js`, `TW/`,
`tools/build.py`, `S/{spikes,cmd_spike,registers,cmd_idea,steps}.py`. **Planned against promises,** not on
the trunk (`W2` = `rewrite/plans/widen/wave-2`): the units of 4.2, and `prelude` of this wave (its 3.1,
3.2; P1, P2 and P5 of `RW` = `RESOLUTIONS-workflows.md` here); step 1 of section 8 holds them against
what was built.

Paths as `../ORDER.md`. Tests: `sp::x`, `di::x` are the tests titled `x` in `TW/{spike,discover}.test.mjs`;
`ls::x`, `ld::x` are `T/lint/test_{spike,discover}_workflow.py::test_x`; `rp::x` is
`U/test_wf_spike_discover_replay.py::test_x`.

## 1. Scope

**1.1 Built by this unit.** `WF/spike.js` and `WF/discover.js`, each with a scenario module, node tests and
a lint file; one replay test that runs the commands the scripts dictate through the real tool and hook
runner; section 2's spec sentences.

**1.2 Already there.** Nothing of W1 or W10. `SJ` is the model of a script's head: the survey asked twice
on a lost answer and classified before it is adopted, the tier check, the not-on-path sentence, the close
asked twice.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| `runSpike()` without `--step` and in its named form; the universal profile; the missing-tool names | `prelude` (3): RW P2, P1, P5 | The unit is cut After `prelude` (facts 1, 2) |
| An attached runner's work in the named worktree (WSD-1) | `spike-walled` D10 (3): After | In the base at the cut; `rp::second_session` holds it |
| An asker that may read `holdout`; a hub (`repo`) | `spike-walled` (3); `hub-state` (4) | The tool's refusal is the `blocked` reason (`sp::refused`, `sp::repo`) |
| Universal tests 14, 15; the scheduled scan's recipe; the real platform | `origin-report`, `e2e-smoke` (4); `docs-user` (7) | `sp::refused_survey`, `di::refused_survey`; row 5 |

**1.4 Ordinary use.** Through the harness on the shipped file; `rp` tests go through `bin/vsdd` and the
hook runner.

| # | Must work (the file that leads there) | Tests |
|---|---|---|
| 1 | `/vsdd-factory:spike <question>`; `{question, kind?, ref?}` (`SP/workflows/spike.md`) | `sp::quick`, `sp::forms`, `rp::quick` |
| 2 | `spike open <name> -- <mission>`; `{open, question}`; again in a later session (`named-spikes.md`) | `sp::open`, `rp::named`, `rp::second_session` |
| 3 | `spike close <name>`; `{close}` | `sp::close`, `rp::close` |
| 4 | A question the ledger already answers; a spike past a limit; a spike beside a held run lock | `sp::cached`, `sp::refused`, `rp::quick` |
| 5 | `/vsdd-factory:discover` with no argument, with and without `[[discover.source]]` | `di::scan`, `di::lanes`, `rp::scan` |
| 6 | `discover mode=assess ID-007`, `mode=assess brief`, a request text; the object forms | `di::assess`, `rp::assess_fixture`, `rp::assess_idea` |
| 7 | The same command after a kill; a step of `discover` that returns `needs_spike` | `di::resume`, `rp::scan_again`, `di::spike_inside` |
| 8 | Free text with quotes, `$`, `;`, `(`, `*`, `!`, a newline, `é`; a `key=value` word the workflow does not own | `sp::encoded`, `di::encoded` |
| R1 | Refused: no question; `open <name>` with no mission; `open` with `close`; a bad name, `kind` or `mode`; `mode=scan` with a subject; `mode=assess` with none: `blocked`, M1 to M5, no agent | `sp::usage`, `di::usage` |
| R2 | Refused: a refused survey, an unmet precondition, a project not set up: `blocked` after that one step, with the reason and the survey's `next` | `sp::refused_survey`, `di::refused_survey`, `rp::no_project` |
| R3 | Refused: `close` of a name that is not open: `blocked`, M6 | `sp::close_unopened`, `rp::close_unopened` |

**The corpus.** No shell text is read; six entries are added (section 2).

## 2. Files

**New.** `WF/spike.js`, `WF/discover.js`: `meta`, then the body; `tools/build.py` inserts the stamped
region. The hand-written text is ASCII and clear of fact 4's pattern, strings and comments included.
`TW/{spike,discover}_scenario.mjs` (each as RW P1),
`TW/{spike,discover}.test.mjs`, `T/lint/test_{spike,discover}_workflow.py`,
`U/test_wf_spike_discover_replay.py`; `X/test_survey_upkeep__wf_spike_discover.py` (WSD-4).

**Extended.** `TH/cases/ordinary-commands.toml` (additive): six `[[entry]]` rows `wf-spike-discover-1` to
`-6`, caller `vsdd-factory:clerk`, `where = "root"`: the six clerk commands of 3.1 and 3.2 as `vsdd -C
{root} ...`, with `--question-uri cold%20start%20of%20uv`, `--run r-1`, and one `--idea-uri`, `enc()` of
`{"title":"A","summary":"s","score":6.13}`. One the base blocks is reported with the rule's tag, not
added. **Another unit's file, a hunk of `paths.txt`:** `P/methods/discovery.md`
(`agents-analysis`), in its Result, the sentence of RW S6: without it universal test 6 fails for
`discover.js`.

**Generated.** The stamped region of both scripts and `H/workflow-scripts.toml`, by `tools/build.py`.

**Spec files.** `SP/workflows/spike.md`: D1, D2 and D5 in a sentence each, M2, and D3 with "Closing a
name that is not open opens and closes an empty entry; the result is `blocked` and says so".
`SP/workflows/discover.md`: D6 to D10 in a sentence each, and 3.2's step names. Another owner's file: a
finding (6).

**Not touched.** `PRE`, `TW/harness.mjs`, `TW/universal.test.mjs`, the toys, `tools/build.py` (`prelude`);
`SJ`, `TW/story*` (`story-rest`); `S/`, `H/`, `R/`, `P/agents/`, `P/schemas/`, `E/`; `P/methods/` but that
hunk. No statement of story-path code changes.

**Test support.** Node: `harness.mjs` as built. `rp`: `U/survey_plan_project.py`,
`U/test_registers_{spikes,ideas}_support.py`, `story_ready.write_caller`, `run_vsdd`,
`TH/runner_helpers.run_hook`, `TH/test_spike_bounds_support.py`; one project path holds a space and `é`.

## 3. Interfaces this unit provides

**3.1 `vsdd-factory:spike`.** `parseArgs(args, 'question', ['kind', 'ref', 'repo'])`; an object may hold
`open` or `close`. Text grammar, `NAME` = `^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$`: `open NAME -- <mission>` and
`open NAME` are row O; `close NAME` row C; any other text is the question (row Q), "open telemetry overhead"
too. `kind` is `experiment` or `research`, handed on as `method_hint` "an experiment" or "desk research".

| Row | Calls, in order (`<dir>` = `RUN.dir`) |
|---|---|
| Q | `vsdd survey spike --question-uri <enc(question)>[ --repo <safe(repo)>] --json`; `runSpike({question, why_blocking: 'A person asked.', method_hint, ref}, '', 'Spike')`; the close |
| O | `vsdd survey spike --subject <name> --question-uri <enc(mission)> ...`; `runSpike(.., {name, mode: 'open'})`; the close |
| C | The same survey with the question `close <name>`; `runSpike(.., {name, mode: 'close'})`; the close |
| close | `vsdd checkpoint spike --run <id>[ --outcome failed] --json`, `S_CLOSE`, asked again when silent |

O and C go through the prelude's named form (RW P2: its tier, isolation, label and counts, and the
schema, O `{...S_SPIKE_FINDING, required: ['answer']}` (D4), C `S_SPIKE_FINDING`); the
script holds no `agent(` and names no tier. The prompt's text has its home here:

1. `Method: spike. Read <root>/methods/spike.md first.`
2. O: `Named spike <name>. Mission, or what to do in this session: <mission>`. C: `Close the named spike
   <name>.`
3. `First run: vsdd -C <dir> spike open --name <name> --run <id>[ --ref <safe(ref)>] --json`
4. "If it refuses, return its finding (verdict "refused") and do nothing else."
5. O: one bounded increment in the worktree the reply names, its `.spike/STATE.md` and `.spike/TASKS.md`
   kept current; the ledger's state as `answer` and the next action as `follow_up` in a JSON file in the
   temporary directory; `vsdd -C <dir> spike record --id <ledger_id> --json-file <that file> --increment`.
6. C: "If its state is "opened", no spike of that name was open and this call opened an empty one: close it
   with the command below and a finding whose verdict is "refused" and whose answer is" M6; else the final
   finding from the reply's entry and its worktree's two ledger files, then `vsdd -C <dir> spike close
   --name <name> --json-file <that file>`. Either returns what it recorded.

Result: one function, `result(status, why, more)`, on every path: `workflow`, `subject` (the name, or
`""`), `status`, `summary` (600 at most), `progress` (boolean), `decisions` (array), `next` (`{kind: ''}`
until a survey or a checkpoint gave one), `finding` (object or null), `counts` (`{agents, spikes}`).

| Path | `status` | `finding` |
|---|---|---|
| R1 (no agent); the survey refused, unmet, silent twice or `vsdd_not_on_path`, no run id | `blocked`; `next` the survey's | null |
| A survey not `ok` with a run id; an unknown limit key; a throw. `tier_override` neither null nor `{model, effort}` | `failed`, `--outcome failed`. `blocked`, closed | null |
| A finding, `cached` or not; an increment | `done`; `<verdict>[ (from the ledger)]: <answer>`, for O `Named spike <name>: <answer> Next: <follow_up>` | as returned |
| Verdict `refused`. The runner returned nothing (`null`; row Q: a finding with no `ledger_id`) | `blocked`, its `answer`. `failed`, `--outcome failed` | as returned |
| The checkpoint silent twice | unchanged; the summary gains "The checkpoint did not answer for run <id>." | unchanged |

**3.2 `vsdd-factory:discover`.** `parseArgs(args, 'subject', ['mode', 'repo'])`. Every step but a relay
goes through `step()`, its subject the survey's:

| Step name | Agent, method, `data` | Runs |
|---|---|---|
| `survey` | clerk: `vsdd survey discover[ --subject ID-<n> \| --subject brief \| --request-uri <enc(text)>][ --repo ..] --json`, `S_SURVEY` | always |
| `collect` (scan) | clerk: `vsdd discover collect --json`, `OUT_COLLECT` | always |
| `research-<lane>`: `market`, `competitors`; `feedback`, `usage` | researcher; `market-intel`; `discovery`, with the paths `collect` stored | D7; in `parallel`; unless in `done` |
| `synthesize` (scan) | researcher, `discovery`, `DATA_CANDIDATES`; the research directory, `frame.ideas_dir` | always |
| `score-product-owner`, `score-architect`, `score-adversary` | that agent, `score-ideas`, `S_SCORE_DATA`; the ideas inline, `[{key: 'C<i>', title, summary}]` | always, in `parallel` |
| `register` | clerk: `vsdd idea register --idea-uri <enc(JSON {title, summary, score})> ... --json`, best score first, `OUT_REGISTER` | always |
| `brief-<ID>` | researcher, `discovery`; the idea's file, slug `idea-<ID>` | D10; unless in `done` |
| `research`, `synthesize` (assess) | researcher, `market-intel`; the subject's file or the text; for a text "add a draft brief to the report"; "Begin your summary with the recommendation." | unless in `done` |
| `close`, `close-2` | 3.1's close, with `checkpoint discover` | always |

`OUT_COLLECT`, `OUT_REGISTER`, `DATA_CANDIDATES` are literals of the script (D11): the keys of
`commands/discover-collect.md` and `idea-register.md`, all required, and `{candidates: array, maxItems 12,
of {title: string, maxLength 150; summary: string, maxLength 600}}`.

Result: `result(status, why, more)` with 3.1's keys, `ideas` (`[{id, title, outcome, score}]`, `[]` until
`register` answered) in place of `finding`. R1 and a refused survey are as 3.1. Every path that reached the
close has the checkpoint's `status` (`failed` when it was silent twice) and, when its `ok` is false, its
`error` after the summary. Summaries: a step not `done`, or `collect` or `register` not `ok` (5.1): its
summary or `error`, the close asked with `--outcome failed` when the step failed. No candidate: "The scan
found no candidate idea." A complete scan: "<r> registered, <d> duplicate, <c> in cool-down; <b>
brief(s)." and what was left out. A complete assessment: the `synthesize` step's summary.

**3.3 Messages that say what to do** (`sp::remedies`, `di::remedies` run each command a message names as
far as the survey). M1 "Give one question: /vsdd-factory:spike <question>; or a named spike:
/vsdd-factory:spike open <name> -- <mission>, /vsdd-factory:spike close <name>." M2 "A named spike needs
its mission, or what to do in this session: /vsdd-factory:spike open <name> -- <mission>." M3 ""<name>" is
not a spike name: a letter or digit, then up to 47 letters, digits, "_" or "-"." M4 "<key> is
"<a>" or "<b>", not "<value>"." M5 "A scan takes no subject: /vsdd-factory:discover. An assessment takes
one: /vsdd-factory:discover mode=assess <idea id | brief | request text>." M6 "no named spike <name> was
open; the empty one this call opened is closed".

**3.4 The dump.** `node tests/workflows/{spike,discover}_scenario.mjs dump <name>` prints `{args, result,
calls}`, each call with its agent type, its result and the `vsdd` commands of its prompt in order.
**Changed promises:** none.

## 4. Interfaces this unit needs

**4.1 In the code at the base.** `PRE`: `step`, `relay(name, subject, command, schema, phaseTitle)`,
`parseArgs`, `enc`, `safe`, `applyLimits`, and as `prelude` builds them `runSpike(req, stepKey,
phaseTitle, named)`, `notOnPath`, `NOT_ON_PATH_SUMMARY`; `SJ`'s head. `spikes._run_asker`:
`--run` with no `--step` needs a run whose `workflow` is `spike` and whose `request` is not empty, to
attach too. `spikes.spike_entry` finds an entry by `entry["agent"] == agent_id`, else by the working
directory. `dispatch._needs_check`: "... run /vsdd-factory:setup". `steps.step_key`: an empty subject is
`_`, so `discover//research-market.1` is a key.

**4.2 Seams.** Wave 2, in the base at the cut, each through its real code in `rp`.

| | Promise | A difference as built |
|---|---|---|
| A1 | `W2/survey-plan.md` 3.1, D11: `survey spike [--subject <name>] --question-uri <t>` opens a run with no lock, the text its `request` | Returned: `spike open --run` answers `no_asker` |
| A2 | 3.2: `checkpoint spike --run <id>` answers `ok` true and ends the run; its `status` is not read (D2) | `ok` false after a recorded finding: WSD-4 |
| A3 | 3.1: `survey discover` bare (scan), `--subject ID-<n>`, `--subject brief`, `--request-uri <t>`; `config.frame.{sources, ideas_dir}`, `ideas_dir` absolute | 3.2's options follow the code |
| A4 | D1, D8: `done` holds step names; a scan closes on `register` (decision `ideas`), an assessment on `synthesize` (`open_brief`) | `register` is a clerk relay and leaves no step record (`SP/rules/step-results.md`, 1): a rule that needs one never closes a scan. `rp::scan` shows it: WSD-4 |
| A5 | `W2/spike-bounds.md` 5.2, `W2/ORDER.md` P15: a runner with an entry works in its worktree; with none it may run `spike open` and `spike close`, write in `tmp`, read its method | `rp::named`, `rp::close` name the block |
| A6 | `W2/agents-analysis.md` 3.3: `spike.md` holds each command of 3.1; `discovery.md`, `market-intel.md`. `W2/agents-product.md` 3.4: `score-ideas.md`. The five agent files list their methods | Universal test 6 names the file |
| A7 | `W2/schemas.md` 3.1: `S_SCORE_DATA`. `W2/origin-manifest.md` U3: the build lists both scripts | `tools/build.py --check` |
| A8 | `survey-upkeep` 3.5 (this wave, no After): `worktrees.create_spike(root, name, branch, base) -> Path` | Absent at the cut: `spike open --name` answers the worktree remedy, which the run relays (`rp::named`) |

Of this wave. **`prelude`: After** (RW 4). RW P2: `runSpike` omits ` --step <key>` for an empty key
and builds the named form. RW P1: the profile by which universal tests 1 to 13 run on both scripts.
RW P5: the missing-tool names. **`origin-verdict`:** its list of run commands holds `idea register`
and `discover collect`, which take no `--run`. **`spike-walled`: After** (D10; RW S3):
`rp::second_session` holds that the attached agent writes in the named worktree and records its
increment.

**4.3 One home for each fact.** Read, not retyped: the tiers; the finding's shape; a named spike's
worktree (the reply names it); the input paths (`collect`'s answer); `frame.ideas_dir`. Typed in a script
and tied by a test: `NAME` to `spikes.NAME_RE.pattern` (`ls::name_grammar`); `OUT_COLLECT`, `OUT_REGISTER`
to the keys the two commands print (`ld::relay_literals`); the brief's path and the research directory to
the registry's globs (`ld::paths`); the seven dimensions to the role lines of `score-ideas.md`
(`ld::dimensions`). New shared names: none.

**4.4 Facts about tools** (a copy of `next/` at the base under `mktemp -d`).
1. Under the story's arguments `{story: 'S-1.01', request: 'r'}` a `spike.js` answers R1, and the base's
   universal tests 4 to 6 fail; with `question: 'q'`, and stand-ins for A6's files, all 28 passed with
   both scripts: hence RW P1's profile.
2. At the base `runSpike(req, '', ..)` dictates `spike open --run r1 --step  --ref integration --json`;
   `argparse` answers "argument --step: expected one argument", exit 2.
3. `Math.exp(7 * Math.log(6) / 7)` is `5.999999999999998`: a mean is rounded before it is compared.
4. Universal test 1 refuses `/(^|\W)(require|process|fetch|module)\s*(\.|\()/` outside the stamped region.

## 5. Design decisions

- **D1.** Every call of `spike` runs the survey, `close` with the question `close <name>`: the run id,
  the directories and the tier come from nowhere else.
- **D2.** The status of `spike` is the finding's: a cached or refused finding leaves nothing of the run on
  disk (`spike-open.md`) for a tool to decide from.
- **D3.** The close step attaches first: `spike open` is the first command from every entrance, a runner
  with no entry may read only its method, and the reply holds the entry. The tool has no attach that
  never creates, hence R3 (WSD-2).
- **D4.** An increment's schema is `S_SPIKE_FINDING` with `required` cut to `answer`, as `spike-record.md`
  has it; a refusal still returns `verdict`.
- **D5.** The text grammar is closed and the mission required: `spike open` refuses a run with no
  question, and a first call's mission is the ledger's question.
- **D6.** `mode` is `assess` with a subject, else `scan`. A subject is an idea id (`^ID-\d+$`), the brief
  (`brief`, or a path ending `brief.md`), or a text.
- **D7. Lanes.** `market` and `competitors` always run. A stored input goes to the lane its source's name
  begins with (`usage`, `market`, `competitors`, then `.`, `_`, `-` or the end), else to `feedback`;
  `feedback` and `usage` run only with an input (question 1).
- **D8.** A stage whose result travels in the script (`synthesize`, the scores) runs in every run that
  reaches it; one whose result is a file is skipped when in `done`. `collect` and `register` repeat
  safely: a day's file is replaced, a registered idea is a `duplicate`.
- **D9.** The score is the geometric mean of the seven values, rounded to two decimals before it is
  compared or sent. A value absent, no number or outside 1 to 10: the idea is not registered, and named.
- **D10.** A brief for each row of `register` with `status` `proposed`, a score above 6 and no
  `brief-<ID>` in `done`: an undecided duplicate too. Constants (question 2).
- **D11.** Three shapes have no schema file among the design's 51: literals not named `S_*` (WSD-3).
- **D12.** The head is written after `SJ`'s: a script cannot import (WSD-5). The two missing-tool
  names are the prelude's (RW P5).

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `question` no string; `open` a number; a name with a space, `é`, `*`, `../x` | R1 | `sp::usage` |
| The survey silent twice; `vsdd_not_on_path`; exit 2 (a text over the tool's cap, `--repo`) | `blocked`, its error, no close | `sp::lost_survey`, `sp::repo` |
| `tier_override` absent or misshapen; an unknown limit key | `blocked`; `failed` | `sp::tier`, `di::tier` |
| `config.frame` or `ideas_dir` absent | scan: the two desk lanes; an idea subject: `blocked`, "the survey gave no ideas_dir" | `di::no_frame` |
| `collect`: `failed`; `nothing_configured`; any other answer not `ok` | the stored files read, the failed sources named; no input; `blocked` with `error` | `di::collect` |
| A lane or a brief step not `done`; every lane | named in the summary; the run stops at the close | `di::lanes_lost`, `di::briefs` |
| No candidate; one with an empty title | no `score`, no `register`; dropped and counted | `di::candidates` |
| A scorer not `done`; a value missing or out of range; no idea scored | the run stops; D9; `blocked` | `di::scores` |
| `register` not `ok`, or fewer rows than candidates; an `id` that fails `safe()` | `blocked` with `error`; no brief, named | `di::register` |
| The runner dead; the checkpoint silent twice; a throw after the survey (the one `catch`) | 3.1; 3.2; `failed`, closed, its first 300 characters in the summary | `sp::dead`, `sp::lost_close`, `di::lost_close`, `sp::throws`, `di::throws` |

**5.2 Kill points and shared state.** The scripts write nothing; no record has two writers here. Killed
after the survey: the session's next survey of that workflow and subject re-enters the lock-free run or
ends it (`survey-plan` D11; `rp::quick` runs twice). A scan killed after `register`: D8, D10
(`rp::scan_again`). A named open killed before its increment attaches next time.

**5.3 Destructive actions.** None: nothing is deleted or overwritten; R3 creates.

**5.4 Text the unit reads but does not control.** All closed.

1. The typed argument text chooses the row: an early routing; `spike open` judges the name, the survey
   the subject. Grammar: 3.1, D6. Everything else is a question or a request text, through `enc()`
   (`sp::usage`, `sp::encoded`, `di::usage`).
2. `data.candidates` and `data.scores` choose what is registered. Measured by `idea register`, which
   validates every candidate, and by the person's `ideas` decision. Grammar: `DATA_CANDIDATES`,
   `S_SCORE_DATA`, the seven names; anything else is not registered, and named.
3. Relayed JSON: the run id and directories as `SJ` takes them; an idea's `id` through `safe()`.

## 6. Findings

- **`P3SEAM-18`.** Parts 1 to 3 are built at the base (`steps.step_key`; `--id` in
  `cmd_spike._configure_record`; `spikes._run_asker`). Part 4a, `runSpike()` with no `--step`: `prelude`.
  Part 4b, the workflow calls it with no key: `sp::quick`. Outcome: `fixed` (4a is in the base). `P3REQ-11` is
  `prelude`'s; its W1 part is 4b.
- Written here. **WSD-1** (major; S6, H8) is built by `spike-walled` D10 and not written here.
  **WSD-2** (minor; S6): an attach that never creates. **WSD-3** (minor; C1): schema files for D11's
  three shapes. **WSD-4** (S3; RW S1f): the close rules of `spike` and of a scan read the disk, not a
  step record no step leaves; `survey-upkeep` builds them (`ORDER.md` 6.1), and section 2's cross
  test holds a scan closed on `ideas` and a spike checkpoint `ok`. **WSD-5** (minor; B4a): what is left of a script's head after RW P5 is still a copy.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `sp::quick`, `sp::forms`, `sp::encoded` | Row Q: three calls; the runner isolated, on its tier; its open command exactly `vsdd -C /proj spike open --run r1 --ref integration --json`; text and object alike; `kind`, `ref`; universal test 11's text one token that decodes back; `timeout=30` stays | Pass a step key; drop `enc()` |
| `sp::open`, `sp::close`, `sp::close_unopened` | Rows O, C, R3: the commands, the schemas, `--ref` only when given, M6 | `S_SPIKE_FINDING` for O |
| `sp::usage`, `di::usage`, `sp::remedies`, `di::remedies` | R1, each beside its accepted form; "open telemetry overhead" is a question; M1 to M5 | `open x` as a question |
| `sp::cached`, `sp::refused`, `sp::dead`, `sp::keys`, `di::keys` | 3.1, 3.2: status, keys and types on every path, against the workflow-result schema | `done` for `refused` |
| `sp::refused_survey`, `di::refused_survey`, and the tests 5.1 names | R2: one clerk call, `next` passed on. 5.1, each beside its accepted case | A step after a refusal; register an unscored idea |
| `di::scan`, `di::assess`, `di::encoded`, `di::spike_inside` | 3.2: names, agents, methods, tiers, order, the register command; D6's subjects; `--step discover//research-market.1` | Score with the researcher; `--subject` for a text |
| `di::lanes` | D7 by hand: no source, 2 lanes; `usage-posthog` is `usage`; `usagex` is `feedback`; `market.csv` feeds `market`; a failed source feeds none | Match by `startsWith` |
| `di::mean` | D9 by hand: seven 4s give 4; seven 6s 6; 9,9,9,4,4,9,9 gives 7.14; six 1s and a 10 give 1.39; six values, a 0 or an 11: not registered | Compare unrounded; average |
| `di::briefs`, `di::resume` | D10: 6.00 none; 6.13 one; `cooldown` none; a `duplicate` still `proposed` one; in `done` none. D8 | `>=`; skip `synthesize` when in `done` |
| `ls::node`, `ld::node`, `ls::method_commands`, and the tests 4.3 names | Each node suite under pytest; 4.3's ties; every `spike` subcommand and option of the named prompts is in `methods/spike.md` | Change one side |
| `rp::quick`, `rp::no_project` | A1, A2: the dumped commands through `bin/vsdd`, the runner's through `run_hook` with the `spike-bounds` row and the launcher; beside a held lock; twice. A bare repository: the setup line | `--subject` on a quick spike |
| `rp::named`, `rp::second_session`, `rp::close`, `rp::close_unopened` | A5, A8: create (without `create_spike`: the remedy relayed, then its command run), increment; a second agent's `spike open --name` attaches: the same entry, no second worktree; its write there and its `record --increment` pass, their blocked twins first (`ORDER.md` 6.4); close | Create on the second open |
| `rp::scan`, `rp::scan_again`, `rp::assess_fixture`, `rp::assess_idea` | A3, A4: step results stored as the hook stores them, then the checkpoint: decision `ideas`; no idea twice. The spec's fixture: assess the brief, approve it, `survey spec` sees an open cycle. An idea with no `brief.md`: the answer as returned | Relay `register` before `score` |

Every scenario runs through `contract(run)`: a call's agent, method and tier are its row's, and their
files exist. Universal tests 1 to 13 run on both scripts by profile (RW P1). The environment: the
template's and `ORDER.md` 6.4.

## 8. Order of work, and what the builder returns

Before starting: the units of 4.2 (but A8's), `prelude` and `spike-walled` in the base. 1. Read `S/surveys/{spike,discover}.py`,
`R/spike_bounds.py`, A6's four methods and `PRE`'s `runSpike` against 4.2; a difference is returned, not
built around. 2. `spike.js`, `tools/build.py`, its scenario module and tests, `ls`. 3. The same for
`discover.js`. 4. `rp`. 5. The corpus entries; the spec files and `python3 -B rewrite/tools/spec_lint.py`.
While working: `node --test tests/workflows/{spike,discover,universal}.test.mjs` and `uv run --no-sync
pytest tests/lint/test_{spike,discover}_workflow.py tests/unit/test_wf_spike_discover_replay.py -q`; once,
the whole suite with `--ignore-glob='tests/cross/*'`, `tools/build.py --check`, `tools/check.py static`, and
the plugin's size against L-SIZE. Return: the template's seven items, and each row of 4.2 as found.

**Open questions.**
1. The user: which research lanes are "configured"? Built: D7. Another answer is a key under `[discover]`
   and a field of the survey's frame.
2. The user: the brief threshold (above 6 of 10), 12 candidates, 600 characters a summary: constants;
   and three schema files beyond the design's 51 (WSD-3), where D11 is built.
3. Probe P10-10: typed `spike open x -- a "b"` reaches `args` whole (item 31 left `--` and quotes
   untested). Yes: as built. No: D5's separator changes, the grammar only.
