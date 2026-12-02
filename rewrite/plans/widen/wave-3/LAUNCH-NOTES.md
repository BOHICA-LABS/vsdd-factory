# Wave 3: what each unit's launch notes carry

Kept by the orchestrating session, as `../wave-2/LAUNCH-NOTES.md` is for wave 2. A unit's plan was closed
before these were known; the plan in a unit's worktree is the one its base commit holds, so a later
correction reaches the unit through its launch file (`rewrite/plans/widen/launch/widen-<key>.json`, field
`notes`, committed before the worktree is cut). Where a note and the plan differ, the note holds.

A bullet reaches a unit when its head (the text before the first colon) names the unit's key, as in wave 2.

## Every unit

- The user answered the eighteen questions of the wave's planning (decision D41,
  `rewrite/spec/decisions-later-2.md`, 2026-11-27): answers 3 and 9 are yes, 6 and 17 stay no (6 is item 5 of
  `rewrite/BACKLOG.md`), and the other fourteen defaults stand. The plans already hold it: the round
  `wave3-d41` corrected `delivery-governed`, `survey-upkeep` and `rules-bash`, and section 9.7 of
  `rewrite/plans/widen/wave-3/ORDER.md` is the text that holds over any older sentence of the wave's
  directory.
- A plan's base line reads the commit the unit is cut from.
- A wave 3 plan was written against the promises of wave 2's plans (`../wave-2/ORDER.md` sections 6, 8 and
  9). What a wave 2 unit built in place of its promise is in the lines below that name your unit; the
  orchestrating session adds them as those units land.
- Run your own test files while you work and the whole suite once before you report, inside your turn; a
  file you changed outside your lines of `paths.txt` is named in your return as a hunk; the check command is
  `tools/check.py static`.
- Never clean or empty a directory you did not make. Remove a scratch directory only by the exact path that your own
  `mktemp -d` call printed, one path at a time: never by a wildcard, a pattern, a loop over the temp folder or a search
  (on 2026-11-28 a fixer of wave 2 removed 288 directories of other sessions that way). No builder, fixer or reviewer starts a real `claude`
  session, and none copies, changes or writes under a person's Claude Code configuration.
- The real story run that rule 3 of `ORDER.md` section 1 asks before a unit lands is made by the
  orchestrating session from the unit's worktree, not by the unit.
- A test never replaces a whole module in `sys.modules` to stand in for another unit: it patches the one attribute it
  needs, on the real module when that exists, and a cross test whose other unit is absent skips with a reason that
  names the unit and the promise. Before you report, search the tests of your tree for `sys.modules` stand-ins of a
  module you ship (`grep -rn "sys.modules" tests`), run those files in one process with your own tests, and turn any
  that breaks into a patch of the real module's attribute (a named hunk; say it in your return). Seen three times
  in wave 2: a stand-in written while a module was absent broke on the first tree that held the real one.
- Since the round `fix-no-abbrev` (on the stack below you; `ORCH-59`) vsdd reads an option by its whole name only:
  an unambiguous prefix of a long option is a usage error (exit 2, `unrecognized arguments:` and the prefix).
  Every option of every vsdd command that your code, your scripts, your methods, your stubs, your corpus entries
  and your tests write is spelled whole; a stub that answers a usage error for an abbreviated option is right.
- The size cap of the shipped plugin is 10 MB (10 x 1024 x 1024 bytes) since 2026-12-01, decision D42 in
  `rewrite/spec/decisions-later-2.md`, and the lint check L-SIZE passes on your base; an older sentence of
  your plan or of a note that tells of one failing check is void. A shipped file may still hold at most 256 KB.
  Give in your return the plugin's size on your tree and the bytes your unit adds.
- A queue lets a few test lines run at a time on this machine (it has sixteen cores and many units at work).
  Run the pytest line of your checks, and any pytest run of more than a few files, through it:
  `cd <your worktree>/next && python3 -B /Users/jmagady/dev2/vsdd-factory/rewrite/tools/test_slot.py -- uv run
  --no-sync python -B -m pytest -q -p no:cacheprovider <targets>`, in the background with its output in a file
  of your own, waited for inside your turn; it prints a line while it waits for a slot. With `run_breaks.py`
  it is the one tool you run from the main checkout. ONE TEST LINE A ROUND: the builder and the fixers run the
  unit's whole line, once each; a reviewer and a confirmer run the set their own step names (the unit's own
  tests and the tests of what they judge), every break and their own probes, and not the whole line again;
  the orchestrating session runs the set on the chained tree before the level counts.
- A unit that registers a command (a module `cmd_*.py` with `COMMANDS`) or adds an option to one: the tests that
  walk the registered commands are in your pytest line, and you run each alone before you report (`grep -rl
  'dispatch.commands()' next/tests` names them: ten files on 2026-12-01, `tests/unit/test_index_wall_markers.py`
  and `tests/unit/test_no_abbrev_cli.py` among them). Where such a test asks the unit that registers a command
  for a decision, it says where the decision is entered (the marker battery: the command is run in its scratch
  project, or named in `SKIPPED` with the reason it cannot be; a raw command: `RAW_WORDS`, after you have shown
  that it reads an option by its whole name only), and you enter it: that file is then a hunk you name in your
  return with its reason. Measured on 2026-12-01 with a stand-in command registered in a scratch copy (the round
  `fix-count-pins`): of the eleven files, ten pass unchanged and one asks for an entry, the marker battery (a row
  of `ARGUMENTS` for a command it runs, or a line of `SKIPPED` with the reason). Two levels were red on the chain
  for a day because a later level registered a command and nobody ran those files (`ORCH-66`, `ORCH-69`).

## From decision D41 and the round that wrote it into the plans

- `survey-build` (S3): one row of your plan's 1.3 is overridden. "`hotfix/<v>` on the remote: a person
  (`RS` P3 e); G-T's refusal" now reads "`delivery-governed` D7; until it lands, the refusal of the base"
  (`ORDER.md` 9.7). Nothing that you build changes.
- `team-sync` (M1, M6): your job `git-floor` goes into `next/.github/workflows/ci.yml` below the marker line, in block
  style. The root workflow is generated from `ci.yml` after you land: say in your return which run lines of the
  job call git and whether each behaves the same when the working directory is `next/` and the repository's top
  level is one level up; set no `working-directory` and no `defaults` on the job (the generator refuses them),
  and mount no `volumes`.
- `team-harness` (M5): your job `team` goes into `next/.github/workflows/ci.yml` below the marker line, in block style.
  The root workflow is generated from `ci.yml` after you land: say in your return which run lines of the job call
  git and whether each behaves the same when the working directory is `next/` and the repository's top level is
  one level up; set no `working-directory` and no `defaults` on the job, and mount no `volumes`.
- `rules-bash` (H2): finding RB-6 (a caller that holds `git-read` can read a holdout file with
  `git show <state branch>:<path>`, which `read-walls` does not read) is with the user. Build the cell
  `commands = ["git-read"]` of the wall row `other` and the limit as your plan states them; if the user
  decides that the form is refused, the refusal is built in `read-walls` (H3), not in your rules.

## From the builds of wave 2, handed on

- `flags-plan` (F5): from the unit config-set (S1): `WR-config-set-C2-2` (a value of a list kind whose only fault is a
  string holding U+007F is refused with the editor remedy, as a text kind's is; a T19 row with its break) and
  `WR-config-set-C2-1` (three stale or dead texts in `tests/unit/config_schema_parity.py` and
  `tests/unit/test_config_set_edit.py`; named hunks). Texts:
  `rewrite/findings/sources/extra-widen-config-set-confirm-2.json`.
- `team-sync` (M1, M6): from the unit team-core (M6): `WB-team-core-1` (the session wrapper of `topics/team-sync.md`,
  'Credentials', is built once in the sync's home and the preflight's listing runs through it), `WB-team-core-2` with
  the remainder of `WR-records-locks-F1-5` (`commits.push_remote` and `worktrees._remote_head` are rebuilt on
  `remotes.branch_remote`), and `D33-22` parts 2 and 3 (the sync's, the status's and the doctor's preflight calls).
  Texts: `rewrite/findings/sources/extra-widen-team-core.json`.
- `gate-release` (G6b): from the unit config-set: `WB-config-set-6`: the spec files `config/coverage.md` and
  `config/perf.md`, worded as `config/maintain.md` is, registered in a fragment under `rewrite/spec/registry.d/`.
- `rules-bash` (H2): from the unit config-set: `WB-config-set-5`: `rewrite/spec/rules/bash-git.md` says that `attribution`
  is a strength with the values block, advise and off, as the key table types it.
- `survey-build` (S3): from the unit gate-wave (G6a): `WB-gate-wave-4`: `worktrees.unit_tree(root, 'wave', subject)`
  returns the integration worktree (the subject is the wave id), so that a relayed wave finding whose location is a
  real file of that tree keeps its grounding; today it surfaces as `step-results/tree_unknown`. Text:
  `rewrite/findings/sources/extra-widen-gate-wave.json`.
- `delivery-governed` (G4b): from the unit gate-wave (G6a): `WB-gate-wave-6`: `story deliver` proves that
  `.worktrees/_integration` is the tool's worktree before it resets it (the predicate `gate_wave.integration_is_ours`,
  or its home in the worktree library), and refuses with the same remedy line when it is not. Text:
  `rewrite/findings/sources/extra-widen-gate-wave.json`.
- `survey-build` (S3): from the unit survey-plan (S3, S4): `SP-F1` (status' repair row for a run whose session is gone
  and whose lock entry stands: a lock-free frame holds no lock, so nothing releases an entry a flush left behind; until
  then `vsdd lock release` frees it) and `SP-F4` (the story survey and checkpoint join the frame's tables, with the row
  order the story tests pin; until then a row registered on the survey or checkpoint table runs for the frame workflows
  only). Texts: `rewrite/findings/sources/extra-widen-survey-plan.json`.
- `delivery-governed` (G4b): from the unit delivery-pr (G4a): `widen-delivery-pr-r3-C2-1`: `deliver.work` gives every
  answer whose `pr` is empty the closure's `delivery.pr`, in every mode; after a pull request was opened in `pr` mode and
  a person set `delivery.mode = "local"`, a local refusal carries the link, against the Local mode sentence of
  `commands/story-deliver.md`. The rule applies only when the call ran in `pr` mode (`checks.delivery_mode` of the call's
  configuration; a configuration that cannot be read leaves `pr` as it is); the comment is corrected; the table
  `tf::test_refusals_after_the_pull_request` gains the row `mode_switched` (refused with `pr` empty), with its break (the
  mode test dropped). Text: `rewrite/findings/sources/extra-widen-delivery-pr-r3-confirm-2.json`.
- `team-harness` (M5): from the unit delivery-pr (G4a): `WB-delivery-pr-2`: the gh double answers a pull request's live
  branch head and computes `mergeable` anew unless a test pins the value (`control.force`, `control.pin_next`); your
  harness builds on that default.
- `delivery-governed` (G4b): from the round fix-gate-wave (G6a): `story new-fix` is the first caller of
  `fixstories.fix_units` with a key that `treejob.finding` did not make. A finding's key is cut over 190 characters, or
  when it cannot be carried verbatim on the source line (the unit wave-checks builds the predicate `treejob.carried`):
  pass every key through it, and treat a refusal line of `fix_units` ('the key cannot be carried verbatim on the
  source line') as the answer for that key, never rewrite the key yourself. 3.4's 'not written twice' rests on the
  source reading back as exactly the key.
- `team-sync` (M1, M6): from the round fix-team-core (M6), three findings with hunks in `state/mount.py`, `state/cmd_init.py`,
  `tests/unit/test_team_core_remotes.py`, the init tests and `rewrite/spec/topics/state-directory.md` (added to
  `paths.txt` at your cut). `fix-team-core-C2-2` first, because it makes the other differences harmless: in
  `cmd_init._run`, where `tip` is None and the condition is `unmounted`, `detect` is asked once more; if it still says
  `unmounted`, the files and git disagree and there was no race, so init goes on as `none`; the refusal 'no state branch
  exists although the files said there was one' stays for the race alone; the sentence of `topics/state-directory.md`
  ('The twin's unmounted is then a report only; init still decides with git') then holds. `WR-team-core-C1-1`: (d1)
  `_holder_ref_valid` ports git's `check_refname_format` for the whole ref `refs/remotes/<name>/factory-artifacts` (one
  rule in place of a list; two docstrings and one spec bullet corrected; the differential gains a slot inside the name
  with a seeded ref and the 14 measured names); (d2) the spec's list of value callbacks that make git stop with
  'missing value' is completed or replaced by the rule. `fix-team-core-C2-1`: a test for the guard around `_git_dirs`.
  `cmd_init` is on the path of the real story run. Texts: `rewrite/findings/outcomes/fix-team-core-confirm-2.json` and
  `rewrite/findings/sources/extra-fix-team-core-confirm-2.json` (on the trunk once the round has landed).
- `story-rest` (W2): from the seam fix-story-methods (2026-11-28): **D9 is on the trunk already**, brought forward
  because no agent unit of wave 2 could land beside the test as it was. In `tests/workflows/story.test.mjs` the test
  `every method is dispatched by some scenario` (title kept) takes its expected set from the `tests_method` and
  `implement_method` cells of the `[[story-kind]]` rows of `policy/artifacts.toml`, read by a line reader inside the
  test, plus `test-fixes`, `fix-findings`, `review-story-diff`, `security-review`, `arbitrate` and `demo`; it also
  asserts that every method a scenario dispatches is a shipped file of `methods/`. `spike` is not in the set: no
  scenario dispatches it at the base, and the test pins that (`dispatched.has('spike')` is false), so your D9 row
  ("drop `spikeServed` from the scenarios") finds the narrower set standing, and the day a scenario dispatches
  `spike` the pin fails and you add it. Yours with it, in the same test: `fix-story-methods-C1-1` (the line reader
  can lose a row that tomllib reads, and the expected set then loses a member while the test passes): (a) the test
  asserts that the ids of the rows it read equal the kind enum of `schemas/story-unit.schema.json`, and
  `tests/lint/test_story_workflow.py` gains a tomllib check that the ids of `load_policy('artifacts')['story-kind']`
  equal that enum; (b) `keyLine` reads a quoted key; (c) the comment says what is true. Breaks: the header
  `[[ story-kind ]]` on `port` with `kindPort` dropped fails naming `port`; a quoted `tests_method` key fails. Texts:
  `rewrite/findings/sources/extra-fix-story-methods-confirm.json` and
  `rewrite/findings/outcomes/fix-story-methods-confirm-2.json` (on the trunk once the seam has landed).
- `story-rest` (W2): from the unit agents-builders (A4): `WB-agents-builders-3`: no screen and no property path
  reaches a step; the ten methods of test-writer, implementer and verifier resolve an id with `vsdd path`, as built.
  You decide whether the story unit's record gains the screen and property paths or the where text keeps to ids, and
  `rewrite/spec/topics/story-script.md` says which.
- `gate-release` (G6b): from the unit agents-builders (A4): the other half of `WB-agents-builders-3`: your file states
  how the `formal` check learns that a property has a harness (the verifier's method `proofs` writes one per property
  id under `paths.harness` of the project's configuration).

- `prelude` (B4a, B5): from the unit agents-support (A5, A1): `WB-agents-support-2`: the stamped severity table and
  finding-key rule are stamped by tier (every reviewer file), where what they mean is "this agent's result carries
  findings": the technical-writer returns findings in its `docs-drift` sweep and gets neither, and the
  holdout-evaluator gets both and assigns no severity. The regions `stamped:severity` and `stamped:keyrule` go to the
  agents whose results carry findings (the reviewers and the technical-writer, at least), and the build's
  `is_reviewer` test follows. With it the remainder of `probes-4-apply-C2-3`, part 5: the relay's line "This command
  is a job.".
- `prelude` (B4a, B5): from the unit verdicts-rest (G3): `WB-verdicts-rest-2`: `judge()` compares a waiver's words to
  the findings' keys, and a walled finding's key on the script side is never the walled hash the tool's waiver
  carries (`walled:<12 hex>`), so the script does not match a waiver of a walled finding, where the tool's verdict
  honours it. The waiver read compares after the same hash, or the script is handed the expanded words; a conformance
  fixture pins the answer. Also from that unit, for every wave 3 unit that reads review answers: a failed wave or
  release round now reviews `ok` with the gate's findings and head (R7), and `verdicts.items(root, workflow, subject)`
  is the public join over `ITEM_SOURCES`; it answers `[]` for a measured row.
- `survey-upkeep` (S6): from the unit status (S2c): `WB-status-1`: the retention window of spike worktrees has its
  interim home in `state/status_fix.py` (`SPIKE_RETAIN_DAYS = 30`), because the spike package defined none. When you
  build spike retention, the window moves into the spike package beside the ledger's caps, and
  `status_fix.repair_spike_worktrees` reads it from there (a hunk in `state/status_fix.py`).
- `gate-release` (G6b): from the unit baseline (G7, G2): `BL-1`: the baseline's `mutation` part has no row in
  `baseline.PARTS` (`DESIGN_PARTS` carries the name, so a take lists `mutation` as unmeasured). You add one `PartRow`
  over `mutation.scores` and teach take's judgement its rule. And how the wave gate calls the comparison, as built:
  `judge_tests` takes the failing identities as `first` and `second`, with the reference a `read_report` dict.
- `survey-build` (S3): from the unit baseline (G7, G2): `BL-2`: nobody gives `baseline.create` the contract ids an
  ingest recovers after its gate, so an ingest baseline's `contracts` stays empty. The recovered ids reach
  `create(replace=True)` at a settle point, or `take_work` takes them from the ingest run's recovery record; a test
  shows the list non-empty once ids are recovered (`importer` of wave 2 holds the import's half).
- `rules-bash` (H2): from the unit rules-secrets (H2), its open list `widen-rules-secrets-r4-C1-7`, measured again at
  the unit's fifth round, each passing as the main session and as the implementer: `git -c credential.helper=
  credential fill` (your `Segment.inner` and `gitcmd.read`); `tar -czf x.tgz .`, `cp -r . /tmp/backup`, `zip -r x.zip .`
  and `rsync -a ./ host:dir` with a `.env` in the tree (the tree decision with the S1 pass list); `wget -e 'post_file =
  .env' URL` in its spaced spelling and `curl -q -K cfg2.txt` with a config that names `url = file:///...` (the
  change of approach of plan 5.4: a pass list of read-only programs in place of the READ list, in which a wget or
  curl call with `-e`/`--execute` or `-K`/`--config` is no pass). The same holds for a config the program finds by
  itself: a `.curlrc` or `.wgetrc` reached through `HOME=.`, `CURL_HOME`, `XDG_CONFIG_HOME` or `WGETRC` can name the
  secret file with no word of the command showing it; the sixth round of rules-secrets takes the last exemption
  out for curl and leaves this to you.
- `rules-bash` (H2): from the unit rules-order (H5, H7), the open list for H5 that its plan's D9 names
  (`WR-rules-order-18`, as its second confirmation measured it from the story worktree as the implementer): a deny
  list of git configuration keys that name a command keeps missing keys. Each of these passes: `-c
  credential.<url>.helper='!git push ...'`, `difftool.x.cmd`, `mergetool.x.cmd`, `filter.a.b.smudge` (a driver name
  with a dot), `core.alternateRefsCommand`, `uploadpack.packObjectsHook`, `include.path=<file>`, `--config-env=
  core.pager=FOO` with the command in `FOO`, `GIT_CONFIG_PARAMETERS`, `-c core.hooksPath=<dir> commit`, and a
  substitution inside an unquoted here-document (`git commit -F - <<EOF`). The change of approach, yours to build
  in `hooks/gitcmd.py` and `rules/merge_guard.py`: a closed grammar. A `-c`, `--config-env`, `GIT_CONFIG_*` or
  `GIT_CONFIG_PARAMETERS` key leaves a call plain only when it is on a short list of inert keys (`user.*`,
  `color.*`, `advice.*`, `core.quotepath` and the like: take the list from the keys the corpus of ordinary
  commands and the shipped methods use, and say so); any other key's value is read as a command where it can be,
  and a key that cannot be read sends the call to the position test; `hooks/shell.py` reads an unquoted
  here-document's substitutions as inner. The spec's D3 sentence is written from the same table. Test: a
  differential, key family by value (benign, git-bearing, unreadable) by verb (read, judged), from the worktree
  and from the root. The unit's third round puts back only the rule for keys that end in `.program`.
- `origin-verdict` (P4): from the unit origin-manifest (P1): `WR-origin-manifest-13`: until you wire PostToolUse for
  `Workflow`, every `vsdd doctor` run on a sound install prints `origin.install.wire` as a warning with a remedy
  that cannot remove it. With your wire: replace the `like_sound` comparisons of the wire line in
  `tests/unit/test_origin_manifest_install.py::TestDoctorRow` (and the Bash case's comparison with the sound copy)
  by an assertion that the sound copy shows no `origin.install.wire` line, and drop the known-line sentence from
  `rewrite/spec/commands/doctor.md` and from the docstring of `doctor/checks_origin.py`. Break: the registry's
  PostToolUse row removed, and that test fails.
- `prelude` (B4a, B5): from the unit origin-manifest (P1): `WB-origin-manifest-1` (OM-1; the remainder of `D36-5`):
  in `rewrite/spec/packaging/build-step.md`, 'tools/build.py generates six things' becomes seven; 'The build
  generates nothing for the hook runner from the workflows:' becomes 'From the workflows the build generates the
  workflow manifest for the hook runner ([[packaging:workflow-manifest]]), and no step names:'; the table of
  generated files gains the row for `py/vsdd/hooks/workflow-scripts.toml`. The probe of `D36-16` agreed, so the
  prelude keeps its two non-ASCII characters and the manifest's `ASCII_ONLY` is false.
- `flags-story` (F2): from the unit rules-secrets (H2): `WR-rules-secrets-F2-1`: `rules/secrets.py` percent-encodes a
  planted name's value through the private `events._percent_encode`. With the bridge of planted secret names you
  fill (`named_secret_variables`), `events` gains a public `percent_encode` (its tie test to
  `urllib.parse.quote` moves with it), or `secret_values(env, names=())` folds the planted names into the one
  mask list and the rule keeps no encoder call of its own.
- `flags-plan` (F5): from the unit flags-core (F1): `WB-flags-core-5` (FC-6 of its plan): `config.leaf` answers None for
  every `flags.*` key until you add the leaf form `flags.<k>` for the person's keys (`ST.PERSON_KEYS`), with the cross
  test through the real loader; until then `vsdd config set` cannot set a flags key and a refusal's remedy names
  the editor.
- `survey-build` (S3): from the unit spike-bounds (H8, C2): `SB-5`: the admission store deletes nothing, so the session
  files under `<state>/local/hooks/spikes/` of sessions that are over stay until a survey removes them: that
  removal is yours ([[record:spike-admission]], the writes paragraph; [[topic:spikes]]).
- `rules-bash` (H2): from the unit spike-bounds (H8, C2): `WR-spike-bounds-F2-2`: the recursive branch of
  `rules/auto_allow.py` judges the wall row's own `read_deny`, where read-walls judges the joined list (for the
  spike row, the row's list with the ledger entry's: `read_walls._deny_list`). It reads the joined list, with a test
  in which an entry denies a class the row does not name and the recursive command is not auto-allowed.
- `survey-build` (S3): from the unit survey-story (S3, S4): four things it left you. `WB-survey-story-2` (SS-1): the
  two hunks in `state/survey.py` (the hold in `_decision_refusal`, the stale reopening at the unmet-precondition
  return) and the story checkpoint's call of `surveys.push_rows` move into frame rows (`SP-F4`) when the story
  survey and checkpoint join the row tables. `WR-survey-story-C1-4` part 2: the three typed queries for active
  amendment requests (`surveys/feature.py`, two; `state/preconditions.py`, one) move onto
  `requests.amendments_active(root, <the frame's cycle>)`, with a test of two open cycles and the all-cycles query
  as its break. `WR-survey-story-F1-1`: the docstring of `surveys/steps.py::checkpoint_push` names `_push_gap`,
  which is gone. `WB-baseline-SP-1`: with the story stage's call of the baseline's take job, the sentences for
  `commands/survey.md` that the outcome entry of that id in `widen-survey-story-fix.json` writes out, and the link
  `[[record:baseline]]` in `story-life.md` at the stage where the baseline is taken.
- `gate-release` (G6b): from the round fix-schemas (C1): the evidence schema declares the wave record's fields now
  (`base`, `table`, `checks` with `{passed, seconds, exit}` a check and the inner objects open, `failed`, `skipped`),
  none required, and `failures` is gone from the design copy; your record's `checks` (`{passed, stamp, run, rows}`)
  and `base` fit them as declared. Yours with your own fixture, `fix-schemas-C2-1`: in
  `tests/unit/fixtures/schemas/evidence-record/valid_wave.json` the example `skipped: {build: 'not built yet'}` is a
  reason no wave record carries (a record's reasons are `due()`'s, `commands.build is not configured` for the build
  row); the fixture takes the real reason and `test_wave_record_fields_are_declared` of
  `tests/unit/test_schemas_widen.py` asserts that `not built yet` is no value of the map (break: the old value back).
- `wf-ingest` (W9): from the unit agents-analysis (A3): `WB-agents-analysis-1`: no step and no skill names the method
  `ingest-synthesis`, the one method that writes `synthesis.md`; the unit ships it (its D9). A step of `ingest.js`
  (or the map step's second pass) names it, and `rewrite/spec/tables/step-methods.toml` gains its row.
- `skills-tools` (K3b): from the unit agents-analysis (A3): `WB-agents-analysis-2`: `rewrite/spec/skills/research.md`
  still says the result carries `sources_count` and `tools_used`; the facts go in the summary (`Sources:`, `Tools:`),
  and the skill body names the method and the research directory as the unit's D2 and D11 have them. And the skill's
  half of `WB-agents-analysis-4`: `rewrite/spec/skills/retro.md` says who gathers a retrospective's facts (pass
  counts, findings by perimeter, spikes, failures) and puts them inline in the task, since every wall row denies
  the researcher the runs (the workflow's half is `wf-release`'s, wave 5).
- `gate-sweep` (G7): from the unit wave-checks (G6a): `WB-wave-checks-2` (its plan's WC-2, part of `P3COV-04`):
  `rewrite/spec/commands/gate-sweep.md` says the fidelity check runs "(when service clones exist)", which a gate
  cannot know; the wave gate's page words it "when it is set" (`commands.fidelity`), and your page takes the same
  words, with the sweep's part of the `commands.fidelity` row of `rewrite/spec/tables/config-keys.toml`.
- `wf-spike-discover` (W1, W10): from the unit agents-product (A2a): `WB-agents-product-4` (its D12): 10 is best on
  every dimension of an idea's score, "least effort" as much as "best withstands challenge", because the discover
  script takes a geometric mean; `methods/score-ideas.md` says so and no spec page does. W10's spec page states it
  once ("10 best on every dimension; the script takes a geometric mean"), and `score-data.value` stays a number.
- `skills-control` (K1): from the unit doctor (T1), which built its halves of three findings and left `setup`'s:
  `ORCH-7`: `setup` checks, read-only and through `host.protection`, that the integration and the release branch are
  protected on the host, and says so loudly when they are not; it protects nothing on the host (the decision on
  ORCH-7 asks for a check, not a write). `P3COV-13` (the doctor plan's F3): `setup` says that a person creates the
  remote and sets `delivery.mode = "pr"`; a step that creates a remote is a new capability and is not built.
  `P3COV-12` (F3): `setup`'s step that registers the project's Storybook server under the name `storybook`.
  `doctor`'s own lines for the three are built: read them (`doctor/checks_delivery.py`, `checks_project.py`) and
  word `setup`'s sentences to them.
- `prelude` (B4a, B5): from the unit spike-bounds (H8): `WR-registers-spikes-14` and `WR-spike-bounds-2`: `runSpike`
  labels a spike step `spike <n>: <step key>` and carries vsdd's run id (`RUN.id`, the form `r-YYYYMMDD-HHMM-xx`) in
  the label, where today it carries the question's first 48 characters. The rule `spike-bounds` reads the step
  journal for the step key only and does not compare runs: the platform's run directory (`wf_<8 hex>-<3 hex>`) is
  not vsdd's run, and its third round took that comparison out. When your label carries the run, the rule's side
  (parse the run from the label, compare it with the opening's `--run`, the code `asker_mismatch`) is a hunk of
  `rules/spike_bounds.py` and of its spec page that you name in your return; the acceptance tests are the three of
  `WR-registers-spikes-F1-1`, run against the shipped label with the journal in a platform-named run directory.

## Spec texts the spec pass did not apply (`RESOLUTIONS.md` section 4)

The round `widen-wave3-spec-pass` applied items 2, 4, 5, 6, 7, 9, 11, 12, 13 and 14; item 3 was applied on
2026-11-28, once `auto-allow` had landed. Held, or handed to a unit:

- `origin-verdict` (P4): item 1 (OV-1) **is applied on the trunk** (2026-11-28, the round `widen-spec-round-2`, finding
  `W3SP-6`; every part, measured against the trunk's tests): the two event types and `launches_pruned` in
  `tables/event-types.toml`; the `PostToolUse` row and eight events in `tables/events.toml`; `[rules.script-origin]`
  directly above `[rules.step-results]` in `tables/rules.toml` (its tools cell names SessionStart, as your plan's 3.3;
  a comment says why the row stands there); 18 rules and eight events in `overview.md`, `topics/hook-runner.md` and
  `topics/hook-wiring.md`; the link in `topics/rule-model.md`; the optional property `origin` in the design copy of
  `schemas/caller-marker.schema.json` (its `state` a string that points at the codes table, not an enum). The tests of
  the trunk allow documented rows that the code does not yet emit or register, so the spec is ahead of the code until
  you land: your registry row, your events and your marker property must match those texts word for word, or you
  correct the text in your own spec hunk and say so. Yours still: the shipped copy of the caller-marker schema (the
  property, and the enum of `state` if you type one); `rewrite/spec/rules/script-origin.md`, which does not name
  SessionStart yet; and the layout of `topics/hook-runner.md`, which has no line for `origin.py` and `launches.py`.
  What the round's confirmations found beside it in those tables and pages is fixed (`widen-spec-round-2-C1-1` to
  `-C1-4`, `-C1-7`: `rewrite/findings/outcomes/widen-spec-round-2-2.json` says what was done).
- `rules-bash` (H2): item 3 is applied on the trunk (2026-11-28 06:42, the round `widen-wave3-spec-item3`, finding
  `W3SP-5`). `rewrite/spec/rules/auto-allow.md` now says, at the end of the bullet of the form `git`: "The form
  reads `git` alone: the host tool's read commands, which the family `git-read` also holds
  ([[table:command-families]]), get no permit from the row's `commands` and meet the ordinary permission
  prompt." Measured on the rule as built: 14 host-tool reads got no permit in 56 runs (the implementer and the
  main session, `core` and `extended`), and their git twins were allowed. Two things for you: the family holds
  the host tool's reads (the family table, D41 answer 8, your 3.5), and RB-2 only withholds this rule's permit;
  and one host-tool call is approved as built, by the form `command` at `extended`, when the project itself
  configures it under `[commands]` (D5; measured with `lint = "gh pr view"`). No case of the trunk holds the
  sentence yet: your test `Ta::no_permit` does.
- `flags-plan` (F5): item 8: you give the line of `rewrite/spec/topics/state-layout.md` that lists
  `local/flags.json`, F-FILL's memory.
- `survey-build` (S3): item 10: you record the sentence for `rewrite/spec/records/run.md` (`P3REQ-07`
  part 4, SB-F9) when that record exists; otherwise it is `close-out`'s.

## For the orchestrating session at a cut (`RESOLUTIONS.md` section 3, items 5 to 7 and 9)

Not bullets for a unit until checked against the trunk; each becomes a line above when its unit is cut.

1. `gate-release`, `flags-story`: does the reader of `PartRow.story_gate` lie in `G/gatelib.py`? If not,
   `gate-release` has no hunk there and `flags-story` need not wait for it.
2. `flags-story`: where `check` of `R/secrets.py` takes its call after `rules-bash`'s rewrite.
3. `wf-plan`: whether `vsdd gate plan` answers `metrics.lacks` in a cycle with no story (question 2 of its
   plan).
4. `survey-upkeep`: the step names of `discover.js` and `ingest.js` as built, for its 3.8.
5. `survey-build`, `team-sync`: cut from a base that holds seam 3.
6. Before `rules-bash` is cut (`ORDER.md` 9.2): a fix round on the trunk makes the driver pass empty
   attribution keys (`next/tests/e2e/probe.py::_command`: the `--settings` value becomes
   `{"sandbox": {"enabled": false}, "attribution": {"commit": "", "pr": ""}}`) and sees that the story-ready
   project writes no `.claude/settings.local.json` with an `attribution` key; and RB-5 is on the trunk
   (`agents-builders` and `agents-support` of wave 2, whose launch notes carry it).
7. The root `.github/workflows/next.yml` is generated (`python3 -B rewrite/tools/gen_next_yml.py`): it is
   run again after `team-sync` and `team-harness` land, so that the root file gains the jobs `git-floor`
   and `team`. Its first push with them is probe P10-11, and the push waits for the user's word.
   The generator refuses a run line that names git until it is in `REVIEWED_GIT_LINES`: the planned `team`
   job has three such lines (`apt-get install ... git openssh-server ...`, `have="$(git --version)"` and one
   more; the generator names them), read each and add it. `ORCH-16`: the documentation does not say that the
   workflow-level working directory reaches a container job's run steps; P10-11 shows it, and if it does not,
   the generator gains a rule for container jobs.
8. `spike-bounds` (wave 2) is cut after probe P10-13; its note is in `../wave-2/LAUNCH-NOTES.md`.

## Probe round 10 (`RESOLUTIONS.md` section 5)

Run and checked independently on Claude Code 2.1.332 on 2026-11-27. `rewrite/spike/probes-round-10/CHECK.md`
holds over each group's `RESULTS.md`; the settled behaviours are platform items 100 to 108
(`rewrite/spec/topics/platform-proven-8.md`: 100 is P10-1, 101 P10-4, 102 P10-5, 103 P10-6, 104 P10-7, 105 P10-8,
106 P10-9, 107 P10-10, 108 P10-13). The lines below are the check's list for the session that cuts
the units (its section 6), unit by unit.

| Probe | Unit | Answer |
|---|---|---|
| P10-1 | `skills-control`, `skills-authoring`, `skills-tools` | Yes, in all three cases |
| P10-2 | `skills-tools` | Not run: it needs the built forks |
| P10-3 | `skills-control` | Not run: it needs a real `drive` session with two built `wf-*` units |
| P10-4 | `prelude` | No: `budget.total` is always null |
| P10-5 | `wf-ingest`, `wf-plan` | Yes: twenty steps are not refused; at most `min(16, CPUs - 2)` run at once |
| P10-6 | `wf-spec` | Yes (one valid run) |
| P10-7 | `flags-plan` | No: a hook does not see such a variable |
| P10-8 | `spike-walled` | Yes |
| P10-9 | `origin-verdict` | Yes as observed in three cases; "always" is not shown |
| P10-10 | `wf-spike-discover` | Yes |
| P10-11 | `team-sync`, `team-harness` | Not run: the first push waits for the user's word |
| P10-12 | `delivery-governed` | Not run: it needs a repository the user names (`rewrite/STATE.md`, item 22) |
| P10-13 | `spike-bounds` (wave 2), then `spike-walled` | No on all three questions; the label is readable another way (`STATE.md`, item 24) |

- `prelude` (B4a, B5): P10-4 is a no. `rewrite/spec/topics/prelude-steps.md` says that the token floor never
  fires on 2.1.332, because `budget.total` is always null whatever the session's caps or a `+500k` directive
  (`spent()` counts output tokens); no code changes; `SL1-22` closes on that sentence (finding `PR10-steps-2`).
- `wf-ingest` (W9): P10-5 is a yes. Twenty writing steps in one `parallel()` are not refused; at most
  `min(16, CPUs - 2)` run at once and the rest queue. `WIDTH = 8` holds on any host and may rise to 16; no
  batches. Every `parallel()` is given thunks, never promises: an array of promises throws.
- `wf-plan` (W5): P10-5 is a yes: the twenty-step write stage is one `parallel()` as planned. Every
  `parallel()` is given thunks, never promises: an array of promises throws.
- `wf-spec` (W4): P10-6 is a yes: D13 as planned. `feasibility`, `clones_required` and `port_candidates` stay
  untyped and are read with a type test; no schema joins the registry; D40 answer 23 stays closed.
- `flags-plan` (F5): P10-7 is a no. The sentence for `rewrite/spec/config/flags.md`, in the check's wording:
  hooks, and so the briefing, never see a variable that only the Bash tool's start-up files set, so the
  briefing's key warning is a lower bound; `vsdd status`, run through the Bash tool, sees what that shell has
  and is the fuller check (write "the fuller check", not "the full check"). Finding `PR10-session-1`.
- `spike-walled` (S6, H8, C2): P10-8 is a yes: build SW-6 (`.claude/worktrees/` in `mount.ensure_excludes`);
  the bound blocks a search from above while the exclude line is missing, and the limit keeps that clause.
  S3 stays open with its limit sentence until the step-key admission is built (P10-13; the unit spike-bounds
  of wave 2 carries it, `rewrite/STATE.md` item 24).
- `origin-verdict` (P4): P10-9: cut as planned, with no `platform_unrecognised` fallback for this path. The
  order of the `began` line and the next step call rests on margins of seconds (4.2 s, 4.9 s, 44.5 s in three
  cases), not on a shown guarantee.
- `wf-spike-discover` (W1, W10): P10-10 is a yes: as built. D5's text grammar and the `--` separator are
  unchanged; a mission may hold double quotes and `--`. In 3 of 4 probe sessions the model replaced the named
  workflow with an inline script of its own: keep the run record's script check (platform item 50) wherever
  it matters that the shipped workflow ran.
- `skills-control` (K1): P10-1 is a yes: F-b as written (`Arguments: $ARGUMENTS`), no fallback sentence. P10-3
  is still owed after your unit and two `wf-*` units are built.
- `skills-authoring` (K2): P10-1 is a yes: F-b as written (`Arguments: $ARGUMENTS`), no fallback sentence.
- `skills-tools` (K3b): P10-1 is a yes: F-b as written; the two forks stay typed `context: fork` skills, with
  `$ARGUMENTS` once on the labelled line of the task. P10-2 is still owed after your unit is built.
- `rules-bash` (H2): three more from the unit rules-order, by its owner record of 2026-11-29
  (`rewrite/findings/pending/outcomes--orchestrator-widen-rules-order.json` until it lands). `WB-rules-order-1`: a
  substitution inside a `for` or `case` header is not read and the position scan still sees its git words, so
  `for f in $(git ls-files src); do wc -l "$f"; done` is refused as `opaque_git` at the project root on the
  integration branch; give the header its own inner reading. `WB-rules-order-2`: a here-document's body keeps its
  delimiter's line, one phantom segment; cut the body at the delimiter line's start in `hooks/shell.py`.
  `WB-rules-order-4`: `git $(echo -C) <guarded root> commit -m x` from outside the project passes (a limit that
  `rules/merge-guard.md` states); you may unite a substitution's literal output with the outer option words.
  Not yours: the resolver of a git directory (`widen-rules-order-r4-C2-1`, `-C2-2`, `-C2-3`) is the round
  `fix-rules-order`'s, cut after rules-order has landed.
- `rules-bash` (H2): from the seventh round of rules-secrets (`STACK-rules-secrets-1`, 2026-11-29): when you are
  cut, `tests/unit/test_delivery_pr_host.py::test_tool_named_once` already exempts `rules/secrets.py` by its path and
  holds the quoted word there at exactly one statement, the program-name comparison of `_credential_block` (a count
  beside the test). That is the ruling of `RESOLUTIONS-rules.md` 1.1 (WG3-rules-9), made early because the landed
  test failed wherever rules-secrets was on the tree. Your hunk in that test takes the exemption of `merge_guard.py`
  out and nothing more; your plan's `Th::tool_named_once` ('no file but `HO` and `SEC` names the tool') is the test
  as it then stands. If your `SEC` hunk adds or moves a statement that spells the quoted word in `rules/secrets.py`,
  the count fails: read the name through the host module. (The sentence above about a round `fix-rules-order` is
  overtaken: those three entries are made in rules-order's fifth round.)
- `story-rest` (W2): from the orchestrating session's finding `ORCH-31` (a real story run of 2026-11-29 ended
  partial with a clean review): the adversary returned its step without `loop` and `pass`, the script's test of a
  usable result (`step` in the story workflow: name, subject and method only) took it, and the verdict reader
  counts no review record without a pass, so the delivery found no verdict. The step-results rule refuses such a
  result from the fifth round of rules-order on. **Corrected at 17:21 on 2026-11-29: the script's side is not
  yours.** The test of a usable result is the prelude's `step()` (`workflow-lib/prelude.js`), stamped into every
  script, and the prelude's third round makes it (`ORCH-33`: a result whose `step.loop` or `step.pass` differs from
  the identity the step was given is unusable, and the step is started again as for a wrong name). Yours: every
  stub of a reviewing, fixing or arbitrating agent in `tests/workflows/story_scenario.mjs` returns the step object
  as its brief gave it, loop and pass included.
- `survey-build` (S4): from the unit delivery-governed (G4b), `G4B-4`: `state/packets.py` (line 219 at its build)
  quotes `needs_person` only for a refused delivery. Quote the waiting answer's `needs_person` too when the
  closure's `delivery.state` is `awaiting_merge`, so that a packet says which person a waiting merge needs
  (configured, dependency or protected_path). Its cross test `tests/cross/test_survey_build__delivery_governed.py`
  is collected and skips until you are on the tree: it asserts `descope`'s answer (`state` `descoped`) and the
  closure (`state` `closed`, `descoped` the decision `merge.<story>@<cycle>`), your D2; make it run.
- `story-rest` (W2): from the unit prelude (B4a, B5), closed on 2026-11-29 and below you. Read as built before you
  write: `workflow-lib/prelude.js` (`converge` with `direct`, `holder` and `walled()`; `gated()` with `each`; `relay`
  and `JOB_COMMANDS`; `runSpike`; `notOnPath` and `NOT_ON_PATH_SUMMARY`, which are the prelude's now: their
  declarations left `story.js` with hunk H10), and `tests/workflows/{harness,story_scenario,story.test,universal.test}.mjs`
  as its hunks H1, H2 and the universal profile left them (`UNIVERSAL`, `surveyConfig`, `stampedTempWorkflow`,
  `shippedWorkflows`, `universalProfile`, `seedFor`, `argsFor`). Passing `direct` is yours (your S4), as planned. As
  built: `converge`'s fix input is taken again from the open findings after the rulings; without `holder` a walled
  finding is withheld from the fixer and claimed `held`; `gated`'s E4 reads every entry of the attempt. `WB-prelude-5`
  is yours: through the typed `survey.config` the harness refuses a config of another shape before the script reads
  it, so the shape test of `story.js`'s `tier_override` block is dead; read the typed members directly, and H2's
  test, which reads `run.error` now, stays as it is.
- `survey-build` (S3): from the unit prelude (B4a, B5). The survey's `config` is typed: `tier_override` is `null` or
  `{model, effort}`, three members are required, and both empty builders (`state/survey.py::_empty`,
  `state/surveys/__init__.py::_survey_empty`) take it from `cli/dispatch.empty_of("survey")["config"]`; every survey
  your frames answer returns that shape, and `schemas/survey.schema.json` refuses another. `WB-prelude-7` is yours:
  the survey returns a directed unit's open findings, so that `converge`'s `direct` can run the fix first without a
  review pass (the premise of the prelude's D1). `WB-verdicts-rest-2` is yours (verdicts-rest left it for S3 and
  survey-story closed without it): the story survey replaces each waiver word `walled:<12 hex>` with the walled
  finding's own key before the script reads `waived`; test: a waived walled finding reaches `converge()` as advisory;
  break: hand the raw waiver words. The conformance cases `j10` and `j11` hold `judge()`'s side of it.
- `wf-spec` (W4), `wf-plan` (W5), `wf-ingest` (W9), `wf-spike-discover` (W1, W10): from the unit prelude (B4a, B5),
  below you. Your plan was written against its promises; the code holds. Read as built before you write:
  `workflow-lib/prelude.js` whole, `tests/workflows/harness.mjs` (its validator reads a `oneOf` of `null` and one
  other type; `surveyConfig`, `stampedTempWorkflow`, `shippedWorkflows`, `universalProfile`, `HOLDERS`) and
  `tests/workflows/universal.test.mjs` (tests u1 to u13 run over every shipped script by its profile, with
  `seedFor(file, profile)` and `argsFor(file, profile, text)`: your script joins by the `UNIVERSAL` export of its own
  scenario module, which `universalProfile` reads, and u10 plants in it too). As built: `gated()` takes `each` (E1 to E4; E4 reads every entry of the attempt);
  the relay's job line follows `JOB_COMMANDS`; `runSpike`'s unnamed label is `spike <n> <run>: <stepKey>` and its
  named form `spike <mode> <name>`; `CLOSE_RESERVE` is generated from `config.py`; `rewrite/spec/tables/step-methods.toml`
  holds three more rows (plan/review, ingest/synthesize, test defects in a delivery round), and the lint literal
  `STEP_WORKFLOWS` of `tests/lint/test_agents_analysis_files.py` names the workflow of a method's step: a row you
  add there is a named hunk. The prelude is at its cap of 400 lines by `check.py`'s measure: you add no line to it;
  what your script needs of it and does not find is a finding with the text, not an edit. For `wf-spike-discover`:
  `spike.js`'s call of `runSpike` is yours (`P3REQ-11` part 2).
- `gate-sweep` (wave 3): from the unit gate-release (G6b), `GR-5`: the release gate re-uses gate-wave's proof
  that the integration worktree is set under the delivery lock (`gates/gate_wave.py`) and the mutation check's
  placeholder constant (`gates/checks/mutation.py`). You are the third gate: do not make a third copy. Take
  both from one shared home, a context manager in `gates/gatelib.py` for 'the integration worktree under the
  lock' and a home for the placeholder outside the wave-checks module, with the wave gate and the release gate
  moved to it in the same hunk if your lines allow, or named as a hunk in your return if they do not. Not
  yours: the public names of `gate_wave.py` and `checks/mutation.py` that the release gate reads by underscore
  (`WR-gate-release-F1-1`, `-F1-2`) are the round `fix-gate-release`'s, cut after gate-release has landed.
- `flags-story` (F2): from the unit gate-release (G6b), `GR-6`: the description of `checks` in
  `schemas/evidence-record.schema.json` names what wave records carry; say 'wave and release records', and name
  what a release record's checks hold (`passed`, `stamp`, `run`, `rows`) and what the record carries (`base`,
  `route`, `patch_id`, `flaky`). The fields fit the schema as declared; only the description is behind.
- `survey-build` (W7): from the unit gate-release (G6b), `WR-gate-release-F1-3`: the comment above the fixtures
  in `rewrite/spec/tables/routes.toml` (line 41 at its build) still carries the trivial route's verify as an
  unresolved disagreement. Replace the sentence with: 'the disagreement over the trivial route's verify (2.4
  "suite and traceability only" against 2.9.6 "baseline only") is settled by decision D40, answer 3: trivial
  runs the suite and traceability (verify.md 2 and commands/gate-release.md agree).' Its cross test
  `tests/cross/test_survey_build__gate_release.py` is collected and skips until you are on the tree (promises
  2 and 3 of wave-3/ORDER.md 6.1: `worktrees.target_of` and `surveys.verify.required_checks`); make it run.
- `wf-spike-discover` (W1, W10): from the fourth round of the unit prelude (B4a, B5), `widen-prelude-r4-C2-1`,
  ruled by the orchestrating session on 2026-11-30: the close-mode line of `runSpike`'s named form and the message
  M6 are as built, not as your plan's 3.1 item 6 and 3.3 quote them. The line was shortened to fit the spec
  lint's 400-character line, which the spec page that must copy it is held to: 'close it with the command below
  and a "refused" finding whose answer is "no named spike <name> was open; this call's empty one is closed"'.
  Take both texts from `rewrite/spec/topics/prelude-run-spike.md` (a lint test holds the page to the prelude,
  line for line), quote neither from your plan, and let your test of closing a name that was not open assert
  the built message; break: reword the message in a scratch copy of the stamped script and that test fails.
  Also from that round: universal test 10 holds its marker and claim assertions for a shipped script whose run
  under the universal stubs reaches a review, and exempts one that reaches none only when its own test file
  `tests/workflows/<script>.test.mjs` names a top-level `test(` call whose literal name begins `walls`: if
  `spike.js` or `discover.js` can end before any review under the universal profile, its wall test carries
  that name.
- `flags-story` (F2), `flags-plan` (F4): from the planning of wave 4, group Gates (`rewrite/plans/widen/wave-4/RESOLUTIONS-gates.md`,
  Q3; `WG4-gates-3`), carried at the wave's planning close on 2026-11-30: the unit `flags-jobs` of wave 4 codes
  against five public names of your modules, in exactly these forms; build them so, and say in your return
  where each stands. In `flags-story`: `SCK.Item(path: str, line: int, key: str, fallback: str | None)`, the
  element of `Found.items` that `SCK.reads` and `SCK.bypasses` return (a read: `key` is the group `key`, `""`
  for an unkeyed read, and `fallback` is the text the group `default` captured, `None` where the matching
  pattern has no such group; a bypass: `key` is the pattern's group `key`, `""` with none, and `fallback` is
  `None`); `SCK.Entry(path: str, line: int, key: str, value: str | None)`, the values of `Entries.by_key`
  (`value` is what a definition pattern's group `value` captured, `None` with none); `SCK.normal(value: str)
  -> str`, the comparison form of your D6 (casefolded, one pair of quotes stripped); and
  `flags_story_project.product`, in `tests/unit/flags_story_project.py`: the callable that file hands to
  `story_ready.make_project(product=)` (the tally sample with an interface module, a definitions file and a
  suite setup reading the override variable). In `flags-plan`: `PC.remove_when(text: str) -> tuple[str, str]`,
  `("date", "<yyyy-mm-dd>")` or `("after", "<id>")` by your D7's grammar; any other text raises
  `ArtifactError`; whether the id names a story or an epic is the caller's question. A name you cannot give
  in that form is a finding with the reason, not a different name.
- `survey-upkeep` (S3): from the unit wf-ingest (W9), `WI-1`: the packet rows of an ingest close are yours, in
  `row_ingest_packet.py` as your plan's 3.8 has them (`RW` S1f): the `Low confidence:` line of the synthesis
  record, the critical findings of the security step's record, and the baseline's parts (`baseline_parts`). The
  cross test `tests/cross/test_survey_upkeep__wf_ingest.py` of wf-ingest holds the three lines and skips, naming
  your unit and the promise, until you stand on one tree with it: make it run, and do not weaken it; where it and
  your plan differ, say which holds and why in your return.
- `flags-story` (F2): from the unit story-rest (W2), built on 2026-11-30, the provider of promise 9 (RW S4): the
  story script reads `u.review_items` and a passing green entry's `metrics.flags.review_items` (its `flagItems`),
  names each item to the reviewers and counts an item covered only when a review checked it; until your unit
  makes both real on real units its scenarios supply them, and a story behind a flag does not converge. Read
  `workflows/story.js` (`flagItems` and its update in `takeGreen`) and `tests/workflows/story_rest.test.mjs`
  (`sr::flag items`) as built before you write either key.
