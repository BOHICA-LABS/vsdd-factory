# Amendment: `env start --head` (round `fix-env-head`; G1; closes WM-4)

Holds over `../wave-2/jobs-rest.md` and `../wave-3/gate-sweep.md`. Base: the stack's top, `f51e27f18`.
Paths as `../ORDER.md`; `SP` = `rewrite/spec`; `EV`, `CE` = `G/{env,cmd_env}.py`; IT =
`.worktrees/_integration`; H = `--head`'s commit; the home = `gatelib.integration_under_lock`;
`f::`, `c::` = `U/test_env_head_{flow,cli}.py`.

## 1. What changes and why

Goes: for a subject that is no story's, a start that runs the product in IT at whatever commit IT
holds, exit 0 (7.2), or refuses an absent IT; `ORDER.md` 9.5's limit sentences. Comes: such a
subject requires `--head <commit>`, the `sha` of the round's gate result; the start sets IT to it
through the home before it launches, and answers a running product only while IT stands at it. A
story subject and `gate sweep` do not change; candidate (a) of 9.5 is not built.

## 2. Files

Own: the two test files. Every other file is a hunk in G1's (`jobs-rest`); no landed test is
edited; one spec sentence is removed (5). The round owes the real story run (`ORDER.md` 1.1).

**`EV`, added** (`_worktree_dir`, `_launch_locked`, `_answer`, `_refusal`, `stop`: untouched):
- `in_integration(subject) -> bool`: `classify_worktree(subject)` is `None` or no `story`.
- `require_head(subject, head)`: `ValueError(M1)` when `head is None`, the subject fits
  `_SUBJECT_RE` and `in_integration(subject)`. `CE` alone calls it: the landed tests call `start`
  for `demo-<n>` with no head.
- `_head_refused(root, head) -> str`, before any lock, git as `_head` runs it. R9 unless `git -C
  <root> cat-file -e <H>^{commit}` exits 0. R10, when `_load_config_or_none(root)` gives a
  configuration, unless `git -C <root> for-each-ref --contains <H> --format=%(refname)
  refs/heads/<b> refs/remotes/*/<b> refs/heads/<P>* refs/remotes/*/<P>*` exits 0 and prints a
  line; `b` is `config.get("branches", "integration")`, `P` is `hooks.gitcmd.HOTFIX_PREFIX`,
  imported inside. A hotfix cycle's gate measures `hotfix/<v>` (`GR._target`, with `survey-build`'s
  `target_of`); the start reads no cycle record and never calls `target_of`, which makes the branch.
- `_launch_at(root, key, subject, caller, head, lock_fd, log_path)`, imports inside: `with
  gatelib.integration_under_lock(root, head, wait=gate_wave.LOCK_WAIT) as (tree, refused)`;
  `refused`: `_refusal(refused, log_path)`; else, inside the `with`, `_launch_locked(root, key,
  subject, caller, tree, head, lock_fd)`. A `WorktreeError` out of the home: `_refusal(str(exc),
  log_path)`.

**`EV.start`, changed:** the keyword `head: str | None = None`; with `None` every statement
evaluates as at the base. With a head:
1. after the subject check, before `store.mkdir`: `ValueError(M2)` unless
   `in_integration(subject)`; `ValueError(M3)` unless it fits `baseline._HEAD_RE` (imported inside);
2. in place of the `is_dir()` refusal and of `head = _head(worktree)`: a line of
   `_head_refused(root, head)` is `_refusal(<line>, log_path)`; `head` stays H;
3. the settle wait is `gate_wave.LOCK_WAIT + _START_ATTEMPTS * READY_SECONDS + _STARTING_WAIT`
   (170 s): a start waits for the delivery lock inside its settle lock;
4. row 1 calls `_launch_at`;
5. row 2 also requires `_head(worktree) == head`, read in that round: a read, never the home (7.3);
6. an `ok` answer gains `head`, H, as its last key and passes `_validated` again.

**Others.** `CE`: `--head` (`default=None`); `_run_start`, in its `try`:
`env.require_head(args.subject, args.head)`, then `env.start(..., head=args.head)`.
`P/schemas/env-result.schema.json` and its identical copy in `SP/schemas/`: the `ok` branch gains
`head`, not required: `anyOf` of a string of exactly 40 and one of exactly 64 characters (the
checker refuses `pattern`, 7.5). `TH/cases/ordinary-commands.toml`, appended, `where = "root"`:
`fix-env-head-1` to `-4`, `vsdd -C {root} env start --subject <s> --head <40 hex digits> --json`:
`W-01` as holdout-evaluator, `c-1` as ui-reviewer, `maintain` as each. `SP/commands/env-start.md`:
section 5. `G/gatelib.py`, `gate_sweep.work`: no change.

**The row for `ORDER.md` 1.1** (rule 2). `_launch_locked`'s row stands: `flags-jobs`' statement
is not met.

| File: statement | First | Second | Held by, unchanged |
|---|---|---|---|
| `EV.start`; `CE._configure_start`, `_run_start`; the syntax line of `env-start.md` | `fix-env-head`: 1 to 6; `--head` | `hub-gates` (5), cut After: `--repo`; the site's git and integration branch in `_head_refused` and in row 2's read; `repo` at `_launch_at`'s call of the home | `U/test_env.py`, `U/test_cmd_env.py`, `U/test_jobs_rest_{loop,schema,cli}.py` |

**The scripts' line**, appended to the task of each step that runs the product (`<dir>`:
`shellWord(RUN.dir)`; `<sha>`: the gate result's `sha`, through `safe()`): "Start the product with:
`vsdd -C <dir> env start --subject <subject> --head <sha> --json`, the method's start command with
the commit to run, as the whole command of its own Bash call with a Bash timeout of 600000."
`wave.js`: its UI review and holdout steps; `W`; `g.sha` of `integration-r<k>`. `verify.js`: the
same two; `E`; `b.sha` of `baseline-r<k>`. `maintain.js`: `scenario-freshness-b<i>`,
`accessibility`, `design-drift`; `maintain`; `g.sha` of `measured-sweeps`. A `sha` that is empty
or fails `safe()` starts no product: `wave.js`, a passed gate: `{ok: false}`; `verify.js`: M4, as
planned; `maintain.js`: the three tree sweeps `unfinished` as `unmeasured`.

**Plan lines that change** (for the launch notes). `wf-wave.md`: 1.4 row 7, 2 "Extended", 3.4, 3.5
`review(k)`. `wf-verify.md`: 1.3 row 4, 1.4 row 9, 2 "Extended" and (d), 3.3, D5, F2.
`wf-maintain.md`: 1.3 row 4, 2 "Spec file" (3), 3.3, 3.4 stage 2, N2 (`sha`), 5.1's gate-result
row with `sweeps::gate` and `seam::run`, F5 (and `ORDER.md` 9.9), 6. `ORDER.md` 9.5's limit
sentences are not written into `SP/workflows/{maintain,verify}.md`; P9 of
`RESOLUTIONS-workflows.md` stands. `flags-jobs.md` 1.4 W4: `--head` on the command line.
`hub-gates.md`: 1.4 row 6 and `g::env` carry `--head`; 2's `G/env.py` row, its list of the home's
users and `paths.txt` 476 to 480 name `start`, `_head_refused` and `_launch_at`, as the row above
gives them. `fix-gate-release` is told of `_launch_at`.

## 3. The behaviour

| # | Call | Verdict (exit) | From |
|---|---|---|---|
| 1 | Story id, no `--head` | The base's bytes; the home not entered | `start` |
| 2 | Story id, `--head` | M2 (2) | `start` |
| 3 | Any other subject (wave or cycle id, `maintain`, `spike-<name>`, any word), no `--head` | M1 (2) | `require_head` |
| 4 | `--head` outside `baseline._HEAD_RE` | M3 (2) | `start` |
| 5 | H no commit here; H on neither `<b>` nor a hotfix branch of this clone, local or remote-tracking | R9; R10 (1); no lock | `_head_refused` |
| 6 | No product of the subject | IT made, or forced to H and cleaned, under the lock; launched while it is held; `head` = H = the record's `commit` (0) | `_launch_at` |
| 7 | As 6: the lock busy for `gate_wave.LOCK_WAIT` (120 s); IT not the tool's; git refusing | The home's line or the error's text (1); IT untouched, nothing launched, no record, no port | the home |
| 8 | A product of the subject runs, its `commit` is H and IT stands at H | Answered from the record, with `head`; the home not entered | the loop's row 2 |
| 9 | A product of the subject at another commit, or IT moved from H | Stopped by its nonce, then 6 | its rows 3, 4 |
| 10 | A second start of the subject while the first waits for the lock | Waits for it, then 8 | the settle wait |

M1 `--head <commit> is required for subject <s>: its product runs in the integration worktree, at
the commit given`. M2 `--head is not taken for a story: <s> runs in its own worktree`. M3 `--head
must be a full commit id in lower-case hexadecimal, not '<text>'`. R9 `--head <H> is not a commit
of this repository`. R10 `--head <H> is on the history of neither the integration branch <b> nor
a hotfix branch: run the gate again and start at the commit it answers`.

**The ruling's points** ((iii): rows 4, 5; (v): row 2). (i) Row 3. A named spike's product runs
as built in IT, never in `.worktrees/spike-<name>` (7.2): its stale read closes by the same rule;
that it runs none of the spike's own commits stays, EH-2. (ii) Row 9, not a refusal naming `env
stop`, which stops only the caller's own products: the stop names the nonce read under the settle
lock and the next launch claims its port under `ports.lock` (`jobs-rest` D1, D2). (iv) The lock is
held until `_launch_locked` returns, as every holder of `local.LOCK` holds it while its call uses
IT; a killed start frees it. Afterwards a delivery or a gate's job sets IT beneath the running
product: `WB-gate-wave-5` (G1), not widened; the subject's next start is row 9.

## 4. Acceptance tests

Written first, in a repository of `U/_repo.py::make_project(remote=True)` (a space and `é` in its
path) whose product is `U/test_env.py::RUN`'s `sleep`, under that file's patches (`SETTLE_SECONDS`
0.3, `READY_SECONDS` 0, no `probe_tool`): no server, no network. H1, H2: commits of `develop`.
`seen` wraps `env._launch_locked`: IT's head, the `head` argument, and whether a new descriptor on
`deliver.lock` gets the flock. A refusal test first shows the call accepted.

| Test | Proves | Break |
|---|---|---|
| `f::stale_set`, `::absent_made` | Row 6, through `dispatch.main`. IT at H1, `--head H2`: exit 0; `seen` is (H2, H2, held); `head` and `commit` H2; the lock free after. IT absent: made | The home's call taken out; the launch outside the `with`; `head=` not passed by `CE`; no schema row |
| `f::home_refusals` | Row 7: a child holds the lock (`LOCK_WAIT` 0.3); a branch in IT with an untracked file; a plain directory; `set_integration` raising. Exit 1, the home's line for that state, `seen` empty, no `<key>.json`, no port, the file left | The refusal swallowed |
| `f::already_running` | Rows 8, 9. A product at H1, `head=H2`: the first pid gone, one stop with its nonce, record and IT at H2. Again: the same pid, the home not called. Then `set_integration(root, H1)` and `head=H2`: that pid gone, IT and record at H2 | Answer whatever the commit; row 2 without the tree read; the home on the answer path |
| `f::settle_wait` | Row 10. `_STARTING_WAIT` 0.4, `LOCK_WAIT` 6; a child holds `deliver.lock` 1.5 s; two threads start `W-01` at H2: both exit 0, one pid | The settle wait as at the base |
| `f::head_refusals` | Row 5: `f` × 40; a side branch's commit. Passing: H2; a commit of `hotfix/1.0.1`, cut from H1; one only under `refs/remotes/origin/develop` (a second clone commits and pushes, `git fetch` in the project) | `_head_refused` not called; the hotfix patterns dropped |
| `c::story_unchanged` | Row 1, through `dispatch.main` over a directory `.worktrees/S-1.01`: the answer's keys are `ok, url, port, pid, ready, log`, in that order; the record's are the seventeen `_product_record` writes, a literal; the home not called | `head` always added, in `start` or in `CE` |
| `c::usage`, 24 cases | Exit 2, `--head` in the error, no `*.json`, `*.lock`, `*.log` in the store. `S-1.01` with H2, `HEAD`, 39 digits, upper case: M2. Each of `W-01`, `c-1`, `maintain`, `spike-x`, `demo-1` with no head: M1; with `HEAD`, 39 digits, upper case: M3 | `require_head` not called; M2 or M3 not raised |
| `c::launched` | Row 6 once through `launch.sh`, as `U/test_cmd_env.py::test_cli_env_commands` and with its helpers; IT at H1, `--head H2`: `head`, the record's `commit` and IT's head are H2 | As `f::stale_set`'s |
| `c::one_caller`, `::schema_tie`, `::spec` | By `ast`, no module of `P/py/vsdd` but `EV` and `CE` calls `env.start` or imports `start` from `gates.env`. `"a"` × 40 and × 64 fit the schema's `head` and `_HEAD_RE`; × 39, 50, 65 fit neither. `env-start.md` holds 5's three refusal phrases | A second caller; `maxLength` 64 alone; a phrase dropped |

No differential is asked; `c::usage` gives each case its verdict, none exempt.

## 5. The limit

`SP/commands/env-start.md`; the nine phrases `U/test_cmd_env.py` pins stay. Syntax: `vsdd env start
--subject <id> [--head <commit>]`. Added after where a subject runs: "A subject that is no story id
names the commit its product runs: `--head <commit>`, a full commit id on the history of the
integration branch or of a hotfix branch as this clone holds them (nothing is fetched), required
for it and refused for a story id. Before a launch the start makes the integration worktree stand
at that commit under the local delivery lock ([[command:story-deliver]]), held until the launch
has answered. A running product is answered only when its record's commit is that commit and the
integration worktree stands at it; otherwise it is stopped and started again. A named spike's
product runs there too, at such a commit, never in the spike's own worktree." After "up to fifty
seconds": ", with `--head` up to 170: the wait for the delivery lock is added".

The limit sentence becomes: "A limit of the integration worktree: once the start has returned, a
gate's job, a local delivery or a start with `--head` for another subject re-sets the tree beneath
the running product, which is not told; the step that started it starts it again (WB-gate-wave-5)."
Output gains "and `head` on a start with `--head`"; the refusals, "the commit is not a commit of
this repository, is on the history of neither the integration branch nor a hotfix branch, or the
integration worktree could not be set"; the usage errors, rows 2 to 4. By a link, no list: what
makes IT the tool's, and the remedy when it is not, is [[command:gate-wave]]'s.

## 6. What each open finding becomes

| Finding | Becomes |
|---|---|
| WM-4, widened | Closed by `f::stale_set`, `::absent_made`, `::already_running`, `c::usage`, `::one_caller` and 2's line in the scripts; entered `fixed` by the orchestrating session. `WB-gate-wave-5` (G1) stays, with 5's sentence |
| `WR-gate-sweep-14`, `-C1-2`, `-C2-1`, `-C2-2`, `-F1-1`, `WB-gate-sweep-1` | Handed on by name: `-F1-1` to the round `fix-gate-release`, the other five to `fix-gate-sweep`; none is moot; nothing is planned in `gate_sweep.py` |
| EH-1, new (A6a, A6b; with WW-3's round) | `P/methods/{ui-review,holdout-eval}.md` give the start without `--head`, pinned by `T/lint/test_agents_reviewers_files.py::R10`; proposed: "…, or the start command the task gives". Until then the task's line and M1 lead the agent |
| EH-2, new (G1; `step-3/jobs.md` D17) | A limit, stated in 5: a named spike's product runs in IT at a commit of those branches, never in its own worktree. No agent holds `env` for a spike (7.1) |

## 7. Facts measured

`PYTHONPATH=plugins/vsdd-factory/py uv run --no-sync python -B -m pytest -q -p no:cacheprovider -s
<probe>` in `gate-sweep`'s `next/`; probes under `mktemp -d`; git 2.50.1.

- **7.1 The hook**, full registry, 2's corpus form: `code=0` for its four entries; `code=10
  [gate-guard/not_granted]` as spike-runner and as implementer.
- **7.2 As built**: IT at `c3da4d53`, `develop` at `9453d67b`: exit 0, the record's `commit` and
  the product's `git rev-parse HEAD` both `c3da4d53`. `spike-probe` runs in IT. IT set to another
  commit beneath a running product: the next start replaces it.
- **7.3 The home** makes an absent IT and, at the same commit again, removes an untracked file. In
  its body a new descriptor's `flock` on `deliver.lock` fails; a child started there leaves it free.
- **7.4 Git**: `cat-file -e <x>^{commit}` exits 0 for a prefix and for `develop`: M3 comes first.
  For a commit of `hotfix/1.0.1` cut from a tag, 2's `for-each-ref` prints nothing with the two
  `develop` patterns and both `hotfix/1.0.1` refs with all four; never `hotfixes/x`, `side` or
  `refs/remotes/origin/feature/hotfix/9`.
- **7.5 A prototype of 2** in a probe file, over 4's flow cases: each verdict as 3 gives it.
  Without change 5 the moved product is answered while IT stands at H1; without change 3 the second
  start is refused "still settling". `schema.check_subset` refuses `pattern`; 2's `anyOf` passes.

## 8. Open questions

None. (Settled by the orchestrating session, 2026-11-30: gate-sweep's entries are split by file, section 6;
R10 as written stands, no per-cycle check; the size of this file is accepted.)
