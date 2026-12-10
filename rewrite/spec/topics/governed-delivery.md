---
kind: topic
id: governed-delivery
package: G4b
sources: [BLUEPRINT.md#2.2, BLUEPRINT.md#4.11, BLUEPRINT.md#4.12, state.md#2.8, pipeline.md#2.9.1]
---

# When a delivered story waits for a person

Defaults (decision D15): "Yes: `delivery.merge = "auto"`. Three things always wait for you: a story that
touches a protected path (`.github/**`, `.env*`, `CODEOWNERS`, release configuration); a change that adds a
dependency or upgrades one beyond what the approved architecture lists; and anything a project configures."

The keys live in `[delivery]` of the project configuration ([[config:delivery]]): `mode` (`pr` or `local`),
`ci` (`required` or `none`), `merge` (`auto` or `human`), `merge_strategy`, `protected_paths`,
`dependency_changes` (`human` or `auto`), `ci_wait_minutes`.

## The merge decision

"A delivered story waits for a person: protected path, dependency change, or `delivery.merge = "human"`"
opens a `merge` decision ([[record:decision]], [[table:decision-kinds]]). Its choices:

- `approve`: "the next `story deliver` performs the merge, and a dependency it names is recorded as
  approved."
- `reject`: "the pull request is closed and the story is descoped."

## What the tool measures

`vsdd story deliver` measures, before it merges, the need of the delivery ([[command:story-deliver]],
[[record:closure]]).

**The need (D1, D2).** Three things always wait for a person: `delivery.merge = "human"`
(`configured`); a changed file the `protected_paths` of the configuration match (`protected_path`); a
dependency change beyond the approved list (`dependency`). A need that cannot be listed — a change
of more than twenty entries, an entry text over 160 bytes — is bound: answered only by `merge.<story>`
of the story's cycle, stored `approved`, whose `digest` is the story's patch id now, read as the
record's id of the change between the recorded base and the head ([[record:evidence]]). An approval is of a patch: a
repair changes what was approved, a clean rebase does not (the next sentence narrows what clean means), an
empty patch id answers nothing. A rebase onto a target that changed any byte of the lines a hunk stands on,
whitespace among them, put a line among them or took one away, or changed how many earlier places of the
file hold lines equal to a hunk's whole old side, is not clean in this sense: it moves the id
([[record:evidence]]). Listed
dependency entries are answered by the approved list, whichever decision approved them: the next
story does not ask.

**The approved list (D4, D5).** The list is `dependencies.toml`'s rows ([[artifact:dependencies]])
and the `dependencies` of every `merge` record stored `approved` and settled later than the newest
`spec` record stored `approved` (none: all); stamps compare as text, equal is not later. "Beyond" is
equality of text: the list holds the entry's ecosystem and name with the same `spec`, or `*`. A
removal is no change; lock files are not read; `dependency_changes = "auto"` reads nothing.

**The manifests (5.4).** The changed files are listed by `git diff --name-only -z --no-renames`
between the merge-base of the story's head and the target — in `pr` mode, the fetched target by
commit id — and the head; a list git cannot give refuses the delivery (11a: `the files <story>
changes against <target> cannot be listed: <git's last line>`). A changed file is judged when its
basename has a reader, or a `paths.manifests` glob matches it whole; of the globbed, a lock file
(`package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `Cargo.lock`, `uv.lock`, `poetry.lock`,
`go.sum`) is skipped, and any other unread file is a reason: `<path> is not read as a manifest
(<why>)`. Five forms are read, by basename:

- `package.json` (npm): the pairs of `dependencies`, `devDependencies`, `peerDependencies`,
  `optionalDependencies`; `name`, `version`, `description`, `license`, `author`, `files`, `main`,
  `module`, `types`, `exports`, `bin`, `repository`, `scripts`, `engines`, `private`, `type` pass
  unread.
- `pyproject.toml` (pypi): the strings of `project.dependencies`, `project.optional-dependencies.*`,
  `dependency-groups.*`, `build-system.requires`; in `project`, `name`, `version`, `description`,
  `readme`, `requires-python`, `license`, `authors`, `urls`, `scripts`; `build-system.build-backend`;
  `tool.ruff`, `tool.pytest`, `tool.mypy`, `tool.coverage`, and in `tool.uv` `package`, `managed`,
  `required-version`, `default-groups`, `build-backend`, `cache-keys`, `cache-dir`, `no-cache`,
  `compile-bytecode`, `link-mode`, `concurrent-downloads`, `concurrent-builds`,
  `concurrent-installs`, `python-preference`, `python-downloads` and `preview-features`, pass
  unread; every other key of `tool.uv` stays in the rest.
- `requirements*.txt` (pypi): each line, a comment dropped (a leading `#`, or ` #` to the end); a
  line that begins `-`, holds `://` or ends `\` means the file is not read.
- `Cargo.toml` (cargo): the pairs of `dependencies`, `dev-dependencies`, `build-dependencies`,
  `workspace.dependencies`, and of those three under `target.*`; `package`, `lib`, `bin`, `test`,
  `bench`, `features`, `profile`, `lints`, and in `workspace` `members`, `exclude`, `resolver`, pass
  unread.
- `go.mod` (go): `require <path> <version>`, alone or inside `require (` and `)`, a `//` comment
  dropped; the lines `module`, `go`, `toolchain` pass unread.

A Python string is a name `[A-Za-z0-9][A-Za-z0-9._-]*` and the rest, whitespace removed, as the
`spec`; the name lower-cased, each run of `-_.` one `-`. A table pair is a name with no space or
control character and a value: a string is the `spec`, a table its JSON (sorted keys, no spaces).
The rest is the document without the entry keys and the keys that pass unread, as such JSON
(`go.mod`: its other lines), empty written empty. A manifest is read when it fits this grammar at
the merge-base and the head (absent is empty) and the rest is equal at both; its new entries are the
head's that the merge-base lacks. A manifest the tool cannot read is seen only when
`paths.manifests` lists it. `dependencies.toml` is read only as `[[dependency]]` tables of exactly
`ecosystem` (of npm, pypi, cargo, go), `name` and `version`, strings; `*` approves any; else the
file approves nothing. An entry text in a decision record is `<ecosystem>:<name>`, one space, the
`spec` to the end; the `spec` may be empty (a dependency the manifest names with no constraint), the
one space still written. This is all 1.0 reads (decision D41). `Pipfile`, `setup.py`, `pom.xml` and `build.gradle` have no reader:
one is seen only when a `paths.manifests` glob matches it, and is then a `not read as a manifest` reason;
unglobbed, it is not seen. `tool.poetry`, npm `overrides`, go `replace` and cargo `patch` lie in the rest
of a manifest that is read, so a change to one leaves the file unread (`the rest of the manifest changed`)
and the delivery waits, glob or not. Version ranges are not computed: the `spec` is the text as the
manifest writes it.

**The wait (3.2).** A need waits, not refuses: the answer is `awaiting_merge`, `ok` true, exit 0,
`needs_person` the first unanswered kind, `detail` the reasons joined by `; `, and the closure's
`delivery` holds, by one write: `state`, `needs_person`, `detail`, `run`, `at`, `head`, `patch_id`,
`dependencies` (at most twenty entry texts), `pr`. No answer `refused` carries `needs_person` (S4).
The checkpoint opens the decision with that `patch_id` as its `digest` and those `dependencies`
([[record:decision]]). `merge.<story>` stored `rejected` refuses the delivery: `<story> was descoped
by decision merge.<story>: it is not delivered` (11b).

**The hotfix target (D7, decision D41).** In `pr` mode `story deliver` puts a hotfix cycle's
`hotfix/<version>` on the remote when the remote lacks it: one plain push, never forced, that only
creates the branch at the release tag's commit (`refs/tags/<baseline>^{commit}`, the cycle's
`baseline`) and is made only while `git ls-remote --exit-code --heads <remote>
refs/heads/<target>` exits 2, the cycle record is of kind `hotfix`, and the local
`refs/heads/<target>` is at that commit. The push is made at most once in a call; a branch that
exists is never moved, no other branch is ever pushed. Where the push is refused the delivery
answers G-T: `<target> is not on <remote>: a person pushes it once (git push <remote> <target>), then
run the story again`. The close of a descoped story's pull request is `governed.close_pull`
([[command:story-deliver]]): `closed`, `none`, `already` with `ok` true; `kept`, `failed` with
`ok` false. A pull request is closed only when the closure holds no `merged_sha`, a decision
`<kind>.<story>` of the cycle is stored `rejected` — or a cycle of the feature workflow (kind
`feature` or `hotfix`) on a fast route, or with no route written, whose frame decision
`blocked.feature` is stored `rejected`: the person's `descope` ([[workflow:feature]]), which
takes the cycle's undelivered stories out — and the pull request is
open at the story's branch and base with the story's trailer line in its body.
With team use on, a story another clone holds is not descoped and the host is not asked; the
answer is the claim's own refusal ([[topic:team-claims]]).

## The governed merge

The merge itself is a library inside [[command:story-deliver]], not a subcommand: "It passes
`--match-head-commit <sha>` to `gh pr merge` with the branch's current head, and only when that head's
patch id equals the one the converged verdict covers ([[record:evidence]]). So a clean rebase, which changes the commit and
not the patch, still merges, and GitHub itself refuses if the branch moved after the tool looked. It takes
the merge strategy from the project configuration. It is not a subcommand, because a public `vsdd pr-merge`
would let any agent with a shell merge with only a head-commit check." The patch of the quote is the
record's id ([[record:evidence]]), and it is narrower than a clean rebase: a target that changed any byte
of the lines a hunk stands on, whitespace among them, put a line among them or took one away, or changed
how many earlier places of the file hold lines equal to a hunk's whole old side, moves the id, and at a
head rebased so the gate and the review are asked again. The delivery's own rebase in pull-request mode is
judged by the second seat in the home's own words: `delivery/pr.py::_rebase_kept` reads each replayed
commit against its parent with `state/gate_evidence.py::patch_id` — the fixed words and the place
count — and keeps the rebase only where every pair the home reads equal; a pair the seat cannot
measure, and a replay that moves a count, take the merge form and the lookups judge them. The same
kept rebase is merged or asked again by whether the checks answer within the call that rebased: where
they answer within it the rebased head is merged in that call with no lookup; where they are still
pending (`CI on <the pull request> still runs after <n> minutes: run the story again`) the next call
judges the rebased head by the lookups, and a replay the lookups accept merges at the second call;
behind the merge form the refusal a person meets is `green evidence does not cover the head
<commit>`, for a feature and for a chore alike. Where a commit is not kept — a target that changed
the whitespace of a context line is such a case — the target's head is merged into the story branch
and the answer is `conflict`, which names the files ([[command:story-deliver]]). A bare `gh pr merge`
is blocked in an initialised project by the hook rule `merge-guard` ([[rule:merge-guard]]).

## The hotfix branch

"A critical bug fix may open a second cycle beside the main one. Its stories are cut from the release tag
and delivered to `hotfix/<version>`; its `next` carries `cycle`, which `verify` and `release` accept; and
when it is released the merge back into the integration branch waits for the integration lock, opening a
`merge` decision if it conflicts." ([[command:release]])

## Feature flags (decision D31; built when the build widens)

A feature flag adds nothing to the list of deliveries that always wait: a story that ships behind a
flag, turns one on or removes one merges as `delivery.merge` says. Whether the removal of a flag is asked
of a person first is a setting the project configures, `flags.removal`, and the question is put before the
removal is built ([[topic:flag-lifecycle]]).

## Team use (decision D33; built when the build widens)

On a team every story is delivered through a pull request and CI, and the closure records who merged
(`delivery.merged_by`). A pull request the host will merge by itself later is `queued` and opens no
decision; one merged by the host or outside the tool is adopted only when the change that landed is the
reviewed one ([[table:team-delivery-checks]], T-DELIVERY). In `pr` mode the merge of a hotfix branch
back into the integration branch is a pull request as well ([[command:release]]). Where this file names
one host's tool, that tool is reached through the delivery's one host module
([[command:story-deliver]]). The factory enforces nobody's right to merge: the repository's rules do.
