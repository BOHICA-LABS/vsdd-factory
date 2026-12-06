---
kind: command
id: idea-register
package: S6
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.9]
---

# `vsdd idea register`

Writes ideas into the idea registry.

## Syntax

`vsdd idea register --idea-uri <enc> [--idea-uri <enc> ...]`, `needs="mounted"`. Each value decodes
to one JSON object with exactly `title`, `summary` and `score`, no key twice (a key given twice is
exit 2, not a silent overwrite): the candidates travel in arguments, because a script writes no file
and a clerk has no stdin. Every candidate is validated before `flush.lock` is taken, the rendered
frontmatter lines included. A candidate's `title` is 1 to 150 characters once trimmed, no control
characters, no U+2028 or U+2029, and holds a letter or digit — it is stored trimmed; `summary` is a
string and becomes the idea's body; `score` is a finite number not below 0 whose rendered decimal
stays inside the frontmatter line cap.

## What it does

The `register` stage of the `discover` scan mode: "clerk running `vsdd idea register`: Duplicates and ideas
in cool-down removed; the rest registered." It runs after the three scoring steps, whose geometric mean the
script computes; the idea statuses themselves are set later, when a person settles the `ideas` decision
("`select` with `pursue=`, `research=`, `defer=`, `reject=` lists of idea ids; each idea's own status is set
from its list") — the write is the state function `registers.apply_selection`, called with the settled
values and date ([[table:decision-kinds]], [[artifact:idea]]).

## Who may call it

`clerk` (the command table's idea/report/discover/repos row).

## Writes

The idea registry — the registered ideas, minus duplicates and ideas in cool-down ([[artifact:idea]]).

## Output and failure cases

One JSON object with `ok`, `code`, `ideas`, `registered`, `duplicates`, `cooldown`, `problems` and
`error`. `ideas` holds one row a candidate, in candidate order: `{title, id, status, outcome, path}`,
the outcome one of `registered`, `duplicate`, `cooldown`; the three counts are ints. Two titles are
one idea when their keys are equal: NFKC, casefolded, every run that is not a letter or digit made
one space, trimmed. A match whose status is `rejected` or `deferred` is in cool-down; any other match
is a duplicate; the cool-down is permanent, so rejected and deferred ideas are never proposed again
(decision on the cool-down period: none). The next id is the highest number among `ID-<digits>.md`
plus one, as `ID-<NNN>`; a gap is never filled. A code other than `""` means `ok` false and exit 1:
`artifact_invalid` (nothing written, `ideas` `[]`), `not_owned`, `busy`. Exit 2, nothing written: a
candidate outside the grammar, no candidate, a corrupt registry (an idea file unreadable,
unparsable, with an id that is not its stem or an unknown status, named in the error).

## Team use (decision D33; built when the build widens)

Idea ids are taken inside a sync ([[table:work-claim-checks]], T-MINT). The candidates are checked and
planned under the `flush.lock` as with team use off, then minted one idea after another in candidate
order: one file a mint, each a sync and a push. A candidate another clone registered meanwhile is
found by its title's key, and its row is `duplicate` or `cooldown`. A mint that fails ends the call:
exit 1, code `not_minted`, `ideas` holding the rows so far and the mint's answer — a refusal of the
render carries the render's own text, and no remedy, for the person the text names; the command
again finds those as duplicates and registers the rest.
