---
kind: config
id: repo
package: S1
sources: [state.md#2.12, state.md#2.14]
---
# [[repo]]

Hub layout only. Member repositories, written by `vsdd init --hub` or `vsdd repos split`; cloned at `path`
(by default `repos/<name>/`, excluded from the hub through `.git/info/exclude`). Each entry may carry its own
`branches`, `commands`, `paths`, `release` and `delivery`, with the same keys as the top level, so the hub
release can ship each repository by its own rules. See [[topic:multi-repo-state]]. Keys, types and defaults:
[[table:config-keys]].

Decision D31, built when the build widens: an entry may also carry `flags`, with the path and pattern keys
of [[config:flags]].

An override table replaces its section whole for that member (D2): a view of the configuration for one
member sets `project.layout` to `single` and carries no `[[repo]]` entries, so code given a view acts
as in a single project. A hub that is itself a code repository lists itself, `path = "."` (D3); a story
always names an entry. A member name fits `[a-z0-9][a-z0-9-]{0,39}` — at most 40 characters, written
once per hub. One path names one member: a second entry whose path is another entry's, read as
`member_dir` reads a member path against the hub root (a leading `./`, a trailing slash and a doubled
slash fold away; the loader reads no disk, so a path that is another's only through a symbolic link on
disk is not asked), is refused at the load (ORCH-711).
