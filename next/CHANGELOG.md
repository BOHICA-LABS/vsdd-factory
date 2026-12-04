# Changelog

Newest first: a version's entries stand under its heading. Versions before 1.0.0 live on the
release-candidate line; see tag `v1.0.0-rc.25` for the history of that line.

## 1.0.0

The first release of the rewritten plugin:

- Plain text and nothing compiled: the Python that ships uses the standard library alone.
- Workflows run the pipeline, hooks enforce its rules, and one tool, `vsdd`, carries the commands.
- Feature flags, where a story or a plan needs one.
- Team use: a hub runs the pipeline across repositories.
- A project on a release candidate follows docs/migrating-from-rc.md.
