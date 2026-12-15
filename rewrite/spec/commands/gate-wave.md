---
kind: command
id: gate-wave
package: G6a
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.2]
---

# `vsdd gate wave`

Runs every due wave check on the integration head as one job: suite, lint, build, mutation, clone fidelity
and UI.

## Syntax

`vsdd gate wave --wave <id> [--settle] [--repo <name>] --run <id>`. A job command
([[topic:long-commands]]). There is no `--only`: its whole check table runs. At a hub `--repo <name>`
names the member whose part of the wave the gate measures, else the run's repository; a name that is no
`[[repo]]` entry is refused, exit 2. In a single project `--repo` is refused, exit 2,
`--repo <name>: this project is not a hub`.

## What it does

"Runs the suite, lint and build on the integration head in a worktree the tool owns
(`.worktrees/_integration/`), so the person's own checkout is never switched. It also runs mutation testing
for stories that carry the requirement and the fidelity check for service clones the wave touched." The
checks run "in parallel inside the tool" — checks in different trees run at once, and one tree's commands
run in table order — and a check whose tree is its own runs in a detached worktree beside the integration
one; the check list is in [[topic:gates]]. The worker holds the local delivery lock from before the
integration worktree is forced to its last write, so a delivery cannot interleave with a measurement.
While its job runs it prints the pending output. Nothing is measured while a story of the wave is pending:
the pending stories are named, and the measurement waits for them. A story the wave's survey has descoped is not
pending: the gate measures the wave without it. A story closure that cannot be read stops the gate before any
measurement: the answer is the dispatcher's internal error that names the path, exit 2.

"With `--settle` it first moves stories that wait on a person to a later wave, together with their dependents,
when no delivered story depends on them, creating a trailing wave if this is the last one; it reports any
story that still blocks the gate in `pending`." Only the wave that is open is measured; a wave emptied by
`--settle` is measured with the integration head as its base. When the measured gate fails, its output
already carries the fix units, so no separate `new-fix` clerk is needed in that case; the command writes
one fix story per fix group, at a location that exists, admitted under the run. The story's `source` is
the first finding's key, carried verbatim: `treejob.carried` holds a key only when `source: "<key>"` is
one line the flat-line limit allows that the frontmatter reader reads back as exactly the key; a key
that is not carried takes a digest form in the finding, and a group whose key cannot be carried is
answered as a line, never as a rewritten source.

A round is one head measured by one run: the result is cached per wave and head — a passing record whose
check table is today's is served without measuring again — and each measurement writes one gate round,
`gate-r<k>`, into the wave's closure, with the round counting per run. A failed round stores its findings
cut — key, severity, category, scope, owner, the location path, 80 characters of title and, that the
verdict's judge rates a stored finding as the gate raised it, the spec_ref and the repro kept to 512
characters, and grounded where the finding carries one. Past rounds shrink oldest-first so
the closure stays under its cap; about 36 rounds fit, and a round the store refuses even trimmed is
answered as a failed gate (`the wave round was refused: <code>`), never a crash. The rotation seed is drawn from the
wave and the head, so one seed and one sample belong to both; must-pass scenarios are never rotated out,
the rest are sampled at `holdout.rotation`, and the sample is delivered in batches of `holdout.batch` —
empty only when an earlier round at another head scored the sample and no source-class file changed since.
`.worktrees/_integration` is the tool's while it is absent or a registered worktree of this repository on
a detached head; anything else is named, with the remedy for a person: a directory git does not register
is moved out of `.worktrees/`, a registered worktree is removed with `git worktree remove --force`.

The wave's fix rounds come through [[command:story-new-fix]]; "a finding counts as fixed when its fix story
was delivered". In a multi-repository project "the gate, its rounds and its integration worktree are per
repository" ([[topic:multi-repo]]). "A wave-level demo is no longer part of the gate. It can be switched on
in project configuration."

A limit of 1.0, not a promise: the wave gate runs the suite on the wave's head and does not ask whether a
test a story's base held still runs — no gate asks it of the wave's head or of a story's head after its
tests step (the red gate asks it of the tests step alone, [[command:gate-red]]). What a person does at
the review is read the diff of the tests files against the story's base and compare the count of tests
in the two reports.

A second limit of 1.0, not a promise: a test report in which every case is skipped is read as passed,
here, at the green gate of a chore and in the release gate's `suite` row: a skipped case is neither
failed nor a harness error, so, where the test command exits 0 and nothing else fails it, the suite check passes with the cases counted under `tests` and nothing
says that none ran. A story's own frozen tests are refused at its green gate where they did not pass
([[command:gate-green]]).

## Mutation, clone fidelity and the UI check

Mutation is due when `commands.mutation` is set and the wave's range changed a file of a module of the
module map. The command must name `{report}`: the gate puts there the path at which the command writes a
report in the mutation-testing-elements JSON form. The reader refuses a report in another interchange form
(cargo-mutants, mutmut, PIT), a file key with a backslash, and an absolute key under another tree, with a
line that says so, the file kept for the person; each form joins the grammar or keeps the refusal by the
finding that asks for it. The command runs at the root of a worktree of its own at the
measured commit, because mutation tools rewrite source. A module's kill rate is its detected mutants
(`Killed`, `Timeout`) over its valid ones (those and `Survived`, `NoCoverage`), over every file of the
module in the report. Each module the range touched must reach `mutation.kill_rate` for its criticality;
one with no valid mutant, or with a mutant not run, fails. An untouched module is not judged, and the
baseline is not read. A changed source file in no module fails the check.

Clone fidelity is due when `commands.fidelity` is set, or the wave holds a `facade` story or a harness
story of method `clone-fidelity`. The tool cannot tell which files are a clone's, so once the command is
set it runs at every wave gate. It passes on exit 0. The UI check is due when a story of the wave has
`ui`. It runs `commands.ui_check` and passes on exit 0; the gate does not start the product for it. A
due check that cannot measure fails with a finding. A `[[component]]` that sets one of the three
commands fails that check until component commands are built.

## Who may call it

`clerk` ("integration-r<k>: clerk running `vsdd gate wave`").

## Writes

"Evidence; the integration worktree (per repository in a hub); closure rounds for `wave`"
([[record:evidence]], [[record:closure]]). The wave gate data feeds the convergence loop's `wave` perimeter
([[schema:wave-gate-data]]).

## Output and failure cases

"Gate result; wave gate data for `wave`" ([[schema:gate-result]]). Measured gates fail only on what the
baseline does not list ([[record:baseline]]). Under a baseline a failed lint row says the count of the
findings the baseline does not list and, where the run is not excused, the baseline's own reason or the
command's exit line (where the lint did not run, `commands.lint did not run`): two sentences, the count
first. Under a baseline the suite and lint rows keep the command's own
exit line where nothing in the command's report accounts for a non-zero exit (the suite's report names no
failed case, the lint part is in mode ids and its report names no finding, or the part's run ended by a
signal — a negative status, which a runner answers where it exec'd its program, or the shell's own 128 plus
the signal's number, 129 up to 128 + the system's highest signal number read at the judging, where the
lane's shell did not: a program that truly exits with such a status reads as a signal, a kill behind `make`
or a wrapper that answers its own status stays unseen, and what the shell of another system hands was not
measured (macOS's /bin/sh is bash and may exec a lone simple command) — the suite's part in a mode other
than exit, the lint part in mode ids), as without the baseline; a
lint part in mode exit that ran is judged by the
judge alone; a lint that did not run fails the lint row with its own line, `lint did not run`; a part that
failed at the baseline and has no report excuses the suite's exit only while the command exits with the
status the record holds — a record that holds a death by signal in either shape (a negative value, or
the shell's 129 up to 128 + the highest signal's number) excusing nothing
([[record:baseline]]) — and a lint part in mode ids whose report cannot be read does not pass. Where the
registry serves nothing of the baseline the cycle
names (`no_record` in [[record:baseline]]), the rows are judged strict without it, each row's
`metrics.checks.<row>.baseline` reading `not applied` and `metrics.checks.<row>.baseline_error` the
registry's sentence — the answer's own `metrics.baseline` reading `not applied` on that measure and an
empty value on an answer served from the record (`metrics.cached`), and no `metrics.baseline_error` at
the answer's top level — and no failure line of the baseline's own is added; a record that is served and
cannot be applied refuses the part before any measurement with `history_unmeasured: <reason>`
wherever the gate's hand-commit listing is on — the target branch's configured remote is one the
repository lists and fetches the branch of its own name, or the branch names none and the
repository has one remote — when the record's file does not parse, for the listing reads every
record first (at a hub every member's part whose listing is on is refused by one member's file),
and when its summary cannot be applied while the listing starts at the baseline, no wave before this
one being closed; elsewhere it fails the suite row with `the baseline could not be applied: <reason>`,
and the lint row is judged by its exit, its metrics naming the error, where the summary cannot be
applied, or fails as a crash of its check, `check lint crashed: StoreCorrupt: <reason>`, where
the file does not parse. "When everything left in the wave waits on decisions the run
returns `needs_human` and the route names them"; a wave whose own gate waits on a decision is not closed,
and no later wave starts.

## Feature flags (decision D31; built when the build widens)

The job gains one check, `flags`: the rows of [[table:flag-story-checks]] whose `form` names this job.

## Team use (decision D33; built when the build widens)

Not on the thin slice path. Where T-NOTICE's `runs` cell has it act ([[table:team-delivery-checks]]),
with team use on or off, the gate lists the hand commits in the wave's range as `metrics.hand_commits`,
each with its patch, and fails with
`history_rewritten` or `history_unmeasured` when it cannot measure that range. With team use on it puts
a story another clone holds in `pending` ([[table:team-delivery-checks]], T-NOTICE; [[table:team-delivery-more-checks]], T-WAVE).
