---
kind: topic
id: multi-repo
sources: [pipeline.md#2.9.11, BLUEPRINT.md#5.1, BLUEPRINT.md#3.4]
---

# Multi-repository

How work runs across several repositories: the hub, the `repo` argument and stories that cross
repositories. The hub model is defined in [[workflow:multi]], which owns the `[[repo]]` entries,
per-repository work, per-repository waves and gates, and the hub setup; the state-layout side of the
hub model is [[topic:multi-repo-state]].

The model is stated once, in [[workflow:multi]]; this topic and
[[topic:multi-repo-state]] summarise it and state what is only theirs: the
`repo` argument of every workflow is [[topic:workflow-arguments]], and a
story's belonging is [[topic:story-admission]].

## Team use (decision D33; built when the build widens)

Several people on one repository is a different feature from several repositories, and decision D33
covers the first only ([[topic:team-use]]). How the two combine at a hub is not designed and not
proved, so team use cannot be turned on in a project whose `factory.toml` holds a `[[repo]]` entry
([[table:work-claim-checks]], T-SWITCH).
