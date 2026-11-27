# Wave 3, group "Skills": seam review

Plans reviewed: `skills-control.md` (K1), `skills-authoring.md` (K2), `skills-tools.md` (K3b). Read with
them: `../SHARED-FILES.md`, `../ORDER.md` sections 4 and 6, `ORDER.md` of this wave (its Skills row:
"one frame for every skill file; which commands and workflows each skill starts, and that none starts a
workflow on the model's own judgment (platform item 4); the skills' tool lists against the wall table and
`auto-allow`; the skill files against the lint checks of `lint`"). `paths.txt` of this wave does not exist
yet. Code read at the trunk commit `8e1bbf81`; promises read in `../wave-1/{gate-guard,auto-allow,preview}.md`,
`../wave-2/{status,doctor,lint,rules-order,verdicts-rest,survey-plan,agents-architect,agents-product}.md`,
`../wave-2/LAUNCH-NOTES.md`, and in this wave `rules-bash.md`, `origin-verdict.md`, `survey-build.md`.

Verdict: the three units fit together in files and in code (they ship no product code, write disjoint
paths, and share one additive file by distinct entry names), but they do not yet share one frame, which is
what this group's seam exists to fix. Four majors: the frame (1), the setup skill's dispatch of the
architect (3), and a check that passes without reading (4); one more major-sized duplication is rated minor
(2). Nothing blocks building once the frame is fixed in this wave's `ORDER.md`.

## Findings

### WG3-skills-1 (major): three frames, not one

The Skills row asks for one frame for every skill file. Each plan states its own, each held word for word
by its own tests (`Tf::frame`, `::pinned`; l1, l2, l5; s1, s2). They agree on the frontmatter (keys in the
order `name`, `description`, `argument-hint`, `disable-model-invocation`, then `context` and `agent` for a
fork) and on "no tool list". They differ on everything in the body:

| Point | `skills-control` (3.1) | `skills-authoring` (3.1) | `skills-tools` (3.1) |
|---|---|---|---|
| Argument line | `Arguments as typed: $ARGUMENTS`, only where arguments are read (`decide` and `drive` hold none) | `Arguments: $ARGUMENTS` opens every body | `$ARGUMENTS` once, on line 1 or 2 of every file (`Arguments:`, `Topic:`, `Scope:`) |
| Fences | ` ```sh ` (the session runs), ` ```text ` (only a person runs); `Tf::frame` refuses any other | untagged; command blocks and prompt blocks | "commands stand in one fenced block", untagged |
| Command form | bare `vsdd <words>` | `vsdd -C '<project dir>' <words> ... --json` | bare `vsdd <words> --json` |
| Values | single quotes, reworded so they hold no `'` (N3) | single quotes, `%` as `%25`, `'` as `%27` (C2) | single quotes only when a space or shell character is in it |
| Run rule | F2: "Run each `sh` line as one Bash call that holds that line and nothing else." | C1 (a different sentence, with `<project dir>`) | "Run one line of this block as the whole command of one Bash call, nothing added" |
| Failure | `## If something fails`, F4 | `## If it is refused`, C3 | none; E127 |
| `${CLAUDE_PLUGIN_ROOT}` | used (`decide`'s Read of `drive`; `setup`'s launcher line, item 73) | "No body names ... a plugin path" | forbidden |
| `description` | own wording for `status`, `setup` | the spec file's summary sentence | the spec file's summary sentence |

The `preview` skill of wave 1 (`../wave-1/preview.md` 3.1) is a fourth form: keys ordered `name`,
`description`, `disable-model-invocation`, `argument-hint`; its test 2 forbids `$ARGUMENTS`; it Reads
`${CLAUDE_PLUGIN_ROOT}/skills/preview/guide.md`. Built as planned, two of the three units are rebuilt (files
and pinned-text tests) when the close picks one frame.

**Resolution.** The close fixes one frame in this wave's `ORDER.md` before any of the three is cut (and
the orchestrating session carries it into `rewrite/spec/topics/skill-file.md`, which has no package). Each
unit's lint test holds its own four files to it. Proposed:

- **F-a, frontmatter.** As all three have it. `argument-hint` absent when the skill takes no argument
  (`drive`); `disable-model-invocation: true` absent in `status` only; `description` is the spec file's
  summary sentence, double-quoted when it holds `: ` (a unit that rewords it changes that sentence in its
  spec file, as `skills-control` already edits `status.md` and `setup.md`). The key set is held (L-SKILL
  holds it for every skill); the order is not, so `preview` stays as built.
- **F-b, arguments.** A main-session skill that reads arguments opens its body with `Arguments:
  $ARGUMENTS`. A fork carries `$ARGUMENTS` on its labelled task line (`Topic:`, `Scope:`). `decide` and
  `drive` carry none. (Control's "as typed" goes; tools' "every file" becomes "every file that reads
  arguments".)
- **F-c, blocks.** ` ```sh `: one command the session runs, one Bash call a line. ` ```text `: a line
  only a person runs. ` ```prompt `: a dispatch prompt. No other fence.
- **F-d, command form.** One form for all twelve skills. Recommended: bare `vsdd <words> ...`. Two of the
  three plans use it, and every command finds the root from the session's directory. With no project path
  in the command, a path that holds `'` cannot leave a call without its caller marker, which `driver on`
  and `driver pause` refuse (`status` 3.5). Prompts keep `Project directory: <project dir>.` If the close
  prefers `-C '<project dir>'` (agents' form, gate-guard's `Instead:` line), it holds for all three and
  `skills-control` says what `drive` does with a path holding `'`.
- **F-e, values.** Single quotes, holding no `'`: free text is reworded, and a path holding `'` is said to
  the person and the skill stops. Percent escapes only where the command decodes them (WG3-skills-6).
- **F-f, failure.** One closing section, `## If something fails`, with one sentence set, control's F4
  merged with authoring's C3 and tools' E127: "A command that exits 2 or 127, exits with a code this page
  does not name, or prints no JSON object where `--json` was given, could not run: show what it printed
  and stop. Do not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a
  call, do what its `Instead:` line says."
- **F-g, plugin root.** `${CLAUDE_PLUGIN_ROOT}` only in a `text` line handed to a person (item 73
  substitutes it in a typed skill's body). Never in a prompt or a fork's task, where the agent resolves its
  own. This decides WG3-skills-9.
- **F-h, methods.** As WG3-skills-5 settles.

### WG3-skills-2 (minor): three readers of `SKILL.md`, each named the one home

`skills-control` defines `skill(name)`, `blocks`, `SAMPLES`, `fill(line)`, `as_main`, `row_of` in
`U/test_skills_control_support.py`. `skills-authoring` defines `skill(name)`, `command_lines`,
`prompt_blocks`, `rows`, `fill(line, values)`, `encode`, `frame_problems` in `U/skills_authoring_support.py`,
"offered to skills-control and skills-tools so only one reader exists". `skills-tools` makes `FRAME_KEYS`
in `L/test_skills_tools_files.py` its new shared name, and "the other two skill units must not define a
different one", while control's F1 and authoring's 3.1 each carry their own key list. All three are built
at the same time, so none can import another's module without a cross test. Two functions share the name
`fill` with different signatures. None collides as a file, but this is the duplicate definition that the
template's "One home" list exists to catch.

**Resolution.** Each reader is the unit's own: it is dropped from the "new shared names" of all three, and
authoring's offer and tools' "must not define a different one" are withdrawn. The shared fact is the frame
text of WG3-skills-1 in this wave's `ORDER.md`. A check over every skill at once comes later, as an L-SKILL
clause in `lint-close` (6), and none of the three writes one. If the close wants one reader instead, one unit
holds it and the other two come After it, which costs the group its parallel build. Not recommended.

### WG3-skills-3 (major): `setup` dispatches the architect's `conventions` method without its required inputs

`skills-control` 3.3 step 11(c) dispatches `vsdd-factory:architect` with the task "first line `Method:
conventions.`, then the path of `CLAUDE.md`". The architect's writing methods take the architecture
directory as a required input (`../wave-2/agents-architect.md` 3.2 and 3.3: "For a method that writes, the
architecture directory"; "AD as a required input"), and the agent's rule is "A required input that is
missing means `blocked`, not a substitute" (`agents/architect.md` at the base). So the offer comes back
`blocked` in every real session, and `setup` says why and changes nothing. `Tc::offers` checks only that
the architect lists the method and that its file exists, so no test sees it.

`skills-authoring` dispatches the same method for `author conventions` with the full form: `Method:
conventions.`, `Project directory: <project dir>.`, `Architecture directory: <project
dir>/.factory/specs/architecture`, `Task: ...` and the on-demand sentence.

**Resolution.** `setup`'s prompt takes authoring's 3.4 form: the two head lines, the `Architecture
directory:` line, and `Task: copy the build conventions of <project dir>/CLAUDE.md into conventions.md,
leave CLAUDE.md as it is, and list in your summary each line you copied.`, then authoring's on-demand
sentence. The prompt goes in a ` ```prompt ` block (F-c). `Tf::pinned` holds it, and the builder reads
`methods/conventions.md`'s `## Inputs` against it (authoring's SA-4 rule). A missing input there is a
finding, not an edit.

### WG3-skills-4 (major): the backtick-span reader skips every inline mention after a fenced block

The reader of `` `vsdd ...` `` mentions at the base, `AF.subcommand_problems` (`T/lint/test_agent_files.py`),
collects spans with `` re.findall(r"`([^`]+)`", text) ``. A ` ``` ` fence contributes an odd number of
backticks, so after the first fenced block every inline span is paired with the wrong backtick and is never
read. Run on the base's Python with the text
``A `vsdd a` ```sh\nvsdd b\n``` B `vsdd c` C `vsdd d` ```\nvsdd e\n``` D `vsdd f` E``, it yields `vsdd a`,
the two blocks and the prose between the spans. `vsdd c`, `vsdd d` and `vsdd f` are not read. Every skill
file of the three has a fenced block before most of its inline mentions. So:

- `skills-tools` s4 (`AF.subcommand_problems` empty) passes when the file names an unregistered command
  after its block. Its break, `vsdd obs start --json`, is inside the block and is caught by the
  `dispatch.commands()` check, so the test shows nothing about inline mentions.
- `skills-authoring` l2 ("no quote in a backticked `vsdd` span") and its reader `S` would meet the same
  failure if written the same way.
- `skills-control` `Tf::lint` calls `SL.mention_problems` (L-XREF, `lint` 3.2, D6), whose grammar the
  `lint` plan does not say handles fences (its T15 has no fenced case).

This is a check that passes when it could not measure.

**Resolution.** Each unit's reader drops fenced blocks (a ` ``` ` line to the next) before it collects
inline spans and reads the blocks by their own lines. Each test gets the break "a misspelt `vsdd obs nosuch`
after the block is found". `skills-tools` passes `AF.subcommand_problems` the text with the fences removed,
or does not use it for skill files. A finding for `lint` (owner of `test_agent_files.py` and `SL`) asks that
`subcommand_problems` and `mention_problems` do the same, with that case added to T15.

### WG3-skills-5 (minor): how a skill names a method; L-METHOD's reach clause

`skills-authoring` 3.1 and D3 say a prompt names the method, never its file, and that no body names a
method file. `skills-control`'s `setup` does the same. `skills-tools` D4 does the opposite on purpose: it
writes `methods/research.md` into the body, because L-METHOD's reach clause (`lint` 3.2, switched on with
`complete` by `lint-close`) passes a method only when it is in a row of `tables/step-methods.toml`, belongs
to a story kind's stage agent, or "a `SKILL.md` names `methods/<name>.md`". Six methods are reached only
through the two other units' skills and are in no step row: `decision-record`, `diagram`, `data-model`,
`conventions`, `brief`, `review-diff` (`docs` is a stage agent's). With the plans as written,
`lint-close`'s reach check fails for those six. The spec's own wording (`tables/lint-checks.toml`,
L-METHOD: "a skill names it") would accept the plain method name.

**Resolution.** One rule for the group, in F-h. Either:

- (a) each dispatching skill names the relative file once outside the prompt, in its type or lens table
  (a Method cell `` `decision-record` (`methods/decision-record.md`) ``). This keeps authoring's D3 for the
  prompt itself and satisfies the clause. The close confirms that this is not "the method's path in the
  skill body" that `../wave-2/LAUNCH-NOTES.md` row 6 forbids `skills-tools`.
- (b) a finding for `lint-close`, asking that the reach clause also read `Method: <name>.` and a table's
  Method cells.

(a) is cheaper and needs no later unit.

### WG3-skills-6 (minor): authoring's C2 escapes values that most of its commands never decode

C2 has every value written single-quoted, with `%` as `%25` and `'` as `%27`. At the base only `defer`,
`new` and `idea` call `dispatch.decode_text`. `-C`, `retire`, `validate`, `path`, `render diagram` and
`review prepare` (and, by its plan, `note` in `skills-control`) take their values as typed. So a path or a
project directory holding `%` or `'` reaches the command escaped and is not found. Inside the plan, C2 also
contradicts 5.1, which says a project path holding `'` stays unmarked and "runs after a prompt".
`skills-control` rewords instead (N3), and `skills-tools` has no rule for `'`.

**Resolution.** F-e: escapes only on the free-text options of commands that decode them (`defer add
--title/--target/--source/--severity/--slug`, `new`'s fields), named on those lines. Paths and `-C` are
never escaped. A value that would need `'` is reworded (text) or refused in words (a path). Authoring's c1
keeps its title case, and a case with a path holding `%` is added to c3 or c5.

### WG3-skills-7 (minor): `rules-bash`'s RB-4 lands on `setup`'s attribution offer, unlisted

`rules-bash` (Rules group) 1.3 and section 6 hand K1 RB-4: with `bash-git` at `attribution = "block"`, a
commit whose message carries the platform's trailer is refused until the project's settings clear it.
`doctor`'s M8 is that setting, and `setup` step 11(b) offers it "only on a yes". So a person who says no
gets agents' commits refused later, with nothing in `setup` saying why. `skills-control` does not list RB-4.

**Resolution.** `skills-control` lists RB-4 in section 6 ("built here: the offer and its sentence"), and
step 11(b) says what a no costs: "Without it, a commit whose message carries Claude Code's trailer is
refused by the factory's git rule." It stays an offer, and no code changes.

### WG3-skills-8 (minor): one probe asked three times, with three fallbacks

Q1 of all three plans is the same question: is `$ARGUMENTS` replaced in a typed plugin skill's body, and
(control) in `status` called through the Skill tool, and (tools) in a fork's task? Round 7 shows it only
for plugin `commands/` files. The fallbacks differ: "the arguments are in the person's message" (control),
"what the person typed after the command" (authoring), and turning both forks into main-session skills
(tools). `observe` and `export-pdf` have none.

**Resolution.** One probe for the group, run by the orchestrating session before the first of the three
is cut, with three legs: a typed main-session skill, `status` through the Skill tool, and a typed fork. One
fallback sentence goes in F-b for every main-session skill, and tools' fork fallback stays its own.

### WG3-skills-9 (minor): `decide` Reads a file that `auto-allow` does not approve

`decide`'s pinned body (control 3.4) tells the main session to "read
`${CLAUDE_PLUGIN_ROOT}/skills/drive/SKILL.md` if its steps are no longer in front of you". `auto-allow`'s
`plugin-read` row approves Reads under `methods/`, `templates/` and `assets/` only. `skills-authoring` D1
rests on that very fact to keep each skill one file. So the resume after a compaction stops at a permission
prompt, and an unattended resume stalls. The hook's context (`rules-order` 3.5, the sentence of
`rules/decisions.md` step 5) already says "start the command in `next` with the Workflow tool and
continue".

**Resolution.** The body's last sentence becomes: "Then run `vsdd status --json` and carry on as
`/vsdd-factory:drive` does from its step 2." No Read and no plugin path (F-g). Or keep the Read and say in
the plan and the spec file that it prompts. `Tf::decide` is re-pinned either way.

### WG3-skills-10 (minor): `drive` tells packets from a stale status

The row "`kind` is `human`; `next.args.decisions` lists ids" tells each decision's packet from "`decisions`
of step 2". When that `next` came from a workflow's result, step 2's reply is from before the run, and the
decisions the run opened are not in it. The result's own `decisions` items are `{id, kind, summary}`
(`checkpoint-result.schema.json`) and carry no packet. Route row 19 of `survey-build` and survey-plan's rows
do set `args.decisions`, so the pause itself works.

**Resolution.** In both `human` rows, run `vsdd status --json` again before telling the person, and take
the packets from it. `Tc::drive` gets a case where the human `next` comes from a run's result.

### WG3-skills-11 (minor): After rows and the one promise inside the wave, for the close

Each plan calls the real code of units missing from its row in `../ORDER.md` section 4:

- `skills-control`: `auto-allow`, `agents-architect`, `team-core`, `lint`.
- `skills-authoring`: `survey-plan`, `status`; its section 8 also names `export`, `gate-guard` and
  `walls-read`.
- `skills-tools`: `gate-guard`, `walls-read`, `lint`.

All are of waves 1 and 2, so the cost is only a unit cut too early. Inside the wave there is one need:
`skills-tools` on `skills-authoring` (the `author` types `conventions` and `review-rules`), cross test
`X/test_skills_authoring__skills_tools.py`. It is not yet in this wave's `ORDER.md`.

**Resolution.** The close adds these units to the three After rows in `../ORDER.md` (only that file moves
a unit to After). It lists the promise in this wave's `ORDER.md` section 6, with the signature "the type
table of `skills/author/SKILL.md` holds the rows `conventions` and `review-rules`, agent `architect`,
method `conventions`". It also writes the three line sets the plans give into `paths.txt`.

## Checked and found consistent

- **Workflows.** Only `drive` names the Workflow tool (`Tf::absent`; authoring l4; tools s6). Its call
  holds exactly `{name, args}` with `name` `vsdd-factory:<w>`, which is what `auto-allow`'s `workflow` row
  permits at `core`. `script` and `scriptPath` are refused (item 63). `drive` and `decide` are person-only.
  `status`, the model-visible skill, never starts the next command (N2). No skill of the group starts a
  workflow on the model's judgment (item 4). `origin-verdict` judges no main-session call (`main_session`),
  and `checkpoint brief` is in the `author` group, outside its `RUN_COMMANDS` and its `pipeline` lint.
- **Walls and grants.** Every command the twelve files run is in a group the `[main]` row holds (`read`,
  `author`, `operator` of `walls.toml` at the base): `status`, `status --fix`, `note`, `driver`, `init`,
  `import --dry-run`, `config`, `doctor`, `repos scan` (operator, unregistered: `NOT_BUILT`), `defer`,
  `retire`, `validate`, `path`, `new`, `review prepare`, `checkpoint brief`, `render`, `obs`, `export`.
  None is on `HUMAN_ONLY`, and the person-only lines (`import --auto-allow`, `obs up --adopt`, `decide`)
  are in no `sh` block and no corpus entry. No skill declares a tool list. Every command form the plans
  give passes `caller.is_vsdd_call` at the base, including paths with a space, `é`, `[` and `*`.
  `gate-guard`'s `tool_call` drops a leading `-C <dir>`.
- **Shared files.** The only file two or more of the three touch is `TH/cases/ordinary-commands.toml`,
  which is in the additive list. Entry names are disjoint (`skills-control-<n>`, `skills-authoring-<n>`,
  `skills-tools-1` to `-17`), and none carries a `PERSON_ONLY_FORMS` form. The `rules-bash`,
  `origin-verdict` and `spike-walled` tests that run every entry (as main, an implementer, the adversary)
  meet no git or host call among them. Skill folders, test files and the twelve spec files are disjoint;
  no other unit of the wave writes under `P/skills/` or `rewrite/spec/skills/`. None of the three writes
  `E/` or story-path code.
- **Ledger.** `P3COV-12`, `P3COV-13`, `P9A-3c` (`fixed`), `ORCH-7`, `PR3-1`, `D33-30` (`left-for-builder`)
  in `skills-control`, `P3COV-09` in `skills-tools` and `WB-walls-write-4` in `skills-authoring` (its K2
  share is `walls-write` 1.3's "the skills a route names", which h4 runs): each stated change resolves the
  part it claims. `skills-tools` rejects part 2 of `P3COV-09` (`background: false`) with evidence (item 89,
  typed and through the Skill tool), and the close accepts or reverses that.

## Building order

The three can be built at the same time. They change no shared code, their files are disjoint, the corpus
is additive with distinct names, and the one need among them (WG3-skills-11) is a cross test that first
runs when both units are stacked. None must wait for another of the group. All three wait for the frame
fixed in this wave's `ORDER.md` (WG3-skills-1, 5, 6) and for their After units of waves 1 and 2.
