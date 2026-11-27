---
kind: command
id: validate
package: S1
sources: [BLUEPRINT.md#4.9, state.md#2.16, packaging.md#2.10, hooks.md#2.13]
---

# `vsdd validate`

Checks artifacts against the registry: path, identifier, frontmatter, references, caps and the lock.

## Syntax

`vsdd validate [--changed] [PATH...]`. `--changed` and the paths are alternatives, used
together they are a usage error.

## What it does

"Checks artifacts against the registry: path, identifier, frontmatter, references, caps, the lock,
acceptance criteria against contracts. For workflows, CI and `vsdd status`." "It checks artifact
frontmatter and size caps against the state design's schemas. The same module backs the hook rule on
writes" ([[rule:artifacts]]), "and it can run in a project's own CI." It is the hook design's batch
check and `packaging.md`'s `vsdd validate`: one command. Beyond one file, it reports register limits
(deferred items, on-demand reports) and an item defined twice, which is an error. The register limit is
a warning with exit 0 — a 41st deferred item never turns a project's CI red — and it is counted over
the whole tree in every mode, so `--changed` and a PATH report a register as it stands. A twice-defined
item is reported when at least one of its defining files is among the files checked, against the whole
tree. A `toml` or `json` body must parse (`frontmatter_invalid`), a `raw` file is checked for its size
only, and for a kind with a template the frontmatter block is flat: a line over 200 characters, or
starting with a space or a dash, is `frontmatter_invalid`. Every reference is checked for existence — a
kind's file by its derived path, an item by its heading, the items read from the whole tree. The check
of the lock itself is `artifacts-rule`'s (the hook design's batch side), not this command's.

## Who may call it

Read-only: "Any caller, subject to its wall." It is the hook design's batch check, usable in a project's
own CI and called by [[command:status]] for files changed since the last flush.

## Output, exit behaviour and failure cases

One JSON object under `--json` ([[topic:command-conventions]]). A register over its limit is a warning
with exit 0, in every mode, so it can never turn a project's CI red. A structural defect is the negative
answer (exit 1); a usage or environment error exits 2.
