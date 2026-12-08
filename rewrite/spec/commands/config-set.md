---
kind: command
id: config-set
package: S1
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.12, packaging.md#2.10]
---

# `vsdd config set`

Changes one key of `factory.toml`; person only.

## Syntax

`vsdd config set <key> <value> [--json]`

A value that begins with `-` goes after `--`. The dispatcher reads `--json`
and `--wait` only in the tokens before the first lone `--`; after it, a token
such as `--json` is the value, never the output switch (finding
WB-catalogue-6). The command registers the words
`("config", "set")`; the dispatcher's longest-matching rule gives it the
two-word forms and leaves `vsdd config` (the read-only print) alone.

## What it does

A person changes one scalar key of `factory.toml`; the file is written only
when the new text parses to the old configuration with that one key changed,
and loads. It is the person's way to edit a key outside the moments code
writes the file itself ([[topic:project-configuration]]). At a hub the
command reaches the hub's own keys alone: a member's settings are the
person's own edit of the member's entry in the hub's `factory.toml` (D3's
editor), for the entry's tables replace their sections whole for that
member.

- **D1. The settable keys.** Four forms: `<section>.<name>`, a row of the one
  key list ([[table:config-keys]]) whose value is not a table;
  `hooks.rules.<rule>.<name>` — `scope` for `auto-allow`, `strength` or the
  rule's own key otherwise; `caps.waived` and `caps.<kind>`;
  `commands.env.<NAME>`. Anything else — the `schema` key, a section, a
  table, a list of tables — is refused. `team.enabled` and `team.min_plugin`
  are settable, as leaves of the one key list whose rows are in
  [[table:team-config-keys]]; a `flags.*` key
  waits for flags-plan, which adds a fifth form to these four
  ([[table:flag-config-keys]]).
- **D2. The value.** A string or a rule strength is the argument as typed.
  Everything else is the one TOML value the argument parses to.
- **D3. The file.** Only measured text is written: a one-line value keeps its
  comment and its indentation; a value on several lines becomes one line,
  unless a line of it holds `#`, which is refused. An inline table, dotted
  keys and U+007F in the value are refused: edit the file in an editor.
- **D4. The result must load.** The same loader validates what the command
  writes; a file invalid in the key being set is repaired, and a locked
  rule's strength is refused in the loader's words.
- **D5. Rule ids.** `auto-allow`, or an id of the hook registry; the runner
  calls any other an invalid configuration.
- **D6. No commit, no event.** The next flush commits the file like a hand
  edit, and the fingerprint announces the change
  ([[record:config-fingerprint]]).

## Who may call it

The person — "through the typed command for `decide`, otherwise in their own
terminal" ([[topic:command-conventions]], [[topic:caller-identity]]). With
`VSDD_CALLER` set, or when standard input is not a terminal, it exits 2 and
changes nothing.

## The reply

| State | `ok`, exit | Fields |
|---|---|---|
| Written | true, 0 | `state: "set"`, `key`, `value`, `previous` (the file's own value, or null), `changed: true`, `path` (absolute), `error: ""` |
| The file holds exactly that value | true, 0 | the same; `state: "unchanged"`, `changed: false` |
| The flush lock is not had in 3 s | false, 1 | the same; `state: "busy"`, `previous: null`, `changed: false`, `error: "state is busy; run the same command again"` |
| Refused | false, 2 | the dispatcher's object alone: `ok`, `error` |

One write, inside the flush lock, through the record store's temporary-file
replace; a refusal or a failed write leaves the old file byte for byte. Busy
exits 1; every refusal exits 2. Only the busy message names a remedy: run the
same command again.

## Refusals

The file is no regular file or a symbolic link, is unreadable, is not UTF-8
or is not TOML — the file and the fault. The key is no scalar key — `<key> is
not a key that can be set`; for a table, `edit <factory.toml> in an editor`.
The value is not one TOML value. The result does not load — the loader's
sentence. A rule id the registry lacks — `unknown rule <id>`. The placement
the editor cannot make — `edit <factory.toml> in an editor`. The write
fails — the file; the old one stays.

## Writes

One key of `factory.toml` ([[config:project]] and the section configs it
hosts, e.g. [[config:commands]], [[config:limits]]). The schema of the file is
[[schema:config]].
