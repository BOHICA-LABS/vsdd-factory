# Unit plan: `proof-team-3` (wave 7; package M5; the third of the three cuts of `proof-team`)

Brief `SP/packages/M5.md` (`SP` = `rewrite/spec`); pages `SP/packaging/proof-team.md` (`PT`),
`SP/skills/setup.md`, `SP/config/team.md`; decision D33 (nothing a person reads names `[team]`
before M5 has passed). The third part of `proof-team` (`O7` = `ORDER.md` here, section 4 and THE
ORDER OF THE CUTS): `proof-team-1.md` and `proof-team-2.md` (`P1`, `P2`) built the scenarios, the
run and the leg; **this part** writes the passage of `setup` that offers team use, once the proof
has passed. Subsections 3.1 to 3.7 are numbered once over the three files: the passage is 3.6, as
every other plan cites it. `RT` = `RESOLUTIONS-teamproof.md`: its 2.3 (S1 to S3) and 2.4 are part
of this plan; `O7` holds over both. **Base:** the commit that holds `TP` = `T/team/PASSED`, which
the orchestrating session writes when M5 has passed (one line, the commit it passed on); below it
stand `P2`, the round that built PT-3, `hub-run`'s hunk of `SU` and `co-skills-control-tests`:
all **code**, read there. Planned against `df1669a3`. Paths as `../ORDER.md`; `TT` = `T/team`;
`SU` = `P/skills/setup/SKILL.md`; `DOC` = `next/docs`; `H` = `TT/harness.py`; tests: `p` =
`TT/test_proof_team_passage.py`; `lp` = `T/lint/test_proof_team_passage.py`; `sf` =
`T/lint/test_skills_control_files.py`; `sc` = `U/test_skills_control_commands.py`; `x:t` is
`test_t` of `x`.

## 1. Scope

**1.1 Built by this unit.** The passage of `SU`: step 5's rule by `team.use`, and one fence with
the line a person types; the team clause of the skills' pin; the value words step 5 now names; the
sentences of two spec pages; two tests of its own.

**1.2 Already there** (base). `SU` has no team passage:
`sf::test_no_repo_hint_no_team_passage_no_rewrite` pins that. Step 2 of `SU` runs step 5 on the
condition `unmounted` alone; step 5 shows `init`'s notice word for word. Since PT-3's round,
`S/cmd_init.py::_NOTICE_OFF` is T-JOIN's sentence and holds none of `[team]`, `enabled` and `config
set`. `init`'s reply carries `team.use` (`off`, `on`, `unmeasured`) and `team.label`. `TP` is a
file. `P1`'s `l:not_yet` fails while `SU` names team use and `TP` is absent.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The team page, `DOC/team.md` | `docs-user-3`, cut when this part's builder is done | Its cross test (section 4) |
| The notice without the line | M6: PT-3's round, landed before the proofs' commit | `p:notice` fails on a base that lacks it: the part is not cut there |
| Turning team use on | A person, in their own terminal | `lp:passage` holds "Ask nothing and run nothing for it"; `config set` is in `HUMAN_ONLY` |

**1.4 Ordinary use.** `SU` leads to the one row. No corpus: no rule of this unit reads shell text.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `/vsdd-factory:setup` typed on a clone that joins a project (`unmounted`): `team.use` `off`, `on`, `unmeasured` | The notice, then 3.6's words for that value; with `off`, the one line after step 5; no `config set` call | `lp:passage`, `p:notice`; the orchestrating session's leg S (`O7`) |
| R | `SU` naming `[team]` or `team.enabled` outside the one line; a second line in the fence; the fence under another info string; a pinned sentence reworded | The lint fails | `lp:passage`, `sf`'s pin |

## 2. Files

**New.** `p`; `lp`; `U/proof_team_3_breaks.json`, a row for `p:notice` and one for `lp:passage`.

**Extended,** each a line of `paths.txt` (S1 to S3 of `RT` 2.3).
- `SU` (S1): 3.6, after step 5's last sentence and after step 5. Nothing else in the file: `hub-run`
  changed steps 4 and 7 and the `sh` block, not step 5.
- `sf` (S2): in `test_no_repo_hint_no_team_passage_no_rewrite`, the two team assertions hold for
  every name but `setup`, which has one `text` line `vsdd config set team.enabled true` and no
  `[team]`; the `--repo` assertion stays (D41, answer 16); `PINNED["setup"]` gains 3.6's two
  pinned sentences.
- `sc` (S3): `VALUE_WORDS` gains `"off"`, `"on"`, `"unmeasured"`, `"pr"`, `"required"`, under the
  comment "the values of `team.use` and of the delivery keys, named in step 5". The statement is
  quoted from the base, where `co-skills-control-tests` made the setup keys a fixed list: if
  `VALUE_WORDS` no longer stands there, the five words go into the list that took its place, and
  the builder names the statement in its return.

**Generated.** None by `tools/build.py`. After the edit of `SU` the builder runs `uv run --no-sync
python tools/gen_reference.py` from `next` and commits `DOC/reference/skills.md` if it differs
(`docs-user-1` is on the base). **Shipped bytes (D42):** `SU`, 7,009 bytes at `df1669a3`, gains
0.9 KB; the builder gives the figure on its base.

**Spec files.** `SP/skills/setup.md`: step 5 gains 3.6's rule; "Team use" ends "The passage that
offers team use is step 5's; package M5 added it when the team proof passed". `SP/config/team.md`:
"`setup` shows the line to add, to a person whose clone joins a project with team use off".

**Not touched.** `S/cmd_init.py`; every other skill; `P1`'s and `P2`'s test files (`l:not_yet`
passes unedited once `TP` stands); `DOC/` but the generated page; `TP`, the orchestrating
session's. **Story-path statements changed:** none; `SU` is a typed skill, so the orchestrating
session types it for real from this unit's worktree before it lands (leg S). Test support:
`H.make_team`; no new path is ignored.

## 3. Interfaces this unit provides

**3.6 The passage.** Step 5 of `SU` gains, after its last sentence:

> Then, by `team.use` of that reply. `off`: after the notice, offer team use once: two clones that
> both run the factory on this repository need it; it is on for the whole project or not at all; a
> person turns it on, on the clone that has the project, in their own terminal there, with the line
> below, and then types `/vsdd-factory:status --fix` there, which syncs; every other clone joins at
> its next push. It needs `delivery.mode` `pr`, `delivery.ci` `required`, a remote on a host the
> factory serves, a full clone and no hub: where one is missing, that sync says which. Ask nothing
> and run nothing for it: only a person turns team use on. `on`: say that this clone has joined the
> team, with `team.label`. `unmeasured`: say that the remote's settings could not be read, and offer
> nothing.

and, after step 5, a `text` fence holding the one line `vsdd config set team.enabled true`; no
`[team]` in `SU`. Pinned: "it is on for the whole project or not at all"; "Ask nothing and run
nothing for it: only a person turns team use on."

**Who executes these lines.** `setup` is typed in E3 (script `green`, on the recipe `empty`, which
has no remote and is never `unmounted`) and in E4's runs 1, 2 and 4; run 3 is the person's `vsdd
import`. None of them is typed on a clone whose condition is `unmounted`, the one condition that
runs step 5. The lines that change are step 5's last sentences and the new fence, which those runs
never execute: so the passage makes no run of E3, E4 or M5 again (`O7`, the written exemption),
and leg S is its one real typing.

**Changed promises.** The pin's team clause excepts `setup`'s one line. Callers of the pin by
`grep`: the one test.

## 4. Interfaces this unit needs

**At the base** (read there): 1.2's; `H.make_team(..., team=False)` and a third clone made with
`init=False`; `Clone.vsdd` as a person; `sf`'s `PINNED`; `sc`'s list of value words.

**Seams.** Through real code: `p:notice` runs the real `vsdd init` of the base. **Same wave, one
promise, which `docs-user-3` consumes** (`O7` 6, row 1, in these words): after step 5 of `SU`, a
`text` fence holding the one line `vsdd config set team.enabled true`; no `[team]` in `SU`. The
cross test `X/test_proof_team__docs_user.py` is `docs-user-3`'s: the first `text` fence after step
5 of `SU` equals the one under `## Turning it on` of `DOC/team.md`; it skips only while `TP` is
absent, and with `TP` present a missing fence fails, naming `proof-team` 3.6. Both units turn on
`TP`.

**EARLY CUT.** All code on the base.

| Unit | Needed, by name | Redo if changed |
|---|---|---|
| `hub-run` (5) | Steps 4 and 7 and the `sh` block of `SU` as it leaves them; step 5 unchanged | The anchor "after step 5's last sentence" |
| The round of PT-3 (M6) | `_NOTICE_OFF`: "This state was written on another clone. If both will run the factory, first turn team use on, on the clone that has the project." | `p:notice` |
| `co-skills-control-tests` | The list of value words in `sc` as it leaves it | S3's statement |
| `docs-user-1` | `tools/gen_reference.py`, which every sync runs | The generated page |

**Cut:** when `TP` stands and the builder of `P2` is done; PT-3's round has landed before the
proofs' commit (`O7`).

**One home.** The line has one form and one home, the fence of `SU`; `DOC/team.md` copies it and
the cross test ties the two. The value words: `sc`'s list. The design, in `T/lint/`: through
`CK.design_path` alone. New shared names: none.

**Facts about tools.** Step 2 of `SU` at `df1669a3`: "`unmounted`: 5, 8 to 11" (read). A headless
session at the default permission mode is denied a line it is not allowed (item 7): leg S holds
that no `config set` call was made, from the run's result.

**AS READ** (`RT` 3.1; `RESOLUTIONS.md` 3): `../wave-5/hub-run.md` 2 (steps 4 and 7 change, step 5
does not: checked at 02:25 on 2026-12-02, its 1.2 and 1.4 row 1); `docs-user-3.md` 4 (the fence's
line; `TP`).

## 5. Design decisions

No new decision: the passage's words are `RT` 2.4's, taken from T-JOIN and D33. D7 of `P1` says
when M5 has passed.

**5.1 When it cannot measure, and input it does not expect.** `lp:passage` reads `SU` alone (the
two spec sentences are the builder's read-back, not a test: no test reads `SP/skills/` or
`SP/config/`); a file it cannot read, a step 5 it cannot find, or no fence after step 5 fails the
test with the path and what was sought, never passes. `p:notice`: a reply of `vsdd init` that is no
JSON, or holds no `notice`, fails. A label with a space or a non-ASCII letter (`tëam box`) is shown
as data in the notice's reply (`p:notice` has the case).

**5.2 Kill points and shared state.** None: the unit ships text and tests; nothing is written at
run time.

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** `SU`'s Markdown, in `lp`: the numbered step that
begins `5.`, to the next numbered step; a fence is three backticks with the info string `text`,
to the next three backticks. Closed; nothing is granted on it. No model prose is read.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `D33-30` | 1, K1 ships no passage before the proof: its text held none, but step 5 showed a notice that named `[team]` and the line: built by M6's round PT-3, whose outcome the builder names. 2, the passage after the proof: here, `lp:passage`, `p:notice`. 3, the documents: `docs-user-3`, which records "`D33-30` part 3, the team page: built here" | `left-for-builder`: "Built here: part 2; part 1 by M6 (PT-3); remainder for D2: the team page" (`docs-user-3` is cut After this part, so its part is never built first) |

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `lp:passage` | The two pinned sentences stand in step 5 of `SU`; after step 5 the first `text` fence holds exactly the one line; `SU` holds no `[team]` and `team.enabled` nowhere else; the three values `off`, `on`, `unmeasured` each have their clause. Each first shown on the file, then failing on a copy: the line doubled, the info string `sh`, a sentence reworded, `[team]` added | The fence's line changed; the `[team]` search dropped |
| `p:notice` | A third clone of a `make_team` team, team use off, made with `init=False`: its real `vsdd init` as a person answers a `notice` with "another clone" and none of `[team]`, `enabled`, `config set`; `team.use` is `off`; with team use on, `on` and `team.label` | The token search dropped |
| `sf`'s pin (S2); `sc` (S3) | The pin passes with the passage and fails when another skill gains the line; each value step 5 names is a word of the list | `setup` excepted from the `--repo` assertion too |

The environment: the template's; children run with `-B`; no path of a fixed length.

## 8. Order of work, and what the builder returns

3.6 in `SU`; S2, S3; `lp`, `p`; the two spec pages; the generated page; the breaks table. Once,
through the queue: the unit's line, in which `tests/team` is named by its path, with `sc`,
`tests/lint` and the four story-path files; `tools/check.py static`; `run_breaks.py`. No builder starts a session. Return:
the template's seven items; the bytes of `SU` before and after; S3's statement as the base held
it; `D33-30` in parts.

**Then the orchestrating session** types `setup` for real from this unit's worktree: leg S of
`O7`, THE ORDER OF THE RUNS, under its home rule; the unit lands when the leg has answered yes.
**Open questions:** none.
