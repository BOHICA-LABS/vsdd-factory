---
kind: topic
id: multi-repo-state
sources: [state.md#2.14, BLUEPRINT.md#5.2]
---

# State for a multi-repository project

All state for a multi-repo project, shared or not, lives in one state directory, in the hub repository.

- The hub and the members are as the model states them ([[workflow:multi]]); the state itself is
  one directory, the hub's: `layout = "hub"` and the `[[repo]]` entries in its `factory.toml`
  ([[config:repo]]). What a member may carry of its own is [[config:repo]]'s list.
- The order in which repositories are built is not stored. It follows from story dependencies, as waves do
  ([[topic:waves]]).

One state directory is chosen over the old arrangement (a `.factory/` in every repository plus a
`.factory-project/` above them) because it keeps the single-directory rule the hook and pipeline designs
rely on, and because it is what the user's own nine-repository project already does in practice: its state
sits in one directory with a list of repositories. The cost is that a member repository cloned on its own
has no factory state. That is accepted.

How the workflows run across repositories — the waves per repository, the hub's setup, a fresh clone of
the hub, stories that cross repositories: every rule of the model itself — is [[workflow:multi]].
