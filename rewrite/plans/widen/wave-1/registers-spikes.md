# Unit plan: `registers-spikes` (wave 1)

Package S6, the spike half (`registers-ideas` builds the rest); brief `rewrite/spec/packages/S6.md`.
Spec files implemented (`SP` = `rewrite/spec`): `SP/commands/spike-{open,record,close}.md`,
`SP/artifacts/spike-ledger-entry.md`. Base: trunk `6d2ae47e`. Builds on
`rewrite/plans/step-3/{state-core,records}.md`, and on one promise the base does not hold:
`step-6/first-run.md` section 2, `spikes.per_run` takes 0 (the base answers `[spikes].per_run must
be at least 1, got 0`). No uncommitted file of the checkout touches what this plan reads. Paths as
in `../ORDER.md`.

## 1. Scope

**1.1 Built.** `vsdd spike open`, `record`, `close` and the project ledger behind them
(`.factory/spikes/SP-<NNN>.md`): who asked, from hook-written records; the earlier finding for the
same question; the limits `per_run`, `per_day`, `max_open`; named spikes (create on an existing
worktree, attach, increment, close); the state-API function `spike_entry`.

**1.2 Already there.** Neither module. Beside the code of section 4: the registry row
`[spike-ledger-entry]` (cap 4,000, sixteen keys), the runner's walls row, `[spikes]` in
`V/config.py`, the two spike schemas, and `runSpike()` in `workflow-lib/prelude.js` (3446), which
gives the runner its two commands.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile (test) |
|---|---|---|
| Admissions and their pairing: the asker of `--question-file` (P3COV-08) | `spike-bounds` (2) | `no_asker` (`opn::question_file_no_admissions`) |
| The walled ledger for an asker that may read `holdout` (P3REQ-09) | `spike-bounds` (2) | `walled_not_built` (`opn::holdout_reader_refused`) |
| Making a named spike's branch and worktree (`S/worktrees.py` is fenced) | `survey-build` (3) | `worktree_not_built`; an existing worktree is adopted (`nam::no_creator`) |
| Spikes in a hub | `hub-state` (4) | `hub_not_built` (`opn::hub_refused`) |

Also not here, with nothing to refuse: removing spike worktrees and branches (`survey-build`,
`status`); the id taken inside a sync, T-MINT (the team units); `per_step` (the wrapper);
settling `open-spike` (`cycles`, section 4).

**1.4 Ordinary use.** The unit reads no shell text, so the corpus is not its input.

| # | Must work (the file that leads there) | Test |
|---|---|---|
| O1 | `vsdd -C <root> spike open --run <id> --step story/S-9.01/implement.1 --ref integration --json` by a runner (`prelude.js` 3455) | `opn::step_entrance` |
| O2 | `vsdd -C <root> spike record --id <id> --json-file <file>` (`prelude.js` 3458); a flush commits the entry | `rec::record_then_flush` |
| O3 | The same question again in the unit, walls covered: the finding, `cached` (`SP/topics/spikes.md` step 2) | `opn::cached_returned` |
| O4 | `spike open --run <id>` on a `spike` run (`SP/workflows/spike.md` row 1) | `opn::run_entrance` |
| O5 | `spike open --name <n> --run <id>`, twice; `record --increment`; `close --name` (rows 2, 3) | `nam::create_attach`, `increment`, `close` |
| O6 | `--asker-type` equal to the record; the same runner opening again | `opn::asker_type_agrees`, `reopen_same_agent` |
| O7 | A flush while an entry is open commits it | `X::open_entry_is_valid` |
| O8 | A project path with a space and a non-ASCII letter | `seam::space_and_non_ascii` |
| O9 | `vsdd.state.spike_entry(root, agent, worktree)` on the hook path | `led::spike_entry_paths` |
| O10 | The marker written by the real hook runner; the commands through `py/launch.sh cli` | `seam::hook_marker`, `launcher` |

| # | Must be refused | Test |
|---|---|---|
| R1 | An agent's spike at `per_run`, and at 0 (D34); any spike at `per_day`; a new name at `max_open` | `lim::per_run`, `per_day`, `max_open` |
| R2 | No asker; `--asker-type` that disagrees; no marker, or the main session's | `opn::no_asker`, `asker_type_mismatch`, `no_caller` |
| R3 | A record by another agent; an unknown id; an invalid finding | `rec::refusals` |
| R4 | A finding made under looser walls, to a stricter asker | `opn::looser_not_returned` |
| R5 | Outside an initialised project: exit 2 | `seam::launcher` |

## 2. Files

**New.**
- `S/spikes.py`: the ledger and the three operations. `__all__ = ["spike_entry"]`. Top-level
  imports: the standard library, `.store`, `..frontmatter` (hook path); the rest inside functions.
- `S/cmd_spike.py`: `COMMANDS`, three `Command`s with `needs="mounted"`: options, the marker, the
  input file, one `_reply`.
- `U/test_registers_spikes_{support,ledger,open,limits,record,named,seam}.py` (`sup`, `led`, `opn`,
  `lim`, `rec`, `nam`, `seam`); `support` holds the builder and its own tests. This plan writes
  test names without `test_`: `opn::step_entrance` is `test_step_entrance` in the `open` file.
- `next/tests/cross/test_catalogue__registers_spikes.py` (`X`).

**Extended, generated.** None; `tools/build.py --check` stays clean.

**Spec files**, edited with the code.
- `SP/commands/spike-open.md`: "`--ref` names the commit the experiment starts from: a platform
  worktree starts from the main checkout's head, which lacks the asking story's work, so the runner
  checks out `ref` first" (AU-P2-15). D4 to D12.
- `SP/commands/spike-record.md`, `spike-close.md`: D8, D13, D14. All three: the output and reasons.
- `SP/artifacts/spike-ledger-entry.md`: "There is one ledger per project, outside every spike
  worktree, because a ledger that lives in a throwaway worktree cannot stop a question being asked
  twice", and `state.md#2.17` in `sources` (AU-S2-14). D1 to D3, D6, D15.
- Not edited: `V/policy/artifacts.toml` (N1 is `catalogue`'s); each a finding with its text
  (section 6): `SP/topics/spikes.md`, `SP/conflicts/{workflows,people-repair}.md`.

**Not touched.** `S/{registers,worktrees,gitrun,decisions}.py`; `V/{config,frontmatter}.py`;
`H/policy.py`; `V/policy/`; `P/schemas/`; the prelude; `U/_repo.py` and `TH/runner_helpers.py`,
which the tests import.

**Test support.** `U/_repo.make_project` (real `init`), then the real stores `runs.run_open` and
`steps.store_step`. Markers: `support.marker()`, checked against the shipped `caller-marker`
schema; in `seam`, the real hook runner. No file fixtures.

## 3. Interfaces this unit provides

**3.1 The commands.** `vsdd spike open (--run <id> [--step <key>] | --question-file <path>) [--name
<n>] [--ref <rev>] [--asker-type <type>]`; `vsdd spike record --id <id> --json-file <path>
[--increment]`; `vsdd spike close --name <n> --json-file <path>`. One function, `_reply`, builds
every answer:

| Path | `ok`, exit | `state` | `ledger_id` | `entry` | `finding` | `reason`, `error` |
|---|---|---|---|---|---|---|
| Opened, attached, incremented | true, 0 | `opened`, `attached`, `incremented` | the id | object | null | `""`, `""` |
| Answered from the ledger | true, 0 | `cached` | the earlier id | null | its finding, `cached: true` | `""`, `""` |
| Recorded, closed; the identical second call | true, 0 | `recorded`, `closed` | the id | object | as stored | `""`, `""` |
| Refused | false, 1 | `refused` | the id named, else `""` | null | `open`: a `spike-finding` with `verdict: refused` and `answer` the reason and message, for the runner to return; else null | code, message |
| Usage or environment | false, 2 | absent: the dispatcher prints `ok`, `error` only | | | | |

`entry` always holds `id`, `name`, `question`, `asker`, `asker_type`, `read_deny` (list), `agent`,
`run`, `ref`, `opened`, `minutes` (int), `verdict`, `method`, `answer`, `evidence` (list),
`artifacts` (list), `follow_up`, `confidence` (number), `recorded`, `worktree`, `branch`,
`question_hash`, `sessions` (list of `{at, run, agent}`), `path`; an unset string is `""`.

Reasons (exit 1), a closed list: `no_caller run_unknown run_ended no_asker asker_mismatch
walled_not_built hub_not_built spike_limit bad_ref bad_name worktree_not_built occupied
branch_mismatch not_permitted git unknown_id not_your_entry finding_invalid id_mismatch
already_recorded not_named named_needs_close no_open_named entry_invalid busy`. Exit 2 (`Refuse`):
a bad option set; an input file that is absent, over 64,000 bytes or no JSON object; a corrupt
ledger entry, named; an invalid configuration or policy table.

**Messages with a remedy**, each run by its test. `busy`: "run the same command again".
`entry_invalid` over the cap: "Shorten the answer, the method or the evidence in the finding file
and run the same command again." `named_needs_close`: "run `vsdd spike record --id <id> --json-file
<path> --increment`, or `vsdd spike close --name <name> --json-file <path>`". `not_named`: the
same `record` command "without `--increment`". `no_asker` on a run that is no spike run: "add
`--step <workflow>/<subject>/<name>.<attempt>`". `worktree_not_built`: "a person can run `git
worktree add -b <branch> .worktrees/spike-<name> <commit>` in the project root".

**3.2 Library, `S/spikes.py`.** `SpikeRefused(StoreRefused)` carries `code`. `spike_open`,
`spike_record`, `spike_close` (the options as keywords, with `config`, `marker`, `now`) return the
reply's data or raise `SpikeRefused`; `StoreBusy`, `StoreCorrupt` and `create_spike`'s
`WorktreeError` pass through. The read functions never write and raise only `StoreCorrupt`, naming
the path:

| Function | Returns |
|---|---|
| `spike_entry(project, agent_id, worktree) -> dict \| None` | The newest entry whose `agent` is a non-empty `agent_id`, recorded or not; else the newest open one at `worktree`, both resolved; else `None` |
| `spikes_list(project, *, open_only=False, named_only=False) -> list[dict]` | Entries by id; `[]` with no ledger |
| `named_entry(project, name) -> dict \| None`; `finding_of(entry) -> dict` | The newest entry of that name, its `verdict` and `recorded` `""` until `close` sets both (`recorded` from `store.now`); the `spike-finding` of a recorded entry, else `SpikeRefused("not_recorded")` |
| `covers(entry_deny, asker_deny)`, `normalise(q)`, `question_hash(q)`, `unit_of(asker)`, `limit_reason(entrance, limits, counts) -> str` | Pure: D4 to D7 |
| `render_entry(entry) -> str`, `parse_entry(text, path) -> dict` | D1; `parse_entry(render_entry(e)) == e` |

**Changed promises.** None. The new flat name `vsdd.state.spike_entry` is in
`SP/topics/state-api.md`, so `U/test_state_facade.py` passes unedited.

## 4. Interfaces this unit needs

**At the base.** `dispatch.{Command,Reply,Refuse}`, `inv.{root,config,caller_key}`;
`callers.caller(key, project=)`; `store.{locked,write_via_tmp,now,parse_time,root_of,git,schema_of}`
and its error classes; `runs.{run_require,run_read}`; `steps.step_read`;
`artifacts.check_text(rel, text, config=)`; `vsdd.schema.validate`;
`hooks.policy.tables().row(type)`; `project.{classify_worktree,read_branch}`; `Config.get`.

**Seams.**
- Hook core (base): `seam::hook_marker` feeds `TH/runner_helpers.run_hook`, with `entries=()`, a
  Bash payload of a `vsdd-factory:spike-runner` and runs the rewritten command.
- **N1: `catalogue`, same wave, a promise of `RS`** (`wave-1/RESOLUTIONS-state.md`). The `verdict`
  cell of `[spike-ledger-entry.frontmatter]` gains a last value `""`, which makes the key optional:
  `check_text(".factory/spikes/SP-001.md", text, config=...)` gives no error without `verdict`, and
  none with one of the five values. The row's `id` cell is `^SP-(\d{3,})$`. The tests stand the row
  in (`support.promised_registry` patches the compiled row's `fm_spec`); the code makes no
  exception. Cross test `X`, first run on a stack over seam 1 and `catalogue`: `dispatch.main`, then
  `commits.flush`, on the real table; `ID_RE` equals the cell; `SP-1000` validates.
- `cycles`, same wave (P3OPS-14), promised by this unit (`RS`): `NAME_RE`, the one grammar of a
  spike's name, and `named_entry` (3.2). This unit writes the ledger only: `cycles`'
  `requests_reconcile` reads it to close the request of a unit blocked on `open-spike name=<n>`,
  and `cycles` writes that cross test.
- `spike-bounds` (2) builds to `spike_entry`, and to the promise this unit calls:
  `vsdd.hooks.admissions.asker_types(project, *, session_id: str, agent_id: str) -> list[str] |
  None` (dispatcher types, `""` the main session; it pairs the oldest unclaimed admission; several
  when the platform did not say which). A `ModuleNotFoundError` of that name is `no_asker`. Its
  rule must let a runner with no entry run `spike close`.
- `survey-build` (3), in fenced `S/worktrees.py`: `create_spike(root, name: str, branch: str, base:
  str) -> Path`, idempotent as `create_story`, raising `WorktreeError`; called through
  `getattr(worktrees, "create_spike", None)`.

**One home for each fact.** A caller's row: `hooks.policy`. Verdicts and field caps: schema
`spike-finding`. The cap: the registry, through `check_text`. New shared names, home
`S/spikes.py`: `NAME_RE` (for `cycles`' `open-spike name=`), `ID_RE`, `spike_branch(config, name)`,
`named_entry`, `spikes_list`, `finding_of`. The frontmatter emitter and the next-id allocator stay
private this wave; `catalogue` records the finding that folds them.

**Facts about tools** (git 2.50.1; run in `mktemp -d` directories, on `git archive 6d2ae47e`).
1. `check_text` on an entry without `verdict`: `frontmatter_invalid verdict is required`; with
   `verdict: answered`, nothing.
2. `commits.flush` with such a file: `"ok": false, "state": "partial"`, the file `rejected`; with
   the verdict, `committed`. Hence N1.
3. `git rev-parse --verify --quiet --end-of-options 'develop^{commit}'` prints the commit, exit 0;
   for `nosuch` and for `--upload-pack=x`, nothing, exit 1.
4. `git check-ref-format --branch spike/a.lock` exits 128; `spike/a_b-C9` exits 0.
5. `git worktree add -q -b spike/x .worktrees/spike-x <commit>` exits 0; `read_branch` then gives
   `spike/x`.
6. `git -C <dir in a linked worktree> rev-parse --show-toplevel` prints the worktree's root,
   resolved, a space and `é` unquoted; exit 128 for a missing directory. An isolated agent's
   payload `cwd` is its worktree (`SP/platform.md` item 15).

## 5. Design decisions

- **D1. The file.** Frontmatter: the registry's sixteen keys; strings double-quoted (`\\`, `\"`),
  control characters as spaces; `read_deny` a flow list; `question` and `method` cut to one line of
  160 characters (`SP/topics/artifact-rules.md`: at most 200), the whole text in the body. Body,
  empty sections left out: `## Question`, `Answer`, `Method`, `Evidence` (`- ` lines), `Artifacts`,
  `Follow-up`, `Record` (`recorded: <stamp>`, `confidence: <n>`), `Sessions` (`- <stamp> <run>
  <agent>`, the last ten). A text line of backslashes then `#` gains one backslash, lost on
  reading; a line over 900 characters is wrapped at a space.
- **D2. Open means no `verdict` key.** The write calls `check_text` and refuses `entry_invalid` on
  any error, so a flush never rejects what the tool wrote (N1).
- **D3. Ids.** The wave's rule: `ID_RE` is `^SP-(\d{3,})$`, minted `SP-{n:03d}`, a fourth digit past
  999, never full: the highest on disk plus one, under the lock.
- **D4. `asker`** is the step key, or `spike` (the run entrance), or `dispatch`; `unit_of` is a
  step key's first two segments, else the word. `asker_type` is the row name: an agent type,
  `main`, or several joined by `+`.
- **D5. The hash.** NFKC, casefold, whitespace runs to one space, stripped; SHA-256 in hex.
- **D6. Returning a finding.** The newest entry of the same hash and unit whose verdict is
  `confirmed`, `refuted` or `answered`, and only when `covers`: every class the asker's rows deny
  is in the entry's `read_deny`, which is the runner's row joined with its asker's. An asker's
  `read_allow` is not carried: the stricter result. Never with `--name`.
- **D7. Limits**, each refused as `spike_limit` when the count is at least the limit (D34).
  `per_run`: entries whose `asker` is a step key and whose run has the same top ancestor (`parent`,
  at most four steps); `--question-file` has no run and is refused only at 0; the run entrance is
  never counted (`SP/config/spikes.md`). `per_day`: entries of every entrance opened less than 24
  hours ago. `max_open`: named entries without a verdict; attaching is free.
- **D8. The caller.** `open` and `record` need a marker with an agent id, `record` the entry's own;
  `close` needs a marker only: its runner opened nothing.
- **D9. `--ref`.** `^[A-Za-z0-9][A-Za-z0-9._/-]{0,199}$` (the prelude's `safe`); `integration`, and
  no `--ref`, mean `[branches].integration`. Fact 3 resolves it; the commit is stored and returned.
- **D10.** `--question-file` holds a `spike-request` object.
- **D11.** An asker whose row does not deny `holdout` (`main` too, when `hooks.main_session_wall`
  is false) is refused until the walled ledger exists.
- **D12. Named.** Only with `--run` alone; `NAME_RE` is `^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$`
  (fact 4). The entry first; then the worktree: present on `spike_branch`, adopted; absent, made by
  `create_spike` at the stored `ref`; then `.spike/STATE.md` and `.spike/TASKS.md` if absent.
- **D13. An increment** is the `spike-finding` schema with `required` cut to `answer`, and no
  `verdict`. It replaces Answer and Follow-up and adds a session line (replacing the same agent's).
- **D14. A second record.** Identical: the same answer again; different: `already_recorded`. The
  file's `ledger_id` is empty or the entry's id.
- **D15. `worktree`.** Quick: fact 6 on the marker's `cwd`, or `""` when that is the project root
  or the state directory; a git failure refuses `git`. Named: its worktree. Stored relative to the
  project root when inside it.

**5.1 When it cannot measure, and unexpected input.** Nothing is written in any row.

| Input | Result | Test |
|---|---|---|
| `factory.toml` invalid; the walls table missing | Exit 2 | `opn::invalid_config`, `policy_invalid` |
| A ledger entry that does not parse or has no `id` | Exit 2, named; `spike_entry` raises `StoreCorrupt` | `led::corrupt_entry` |
| The run absent or ended; a record corrupt; the step absent or not `needs_spike`, or the question empty | `run_unknown`, `run_ended`; exit 2; `no_asker` | `opn::no_asker` |
| `flush.lock` held | `busy` | `opn::busy_then_retry` |
| Git fails on `--ref`, or on the `cwd`; `--ref -x`, `a b`, `x;y` | `bad_ref`; `git`; `bad_ref` | `opn::bad_ref`, `cwd_git_fails` |
| Input file absent, a directory, 64,001 bytes, a JSON list | Exit 2 | `rec::bad_file` |
| A finding with eleven evidence lines or no verdict; an entry over the cap | `finding_invalid`; `entry_invalid` | `rec::refusals`, `over_cap_then_shorter` |
| `--id ../../x`, `SP-1`, `sp-001` | `unknown_id` | `rec::unsafe_id` |
| `--name` with `/`, `..`, a space, `é`, `*`, or 49 characters | `bad_name` | `nam::bad_names` |
| A question with `"`, `\`, a newline, `é`, `---`, a line `## Answer`; no ledger folder | Read back whole; the first id is `SP-001`, lists are empty | `led::round_trip`, `empty_ledger` |

No broad `except`: `cmd_spike` catches the store's classes and `WorktreeError` by name.

**5.2 Kill points and shared state.** One lock, `flush.lock` (`store.locked`, 3 seconds): each
command reads the ledger, decides and writes inside it, through `write_via_tmp`; git and the two
spike files run outside it. The code is one table, `_TRANSITIONS[(state, event)]`:

| State | `open` | `open --name` | `record` | `--increment` | `close` |
|---|---|---|---|---|---|
| No entry | create | pre-check, create, ensure | `unknown_id` | `unknown_id` | `no_open_named` |
| Open, quick | same agent: the same entry; else create | - | own agent: recorded | `not_named` | - |
| Open, named | - | attach, ensure | `named_needs_close` | own agent: incremented | closed |
| Recorded or closed | may be returned (D6) | create | D14 | `already_recorded` | `no_open_named` |

Each command makes one write; after a kill the next call takes the row above
(`opn::reopen_same_agent`, `rec::second_record`). Named create adds branch and worktree, then the
two files: the pre-check refuses before the entry when the worktree is absent and there is no
creator, and after a kill the next `open --name` attaches and ensures again
(`nam::killed_after_entry`). A runner that never records leaves an open entry: counted, never
returned.

**5.3 Destructive actions.** Nothing is deleted. An entry is rewritten only at the path of an id
that matched `ID_RE` and exists (`rec::unsafe_id`). The two spike files are created with
`O_CREAT|O_EXCL` in a `.spike` that is a real directory inside the worktree: an existing file, or a
symlinked `.spike`, stays as it is (`nam::files_never_overwritten`). A worktree is adopted only
when `read_branch` gives `spike_branch`; else `branch_mismatch`, or `occupied` for a plain directory
(`nam::adoption_proof`).

**5.4 Text the unit reads but does not control.**

| Text | Rests on it | Grammar; everything else |
|---|---|---|
| `--run`, `--step` | A grant: whose walls the runner inherits | `steps.step_path`'s grammar; refused |
| The ledger's `read_deny`, the walls rows | A grant: a finding crosses to another asker | `covers`; a second checker, `lim::covers_differential` |
| `--ref`, `--name`, `--id` | A git argument; a path | D9, D12, `ID_RE`; refused |
| The two input files | Stored text | A JSON object under its shipped schema; refused. The path is the hook rules' to judge |

Open, one ledger entry and no code (H8, S6): a runner that names another step's `needs_spike`
record in `--step` inherits that step's walls; the platform does not say which step started which
runner.

## 6. Findings

- **P3SEAM-18.** (1) `--step` carries the attempt: `opn::step_entrance`. (2) `record` takes
  `--id`: `rec::record_then_flush`. (3) `--run` alone reads the run record:
  `opn::run_entrance`. (4) `runSpike()` omits `--step` for an empty key, and the spike workflow
  calls it so. `left-for-builder`: "Built here: 1 to 3; remainder for B4a (`prelude`) and W1
  (`wf-spike-discover`): 4."
- **AU-P2-15.** (1) The blueprint's wording in `SP/topics/spikes.md` ("A spike is an isolated,
  bounded experiment or piece of research that answers one question. There is one protocol and one
  agent"), the difference recorded in `SP/conflicts/workflows.md`. (2) The `ref` sentence: spec
  text (section 2), `opn::ref_resolved`. (3) The whole person row in `SP/topics/spikes.md`.
  `left-for-builder`: "Built here: 2; remainder, files no package implements, as a finding with
  the text: 1, 3."
- **AU-S2-14.** (1) The sentence: spec text (section 2). (2) P-4 of
  `SP/conflicts/people-repair.md` to read "through `[[artifact:spike-ledger-entry]]`".
  `left-for-builder`: "Built here: 1; remainder, a file no package implements, as a finding: 2."
- Not planned here: P3REQ-09, P3COV-08 (`spike-bounds`), P3OPS-14 (`cycles`), S5P-N7 (A3, H8, E2).
- New, written by the builder: the open surface of 5.4 (H8, S6).

## 7. Tests

Every test but `X` uses `support.promised_registry`.

| Test | Proves | Break |
|---|---|---|
| `sup::marker_schema`, `registry_restored` | Markers have the shipped shape; the stand-in ends with its test | Drop `ts`; do not restore |
| `led::round_trip`, `frontmatter_lines` | D1 over generated texts and 5.1's inputs; no frontmatter line over 200 | Drop the backslash rule; write the whole question |
| `led::spike_entry_paths` | 3.2: key set and types on every path | Match the worktree first |
| `led::corrupt_entry`, `empty_ledger`, `next_id` | 5.1; D3: none gives `SP-001`; `SP-999` gives `SP-1000`; a gap is not filled | Skip a bad file; count files |
| `opn::reply_shape`, `rec::reply_shape` | 3.1's table: keys, types, exit; `finding` against the schema | Leave `finding` out when opened |
| `opn::step_entrance`, `run_entrance`, `asker_type_agrees`, `ref_resolved` | O1, O4, O6: the entry's fields and `read_deny`; D9: a commit for `integration`, a branch, no `--ref` | Take `asker_type` from the option; store the word |
| `opn::cached_returned`, `looser_not_returned` | O3, R4 (first returned to a covered asker) | Return without `covers` |
| `opn::cache_examples` | D6: another unit; `inconclusive`; `refused`; open; two hits; `--name` | Accept any verdict |
| `opn::no_asker`, `asker_type_mismatch`, `no_caller` | R2, 5.1; the `--step` remedy run | Fall back to the run record |
| `opn::question_file_no_admissions`, `question_file_stand_in` | 1.3; a stand-in module: one type, two joined, `None` | Read an absent module as `main` |
| `opn::holdout_reader_refused`, `hub_refused` | D11 (an implementer accepted first; `main` with the wall off refused); 1.3 | Read the agent rows only |
| `opn::reopen_same_agent`, `busy_then_retry` | 5.2; the `busy` remedy | Always create; write outside the lock |
| `opn::invalid_config`, `policy_invalid`, `bad_ref`, `cwd_git_fails`, `worktree_field` | 5.1; D15: a linked worktree, a directory in it, the root, `.factory` | Default the limits; store the `cwd` |
| `lim::per_run` | D7 by hand. Limit 6: 0 and 5 pass, 6 and 7 refuse. Limit 0: step and question file refuse, the run entrance passes. A parent's entry counts for its child, a stranger's does not; six run-entrance entries do not count | `>` for `>=`; count every entrance |
| `lim::per_run_zero_cli` | The same through `dispatch.main`; skipped, with the reason, on a base whose config refuses 0 | Pass the default, not the configured limit |
| `lim::per_day` | Limit 20: 19 pass, 20 refuse; one of 20 aged exactly 24 hours passes, 23:59:59 refuses; empty; an attach not counted | Compare dates |
| `lim::max_open` | Limit 3: at 2 create; at 3 refuse, attach; after a close create; quick entries not counted | Count closed entries |
| `lim::covers_differential`, `covers_examples` | `covers` against a checker written from D6's sentence, over generated sets; equal, subset, empty asker, one extra, empty entry | Test the other direction |
| `lim::normalise`, `table_ties` | D5 (`Does  uv\nstart?`; fullwidth; `fast?` against `fast`); the answered verdicts in the schema's enum; `main`'s denies in the runner's | Drop casefold |
| `rec::record_then_flush` | O2: the body, `recorded`, and `flush` commits | Leave `verdict` out |
| `rec::refusals`, `unsafe_id`, `bad_file` | R3, 5.1, `id_mismatch`; each first accepted | Skip the agent check |
| `rec::second_record`, `over_cap_then_shorter` | D14; the cap and its remedy | Overwrite; write past `check_text` |
| `nam::create_attach`, `increment`, `close` | O5 on a worktree made by fact 5; `named_entry`, `finding_of` after the close | Count an attach; add a line for the same agent |
| `nam::no_creator` | 1.3: no entry written; the message's git command then works | Write the entry first |
| `nam::creator_stand_in`, `killed_after_entry` | A stand-in `create_spike` gets name, branch, commit; the next call finishes a kill after the entry | Skip the ensure on attach |
| `nam::adoption_proof`, `files_never_overwritten`, `bad_names`, `named_remedies` | 5.3, 5.1; the remedies of `named_needs_close`, `not_named` | `open(..., "w")` |
| `seam::hook_marker`, `launcher`, `space_and_non_ascii` | O10, R5 (`no_caller`, exit 2), O8 | Register under another word |
| `X::open_entry_is_valid` | N1, on the real table | The base's cell |

Environment: the template's list. `now` is passed in, so no test waits on a clock. Artifact files
the tests write follow `RS`, "Test files".

## 8. Order of work, and what the builder returns

Before starting: the base only. Order: the read side of `spikes.py` with `led`; `open` with
`opn` and `lim`; `record`, `close` with `rec`; named with `nam`; `cmd_spike.py` with `seam`; the
spec files; `X`. While working, in `next/`: `uv run --no-sync pytest
tests/unit/test_registers_spikes_*.py -q`; once before reporting, `uv run --no-sync python
tools/check.py` and the whole suite with `--ignore-glob='tests/cross/*'`. Add no schema, policy row or
config key.

Return the template's seven items: in (1) whether `lim::per_run_zero_cli` ran; in (4) the four
spec files (the unit removes and renames no name); in (6) the outcomes of section 6 in parts and
the new finding with its text; in (7) `X`, written and not run.
