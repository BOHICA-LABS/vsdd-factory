---
kind: artifact
id: verification-property
package: C2
sources: [state.md#2.5]
---

# Verification property
The machine row for this kind - path, identifier, frontmatter keys, cap, writer and lifecycle - is its row in [[table:artifacts]].

A property names its contracts; nothing stores the reverse ([[topic:artifact-rules]]). A withdrawn or
retired property keeps its file and identifier.

The `harness` frontmatter key is informative only: no part of the tool reads it, and the formal check finds
a property's harness among the tracked `harness`-class files whose bytes name the property's id
([[command:gate-release]]). A property is proven, its `lock`, when a cycle's verify closure's `proven` key lists it (the `proof`,
`model-check` and `fuzz` properties the release gate's formal check passed, never `unit`, `property` or
`manual`) or when the `_standing` import closure's `proven` key lists it (a property imported as `draft`
with its verification lock, of any method; one imported as `withdrawn` or `retired` is not listed;
[[topic:importer]]).
