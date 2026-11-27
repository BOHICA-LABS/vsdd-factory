---
kind: artifact
id: deferred-item
package: S6
sources: [state.md#2.5]
---

# Deferred item
The machine row for this kind - path, identifier, frontmatter keys, cap, writer and lifecycle - is its row in [[table:artifacts]].

The file name is the slug: `--slug` when the add was given one, else the title through NFKD with its
non-ASCII characters dropped, lower-cased, every run that is not a letter or digit made `-`, trimmed
and cut to 60; a title from which no slug can be made needs `--slug`. `decided` is the UTC date of
the add. `vsdd retire <path>` deletes an entry when it is resolved or superseded
([[command:retire]]).

Waivers and advisory findings are not stored here: `vsdd report debt` ([[command:report-debt]]) derives them
from closure records, together with the debt a baseline recorded ([[record:baseline]]). The old
tech-debt register's open entries import as deferred items with `target: unscheduled`
([[topic:importer]]).

Register limits are warnings and never fail a gate ([[topic:artifact-rules]]).

## Feature flags (decision D31)

`vsdd checkpoint` writes one item for each live temporary feature flag and retires it with the flag
([[topic:flag-lifecycle]]).
