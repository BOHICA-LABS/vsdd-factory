# Unit plan: delivery-pr (wave 2, package G4a)

Brief `SP/packages/G4a.md`; spec `SP/commands/story-deliver.md`, with T-DELIVERY, T-BRANCH, T-NEVER,
T-REMOTE and T-PUSH (`SP/tables/{team-delivery,sync}-checks.toml`) and D38. Base: trunk `f8db295b`
with seam 1 (`49c010cb`). `WF/story.js` is built (trunk `4ee27b22`); its delivery loop is
`SP/topics/story-script.md`'s. Builds on
`rewrite/plans/step-4/delivery.md` (`S4`). Paths as `../ORDER.md`; `SP` = `rewrite/spec`; `DD` =
`next/tests/doubles/gh`; `F<n>` is a fact of `SP/topics/team-git-facts.md`; G<n> is promise
P<n> of `RG` (`RESOLUTIONS-gates.md`, beside this plan), section 2.

## 1. Scope

**1.1 Built by this unit.** `pr` mode of `vsdd story deliver`: the target's remote, a host the module
serves, the story branch pushed and the push judged by a fetch, the pull request opened or adopted
by its trailer, the CI wait, the merge at the reviewed head, adoption of a merge already made,
resumption after a kill at every write; "bring the story branch up to date" in two forms; the one
host module, for GitHub, and its test double; three slice findings.

**1.2 Already there.** `D/` holds local delivery whole (`S4` 3.5); `checks.mode` refuses `pr`. Reused
as built: the row functions of `checks.py`, `local.{hook_git, merge_in, TRAILER, LOCK, _point}`,
`U/delivery_fixtures.py`.

**1.3 Left out, and to whom**, with the refusal meanwhile.
- `delivery-governed` (3): `awaiting_merge`, `merge` decisions, dependency detection, the hotfix
  target, calling `host.close`. Row 11 as built; a merge the host refuses is P19a
  (`tf::host_refuses`).
- `team-delivery`, `hand-commits` (6): claim refusals, `queued`, `merged_by`, `landed`,
  `hand_commits`, T-BRANCH, an outside merge. P13b, P16, P19b (`tu::arrived_refuses`,
  `tf::merged_elsewhere`, `tf::host_queues`).
- `doctor` (2, after this unit): the branch-protection question: two functions and one keyword
  (3.4), one handler row and one control function (3.6). `rules-bash` (3): `merge-guard` reads `host.MERGE_ARGV`.
- `gate-plan` (2): readiness, through `checks.ci_required` (G11). `proof-brown` (7): E4's
  assertion. `close-out`: the briefing line; finding G3-1; D11, after the first real run. An issue
  as a notification: `survey-plan`'s question to the user.
- `flags-lifecycle` (5): F3's body sections. `BACKLOG.md` 2: other hosts (P5).

**1.4 Ordinary use.** `WF/story.js` leads a clerk to `vsdd story deliver --story <id> --run <id>
--wait 540 --json`; `vsdd init` sets `delivery.mode = "pr"` where the repository has a remote.

| Row | Test |
|---|---|
| A reviewed story, a GitHub remote, CI green: pushed, pull request opened, merged at the head, worktree gone | `tc::launcher` |
| CI still running at `--wait`: `pending`, then the result | `tc::pending` |
| A check fails: `ci_failed`, the checks named | `tf::ci_failed` |
| `delivery.ci = "none"`: merged with no wait | `tf::ci_none` |
| A conflicting pull request: `conflict`, the target merged into the story branch; after the repair the next call merges | `tu::conflict` |
| Run again after a kill at any write, or after the host merged at the reviewed head: `merged`, once | `tf::kill_points` |
| The target moved, the replay is clean: merged with no second review | `tu::clean_rebase` |
| Refused: no remote; not github.com; `gh` missing or logged out; a pull request without the trailer; an uncovered head; a person needed | `tf::refusals` |

The corpus: none. The unit reads no shell text.

## 2. Files

**New.** `D/host.py` (3.4); `D/remote.py` (3.5); `D/pr.py` (`deliver`: the `pr` sequence, the push
table, the two forms, the CI wait, `body`). `DD/gh` (POSIX sh, mode 755: `exec
"${GH_DOUBLE_PYTHON:-python3}" "$(dirname "$0")/gh_double.py" "$@"`), `DD/{gh_double,control,
__init__}.py`, `next/tests/doubles/__init__.py` (3.6). `U/delivery_pr_fixtures.py`;
`U/test_delivery_pr_{host,flow,update,cmd,findings,double}.py`: `th`, `tf`, `tu`, `tc`, `tx`, `td`.
`X/test_{team_core,verdicts_rest}__delivery_pr.py`.

**Extended.** `D/` is story-path code: lines are added, no body is rewritten; each changed `def`
line is named (`RG` 5).
- `D/deliver.py`: in `_after_run`, after row 3 and before row 4, `if checks.delivery_mode(config)
  == "pr": return pr.deliver(...)`; the keyword `url: str = ""` on `_events_and_flush` and
  `_cleaned` (the resumption passes `delivery["pr"]`), `pr: str = ""` on `_remember_merged` and
  `_merged_answer`; public wrappers `record`, `stale_output`, `merged_answer`.
- `D/checks.py`: `delivery_mode`, `ci_required`, the builders of the P rows, `review_state_pr`.
- `D/cmd_story_deliver.py`: the limit (3.1).
- `U/test_delivery_checks.py`: `test_refuses_pr_mode_and_rebase_strategy` and
  `test_refusal_order_names_the_first` expect P4a where they expected row 4.

**Generated.** None; no schema changes: the closure's `delivery` is open.

**Spec files.** `SP/commands/story-deliver.md`: a section "Pull-request mode" with 3.1 to 3.3 and D2
to D9; under "What it refuses": "`delivery.ci = "none"` stops counting once a chore story whose
`impl_method` is `ci` is delivered"; under "Verdict binding": "A rebase is kept only when every
commit keeps its patch: the base is then recorded anew, the red record is found by its patch id,
and `delivery.rebased` names the pair." Other packages' sentences are findings (section 6).

**Not touched.** `S/`, `G/`, `WF/`, `P/schemas/`, `V/config.py`,
`U/{story_ready,delivery_fixtures}.py`, `E/`; `checks.mode` (`pr` never reaches it).

Test support: `delivery_pr_fixtures`, with the stand-ins `remote_choice` (G10) and `red_by_patch`
(G9); `deliverable_pr(tmp_path, *, ci="required", **kw)` builds on
`delivery_fixtures.deliverable`: a bare repository as the remote `up`, addressed
`https://github.com/acme/tally.git` through `url.<bare>.insteadOf`; `develop` pushed with its
upstream; `delivery.mode = "pr"`, `state.push = false`; `DD` first on `PATH`. One project has a file
name with a space and a non-ASCII letter. No fixture is ignored by git.

## 3. Interfaces this unit provides

**3.1 The command.** Syntax, exit codes and the job as `S4` 3.1. In `pr` mode `JobSpec.limit_seconds
= (limits.gate_minutes + delivery.ci_wait_minutes) * 60`. Every path carries the ten keys of
`delivery-data`; `deliver.work` builds the result (`{**EMPTY, **result}`, then `_checked`).

| Path | `ok`, exit | Set besides `state` |
|---|---|---|
| `merged`, now or adopted | true, 0 | `pr` (link), `merged_sha` (on the target), `reviewed_sha` (the head delivered), `detail` |
| pending | true, 0 | exactly `pending-output` |
| `ci_failed` | true, 0 | `pr`, `detail` (`<check>: <link>`, or the build's last line), `reviewed_sha` |
| `conflict`, `review_stale` | true, 0 | as `S4` 3.2, with `pr` |
| `refused` | false, 1 | `error`; `pr` once known; `needs_person` on row 11 |
| `""`: crash, time limit, no configuration | false, 1 | `error` naming the log |

Usage: exit 2 (`S4` 3.1). `awaiting_merge`, `checkout_dirty`, `queued` are never returned.

**3.2 Rows in `pr` mode**, in order: 1 to 3, P4 to P6, 6 to 11 (the built functions), then P12 to
P20 as the sequence meets them. Texts are built in `checks.py`; one that names the tool is
`HostError.message`. `<b>` is the story branch, `<r>` the remote. A row without a text states its
condition and quotes git's or the host's last line.

| # | Fails when | `error` |
|---|---|---|
| P4a | `branch_remote` (D10) answers `none` | `delivery.mode = "pr" needs a remote: add one, or a person sets delivery.mode = "local"` |
| P4b | It is not `.ok` otherwise | Its `message` |
| P5 | `serves` is `None` | Names `<r>` and its address without credentials, and github.com |
| P6 | Strategy `rebase` | `delivery.merge_strategy = "rebase" delivers commits without the trailer: use "squash" or "merge"` |
| P12 | The host cannot be asked | `HostError.message` |
| P13a, b, c | Push not taken; commits arrived; push and fetch failed | b names the commits; bringing them in is not built yet |
| P13d | Rewritten outside the tool | `<b> at <L12> lacks the pushed head <P12>: put the pushed commits back` |
| P14 | An open pull request lacks the trailer | `<url> lacks the line "Factory-Story: <id>": add it to the body, or close the pull request` |
| P15 | Closed at this head | `<url> was closed unmerged at <L12>: reopen it` |
| P16 | Merged at another head | Names both heads; adopting it is not built yet |
| P17a | Deadline, no check | Names `delivery.ci = "required"` |
| P17b, P18 | Deadline: a check pending; mergeability unknown | `CI on <url> still runs after <n> minutes: run the story again`; `the host has not said whether <url> can merge: run the story again` |
| P19a | The host did not merge | Its last line |
| P19b | It accepted and has not merged | `the host accepted <url> and has not merged it: run the story again` |
| P20 | Merged, target not fetched | `<url> is merged as <sha12> but <target> could not be fetched: run the story again` |

Remedies run as tests: P14 in `tf::trailer_remedy`; "run the story again" for P17b and P19b in
`tf::refusals`.

**3.3 What it writes.** Closure `delivery`, through `closure_update`: the keys of `S4` 3.4, `pr` once
a pull request is known; `pushed`, the head the remote last took from this clone; `rebased`,
`{from, to, base, onto}` (D8); `base` through `admission.record_base`. Events `pr.created` and
`pr.merged` (`head`, `branch`, `story`, `url`). The push is one loop over this table
(`L` the local head, `P` = `pushed`):

| State | Push |
|---|---|
| `L == P` | none |
| `P` empty, or an ancestor of `L` | plain; `-u` while the branch has no upstream (F4) |
| `L` lacks `P` and `rebased` is `{from: P, to: L}` | `--force-with-lease=refs/heads/<b>:<P>` (F12) |
| `L` lacks `P` otherwise | none: P13d |

Exit 0 is accepted. Otherwise the branch is fetched and commits compared (F3, F17): the fetch
fails, P13c; the fetched head contains `L`, accepted; it equals `P`, P13a; else P13b. Accepted sets
`pushed = L`. Nothing is put back; T-BRANCH's put-back is M4's.

**3.4 `vsdd.delivery.host`**: standard library only at import; the one file that names the tool.
`Run = Callable[[Sequence[str]], tuple[int, str, str]]` (exit, stdout, stderr); `job_run(ctx) -> Run`
goes through `ctx.run`; `plain_run(cwd, *, timeout=20.0) -> Run` serves a caller outside a job:
closed input, the group killed at the limit.
- `serves(address: str) -> Repo | None`; `Repo(host, owner, name)`; `shown(address) -> str` drops
  any user or password.
- `find(run, repo, branch, base) -> list[Pull]`: this repository's own pull requests of that head
  and base, any state, newest first. `read(run, repo, number) -> Pull`. `Pull(number: int, url,
  state, head, branch, base, merged, mergeable, body)`: `state` is `open`, `closed` or `merged`;
  `merged` the merge commit or `""`; `mergeable` is `yes`, `conflicting` or `unknown`.
- `open_pull(run, repo, branch, base, title, body_file) -> Pull`; `close(run, repo, number) -> Pull`.
- `checks(run, repo, number) -> Checks(state, failing, pending)`: `state` is `pass`, `fail`,
  `pending` or `none`; `failing` pairs of name and link.
- `merge(run, repo, number, head, strategy, subject, body) -> tuple[Pull, str]`: the pull request
  read after the call, and the tool's last line when the call did not exit 0.
- `MERGE_ARGV = (("gh", "pr", "merge"),)`: what a rule guards.
- `HostError(Exception)`: `code` is `missing` (exit 127), `login` (exit 4), `failed`, `unreadable`
  or `timeout`; `message` names the fix (`gh is not logged in: run gh auth login in a terminal`).
  Every function raises it and nothing else.

**3.5 Other names.** `checks.ci_required(root, config) -> bool` (D9); `checks.delivery_mode(config)
-> str`. `remote.address(root, remote) -> str`; `remote.fetch(ctx, remote, branch) -> str`, the
fetched head, raising `RemoteError`; `remote.push(ctx, tree, remote, branch, head, *, pushed="",
lease="") -> tuple[str, str]`: `accepted`, `not_taken`, `arrived` or `unknown`, with the head or
git's line. `pr.body(root, story) -> str`: the title, the criteria, the trailer.

**3.6 The double.** `DD/gh` on `PATH`; `GH_DOUBLE_STATE` names a directory with `state.json` (written
under a file lock), `log.jsonl` and the bare repository's path. `gh_double.HANDLERS: dict[tuple[str,
...], Callable]` has a row for each form of D2; a call with no row exits 1 with `unsupported in the
test double` and is logged. `merge` merges for real in the bare repository and refuses a head other
than `--match-head-commit`; `mergeable` is a trial merge. `DD/control.py`: `set_checks(dir,
answers)`, `fail(dir, words, exit, stderr)`, `set_body(dir, number, text)`, `force(dir, **fields)`,
`calls(dir)`.

**3.7 Changed promises.** None: the new keywords default to today's behaviour.

## 4. Interfaces this unit needs

**At the base.** The names of `S4` section 4, each read in `D/*.py` there, and:
`JobSpec.limit_seconds`; `worktrees.detached`; `admission.record_base`; `cycles.{closures_list,
cycles_dir}`; `gate_evidence.evidence_write`; `Config.command`.

**Seams.** Through the base's real code: `tu::conflict` (`covering`, `record_base`), `tc::*` (the
job layer). Units built at the same time, each promise imported inside the function that calls it
and stood in by a fixture. G10, `team-core`: `vsdd.state.remotes.branch_remote(root, branch) ->
Choice`; `X/test_team_core__delivery_pr.py`. G9, `verdicts-rest`: `evidence(project, "red", story)`
finds the record by its patch id once `record_base(N)` is written;
`X/test_verdicts_rest__delivery_pr.py`, a clean rebase through both units. Provided: G11,
`checks.ci_required`, to `gate-plan` and `baseline`; 3.4 and `DD` to `doctor`. Relied on as built
(`RG` 4): `covering(project, subject, head=c)` returns a converged verdict whose head is `c`
whatever `delivery.base` is; `JobSpec.limit_seconds` stays.

**One home for each fact.** Read, not retyped: `local.TRAILER`, `local.LOCK`, `checks.refused`,
`DETAIL_CAP`. New shared names: `host.*` with `MERGE_ARGV`; `checks.ci_required`; `remote.push`;
the closure keys `delivery.pushed` and `delivery.rebased`;
`DD/control`. The row order exists twice, in `_after_run` and `pr.deliver`: `tf::row_tie` drives
both through one table of failing preconditions and compares the row named; the fold is CO-1.

**Facts about tools.**
- gh 2.104.0, from its own help: every flag and `--json` field of D2 exists; `pr merge`: "if
  required checks have passed, the pull request will be added to the merge queue", so exit 0 is not
  a merge; `pr checks --json` has `bucket` (`pass, fail, pending, skipping, cancel`); exit 4 is
  "requires authentication". The values of `state` and `mergeable` and the host's answers no record
  shows: open question 1.
- Run in a scratch directory, git 2.50.1: under `url.<bare>.insteadOf`, `git config --get
  remote.up.url` printed the github address, `git remote get-url up` the bare path. A rebase of the
  detached `P` onto `N` in a second worktree exited 0 and left the story branch at `P`; `git reset
  --hard <H'>` in the story worktree moved it. `git patch-id --stable` of `git diff B P` equalled
  that of `N H'`, not that of `N P`, and of `git show <c>` was equal pair by pair; the red commit
  was no ancestor of `H'`; a commit already on the target was dropped; a conflicting rebase exited
  1 and `rebase --abort` restored the head.
- F4 (`-u`), F9, F15 (the fetch form), F10 (prompts), F12, F16 (the lease), F3, F17 (a lost answer).

## 5. Design decisions

- **D1.** `pr` starts after row 3. `pr.deliver` calls the built row functions in the built order,
  with the fetched head `N` by commit id where local mode reads `refs/heads/<target>`: in `pr` mode
  the local target branch is never moved or read.
- **D2. The host's forms**, each with `-R <owner>/<name>`: `pr list --head --base --state all
  --json`; `pr view <n> --json`; `pr create --head --base --title --body-file`, then `find`; `pr
  checks <n> --json bucket,name,link`; `pr merge <n> --match-head-commit <H> --squash|--merge
  --subject "<id>: <title>" --body "Factory-Story: <id>"`, then `read`; `pr close <n>`. Only the
  exit statuses 4 and 127 decide anything; otherwise the state is read again.
- **D3.** `serves` reads the configured address, not the rewritten one. Spec: an `insteadOf` to
  another repository is not seen; the first pull request fails.
- **D4. Whose pull request.** Of `find`'s answers: an open one with the trailer line is adopted,
  without it P14; none open and one merged at `L`: the delivery is adopted; merged at another head,
  P16; closed at `L`, P15; else one is opened. An adopted title and body are never edited. Cleanup
  as `S4` D12; the remote story branch is left.
- **D5. CI.** `fail` when a bucket is `fail` or `cancel`; else `pending` when one is `pending`; else
  `none` for no check; else `pass`. Polled every `pr.CI_POLL` (15 s) until `ci_wait_minutes`. A
  failure is `ci_failed`; no check or a pending one at the deadline is P17: no implementer repairs
  a slow or absent CI. With `ci_required` false nothing is asked.
- **D6.** `deliver.lock` is held from the last read of the pull request to the merged record, not
  across the CI wait. Under it: the head test of `S4` D4; the pull request open at `L`; the merge;
  the read; the fetch; the record.
- **D7.** The branch is brought up to date only when `mergeable` is `conflicting`. One behind, or
  blocked by a rule, is the repository's (T-DELIVERY, `unmeasured`): P19a.
- **D8. The two forms** (`VSA-01`; `B` the recorded base, `N` the fetched target). The rebase form
  is tried when the closure holds no `hand_commits`, `B..P` no merge commit, and `L == P`. `P` is
  replayed onto `N` in `worktrees.detached(root, P, "rebase-<story>")`, never on the branch. It is
  kept only when the replay exits 0, `B..P` and `N..H'` are as long and pair by pair equal in
  `patch-id`, and every frozen file is the same blob at `P` and `H'`. Then, in order: `rebased =
  {from: P, to: H', base: B, onto: N}`; `reset --hard H'` in the story worktree; `record_base(N)`;
  `commands.build` (a failure is `ci_failed`); the lease push. No record is written again: the red
  lookup finds the red record by its patch id (G9). Otherwise the merge form:
  `local.merge_in` with `N`, as `S4` D10. `review_state_pr`: where `review_state` finds nothing and
  `rebased.to` is the head or its ancestor, the verdict about `rebased.from` stands for it. No
  reader in `S/` changes.
- **D9. `ci_required`** (`P3REQ-03`): `delivery.ci` is `required`, or a story closure of any cycle
  holds `delivery.merged_sha` and its story is a `chore` with `impl_method: ci`. A delivered story
  whose file cannot be read counts as one.
- **D10. The remote** is `branch_remote(root, target)` (G10): `none` is P4a, any other answer that
  is not `.ok` P4b; not on the stack, P4b with `the remote of <target> cannot be read`.
  `worktrees._remote_head` is neither called nor edited.
- **D11. `for_record`** (`S4R-delivery-C2-1`) is not changed here: its body is story-path code.
  `close-out` takes it after the first real run, with the sentence kept in `RG` 5.

**5.1 When it cannot measure, and unexpected input.**

| Case | Result (test) |
|---|---|
| `gh` absent, logged out, silent, or answering anything but the tables' JSON and values | P12; never `pass`, `yes` or `merged` (`th::errors`, `th::unknown_values`) |
| A fetch or a push fails; no remote, two and no upstream, an upstream on another ref | P13, P20, P4; "the push failed" is never "not taken" (`tu::push_table`, `tf::refusals`) |
| An address with credentials, a trailing slash, no `.git`, a dot in the name; another host, a path, `""` | Served or `None` by the grammar; no credentials printed (`th::serves_table`) |
| A closure that does not parse; a delivered story's file unreadable | The job layer's `""` row; `ci_required` true (`tx::ci_required`) |
| A frozen file absent at `H'`; G9 or G10 not on the stack | Not kept; after a kept rebase the red row refuses; P4b (`tu::kept_table`, `tf::refusals`) |
| A title with quotes, a newline, non-ASCII, over 200 characters; a remote `team/up`; the limit passing in a host call | One argument each, the title cut; the `""` row (`tf::odd_names`, `tc::limit`) |

No broad `except` is added.

**5.2 Kill points.** Killed after each write, the next call finds: the push: the same push is a
no-op, then `pushed = L`; `open_pull`: the pull request is adopted, `pr.created` written when the
log holds none for the link; `rebased`: `rebased.to` is not the head, so it is ignored and the
form chosen again; `reset --hard H'`: `rebased.to == L` and `base != rebased.onto`,
so `record_base(onto)`, then on; `record_base`: the push table's third row; the host's merge:
merged at `L`, so adopted, fetched, recorded; the merged record or the event: `S4`'s resumption.
`tf::kill_points` and `tu::kill_points` raise at each through `local._point` and run again. The
closure is written only inside `closure_update`.

**5.3 Destructive actions.** `reset --hard H'`: only with the story worktree clean, its head `P`,
`P` taken by the remote, and D8's proof (`tu::reset_proofs`: each failing, nothing moved). The lease
names `P`: a teammate's commit pushed in between stays (`tu::lease`, F12). The merge: the trailer,
the head, the verdict (`tf::refusals`).

**5.4 Text the unit reads but does not control.** (1) The remote's address, a grant (where pull
requests are opened and merged). Grammar: `https://[<user>[:<pw>]@]github.com/<owner>/<name>[.git][/]`,
`git@github.com:<owner>/<name>[.git]`, `ssh://git@github.com/<owner>/<name>[.git]`, owner and name
of `[A-Za-z0-9._-]`; else `None`. `th::serves_diff`: a second checker written from this
sentence, over generated texts. (2) The pull request's body, a grant (adoption): a line equal to
`Factory-Story: <id>`; `th::trailer_diff`. (3) The host's JSON, a grant: the fields and
values of `host.py`'s tables; else `unreadable`. (4) Last lines of git and the host are only
quoted. All closed; (3) only against the double (open question 1).

## 6. Findings

- **D33-18.** (1) One module: 3.4. (2) Nothing else names the tool: `th::tool_named_once`,
  which exempts `R/merge_guard.py` by name until `rules-bash`. (3) No configuration key. (4) A host
  it cannot serve: P5; T-SWITCH and `doctor` call `serves`. (5) `release` uses it: `release` (4).
  `left-for-builder`: "Built here: the module, P5, `MERGE_ARGV`; remainder for H5, T1, M2, G7:
  their calls."
- **D33-17.** Built: refs written out on both sides; one function, two forms; a rebase only from
  `pushed`; the lease with its value; a push judged by a fetch. `left-for-builder`: "remainder for
  M4: its refusals, `merged_by`, `landed`, `hand_commits`, `queued`, T-BRANCH."
- **VSA-01.** (1) The base recorded anew: D8. (2) The lookup clause: built by `verdicts-rest`
  (its D5, G9); nothing is written again here. (3) Spec text: here for
  story-deliver.md; `evidence-lookup.md` gets `verdicts-rest`'s sentence alone; `worktrees.md` is
  handed on. (4) The fixture: `tu::clean_rebase`, and the cross test. `left-for-builder`: "Built
  here: 1, 4; remainder for G3: 2 (`verdicts-rest`) and G3-1 (`close-out`); S3: the sentence."
- **P3REQ-03.** Built: D9 and the wait. `left-for-builder`: "remainder for G5: readiness lists no
  CI chore when `ci_required` (`gate-plan`, G11); S2c: the briefing line (`close-out`); E4: the
  assertion; S1, W6: the sentence in `config/delivery.md`, `workflows/feature.md`."
- **S4R-delivery-15**, **-C1-2**: a test each, as their outcomes give it
  (`tx::conflict_files`, `tx::trailer_event`). `fixed`. **-C2-1**: `left-for-builder`, "remainder
  for G4a (`close-out`, after the first real run): D11".
- Not this unit's: `AU-S2-01` (the orchestrating session's text), `PR4-1` (`doctor`).
- Written here. **G3-1** (G3): after a kept rebase that did not end `merged`, `covering` and the
  survey's `reviewed` rung do not hold and the story is reviewed once more; a verdict covering
  `delivery.rebased.from` should cover `.to`. **CO-1** (section 4). **E1-1**: three
  packaging files name `tests/e2e/fakebin/gh`. **H5-1**: `merge-guard.md` names the tool.

## 7. Tests

Each `refused` test first runs the same project to `merged` with the reason absent.

| Test | Proves | Break |
|---|---|---|
| `tc::launcher`, `pending`, `limit` | 1.4 rows 1, 2 through `py/launch.sh cli`; 3.1's limit | Drop `pr` from the merged record; skip the CI wait; pass no `limit_seconds` |
| `tf::path_table` | 3.1: keys, types, `ok`, exit on each path, against the schema | Build a result without `EMPTY` |
| `tf::ci_failed`, `ci_none`, `ci_table` | D5 by hand: no check; pass; pass, skipping; pass, fail; fail, pending; cancel; pending; a poll before the deadline, one at it | Treat `cancel` as pass; compare the deadline with `>` |
| `tf::refusals`, `trailer_remedy`, `host_refuses`, `host_queues`, `merged_elsewhere` | P4 to P20; nothing pushed or merged before the row | Skip a row |
| `tf::row_tie` | Section 4 | Swap two rows in `pr.deliver` |
| `tf::kill_points`, `tu::kill_points` | 5.2: one merge commit, one event of each type | Drop the adoption of a merged pull request |
| `tf::lock_span`, `odd_names` | D6: a second delivery merges while the first waits; 5.1 | Lock before the wait; leave the title unquoted |
| `tu::push_table` | 3.3: each state and judgement, one with a lost answer (F3) | Answer `not_taken` without the fetch |
| `tu::lease`, `arrived_refuses`, `reset_proofs` | 5.3 | A bare `--force-with-lease`; reset without the head test |
| `tu::clean_rebase`, `kept_table` | D8 by hand, G9 stood in: one commit kept; two kept; one dropped; one changed; a merge commit in `B..P`; `hand_commits` set; a frozen file changed on the target | Keep a rebase whose lengths differ; skip `record_base` |
| `tu::conflict`, `stale_after_rebase` | 1.4 row 5; `review_stale` at `rebased.to` | Read `refs/heads/<target>` for `N` |
| `th::serves_table`, `serves_diff`, `trailer_diff` | 5.4 | Accept any host ending in `github.com` |
| `th::errors`, `unknown_values`, `run_timeout` (bound 5 s; the double sleeps 30) | 3.4: each code; only `HostError` leaves | Map an unknown `mergeable` to `yes` |
| `th::tool_named_once` | `D33-18` (2), over `P/py/vsdd/**/*.py` | Start `gh` from `pr.py` |
| `tx::ci_required` | D9 by hand: required; none, nothing delivered; a delivered `ci` chore; one not delivered; a chore of another method; a feature; an unreadable file | Drop the `merged_sha` test |
| `tx::conflict_files`, `trailer_event` | Section 6; `D33-21`'s test holds | As the outcomes state |
| `td::unsupported`, `match_head`, `state_lock` | 3.6 | Exit 0 on an unknown command |
| The two cross tests | G10: P4a, P4b, a delivery. G9: a clean rebase merged with no second review or red run | Not run |

Environment as the template gives it. Tests replace the CI wait's clock (`pr._clock`,
`pr._sleep`): none waits.

## 8. Order of work, and what the builder returns

Before: the unit is cut from the stack's top. Steps: (1) `DD`, `td`; (2) `host.py`, `th`; (3)
`remote.py`, the push table; (4) the rows, `pr.deliver` up to the merge, the edits of `deliver.py`
and the command, `tf`, `tc`; (5) D9; (6) the two slice findings; (7) D8's rebase form, alone (open
question 2 may remove it); (8) the cross tests, the spec file, every check. The return is the template's seven items; item 3 also lists every existing line
of `D/` changed beyond section 2.

**Open questions.** (1) Probe P-GH, on a scratch GitHub repository: the JSON of `pr list` for an
open, a conflicting and a merged pull request; `pr checks --json` with no, pending, failed and
passed checks; `pr merge --match-head-commit` with a stale head. A difference changes the tables
of `host.py` and the double only. (2) For the user: keep the rebase form? It is reached only
when a pull request conflicts and its commits still replay unchanged. Default: built as the spec
says; "no" removes step 7 and every forced push. (3) For the user:
GitHub Enterprise. Default: `github.com` only.
