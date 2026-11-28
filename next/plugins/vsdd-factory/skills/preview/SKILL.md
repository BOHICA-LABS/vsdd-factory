---
name: preview
description: Starts or stops the local preview server that shows mockups and diagrams in a browser while designing.
disable-model-invocation: true
argument-hint: "<start or stop>"
---

# Preview

Show mockups and diagrams in the person's browser while designing. The argument is `start` or
`stop`; no argument means `start`. Anything else: run the `status` command, relay its `message`,
and stop.

## The three commands

One Bash call each, exactly as written. Run it from the directory the session started in — the
Bash tool's `cd` persists, so `cd` back first if a call has moved since, or write the project's
root as an absolute path in `--project`:

```bash
node "${CLAUDE_PLUGIN_ROOT}/skills/preview/app/preview.mjs" start --project "$(pwd)" --data "${CLAUDE_PLUGIN_DATA}"
node "${CLAUDE_PLUGIN_ROOT}/skills/preview/app/preview.mjs" stop --project "$(pwd)"
node "${CLAUDE_PLUGIN_ROOT}/skills/preview/app/preview.mjs" status --project "$(pwd)"
```

Each prints one JSON object. Relay `message` either way. After a `start` whose `status` is
`started` or `already_running`, give the person `url`, and read
`${CLAUDE_PLUGIN_ROOT}/skills/preview/guide.md` for how to write a screen.

## Showing a screen

1. Run the `status` command. `not_running`: run the `start` command first.
2. Write the screen as a **new file with the Write tool, never the shell**, into `screen_dir`,
   named with letters, digits, `.`, `_` or `-`, starting with a letter or digit, at most 100
   characters, ending `.html` (a mockup) or `.excalidraw` (a diagram). Never reuse a file
   name; a revised screen is a new file.
3. End the turn: tell the person what is on screen and remind them of `url`.
4. On the next turn read `events_file`: one JSON object a line, the browser's clicks and choices
   since the server started; ignore an unparsable last line.

## When a command does not behave

A non-zero exit, or output that is not one JSON object: show `message`, or the output's last
line, and stop. Never look for the files elsewhere, never start the server another way, and
never end a process yourself: only the person runs a `kill` that a message names.

## Limits

The server stops by itself after 30 idle minutes. Screens are not kept: a file in `screen_dir`
is the only copy, and it goes when the system empties its temporary directory.
