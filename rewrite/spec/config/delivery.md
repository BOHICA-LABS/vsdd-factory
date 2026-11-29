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
Delivery does not wait for the line: what `none` counts for once that chore is delivered is in
[[command:story-deliver]].

What keeps a move that delivery did not make off the integration and release branches differs by
`delivery.mode`, and is said once, in decision D38 ([[doc:decisions-later]]).
