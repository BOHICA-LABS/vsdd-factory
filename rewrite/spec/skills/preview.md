---
kind: skill
id: preview
package: K3a
sources: [agents-skills.md#2.12, BLUEPRINT.md#4.5]
---

# preview

Starts or stops the local preview server that shows mockups and diagrams in a browser while designing.

Invoked by: person.

Frontmatter beyond `name` and `description`:

```
disable-model-invocation: true
argument-hint: "<start or stop>"
```

## What it does

Instructs the main session to run the server shipped in `<plugin>/skills/preview/app/`. The app keeps its
`package.json` there, not at the plugin root, and installs its dependencies into the plugin's data directory on
first use.

The command is `node <plugin>/skills/preview/app/preview.mjs start|stop|status [--project <dir>]
[--data <dir>]`; it prints one JSON object and exits 0, 1 (not started, not stopped) or 2 (usage,
environment). It needs Node.js 20 or later, and is built for sessions with the Bash sandbox off
([[doc:platform]], item 41).

One server per project directory, on `127.0.0.1`; it stops after more than 30 minutes with no request,
page message or change of a screen, or when its record no longer names it; `stop` signals no process. A
server started against a live one — the record names a server that answers — loses the race and leaves at
once: it writes no record and does not empty the event file, so the later writer does not stay here. Its
session directory, `<temporary directory>/vsdd-preview-<uid>/<key>/`, is in the class `tmp`, which every
caller may write ([[rule:write-scopes]]). A screen is a file of its `content/` named with letters, digits,
`.`, `_`, `-`, starting with a letter or digit, at most 100 characters, ending `.html` or `.excalidraw`,
at most 5 MiB. None is kept.

The packages (`@excalidraw/excalidraw` 0.17.6, `react` and `react-dom` 18.3.1) are used as browser builds:
nothing is compiled. `start` installs them with `npm ci` into `<data directory>/preview/`; if that fails the
server still starts and a `.excalidraw` screen says what is missing.
