---
kind: rule
id: artifacts
package: H4
sources: [hooks.md#2.10, hooks.md#2.11.3, hooks.md#2.4, BLUEPRINT.md#5.4]
---

# artifacts

Validates a write whose result is a state artifact before the write lands: the content after the call
must be a valid artifact of its kind.

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse`, tools `Edit`, `Write` (the platform has no `MultiEdit` tool) |
| Result | `Block` |
| Fails | closed — "the write would land; the agent can simply retry once the fault is fixed" |
| Relax | yes |
| Spike exemption | yes — a spike writes no pipeline artifacts |

## How it works

The rule looks up the target path in `artifacts.toml` and validates `ctx.new_content`, the text the
file would contain after the call, as `vsdd.hooks.edits.result` computes it; a call it cannot compute
is blocked `edit_unmeasured`. Because it runs on `PreToolUse`, an invalid artifact never reaches
the disk. The old validators ran after the write, could only complain, and needed a marker file and two
more hooks to cope when they timed out.

Every form of the call's path is judged: the place the call names and the place it lands, and a call
none of whose paths carries a `.factory` component — compared case-insensitively, since a folding
filesystem spells the directory in any case — is left alone entirely, no state module imported.

The rows of `artifacts.toml`, including the worked rows and the `[_unknown]` policy, are
[[table:artifacts]]; there is one copy, and this rule reads it. One list the rule reads is no table row: the
methods a story's `impl_method` / `tests_method` are judged against are those the story kind's stage agent
lists in its own file — the `## Method` section of the plugin's `agents/<agent>.md`, of them the names whose
method file the plugin ships — read once a process.

## Checks and reason codes

| Check | Reason code |
|---|---|
| Path matches no known kind | `unknown_artifact_path` |
| The file cannot be read or decoded when the tree is checked as a whole (`vsdd validate`, `flush`) — a write-time check always holds the text, so this code arises only there; at a write, only for a neighbour of an item file | `unreadable` |
| The file is locked (below) | `artifact_frozen` |
| The call cannot be computed from what the platform gives — another tool, a field missing or of another type, a target that is no file or cannot be read, an `old_string` that is empty, absent or ambiguous, a file that mixes CRLF and lone LF line ends, or a quote case the placement rule refuses (below). `Write` is always a way through | `edit_unmeasured` |
| A record the lock must read does not parse, a lock cell nothing answers for, or a form of the call's path the project cannot place | `lock_unreadable` |
| Frontmatter missing, outside the supported subset, or a required key absent or of the wrong type; on a story, an `impl_method` or `tests_method` that names no method of the story kind's stage agent, or a `tests_method` on a kind whose tests stage has no agent | `frontmatter_invalid` |
| Identifier does not match the pattern, the file name, or the directory `dir` derives from it; a stem no record of the kind can carry; or the identifier is already taken: an item heading another file of the directory defines it. In a kind that holds items, a level-2 heading that reads as an identifier and matches no item pattern is also an `id_mismatch` (below) | `id_mismatch` |
| The status value is not one the kind's frontmatter lists. The lists hold only values an agent may set (`draft`, `retired`, `dropped`, and so on); `approved`, `ready`, `done`, `proven` and `accepted` are computed from records and are in no list, so an agent that writes one is refused by the ordinary frontmatter check. There is no separate `code_only_value` check | `frontmatter_invalid` |
| A reference is not a well-formed identifier of the referenced kind; the message names the form (below). Whether the artifact exists is not checked at the write, because stages write in an order (contracts before subsystems) and in parallel; `vsdd gate spec`, `vsdd gate plan`, `vsdd validate` and approval check existence | `reference_malformed` at the write; `dangling_reference` at a gate |
| An acceptance criterion names a contract the grammar refuses | `criterion_contract` |
| A required heading is missing | `heading_missing` |
| Content exceeds the size cap; a write that does not make an over-cap file larger is allowed | `size_cap` |
| A forbidden pattern is present | `forbidden_pattern` |
| A table row has the wrong number of cells | `table_malformed` |

The heading case of `id_mismatch`: in a kind that holds items (the `in` of an [[item]] row), a
level-2 heading that reads as an identifier — the one word before its colon ends in a hyphen
followed by digits and dots (`cap-1`, `CAP-1.00.001`, `E-AUTH-1`, in any case) — and matches no
item pattern of the kind is an `id_mismatch`, severity error, whose message names the kind's forms
from the registry's mints, in the registry's order. A heading with no colon, with several words
before it, or a word that ends otherwise (`OAuth2`, `IPv6`) stays prose; the two sections that hold
no item (a domain-spec's `glossary.md`, the supplement's `interfaces.md`) are not read; a heading
inside a fenced block is no heading. An already-taken item heading's refusal names the next free
identifier when the allocator answers (a grouped item, such as an error code, gets none). The
import takes the case as it takes a missing heading: the
file is converted and listed `nonconforming`, never dropped.

The form the reference refusal names: for an item target, its mint rendered with n = 1 and the kind
whose files define it — `capability: 'runner' is not a well-formed capability identifier; a
capability is written like CAP-001 and is a heading of a domain-spec file`; for a kind, its mint
rendered with n = 1 (`a subsystem is written like SS-01`), with a group sampled from the row's
`group` cell where it has one (`a contract is written like BC-1.11.001`, `a story is written like
S-1.01`), and its `id` pattern when nothing renders. The write checks the form, not the existence:
stages write in an order (contracts before subsystems) and in parallel (stories by epic).

The placement rule refuses two quote cases (the quote row of the edit model, which the platform probe
measured only in part): a straight quote of `new_string` in an opening position — its start, after
whitespace, or after an opening bracket — where the replaced span holds that family in curly form; and
a curly `old_string` matched on a straight file. Over such a span, a straight quote in a closing
position — after a letter, a digit, or punctuation other than an opening bracket — takes the closing
form, and a `new_string` with no straight quote of the family is computed as written. What may widen
the rule is a probe of opening-versus-closing placement, recorded in platform-proven.

The `artifact_frozen` check, in full: either the file is in a specification class (`spec-product`,
`spec-arch`, `spec-ux`), new or existing, while the specification set is locked — the latest `spec`
decision is approved and no live run holds an amendment (`spec_locked(project)`;
[[topic:spec-lock]]). The lock is over the whole set and does not look at the file's status, so it also covers the files
that never had one. The `brief` class is outside it, and outside the `spec` decision's digest, because
a brief has its own decision. The two guidance files, `conventions.md` and `review-rules.md`, are
locked with the set while a cycle is open and writable by the architect between cycles
(`guidance_locked(project)`), so a retrospective's proposal can be adopted without an amendment run and
the rules cannot change in the middle of a build; they are outside the `spec` decision's digest, so
that edit leaves the approval current. Or the file is individually frozen whatever the amendment state:
a decision record an approved `spec` decision accepted, a proven property, a done story
(`artifact_locked(project, path)`). One record read per guarded write.

The lock is weighed in an order: first the kind's own frozen answer, when its row carries a `lock`
cell the record stores answer for; then the guidance class while a cycle is open; then the
specification set. A path the lock cannot measure is never taken as unlocked: a `lock` cell nothing answers for, or a
form of the call's path the project cannot place, is refused `lock_unreadable`; a stem no record of
the kind can carry is refused `id_mismatch`, a fault of the file's name against its kind. In the tree
check of `vsdd validate`, a path whose stem no record of the kind can carry takes no frozen row — the
content check's `id_mismatch` is its answer — and its guidance and set locks are weighed still.

Blocks are five at most: the fifth's reason names how many more there were. Advices — the warning
severities of the registry — are delivered beside them.

## Backstop

The same module backs `vsdd validate` ([[command:validate]]), which workflows and CI call at gates,
and `validate` carries the lock check too, for the files changed since the last state commit. That is
the backstop for anything that reached the disk some other way: the write-time check reads the call as
`edits.result` models it, and what reaches the disk another way, or differs from the model, is judged
by flush, which checks the content a commit carries, and by `vsdd validate`, which checks the lock.

The frontmatter reader this rule uses accepts one `---` fenced block at the top of a file containing
scalars (string, integer, boolean, null, a bare ISO date included), flow lists (`[a, b]`), block
lists of scalars, and one level of nested mapping. Anything else raises an error with a line number,
which this rule reports as a block (the reader is the one described in [[topic:hook-runner]]). An
artifact's own frontmatter is narrower: flat lines of at most 200 characters
([[topic:artifact-rules]]), which the registry check holds. The subset has a second writer, the import's
frontmatter writer `state/imports/emit.py`: its `render` refuses with `ValueError` a string that holds a
line break of `str.splitlines`, the reader's own splitter, which cuts at ten boundaries; it produces only
what this reader accepts, and what it renders reads back to the values it is given ([[topic:importer]]).
