---
kind: artifact
id: spike-ledger-entry
package: S6
sources: [state.md#2.5, state.md#2.17, BLUEPRINT.md#6]
---

# Spike ledger entry
The machine row for this kind - path, identifier, frontmatter keys, cap, writer and lifecycle - is its row in [[table:artifacts]].

There is one ledger per project, in two places: `.factory/spikes/` and, for a walled spike,
`.factory/holdout/evaluations/_spikes/`, a name no cycle can have. The identifier is the highest in either
place plus one. Both places lie outside every spike worktree, because a ledger that lives in a throwaway
worktree cannot stop a question being asked twice (AU-S2-14). The identifier matches `^SP-(\d{3,})$` and is
minted `SP-<n:03d>` — a fourth digit grows past 999, the sequence is never full, and a gap is not filled,
under the ledger's lock.

A spike is walled when any type of its asker may read `holdout`; it is walled from its opening and never
moved. Outside its file a walled spike is known by its id, and a named one by its name, which is its branch
and directory. No reader outside the spike commands is given its question, answer, method, evidence,
artifacts or follow-up. For a walled entry a command's reply carries the sealed entry and no finding, but on
`cached`. A walled entry's frontmatter has no `question` and no `method` line.

The file. Frontmatter carries the row's sixteen keys: strings double-quoted (`\\` and `\"` escaped), control
characters as spaces — every character a line split would break on, U+0085, U+2028 and U+2029 among them —
`read_deny` a flow list, `question` and `method` cut to one line of at most 160
characters, with the whole text in the body. Any other frontmatter string whose line would pass the
200-character bound is refused `entry_invalid` naming the field, not cut; `read_deny` is written whole as
one flow list and may pass 200 characters (the kind has no template). Open means no `verdict` key; the write passes `check_text`, so
what the tool wrote a flush never rejects. The body's sections, empty ones left out: `## Question`,
`## Answer`, `## Method`, `## Evidence` (`- ` lines), `## Artifacts`, `## Follow-up`, `## Record`
(`recorded:` stamp and `confidence:`), `## Sessions` (`- <stamp> <run> <agent>`, an increment's line
carrying a fourth field, the word `increment`; the last ten, an empty run
written `-`). One grammar serves writing and reading. Reading keeps every line of a text section, blank ones
included; a section heading is a column-zero `## ` line and nothing else. A text line that begins with a run
of `\` and then `#` is written with one `\` prefixed, and reading removes exactly one, so a text line cannot
forge a heading. A list item holds no newline: its line breaks are folded to one space. Reading is the
inverse of writing, and `parse_entry(render_entry(e)) == e` for an entry whose list items carry no newline,
whose sessions fit the last ten, whose frontmatter strings other than `question` and `method` sit
inside the line bound, and whose frontmatter strings carry no control or line-separator character, which
are written as spaces. The ledger is read with the file's own line endings kept, so the round trip is the
file's, not the reader's translation.

Returning an earlier finding. The question hash is SHA-256 of the question normalised by NFKC, casefold,
whitespace runs collapsed to one space, stripped. The newest entry of the same hash and unit whose `verdict`
is `confirmed`, `refuted` or `answered` is returned — and only when the entry's `read_deny` covers the
asking rows: every class the asker's rows deny is in the entry's `read_deny`, which is the runner's row
joined with the asker's; an asker's `read_allow` is not carried, which is the stricter result. A walled
entry's finding is returned only when every type of the asker may read `holdout`. One step's re-ask is
answered beside this: when the step's own unit's `blocked` decision was settled with `open-spike
name=<name>`, the step that asks again in a later run, the run that met the limit ended, with the
question its unit's record carried is answered from that named spike's closed finding, the newest
entry of the name, under the same covers and walls tests.
`recorded`
stays empty until `record` sets it on a quick spike and `close` on a named one.

`worktree`. A quick spike records the worktree of the caller marker's working directory: a linked worktree's
root, stored relative to the project root when inside it, `""` at the project root or the state directory.
The payload cwd of a workflow step that itself passes `isolation: 'worktree'` is that step's worktree, so a
step-asked spike records its worktree from the payload cwd. A named spike records its own
`.worktrees/spike-<name>/` and branch. That the platform removes the worktree at the run's end is not
recorded anywhere; nothing relies on it.

Body: the answer and up to ten evidence lines. These are the fields of [[schema:spike-finding]].

Named spikes also keep the user's existing convention inside their own worktree: `.spike/STATE.md` and
`.spike/TASKS.md` on branch `spike/<name>` in `.worktrees/spike-<name>/`. Those two files belong to the
spike and are never read by the pipeline; they are created if absent, never overwritten. The project ledger
entry is the only thing that crosses over. The spike protocol and its bounds are [[topic:spikes]]; named
spikes are [[topic:named-spikes]].
