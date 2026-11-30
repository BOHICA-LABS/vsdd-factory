# Wave 2 plan: `importer` (package S5, all but the feature fixture)

Brief: `SP/packages/S5.md` (`SP` = `rewrite/spec`). Spec: `SP/commands/import.md`,
`SP/topics/importer.md`. Base: `f8db295b`, whose product code `widen/seam-1` holds. Planned against
that code and, for what wave 1 is still building, against its promises (`wave-1/ORDER.md` 6.1;
section 3 of `wave-1/{catalogue,cycles,init-detect,records-locks}.md`); all four, and
`baseline` and `flags-core` of this wave (`RS` = `RESOLUTIONS-state.md`), are on the stack
before this unit is cut. Paths as in `../ORDER.md`; `BL` = `vsdd.gates.baseline`; `I` =
`S/imports`; `TPL` = `plugins/vsdd-factory/templates` (the old plugin's own
templates); `mount` = `<root>/.factory`; `W` = `<root>/.git/vsdd-import`.

## 1. Scope

**1.1 Built by this unit.** `vsdd import [--dry-run] [--auto-allow <scope>]`: a table of conversion
rules; a plan computed with no write; the new tree built beside the old one and switched in by one
ref update; `factory.toml`, the baseline, the closures of merged stories, the approved `spec`
decision and the queued requests, each through its store; clean pre-1.0 story worktrees removed
(`P3REQ-14`); the report; eight synthetic layouts.

**1.2 Already there.** Nothing of S5. `init` answers `legacy` and names both commands; `walls.toml`
grants `import --dry-run` to the group `author`; `gate-guard` (1) promises `import` in
`HUMAN_ONLY`.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile |
|---|---|---|
| The fixture "import, then one fast-route feature" | `wf-feature` (4), on 3.6 | - |
| Old multi-repository state (`.factory-project/`): not in the design | Nobody; Q2 | Untouched; listed `not_imported` (C5) |
| A state branch that is not mounted | Nobody: the design imports the mounted state | Exit 2, M3 (C4) |

The route is `survey-plan`'s; the baseline record and its parts are `baseline`'s (section 4).

**1.4 Ordinary use.** Through `P/bin/vsdd -C <root>`.

| Must work (source) | Test |
|---|---|
| `import --dry-run [--json]` by the main session on mounted pre-1.0 state: exit 0, `planned`, only the report written (`skills/setup.md` step 2) | C1, C2 |
| `import --auto-allow <scope>` typed by a person: `imported`; then `init` answers ready, `validate --changed` exits 0, a flush is `clean` | C1, C6, A3 |
| The same again: `already`; after a kill at a gap of 5.2: `finished`; each of the eight layouts | A4, A5, P1 |
| After it: `requests_queued`, `spec_approved`, `story_done`, `refs <old story id>`, `list story` | A1, C6 |

| Must be refused, nothing changed | Test |
|---|---|
| `import` without `--dry-run`, with `VSDD_CALLER` set or no terminal: exit 2 | C3 |
| Uncommitted old state or story worktree: exit 1, `blocked`, the paths listed, also in a dry run | C4 |
| No pre-1.0 state (`none`, `unmounted`, `partial`, 1.0 with no tag); a linked worktree; no git identity; the tag elsewhere: exit 2 | C5, C4 |
| A clone that holds the old state branch only as a remote's (`refs/remotes/<remote>/factory-artifacts`, no local branch, no mount): exit 2 with M3, never the no-state refusal; M3's command, run as printed, makes the tracking branch and the mount, and the next dry run answers `planned` (`widen-importer-r4-C2-1`; `vsdd init` names the import there) | C5 |

**The corpus.** No shell text is read. Asked for in the return: the entry `vsdd import
--dry-run` (`caller = ""`, `where = "root"`) in the corpus file.

## 2. Files

**New.** `S/cmd_import.py`. `I/__init__.py` (`__all__ = []`), `I/rules.toml` (3.3),
`I/rules.py` (loads and checks it; `classify`), `I/oldfm.py` (the readers of 5.4), `I/emit.py` (the
frontmatter writer), `I/plan.py`, `I/apply.py` (5.2), `I/report.py` (the one builder of the result).
`U/importer_layouts.py` (3.6). `U/test_importer_{rules,plan,apply,cmd}.py`.
`X/test_baseline__importer.py`.

**Extended: three hunks asked for in the return.** Without the first two an unfit story id is left
out (D6).
- `V/policy/artifacts.toml`, `[story.frontmatter]`: one line, `aliases = "list[str]?"`.
- `U/test_policy.py`: the pinned count of story keys rises by one, to 24 (`flags-core`, below
  this unit, set 23); `aliases` is pinned optional.
- `TH/cases/ordinary-commands.toml`: the entry of 1.4.

**Generated.** None. **Not touched:** the stores, `S/{detection,cmd_init,artifacts}.py`, `V/config.py`,
`C/dispatch.py`, `P/schemas/`, `U/_repo.py`, `U/_fresh_repo.py`: a need there is a finding (section 6).

**Spec files.** `SP/topics/importer.md`: the steps become those of 5.2; "a delivery closure in the
import record" becomes "a `story` closure record in `cycles/_standing/`"; "with its size" becomes
"by path"; sentences for D4 to D7 and D10; "fixtures of the eight real layouts" becomes "synthetic
fixtures in the shapes of". `SP/commands/import.md`: the quoted steps and the model paragraph go
(`AU-S2-07`); it keeps the syntax, the callers and 3.1, and links the topic.

**Test support.** `U/_fresh_repo.py` of `init-detect` (`repo`, `state_branch(root, files, *, mount)`,
`cli`, `launcher`) under `U/importer_layouts.py`. No fixture
file: a layout is a table in code.

## 3. Interfaces this unit provides

### 3.1 `vsdd import [--dry-run] [--auto-allow off|core|extended]`

`needs="none"`; the root is `inv.start`, which must hold a `.git` directory. Without `--dry-run`,
`inv.require_person("import")` comes first. Every printed object has these keys, from
`report.build`: `state`, `root`, `tag`, `tip`, `commit`, `report` str; `dry_run` bool; `counts`, an
int per list; the lists `converted` `{from, to, kind, id}`, `left_out` `{path, reason}`,
`nonconforming` `{path, codes}`, `waived` `{path, bytes, cap}`, `renamed` `{old, new}`, `requests`
`{id, epic, stories}`, `defaults` `{path, key, value}`, `worktrees` `{path, branch, action, reason}`,
`uncommitted`, `not_imported` (paths), sorted, cut to 50; `config` `{detected, undetected}`; `next`.
The report file `mount/local/import-report.json` holds the whole lists.

| Path | `ok`, exit | `state`; values |
|---|---|---|
| Dry run | true, 0 | `planned`; `commit` and each request's `id` `""`; `action` `would_remove` or `kept` |
| Imported; the run began at `legacy` | true, 0 | `imported`; `commit` set; `action` `removed` or `kept` |
| A killed import finished (the run began past `legacy`, or found `W`) | true, 0 | `finished`; as above |
| Imported earlier, nothing to do | true, 0 | `already`; the stored report's lists, or empty |
| Uncommitted work in the old state or a story worktree | false, 1 | `blocked`; `uncommitted` set; else as a dry run |
| Any other refusal; git failed | exit 2 | The dispatcher's `{ok: false, error}` alone |

Pending, cached: none. Without `--json`: counts, lists, the report's path.

**Errors.** `imports.ImportRefused(Exception)`, raised by `apply`, becomes `Refuse`; `StoreBusy`
becomes M5; a `StoreRefused` names its record; `GitError` becomes `git failed: <stderr>; run again`.
`rules.RulesError` (a broken table) is an internal error. `build_plan` never raises (P7).

### 3.2 Library (`vsdd.state.imports`)

- `build_plan(files: dict[str, bytes], *, now, head, release_tag, config_text) -> Plan`, pure; `files`
  are the paths of `git -C mount ls-files -z`, read from the mount. `Plan` (frozen): `writes`
  (`dict[str, bytes]`); `done`, `accepted`, `proven`, `contracts` (ids); `requests` (`{epic, title,
  body, stories}`); the lists of 3.1.
- `run(root, *, dry_run, auto_allow, now=None) -> dict`: the object of 3.1.
- `rules.classify(rel, text) -> Verdict` (`kind`, `id`, `to`, `status`, `reason`). `emit.render(
  frontmatter, order) -> str`: strings double-quoted; a list past 200 characters, an item a line.

### 3.3 The conversion table (`I/rules.toml`; `*` is a default, listed in `defaults`)

`[[move]]` rows, first match wins; `from` is a glob on the path under the old mount; old keys are
`TPL`'s; `a=b` reads "old value a becomes b". Before them `[[leave]]`: `**/*INDEX*.md`, `**/.gitkeep`,
`holdout-scenarios/evaluations/**`.

| Kind | `from` | Id | New keys (old key) | Status |
|---|---|---|---|---|
| contract | `specs/behavioral-contracts/**/BC-*.md` | the stem's leading `BC-n.nn.nnn`; a slug goes | `title` (D5), `subsystem`, `capability`, `origin` (`greenfield=new`, `brownfield=recovered`, else `new`*), `replaced_by` (`replacement`) | `lifecycle_status`, else `status`: `active`, `draft` = `draft`; `deprecated`, `retired`, `removed` = `retired`; else left out |
| subsystem | `specs/architecture/SS-*.md` | leading `SS-nn` | `title` | `active` |
| adr | `specs/architecture/decisions/ADR-*.md` | leading `ADR-nnn` | `title`, `subsystems` (`subsystems_affected`), `supersedes` | lower-cased: `accepted`, `approved`, `superseded` = `proposed`, the id in `accepted`; `rejected`, `withdrawn`, `deprecated` = `rejected`; else `proposed`* |
| verification-property | `specs/verification-properties/[Vv][Pp]-*.md` | `VP-nnn` | `title`, `contracts` (`bcs`, else `source_bc`), `method` (`proof_method`: `kani=proof`, `proptest=property`, `tla+=model-check`, `fuzz`, `unit`, else `manual`*), `module`, `replaced_by` | `withdrawn`; `deprecated`, `retired`, `removed` = `retired`; else `draft`, and with `verification_lock: true` the id in `proven` |
| story | `stories/**/*.md` with `document_type: story`, or none and a stem `S-*` | `story_id`, else the stem's leading `S-n.nn`; unfit: D6 | `title`, `contracts` (`behavioral_contracts`), `depends_on`, `points`, `priority` (else `P2`*), `kind` (`tdd_mode: facade` = `facade`, else `feature`*), `criticality` `medium`*, `cycle` `_standing`, `aliases` | `merged`, `done` = `draft` and done (3.4); `superseded`, `retired`, `dropped`, `cancelled`, `abandoned` = `dropped`; else `draft`, in flight |
| epic | that glob with `document_type: epic` | `E-<n>` from `epic_id` `E-n` or `EPIC-n`; else left out | `title`, `capabilities` (`prd_capabilities`), `cycle` `_standing` | `open` |
| holdout-scenario | `holdout-scenarios/**/*.md` | `id`, else the stem's `HS-nnn`, if unique and not under `wave-scenarios/`; else the next free | `title`, `contracts` (`behavioral_contracts`), `category`, `must_pass` | `retired`, `consumed` = `retired`; `active`, `draft` = `active`; else `stale`* |
| research-report | `research/**/*.md`, `specs/research/**/*.md` | `<date>-<slug>`: the date in the stem, else of `date`; else left out | `title`, `kind` `technical`* | - |
| deferred-item | the open rows of `**/tech-debt-register.md` (5.4) | `td-<n>` | `title`, `target: unscheduled`, `source`, `severity`, `decided` | - |
| Plain moves | `specs/product-brief.md` (brief, `status: draft`); `specs/prd.md`; `specs/architecture.md` (overview); `specs/domain-spec/*.md`; `specs/prd-supplements/{nfr-catalog,error-taxonomy,interface-definitions}.md` as `nfr`, `errors`, `interfaces`; `phase-0-ingestion/**/*.md` (analysis, scope `codebase`); `semport/<ref>/**/*.md` (scope `<ref>`); `design-system/**` (raw) | - | `title` | - |

Every other file is `not_imported` and stays at the tag. `[sections]`, the level-2 sections removed:
every kind `Changelog`, `Change Log`, `Amendment History`; contract `Traceability`, `Related BCs`,
`Architecture Anchors`, `Story Anchor`, `VP Anchors`, `Verification Properties`; prd `Behavioral
Contracts Index`. `[rename]`: contract `Description=Behavior`, `Edge Cases=Edge cases`,
`Canonical Test Vectors=Test vectors`; story `Acceptance Criteria=Acceptance criteria`. A heading is
compared without a leading number and a trailing ` (Recommended)`.

### 3.4 What the import writes besides artifacts (for `survey-plan`, `baseline`)

- `factory.toml`: `detection.detect_and_render(root, auto_allow).text` plus `[caps] waived`, paths
  under the state directory. `.gitignore`, `notes.json` as `init`'s.
- `BL.create(W, "import", head=<the integration branch's commit>, release_tag=<fact 4 on the
  release branch, or "">, contracts=<the ids imported as draft>)` alone writes the closure's
  `baseline` and pages the ids (a closure's cap). Then `closure_update(W,
  "_standing", "import", "", ...)` sets `state: "closed"`, `closed: now` and `proven`, no more.
- A done story: `closure_update(W, "_standing", "story", id, ...)`: `state: "closed"`, `closed: now`,
  `admitted_by: "import"`, `delivery = {"state": "merged", "merged_sha": <head>, "at": now}`.
- `decision_open(W, cycle="_standing", kind="spec", packet=<`# spec`, a blank line, a one-line
  summary, the counts>, digest=spec_digest(W)[0],
  accepted=<ids>, now=now)`, then `settle_decision(W, "spec@_standing", "approve", {}, "", "",
  settled_by="import", now=now)`. No `files` (D9).
- Per epic in flight, in number order: `requests.request_new(W, title="Resume E-<n>: <epic
  title>", body=<a line "- <id>: <title>" a story>, now=now)`; titles cut to 80 characters, 60
  stories a request.

### 3.5 Messages with a remedy (C4 runs each as the refused caller)

M1 `the old state has <n> uncommitted file(s): <first 10>; commit them in .factory and run
again`. M2 `the story worktree <path> has uncommitted work; commit it there and run again`. M3
`the old state is not mounted: run git worktree add .factory factory-artifacts`. M4 `the tag
factory-pre-1.0 names <sha>, not the old state's tip: delete or rename it (git tag -d
factory-pre-1.0) and run again`. M5 `state is busy; run again`. M6 `<W> is not the import's work
directory; move it aside`. A kept worktree's `reason` ends `git worktree remove <path>`.

**M3's forms (ruled 2026-11-30, the fifth round).** The mount refusal prints a command only for a row of its own
closed table of facts, read from `git worktree list --porcelain` in the root and from what stands at `.factory`;
the test runs every printed command as printed, over the generated combinations of facts, and holds that it
exits 0, that no worktree, commit or file is lost, and that the next dry run answers `planned`. Every other
combination gets one general form that prints no command: it names the two facts and what the import needs
(the branch `factory-artifacts` checked out in a worktree at `.factory`, and nothing else there).

### 3.6 Test support for later units

`tests.unit.importer_layouts`: `LAYOUTS` (eight names to `{path: text}`), `EXPECTED`,
`legacy_project(tmp_path, layout, *, worktrees=(), dirty=()) -> Path`, `run_import(root, *args,
tty=True) -> tuple[int, dict]`. The layouts: `skeleton`, `subsystem-dirs`, `planning-only`, `phases`,
`flat-slugs`, `upper-vp`, `large` (over the caps; a name with a space and `é`), `in-flight`.
**Changed promises.** None.

## 4. Interfaces this unit needs

**At the base** (each opened): `dispatch` (`Command`, `Reply`, `Refuse`, `Invocation`); `mount`
(`detect`, `ensure_excludes`, `STATE_BRANCH`); `gitrun.git`, whose `env` wins over the stripped
`GIT_*` keys; `store` (`locked`, `write_via_tmp`, `now`);
`cycles.closure_update`; `decisions` (`decision_open`, `settle_decision(..., settled_by=, now=)`);
`digests.spec_digest`; `artifacts` (`registry`, `kind_of`, `Kind.expected_rel`, `check_text`,
`check_paths`); `frontmatter.split`; `config.loads`; `commits.flush`.

**Promised by wave 1, opened when the unit is cut.** `init-detect` 3.2:
`detect_and_render(root, auto_allow=None) -> Detection`; `render_config(root, auto_allow)`, which
runs no trial (the dry run); its test support. `catalogue` 3.1, 3.2: a checked row for every kind,
with `id` and `mint`; `K.links` resolving `aliases`; `next_id`. `cycles` 3.2: `request_new(project, *,
title, body, now=None)`, `requests_queued`. `records-locks` 3.1, 3.2 (P1, P2): `decision_open(...,
accepted=())`, `story_done`, `accepted_records`, `proven_properties`. A1, A2, C6, P3 use that code.

**Seams, same wave** (`RS` 2). (a) `baseline`, below this unit (P6): `BL.create`, given `W`,
which holds `.factory` and no repository; `BL.read`; `X/test_baseline__importer.py` (`RS` 3).
(b) `survey-plan` (P4) reads 3.4 for rows 4, 7 and 9 of `tables/routes.toml` and writes
`X/test_importer__survey_plan.py` on 3.6.

**One home.** Read, never retyped: each new path (`expected_rel`, or a `to` that R1 holds to
`kind_of`), each status value and required heading (the registry), the id formats (`mint`),
`STATE_BRANCH`, the config text. New shared names: `imports.TAG = "factory-pre-1.0"`,
`IMPORT_SUBJECT = "import to the 1.0 layout"`, `REPORT_REL`, the layouts. Held by a tie test, their
home being private elsewhere (A2, P3): `init`'s two files, flush's message form, the next number.

**Facts about tools** (run in `mktemp -d`; git 2.50.1, macOS).
1. `git worktree remove <p>`: exit 0 when the only extra files are ignored, the branch kept; 128
   with an untracked file or a locked tree.
2. `git update-ref refs/heads/factory-artifacts <new> <old>` moved the branch the mount had checked
   out; with another `<old>`, exit 128. Then `git -C mount diff --quiet <old> --` and `diff --cached
   --quiet <old> --` exited 0, and `reset -q --hard HEAD` left the new tree and untracked files.
3. With `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE` set, `git add -A .`, `write-tree`,
   `commit-tree <tree> -p <old>` made a commit of a plain directory, less what its `.gitignore` names.
4. `git describe --tags --abbrev=0 --match 'v[0-9]*' main` printed `v0.9.0`; with no tag, exit 128.
   `git worktree list --porcelain -z` kept a name with a space and `é` whole.
5. A sandboxed Bash call cannot write under `.git/` (platform item 41): a dry run never uses `W`.

## 5. Design decisions

- **D1. The new tree is built in `W` and switched in by one ref update.** The stores write only to
  a tree on disk, and the design wants one commit. `W/.factory` starts empty and takes the plan's
  files, `factory.toml`, then the records, `W` being the project given to the stores; a temporary
  index makes the commit, its parent the old tip. Until the update every command reads `legacy`.
  No `.factory` stands above `W`, which `store.write_via_tmp` needs.
- **D2. The plan is a pure function** of its arguments: a dry run, an import and a restart agree.
- **D3. The import makes its own commit,** `factory: import to the 1.0 layout` with flush's two
  trailers: flush would leave each file it rejects uncommitted for good.
- **D4. Imported, left out, or imported as it is.** Each planned file goes through `check_text`
  (its own path waived, references off). No error: imported. Only its size: imported and `waived`.
  Only `heading_missing`, `criterion_contract`, `forbidden_pattern`, `table_malformed` or a long
  line: imported as it is, listed `nonconforming`; its next edit must conform it. Anything else,
  a path of another kind, a needed key unread: left out with the reason. Q1.
- **D5. Two body rewrites beyond the spec's list:** `[rename]`, without which every old contract
  and story fails the heading check; and `title`, the old key or else the first level-1 heading
  less a leading `<words> <id>:`. No title: left out.
- **D6. Unfit ids.** A contract, subsystem, decision record or property whose id does not fit is
  left out (`id_unfit`): "identifiers kept". A story takes the next number in the epic its
  `epic_id` names, else in the first epic number above all in use, in byte order of the old ids; a
  full epic (99) spills into the next. The old id goes into `aliases`; `depends_on` is rewritten.
  The format is the row's `mint`.
- **D7. Defaults** are the starred values of 3.3, each listed; none makes a file approved, done,
  accepted or proven. **D8.** `caps.waived` holds paths (`tables/config-keys.toml`). **D9.** The
  `spec` record carries no `files`: 278 paths pass its 4,000-byte cap; `_stale` reads the current
  set. **D10.** Worktrees (`P3REQ-14`) go after the switch and only while the state tip is the
  import commit: later a 1.0 run may own one. **D11.** `--auto-allow` defaults to `off`, as in `init`.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| A file not UTF-8, empty or with no closing fence; a needed key outside 5.4's grammar; the register in another shape | Left out: `unreadable`, `unread:<key>`, `register_unread` | R4, R6, P7 |
| A name with a space, `é`, `*` or `[`; an id `../x`; a tracked symlink | Converted by the same rules; `id_unfit`; `not_imported` | P7 |
| No tracked file but `STATE.md` | An import of nothing: the baseline and a decision over the empty set | P1 |
| A record over its cap; `request_new` refuses; `detect_and_render` raises or its text does not load; `git` fails or prints a record of another form | Exit 2 before the switch, naming it | A6 |
| `flush.lock` held | Exit 2, M5 | A8 |

One broad `except`: the report file's write, in a dry run too; it gives `report: ""`, the error in
`next`.

**5.2 Kill points and shared state.** The import holds `locked(root, "flush.lock")` throughout;
`apply` is one loop over this table, the state read from disk each turn.

| State, as read | Step | Then |
|---|---|---|
| `legacy`: no tag; the mount clean but for untracked `local/`; worktrees clean | `update-ref refs/tags/<TAG> <tip> ""` | `tagged` |
| `tagged`: the tag is the tip; the mount clean | Clear `W` (5.3 c); `W/owner.json`; build; records; commit; `update-ref` the branch `<new> <tip>` | `switched` |
| `switched`: the tip's parent is the tag, its subject the import's; the mount is the tag's tree | `reset --hard` (5.3 b) | `at-import` |
| `at-import`: the tip is the import commit, the mount at it | Remove `W`; `ensure_excludes`; worktrees (D10); the report | done |
| `moved-on`: the import commit is an ancestor of the tip | Remove `W`; worktrees listed `kept` | `already` |
| Uncommitted work at `legacy` or `tagged`; the tag on any other commit | None: `blocked` (M1, M2); M4 | - |

Gaps, each with a kill in A4: after the tag; inside the build; after the commit; after the
switch; after the reset; between two worktrees. Every file is written by `write_via_tmp` or a store.

**5.3 Destructive actions.**

| | Action | Proof first | Test |
|---|---|---|---|
| a | Move the state branch | The old value in the call (fact 2); the new commit's parent is it | A6 |
| b | `reset --hard` in the mount | Fact 2's two diffs exit 0 against the tag; no untracked file outside `local/` | A6 |
| c | Remove `W` | A real directory in `<root>/.git`, no link, holding the import's `owner.json`; else M6 | A6 |
| d | `git worktree remove <path>`, never forced | Listed by this repository, directly under `<root>/.worktrees`, status empty, the state tip the import commit; git refuses the rest (fact 1) | A6, A7 |

**5.4 Text the unit reads but does not control.** Two surfaces, both closed.

*Old files.* What rests on the reading: the approved set, done stories, accepted records, proven
properties: grants. What is not read is left out; nothing is guessed. Grammar: a first line `---`
and a later `---`; between them `<key>:` then a bare scalar up to ` #`, a quoted scalar, a
one-line `[a, b]`, or nothing followed by `- <item>` lines; a level-1 or level-2 ATX heading
outside a fence; under `## Debt Items` one pipe table whose header's first cell is `ID`, a row
open when its `TD-<n>` is in no table under `## Resolution History`. Any other form is `unread`. Tests: R2 to R4, R6; the second checker is R3's
oracle, written from "What is converted". Other forms: one ledger entry.

*git's output.* `ls-files -z`, `status --porcelain=v1 -z`, `worktree list --porcelain -z`: records
split at NUL; one of another form stops the run, exit 2 (A6).

## 6. Findings

- **`P3REQ-14`.** (1) Clean pre-1.0 story worktrees under `.worktrees/` are removed: D10, A7. (2)
  The branches stay: A7. (3) Listed in the report and the dry run: C1, A7. (4) "State 2.15":
  `SP/topics/importer.md`. (5) The cutover text, `SP/packaging/cutover-projects.md`, is CO1's: a
  finding carries "Clean story worktrees are left to `vsdd import`". Outcome `left-for-builder`:
  "Built here: parts 1 to 4; remainder for CO1: part 5".
- **`AU-S2-07`.** (1) The import pair: the topic owns the steps, the table and the caps rule; the
  command file links it. Spec text only. (2) The other pairs (`init`; `survey`, `checkpoint`;
  `explain`; `retire`) are files of S1, S3, S4, T2 and S6. Outcome `left-for-builder`: "Built here:
  part 1; remainder for those packages: part 2".
- **`AU-S2-11`** is `lint`'s; its pointer in `SP/commands/import.md` goes with part 1 above.
- **Written by this unit:** F1 (S2a) a `spec` record cannot hold `files` within its cap. F2 (S2b)
  `SP/topics/state-commits.md` calls flush the one writer of state commits; its message form is
  private. F3 (S1) a waived file may grow. F4: withdrawn (`BL.create` pages the ids). F5 (B3)
  `SP/packaging/tests-python.md`: "cut from a real project". F6 (`close-out`) one more private
  frontmatter writer.

## 7. Tests

`R`, `P`, `A`, `C` are `U/test_importer_{rules,plan,apply,cmd}.py`. The environment is the
template's; `C` runs `P/bin/vsdd`.

| Test | Proves | Break |
|---|---|---|
| R1 | Each rule's kind, `to`, statuses and new headings are the registry's | Change a `to` |
| R2 | Forty rows by hand from "What is converted": each status map on both sides; an id that fits, one a digit short; `verification_lock` true, false, absent | `deprecated` = `draft` |
| R3 | `classify` equals the oracle over 2,000 seeded files | Swap two `[[move]]` rows |
| R4 | Each form of 5.4 is read; a nested map, block scalar, tab, open quote, BOM give `unread`, never a value | Read `key: \|` as text |
| R5 | `frontmatter.split(render(d))` is `d` for quotes, `#`, `: `, `é`, a long list | Drop the escaping |
| R6 | Open rows become items, resolved ones none; another shape `register_unread` | Ignore resolutions |
| P1 (8) | `build_plan` equals `EXPECTED`, written by hand; in any file order | Keep a slug; iterate a set |
| P3 | No unfit id, one, an epic at 98 and 99; `depends_on`, `aliases`; `next_id` is one above | Number in directory order |
| P4 | At the cap, one over, a long line: `waived` holds the second alone | `>=` |
| P5 | `check_paths` errors after an import are the report's `nonconforming`; no left-out file exists | Write a `frontmatter_invalid` file |
| P6 | 0, 1, 60, 61 stories in flight: 0, 1, 1, 2 requests, in epic order | Cut at 61 |
| P7 | The input rows of 5.1; `build_plan` never raises | Decode strictly |
| A1 | 3.4 through `closure_read`, `BL.read` (the ids: its `.contracts`), `story_done`, `accepted_records`, `proven_properties`, `spec_approved`, `requests_queued` | Empty `merged_sha` |
| A2 | `.gitignore`, `notes.json` equal a real `init`'s; subject and trailer keys a real flush's | Drop a trailer |
| A3 | The tip's parent is the tag; no old path; a flush is `clean`; an edit then flushes | Commit the records apart |
| A4 (6) | Each gap: before the switch `detect` is `legacy`, the mount unchanged; the next run `finished`, the tree an unkilled run's | Reset first |
| A5 | Each row of 5.2, from a built state | `moved-on` as `at-import` |
| A6 | Each action of 5.3, proof holding then failing; each late refusal of 5.1: nothing moved, reset or removed | Drop the old value; skip the diffs; skip `owner.json` |
| A7 | Clean and ignored-only removed, branches kept, listed; dirty, locked, or after a later state commit: kept; a path with a space and `é` | Force the removal |
| A8 | Lock held: exit 2, M5, nothing changed; released: it works | Take no lock |
| C1 | Every path of 3.1: keys, types, exit code, lists cut to 50 | Omit a key on `blocked` |
| C2 | Refs and trees unchanged; the report the one new file; its lists equal the import's, which it does not block | Count `local/` as uncommitted |
| C3 | A caller key, no terminal: exit 2; `--dry` is the dry run; accepted with a terminal | Check after the tag |
| C4 | M1 to M6, a kept worktree's line: the remedy run, the command then succeeds | Print `git tag -f` |
| C5 | The refusals of 1.4; `.factory-project/` untouched, listed | Import an unmounted branch |
| C6 | `init`, `validate --changed`, `refs <old id>`, `list story` after an import | Leave `STATE.md` |
| X1 | `RS` 3; written, not run | - |

## 8. Order of work, and what the builder returns

Before the builder starts: the four wave 1 units, `baseline` and `flags-core` on the stack, the
plan corrected for them. Steps: (1) `U/importer_layouts.py` with `EXPECTED`,
from `SP/topics/importer.md`, before any code; (2) `rules.toml`, `rules.py`, `oldfm.py`, `emit.py`
with `R`; (3) `plan.py` with `P`; (4) `apply.py`, `report.py` with `A`; (5) `cmd_import.py` with `C`;
(6) the spec files; (7) `uv run --no-sync pytest tests/unit/test_importer_*.py
--ignore-glob='tests/cross/*'` while working, then `tools/check.py`. Not touched: section 2's list,
the real projects on this machine. The return is the template's seven items.

**Open questions.** Q1 (user): a file whose body fails the 1.0 checks is imported as it is and
listed (D4, D5), or is left at the tag; headings renamed or not. Q2 (user): old
multi-repository state is not imported. Q3 (user): six of the eight layouts were read on this
machine, directory and key names only; the other two are not where the design says.
