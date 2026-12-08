---
kind: packaging
id: proof-greenfield
package: E3
sources: [packaging.md#layer-4-end-to-end-headless, BLUEPRINT.md#9.6, BLUEPRINT.md#5.5]
---

# The greenfield proof (E3)

Step 4 of the rewrite plan, the proof on a small project, is the story tier ([[packaging:e2e-story-tier]]) plus two
proofs; what cutover waits for is in [[packaging:cutover-steps]].

**Runs:** from an empty repository and `tests/e2e/briefs/tally.md`, started by a person and driven by
`/vsdd-factory:drive`: brief, `spec`, `plan`, the waves, `verify`, `release`. Then one trivial `feature` after the
release, an enhancement of the manifests class with no contract change. Driven by
`tests/e2e/proofs/run.py green`: the recipe `empty`, an empty repository that holds the brief's
copy and has no remote; the script `tests/e2e/proofs/scripts/green.toml`; and the record `proof.json` in the run
directory. `/vsdd-factory:drive` is typed once in the product cycle, after the brief conversation, and each decision
is typed as `/vsdd-factory:decide` into the session that drives; after the later feature's own session, which ends
with its run, the driver drives once more and the feature's release decision is typed into that session, and no
other session types the drive skill, in any phase and by any row.

**Asserts:**

- three typed decisions, and beside them only the merge decisions of dependency changes that the script answers,
  each named in the report; and no edit of `factory.toml` by a person (the toolchain arrives with the `spec` approval;
  the catch-all `source = ["**"]` init writes counts as unset, as the product's own toolchain application reads it,
  and its replacement by the toolchain's value is coded, as `[flags.approved]` is, which F-FILL alone writes and
  which must hold the approved toolchain's `[flags]`, `enabled` excepted, while `factory.toml`'s own `[flags]`
  stays a person's table, which no code table counts);
- the scaffold story runs alone in the first wave;
- the driver resumes after each decision without being typed again;
- after the release the route is "done", and the later feature runs in delta scope; the
  judge's `feature_effect` reads in the tree the feature cycle released the one fact the
  script names on the request (`effect`, in `tests/e2e/proofs/scripts/green.toml`), so a
  passed proof says that the feature it asked for stands in the released tree. Both
  feature checks — `feature_effect` and `feature_delta` — ask the release tag as a ref's
  exact name, never as a revision (no revision syntax, no describe name, no abbreviation),
  and read the release as the objects themselves hold it: a replacement ref of the
  repository under judgement is never followed. The named
  limit E10 holds: the effect says what the request must leave in the released tree, not
  what the feature does, and a tree in which the address was written with no feature
  behind it meets the check — what the feature does is judged by the leg's own tests and
  its holdout.
- the prompt count for a wave in the default permission mode ([[doc:platform]], item 7);
- the share of findings first caught at a later perimeter — the escape rate ([[doc:platform]], item 21).

The checks are `tests/e2e/proofs/green_checks.py`, run on the directory the driver leaves. One reading is the judge's
own, before any probe is asked: a directory whose driver values do not read — `agent_budget` present and no integer;
`attempts` present and no list (the JSON null among them, a value and no absence); an attempt that is no object; an
attempt's `n` or `exit_code` present and no integer (`exit_code` null for a killed
attempt), its `seconds` or `cost_usd` present and no finite number — is refused, for a judge never passes what it
cannot read (ORCH-768). One sparing the hooks check
allows: a `rule.timeout` whose cause is `load` is a deadline the product itself marks as the machine's (ORCH-168); it is
counted and printed in the report's `hooks` figure, and fails `hooks_healthy` only above two in a leg — a leg is played
on a machine that is not saturated. The prompt count is that of
the session that ran the waves, started with no pre-allowed tool at the scope `extended`: its own denied calls and the
refused calls of the steps of `wave` and `story`. The count is E3's measure ([[doc:platform]], item 7): the checks
report it by class against the aim of 0, fail above the ceiling the command is given (`--max-prompts`, 0 when none is
given), and fail at any ceiling on a refusal of a command that a method names. The escape rate
is the share of reviewers' findings first raised at the wave or release perimeter whose scope an earlier perimeter
reaches; round and holdout findings are not counted; it is recorded, and fails only above a limit that is given. A
session the platform ended on a server error before its first model answer — its origin `unmeasured`, `api_error` — is
no session of the proof, for the driver plays the same row again; the sessions' answer names each turn passed over
this way, with its row and the reason `api_error`. A product with nothing to start (no `[commands] run`) has no demo
evidence and no evaluated hidden scenario in 1.0; the checks ask for neither, and their report names both under
`not_shown`.

The proofs are also why the cutover of the eight real projects, which are all brownfield, is not gated on a
greenfield run alone ([[packaging:proof-brownfield]]).

Delivered by package E3, which depends on the workflows W1 to W7 and the skills K1 and K2 ([[package:E3]]).

Decision D33, built when the build widens: this proof runs on one clone. Team use has its own proof
([[packaging:proof-team]]).
