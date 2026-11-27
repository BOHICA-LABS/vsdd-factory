# Wave 3 plan: `flags-story` (package F2)

Brief `SP/packages/F2.md` (`SP` = `rewrite/spec`). Spec: `SP/tables/flag-story-checks.toml` (`TAB`),
the header of `SP/tables/flag-checks.toml`, `SP/config/flags.md`, `SP/topics/flag-lifecycle.md`,
`SP/rules/secrets.md`. Base: trunk `8e1bbf81`, **planned against its code** where section 4
says "at the base". **Against promises, not code** (wave 2, not landed; corrected at the cut): `../wave-2/flags-core.md` 3.2 to 3.5;
`baseline.md` 3.3, 3.5, h1 to h5; `rules-secrets.md` 3.1, 3.2, D13; `verdicts-rest.md` 3.3;
`jobs-rest.md` 1.3.

Paths as `../ORDER.md`. `SCK` = `V/flags/story_checks.py`; `ST`, `RC`, `SC` =
`V/flags/{settings,records,scanner}.py`; `GL` = `G/gatelib.py`; `VD` = `S/verdicts.py`; `SEC` =
`R/secrets.py`; `<x>::<n>` = `test_<n>` in `U/test_flags_story_<x>.py` (`sec`:
`TH/test_flags_story_secrets.py`). "On": `ST.state(config) == "on"`. `k`: `RC.encoded_form(key)`.
`RS` = `RESOLUTIONS-state.md` here.

## 1. Scope

**1.1 Built.** `SCK`: the nine rows of `TAB` in their story forms, one module. Its use in the red
gate, the re-freeze and the green gate; F-KEY at every command a job starts and in `env start`;
F-ITEMS in the verdict, the story unit and the green result; `secrets` reading `flags.key_env`;
the rules of `D31-9` and `D31-11`; two schema descriptions.

**1.2 Already there.** Nothing of F2; sections 2 and 4 name what it extends.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The `flags` check of the three jobs; the flags set, in the product's job record; `on` with "the cycle has closed" (FC-2) | `flags-jobs` (4), with 3.1's primitives | No job names `flags`; the product log's line (`env::log_line`); `turned_on` (D8) |
| The script's side of F-ITEMS, `D31-8`'s scenario; what each item asks | `story-rest` (3), N1; `flags-duties` (6) | The verdict stays open; `story deliver` refuses "no converged review verdict" (`item::refused_meanwhile`) |
| Pull request, release packet | `flags-lifecycle` (5) | The record holds `metrics.flags` |

**1.4 Ordinary use.** Each row through `P/bin/vsdd` in a project of `U/flags_story_project.py`,
flags on unless it says otherwise.

| # | Must work | Test |
|---|---|---|
| O1 | `gate red` (`P/methods/failing-tests.md`), behind a flag; `--refreeze` after a moved test got its name back; a `withdraw` story | `red::behind_passes`, `::refreeze_back`, `::withdraw` |
| O2 | `gate green` (`tdd.md`), the owning story | `grn::owner_passes` |
| O3 | The gates with flags off or requested: as at the base | `grn::off_unchanged`; `U/test_gate_*.py` unchanged |
| O4 | `env start --subject <story>`, `--subject W-01`; any configured command of a job | `env::story`, `::wave`; `key::command_env` |
| O5 | A reviewer marks `flag-off:<key>` `checked`; unit and green result carry the items | `item::converges`, `::unit`, `::result` |
| O6 | The corpus, flags on and `key_env` set; the block's remedy | `sec::corpus`, `::remedy` |
| | **Refused** | |
| R1 | Each clause of 3.2, beside the same input accepted; each row of 5.1 | `<x>::clauses`; there |
| R2 | A flag item `not_checkable`, or not named: not converged, delivery refused | `item::strict`, `::refused_meanwhile` |
| R3 | Bash naming `$KEY` or `${KEY}`, any caller. The corpus entry `rules-secrets-6` (`[ -n "$API_KEY" ] && echo set`) once `key_env` names `API_KEY` | `sec::named` |

## 2. Files

**New.** `SCK`; `U/flags_story_project.py`;
`U/test_flags_story_{tok,red,grn,on,scan,def,key,item,env}.py`; `TH/test_flags_story_secrets.py`;
`X/test_story_rest__flags_story.py`;
`U/fixtures/schemas/story-unit/valid_review-items.json`, `.../evidence-record/valid_flags.json`.

**Extended**, each a hunk asked for `paths.txt`: insertions, but for the one statement marked.
- `GL` (`../ORDER.md`'s wrappers hold no code). New at the end:
  `_flag_gate(ctx, spec, report_rel, outputs)`, `_flag_suite`, `_flag_cached`. Inserted, under
  `if flags is not None`. `measure`, `_measured`, after `cached = _cached(...)`: `cached =
  _flag_cached(root, spec, gate, cached, since)`. `_red`, after `counted = _new_cases(...)`: the
  gate, `early = flags.red(...)`, `if early is not None: return early`, `counted =
  flags.counted`; before `record = {`: `failures.extend(flags.failures)`; before the `return`:
  `flags.stamp(record, metrics)`. `_refreeze`: the gate before `counted: list[tuple] = []`, the
  rest at its `_new_cases`, `if failures:` and `return`, the stamp with `earlier=red`. `_green`:
  after `static.extend(_required_check_failures(...))`, `static.extend(flags.static())`; before
  `passed = not failures`, `if not failures: failures = flags.suite()`; the stamp before the
  `return`.
- `G/jobs.py::command_env`, before `return env`: `scrub_env(env, config)`, imported inside.
- `G/env.py::_launch_locked`, after `env["VSDD_PORT"] = str(port)`: `more, line =
  product_env(root, config, subject, worktree)`, `env.update(more)`, `_append_line(log_path, line)`.
- `SEC`: the body of `named_secret_variables`; new `_flag_key(ctx)`, called first in `check`'s
  `Bash` path.
- `VD`: `rebuild`, `_rebuild` gain `extra=None`; in the pass loop, once `review` is set: `if
  extra is not None and review.get("ok"): review = _extra_review(review, extra, loop_no,
  previous_head, winners)`; new `_extra_review`, `_flag_extra`. **The one statement changed:**
  the store-reading call of `_rebuild` (`_compute` at the trunk) passes `extra=` for the
  `story` perimeter alone, `None` for any other (`RS` P5); held by `U/test_verdicts.py`,
  `tests/conformance/` and `T/lint/test_story_workflow.py`, passing at the base.
- `S/story_unit.py::build`: a statement of its own before `_validate(unit)`,
  `unit["review_items"] = _flag_items(root, story, <head, or "" without a worktree>)`, and no
  row of the literal, which `survey-build` edits; new `_flag_items`, calling `SCK.unit_items`.
- `P/schemas/`: `story-unit` gains `review_items` (array of strings: "Items beyond the acceptance
  criteria that a review accounts for; only `checked` counts (F-ITEMS). Empty while flags are
  not on."), not `required`; `evidence-record` gains `metrics` (object: "`flags`: the
  flag checks' evidence: spec and plan always, red and green while flags are on"); in
  `implement-data`
  the description's second sentence becomes "test_defects lists tests the builder believes are
  wrong and may not edit: frozen tests, and existing tests that the green gate's run with a flag
  on names; it is empty when there are none."

**Generated** (`tools/build.py`): the prelude's schema block, the stamped region of
`WF/story.js`, the workflow manifest.

**Spec files.** `TAB`: F-STATES gains s8 and "at most 8 names a list, with its total";
F-INTERFACE D5; F-KEY "every command a job starts" and D8 in place of "as
[[topic:flag-lifecycle]] says"; F-ITEMS D11; F-ON D7. The "Feature flags" section of
`SP/rules/secrets.md` ("built with package F2"): D12 and 5.4's limit; its "Until then..."
sentence goes.

**Not touched.** The hand-written part of `WF/story.js`, `TW/`, the prelude, `E/`;
`G/{junit,baseline}.py`; `ST`, `RC`, `SC`, `V/flags/plan_checks.py`; the hook core; `U/`'s
builders.

**Test support.** `U/flags_story_project.py`, on `story_ready.make_project(product=<callable>)`
(the tally sample plus an interface module, a definitions file and a suite setup reading the
override variable), `gate_project.{commit_story,run_gate}` and
`flags_project`'s texts. `sec`: `runner_helpers`, `rule_projects.story_project`.

## 3. Interfaces this unit provides

**3.1 `SCK`.** No import of `vsdd.gates` or `vsdd.state` at module level (the hook imports it).
`MARKER` (spliced, as `gatelib.STUB`), `LIST_MAX = 8`, `NAME_MAX = 100`, `EVIDENCE_BYTES =
1200`; `FlagsUnmeasured(Exception)`, whose text is the failure line.
- Pure: `tokens(name, k) -> Tokens(states, moved, own)`; `named_criteria(name, k) -> list[str]`;
  `criteria_texts(body) -> dict[str, str]`; `names_flag_off(text) -> bool`, case folded.
- Raising `StoreCorrupt` or `FlagsUnmeasured`: `records(project) -> dict[key, frontmatter]`;
  `scope(project, story, config) -> Scope | None` (`None`: not on; `key`, `k`, `change`, `owner`,
  `record`, `repo`); `turned_on(project, key) -> bool`; `finished(project, key, tree, config) ->
  tuple[bool, str]`.
- `reads`, `bypasses`, `settings(tree, config, *, added=None, repo="", rev="") -> Found(items,
  problems)`: `rev`, when not empty, goes to `SC.scan` (`flags-plan`'s keyword);
  `entries(tree, config, repo="") -> Entries(by_key, outside, problems)`; `marked_lines(repo, base,
  head, config) -> list[str]`, each `<path>:<line>`.
- `review_items`, `unit_items` (3.5); `key_variables`, `scrub_env`, `product_env` (3.6).
- `Gate.open(root, spec, *, since, suite, command, base_cases, base_tree, judge)`: the five
  callables are `GL`'s. `red(head_cases, base_ids, counted, frozen, tests_files)` returns the
  whole `(record, metrics, failures)` for `withdraw`, else `None`; `refreeze(...)`; both set
  `counted`, `failures`. `static()`, `suite() -> list[str]`; `stamp(record, metrics,
  earlier=None)`.

**3.2 The clauses.** One failure line each, `<row>: ...`, naming the test, `path:line` or key.
- F-STATES. Behind a flag: s1 (red) a state with no new test; s2 (red, re-freeze) a new `off`,
  `default` or moved test not passing; s3 (red) the share (D2); s4 a new `off` or `default` test
  naming no criterion, or one whose text lacks `flag off`. Behind, and `enable`: s5 a new moved
  test whose own name the base report holds neither plain nor moved; s6 a missing test the head
  does not hold moved; s7 an added `tests` line setting a key with no record; s8 (D9). `remove`:
  s9 (red) a `pending` test of the flag in the base report. `withdraw`: s10 (red, re-freeze) no
  share, no "no new tests"; `tests` `[]`, `criteria` `{}`, `withdraw: true`; refused, a moved
  test of the base report whose own name the head lacks.
- F-ON (behind, `enable`): o1 a failure among the rest; o2 a moved test of the flag that passes;
  o3 (`enable`) a `pending` test in the report; o4 `TAB`'s report; o5 no report, or an exit other
  than 0 with no failed case.
- F-REGISTERED (every story): g1 no record; g2 `dropped` or `removed`; g3 unkeyed. F-INTERFACE: i1.
  F-USED (owner): u1, u2. F-DEFINITION: d1 to d5 in `TAB`'s order; a removal, whole tree at the
  head: d6 a read, d7 a test setting, d8 the entry, d9 a test name with a token (`remove`: but
  `on`). F-DEFAULT: f1, f2. F-KEY: k1. The reports are `TAB`'s strings, in `unmeasured`.

One remedy, o2: "F-ON: `<id>` is moved and passes with `<key>` on: give it its own
name back and re-freeze" (`on::remedy_back`).

**3.3 The gate result** (`gatelib.result` builds it).

| Path | `ok`, `passed`, exit | `metrics.flags` | Record |
|---|---|---|---|
| Not on; not attempted, dirty, head moved, pending, job failed | as built | absent | as built |
| On, every clause held | true, true, 0 | 3.4; green adds `review_items` | `metrics.flags`, no `review_items` |
| On, a clause or a row of 5.1 | true, false, 1 | the same keys | written failing |
| On, a cached passing record: `settings` is today's; any other | true, true, 0; measured again | the record's; `review_items` for this `--since` | unchanged |
| `FlagsUnmeasured` | true, false, 1, by `_failed` | absent | none |

**3.4 `metrics.flags`**, built by `SCK.evidence()` alone, every key on every path: `settings` (12
hex: SHA-256 of the JSON of `data["flags"]["values"]` and the story's `flag`, `flag_change`);
`key`, `change`; `states: {on, off, default}`; `moved`, `back`, `missing`, `not_a_flag` (at most
`LIST_MAX` names cut to `NAME_MAX`), each with its total `<name>_n`; `withdraw: bool`; `reads:
{added, unkeyed, fallback_unmeasured}`; `on_suite: {ran, tests, failed, left_out,
moved_passing}`; `unmeasured: [str]`. In the record `stamp` holds the key under `EVIDENCE_BYTES`
(`RS` P7): `unmeasured`, then the name lists, are cut; the totals stay.

**3.5 `review_items(project, story, *, since="", head="") -> list[str]`.**

| Path | Result |
|---|---|
| Not on | `[]` |
| `since` empty | `flag-off:<key>` (behind, `enable`); `flag-removed:<key>` (a removal); `flag-system` (a contract of the story is in `flags.contracts`); with `head`, `not-a-flag` when `marked_lines(base, head)` is not empty |
| `since` given | The first two when `changed_files(since, head)` holds a file of class `source` or `tests`; `not-a-flag` when the range adds a marked line |
| No story file; `head` with no recorded base; git fails; configuration invalid | `FlagsUnmeasured` |

`unit_items(project, story, head)` never raises: on `FlagsUnmeasured`, the key-decided items and
`not-a-flag`. In `VD`, for a story's verdict alone, a pass's `coverage_missing` gains the items of `review_items(since=<the
head of the loop before; loop 1: "">, head=<the pass's head>)` that no counted review record of
the pass marks `checked`; `FlagsUnmeasured` makes the pass not `ok`, with a line in `problems`.

**3.6 Keys.** None raises. `key_variables(config) -> frozenset[str]`: `key_env` while on.
`scrub_env(env, config) -> None`: while on, each key variable removed and the override variable,
when named, set to `{}`. `product_env(project, config, subject, tree) -> (dict, str)`: `({}, "")`
unless on; else the override as D8 gives it and the line `# vsdd flags: on <keys or none>; left
<key (why), ...>`. `secrets`: `Block`,
code `flag_key_named`, reason "the command names `<NAME>`, a key variable of the flag source
(flags.key_env)", fix "No command of yours needs it: the gates and vsdd env start give every
command its flag values without the key. To test that it is set: `[ -n "${<NAME>:+set}" ] && echo
set`".

**Changed promises.** `command_env` (callers `JobContext.run`, `env._launch_locked`): the same
dictionary unless on (`key::off_same`). `VD.rebuild`: a keyword. The story unit: one more key.

## 4. Interfaces this unit needs

**At the base:** `GL` (section 2's functions, `_base_cases`, `_coded_command`, `_failed`,
`tracked_of_class`); `junit.{Case,read_report}`; `JobContext.run(command, *, cwd, env, output)`;
`VD.changed_files`; `story_unit.acs`; `worktrees.detached(root, commit, name)`;
`decisions.story_done`; `catalogue.entries`; `artifacts.load_artifact`; `project.path_class`;
`Ctx.command` (`Segment.text`), `Ctx.project.config`, `config_error`.

**Seams.** In the base at the cut, through their real code: `flags-core` (`ST.state`, `value`,
`compiled`; `RC.encoded_form`, `behind`, `removes`, `state`; `SC.scan`, `added_lines`;
`gitrun.git_bytes`); `baseline` (`judge` is the function its h4 and h5 give the plain run; at
the trunk "failed or harness error"); `rules-secrets` (`named_secret_variables`, `_block`);
`verdicts-rest` (`rebuild`, `problems`); `jobs-rest` (`G/env.py` as it rewrites it). Same wave:
- **N1, `story-rest`** (`RS` P10) provides, in `WF/story.js`: `flagItems`, first
  `u.review_items`, then `g.metrics.flags.review_items` of each passing green entry; a pass's
  prompt names them; one is covered only when a review record of the pass marks it `checked`.
  Cross test `X/test_story_rest__flags_story.py` (written here, not run: a real green result
  into the node harness; `checked` converges, `not_checkable` does not). A step returns the
  gate's `metrics` whole: platform items 82 and 95, so no probe.
- **N2, `flags-plan`** (cut After this unit; `RS` P6, P7). F-REQUIRE and F-CHOICE read
  `criteria_texts`, `names_flag_off`, `reads` and `bypasses` here, their one home.
- **N3 to N6** (`ORDER.md` 8: After each, other statements): second in `S/story_unit.py` and
  `VD` (`survey-build`), `G/jobs.py` (`team-sync`), `SEC` (`rules-bash`), `GL` (`gate-release`).

**One home.** The names above are read, not retyped. New shared names: 3.1's, in `SCK`.

**Facts about tools** (git 2.50.1, Python 3.11.7, macOS, under `mktemp -d`).
- `git diff --no-color --no-ext-diff --text -U1 <base> <head>` printed `@@ -2,2 +2,3 @@ a = 1`,
  ` # VSDD-NOT-A-FLAG: ...`, `+url = ...`: the line before an added line is in the
  hunk. A new file holding `++ tricky` printed `+++ tricky` under `@@ -0,0 +1 @@`: added lines
  are counted from the header. The header quotes `"b/src/sp ace/\303\251.py"`; `--name-status -z
  --no-renames` gave `M|src/one.py|M|src/sp ace/é.py|`; an unknown commit exits 128.
- `(?i)(?<![A-Za-z0-9])flag_on_k(?=$|__|[^A-Za-z0-9_])` matched `test_flag_on_k`, `..._k__ac1`,
  `test_FLAG_ON_K[x]`; not `..._k_extra`, `testflag_on_k`.
- `\$(?:N(?![A-Za-z0-9_])|\{N(?![A-Za-z0-9_])(?!:?\+))` matched `"$N"`, `${N}`, `${N:-x}`; not
  `${N:+set}`, `$N_ID`, `printenv N`.

## 5. Design decisions

- **D1.** A project whose flags are not on runs the base's code. A re-freeze that runs no suite
  copies the earlier record's evidence.
- **D2. The share.** `Gate` hands `_red` a `counted` without moved tests and tests that came back
  (in no share, `tests` or `criteria`), each `off` or `default` case a `Case` twin, `exempt` true.
- **D3. Tokens,** in a test's `name`: `flag_<on|off|default>_<k>` by the pattern above; a moved
  token is `__flag_<old|pending>_<k>` with the same end, the own name the name with it cut.
- **D4. Criteria.** A criterion's text runs from its heading to the next heading, outside code
  fences; a heading line is one for which `story_unit.acs(line)` gives an id. Every criterion a
  name names must hold `flag off`, case folded.
- **D5. A marked line** is an added line of a `source` file that carries `MARKER` and text after
  it, or whose line before does: read from the diff alone, file by file, lines counted from the
  hunk header. i1 excuses a bypass match there; `not_a_flag` lists them all.
- **D6.** Entries at the base are read only when the diff changes a definitions file, in
  `worktrees.detached(root, base, "flagdefs-<job key>")`. Values compare casefolded, one pair of
  quotes stripped.
- **D7. F-ON** runs when nothing else failed: the plain report is read into memory, the suite
  runs with the override `{"<key>": true}`, its report is read, the plain report is written back.
  `judge` is the gate's own, its rerun included; `definitions_check` and d9 run before it.
- **D8. `env start`.** A story with `flag` that is no removal: its flag. Any other subject: each
  live, temporary, boolean flag that is finished: every story behind it that is not `dropped` is
  delivered (a descoped one, `RS` P11, is not), and no `tests` file of the tree holds its
  `pending` token. `turned_on`: a delivered story names the key with `flag_change: enable`.
- **D9. s8.** A new `pending` move is refused while `turned_on(key)`.
- **D10.** A cached record is served only with today's `settings`: one measured before flags
  were on is measured again.
- **D11. F-ITEMS** are judged pass by pass, so a marker a fix adds is asked about in that loop;
  in a later loop `not-a-flag` follows the range as the two others do; any reviewer's `checked`
  covers; a person's `waive-coverage` closes an item as any. The items travel beside `acs`: the
  tests step reads `acs` as criteria.
- **D12. `secrets`.** The names count while on. With `config_error` set they are read by
  `tomllib` from `flags.key_env` and `flags.approved.key_env`. `${N:+...}` and `${N+...}` print
  no value and pass.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| On, and a key F-CHOICE requires is empty | The row reading it fails: "`<row>`: cannot measure: flags.`<key>` is empty" | `scan::required_empty` |
| `SC.scan`: a file stopped, unreadable; `failed`. A diff raises `GitError`; a hunk outside D5 | The row fails naming the file, the reason or git's line | `scan::unmeasured`, `::git_fails` |
| One of the four keys that may be empty | `TAB`'s report in `unmeasured`; no failure | `key::reports`, `def::reports` |
| `k` empty, or another record's | F-STATES fails naming the key | `tok::bad_key` |
| The story file gone; a record that does not parse | `FlagsUnmeasured`: failed, no record; `StoreCorrupt`: the job's `ok: false` | `grn::unreadable` |
| A file `sp ace/é.py`; a test name with `[`, a space, `é`; a record over its cap | Scanned and named; the base's refusal | `scan::odd_names`, `tok::examples`, `red::bounds` |
| `secrets`: configuration invalid; not TOML | D12; no name, the core says `config.invalid` | `sec::config` |
| `env start`: a record unreadable, the scan not measured | No flag on; the line says why | `env::unmeasured` |

No broad `except`: `GitError`, `OSError`, `ArtifactError`, `TOMLDecodeError`.

**5.2 Kill points and shared state.** F-ON writes twice in the worktree: the suite's report,
then the plain report put back. A kill between leaves the on-run's report and no record; every
gate run deletes the report first (`on::killed_between`). `detached` removes a leftover
`_tmp-flagdefs-<key>` at its next entry. No record has a second writer: the stamp goes into the
one `evidence_write`.

**5.3 Destructive actions.** The report put back: only the path `_require_report` gave, which
the gate's own run has just written (`on::report_path`). The detached tree is `worktrees`' own.

**5.4 Text the unit reads but does not control.** All closed.
1. Test names: a gate passes on them, a grant. Grammar D3; a name with no token is in no state.
   Second checker `tok::differential`: a character walk written from `TAB`'s sentences, 2,000
   seeds.
2. Product files: the project's patterns through `SC`; the limits are `TAB`'s `unmeasured`
   cells. The story body: D4, tied to `acs` (`tok::criteria_tie`).
3. git's diff: D5's grammar, else `FlagsUnmeasured`; `scan::marked_differential`, 200 seeds.
4. Shell text, `flag_key_named`: an early block with no measured backstop, the template's
   default. Grammar: the third fact's pattern over the `text` of every segment of `ctx.command`,
   opaque ones included; all else passes. The limit, for `SP/rules/secrets.md`: "The rule blocks
   a command whose text names a key variable as `$NAME` or `${NAME}`. A name built at run time,
   a here-document or a program that reads the variable itself passes: start Claude Code without
   the key in its environment." A stricter answer changes the grammar only: the bare name as a
   word; here-document bodies.

## 6. Findings

- **d31-fix-2-C1-2** (`fixed`). (1) The description: section 2, `item::defects_description`.
  (2) The shape unchanged: the same test. (3) The script's prompt is not touched.
- **D31-11** (`fixed`). (1) s8 at red, re-freeze and green: `red::pending_when_on`. (2) `TAB`.
- **D31-8** (`left-for-builder`). (1) The key-decided items in the unit: `item::unit`. (2)
  `not-a-flag` from the green result and in the verdict: `item::result`, `::marker_mid_loop`.
  (3) A later loop: `item::later_loop`. (4) The check of `acs`' readers: made, D11. (5) Only
  `checked`: `item::strict`. (6) The script and the scenario: N1. "Built here: the verdict, the
  unit's and the result's `review_items`, the schema; remainder for W2 (N1): the three
  statements of `WF/story.js` and the scenario pair."
- **D31-9** (`left-for-builder`). (1) The rule: D8. (2) Said in F-KEY's cell. (3) One finished
  and one unfinished flag: `env::wave`. "Built here: the rule, the log line, the test; remainder
  for F6: the key in the product record, its `job-record` property; for F3: FS-1."

Written here. **FS-1** (F3), `topics/flag-lifecycle.md`, "The product under review":
D8's rule in place of "turns every live temporary flag on", then "The others keep their
defaults, and the product's log names both." **FS-2** (S2a), `records/evidence.md`: "A record
may carry `metrics.flags` ([[table:flag-checks]])."

## 7. Tests

A clause test runs its input accepted first. `<x>::clauses` is one parametrised test, one row a
clause id of 3.2; its break is that clause's check removed.

| Test | Proves | Break |
|---|---|---|
| `tok::examples`, `::criteria` | D3 by hand: the fact's rows; `test_x__flag_old_k[p]` is `old`, own `test_x[p]`. `test_ac2__flag_off_k`: AC-2; `test_back2__flag_off_k`: none; `..._k__ac12`: AC-12 | drop the lookbehind; `ac1` in `ac12` |
| `tok::differential`, `::criteria_tie`, `::bad_key` | 5.4, 5.1 | `_` ends a token; a fenced heading counts |
| `red::clauses` (s1, s2, s4 to s9), `::behind_passes`, `::refreeze_back`, `::withdraw` | no moved test in `tests`, `criteria` | each clause; keep moved tests |
| `red::share` | s3 by hand ("None of those counts"): on red 2, off, default: passes; on red 1, passing 1: passes; on red 1, passing 2: refused; on passing 1: refused; `off` red: s2 | count `off` |
| `red::pending_when_on`, `::bounds` | D9 at all three, accepted before the `enable` story is delivered; 9 moved tests: 8 names, `moved_n` 9; the largest red record that leaves `EVIDENCE_BYTES` is written with the evidence at its maxima | drop `turned_on`; drop the cut; stamp whole |
| `grn::clauses` (g1 to g3, i1, u1, u2, f1, f2, k1), `::owner_passes`, `::state_fails` | a failing `off` test fails green | each clause |
| `grn::off_unchanged`, `::cached_stale`, `::unreadable` | 3.3, every path: key set, exit, record | stamp when not on; serve any cache |
| `def::clauses` (d1 to d9), `::reports`, `::compare` | D6: `"False"` equals `false`, `1` differs | each clause; compare raw |
| `on::clauses` (o1 to o3), `::o4`, `::remedy_back`, `::no_report`, `::rerun` | D7; the evidence `.xml` is the plain run's | each clause; keep the on-run's report; no rerun |
| `on::killed_between`, `::report_path` | 5.2, 5.3 | no delete first; write `report_rel` again |
| `scan::marked`, `::marked_differential` | D5 by hand: on the line; the line before; two before, no; a `tests` file, no; a removed line, no | read first characters |
| `scan::required_empty`, `::unmeasured`, `::git_fails`, `::odd_names` | 5.1 | pass with `problems` |
| `key::command_env`, `::off_same`, `::reports` | 3.6: a real job's child prints its environment | drop the `pop` |
| `env::story`, `::wave`, `::log_line`, `::unmeasured` | D8 by hand: A finished; B a story not delivered; C a `pending` token; D permanent; E inherited `unknown`; F a story descoped: only A on | all live flags on |
| `item::unit`, `::result`, `::later_loop`, `::unmeasured`, `::defects_description` | 3.5 by hand: an empty range, `docs/x.md`: none; `tests/t.py`, `src/a.py`: `flag-off`; an added marker: `not-a-flag`; `flag-system` in loop 1 only. Section 6 | ignore `since`; the old sentence |
| `item::converges`, `::strict`, `::marker_mid_loop`, `::refused_meanwhile`, `::other_perimeters` | `VD` through `store_step` and `P/bin/vsdd story deliver`; flags on, a wave and a spec verdict as with flags off | count `not_checkable`; judge by loop; `extra` always |
| `sec::named`, `::remedy`, `::corpus`, `::config` | R3, O6, D12 through `run_hook`, the `secrets` row | match `${N:+`; read no file when invalid |

While working, from `next/`: `uv run --no-sync python -m pytest -q
tests/unit/test_flags_story_*.py tests/hooks/test_flags_story_secrets.py
tests/unit/test_{gate_red,gate_green,gate_refreeze,verdicts,story_unit,jobs,env}.py`. Environment
as the template's and `ORDER.md` 6.4; `key::` and `env::` start one job each, bound 60 s.

## 8. Order of work, and what the builder returns

Before the start, on the trunk: `flags-core`, `baseline`, `rules-secrets`, `verdicts-rest`,
`jobs-rest`, `survey-build`, `team-sync`, `rules-bash`, `gate-release`; this plan corrected for
them (`judge`, the insert points, `VD`'s call). Steps: (1) the
schema edits, `tools/build.py`; (2) `tok`; (3) the scans and `Gate` with the `GL` hunk (`red`,
`grn`, `def`, `scan`); (4) `on`; (5) `key`, `env`; (6) `VD` and the unit (`item`); (7) `SEC`
(`sec`); (8) the spec files. Then the whole suite once, with `--ignore-glob='tests/cross/*'`,
and `tools/check.py static`. Not to be touched: section 2's list; any existing statement of the
files it extends. Story-path code changes: the real story run is made from the worktree
before the unit lands.

Return the template's seven items; FS-1, FS-2; N1 to N6 and each insert point as built.
