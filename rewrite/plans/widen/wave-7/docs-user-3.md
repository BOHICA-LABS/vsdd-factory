# Unit plan: `docs-user-3` (wave 7; package D2; the third of the three cuts of `docs-user`)

Brief `rewrite/spec/packages/D2.md`; pages `SP/packaging/documentation.md` (`DS`), `SP/config/team.md`,
`SP/topics/team-use.md`; decision D33 (nothing a person reads names `[team]` before M5 has passed).
The third part of `docs-user` (`O7` = `ORDER.md` here, section 4 and THE ORDER OF THE CUTS):
`docs-user-1.md` and `docs-user-2.md` (`P1`, `P2`) built the generator and the seven pages; **this
part (P3)** writes the team page and turns team use from withheld to shown, once the team proof has
passed. Subsections 3.1 to 3.7, decisions D1 to D8 and the tests' names are numbered once over the
three files. `RS` = `RESOLUTIONS-docs.md`: its R3, R5, R7 and R9 bind here; `O7` holds over both.
**Base:** a join of the built tree of `proof-team-3`, which holds `TP` and the passage of `SU`,
with `P2` below; all **code**, read there. Planned against `df1669a3` and `proof-team-3.md` 3.6.
Paths and names as `P1`: `SP`, `N`, `DOC`, `REF`, `L`, `GR`, `CK`, `SU` =
`P/skills/setup/SKILL.md`, `TP` = `N/tests/team/PASSED`. Tests: `dt` = `L/test_docs_user_team.py`;
`xt` = `X/test_proof_team__docs_user.py`; `P1`'s, unedited: `dp` = `L/test_docs_user_pages.py`,
`gp` = `U/test_gen_reference_pages.py`; `f::t`
is `test_t`.

## 1. Scope

**1.1 Built by this unit.** `DOC/team.md`; `GR.WITHHELD = ()`, with `configuration-keys.md`
generated again; one link line of `getting-started.md`; the line of the map in `N/README.md`;
`DS`'s bullet for the page; the test of the turned state; the cross test with the passage.

**1.2 Already there** (base). `P1`'s `GR` with `WITHHELD = ("team",)` and `dp::team_withheld`, whose
pure function already judges the five rows of `RS` R3; `P2`'s pages. `TP`, one line, the commit
M5 passed on. `SU` with the passage: after step 5, a `text` fence holding the one line `vsdd
config set team.enabled true`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The passage of `SU`; `TP` | `proof-team-3`; the orchestrating session | `xt` skips only while `TP` is absent |
| The lines of `status` and `doctor` on team use | The team units, built | Named on the page only as the tree prints them (`P1`'s `dp::mentions`) |
| A real typing of the offer | The orchestrating session: leg S of `O7` | The page's "Turning it on" is compared with that leg's result (`RS` R5); a difference is a light round |

**1.4 Ordinary use.** The unit reads no shell text: the corpus has no row here.

| # | Must work (the file that leads there); must be refused | Test |
|---|---|---|
| 1 | `docs/team.md`, reached from `getting-started.md` and from the map: the line a person types, as `setup` shows it | `dt::team_page`, `xt` |
| 2 | `configuration-keys.md` holds `## [team]` with its keys; `--check` is clean | `gp::withheld` (`P1`'s), `P1`'s `dr::current` |
| R | A half state: the page without `WITHHELD = ()`, or the reverse; a `[team]` token in a page of `P1`'s 3.5; a `toml` block under "Turning it on"; a fence that differs from `SU`'s | `dp::team_withheld`, `dt::team_page`, `xt` |

## 2. Files

**New.** `DOC/team.md`; `dt`; `xt`; `U/docs_user_3_breaks.json`, rows for `dt::team_page` and `xt`.

**Generated** by `GR`: `REF/configuration-keys.md`, and any other page that differs on this base.

**Extended,** each a line of `paths.txt`.
- `GR`: the one statement `WITHHELD = ()`. Nothing else.
- `DOC/getting-started.md`: one line, a link to `team.md`, at the end of "Set up a project".
- `N/README.md`: the map's line for `docs/team.md` (`docs-contrib`'s DC-F1 hands it over; its
  `tf::map` fails on a `docs/*.md` the map lacks).
- `U/docs_user_1_breaks.json`, `P1`'s table, one row: the break `WITHHELD = ()` of
  `dp::team_withheld` no longer breaks, and becomes `WITHHELD = ("team",)`. No test file of `P1` is
  edited: `dp::team_withheld` already judges the turned state; if `gp::withheld` reads the module's
  constant where it must take a parameter, that one line is a hunk named in the return.

**Spec files.** `DS` gains its bullet (`RS` R9 b): "`docs/team.md` — for a team. Turning team use on,
what is shared and what belongs to one clone, claims and handing work over. Written when the team
proof has passed ([[packaging:proof-team]], [[config:team]])."

**Not touched.** `SU` and every file of `proof-team-3`; `TP`; `P/README.md`; the other pages;
`CK`. **Test support.** The pages on the tree; R3's rule on made states, as `P1` built it.

## 3. Interfaces this unit provides

**3.7 The team page.** `DOC/team.md`, with these `##` headings in order (more may stand): Turning it
on; What is shared and what is one clone's; Claims; Handing work over. Written from
`SP/config/team.md` and `SP/topics/team-use.md` (`RS` R9 a); each sentence states what the tree
does, and a command is named only when `SL.command_names_registered()` holds it (`vsdd claim take`,
`vsdd claim release`, `vsdd sync`). Under `## Turning it on`: who turns it on and where (a person,
on the clone that has the project, in their own terminal), what it needs (`delivery.mode` `pr`,
`delivery.ci` `required`, a remote on a host the factory serves, a full clone, no hub), that every
other clone joins at its next push; then **one `text` fence holding the one line `vsdd config set
team.enabled true`, and no `toml` block**: the form of `proof-team` 3.6.

**The turned state** (`RS` R3), whole: `GR.WITHHELD == ()`; `DOC/team.md` stands with `## Turning it
on`; the map of `N/README.md` has its line; a token (`[team]`, `team.enabled`, `team.min_plugin`)
stands in `DOC/team.md` and `REF/configuration-keys.md` only.

3.1 to 3.6 are `P1`'s and `P2`'s; of them this part changes one constant of 3.2.

## 4. Interfaces this unit needs

**In the code at the base** (read there): `P1`'s names; `SL.command_names_registered()`;
`DL.heading_problems`; `TP`; `SU`.

**Seams.** Through real code: `xt` and `dt::team_page` read the shipped `SU` and the page. **Same
wave, one promise, of `proof-team-3`** (`O7` 6, row 1, in the provider's words): after step 5 of
`SU`, a `text` fence holding the one line `vsdd config set team.enabled true`; no `[team]` in `SU`.
The cross test `xt` is this unit's: the first `text` fence after step 5 of `SU` equals the one
under `## Turning it on` of `DOC/team.md`. It skips, naming `proof-team` 3.6, only while `TP` is
absent; with `TP` present, no such fence after step 5 of `SU` fails, naming `proof-team` 3.6, and
so does a page with none. Both units turn on `TP`.

**EARLY CUT.** All code on the base.

| Unit | Needed, by name | Redone if it differs |
|---|---|---|
| `proof-team-3` | The fence of its 3.6; `TP` | The fence's line |
| `team-claims` (4), `team-handoff` (5) | `vsdd claim take <scope>`; `vsdd claim release <scope>` (`../wave-4/team-claims.md` 1.4; `../wave-5/team-handoff.md` 3.2) | The page's names |
| `docs-contrib` (6) | The map of `N/README.md`, `tf::map` | The line's place |

**The cut:** when `TP` stands and the builder of `proof-team-3` is done, from the join named above
(`O7`).

**One home.** The line: the fence of `SU`; the page copies it and `xt` ties the two. M5 passed:
`TP` is a file. No new shared name.

**AS READ** (Dec 2, 02:25; `RESOLUTIONS.md` 3): `vsdd claim release` is `team-handoff`'s since wave
5's close cut `team-records` in three (`../wave-5/team-handoff.md` 3.2); `vsdd claim take`,
`../wave-4/team-claims.md` 1.4.

## 5. Design decisions

`P1`'s D4, D6 and D7 bind: one fact, `TP`, turns the generator, the page and the passage; the page
is `DOC/team.md` and changes no other page but one link line and the map; no number another file
owns.

**5.1 When it cannot measure, and input it does not expect.** `xt`: `SU` or the page unreadable,
no step 5 found, or a fence that never closes fails with the path and what was sought. `dt::team_page`
on a tree with no `TP`: fails (R3's second row), never skips.

**5.2 Kill points.** None: the unit ships text, one constant and tests.

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** `SU`'s Markdown, in `xt`: the numbered step that
begins `5.`, to the next numbered step; a fence is three backticks with the info string `text`, to
the next three backticks; compared as lines, stripped of the line end only. Closed; nothing is
granted on it.

## 6. Findings

The triage gives this key none. A part of a finding another unit holds, recorded in this unit's
outcome file: **`D33-30`** (`proof-team-3`), part 3, the documents: "`D33-30` part 3, the team
page: built here" (`dt::team_page`, `xt`). With it the finding is whole.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `dt::team_page` | The turned state, whole (3.7): each clause first on the tree, then failing on a made state with one clause undone; the page's headings in order; one `text` fence under "Turning it on", its one line, no `toml` block | The fence's line changed; a `toml` block added |
| `dp::team_withheld` (`P1`'s, unedited) | R3's rows 4 and 5 on the tree: turned passes, a half fails | `WITHHELD = ("team",)` with the page standing |
| `xt` | The seam: the two fences are equal; with `TP` present a missing fence on either side fails; the skip's condition is `TP` alone | The comparison dropped; the skip widened to a missing fence |
| `P1`'s `gp::withheld`, `dr::current`, `dp::mentions`, `::references`, `::links`, `::set` | The section appears; the tree is current; the page's names and links are on the tree; `team.md` is a page due | A dead link on the page |

**The environment:** `P1`'s. The unit's set: the folder `tests/lint`, `P1`'s two files of `U`,
`tools/check.py static`; `xt` first runs on this base, where both units stand.

## 8. Order of work, and what the builder returns

`WITHHELD = ()`, the generator run, the pages committed; `DOC/team.md`; the link line and the
map's line; `DS`'s bullet; `dt::team_page`; `xt`; the breaks table and `P1`'s row; the set and `tests/cross`,
once, through the queue. No builder starts a `claude` session. When leg S of `O7` has run, the
orchestrating session compares "Turning it on" with what the typed `setup` showed; a difference
is a light round before the unit lands.

**The return:** the seven items of the template's section 8, with: the read-back of `DS` and of the
page against `SP/config/team.md` and `SP/topics/team-use.md`; what `--check`, `check.py static`
and the pytest line printed; `D33-30` part 3; the bytes added (none shipped).
