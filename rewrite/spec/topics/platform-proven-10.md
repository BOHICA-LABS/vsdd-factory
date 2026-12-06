---
kind: topic
id: platform-proven-10
sources: [BLUEPRINT.md#10]
---

# Round-9 platform probes: item 99

Continues [[topic:platform-proven-7]] (items 84 to 99). The section of item 99 stands here, moved
whole from that page when the page had filled its cap of 16,384 bytes; the item's index row is on
that page.
## Item 99 — the plugin's `bin/` on the Bash path

Seen: the check (`p16-…`, `m1-…`), after the groups' legs found the tool in every arm. Qualifies items 5 and 51.

- The mechanism. As its first Bash call starts, a session takes a snapshot of the person's shell (a login `zsh` sourcing the start-up file) and writes the plugin's `bin/` into it, last on `PATH`. After 10 s the snapshot is given up (the debug log: "Failed to create shell snapshot"), and Bash commands run in a login shell with no entry of the plugin.
- Reproduced with a start-up file sleeping 12 s: the plugin's tool was not found with the caller's variables left in (`p16-zi`), removed (`p16-zs`), and in a workflow step (`p16-zw`). The plugin's hooks ran in all three.
- No variable is the cause. With the snapshot taken in time the tool was found with every `CLAUDECODE` and `CLAUDE_*` variable of the caller left in and with all removed, from a step's shell and from a main session's.
- An entry given to the session survives (`p16-zp`): with `<plugin>/bin` first on the `PATH` the session was started with, the fallback shell found the tool, the entry behind the system's directories.
- The first real story run (E2RUN-2) found `vsdd` in no Bash call, the main session's or a step's. Two sessions made afterwards that missed it left path dumps of the fallback's form; what made their snapshots fail is not recorded.
- For the design. A headless driver puts the plugin's `bin/` on the `PATH` it gives its session (E2RUN-2). The hook runner's rewrite of a `vsdd` call puts the plugin's `bin/` first on that call's path (E2RUN-9).
- Not shown: a second Bash call in a session of the check's whose snapshot failed; another shell; an installed plugin.
