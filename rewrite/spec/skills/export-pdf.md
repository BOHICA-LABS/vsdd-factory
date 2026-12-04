---
kind: skill
id: export-pdf
package: K3b
sources: [agents-skills.md#2.12, BLUEPRINT.md#4.5, packaging.md#2.10]
---

# export-pdf

Converts a Markdown report to PDF with a neutral stylesheet, or one the project supplies.

Invoked by: person.

Frontmatter beyond `name` and `description`:

```
argument-hint: "<file.md> [--css path]"
disable-model-invocation: true
```

## What it does

Instructs the main session to run `vsdd export pdf` ([[command:export-pdf]]), which the packaging design
provides: Markdown to HTML, then headless Chromium through the pinned Playwright package. `--out` and
`--replace` are passed on when typed. The skill runs the set-up command a first use names, and adds
`--replace` after a refusal, only on the person's word. It needs Node;
`vsdd doctor` reports whether it is available. It is built for sessions with the Bash sandbox off
([[doc:platform]], item 41). It was one of the two tools missing from the old plugin (with
the diagram renderer), and this skill is its face.
