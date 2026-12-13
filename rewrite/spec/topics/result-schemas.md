---
kind: topic
id: result-schemas
package: C1
sources: [BLUEPRINT.md#4.10, pipeline.md#2.10, pipeline.md#2.10.1, pipeline.md#2.10.2, pipeline.md#2.10.4, pipeline.md#2.10.5, pipeline.md#2.10.6, pipeline.md#2.10.7, pipeline.md#2.10.8]
---

# Result schemas

The schemas live as files in `<plugin>/schemas/` and are the single source for the scripts, the tool and
the hook runner. The build generates the schema literals in the prelude from them, and the tool and hook
runner load them. Each one is a file here, starting at [[schema:step-result]].

Every shape is such a file, and package C1 delivers all of them: the step result; the data a step returns
([[schema:review-data]], [[schema:fix-data]], [[schema:ruling-data]], [[schema:holdout-data]],
[[schema:intake-data]], [[schema:architecture-data]], [[schema:implement-data]] and the others registered as schemas); the output of each
tool command a script relays ([[schema:survey]], [[schema:checkpoint-result]], [[schema:delivery-data]],
[[schema:gate-result]], [[schema:wave-gate-data]], [[schema:release-result]] and
[[schema:repos-split-result]]); and the records ([[topic:machine-records]]). No shape is
defined only as a field table, and no `S_*` literal in `workflow-lib/prelude.js` is written by hand: the
build generates every one from its file, and `tools/build.py --check` fails on one that is not.

The scripts hold them as object literals composed without `$ref`, because the platform only promises a root
object with `properties`: the build inlines each file's `$ref` to its sibling when it generates the literal,
so the files compose freely and the literals never carry one.

Rules that apply across them:

- `data` in a step result is required (it may be empty). The script never reads a field the schema does not
  require: every field a script reads is required by that step's data schema. A fact an agent's row or method
  names that the step's data schema does not declare is not a `data` field: the agent says it in `summary`,
  except a field a script reads, which stays in `data` and is named in the method's Result until a schema
  types it (decision D40, item 23).
- A tool command a script relays prints every field of its output schema on every exit, with an empty value
  (`""`, `0`, `false`, `[]`, `{}`) where it has nothing to say, an error included. Every field of those
  schemas is therefore required, and a clerk relaying an error invents nothing. Each of those schemas
  declares `ok` and `error`: the dispatcher prints both on every refusal. `relay()` holds the answer it
  gets against the required keys of the schema it was given, at every depth the schema names, and asks the
  clerk once more where one is lost, as it does for no answer (ORCH-205). When the clerk returns
  nothing twice, or no whole answer twice, `relay()` returns that same empty object for the schema it was
  given, with `ok: false` and `error` set — the lost key named (`The clerk's relay lost config.frame`)
  — which every script already ends on as a lost answer ([[topic:prelude-steps]]).
- The checkpoint's output is the workflow result's `status`, `progress`, `decisions` and `next`, typed as
  [[schema:workflow-result]] types them, plus `ok` and `error`: the script returns it as the workflow's
  result, and the drive loop tests `progress` as a boolean.
- A result whose end is partial or blocked ends its `summary` with one sentence that names the next
  step its `next` already holds and says to read no record of the run. The sentence is carried by a run
  that was opened and ended through its close; a result that is blocked before a run exists carries the
  survey's own words and no sentence (ORCH-1588). A `next` of kind `workflow` whose args are empty names
  its command (`run /vsdd-factory:<command>`, with `again` the run's own command alone); a `next` that
  carries args names the driver (`run /vsdd-factory:drive`), which hands `next.args` to the workflow
  whole — no argument is written into the line; a `next` of kind `human` names the person's decision
  with its reason, cut so the sentence stays within 300 characters. Where the summary already ends with
  the script's own run-again sentence for that command, that sentence stays word for word and the remark
  ` Read no record of the run.` follows it as a sentence of its own. A summary cut to make room for the
  sentence is cut at a word's end and carries the mark ` [...]` (`withStoppedWords` in [[topic:prelude]];
  a done, failed or needs-human end carries no sentence, ORCH-765).
- Severity has one definition and one text: the table in `workflow-lib/severity.md`, stamped into every
  agent file whose hand-written text carries the `## Severity` heading, with the levels `critical`,
  `high`, `medium`, `low` ([[table:severity]]).
- Findings are grounded when stored: the tool adds `grounded` when it stores the finding
  ([[schema:finding]], [[topic:verdicts]]).
- A walled finding is carried as its walled key and severity only, except inside the holdout class
  ([[topic:walled-findings]]).
- A schema that becomes a prelude literal gives each property one `type` name, or a `oneOf` of `null` and
  one other type, as `survey.config.tier_override` is; `config` requires its seven members (ORCH-205). The harness and
  both empty builders read a `oneOf` of `null` and one other type, whose empty value is `null`; a literal
  holds no other union.
- The hook runner re-validates nothing the platform has already validated: the `step-results` rule reads only
  the fields it uses, whose names come from `<plugin>/schemas/step-result.schema.json` and
  `finding.schema.json`.
