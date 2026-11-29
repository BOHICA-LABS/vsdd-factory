# Unit plan: `spike-walled` (wave 3, rules group)

Packages S6, H8, C2; briefs `rewrite/spec/packages/{S6,H8,C2}.md`. Spec (`SP` = `rewrite/spec`):
section 2's files, `SP/topics/{spikes,named-spikes,walled-findings}.md`, decision D40 answer 11,
finding `P3REQ-09`. Base: trunk `8e1bbf81`. **Planned against code** read there:
`S/{spikes,cmd_spike,artifacts,catalogue}.py`, `H/{paths,model,policy}.py`, `V/policy/*.toml`,
`U/test_registers_spikes_*.py`. **Planned against promises**, none on the trunk: `spike-bounds`
(`../wave-2/spike-bounds.md` 3.1 to 3.4), `walls-read` (`../wave-1/walls-read.md` 3.1, 3.2), `hook-core`
(P15 of `../wave-2/ORDER.md` 6), `flags-core` (3.2), `cycles` (`../wave-1/cycles.md` 3). `RES` =
`RESOLUTIONS-rules.md`. Paths as `../ORDER.md`; `SK`, `AR` =
`S/{spikes,artifacts}.py`, `SB` = `R/spike_bounds.py`, `PA`, `RD` = `H/{paths,reads}.py`, `WT`, `AT`,
`CT` = `V/policy/{walls,artifacts,classes}.toml`; `PUB` = `.factory/spikes`,
`WAL` = `.factory/holdout/evaluations/_spikes`. Tests: `l::x` is `test_x` of
`U/test_spike_walled_ledger.py`; `o`, `p` of `..._open.py`, `..._policy.py`; `w`, `c`, `s` of
`TH/test_spike_walled_{worktree,corpus,seam}.py`. "Reads holdout": a row without `holdout` in
`read_deny`.

## 1. Scope

**1.1 Built.** A spike whose asker may read `holdout` is walled. Its entry is written at `WAL/<id>.md`,
in the class `holdout-evaluations`, in one id sequence with `PUB`. No text of it leaves through a
public reader of `SK` or a command's reply, but its cached finding, to an asker every type of which
reads holdout. The worktree its entry records is denied to callers denied `holdout`, by a bound of
`spike-bounds`. The refusal `walled_not_built` of `spike open` goes. An attaching runner becomes the
entry's `agent` (D10).

**1.2 Already there.** `SK` whole: one ledger directory; `spike_open` refuses such an asker.
`AR._check_identity` holds a file to the glob's first alternative. `catalogue.links` leaves `holdout`
files out without the flag. Promised only: `SB`, `H/admissions.py`, `RD`, `PA.own_roots`.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile (test) |
|---|---|---|
| Universal test 10's marker in a spike question; the step label, which shows the question until `prelude` lands | `prelude` (3): `spike <n>: <stepKey>`, u10 over labels | No reply carries the text (`o::reply_shape`) |
| A search from above a walled worktree | S1, after probe Q1; SW-6 | Passes; the limit is in the spec (`w::ancestor_passes`) |

**1.4 Ordinary use.** Closed. Commands run through `dispatch.main` or the launcher, hook calls through
`run_hook`.

| # | Must work (the file that leads there) | Test |
|---|---|---|
| O1 | The product-owner starts the runner with `Agent`: `vsdd spike open --question-file {tmp}/q.json --json`, work in its worktree, `vsdd spike record --id <id> --json-file {tmp}/f.json`, the finish (`SP/topics/spikes.md`) | `s::dispatch_walled` |
| O2 | A holdout reader's step asks: `vsdd -C <root> spike open --run <id> --step <key> --ref integration --json`, `record` (`workflow-lib/prelude.js` 3450) | `o::entrances` |
| O3 | Main with `main_session_wall = false`: `spike open --run <id>`; `--name x --run <id>` twice, `record --increment`, `close --name x` (`SP/workflows/spike.md`) | `o::entrances`, `named_walled` |
| O4 | The same question again, every type of the asker reads holdout, walls covered: `cached` | `o::cache_examples` |
| O5 | With a walled entry: a flush, `vsdd validate`, `list spike-ledger-entry`, `refs <id>`; the product-owner's `refs <id> --include-walled` | `l::places`, `p::views`, `s::dispatch_walled` |
| O6 | The walled spike's runner, creating or attached, works in its worktree; its asker reads there | `w::passes`, `attached` |
| O7 | A call that names no walled worktree: the corpus; a story worktree; main's `Grep` from the root | `c::walled_present`, `w::passes`, `ancestor_passes` |
| O8 | A spike of an asker denied `holdout`: as built, at `PUB` | The built tests, unchanged but two (section 2) |
| O9 | The hook finds a walled runner's entry; a project path with a space and `é` | `s::runner_held`, `l::worktrees` |

| # | Must be refused or blocked | Test |
|---|---|---|
| B1 | An implementer, main or another spike's runner names a path in a walled spike's worktree: `spike-bounds/walled_worktree` | `w::blocked_tools`, `other_runner` |
| B2 | Such a caller reads `WAL/<id>.md` or runs `refs <id> --include-walled`: `read-walls`' blocks | `s::dispatch_walled` |
| B3 | A walled finding to an asker one of whose types is denied `holdout`: a new entry instead | `o::cache_examples` |
| B4 | Text of a walled entry in a reply (but O4), a public reader's answer, the frontmatter | `o::reply_shape`, `l::public_readers_sealed`, `frontmatter` |

**The corpus.** With a walled worktree on disk, no entry is a block of this bound for any caller
(`c::walled_present`). The unit adds no entry.

## 2. Files

**New.** `U/test_spike_walled_{ledger,open,policy}.py`, `TH/test_spike_walled_{worktree,corpus,seam}.py`.
No product module, schema, registry row, event or config key. **Generated.** None changes.

**Extended.**
- `AR`. Added: `Kind.alternate_rels` (3.3) and, in `_check_identity`, one branch before `elif expected
  != Path(rel).as_posix():`, namely `elif Path(rel).as_posix() in kind.alternate_rels(ident): pass`. No
  statement changes; `U/test_artifacts.py` holds it.
- `SK`. Added: the names of 3.1 and `_entries(project)`, the full entries of both places by id; the
  keywords `_entry_rel(ledger_id, walled=False)` and `_cached_finding(..., every_reads=False)`. Added
  branches: `render_entry` (D4); `_write_entry` (D3; a write's `OSError` becomes `StoreCorrupt` naming
  the path); `finding_of` (3.1); `_cached_finding` skips a walled entry unless `every_reads`;
  `_success` seals a walled `entry` and sets its `finding` to `None`. Statements changed, each held by
  a test of `U/test_registers_spikes_*.py` that passes at the base:

  | Statement | Becomes | Held by |
  |---|---|---|
  | `spikes_list`, its body | Its filters over `_entries(project)`, a walled entry `sealed` | `ledger::test_empty_ledger`, `test_spike_entry_paths` |
  | `_next_id`; `_read_entry` | Both places; the place holding the id | `ledger::test_next_id`; `record::test_refusals` |
  | `spike_open`: the `walled_not_built` block | `any_reads, every_reads = holdout_readers(config, established)` | `open::test_step_entrance` |
  | `spike_open`: the join of `_admission_types` | Each `""` written `main` (D8) | `open::test_question_file_stand_in` |
  | `spike_open`: `spikes_list`, twice; the entry's path, twice | `_entries`; `_entry_rel(identifier, any_reads)` | `named::test_create_attach`, `open::test_reopen_same_agent` |
  | `_cached_finding`: its call; its `spikes_list` | `every_reads` passed; `_entries` | `open::test_cached_returned` |
  | `spike_close`: `named_entry(project, name)` | The newest of the name in `_entries` | `named::test_close` |
  | `_attach`, before `_write_entry` | Added: `if agent_id: entry["agent"] = agent_id` (D10) | `named::test_create_attach` |
- `SB`. Added: `_walled_worktree(ctx)` (3.2) and its call, first in `check` on `PreToolUse`. No built
  statement changes; `TH/test_spike_bounds_rule.py::test_no_runner` holds it.
- `WT`, comments only (`team-sync` changes `[callers].author`): one sentence under the coverage
  note and one at `[reveals]`, as `RES` gives them ("Spec text").
- **Asked for, beyond the row of `../ORDER.md`** (named hunks of `paths.txt`). `AT`,
  `[spike-ledger-entry]`: `glob = ".factory/spikes/SP-<NNN>.md, .factory/holdout/evaluations/_spikes/SP-<NNN>.md"`;
  `lifecycle` gains "A walled spike's entry is kept at the second place, inside the holdout wall."
  `CT`, `[holdout-evaluations].writer` gains "; vsdd spike open, record and close, for a walled
  spike". `U/test_registers_spikes_open.py::test_holdout_reader_refused` becomes
  `test_holdout_reader_walled`: the second call is `opened`, its `path` under `WAL`. The half of
  `TH/test_spike_bounds_seam.py::test_dispatch` that expects `walled_not_built` expects `opened`.

**Spec files.** The quoted sentences of section 5 are the text.
- `SP/artifacts/spike-ledger-entry.md`: D1 in place of "There is one ledger per project,
  `.factory/spikes/`" and of the minting clause; D2, D3, D4; D5 under "Returning an earlier finding".
- `SP/commands/spike-open.md`: D2 in place of the sentence "An asker whose row does not deny `holdout`
  ... is not written yet"; `walled_not_built` leaves the reason list and the failures; D3's last
  sentence; D8; D10. `spike-record.md`, `spike-close.md`: D3's last sentence.
- `SP/rules/spike-bounds.md`: "Runs on" gains "any guarded tool called by a caller whose row denies
  `holdout`"; Containment gains 5.4's limit; 3.2's code; the sentence "An asker that may read
  `holdout` is refused ... until the walled spike is built." goes.

**Not touched.** `S/{cmd_spike,catalogue,mount}.py`, `PA`, `RD`, `R/read_walls.py`, `H/admissions.py`,
the hook core, `U/test_policy.py`, the prelude, the corpus, `SP/topics/*` (SW-3).

**Test support.** `U/test_registers_spikes_support.py` without its `promised_registry` (the real
`_check_identity` is under test); `TH/test_spike_bounds_support.py`; `runner_helpers`,
`rule_projects`. Worktrees are made by `git worktree add`. No file fixtures.

## 3. Interfaces this unit provides

**3.1 `vsdd.state.spikes`.** `WALLED_DIR = ".factory/holdout/evaluations/_spikes"`.

| Function | Returns |
|---|---|
| `entry_walled(entry: dict) -> bool` | The entry's `path` lies directly in `WALLED_DIR` |
| `sealed(entry: dict) -> dict` | A copy, the same 24 keys: `question`, `answer`, `method`, `follow_up` `""`; `evidence`, `artifacts` `[]`; `confidence` 0 |
| `holdout_readers(config, asker_type: str) -> tuple[bool, bool]` | Whether any, and whether every, type of the `+`-joined string reads holdout: an empty segment is `main`; a type by `_asker_deny(config, type)`; a row with no `read_deny` list reads nothing |
| `walled_worktrees(project) -> tuple[tuple[Path, str, frozenset[str]], ...]` | For each walled entry with a `worktree`, by id: the resolved path, the id, its agent ids (`agent`, each `sessions` agent). A story or integration worktree (`project.containing_worktree`) is left out |
| `spikes_list`, `named_entry`, `spike_entry`, as built | Over both places; a walled entry `sealed` |
| `finding_of(entry)` | As built; a sealed entry: `SpikeRefused("walled")` |

The readers raise only `StoreCorrupt` (5.1); `holdout_readers` lets `PolicyInvalid` pass.

**The reply of the three commands** for a walled entry, by `_success`; keys, states and exits are as
built on every path:

| Path | `entry` | `finding` |
|---|---|---|
| Opened, the same agent's open entry again, attached, incremented, recorded, the identical second record, closed | sealed | null |
| Answered from a walled entry: `cached` | null | its finding, `cached: true` |
| Refused; usage or environment | as built; never `walled_not_built` | |

**3.2 The bound,** `SB._walled_worktree(ctx) -> Block | None`.

| Path | Result |
|---|---|
| No project; `ctx.row` does not deny `holdout`; no walled root; the call names no path (5.4), or none under a walled root; an exception holds | `None`: the built code runs |
| A named form under a walled root | `Block` `walled_worktree`; exit 10 (launcher 2) |
| `walled_worktrees` raises, and a named form lies in a linked worktree (`PA.linked_worktree_of`) that is no story or integration worktree and not the caller's own | `Block` `ledger_unreadable`, the built text |
| It raises, any other call | `None` |
| The tables do not load | `PolicyInvalid`: the core's `policy_invalid` |

Exceptions: the row has `spike` and `ctx.agent_id` is one of the root's agents; or the form is under a
root of `PA.own_roots(ctx.cwd, root, ctx.project)`. Reason: "{path} is in the worktree of walled spike
{id}; {row} is denied holdout." Fix: "This wall is locked. Work from the finding you were given, or
return blocked and say what you need." It names no command.

**3.3 `AR`.** `Kind.alternate_rels(ident) -> tuple[str, ...]`: for each further alternative of the glob
cell, `dataclasses.replace(self, raw_glob=alternative).expected_rel(ident)`, where it differs from
`expected_rel(ident)`; `()` otherwise.

**Changed promises** (callers by `grep`, and the promised ones). The three readers: `SK`'s own calls
move to `_entries`; `status`, `cycles`, `survey-story`, `hook-core` and `spike-bounds` read `id`,
`name`, `asker`, `agent`, `read_deny`, `minutes`, `verdict`, `recorded`, `sessions`, `worktree`,
`branch`, which a sealed entry keeps. `finding` on `recorded`: read by the runner, which wrote it.
`walled_not_built`: `SK` 1034 and section 2's two tests. `agent` after an attach: D10.

## 4. Interfaces this unit needs

**At the base.** `SK`; `AR.{registry,check_text,kind_of,_alternatives}`;
`catalogue.{entries,links,index}`; `PA.{forms_of,FILE_TOOLS}`; `Ctx.{row,project,command,
target_literal,cwd,agent_id}`; `project.containing_worktree`; `commits.flush`;
`test_policy.covering_classes`; `test_ordinary_commands.corpus`.

**Seams.** This unit comes After every provider: the tests go through its code; no cross test is owed.
- `spike-bounds`: `SB.check(ctx, cfg)`, `_block(code, **facts)`, the code `ledger_unreadable`, its
  row on every `PreToolUse`; `admissions.asker_types(project, *, session_id, agent_id, now="")`;
  `PA.own_roots(where, root, project=None)`, `PA.linked_worktree_of(path, root)`.
- `walls-read`: `RD.read_targets(seg, home="") -> tuple[str, ...]`, `RD.search_root(tool, tool_input,
  cwd) -> tuple[str, str, str]` (as built by the rounds `fix-walls-read`, 2026-11-28: the root in its
  lexical form, in its physical form, and the unjoined rest of the pattern; `fix-walls-read-C1-5`); its
  rule's `class_denied` and `reveal_denied`.
- `hook-core` P15: `Ctx.project.own_worktrees`, through `PA.own_roots`. `cycles`: `CYCLE_ID_RE`.
- `flags-core` 3.2, in `AR`: `Kind.stem`, `STEMS`, `Kind.id_of(rel)`, a stem branch in
  `expected_rel`: both functions of 3.3 are read again at the cut (`flags-plan` adds `headings`).

**Built at the same time: nothing needed.** A walk of `holdout/evaluations/*` takes only names
that match `CYCLE_ID_RE`: no unit of the wave walks it (`ORDER.md` 9). For `prelude`, `wf-spike-discover` and `story-rest` no command or reply
key changes; `wf-spike-discover` is cut After this unit (D10).

**One home.** Read, never retyped: a row's `read_deny` with the main session's relief
(`SK._asker_deny`); what a call reads (`RD`, `Ctx.target_literal`); a path's forms, linked worktrees
and own roots (`PA`); the kind and its cap (`check_text`). New shared names: 3.1's five, home `SK`;
`Kind.alternate_rels`, home `AR`. Ties (`p::second_place`, `o::readers_tie`): `WALLED_DIR` is the
directory of the cell's second alternative; `holdout_readers` names the three roles that
`test_policy::test_holdout_is_readable_only_by_the_scenario_roles` pins.

**Facts about tools** (the base's `py/` by `git archive` into `mktemp -d`, `python3 -B`; what each
printed is in `RES`, "Facts").
1. With section 2's cell `kind_of` knows a `WAL` file; `check_text` answers `id_mismatch` until
   3.3's branch. No other kind with an `id` cell has two alternatives.
2. That path's classes are `holdout-evaluations` and `holdout`; the cycle-id pattern does not match
   `_spikes`, and matches `spikes`.
3. With the cell changed: `catalogue.entries` lists both places; `links` omits the walled target
   without the flag; `path_for` answers the `PUB` path; the index cache holds the walled frontmatter.
4. `_asker_deny` of a product-owner joined with an implementer holds `holdout`; `covers` of a
   product-owner's entry and an implementer's denials is `True`.
5. Items 81, 84, 14: a kept worktree is `<project>/.claude/worktrees/<name>`; `Grep` skips an excluded
   directory; `mount.ensure_excludes` writes `.factory/` and `.worktrees/` only.

## 5. Design decisions

- **D1. The place.** "There is one ledger per project, in two places: `.factory/spikes/` and, for a
  walled spike, `.factory/holdout/evaluations/_spikes/`, a name no cycle can have. The identifier is the
  highest in either place plus one."
- **D2. Who is walled.** "A spike is walled when any type of its asker may read `holdout`; it is
  walled from its opening and never moved." Any, not every: one reader's question may quote a scenario.
- **D3. Sealed.** "Outside its file a walled spike is known by its id, and a named one by its name,
  which is its branch and directory. No reader outside the spike commands is given its question,
  answer, method, evidence, artifacts or follow-up. For a walled entry a command's reply carries the
  sealed entry and no finding, but on `cached`." `_write_entry` refuses a sealed entry (a walled one
  with no question): it would erase the file.
- **D4.** "A walled entry's frontmatter has no `question` and no `method` line." The index cache
  copies frontmatter into `local` (fact 3).
- **D5. The cached finding.** "A walled entry's finding is returned only when every type of the asker
  may read `holdout`", and `covers` as built. A mixed pairing gets a new experiment.
- **D6. The views.** `list spike-ledger-entry` keeps its reveal `spikes` and prints a walled entry's
  id and path; `refs` hides it by the built reveal; `path` answers the first place only.
- **D7. A bound, not a class.** `holdout` among a worktree path's classes would change what
  `write-scopes` answers there. The bound holds while any walled entry records the path.
- **D8.** "A dispatch by the main session has the asker type `main`", the row's name.
- **D9. Cost.** In order: the row; `walled_worktrees` (one failed listing when no spike is walled);
  only then `RD` and the call's paths.
- **D10. The attached runner** (WSD-1). "`agent` is the runner that last opened the spike or
  attached to it; an earlier one keeps its session line." `_attach` sets it, walled or not, so
  `spike_entry`, the carrier (P15), `SB`'s `runner_entry` and `_owns` find that runner with no
  hunk in the hook core. An earlier runner may still `record`; it loses the worktree.

**5.1 When it cannot measure, and unexpected input.**

| Input | Result | Test |
|---|---|---|
| A `WAL` file that does not parse or has no id; `WAL` unreadable or a regular file; one id in both places | Readers raise `StoreCorrupt` naming the path, or both; commands exit 2; the bound: 3.2, row 3 | `l::corrupt`, `w::unmeasured` |
| `WAL` cannot be written; the walls table missing; `factory.toml` invalid | Exit 2, named, nothing written; in the hook the main wall stands | `l::corrupt`, `w::inputs` |
| An asker type `reveals` or `callers` | Reads nothing | `o::readers_examples` |
| A sealed entry to `_write_entry`; `finding_of(sealed)` | `StoreCorrupt`, the bytes unchanged; `SpikeRefused("walled")` | `l::sealed_never_written`, `public_readers_sealed` |
| `worktree` `""`; relative; gone from disk; reached by a symlink or a case variant; a name with a space, `é`, `[` | Left out; resolved; still walled; blocked by its resolved form; judged like any other | `l::worktrees`, `w::inputs` |
| No `WAL`; no path field, or no string; an opaque `Bash` command; `own_worktrees` absent | No root; names nothing; G2 alone; the agents clause alone | `w::cost`, `inputs`, `passes` |

No broad `except`.

**5.2 Kill points and shared state.** Nothing new: each command makes one atomic write inside
`flush.lock`, where id and place are taken; `_TRANSITIONS` is unchanged. A kill after a walled open's
write (`_success` raising): the same agent's next `open` returns that entry (`o::kill_after_write`).
Two processes opening a public and a walled spike get two ids (`l::ids_two_processes`, bound 10 s).

**5.3 Destructive actions.** None. An entry is rewritten only at the place it was read from, never
sealed (`l::sealed_never_written`).

**5.4 Text the unit reads but does not control.**

| Text | Rests on it | Grammar; everything else |
|---|---|---|
| S1. A `Bash` command | An early block with no measured backstop: the template's default | G1: every form (`PA.forms_of`, `where=seg.where`) of each path `RD.read_targets(seg, home)` gives for a segment of `ctx.command`. G2: a walled root's path, absolute or project-relative, in the raw command, bounded by characters outside `[A-Za-z0-9_.-]`. All else passes |
| S2. A file tool's path; a `Grep` or `Glob` root | The block itself | `ctx.target_literal` for `Read` and `PA.FILE_TOOLS`; `RD.search_root(...)[0]` and `[1]`, the lexical and the physical root, each judged at every form (`fix-walls-read-C1-5`); its test gains the spike runner's `Glob` `{path: <tmp>/a/l/../holdout, pattern: *.md}` with `<tmp>/a/l -> <project>/.factory/stories`, refused; break: `[0]` alone judged. Closed |
| S3. `--run`, `--step`, the admission | A grant: the place, and who is handed a walled finding | As built, then `holdout_readers`; second checker `o::readers_differential`. **Open** |

S3 is open, as `WR-registers-spikes-14` and `-F1-1` record: the runner types `--run` and `--step`, so
one that names a holdout reader's step, with a question that reader asked before, is handed a
walled finding (Q2); sealed replies leave nothing else on it. It closes when `spike-bounds` records
the step key of the label `spike <n>: <stepKey>` and `spike open` refuses `asker_mismatch`
(`ORDER.md` 9; probe P10-13). The limit, for `SP/rules/spike-bounds.md`, is `RES`'s sentence ("Spec
text"), which names that fix. Forms outside: SW-5.

## 6. Findings

- **`P3REQ-09`** (parts 2 to 4 are this unit's in the triage, part 5 `prelude`'s). (1) The runner under its asker's walls: `spike-bounds`. (2) The entry in
  `holdout-evaluations`, known elsewhere by its id: D1 to D4, D6; `l::*`, `o::reply_shape`,
  `p::views`. (3) The kept worktree: 3.2; `w::*`. (4) The cached finding: D5; `o::cache_examples`.
  (5) Universal test 10: `prelude`. (6) Spec text: section 2; SW-3.
  `left-for-builder`: "Built here: 2, 3, 4 and the spec text of S6, H8 and C2; remainder for B5
  (`prelude`): 5, with the step label."
- **WSD-1** (`wf-spike-discover`'s; SW-4 before): built, D10; `w::attached`.
- Not planned here: `P3COV-08`, `WR-registers-spikes-14`, `-F1-1` (`spike-bounds`; 5.4 S3 is the
  hand-over), `P3SEAM-18`, `P3REQ-11`, `S5P-N7`.
- Written by the builder, with the texts of `RES` ("Findings"). SW-2 (S1): the index cache holds
  the frontmatter of files in `holdout`. SW-3 (no package): three topic files and
  `[rules.spike-bounds]` of `SP/tables/rules.toml` take section 5's sentences. SW-5 (H8, S6): 5.4's
  open list. SW-6 (S1): `.claude/worktrees/` in `mount.ensure_excludes`.

## 7. Tests

`m` is a marker planted in every text field of a spike. A refusal's input is first shown accepted.

| Test | Proves | Break |
|---|---|---|
| `l::places` | O5, D1: a product-owner's step spike at `WAL`, an implementer's at `PUB`, ids `SP-001`, `SP-002`; the real `check_text` and `flush` take both | `_next_id` over `PUB` only; drop 3.3's branch |
| `l::frontmatter` | D4; the round trip over `ledger::_generated_texts`; the index record holds no `m` | Write the line |
| `l::public_readers_sealed` | 3.1, D3, B4: 24 keys and types on every path; `sealed` blanks exactly seven fields; `m` in no value the three readers return; the fields of 3's changed promises equal the file's; `finding_of` | `spikes_list` returns `_entries`; leave `artifacts` |
| `l::sealed_never_written`, `corrupt` | 5.3; 5.1, each reader and `spike open` | Remove the guard; skip a bad file |
| `l::ids_two_processes`, `worktrees` | 5.2; 3.1: none, `""`, relative, a space and `é`, a story worktree, a public entry | The id before the lock; include public entries |
| `o::readers_examples` | D2 by hand. (no, no): `implementer`; `main`, the wall on; an unknown type; `reveals`. (yes, yes): `product-owner`; `main` and `""`, the wall off; `product-owner+scenario-reviewer`. (yes, no): `product-owner+implementer`; `+implementer`, the wall off | Test the union's `read_deny` |
| `o::readers_differential`, `readers_tie` | S3: a checker written from D2's sentence, over joined rows of the table; 4's tie | Hard-code two names |
| `o::entrances` | O2, O3: step, run, dispatch (a stand-in `admissions`), named: `opened` at `WAL`; with an implementer, or the wall on, at `PUB` | Restore the refusal; decide by `every` |
| `o::reply_shape` | 3.1's table through `dispatch.main`: keys and exit on each path; `m` in no reply but `cached` | `_success` passes the entry through |
| `o::cache_examples` | D5 by hand, one unit and hash. A product-owner's walled `answered` entry: `cached` to a product-owner; `opened` at `PUB` to an implementer; `opened` at `WAL` to a scenario-reviewer (not covered) and to `product-owner+implementer`. A public entry: `cached` to a product-owner | Drop the branch; use `any` |
| `o::named_walled`, `kill_after_write` | O3: create, attach by a second agent, increment, close, at `WAL` throughout, the wall turned on in between; 5.2 | `spike_close` writes what `named_entry` gave |
| `o::limits_count_both`, `joined_main` | `per_day` 2: a public and a walled entry, the third refused; D8 | Count `PUB`; the raw join |
| `p::second_place`, `identity` | 4's ties, fact 2; `WAL/SP-001.md` valid, id `SP-002` in it `id_mismatch`; `alternate_rels` is `()` for every other kind, `flag` among them | Name it `spikes`; accept any path of the kind |
| `p::views` | O5, D6: `list --json` holds both ids and no `m`; `refs` plain and flagged; `path` exits 1; `validate` clean | Drop the second alternative |
| `w::blocked_tools` | B1 by tag, an implementer and main: `Read`, `Edit`, `Grep`, `Glob`; `cat <path>`, `cd <root> && cat n.md`, `cat < <path>`, `git -C <root> log`, `python3 -c "open('<root>/n')"`; each passes with the entry at `PUB` | Skip `Grep`; drop G2 |
| `w::passes`, `other_runner` | O6, O7: the three roles; main, the wall off; the creating runner, `own_worktrees` `None`; a story worktree. B1: another spike's runner | Judge `agent_type`, not the row; pass any spike row |
| `w::attached` | D10 through `run_hook`, the real carrier and `write-scopes`, a named spike walled and not: the attached agent's `Write` in the worktree and its `record --increment` pass | Drop the line in `_attach` |
| `w::ancestor_passes`, `unmeasured`, `inputs` | 1.3; 3.2 rows 3 and 4; 5.1 | Block an ancestor; `None` on `StoreCorrupt`; the literal form only |
| `w::path_table`, `cost` | 3.2 by tag and exit through the launcher; D9: with no `WAL`, `forms_of` is not called | Another code; forms first |
| `c::walled_present` | The corpus, each entry as its caller, main and an implementer: no block of this bound | G2 matches `.claude` alone |
| `s::dispatch_walled`, `runner_held` | O1, O5, B2 through the real `SB`, `admissions`, `read-walls` and launcher; O9: an unrecorded walled runner's finish is refused | `walled = every_reads`; `spike_entry` over `PUB` |

Environment: the template's list and `ORDER.md` 6.4 (`s::`, `w::`). `now` is passed in; only `l::ids_two_processes` waits.

## 8. Order of work, and what the builder returns

Before starting: section 4's units are in the base, and the plan is corrected for what they built.
Order: the cells of `AT` and `CT`, `AR`, `p`; `SK`'s readers, `l`; `spike_open`, `record`, `close`,
`o`; `SB`, `w`, `c`; `s`; the two changed tests; `WT`; the spec files. While working: the six own
files, `U/test_registers_spikes_*.py` and `TH/test_spike_bounds_*.py`; once before reporting,
`tools/check.py static`, `tools/build.py --check` and the whole suite with
`--ignore-glob='tests/cross/*'`. The unit changes a rule, so the real story run is made from its
worktree before it lands.

Return the template's seven items: in (3) each difference between section 4 and the code; in (4) a
search of `rewrite/spec/` for `walled_not_built` (the step store's uses stay); the median of
`TH/test_latency.py` with and without the bound.

**Open questions.**
1. Probe P10-8: does `Grep`, from the project root, print lines of a file in a kept worktree
   under `.claude/worktrees/`? Yes: SW-6, and the bound blocks a search from above while the
   exclude line is missing. No: the limit loses that clause.
2. For the user, until S3 closes: a walled finding is returned on a command the runner types.
   Default: D5. The stricter answer returns none, so a walled question always runs again.
