---
kind: rule
id: purity-advice
package: H9
sources: [hooks.md#2.10, hooks.md#2.11.10]
---

# purity-advice

Advises on side-effect patterns in files on configured pure-core paths.

| Registration | |
|---|---|
| Kind | advisor |
| Runs on | `PreToolUse`, tools `Edit`, `Write`, `MultiEdit` |
| Result | `Advise` (exit 0 with `hookSpecificOutput.additionalContext`) |
| Fails | open — advice only |
| Relax | yes |
| Spike exemption | yes |

## What it does

For files on the configured pure-core paths (`pure_paths`, default: `*/pure/**`, `*/core/**`,
`*/kernel/**`, `*_pure.rs`, `*.pure.ts`) it advises when the text the call writes contains one of the
configured side-effect patterns (`side_effect_patterns`). Both keys are under
`[hooks.rules.purity-advice]` ([[table:hooks-config-keys]]).

Unexpected input (5.1): a glob in `pure_paths` that does not compile is no silent non-match — it is
logged as `rule.error`, and the remaining globs still answer. The match compares the file's resolved
path with the project root resolved the same way, so a project reached through a symlinked directory
still advises.

## Decisions of the widening

- **D4.** The rule judges the text the call writes — `content` of a `Write`, `new_string` of an
  `Edit`, each edit of a `MultiEdit` — not the file after the call, which is H4's `Ctx.new_content`.
  An `Edit` whose old text alone holds a pattern gives no advice.
- **D5.** A file is on a pure path when a configured glob matches its path relative to its worktree
  (`containing_worktree`, else the project root) or a trailing part of that path after a `/`; never
  under `.factory/` or outside the project. Patterns are literal substrings, and are reported in the
  configured order.

The default pattern list is the seventeen patterns of the old `plugins/vsdd-factory/hooks/purity-check.sh`,
in its order: `std::fs`, `std::env::var`, `std::process`, `std::io::stdin`, `reqwest`, `hyper::`,
`tokio::spawn`, `tokio::time::sleep`, `tokio::fs`, `println!`, `eprintln!`, `File::open`,
`File::create`, `fetch(`, `process.env`, `fs.readFile`, `fs.writeFile`.

At the defaults: `src/pure/m.rs`, `crates/a/src/pure/t.rs` (a trailing part after a `/`),
`src/core/x.rs`, `src/t_pure.rs` and `web/a.pure.ts` are on pure paths; `pure/m.rs` (no `*/pure/**`
from the root), `src/purely/x.rs`, `core.rs`, `src/t_pure.rs.bak` and `.factory/specs/core/x.md`
are not. Unexpected input — no `file_path`, a non-string text, an empty pattern or path list — gives
no advice and never a `rule.error`; a name with a space, a non-ASCII letter or `*` on a pure path
still advises.
