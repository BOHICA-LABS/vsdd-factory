---
kind: command
id: repos-scan
package: W12
sources: [BLUEPRINT.md#4.9, packaging.md#2.10]
---

# `vsdd repos scan`

Operator tool. `vsdd repos scan [--list] [--count]` finds the repositories of a multi-repository
project and prints their dependency graph as JSON, reading `Cargo.toml`, `package.json`,
`pyproject.toml` and `go.mod`.

## Who may call it

Run by the main session; it needs no mounted project. It lists each directory to depth 3 under the
start that holds a `.git` directory that git, held to the folder's own directory, names as the top of
its own work tree (a `.git` directory that is no repository, and a repository with no work tree, are
not listed; ORCH-777), and the start when it
holds one and a manifest; it enters no
repository found and no `node_modules` or dot directory, and at 2,000 directories stops and says
so. Reply `{ok, error, root, repos, unread}`, by path: each repository `{name, path, url,
manifests, depends_on}`; `name` is the base name in lower case, `""` outside
[[config:repo]]'s name grammar; `url` is read by the same reader `init --hub` reads with — the
remote the member's branch tracks, else its one remote; a repository with no remote holds `url`
`""`. `unread` holds `{path, why}` for a manifest that does not parse, is not UTF-8 or is over
1 MB, and for a link out of the tree, which is not followed. An edge is one repository's manifest
naming another's package; all else gives no edge, and the person confirms the list.

`--list`: a line a repository, the `--member` word as typed (`'web=repos/web é'`), then the url or
`no remote`; one unnamed as `# <path>: give it a name`. `--count`: the number. Both: exit 2 — the
report asks the person to confirm it. None found: exit 0.

Built with the `multi` workflow in package W12 ([[package:W12]], [[workflow:multi]]), which
serves only multi-repository projects.

## What the tests hold

The walk, the edges by hand (each manifest kind, none, a cycle), the faults in `unread`, and the
two person forms: `tests/unit/test_hub_run_repos.py`.
