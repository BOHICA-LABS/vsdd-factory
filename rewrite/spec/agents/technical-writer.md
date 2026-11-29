---
kind: agent
id: technical-writer
package: A5
sources: [agents-skills.md#2.4, agents-skills.md#2.5, agents-skills.md#2.6, agents-skills.md#2.8, BLUEPRINT.md#4.3]
---

# technical-writer

Builder. Writes documentation that describes current behaviour: user docs, the project's CLAUDE.md section,
release notes.

## Tier and effort

builder — `model: sonnet`, `effort: xhigh` ([[topic:model-tiers]], [[table:roster]]).

## Tools

READ, EDIT, SHELL, SPAWN, RESULT.

The named sets are defined in [[topic:tool-sets]].

## Is given / writes / returns

Is given: method name; scope; source paths; for `docs-drift`, the sweep name, the tree root and the
documentation paths to compare with the code.

Writes: documentation files.

Returns in `data`: in a docs story and its other building methods, `test_defects`, `[]`; in a fix
pass, `resolutions` (fix-data). In `docs-drift`:
`sweep`, `findings` and `fixable` ([[schema:sweep-data]]), and no gate. `files` and `unverified`
(behaviour it could not confirm from the code) go in `summary`; the green gate result in `gates` in a
`docs` story.

Result schema: the common fields of [[schema:step-result]].

## Walls

Read walls, write scope and dispatch: the `technical-writer` row of [[table:walls]] (`holdout` is denied:
builders must not build to the hidden scenarios).

## Methods

`docs` (the `implement` step of a docs story), `docs-drift` (the maintenance sweep of `maintain`: it is
given the sweep name and the tree root and writes nothing; a finding's `severity` is `medium` where a reader
who follows the statement gets a wrong result, else `low`, and its `key` is `<category>:<path>:<symbol or
clause>` with the category `docs`), `claude-md` (the `implement` step of a docs story about the project's
`CLAUDE.md`), `release-notes` (the `implement` step of a docs story that asks for the notes of a release). It
also carries `fix-findings`, the fix pass of a docs story.

Every method file and its owner: [[table:methods]]. The method of every workflow step: [[table:step-methods]].

## Feature flags (decision D31; built when the build widens)

Not on the thin slice path. It keeps the flag runbook: the kill switch and the rollback steps. Its duty and
what holds it to the duty: its row of [[table:flag-duties]].
