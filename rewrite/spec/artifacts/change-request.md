---
kind: artifact
id: change-request
package: S2a
sources: [state.md#2.5, BLUEPRINT.md#4.7]
---

# Change request
The machine row for this kind - path, identifier, frontmatter keys, cap, writer and lifecycle - is its row in [[table:artifacts]].

Change requests are in the class `requests`, written by code ([[table:path-classes]]).

## Identity, keys and lifecycle

The identifier is `CR-<NNN>`, minted `CR-{n:03d}` one above the highest file so numbered and never full:
the width grows a fourth digit past 999. The frontmatter carries `id`, `title`, `status`, `received`,
`cycle` and `amendment` and, for the two settlement kinds, `decision` (the bare decision id) and `spike`
(the spike's name). The kind, the body and the path are read from the file and never written as
frontmatter. One rule governs every write of a request file: the file is measured as the largest
write of the status table would leave it - the row's longest status word in place of the status
and, while `cycle` is empty, a 40-character cycle id (the widest `cycles.CYCLE_ID_RE` admits) in
place of the cycle - and the request is accepted only where it is first written, refusing
`over_cap` unless that largest file fits the cap; a request accepted once can always make every
transition its status table allows. One request is stored per settlement (decision D2): its identity is
`(cycle, decision, received)`, `received` being the settled stamp of the decision record, and the
decision record is the truth the request is derived from. A settlement body is "Decision
`<id>@<cycle>`, settled `<stamp>`", then the note and the packet's text; the body is first folded
(over-length lines split at 1,000 characters) and then cut to the byte budget the row's cap leaves -
measured on the folded text, since every fold adds a byte, and reserving the head-room the write
rule above keeps - the packet cut first, on a character boundary, the note after it,
the first line always kept (decision D3).
When the decision settles again, the record is replaced and the request of an older settlement becomes
`dropped`; a record re-settled to a choice that wants no request drops its active request too.

The queue is `status: queued`, in number order, oldest first; nothing else is queued (decision D7 at a
close: the request the cycle record names becomes `done`, any other active one of the cycle `dropped`;
at the descoped-feature close of [[topic:cycles]] the request the record names is not delivered, and it
reads `dropped`, `blocked.feature` stored `rejected` being the close's authority).
`queued` moves to `active` (which needs the cycle), `queued` or `active` to `dropped`, `active` to
`done`; the same status again is a no-op and any other pair is refused. A unit a `blocked open-spike`
settlement holds waits while its request is `active`; `requests_reconcile` makes that request `done`
when the spike ledger holds a verdict for the name recorded after the request was received — the ledger
is the truth, and an older spike of the name releases nothing (decision D10).

The write orders, with a kill after each write and the recovery:

| Operation | Writes, in order | A kill after write n leaves | The next run |
|---|---|---|---|
| Opening a cycle | 1 `cycle.json`; 2 the request `active` | 1: an open cycle, its request `queued` | `cycle_open` again, or `requests_reconcile` |
| A settlement | 1 the decision record; 2 the request | 1: a settled decision, no request | `requests_reconcile` |
