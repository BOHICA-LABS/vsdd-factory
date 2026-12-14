---
kind: config
id: delivery
package: S1
sources: [state.md#2.12, BLUEPRINT.md#4.12]
---
# [delivery]

Keys and defaults belong to the pipeline design; the file hosts and validates them. A `[[repo]]` entry may
carry its own `[delivery]`. With `delivery.ci = "none"`, "no checks" counts as a pass and a CI chore story
is scheduled. `delivery.protected_paths` always wait for a person. Keys, types and defaults:
[[table:config-keys]].

After a CI chore only a person changes `delivery.ci`: the `ci` method names the line `ci = "required"`
of `[delivery]` in its summary, for a person to set once the pipeline has run ([[command:config-set]]);
`devops` cannot write `factory.toml`, as its wall row grants no configuration write ([[table:walls]]).
At a hub that line stands in the delivery table of the member's own `[[repo]]` entry in the hub's
`factory.toml`; the hub's own `[delivery]` line, which `vsdd config set delivery.ci required` writes,
reaches a member only where its entry carries no delivery table of its own, as `vsdd repos split`
writes an entry; a member's CI lack also ends once its own CI chore is delivered.
Delivery does not wait for the line: what `none` counts for once that chore is delivered is in
[[command:story-deliver]]. A limit of 1.0: at a hub that count is the hub's: once any member's CI
chore is delivered, every member's delivery waits for its checks, and a member with no pipeline is
refused `ci_no_check` at the end of `ci_wait_minutes` until its own pipeline runs.

What keeps a move that delivery did not make off the integration and release branches differs by
`delivery.mode`, and is said once, in decision D38 ([[doc:decisions-later]]).
