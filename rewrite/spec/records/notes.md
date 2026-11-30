---
kind: record
id: notes
package: S2a
sources: [BLUEPRINT.md#4.7, state.md#2.7]
---

# Notes

`notes.json` at the state root. Tracked. Up to five notes a person asked to keep, each free text of at most
200 characters; the oldest is dropped. Fields in [[schema:notes]].

Written by `vsdd note '<text>'`, run by the main session on request. The store keeps the newest five entries
(`notes_list` shows the newest five; a stored text longer than the cap is cut to 199 characters
and `…` for display only — the 200-character limit itself is refused at the write, never only at display), and `vsdd note` refuses, and does not cut, a new note longer than 200 characters or one the event
redactor would change, since notes are pushed (D8). `vsdd note` does not flush ([[topic:state-commits]]). Notes are the one part of the status
report that is not derived from other records: `vsdd status` reads the file and the briefing lists the notes.
