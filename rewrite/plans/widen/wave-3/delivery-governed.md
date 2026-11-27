# Unit plan: delivery-governed (wave 3, package G4b)

Brief `SP/packages/G4b.md`; spec `SP/topics/governed-delivery.md`, `SP/commands/story-new-fix.md`, with
`SP/commands/story-deliver.md`, `SP/topics/{decisions,human-stops,wave-script}.md`, D38, D41. Base:
trunk `8e1bbf81`. **Against code:** `D/`, `S/`, `C/dispatch.py`. **Against promises** (not on the
trunk): `DP` = `../wave-2/delivery-pr.md`; `GW` = `../wave-2/gate-wave.md` 3.4; `VR` =
`../wave-2/verdicts-rest.md` 3.3; `CY` = `../wave-1/cycles.md` 3.1, 3.2; P8 of
`../wave-2/ORDER.md` 6.1; this wave's, `RG3` = `RESOLUTIONS-gates.md` section 2, read with this
plan (Q6 to Q10; D7 replaces Q12). Builds on `rewrite/plans/step-4/delivery.md`. Paths as
`../ORDER.md`; `SP` = `rewrite/spec`; `FX` = `U/delivery_fixtures.py`; `gn`, `gd`, `gp`, `nf`, `gc`
= `U/test_delivery_governed_{need,deps,pr,newfix,cmd}.py`.

## 1. Scope

**1.1 Built by this unit.** Row 11 of `vsdd story deliver` as a measurement: what waits for a person
(a protected path, a dependency beyond the approved list, `delivery.merge = "human"`), the answer
`awaiting_merge`, and the reading of the settled `merge` decision, in local and `pr` mode; dependency
detection over five manifest forms; closing a descoped story's pull request; a `hotfix/<version>`
target, pushed once in `pr` mode (D7); `vsdd story new-fix` in three modes, with the maintenance
cycle.

**1.2 Already there** (read at the base). Row 11 refuses what would wait ("governed delivery is not
built yet"), counting any touched manifest; `_after_run` reads a change it cannot list as no file
(`... or []`). The schemas, `decisions.KINDS["merge"]`, `decision_open(digest=, dependencies=)` and
`WF/story.js` know `awaiting_merge` and `merge`; nothing opens or reads the decision.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| Opening `merge.<story>`, descoping, `open_pr`; adoption, the `conflict` unit; `maintain`'s one batch decision | `survey-build`, by 3.2; `survey-upkeep` (3); `wf-maintain` (4), G4B-7 | The wait is recorded; undecided, the next delivery waits again (`gn::undecided`); one decision a story |
| `hotfix/<version>` made locally, merged back; claims; flag cleanup; a hub | `survey-build`; `release`, `team-claims`, `hub-state` (4); `flags-lifecycle` (5) | An absent target is row 12, or D7; `new-fix` refuses a `multi` run (`nf::refusals`) |
| Version ranges; other manifests | `BACKLOG.md`, by G4B-6 | Wait for a person (`gd::unread`) |

**1.4 Ordinary use.**

| # | Row (the file that leads to it) | Result | Test |
|---|---|---|---|
| 1 | `story.js`: `vsdd story deliver --story <id> --run <id> --wait 540 --json`; source and tests only | `merged`, as at the base | `U/test_delivery_local.py`, unchanged |
| 2 | The same; the story edits `.github/workflows/ci.yml`, adds an unlisted dependency, or `delivery.merge = "human"` | `awaiting_merge`, exit 0, nothing merged, 3.2's closure | `gc::launcher`, `gn::worked` |
| 3 | A person typed `/vsdd-factory:decide merge.<id> approve`, or `reject`; the story runs again | `merged`; `refused` 11b | `gc::launcher`, `gn::rejected` |
| 4 | `pr` mode, rows 2 and 3 | Pushed, CI green, then `awaiting_merge` with `pr`; approved: merged | `gp::waits`, `::merges` |
| 5 | A hotfix story, local mode | Merged onto `hotfix/<v>` only | `gn::hotfix` |
| 5b | Row 5 in `pr` mode, the remote without `hotfix/<v>` | D7: one plain push creates it, then `merged`; refused: G-T | `gp::hotfix_push`, `::hotfix_refused` |
| 6 | `wave-script.md`: `vsdd story new-fix --wave W-01 --round 2 --run <id> --json`; `verify.md`, `maintain.md`: `--verify`, `--maintain` | Fix stories in `E-0`, admitted, as units | `nf::wave`, `::verify`, `::maintain`, `gc::new_fix` |
| Held | An unapproved need; an approval of another patch; `--maintain` beside a product cycle | Never merged; refused | `gn::worked`, `nf::report_only` |

No corpus: the unit reads no shell text.

## 2. Files

**New.** `D/{governed,dependencies,newfix,cmd_story_new_fix}.py` (3.3 to 3.5);
`U/delivery_governed_{fixtures,oracle}.py`; the five test files;
`X/test_{survey_build,gate_sweep}__delivery_governed.py`.

**Extended.** `D/` is story-path code; every changed statement:
- `deliver._after_run`: the five statements from `from ..state.verdicts import changed_files as
  changed_between` to the row-11 `return` become `need = governed.measure(root, config, story=story,
  cycle=spec["cycle"], tree=tree, base=base, head=head, against=f"refs/heads/{target_branch}",
  target=target_branch)`; `if need.refusal is not None: return _remembered(root, story, run,
  need.refusal, log=ctx.log)`; `if need.waits: return _remembered(root, story, run,
  governed.waiting(need, head=head), log=ctx.log, extra=governed.record(need, head=head))`.
- `deliver._remembered`: the keyword `extra: dict | None = None` and, last in `mutate`,
  `delivery.update(extra or {})`. `DP` promises no wrapper of it: one found in `D/pr.py` at the
  cut hands `extra` on.
- `checks.py`: `needs_person`, `needs_person_refusal`, `_first_match`, `import re` go (callers by
  `grep`: the statements above; row 11 of `DP`'s `pr.deliver`); 3.6's builders are added.
- All three held, passing at the base and unchanged, by `U/test_delivery_local.py`,
  `U/test_delivery_cmd.py::{test_cli_merges_and_prints_every_field,test_launch_sh_cli_merges,test_every_outcome_is_recorded_in_closure}`
  and `U/test_e2e_fixture.py::test_story_touches_nothing_delivery_refuses`.
- `D/pr.py` (`DP`'s, read at the cut): h1, row 11 calls `measure` (`against=N`) and returns only
  `need.refusal`; h2, under `DP` D6's lock, just before the merge: `measure` again; a wait is
  recorded with `extra=governed.record(need, head=L, pr=url)` and answered `governed.waiting(need,
  head=L, pr=url)`; h3, before the target is fetched, `governed.remote_target(ctx, remote, target,
  cycle=<the story's>)` (D7).
- `D/__init__.py`: its docstring's list of modules, no import (hooks import the package).
  `D/host.py`: `rules-bash`'s seven tables after `MERGE_ARGV`, its hunk, granted.
  `G/fixstories.py` (`GW`'s): Q10's two hunks. `S/runs.py`: Q9's.
- `U/test_delivery_checks.py::test_needs_person_three_kinds_refuse` becomes `..._wait`
  (`awaiting_merge`, `ok` true, the same `needs_person`); `DP`'s `tf::refusals` loses "a person needed".

**Generated.** None; no schema changes (the closure's `delivery` is open).

**Spec files.** `SP/topics/governed-delivery.md`: a section "What the tool measures": D1 to D7, 3.2,
5.4's grammar, D5's limit. `SP/commands/story-new-fix.md`: 3.5, D8 to D10. Others' sentences:
section 6.

**Not touched.** The rest of `S/` (`survey-build`'s), `WF/`, `TW/`, `E/`, `P/schemas/`, `P/templates/`,
`V/config.py`, `R/`, `D/{host,remote}.py`, `FX`, `DP`'s fixtures and double.

Test support: `U/delivery_governed_fixtures.py`, on `FX.deliverable` and `DP`'s `deliverable_pr`;
decisions are opened and settled through `decisions.decision_open` and `story_progress.decide`; the
stand-ins of `VR` and N9 live there, and 9.7's remote. One project holds `pkg é/package.json`.
Fixtures are tracked.

## 3. Interfaces this unit provides

**3.1 `vsdd story deliver`.** As built; every path carries `delivery-data`'s ten keys from
`deliver.work`. New: `awaiting_merge`, `ok` true, exit 0, with `needs_person`, `detail`,
`reviewed_sha` (the head), and `pr` in `pr` mode; `refused` by 11a, 11b or G-T, `ok` false, exit 1,
`error`.

**3.2 The records, promised to `survey-build` and `story-rest`.** A wait leaves in the closure's
`delivery`, by one `closure_update`: `state`; `needs_person`, the first unanswered of `configured`,
`protected_path`, `dependency`; `detail`; `run`; `at`; `head`; `patch_id`
(`gate_evidence.patch_id(tree, base, head)`, or `""`); `dependencies`, entry texts (3.4); `pr`, the
link or `""`. `survey-build` opens `merge.<story>` with that `patch_id` as `digest` and those
`dependencies`, and descopes a rejected one through `close_pull` (Q7, Q8; `ORDER.md` 6.1, promise
5). Delivery reads the `status` and `digest` of `merge.<story>@<cycle>`, and `status`, `settled`,
`dependencies` of every `merge` and `spec` record.

**3.3 `vsdd.delivery.governed`.**
- `Need(kinds: tuple[str, ...], detail: str, dependencies: tuple[str, ...], patch_id: str, refusal:
  dict | None)`, frozen; `waits = bool(kinds)`.
- `measure(root, config, *, story, cycle, tree, base, head, against, target) -> Need`: `against` is
  the ref or commit the story's files are listed against, `target` the branch's name.
- `waiting(need, *, head, pr="") -> dict`; `record(need, *, head, pr="") -> dict` (`head`,
  `patch_id`, `dependencies`, `pr`); `remote_target(ctx, remote, target, *, cycle) -> dict | None`
  (D7; a dict is G-T's refusal). Only `StoreCorrupt` leaves `measure` or `remote_target`.
- `close_pull(root, cycle, story) -> dict`: `{ok, state, pr, error}`, one builder, never raising.
  `ok` true: `closed`, `none` (no pull request; local mode), `already` (found closed). `ok` false:
  `kept` (found merged, or a proof of 5.3 fails), `failed` (`HostError`, `GitError`, P8 not `.ok`).

**3.4 `vsdd.delivery.dependencies`.** `ECOSYSTEMS = ("npm", "pypi", "cargo", "go")`; `Entry(ecosystem,
name, spec)`; `entry_text(e)`: `<ecosystem>:<name> <spec>`; `parse_entry(text) -> Entry | None`;
`read(basename, text) -> Manifest(entries, rest) | None`; `changes(tree, since, head, files, globs)
-> Changes(new, unread)`; `approved(root) -> Approved(entries, any_version, note)`; `LIST_MAX = 20`,
`ENTRY_BYTES = 160`. Only `StoreCorrupt` leaves it.

**3.5 `vsdd story new-fix (--wave <id> | --verify | --maintain) [--round <k>] --run <id>`**
(`needs="mounted"`, `output="survey"`): the survey object, as `wave-script.md` relays it, from
`newfix.result` over `dispatch.empty_of("survey")`; set: `ok`, `error`, `run_id`, `workflow`,
`subject`, `cycle`, `project_dir`, `plugin_root`, `units`. Only `Refuse` leaves `run`.

| Path | `ok`, exit | `units`; `error` |
|---|---|---|
| Stories written or found again, admitted | true, 0 | The units, `fixes` the finding's key; a line per finding not served |
| Nothing blocks or is fixable | true, 0 | `[]`; `""` |
| The run unknown, ended, `multi`, of another workflow or subject; no open cycle; `--maintain` beside another cycle; a source unreadable (5.1); nothing served | false, 1 | `[]`; names it |
| No mode or two; `--round` no positive integer, or absent with `--wave`, `--verify`; an unsafe id | exit 2 | The empty survey object |

**3.6 Messages** (`checks.py`). 11a: `the files <story> changes against <target> cannot be listed:
<git's last line>`. 11b: `<story> was descoped by decision merge.<story>: it is not delivered`. A
wait's `detail`: `waits for a person's merge decision: ` and the reasons, joined by `; `:
`delivery.merge = "human"`; `protected path <p>, ...`; `dependency <entry text>, ...`; `<path> is
not read as a manifest (<why>)`; `merge.<story> was approved for another patch`. G-T: `<target> is
not on <remote>: a person pushes it once (git push <remote> <target>), then run the story again`;
`gp::hotfix_refused` runs that command and delivers. `cycle <id> is open: maintain is report-only
until it closes`. `finding <key>: owner <o> builds no story kind: a person decides` (Q10).

**3.7 Changed promises.** `refused` with `needs_person` set is gone; its one reader by `grep`,
`S/packets.py:219`, is G4B-4.

## 4. Interfaces this unit needs

**At the base**, each opened: `decisions.{decision_read,decisions_list,decision_open,settle_decision}`;
`verdicts.changed_files` (`None` when git cannot say); `gate_evidence.patch_id` (`StoreRefused`);
`globs.glob_regex`; `policy.load("artifacts")["dependencies"]["glob"]`; `gitrun.{git,GitError}`;
`worktrees.branch_name`; `runs.{run_require,run_set}`; `steps.steps_list`;
`cycles.{cycles_open,cycle_read,closure_update}`; `dispatch.empty_of`;
`schema.{is_valid,load_registry}`;
`local.TRAILER`.

**Seams.** Through real code at the cut: `gp` (`DP`), `nf::wave` (`GW`, `admit`), `nf::verify` (`VR`),
`nf::maintain` (`CY`). Each promise is imported inside the function that calls it.
- N1 `DP`: `pr.deliver`'s rows and D6; `host.{plain_run,serves,find,close,Pull,HostError}`;
  `remote.{address,push}`; its one trailer test (5.4 (2)), made public there if it is not;
  `deliverable_pr`, `control.calls`. N2 P8: `remotes.branch_remote(root, branch) -> Choice`.
- N3 `GW` 3.4: `fixstories.fix_units(root, *, cycle, run, origin, groups, criticality) -> (units,
  lines)`, changed here by Q10.
- N4 `VR` 3.3: `verdicts.rebuilt(project, subject, *, workflow=)`: `verdict.blocking`, `problems`. N5
  `CY`: `cycles.cycle_open(project, *, kind, title, request)`, `requests.{request_new,
  requests_list}`. N6 `schemas`: `sweep-data` typed.
- **Same wave.** N7 `survey-build` (Q7): the decision as 3.2 has it;
  `X/test_survey_build__delivery_governed.py`: a wait, the real checkpoint, `decide`, `merged`; a
  `reject`, the real survey, `close_pull`.
- N8, now this unit's own hunk (Q9): `runs.run_set(project, run, *, cycle=<id>)` (`nf::run_cycle`).
- N9 `gate-sweep` (Q6): `vsdd.gates.gate_sweep.sweep_data(project, run) -> list[dict]`. Without it
  `--maintain` refuses `the measured sweeps cannot be read` (`nf::no_sweep_source`);
  `X/test_gate_sweep__delivery_governed.py`.

Provided: 3.2 and `close_pull` (Q8; `ORDER.md` 6.1, promise 4); D7's push to `survey-upkeep`
(promise 17); `new-fix` to wave 4's `wf-*`; `measure` to `release`.

**One home.** Read, not retyped: the protected list, `local.TRAILER`, `deliver.DETAIL_CAP`, the
policy row's path of `dependencies.toml`, `maintain.fixes_per_run`; `nf::severity_tie` holds
`finding.severity` to `[story.frontmatter].criticality`. New shared names: those of 3.3 and 3.4;
the closure keys of 3.2; the form of `dependencies.toml`.

**Facts about tools** (a `mktemp -d` repository, git 2.50.1). F1: `git ls-remote --exit-code --heads
up refs/heads/<b>`: one line, exit 0; a branch the remote lacks: nothing, exit 2; an unreadable
remote: 128. F2: `git show HEAD:nope.json` exits 128; `git ls-tree -z --name-only <c> -- <path>`
prints the path or nothing, exit 0. F3: `git -c core.quotePath=false diff --name-only -z
--no-renames` lists a deleted file and both names of a rename. F4: `git merge-base` of unrelated
histories: nothing, exit 1. F5 (D7's push): `ORDER.md` 9.7.

## 5. Design decisions

- **D1. Two kinds of need.** Bound (`configured`, `protected_path`, a dependency change that cannot
  be listed) is answered only by `merge.<story>` of the story's cycle, stored `approved`, its
  `digest` the story's patch id now. Listed (dependency entries) is answered by the approved list,
  whichever decision approved them: the next story does not ask.
- **D2. An approval is of a patch.** The spec binds `spec` and `release`, not `merge`. A repair
  changes what was approved; a clean rebase does not (`DP` D8). An empty patch id answers nothing.
- **D3. `measure`, in order:** the target ref resolves, else row 12's text; the file list, else 11a;
  `merge.<story>` stored `rejected`, 11b; the needs, in the built order `configured`,
  `protected_path`, `dependency`.
- **D4. The approved list:** `dependencies.toml`'s rows, and the `dependencies` of each `merge`
  record stored `approved` and `settled` later than the newest `spec` record stored `approved`
  (none: all). Stamps compare as text; equal is not later (`D33-7`: M3).
- **D5. "Beyond" is equality of text:** the list holds the entry's ecosystem and name with the same
  `spec`, or `*`. It over-asks, never under-asks. A removal is no change; lock files are not read;
  `dependency_changes = "auto"` reads nothing. Limit, in the spec: a manifest the tool cannot read
  is seen only when `paths.manifests` lists it.
- **D6. Files judged:** a changed file whose basename has a reader, or that a glob of
  `paths.manifests` matches; of the latter a name in `LOCKS` is skipped, any other is not read.
- **D7. The hotfix target** (D41, answer 3; `ORDER.md` 9.7). Local mode delivers to
  `delivery.branch` as built. In `pr` mode `remote_target` reads F1 for a target beginning
  `hotfix/`. (a) Exit 0: the branch is left alone, no push. (b) Exit 2, the story's cycle record
  of kind `hotfix`, and `refs/heads/<target>` at `T`, the commit of its `baseline` tag
  (`refs/tags/<baseline>^{commit}`): one call, `remote.push(ctx, ctx.root, remote, target, T)`,
  `DP`'s push with no `pushed` and no `lease`, so plain (its 3.3); `accepted` goes on, and a call
  killed after it finds (a). (c) Exit 2 otherwise, or a push not `accepted`: G-T. (d) Another
  exit: no push; the fetch that follows answers. Never forced, never a move of a branch that
  exists, never another target branch, never a `git push` of this module's own: D38 and T-NEVER
  stand for every other.
- **D8. `new-fix`'s mode is its run's workflow** (`wave` with the run's subject, `verify`,
  `maintain`); `--round` names the origin (`wave:<W>:r<k>`, `verify:r<k>`, `maintain`) and selects
  nothing.
- **D9. One finding, one story.** "Group" is undefined; a story records what it answers only in
  `source`, so one for several findings is not found again after a restart. Sources: `wave`,
  `verify`: `rebuilt(...)["verdict"]["blocking"]`; `maintain`: the findings in `fixable` of the
  run's last `done` step records with valid `sweep-data`, then of N9. The kind follows the owner
  through the `[[story-kind]]` rows, and an owner who builds no kind is not served (Q10);
  criticality the severity; order severity, key. `maintain` serves `maintain.fixes_per_run` less
  the stories this run admitted.
- **D10. The cycle.** `wave`, `verify`: the run's. `maintain`: an open `maintenance` cycle is joined;
  another open cycle refuses; none, with a finding to serve: `request_new` (title `Maintenance fixes
  of run <id>`), `cycle_open(kind="maintenance")`, `run_set(cycle=)`.

**5.1 When it cannot measure, and unexpected input.**

| Case | Result (test) |
|---|---|
| The target ref, merge-base or file list unreadable | Row 12's text; 11a; never an empty list (`gn::unlisted`) |
| A corrupt decision record; no patch id | The job layer's `""` row; a bound need waits (`gn::corrupt`, `::no_patch_id`) |
| `dependencies.toml` absent, unparsable or outside its grammar; a bad entry text; a `merge` record not `approved` | Approves nothing; the reason in `detail` (`gd::approved`) |
| A manifest unparsable, over 1 MB, not UTF-8 or outside the grammar; `git show` fails | Not read: the story waits (`gd::unread`) |
| A path with a space, `é`, `[`, `*`; the name `@a/b`; 21 entries; one of 161 bytes | Read by `-z`; listed; the last two bound (`gd::odd_names`, `::limits`) |
| D7 (c): a condition unmet; the push not `accepted` | G-T (`gp::hotfix_proofs`, `::hotfix_refused`) |
| `new-fix`: `problems`; a corrupt step record; N9 or `fix_units` absent or raising | `ok` false, exit 1, nothing written (`nf::unreadable`) |
| `new-fix`: nothing to serve; the limit reached | `ok` true; the stories already admitted (`nf::empty`, `::limit`) |

No broad `except`: the catches are `GitError`, `StoreRefused`, `ValueError` (a TOML or JSON error is
one), `UnicodeDecodeError`, `HostError` and, in `newfix`, `StoreCorrupt`.

**5.2 Kill points and shared state.** A wait is one write (`closure_update`): killed either side,
the next call measures again. A decision is settled once (`not_open`) and reopened only by the run's
checkpoint, so an approval read before the delivery lock stands under it. `close_pull` writes
nothing. `new-fix --maintain` writes the request, `cycle.json`, the run's cycle, then `fix_units`
(`GW` 5.2). Killed after the request: the next call finds it by title; after `cycle.json`: it joins
that cycle and sets the run's. `nf::kill_points` raises at each (`newfix._point`) and runs again:
one request, one cycle, each story once.

**5.3 Destructive actions.** `close_pull` closes only when: the closure has no `merged_sha`; a
decision `<kind>.<story>` of the cycle is stored `rejected`; the pull request is open, its head
`branch_name(config, story)`, its base `delivery.branch`, its body holding the story's trailer line.
`gp::close_proofs`: each failing, no `pr close` in the double's log. Nothing else is deleted or forced.

**5.4 Text the unit reads but does not control.** Each a grant; all closed.

1. **Manifests**, by basename; E the entry tables, P the keys that pass unread.
   - `package.json`. E: the pairs of `dependencies`, `devDependencies`, `peerDependencies`,
     `optionalDependencies`. P: `name version description license author files main module types
     exports bin repository scripts engines private type`.
   - `pyproject.toml`. E: the strings of `project.dependencies`, `project.optional-dependencies.*`,
     `dependency-groups.*`, `build-system.requires`. P: in `project`, `name version description
     readme requires-python license authors urls scripts`; `build-system.build-backend`;
     `tool.{ruff,pytest,mypy,coverage}`.
   - `requirements*.txt`. E: each line, a comment dropped (a leading `#`, or ` #` to the end); blank
     lines pass. A line that begins `-`, holds `://` or ends `\`: the file is not read.
   - `Cargo.toml`. E: the pairs of `dependencies`, `dev-dependencies`, `build-dependencies`,
     `workspace.dependencies`, and of those three under `target.*`. P: `package lib bin test bench
     features profile lints`; in `workspace`, `members exclude resolver`.
   - `go.mod`. E: `require <path> <version>`, alone or inside `require (` and `)`, a `//` comment
     dropped. P: the lines `module`, `go`, `toolchain`.

   A Python string is a name `[A-Za-z0-9][A-Za-z0-9._-]*` and the rest, whitespace removed, as
   `spec`; the name lower-cased, each run of `-_.` one `-`. A pair is a name with no space or control
   character and a value: a string is the `spec`, a table its JSON (sorted keys, no spaces). `rest`
   is the document without E and P, as such JSON (`go.mod`: its other lines). A manifest is read when
   it fits this grammar at the merge-base and the head (absent is empty) and `rest` is equal at
   both; its new entries are the head's that the merge-base lacks. Else it is not read and the story
   waits. `LOCKS`: `package-lock.json yarn.lock pnpm-lock.yaml Cargo.lock uv.lock poetry.lock go.sum`.
2. **`dependencies.toml`:** only `[[dependency]]` tables of exactly `ecosystem` (of `ECOSYSTEMS`),
   `name` and `version`, strings; `*` approves any. Else the file approves nothing.
3. **Entry texts in decision records:** `<ecosystem>:<name>`, one space, the `spec` to the end.
4. **Changed paths:** `changed_files`' names, matched whole by `glob_regex`. **Findings:** `owner`,
   `key`, `severity` of schema-valid findings, as whole strings. `ls-remote`: its exit status.

Tests: the rows of 1.4, and `gd::differential`: `U/delivery_governed_oracle.py`, a second reader
written from these sentences, against `read` and `approved` over 400 generated documents a form
(seeded). Forms outside the grammar: one ledger entry, G4B-6.

## 6. Findings

None is assigned (the triage of wave 3; G4b in the ledger; `../wave-2/ORDER.md` 9). Not planned
here: `P3OPS-07`, `P3REQ-07` (`survey-build`); `D33-16`, `D33-7` (M3); `D31-10` (F3). Written here
(`extra-widen-delivery-governed.json`), with the packages and texts of `ORDER.md` 9.8: **G4B-1**
to **G4B-8**; the last is T-NEVER's sentence for D7.

## 7. Tests

Each wait or refusal is first run to `merged` with its reason absent.

| Test | Proves | Break |
|---|---|---|
| `gc::launcher`, `::new_fix` | 1.4 rows 2, 3, 6 through `py/launch.sh cli` | Answer row 11 `refused`; print fewer keys than the survey's |
| `gn::path_table`, `nf::path_table` | 3.1, 3.5 on each path, against the schemas; 3.2's keys | Drop `extra`; build without `empty_of` |
| `gn::worked` | The table below | Count an approval of another patch; compare stamps with `>=` |
| `gn::rejected`, `::undecided`, `::unlisted`, `::corrupt`, `::no_patch_id`, `::hotfix` | 11b; 1.3; 5.1; 1.4 row 5 | Read `rejected` as none; restore `or []`; match `""` as a digest; read `[branches].integration` |
| `gd::readers`, `::rest`, `::unread`, `::odd_names`, `::limits`, `::approved`, `::differential` | 5.4; D4 to D6; 5.1 | Drop `peerDependencies`; compare entries only; use git's quoting; drop a limit; count an open record |
| `gp::waits`, `::merges`, `::descoped` | 1.4 row 4; h2: no `pr merge` logged while it waits; 11b before the push | Answer the wait at h1; skip h1 |
| `gp::hotfix_push`, `::hotfix_left`, `::hotfix_refused`, `::hotfix_proofs` | D7, by `ORDER.md` 9.7's cases: absent, created at `T` by one plain call, once; present, or F1 128, no call; refused, G-T and its remedy; a condition unmet, G-T, no call | Push on exit 0; read 128 as absent; go on when not `accepted`; skip the `T` test; pass `lease=`; a `git push --force` of its own |
| `gp::close`, `::close_proofs` | 3.3; 5.3 | Close without the trailer test |
| `nf::wave`, `::verify`, `::maintain`, `::again`, `::kind_table`, `::criteria` | 1.4 row 6 through the real `fix_units`; a second call writes nothing; D9; Q10's cases | Put two findings in one story; write `fix` for a docs finding; an empty criterion |
| `nf::refusals`, `::report_only`, `::run_cycle`, `::no_sweep_source`, `::unreadable`, `::empty` | 3.5; Q9's cases; N9; 5.1 | Skip the workflow test; open a cycle beside another; answer `ok` true with no source |
| `nf::limit`, `::kill_points`, `::severity_tie` | D9's count; 5.2; section 4 | Count other runs' stories; make a second request; change a word |
| The two cross tests | N7; N9 | Not run |

`gn::worked`, by hand from D15's sentence in governed-delivery.md and the `merge` row of
decision-kinds.toml:

| # | Project | Answer |
|---|---|---|
| 1 | `merge = "auto"`, source and tests only | `merged` |
| 2 | `merge = "human"`; approved for this patch; one more commit | Waits, `configured`; `merged`; waits |
| 3 | `.github/workflows/ci.yml` changed; `CHANGELOG.md`; a protected file deleted | Waits, `protected_path`, each |
| 4 | `requests>=2.31` added: unlisted; listed so; listed `*`; listed `>=2.30` | Waits, `dependency`, that entry; `merged`; `merged`; waits |
| 5 | The entry in an approved `merge` record settled after the newest approved `spec`; before; in the same second | `merged`; waits; waits |
| 6 | `dependency_changes = "auto"`; a dependency removed; `uv.lock` alone; a script added to `package.json` | `merged`, each |
| 7 | `overrides` added to `package.json` | Waits, not read |
| 8 | A protected path and an unlisted entry; approved, the entry in the record | Waits, `protected_path`, both named; `merged` |
| 9 | 0, 1, 20, 21 new entries | `dependencies` holds 0, 1, 20, 20; the 21st is bound |

`nf::limit`, from "at most ten per run": 0, 1, 10, 11 fixable findings give 0, 1, 10, 10 stories; a
second call after ten, none new. Environment: the template's and `ORDER.md` 6.4; no test waits.
Own runs: `uv run --no-sync pytest tests/unit/test_delivery_*.py`.

## 8. Order of work, and what the builder returns

Before, on the trunk: `delivery-pr`, `gate-wave`, `verdicts-rest`, `cycles`, `team-core`,
`schemas`. Steps: (1) `D/dependencies.py`, the oracle, `gd`; (2) `measure`, the builders, the edits
of `deliver.py` and `checks.py`, `gn`; (3) `D/pr.py`'s hunks, `remote_target`, `close_pull`, `gp`;
(4) Q9's and Q10's hunks, `D/newfix.py`, the command, `nf`, `gc`; (5) the cross tests, the spec
files, `tools/check.py static`, the whole suite once. Story-path code changes: the orchestrating
session runs the real story from the worktree before the unit lands. The return is the template's
seven items; item 3 lists every existing line of `D/` changed beyond section 2; item 7 names the
two cross tests and N7, N9.

**Open questions.** (1) Decided: D7 (D41). (2) User: "beyond" as equality of text (D5), or as
version ranges? Default: text; ranges change only the match in `dependencies.approved`. (3) Probe
P10-12 (`RESOLUTIONS.md` 5; `DP`'s P-GH), `gh pr close`: a difference changes `host.close` and the
double only.
