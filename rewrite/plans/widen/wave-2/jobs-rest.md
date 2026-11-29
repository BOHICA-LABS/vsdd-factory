# Unit plan: jobs-rest (wave 2; package G1)

Brief `rewrite/spec/packages/G1.md`; spec `commands/{env-start,env-stop}.md`, `records/job.md`,
`topics/long-commands.md`. Base: trunk `f8db295b` with seam 1 (`49c010cb`), which changes nothing
of G1. Builds on `rewrite/plans/step-3/{jobs,jobs-b}.md`
(D1 to D22 stand unless changed here). **Waits for the first real run** (`../ORDER.md` 3): it
rewrites the start of `env`, story-path code, and is corrected after it. Cut above seam 2 and
`doctor`.

Paths as `../ORDER.md`; `SP` = `rewrite/spec`; `<x>::<n>` = `test_<n>` in `U/test_jobs_rest_<x>.py`; key = `job_key("env", subject,
"")`; **L** = the product lock `<key>.lock`; **S** = `<key>.settle.lock`.

## 1. Scope

**1.1 Built by this unit.** `env start` as one loop under one rule: the start calls of a subject
run one at a time under S, so a held L is a product's, and a product is stopped only through its
record's nonce. A readiness look (`ready`) that asks `curl` and opens no socket; with it the watch
after a launch ends on an event, which lets the test that failed under load (`WP-25`) hold. A cap
on the job log. A command cut at its deadline leaves no process (`ORCH-12`). The schemas
`job-record` and `env-result`.

**1.2 Already there** (read at the base). `G/env.py`: `start` probes L once; `_held_answer` and
`_wait_for_running` then reason about "a start in flight" from probes and reads in differing
orders; `_launch` takes S after L; the watch is a 2-second timer. `G/jobs.py`: no log cap; `prune`
unlinks side locks whoever holds them.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| Hub: `--repo`, a worktree per repository | `hub-state` (4) | `env start --repo x` exits 2; `cli::repo_refused` |
| The `{port}` check of `commands.run` | `init-detect` (1), `doctor` (2) | A command that ignores its port: `ready: false`; `ready::unanswered` |
| Flag values for the product (D31, F-KEY) | `flags-story` (3), a hunk after `env["VSDD_PORT"] = ...` | Nothing here reads `[flags]` |
| A sync's self-collected result (`D33-31`) | `team-sync` (3): a `JobSpec` field, a record key, a property of `job-record` | A key without the property fails `schema::every_record` |

**1.4 Ordinary use.** Rows 1 and 2 go through `P/py/launch.sh`, as `U/test_cmd_env.py` does.

| # | Row | Result | Test |
|---|---|---|---|
| 1 | `vsdd -C <dir> env start --subject <story> --json` by a marked agent (`P/methods/demo.md` step 1); again at that commit; again after a commit | Exit 0 with the six keys of 3.1, `ready` true once `url` answers; the same `pid`; a new `pid`, the old product gone | `cli::start` |
| 2 | The agent's `vsdd -C <dir> env stop`; a person's `vsdd env stop` | As at the base | `U/test_cmd_env.py::test_cli_env_commands`, `::test_stop_without_marker` |
| 3 | Twelve processes making call 1 at once | One product ever started; every call answers it | `stress::one_product` |
| 4 | The checkpoint after a start | Product stopped, record gone | `cli::checkpoint_stops` |
| 5 | A job whose command prints 1 MB | Result served; the log at most `LOG_CAP` + 64 bytes, newest lines kept | `log::job_end` |
| 6 | A product that never answers; a machine without `curl` | Exit 0, `ready: false`, the log line of 5.1 | `ready::unanswered` |
| 7 | Refused: L held by a process the tool did not record; S held past the wait | Exit 1, refusals 8 and 7; nothing killed | `loop::unusable_holder`, `::still_settling` |
| 8 | Refused: a port that already answers | Passed over, never handed out | `ready::port_choice` |
| 9 | Refused: the command exits on three ports | Exit 1, refusal 4 with the log tail | `ready::three_in_all` |

No corpus rows: the unit reads no shell text.

## 2. Files

**New.** `P/schemas/{job-record,env-result}.schema.json` (3.4). Under `U/fixtures/schemas/`:
`job-record/{valid_job-queued,valid_product-running,valid_minimal,invalid_product-port}.json`,
`env-result/{valid_started,valid_refused,invalid_no-ready}.json`, each invalid one with its
`.expect.txt`.
`U/test_jobs_rest_{loop,ready,log,schema,stress,cli,kill}.py`; `U/_jobs_rest.py` (test support).
`V/doctor/checks_jobs.py`, one row of `V/doctor/table.py` (JR-4).

**Extended.**

- `G/env.py`. Deleted: `_held_answer`, `_wait_for_running`, `_launch`. Rewritten: `start` (5.2),
  `_launch_locked` (D3, D4), `_answer`. Added: the names of 3.3, `_clear`, `_refusal`.
- `G/jobs.py`, additions: the names of 3.2 (three in `__all__`); three branches in `prune` (D5,
  D7); a call of `cut_log` in `worker_main`, in its alarm handler and in `JobContext.run`. One
  rewrite: the deadline branch of `JobContext.run` (D8).
- `U/test_env.py`. Removed, their cases now in `loop::`: the eight tests that name
  `_held_answer` or `_launch`, with their helpers; the case comment above them points to 5.2.
  `test_start_records_caller_and_port` expects six keys;
  `test_start_retries_on_the_next_port` is rewritten (D6). An autouse fixture sets
  `env.READY_SECONDS` to 0 and `env.probe_tool` to return `None`: every other test keeps its
  timing and asks no `curl`.
- `U/test_cmd_env.py`: the same fixture; `test_cli_env_commands` puts the stub (`upfile`) first
  on `PATH`, runs `LISTEN_RUN` and expects six keys;
  `test_start_refusal_another_start_still_settling` holds S, and a twin holding L expects
  refusal 8; `test_start_refusals_are_all_named_in_the_spec` reads the new phrase.

**Generated.** None (no prelude literal).

**Spec files.**

- `SP/commands/env-start.md`. In "Where the product runs", the text from "The port is the lowest"
  to the paragraph's end is replaced, in this order and in section 5's words, by: D4, with 3.3's
  command line and "exit 0, an HTTP answer of any status"; D3, its three ends, the 15 seconds,
  the two-second watch without `curl`; the same head commit answers the running record, a new
  one replaces the product; D1, with the wait of up to 50 seconds; the five rows of 5.2's first
  table, a record failing [[schema:job-record]] among "anything else", and "the tool does not stop
  what it did not record". "A start in flight" and "not yet listening" go. In "Output and failure cases": `{ok, url, port, pid, ready, log}`
  ([[schema:env-result]]); "after the five-second wait" becomes "after the wait for the settle
  lock".
- `SP/records/job.md`. The sentence on `<key>.settle.lock` gains: held from before the start call
  probes the product lock until it answers; `prune` leaves a key whose settle lock is held. "Cap
  4,000 bytes plus the log" becomes: "Cap 4,000 bytes for the record. The log is cut to its last
  256 KB, from a line start, under a line saying how many bytes were dropped: when its job ends;
  while a job's command runs, whenever it passes twice that; and, for a product's log, whenever a
  job or `env` command of the project finds it past twice that. The cap bounds what is kept, not
  how fast a process writes."
- `SP/topics/long-commands.md`: at its limit a command's whole group is killed (D8).
  `SP/commands/env-stop.md`: read back; nothing changes.
- `SP/schemas/{job-record,env-result}.schema.json` are C1's stubs: finding JR-2.

**Not touched.** Every other gate module; `S/checkpoint.py`, `D/deliver.py`; `tools/` (seam 2
holds both names, in `NON_PRELUDE_SCHEMAS`);
`U/{_repo,story_ready,_jobs_helper}.py`, `U/test_jobs.py`.

**Test support.** `U/_jobs_rest.py`, on `U/_repo.py::make_project` and `set_keys` as
`U/test_cmd_env.py` uses them: `project(tmp_path, run)`; `stub_curl(directory, mode)`, an
executable POSIX `curl` (`upfile`: 0 when `<directory>/up-<port>` exists, the port from its last
argument, else 7; `never`: 7; `always`: 0; `hang`: `sleep 30`; each call a line in `calls.txt`);
`LISTEN_RUN`, the product `echo $$ >> started.txt; : > <directory>/up-$VSDD_PORT; exec sleep 60`.
`cli::checkpoint_stops` uses `U/story_ready.py` as `U/test_checkpoint.py` does.

## 3. Interfaces this unit provides

**3.1 `env.start(root, subject, caller) -> (dict, int)`**; the command line is unchanged.

| Path | `ok`, exit | Keys |
|---|---|---|
| Launched, answers | true, 0 | `url` str, `port` int, `pid` int, `ready` true, `log` str |
| Launched; no answer in `READY_SECONDS`, or not measured | true, 0 | The same, `ready` false |
| Answered from the running record | true, 0 | The same; `ready` from one look now |
| Refused, 1 to 8 | false, 1 | `error` str, `log` str |
| Subject outside the grammar | `ValueError`; exit 2 | None |

`_answer(record, ready, log_path)` builds every `ok` result, `_refusal(error, log_path)` every
refusal; both validate against `env-result`. Only `ValueError` leaves `start`, and an unwritable
store's `OSError`, as at the base. Refusals 1 to 6 are the base's (no worktree; no `commands.run`;
no port free; exited on three ports; `ports.lock` held; record over the limit). (7) `another
start of this subject is still settling`: S not had within `_START_ATTEMPTS * READY_SECONDS +
_STARTING_WAIT`, read at call time. (8) New: `the product lock stays held: <path of L> is held by
a process the tool did not record`. No message names a command. `env.stop`: unchanged.

**3.2 Added to `G/jobs.py`.**

- `LOG_CAP = 256 * 1024`. `cut_log(path, *, cap: int = LOG_CAP, over: int | None = None) -> int`:
  when the file is larger than `over` (default `cap`), keeps its last `cap` bytes, less a partial
  first line, under the line `# log cut: <n> bytes dropped`, written in place; returns the bytes
  dropped, else 0. Never raises.
- `take_lock(path, *, wait: float = 0.0) -> int | None`: opens with `O_RDWR | O_CREAT`, takes the
  flock without blocking and returns the descriptor only when its `(st_dev, st_ino)` is the
  path's; another inode is closed and tried again at once, a held lock every 0.05 s until `wait`
  has passed. `None`: not had.
- `stop_products(..., nonce: str | None = None, own_settle: bool = False)`: `nonce` is one more
  filter that must equal the record's; with `own_settle` a `starting` record is not passed over
  for a held S (the caller holds it).
- `JobContext(..., log_cap: int | None = None)`: with it, `run` without `output=` calls
  `cut_log(self.log, cap=log_cap, over=2 * log_cap)` in its poll and at the command's end. Only
  the worker passes `LOG_CAP`.

**3.3 Added to `G/env.py`.** `READY_SECONDS = 15.0`; `PROBE_ARGS = ("-q", "-s", "-o", "/dev/null",
"--max-time", "2", "--noproxy", "*")`; `probe_tool() -> str | None`, `shutil.which("curl")`;
`_answers(tool, port) -> int | None`, the exit code of `[tool, *PROBE_ARGS,
f"http://127.0.0.1:{port}/"]` run with standard input closed, the environment `PATH` and
`LC_ALL=C` only and a 5-second limit; `None` when it could not be run or passed the limit; only 0
is "answers". `_record(store, key) -> dict | None`: the record when it parses, validates against
`job-record` (`S/store.py::schema_of`, imported in the function), and has `kind` `product`, a
`port` and that key; else `None`.

**3.4 The schemas** (draft 2020-12; `$id` the file name; root `type` `object`; every branch
`additionalProperties: false`; only keywords `vsdd/schema.py` enforces).

- `job-record`, `anyOf` of three branches, one per record builder of the base, each requiring
  exactly the keys that builder writes: *job* (`_job_record`; `args` and `error_shape` not
  required, the writer sheds them; the worker's `command_started` optional), *product*
  (`_product_record`), *minimal* (`_minimal_record`). Types as written: `v` [1]; `key`, `nonce`
  strings of length 16; `kind` and `state` enums (`job`: `queued`, `running`, `done`; `product`:
  `starting`, `running`; minimal: any of the four values the code writes, `queued`, `running`, `done`
  and `starting`. Amended on 2026-11-29: the sketch said five and counted `running` twice,
  `WB-jobs-rest-1`); `command`, `subject` non-empty strings; a key
  the code first writes as `None` is its type or null; `starts` integer from 1; `port` integer
  28100 to 28199.
- `env-result`, `anyOf` of `{ok [true], url, port 28100 to 28199, pid from 1, ready boolean, log}`
  and `{ok [false], error, log}`; the strings non-empty; every key required.

**Changed promises**, callers by `grep` at the base. `env.start` gains two keys (`G/cmd_env.py`
passes them on); `ready: false` at exit 0 replaces two refusals, so the three methods that
call it hold P-READY (`ORDER.md` 6.1). The deleted functions: `U/test_env.py` only. No
caller of `stop_products` (`S/checkpoint.py:87`, `D/deliver.py:610`, wave 1's `lifecycle-log`)
passes a new keyword; `init-detect`'s `JobContext` has no `log_cap`: never cut. `prune` (`attach`,
`env.start`) also cuts logs and leaves a key whose S is held. Unchanged (`step-3/jobs.md` 3):
`attach`, `JobSpec`, `list_jobs`, `product_ports`, and `JobContext.run` but its deadline (D8): one
command at a time, and a unit that needs two returns the need.

## 4. Interfaces this unit needs

**In the code at the base** (each opened). `vsdd.project.classify_worktree`; `Config.command`;
`vsdd.schema.validate`; `S/store.py::schema_of(name)`; `S/callers.py::caller`;
`C/dispatch.py::Reply.of`, `Refuse`; in `G/jobs.py`: `_acquire`, `_lock_held`,
`_unlink_lock_if_free`, `_delete_key`, `_group_alive`, `_terminate`, `_write_record`, `_key_paths`.

**Seams.** None with a unit built at the same time: no cross test. With the base:
`cli::checkpoint_stops` through the real `vsdd checkpoint`. Wave 1 promises planned against, to
be corrected: `session-rules` 4 (its call of `stop_products`); `init-detect` 4 (`JobContext`;
`U/_repo.py`).

**One home for each fact.** The worktree layout: `classify_worktree`. The schema registry:
`S/store.py`. The port range: `env._PORT_LOW`, `_PORT_HIGH` (`schema::ties`). `LOG_CAP` equals
`gate_evidence.LOG_CUT` by decision, another fact (`jobs.py` imports no state module). `env.py`'s
underscore imports from `jobs.py` stay; what newly crosses is public. New shared names: `jobs.LOG_CAP`, `cut_log`, `take_lock`;
`env.READY_SECONDS`, `probe_tool`; the two schemas.

**Facts about tools**, each run on macOS in a `mktemp -d` directory on 2026-11-26.

1. A flock on an unlinked inode succeeds beside one on the path's new file (A opened `k.lock`;
   it was unlinked; A, then B on a fresh open, took `LOCK_EX | LOCK_NB`): `both hold 'the lock':
   True | A's inode is the path's: False`. `_delete_key` unlinks free locks; hence `take_lock`.
2. After `os.truncate("x.log", 0)` an `O_APPEND` writer writes at the new end: `size after
   truncate + append write: 5`.
3. `curl` 8.5.0 with `PROBE_ARGS`, `http_proxy` naming a dead proxy: a listener 0; a 404, 0; a
   closed port 7; a listener that is not HTTP 1; without `--noproxy '*'` the open port 7. Linux:
   open question 1.
4. `tools/check.py::shipped_python_is_offline_stdlib` bans `socket`, `http` and `urllib` in
   shipped Python, not `subprocess`.
5. No `os.waitid` under Python 3.11.7 and 3.12.10 on macOS (3.13 and 3.14 have it). `(trap ''
   TERM; sh -c 'sleep 20') & sleep 30` in its own session, cut after 1 s: as built, two survivors;
   the leader unreaped through the grace and KILL always sent, none.

## 5. Design decisions

- **D1. One rule: the start calls of a subject run one at a time under S**, taken with
  `take_lock` before L is probed and held to the return. Under S nobody else is starting, so a
  held L is a product's or a stranger's and a `starting` record a dead call's. A lock is the path's inode (fact 1).
- **D2. The loop kills nothing itself:** `stop_products(root, subject=..., nonce=...,
  own_settle=True)` reads the record again and stops only that nonce, once per nonce. What the
  tool did not record is waited on (`_STARTING_WAIT`), then refused.
- **D3. Readiness is `curl`'s exit 0 on `url`**; shipped Python opens no socket (fact 4). The
  watch polls the process every 0.05 s and looks every 0.25 s. It ends on the exit (the next
  port; "three in all" counts launches), on an answer (`ready` true), or once `SETTLE_SECONDS`
  has passed and either no `curl` was found or `READY_SECONDS` has (`ready` false). `ready` is not
  stored: an answer from the record looks once.
- **D4. A port that answers before the launch is passed over**, in the choice under
  `ports.lock`, else a stranger's listener reads as this product's; it is no attempt of the
  three, and the log names it.
- **D5. The log is cut in place** (fact 2), at the evidence store's 256 KB: by the worker when
  its work has returned and in its alarm handler; by the worker's `JobContext.run`; by `prune`
  per key: at the cap when L is free, past twice the cap when L is held and the record's `kind`
  is `product`, never for a live job.
- **D6. The test that failed under load** shrank the watch to 0.3 s, less than a loaded machine
  needs to start a shell. On events now: the stub `upfile`; the product `exit 1` on 28100,
  `LISTEN_RUN` otherwise; both waits 60 s.
- **D7. `prune` leaves a key whose S is held** and unlinks side locks only through
  `_unlink_lock_if_free`.
- **D8. The deadline** (`ORCH-12`): TERM to the group; 5 s of grace with the leader unreaped, so
  that its id stays the group's (the proof the KILL needs), cut short only where `os.waitid` with
  `WNOWAIT` exists and shows it gone (fact 5); KILL to the group in every case; then the reap.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| No `curl` on `PATH`; `curl` cannot be run, passes 5 s, or exits other than 0 | `ready: false`. Log: `# readiness not measured: curl was not found on PATH` (watch of 2 s), or `# not ready: <url> did not answer in <n> s (last curl exit <c>)` | `ready::unanswered` |
| Every port answers or is held | Refusal 3 | `ready::port_choice` |
| Record absent, not JSON, failing `job-record`, of another key; `starting` with no pid; its group gone | Under this call's L: cleared, replaced. Under a held L: nothing stopped; 5 s; refusal 8 | `loop::clears_stale`, `::unusable_holder` |
| `git rev-parse HEAD` fails | Head `""`: a record with a commit is replaced, one with `""` answered (step-3 D17) | `loop::head_unreadable` |
| S not had within the wait | Refusal 7 | `loop::still_settling` |
| The log absent, a directory, unreadable | `cut_log` returns 0, changes nothing | `log::cut_never_raises` |
| A project path with a space and a non-ASCII letter | Start, answer and stop work | `cli::odd_path` |

No broad `except`: `cut_log` catches `OSError`; `_answers` `OSError` and `TimeoutExpired`.

**5.2 Kill points and shared state.** Under S the loop is one pass over this table until a row
returns; each round probes L and then reads the record.

| L | Record | Action |
|---|---|---|
| taken | any | `_clear` the stale record and result; launch |
| held | `running`, group alive, commit is the head | answer |
| held | `running`, group alive, another commit, nonce not yet stopped | stop by nonce; again |
| held | `starting`, a pid, group alive, nonce not yet stopped | stop by nonce; again |
| held | anything else, or a nonce stopped once already | wait 0.05 s; 5 s after the start or the last stop, refusal 8 |

The writes of one start, in order, and what a kill after each leaves (its flocks die with it):

| Killed after | Left | The next start | Case of `loop::kills` |
|---|---|---|---|
| S or L taken | Nothing | Launches | `nothing_written` |
| Record `starting`, before the fork | A stale record, L free | Clears, launches | `before_fork` |
| The fork, before the pid is written | An orphan holding L; no pid recorded | 5 s, refusal 8: a limit, finding JR-1 | `pid_unwritten` |
| The pid written (the watch) | An orphan holding L; `starting` with its pid | Stops it by nonce, launches | `loop::dead_settler`, a real kill |
| `running` written | A recorded product | Answers | `after_running` |

`loop::kills` builds on disk what each kill leaves. The record's writers: a start, under S and L,
and a stopper, which deletes it only once L is free. An unlink landing after a start's first
write is healed by its next write of the whole record (`loop::record_rewritten`; JR-3). The log
alone is written in place: a kill mid-cut leaves it empty, and nothing decides from a log.

**5.3 Destructive actions.**

| Action | Proof first | Test where it fails and nothing is touched |
|---|---|---|
| The kill of a product's group, through `stop_products` | Under S; the record valid, its group alive, L held; the nonce equal at the stop's own read | `loop::stop_matches_nonce`, `::unusable_holder` |
| `_clear` of a record and result | L is this call's and is the path's inode | `loop::take_lock` |
| `cut_log` | The path is `<16 hex>.log` in this store, from `_key_paths`, or the worker's log | `log::foreign_file` (`notes.log` there: unchanged) |
| `prune` unlinking side locks | Each taken first; S free | `loop::prune_settling_key` |

**5.4 Text the unit reads but does not control.** No shell text, and no grant. Closed: `curl`'s
exit code (a report and the pass-over; the grammar is "0 answers"); the record, by its schema.

## 6. Findings

- **`step3-jobs-fix-4-C2-1`** (fixed). (1) Decide on a read after the settle probe: D1. (2) Stop
  only the nonce first read: D2, `loop::stop_matches_nonce`. (3) A second start during the first's
  settle gets its pid, the product alive: `loop::live_settler`. (4) One loop, one rule: 5.2. (5)
  The stress test: `stress::one_product`.
- **`step3-jobs-fix-4-C2-2`** (fixed). (1) Stop on a `starting` record only when its orphan holds
  the lock: 5.2, fourth row. (2) A stale `starting` record (pid 999999) under a start yet to
  clear it, at both commits: `loop::stale_starting`. (3) The two kill tests: one kept, the other
  `loop::dead_settler`. (4) The case comment, (5) the spec sentence: replaced.
- **`PR4-2`** (left-for-builder: "Built here: parts 1 and 2; part 3 built by `agents-support`
  (`L::rerun`); remainder for E2: part 5; for B8: part 4"). (1) `long-commands.md` states the premise as observed: read
  back. (2) The job outlives its step: `U/test_jobs.py::test_job_outlives_killed_starter`, kept.
  (3) The re-run sentence and its lint. (4) The Linux leg. (5) The eleven-minute gate.
- **`ORCH-12`** (fixed): D8, `kill::term_ignored`. JR-5 (S1): `init-detect`'s own kill after
  `JobTimeout` is now redundant.
- **`WP-25`** (no ledger id; the builder writes it, fixed): D6. **`D33-31`**: `team-sync` (3).
- **The builder writes** JR-1 (G1): nothing stops an orphan whose pid was never written, nor a
  product that closed its lock; proposed: the launched shell writes its pid before `exec`. JR-2
  (C1): the two stubs replaced by the shipped files. JR-3 (G1): a stopper can unlink a record a
  start has just written; proposed: stoppers take S.
- **JR-4** (T1; fixed here): the Row R-CURL of `ORDER.md` 6.2; `cli::doctor_curl`.

## 7. Tests

The environment is the template's; `PATH` has the stub first and `HOME` is under `tmp_path`. No
test shortens a timer that an expected event must beat: waits end on the stub's file. Bounds:
`stress` 150 s, any other test 60 s. "Spy" = `env.stop_products` wrapped to count.

| Test | Proves | Break |
|---|---|---|
| `schema::every_record` | Every record written validates: queued, running, done, minimal; product `starting` without and with pid, `running` | `_product_record` gains a key |
| `schema::env_results`, `::ties` | Each row of 3.1 by keys, types and exit, against `env-result`; the schemas' port range, states and key length are the code's | `_answer` drops `ready`; `_PORT_HIGH = 28198` |
| `cli::start`, `::checkpoint_stops`, `::repo_refused`, `::odd_path` | Rows 1 and 4; 1.3; 5.1 | The commit comparison removed; `stop_products` returns `[]`; `--repo` accepted; the command split on spaces |
| `cli::callers`, `::doctor_curl` | P-READY and R-CURL, each as `ORDER.md` 6 words its test | As there |
| `stress::one_product` (clean; a stale `running` record; a dead settler's orphan) | Row 3: one new line in `started.txt`, one `pid` for all, one port in `product_ports` | `take_lock` returns without locking |
| `loop::live_settler`; `::stale_starting` (head; another commit) | C2-1: both calls get the first's `pid`, spy 0. C2-2, the first start's `_clear` delayed: its `pid`; or a new one, the first product gone | S not taken |
| `loop::dead_settler`, `::lock_stays_held` | A killed call's orphan is stopped by nonce and replaced; a product that left its group: one stop, refusal 8 | `own_settle` ignored; the once-per-nonce set removed |
| `loop::unusable_holder` (the six records of 5.1), `::stop_matches_nonce` | Spy 0, refusal 8, the holder alive; another nonce at the stop: nothing signalled. Each first passes with the reason absent | The group check dropped; the `nonce` filter removed |
| `loop::still_settling` | S held past the wait: refusal 7; held 0.2 s: answered | S taken without `wait` |
| `loop::clears_stale`, `::head_unreadable`, `::record_rewritten`, `::kills` (four cases) | 5.1; 5.2 | `_clear` skipped; an empty head never equal; the pid write a merge; row 4 without a pid |
| `loop::take_lock`, `::prune_settling_key` | D1: `_acquire` wrapped to unlink the path once, the descriptor returned is the new file's. D7: old files, S held, all stay | The inode comparison removed; the branch removed |
| `ready::answers_ends_watch`, `::unanswered` (`never`; no `curl`; `hang`), `::joined_looks_once` | `ready` true long before `SETTLE_SECONDS` (60); 5.1 with its log lines; one line in `calls.txt` | The answer not ending the watch; `ready` starting true; the joined answer waiting |
| `ready::port_choice`, `::three_in_all` | D4: none held, 28100; 28100 held, 28101; 28100 answers, 28101; 28100 held and 28101 answers, 28102; all answer, refusal 3. D3: exits on one port, the second; on two, the third; on three, refusal 4; 28100 answers and exits on 28101, 28102: 28103 | The look before the launch removed; a passed-over port counted |
| `ready::real_curl` (skipped without `curl`) | Fact 3 against `python -m http.server`: true; no listener: false | `--noproxy` dropped, `http_proxy` set |
| `U/test_env.py::test_start_retries_on_the_next_port` | D6: port 28101 | The exit not ending the watch |
| `log::cut_examples` | `job.md`'s sentence, lines of 100 bytes: absent, empty, exactly `LOG_CAP`: 0; 2,622 lines: 100 bytes dropped, 2,621 lines under the line; `over=2*LOG_CAP`: at it 0, a byte more cut; `cap=100`, eleven lines of 10: 10 dropped; no newline: `cap` bytes kept | `>` made `>=` |
| `log::cut_never_raises`, `::foreign_file`, `::product_log`, `::append_survives` | 5.1; 5.3; D5: `prune` cuts a live product's log, whose next line lands after the cut | `OSError` uncaught; `*.log` globbed; the product branch removed; a rename used |
| `log::job_end`, `::context_cut` | Row 5; `JobContext(log_cap=1000).run` printing 10 KB leaves under 3,000 bytes with the last line; without `log_cap`, uncut | The worker's call removed; `log_cap` defaulting |
| `kill::term_ignored`, `::grace_ends_early` | D8, fact 5's command cut after 1 s: `JobTimeout`, no process of its session left (bound 15 s); with `waitid`, a group dead of TERM is reported within 3 s | KILL only while the leader lives; the grace always in full |

## 8. Order of work, and what the builder returns

Before the start: the first real run passed, its fixes on the trunk; seam 2 and `doctor` below;
this plan corrected. Steps: (1) the schemas and fixtures, then `tools/check.py`; (2) `jobs.py`; (3) `env.py`,
`start` from the two tables of 5.2; (4) the tests and the edits of the two existing test files;
(5) the spec sentences; (6) `tools/build.py`. While working, run the unit's test files with
`U/test_{env,cmd_env,jobs,checkpoint}.py`; the whole suite once before reporting. In `jobs.py`
nothing is renamed, moved or reformatted.

Return the template's seven items: in (4) the four spec files and a search of `rewrite/spec` for
`_held_answer`, `_wait_for_running` and "start in flight"; in (6) the JR findings; in (7) no
cross test, and any need this plan did not list.

**Open questions.** (1) A probe: do fact 3's exit codes hold on Linux? `ready::real_curl` on the
first Linux run of `next.yml` shows it. (2) For the
user: readiness is asked of `curl`, with no key. A project's own command for it
(`commands.ready`) is built only on a yes.
