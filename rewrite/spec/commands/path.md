---
kind: command
id: path
package: S1
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.6]
---

# `vsdd path`

Prints the path of an identified artifact.

## Syntax

`vsdd path <id>`

## What it does

Derived view ([[topic:stored-and-derived]]): resolves one identifier to its file path under the state
layout, where every artifact path is derived from the identifier and the kind's directory rule
([[table:identifiers]]).

Wall behaviour: `vsdd path` prints the path of any identified artifact, a holdout scenario's
included — the command has no `[reveals]` entry ([[table:walls]]), so the caller's row cannot deny
it, which shows only that the artifact exists (the limit [[rule:read-walls]] records). `path` is
not the way to read the file: the caller's own read walls still govern every read of it.

## Who may call it

"Any caller, subject to its wall" (read-only group).

## Output and failure cases

The path; writes nothing. An unknown identifier is the negative answer (exit 1): `ok` false, `exists`
false, `kind` and `path` empty, and `detail` — the one key added 2026-12-03 (ORCH-131) — carrying the
sentence the plain form prints: that the name is no identifier of an artifact kind or of an item, which
kinds have identifiers (every kind whose registry row holds an `id` cell, except the flag, whose record
is found by its path), and that a file of a kind with no identifier is placed by its method under the
directory the task gives, `vsdd path` not asked for it — and that their forms are in `vsdd path --help`.

The forms of the identifiers, read from the registry: `SS-01` (subsystem), `BC-1.01.001` (contract),
`S-9.01` (story), `ADR-001` (adr), `VP-001` (verification-property), `SCR-001` (screen), `FLOW-001`
(flow), `E-7` (epic), `HS-001` (holdout-scenario), `SP-001` (spike-ledger-entry), `ID-001` (idea),
`CR-001` (change-request); and the items a level-2 heading defines: `CAP-001`, `ENT-001`, `DI-001`,
`EVT-001`, `DEC-001`, `ASM-001`, `R-001`, `FM-001` in a domain-spec file, `NFR-001` and `E-<AREA>-001`
in a supplement. A kind whose row has no `id` cell — an analysis, the architecture overview, an
assessment, an asset, the brief, a deferred item, the demo evidence, the dependencies, a design system,
a domain section, a holdout evaluation, the module map, the prd, the project conventions, a research
report, a review report (its owning command mints the id), the review rules, a supplement, the
toolchain, the ux overview —
answers no identifier: its file is placed by its method. `vsdd path --help` ends in an epilog built
from the registry (nothing typed): each kind with an `id` cell and a mint, its mint rendered at its
least value, and each [[item]] with its first form — the forms this page spells (finding
fix-method-paths-C1-3).
