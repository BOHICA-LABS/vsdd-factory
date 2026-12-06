---
kind: topic
id: script-origin
sources: [decisions.md#D36]
---

# Shipped scripts only

Built when the build widens past the thin slice ([[packaging:build-plan]]), after the first story run.
Nothing on the slice path reads this file or changes because of it.

Decision D36 ([[doc:decisions-later]]): a story is delivered only by a run of a workflow script that
ships with the plugin. The gates, the verdict and delivery are measured by the tool whatever script
runs. What a script controls, and the tool cannot check afterwards, is what each reviewer is told. So
the tool accepts nothing for a run from a step that is not of a shipped script's run: it opens no run,
obeys no run command and stores no step result. A person's own workflows keep working; they cannot
stand in for a factory run.

It adds one hook rule, one untracked record, one generated file and one wired event. It adds no
command, configuration key, decision kind, human stop, gate name, agent, skill or workflow: a refusal
is an unmet precondition of the survey or a refused call, and both exist already.

This file links and defines nothing. Each fact has one home:

| Part | Defined in | Built by |
|---|---|---|
| The reference: the plugin's own scripts, by digest | [[packaging:workflow-manifest]] | [[package:P1]] |
| What each `Workflow` call launched | [[record:workflow-launch]], [[schema:workflow-launch]] | [[package:P4]] |
| The rule: record, judge, hand the verdict on; its cost; the two switches | [[rule:script-origin]] | [[package:P4]] |
| The checks that decide, and the terms "run command" and "acceptance call" | [[table:script-origin-checks]] | [[package:P1]], [[package:P4]], [[package:P2]] |
| The states of the verdict, the code each is told as and what a person is told | [[table:script-origin-codes]] | [[package:P4]], [[package:P2]] |
| The checks that test, report and prove | [[table:script-origin-proof-checks]] | [[package:P1]], [[package:P5]], [[package:P3]] |
| Every way a step comes to run, and what each meets | [[topic:script-origin-routes]] | |
| The limit, the backstop not in 1.0, what was not probed | [[topic:script-origin-limit]] | |
| The tests, the probe on the real platform, the platform facts | [[packaging:proof-script-origin]] | [[package:P3]] |
| What the user documents say | [[packaging:script-origin-docs]] | [[package:D2]] |

## How one step is judged

1. **At the launch.** When the main session's `Workflow` call returns, the rule notes the run id, the
   digest of the text that launched and whether the manifest holds that digest (O-LAUNCH). That is the
   judgement "shipped", made once.
2. **At an acceptance call.** When a step calls `vsdd survey` or a run command, or returns a result
   with a step identity, the rule finds the step's run in the platform's own session folder and compares
   two witnesses of that run's text, its note and the platform's saved copy. Only "the run's first note
   says shipped, and both carry one digest" is `shipped` (O-VERDICT).
3. **The verdict travels.** To the `vsdd` process in the caller marker, because a command never sees a
   hook payload ([[topic:caller-identity]]); to the step store with the result.
4. **Three places act on it.** The survey opens no run (O-OPEN), a run command does nothing (O-RUN),
   the step store stores nothing (O-STORE). Each refuses every verdict but `shipped`, and a call that
   carries none.

## What was decided, and where it is

**(a) Where the checks sit.** At the launch a recorder, which refuses nothing; at the three acceptance
points a refusal; nowhere else. The survey alone is not enough, because it is asked once: a run resumed
in the same session replays its finished steps ([[topic:workflow-shape]]), and an improvised script
can be handed the id of a live run. Neither calls the survey again, so the same verdict is asked for
wherever a run is named. Every way a step can come to run is the table of
[[topic:script-origin-routes]].

**(b) The reference** is a manifest of digests shipped in the plugin, written by the build, and a run
is held to it at its launch and not again. Why a manifest, why at the launch, and what follows for a
developer, a merge and an update are in [[packaging:workflow-manifest]].

**(c) Refuse early.** The hook decides and the survey refuses: the row `shipped_script` is unmet, the
message names the workflow's own command, and nothing is recorded, fetched or pushed (O-OPEN). Every
shipped script returns `blocked` at an unmet precondition, and a universal test holds each to it
(O-SCRIPT). The rule stops improvisation and is not a boundary against a session that forges the
records it reads. The backstop clause 2 allows for is not in 1.0, by an answer of 2026-12-06 given on
the user's behalf, which the user can overrule; the limit and the answer are
[[topic:script-origin-limit]].

**(d) What is written.** One line for each launch in an untracked file of the session, under the hook
runner's own directory; a field `origin` in the caller marker of an acceptance call; one event for each
refusal. No tracked record, and nothing in a run, step or closure record. A refused run shows in
`vsdd status`, `vsdd doctor` and the session briefing from the event log (O-REPORT), and `vsdd doctor`
compares the installed scripts with the manifest (O-INSTALL).

**(e) Locked.** No key of `factory.toml` and no option of a command changes the answer, and tests hold
both (O-LOCK). The rule is a locked recorder: its own crash blocks nothing, and a call without a
verdict is refused wherever one is read ([[rule:script-origin]], which also says what the two
person-only switches do).

**(f) A person's own workflows** are recorded at the launch like any other, and are refused nothing
there. They meet nothing more unless they ask the tool to accept something for a run
([[topic:script-origin-routes]], "A person's own workflows").

**(g) Cost.** Stated once, in [[rule:script-origin]], "Cost": what a launch pays, what a call pays that
is not an acceptance call and one that is, and the test that holds the figures.

**(h) Proof.** Unit cases on the probe's evidence, two harness tests, one probe on the real platform
with an interactive leg, and conformance probes that hold the platform facts to each new Claude Code
on macOS and Linux ([[packaging:proof-script-origin]]).

**(i) The user documents** say what the rule is for, what a person sees when it refuses, and its limit
in plain words ([[packaging:script-origin-docs]]).

## Where each clause of D36 ends

| Clause | Ends as |
|---|---|
| 1. Only a run of a shipped script delivers; nothing is accepted from another | O-OPEN, O-RUN, O-STORE on O-VERDICT's object. Delivery needs a run and stored passes ([[command:story-deliver]], [[topic:verdicts]]), so no run and no stored result means no delivery |
| 1. A person's own workflows keep working | O-LAUNCH records every launch and refuses none; a verdict is asked for only at an acceptance call; a result with no step identity passes untouched; two legs of [[packaging:proof-script-origin]] run ad-hoc workflows to their end |
| 2. The survey refuses early, with the right command, and nothing is recorded | O-OPEN; the script's side, O-SCRIPT |
| 2. A backstop only if the early check can be got around | Not in 1.0, by an answer of 2026-12-06 given on the user's behalf: [[topic:script-origin-limit]], "The backstop". O-DRIVER checks a headless run afterwards |
| 3. Shipped means the installed plugin's scripts, byte for byte | O-MANIFEST and O-LAUNCH; O-INSTALL reports an install that differs. Project scripts: `rewrite/BACKLOG.md`, item 3 |
| 4. Locked: no key, no override | O-LOCK |
| 5. Built after the first story run, not on the slice | Packages [[package:P1]], [[package:P4]], [[package:P2]], [[package:P5]] and [[package:P3]], in that order ([[packaging:build-plan]]) |

## The platform facts it rests on

Items 56, 57, 59, 61, 62, 64 and 65 of [[topic:platform-proven-4]] ([[doc:platform]] is the index), and
item 38 of [[topic:platform-proven-2]] for the rewrite that carries the caller marker. They were seen on
one version, on macOS, headless, with the sandbox off. The probes of O-FACTS run them again on each new
version and on Linux; when one stops holding the rule refuses, and no run opens until the plugin
follows ([[packaging:proof-script-origin]]).
