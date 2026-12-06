---
kind: packaging
id: script-origin-docs
package: D2
sources: [decisions.md#D36]
---

# What the user documents say about shipped scripts only

Built when the build widens past the thin slice ([[packaging:build-plan]]). Decision D36; the capability
is [[topic:script-origin]]. Package D2 writes these passages, and its reviewer checks each against this
file ([[packaging:documentation]]). Nothing here is stated for the first time: each point names the
file that defines it.

## `docs/running-the-pipeline.md`

- A factory workflow is started by its command. A workflow script of your own runs as before and can
  use the factory's agents and its read commands, but it cannot open a factory run, pass a gate for
  one or deliver a story ([[topic:script-origin-routes]], "A person's own workflows").
- Asking in words can make Claude write a workflow of its own. Claude Code's ultracode setting
  (`/effort ultracode`) makes it plan a workflow for every substantive task, and the word `ultracode`
  or a request to "use a workflow" does it for one prompt (the platform's workflow documentation, read
  2026-11-25). In a factory project a request such as "deliver story S-1.01" then becomes an
  improvised run, which the factory refuses at its first step. Type the command.
- To change how the factory works, change the plugin's script where the plugin is built: in the
  plugin's source repository, followed by its build, then loaded with `--plugin-dir` or published. An
  installed copy edited in place is refused, and `vsdd doctor` shows the script as `differs`
  ([[packaging:workflow-manifest]], "What follows from the choice").
- Stopping a factory run and resuming it is fine; so is starting the same command again in a new
  session, which continues from what is on disk ([[topic:resume]]).
- The schedule recipe, and any headless run of a factory workflow, keeps session records: it does not
  pass `--no-session-persistence` and does not set `CLAUDE_CODE_SKIP_PROMPT_HISTORY`.

## `docs/troubleshooting.md`

- How to read a refusal: the code in `[origin/<code>]`, and where refusals are listed without reading
  an agent's output (`vsdd status`, `vsdd doctor`, the session briefing).
- One entry for each code of [[table:script-origin-codes]], under the heading `origin/<code>`, with
  that code's `told` and `do` in plain words. An entry gives the cause and the remedy and nothing of
  how the check works: no state behind a code, no file or record the check reads, and not which of
  them disagreed, for the reason the table gives. The codes that are not the person's doing are marked
  as such: `not_shipped` after a plugin update (start a new session) or with an install that differs
  (reinstall, or build); `no_reference`; `platform_unrecognised`; and `records_disagree` or
  `launch_not_seen` met again by a run started by its command.
- `platform_unrecognised` at length, because nothing in the project is wrong when it happens. Either
  the session writes no records, and the entry names the flag and the variable; or Claude Code is
  newer than the version this plugin was tested through. `vsdd doctor` prints both versions. The
  remedy is to run the tested version until a plugin version follows; there is no setting that lets a
  run through ([[packaging:proof-script-origin]], "The version it was tested through").
- `not_shipped` when no plugin update happened: ultracode, or a request for a workflow, as above.

## `docs/configuration.md`

No setting relaxes this rule, and the two emergency switches stop the factory and do not open it
([[rule:script-origin]], "Why it is locked, and what the two switches do").

## The limit, in these words or plainer

"This check stops Claude from improvising its own version of a factory workflow, or editing the
plugin's, and having the result count. It is not a security boundary. The factory needs Claude Code's
Bash sandbox off, so a session that set out to forge the records this check reads could do it. The
factory's own test runs check a headless run again afterwards, against Claude Code's own record of
the script it ran; an interactive session is not." ([[topic:script-origin-limit]])

Whose run, in plain words: the factory's own test tiers — the story tier, the smoke tier, the probe
and the proofs, whose drivers read the platform's run record once a session has ended (O-DRIVER,
[[topic:script-origin-limit]]). Nothing checks a run of yours again, headless or interactive.

Wherever a document, a status line or a briefing says what a run was, it says "judged shipped", for
the same reason ([[table:script-origin-proof-checks]]).

## `docs/reference/rules.md`

Lists the rule by generation, with no hand-written text ([[packaging:reference-pages]]).
