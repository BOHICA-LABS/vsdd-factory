---
kind: topic
id: importer-caps
sources: [state.md#2.15, BLUEPRINT.md#5.2, BLUEPRINT.md#2.1]
---

# Files over their cap

A file over its cap is imported as it is and listed under `[caps] waived` ([[config:caps]]) by path. The
planner measures the converted text, which may be larger or smaller than the old file, and lists that
size; the check, with the file's own path waived, does not test the cap. A
waived path holding `*` or `?` waives what its glob spells: both readers of `caps.waived` compile each
entry as a glob. That is a limit of 1.0 until they match a waived entry as the path it is, through
`globs.literal_glob`, which is built and has no caller yet (WR-importer-F2-1). One limit stands beside
that one: the waived entry is the file's new path, whole, and the row it rides in is configuration —
`.factory/factory.toml` is of the `config` class, which a role reads unless its wall row denies
`config` — so a role denied the waived file's own class (the holdout evaluator or the scenario reviewer
for a `spec-ux` file, say) can read the file's name from the row. The name travels, never the contents:
that is a named limit of 1.0 (fix-import-unkeyed-C2-1). The size check does
not test a waived file at all: a path listed under `[caps] waived` passes whatever its size, so a
waived file can also be written larger, and `vsdd status` counts them. Bringing one under the cap is
ordinary work for the owning agent: `/vsdd-factory:author conform <path>` for a file that is not locked (a
draft story, research, analysis), and the next amendment run for a file in the specification set, which the
imported `spec` decision locks. A frozen file (an accepted decision record, a done story) stays waived. The
import does not use a model, so it is deterministic, testable against synthetic fixtures in the shapes of
the eight real layouts, and has a `--dry-run` that writes only the report.
