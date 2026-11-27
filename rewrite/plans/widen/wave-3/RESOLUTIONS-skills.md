# Resolutions of the seam review, wave 3, group "Skills"

The integrating step for `REVIEW-skills.md`, 2026-11-27. One line per finding (section 1), then the frame
the three plans cite (section 2), what the wave's close must carry (section 3), what a probe or a person
must settle (section 4) and what was cut for size (section 5). "Fixed" means the three plans
(`skills-control.md`, `skills-authoring.md`, `skills-tools.md`) now say it, in the same words where two of
them state the same thing. Where a fix also needs a file this step may not write (`../ORDER.md`, this
wave's `ORDER.md` and `paths.txt`, a spec topic with no package, another unit's lint), the line ends
"Close:" and the action is in section 3. Code read at the trunk commit `8e1bbf81`, and run from a
`git archive` of it unpacked outside the repository. Paths as in `../ORDER.md`; `K` = `P/skills`, `AF` =
`T/lint/test_agent_files.py`, `SL` = the lint functions of `../wave-2/lint.md` 3.2. Each plan abbreviates
this file as `RS`, and its section 3.1 says that section 2 here is part of the plan.

Sizes after the corrections, in bytes: `skills-control` 27,976, `skills-authoring` 27,960, `skills-tools`
27,962. Each keeps its eight sections.

## 1. The findings

| Id | Severity | Outcome | What was done |
|---|---|---|---|
| WG3-skills-1 | major | fixed in the plans | One frame, F-a to F-i of section 2. Each plan's 3.1 opens with the same sentence citing it and then says only what is the unit's own. Chosen, from the spec where it speaks: bare `vsdd <words>` with no `-C` (every skill file of `rewrite/spec/skills/` names its commands so; two plans had it); `Arguments: $ARGUMENTS` for a main-session skill and the labelled task line for a fork (`skills/research.md`); the fences `sh`, `text`, `prompt`; single-quoted values that hold no single quote; one closing section, `## If something fails`; `${CLAUDE_PLUGIN_ROOT}` in a `text` line only. `skills-control`: F1 to F5 are gone, "Arguments as typed" became F-b's line, and the descriptions it words (`status`, `setup`, `drive`) go into their spec files' frontmatter blocks. `skills-authoring`: `-C '<project dir>'` left every line, C1 to C3 became F-c, F-e and F-f (C1 is now the one sentence about `defer add`), `## If it is refused` became `## If something fails`, the blocks are tagged. `skills-tools`: the blocks are `sh`, a path is always single-quoted (the two observe lines, the three export lines, M1 and corpus entry 16), E127 became F-f, placeholders are lower-case words. The review's merged failure sentence lost "exits 2": four pages name exit 2 as an answer. Close: items 3 and 5 |
| WG3-skills-2 | minor | fixed | F-i. Each reader is its unit's own and none is a new shared name: `skills-authoring` withdrew its offer of `S`, `skills-tools` its `FRAME_KEYS` and "must not define a different one". The shared fact is section 2. Close: item 5 (the check over every skill, `lint-close`) |
| WG3-skills-3 | major | fixed | `setup` step 11(c) dispatches with the prompt P1, in the on-demand form of F-h, which is `skills-authoring` 3.4's: `Method: conventions.`, `Project directory:`, `Architecture directory: <project dir>/.factory/specs/architecture.`, the `Task:` line of the review, the on-demand sentence. `Tf::pinned` holds it in a `prompt` block (break: its directory line dropped), `Tc::offers` passes main's `Agent` call with it, and a required input of `methods/conventions.md` that P1 lacks is a finding. Both plans take the on-demand sentence from F-h, so it has one text |
| WG3-skills-4 | major | fixed in the plans | F-i: every reader takes the fenced blocks out before it collects spans; the defect was reproduced on the base (section 2, Facts). `skills-control`: `KS.spans`, `Tf::frame` and `Tf::lint` (`SL.mention_problems` is given each body less its blocks). `skills-authoring`: `S.spans`, l2. `skills-tools`: s4 gives `AF.subcommand_problems` each body less its blocks. Each has the break "`vsdd obs nosuch` (authoring: `vsdd defer nosuch`) in backticks after a block". The finding for `lint` is written once, `skills-tools` ST-4. Close: item 5 |
| WG3-skills-5 | minor | fixed, option (a) | F-h: each method a file dispatches or forks to is named once as `` `<name>` (`methods/<name>.md`) ``, with no root, outside every prompt (a fork: on its `Method:` line). `skills-authoring`: the Method cells of both tables and step 7 of `brief` (l3 holds the form); `skills-control`: step 11(c); `skills-tools`: line 1 of both forks, reworded to that form. A prompt still names the method alone. Close: item 6 (the reading of launch-note row 6) |
| WG3-skills-6 | minor | fixed | F-e: percent escapes only on `defer add`'s options, said in that step (C1); no path, and nothing else, is escaped. `skills-authoring` 5.1 no longer lets a call run unmarked: a path holding a single quote is not run. Its c5 gains the case: an existing `notes 100% é.md` given as typed is read, written with `%25` it is "not a file in the project". The review's place for it, c3, cannot show it: `retire` judges the class before it looks for the file |
| WG3-skills-7 | minor | fixed | `skills-control` section 6 lists RB-4, K1's part, as built: step 11(b) stays an offer and says N20, "Without it, a commit whose message carries Claude Code's trailer is refused by the factory's git rule." `Tf::pinned` holds N1 to N20 |
| WG3-skills-8 | minor | fixed in the plans; the probe is the orchestrating session's | One probe with three legs (section 4), before the first of the three units is cut. One fallback sentence for every main-session skill, in F-b; each plan's Q1 points at it. The fork's own fallback and the two legs that need the built files stay in `skills-tools` Q1 |
| WG3-skills-9 | minor | fixed | `decide`'s body reads no file and names no plugin path: after `vsdd driver on` it runs `vsdd status --json` and carries on as `/vsdd-factory:drive` does from its step 3; if those steps are no longer in view it asks the person to type `/vsdd-factory:drive`. D9, the spec sentence for `decide.md`, the flag table and `Tf::decide`, `Tf::absent` follow |
| WG3-skills-10 | minor | fixed | `drive`'s row for a `human` next with ids runs `vsdd status --json` again after the pause and takes the packets from that reply (D7). `Tc::drive` has the case of a decision opened after step 2. The row without ids tells no packet and is unchanged |
| WG3-skills-11 | minor | fixed in the plans | Each plan states its After list and what it asks to be added (section 4 of each). The one need inside the wave is stated twice in the same words, in `skills-tools` (N7) and in `skills-authoring` ("Same wave"). Close: items 1, 2 and 4 |

Beyond the review's list. `skills-authoring`'s support module is `T/unit/test_skills_authoring_support.py`
(was `skills_authoring_support.py`), so that one glob `test_skills_authoring_*` covers the unit.
`skills-control` defines `TL` = `T/lint`, which its header used and did not define.

## 2. The frame the three plans cite

Moved at the planning close of the wave, whole (F-a to F-i and the Facts; F-b now names its probe,
P10-1), to
`ORDER.md` section 10, so that the text is kept once. Where a plan cites "`RS` section 2", or a
frame letter, it means that section.

## 3. Left for the close

1. `../ORDER.md` section 4, the After cells (only that file moves a unit). `skills-control`: add
   `auto-allow`, `agents-architect`, `team-core`, `lint`. `skills-authoring`: add `survey-plan`, `status`,
   `export`, `gate-guard`, `walls-read`. `skills-tools`: add `gate-guard`, `walls-read`, `lint`. All are of
   waves 1 and 2.
2. This wave's `ORDER.md`, section 6: one promise. Provider `skills-authoring`, consumer `skills-tools`:
   "the type table of `skills/author/SKILL.md` holds the rows `conventions` and `review-rules`, agent
   `architect`, method `conventions`". Cross test `next/tests/cross/test_skills_authoring__skills_tools.py`
   (`test_author_types`), written by `skills-tools`. The three units can be built at the same time.
3. This wave's `ORDER.md`: the Skills row points at section 2 here as the frame. If the close would
   rather hold the text there, it moves it and the three plans' `RS` line follows; it is not kept twice.
4. `paths.txt`, wave 3. Own, under `next/`:
   - `skills-control`: `plugins/vsdd-factory/skills/{status,setup,decide,drive}/SKILL.md`;
     `tests/lint/test_skills_control_*.py`; `tests/unit/test_skills_control_*.py`;
     `tests/cross/test_*__skills_control.py` (only if a test moves there at the cut).
   - `skills-authoring`: `plugins/vsdd-factory/skills/{brief,author,review,defer}/SKILL.md`;
     `tests/lint/test_skills_authoring_*.py`; `tests/unit/test_skills_authoring_*.py`;
     `tests/hooks/test_skills_authoring_*.py`.
   - `skills-tools`: `plugins/vsdd-factory/skills/{research,retro,observe,export-pdf}/SKILL.md`;
     `tests/lint/test_skills_tools_*.py`; `tests/hooks/test_skills_tools_*.py`;
     `tests/unit/test_skills_tools_*.py`; `tests/cross/test_skills_authoring__skills_tools.py`.
   - Hunks: each unit its four files of `rewrite/spec/skills/`; all three the additive
     `tests/hooks/cases/ordinary-commands.toml`, entries `skills-control-<n>`, `skills-authoring-<n>`,
     `skills-tools-1` to `-17`.
5. Findings the builders will write, for the ledger. `skills-control` SC-6: `rewrite/spec/topics/skill-file.md`
   has no package; it gains section 2 here as "The frame", and `lint-close` (B6) holds every skill file to
   it in L-SKILL, `preview` brought to it or named as the exception. `skills-tools` ST-4: `lint` (B6) makes
   `AF.subcommand_problems` and `SL.mention_problems` take fenced blocks out, with the case in its T15;
   if `lint` is already cut, the note goes to its launch notes or to `lint-close`. `rules-bash` RB-4:
   K1's part is claimed by `skills-control`.
6. The reading of `../wave-2/LAUNCH-NOTES.md` row 6 ("skills-tools does not write the method's path into
   the skill body") that F-h rests on: the path there is the rooted one, which `agents-analysis` (its
   open question, line 264) would have needed had the agent body's variable not been substituted. F-h
   writes the relative name and no root. If the close reads the note more widely, the other course is the
   review's (b): a finding for `lint-close` that the reach clause also read `Method: <name>.` and table
   cells, and F-h's first sentence goes from the three plans.
7. Not this group's, noticed in passing: `preview` (wave 1) tells the main session to read
   `${CLAUDE_PLUGIN_ROOT}/skills/preview/guide.md`, which `auto-allow`'s `plugin-read` row does not approve
   (the fact behind WG3-skills-9): a prompt each time, for K3a or H6 to settle.
8. `P3COV-09` part 2 (`background: false`) is rejected by `skills-tools` with its evidence (item 89); the
   review leaves it to the close to accept or reverse.

## 4. For a probe or a person

- **The group's probe** (Q1 of each plan; the orchestrating session, before the first of the three units
  is cut). A scratch plugin with three skills. Leg 1: a main-session skill whose body opens `Arguments:
  $ARGUMENTS`, typed with arguments. Leg 2: a model-visible skill of the same body, called by the model
  through the Skill tool with arguments. Leg 3: a `context: fork` skill whose task holds `Topic:
  $ARGUMENTS`, typed with arguments. Seen in the transcript or the hook log: the typed text where the
  variable stood. Round 7 shows this for a plugin's `commands/` files only. Yes on all: F-b stands. No on
  leg 1 or 2: F-b's fallback, in every main-session skill of the three units (for leg 2 alone, in `status`).
  No on leg 3: `skills-tools`' own fallback, both forks become main-session skills that dispatch the
  researcher, a fix round of its 3.1 to 3.3.
- **Probes with built files.** `skills-control` Q2: one real session, `/vsdd-factory:drive` over two
  workflows, a pause, a typed decide and the resume. `skills-tools` Q1 (b) and (c): a forked researcher
  reaches its listed MCP tools, `WebSearch` and `WebFetch`, and its `Write` carries its agent type.
- **The user's.** `skills-control` Q3: `--repo` in `setup`'s hint has no meaning in the design and is
  dropped. `skills-authoring` Q2: may the technical-writer write documentation outside a story worktree
  when `author doc` dispatches it (default: no). `skills-tools` Q2: a superseded report is deleted only on
  the person's word, because a typed fork gives the main session no turn (default: the fork).

## 5. What was cut to stay under 28 KB

Each plan was within 100 bytes of the limit before the corrections, so each addition was paid for in the
same plan. The frame's text lives here once and each plan cites it; the three old frames went. The call
grammar's facts moved to section 2. Continuation lines of lists lost their indentation in all three, and
the tables of 5.1 became prose. `skills-control`: the skeleton lines of `decide` are cited from its spec
file instead of repeated, the left-out row for typed sessions went (Q2 holds it), and repeated clauses in
3.6, 5.4, D7, D9 and the header were shortened. `skills-authoring`: the header cites section 4 for the
promises, the on-demand sentence is cited from F-h, D3 and D4 lost their reasons to section 2.
`skills-tools`: step 6 of `observe` kept only exit 2 (F-f has the rest), the pytest line names the files
by section 2. No skill's content, command line, pinned sentence, test or break was removed; where a test
case moved (the `%` path, from c3 to c5 of `skills-authoring`) it kept its break.
