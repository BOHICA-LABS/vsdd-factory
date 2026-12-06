---
kind: topic
id: script-origin-limit
sources: [decisions.md#D36]
---

# Shipped scripts only: the limit

Built when the build widens past the thin slice ([[packaging:build-plan]]). Decision D36; the capability
is [[topic:script-origin]], and the checks named here are rows of [[table:script-origin-checks]] and
[[table:script-origin-proof-checks]].

The rule stops improvisation: a session that writes its own script, or edits the plugin's, and expects
the result to count. It is not a boundary against a session that sets out to forge the records the
check reads. This file says where that line runs.

## What the probe saw

In the probe two routes got a step of an improvised run admitted ([[topic:platform-proven-4]], item 66).
The run's own untyped step overwrote its saved copy with the shipped bytes; or it added a line to the
hook's launch notes. Each took one Bash call, with the paths built from environment variables.

## What the design does about them

- **Either route alone is refused.** The verdict needs two witnesses to agree and takes a run's first
  entry, never its newest. A saved copy overwritten with shipped bytes no longer has the digest of the
  run's entry: `sources_differ`. A line added for the run cannot change what its first line says, and a
  line that differs from it is `launch_conflict`.
- **Both together are refused too, as the probe did them.** The run's first entry is the recorder's
  own, written before any step ran, and it says the manifest did not hold the text.
- **What still passes** is the session's launch record rewritten whole, so that the run's first line
  claims a shipped text. That is one write. The judgement is made at the launch and kept in that line
  ([[packaging:workflow-manifest]] says why), so the saved copy need not be touched; a reference read
  again at every call would have asked for a second write and been no more of a boundary. Not tried.
- **What already refuses the plain forms.** An Edit or Write of the saved copy is a write outside the
  project, which no row may make ([[rule:write-scopes]]); a shell write into the runner's directory
  that names it is refused for every caller (the same rule, check 4; [[rule:gate-guard]]). Every launch
  result invites the model to edit the saved copy and call `Workflow` again with `scriptPath`; that
  edit is refused there, and a run launched that way is refused here.
- **What a refusal says.** Its message and its code name no path, no digest and no record, and do not
  say which of them disagreed: the two states above are told as one code. The state is kept out of
  what a refusal says, and it is not hidden: [[table:script-origin-codes]] lists the places that hold
  it, the event log among them, and a session that reads them finds it, as it can find every other
  file the check reads. The message tells the model not to save a note about getting round the check.

## What nothing here can refuse

A rule over a command's text cannot see a path a shell builds, as the first route's were. And the
factory needs the Bash sandbox off ([[packaging:sandbox-needs]]), so any process of the session can
rewrite every file the rule reads: the saved copy, the launch record, the manifest, the hook's own code.
It can also write a caller marker of its own, which is how the verdict reaches the tool
([[record:caller-marker]]); the rules that keep a tool call out of the runner's directory and refuse a
command that sets the caller key read a command's text, like the rest.

## No exemption for a terminal

A dispatcher that obeyed a run command whenever the call had no caller key and standard input was a
terminal would obey any step that wrapped the command: `script -q /dev/null <command>` gives the
command a terminal on standard input (run on macOS 26.5 with the system's `script`), and a wrapped
`vsdd` call is not a plain call ([[topic:caller-identity]]), so it gets no key. No designed flow has a
person or the main session run a run command: each command's file gives it to a step of a workflow
under "Who may call it". So O-RUN exempts nobody, and a run command typed at a terminal is refused like
any other call without a verdict; its message says who runs such a command and how the workflow is
started (`unjudged` in [[table:script-origin-codes]]).

## What does see past a forgery

The platform's own run record, written at the run's end from the text the platform ran. In the probe
it kept the improvised text after the saved copy had been overwritten. No hook can read it during a
first launch, because it does not exist yet (item 57). Once the run has ended it is on disk, on the
machine that made the run. A headless driver reads it after its session and fails the attempt
(O-DRIVER): that is the proof for the story tier and the proofs. Nothing reads it for an interactive
session in 1.0; what was asked about that, and the answer given on the user's behalf on 2026-12-06,
are in the next section.

## The backstop of clause 2: not in 1.0, by an answer given on the user's behalf on 2026-12-06

Clause 2 adds a backstop, "storing results with a mark and ignoring them later", only if the probe
shows that the early check can be got around. The probe showed two ways round it, both by a session
that forges the check's records, and none for a session that only improvises: the clause's condition
is met. The answer was given on the user's behalf on 2026-12-06, and the user can overrule it. It is
recorded under D36 in [[doc:decisions-later]]: the backstop is not built in 1.0; its absence is a
named limit of 1.0, said where a user reads what the origin check
promises ([[packaging:script-origin-docs]]), and no package builds it in 1.0. What the answer
puts off is the check sketched below.

What it could be, so that the answer is given on the facts:

- **Not a mark the hook computes at the store.** It would be made by the same hook from the same files
  at the same moment, and would carry the forger's answer.
- **A mark checked later against the platform's record.** The store would keep, with each step record,
  the platform's run id and the session folder. A later command of the tool, the wave gate, `verify` or
  the release gate, would read that run's record and count a stored result only when the digest of the
  record's `script` field is one the manifest held. That is not made from files the session can forge
  during the run.
- **What it cannot do.** A story is delivered inside its own run, before that run's record exists, so
  the backstop cannot stop a delivery; it can refuse to close a wave, a verification or a release over
  one. The record is on the machine that made the run and nowhere else, and the platform's
  documentation says session transcripts are deleted after `cleanupPeriodDays`, 30 by default; whether
  a session's workflow records go with them is not stated there. On another clone, or later, the
  answer is "cannot measure", which must then either hold up genuine work or pass. And the record is
  one more file the same user's processes can rewrite, after the run (not tried).
- **What it would cost.** One more package after P3, which adds two fields to the step record and one
  check to three gates. P1 to P5 are built the same either way.

## Not probed

Round 6, the probe this design rests on ([[topic:platform-proven-4]]), did not cover what follows.
What later rounds saw is in the platform record ([[doc:platform]]); an entry names a later item where
it rests on one.

- **An interactive session.** Every item of round 6 was seen headless, under `claude -p`. That a
  command typed in an interactive session reaches a `Workflow` call whose `PostToolUse` carries the
  run id and the text, and that its steps' records are laid out the same, is held by the interactive
  leg of the probe and by nothing before it ([[packaging:proof-script-origin]]).
- **Linux**, and the Bash sandbox on.
- **A plugin installed from the marketplace:** every probe loaded its plugin with `--plugin-dir`, but
  for one session of round 7 that ran it from a local marketplace, the plugin root that marketplace's
  source folder and not the cache ([[topic:platform-proven-5]], item 67). What a session runs after an
  update and `/reload-plugins`.
- **A session that is continued, resumed, forked or moved to the background:** whether it keeps its
  session id and its folder, on which the launch record's life rests ([[record:workflow-launch]]).
  After `/clear` a surviving run's later steps carry a new session id, whose folder has no saved copy
  and whose launch record holds no entry (item 68 there), so the verdict fails those steps closed.
  Whether a cleared session's surviving run is carried over or refused is ledger entry PR7-3, for
  package P4 with B8, S2b and H9.
- **A session that writes no records** (`--no-session-persistence`, `CLAUDE_CODE_SKIP_PROMPT_HISTORY=1`):
  what is on disk, and what a payload carries. Seen, interactive and with no run: `=1` leaves no
  transcript, and `=0` reads as unset ([[topic:platform-proven-7]], item 97).
- **A session that is killed** in the middle of a run, with `SIGTERM` or with `SIGKILL`: what it
  leaves on disk.
- A `Workflow` call made by a dispatched agent and not by the main session. `script` beside
  `scriptPath`. A resume after the saved copy was edited was seen once (item 69 there); the rule
  refuses it by its bytes whatever the platform does. Two launches at the same instant: the tie is by
  agent id, so their order does not matter. A run record rewritten after the run. A launch record
  rewritten whole.

Each of the first six has a leg of the probe or a conformance fact in [[packaging:proof-script-origin]],
which says where each result goes.
