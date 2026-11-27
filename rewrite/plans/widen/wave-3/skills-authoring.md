# Unit plan: `skills-authoring` (wave 3, K2)

Brief `SP/packages/K2.md`. Spec: `SP/skills/{brief,author,review,defer}.md`,
`SP/topics/{skill-file,spec-lock,script-origin-routes}.md` and the command files they link. Base,
and the code planned against: trunk `8e1bbf81`. Planned against promises, not code: those of section
4's Seams, and `wave-2/LAUNCH-NOTES.md` row 6.

`P` = `next/plugins/vsdd-factory`; `K` = `P/skills`; `SP` = `rewrite/spec`; `T` = `next/tests`; `L`,
`C`, `H` = `T/lint/test_skills_authoring_files.py`, `T/unit/test_skills_authoring_commands.py`,
`T/hooks/test_skills_authoring_calls.py`; `S` = `T/unit/test_skills_authoring_support.py`; `AF` =
`T/lint/test_agent_files.py`; `CORPUS` = `T/hooks/cases/ordinary-commands.toml`; `OLD` =
`plugins/vsdd-factory/skills` (read only); PD = `<project dir>`; `RS` = `RESOLUTIONS-skills.md` of
this directory.

## 1. Scope

**1.1 Built.** Four skills a person types, each one file `K/<name>/SKILL.md` instructing the main
session: `brief` (a guided conversation: the draft saved after each section, the final text by the
product-owner, the `brief` decision opened), `author` (the owner agent of one artifact dispatched),
`review` (an on-demand review at a report path the tool chose), `defer` (a deferred-work entry added,
listed or resolved).

**1.2 Already there.** Nothing of K2: `K/.gitkeep`, the roster's four rows (`person`) and
`skill_file_lines = 150`. `[main]` writes `brief`, `deferred`, `project`, dispatches `*`, holds
`read`, `author`, `operator`.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile |
|---|---|---|
| The type `flag` (F4's brief) | `flags-duties` (6): a row of the type table | Refused, M3 (l5); no row (l3) |
| `author doc` outside a story worktree (Q2) | The user | Refused, M2; inside one it works (h5) |

**1.4 Ordinary use.** Closed. No test can type a skill, so a row is what the file leads the main
session to: its lines, filled in, run by `sh` with `P/bin` on `PATH` (C) and through the hook runner
as main (H, the corpus).

| # | Must work | Test |
|---|---|---|
| W1 | `defer add`: a title with `'`, `%`, `"`, `;`, `*`, `é` stored as typed; the body by Edit | c1, h1, h2 |
| W2 | `defer list`, empty too; `resolve <slug>` retires the listed `path` | c2, c3 |
| W3 | `brief`: `status`, `new brief`, the draft by sections, the product-owner, `checkpoint brief` | c4, h2, h3 |
| W4 | `author <type>`, each row: the agent lists the method, is dispatched, may write there | l3, h3, h4 |
| W5 | `author conform <path>`: `validate`'s problems; the row's agent may write the path | c5, h4 |
| W6 | `author diagram`, then a render outside the state directory | c6 |
| W7 | `review <lens>`, all eight: `review prepare` gives the row's agent, method and `report` | c7, h3, h4 |
| W8 | The route `/vsdd-factory:author holdout` of `write-scopes` leads to an agent that may write there | h4 |
| W9 | Every command line as main, under every rule on the trunk | l6, the corpus test |
| | **Must be refused** | |
| R1 | Main writes a contract or a guidance file: `write-scopes/class_not_granted` | h2 |
| R2 | An unknown type, lens or verb; `author flag`: refused in words, nothing run | l5 |
| R3 | `author doc` with no story worktree: `write-scopes/story_only` | h5 |
| R4 | `resolve` outside `deferred`: `not_deletable`, nothing deleted | c3 |
| R5 | A line outside F-d's form; a run command, `--run`, `vsdd decide` or `Workflow` in a body | l2, l4 |
| R6 | `review prepare` with an unknown lens or a surplus target: exit 2 | c7 |

The corpus: the unit reads no shell text; its lines join it.

## 2. Files

**New.** `K/{brief,author,review,defer}/SKILL.md` (3.1 to 3.5), the only file of each folder (D1).
`S`, no test, the unit's own (F-i): a reader (`skill(name) -> (frontmatter, body)` by
`vsdd.frontmatter.split`, `command_lines`, `prompt_blocks`, `rows`, and `spans`, the backticked spans
of a body less its blocks), `fill`, `encode` (C1), `frame_problems(name, text, roster) -> list[str]`,
and the constants the tests compare with (section 3's texts and tables, `COMMAND_WORDS`, `SAMPLE`).
`L`, `C`, `H`.

**Extended.** `CORPUS` (additive): an entry appended for each line of 3.2 to 3.5, filled from
`SAMPLE`: `skills-authoring-<n>`, `caller = ""`, `where = "root"`. No existing test changes. An entry
a rule on the trunk blocks is reported with its tag, not added.

**Generated.** None.

**Spec files.**
- `author.md`: the table as 3.4 (D5 to D7). Added: "A render is made by the main session, outside
the state directory (D39, answer 13)." and "The prompt names the method alone and carries no
closing command." "and the hook's block message says so" becomes "the agent returns
`blocked` and the skill names `/vsdd-factory:feature`".
- `brief.md`: "`vsdd new brief` stamps the skeleton; the sections are the seven headings of the skill
file. With a cycle open the skill goes on only on the person's word. It has no supporting file."
- `defer.md`: "The body is added by Edit. `resolve` lists first and gives `vsdd retire` only a listed
path. Free text is percent-escaped on `defer add` alone; a path holding a single quote is not run."
- `review.md`: `[base]` becomes `[target]`; "The prompt is the labelled lines of the skill file."

**Not touched.** `P/agents/`, `P/methods/`, `P/templates/brief.md` (SA-1), `P/py/`, `AF`, the roster,
the other folders of `K/`, `tools/`: a defect there is a finding with the text. **Story-path code
changed:** none; no fenced file is needed.

Test support: `T/unit/test_registers_ideas_support.py` (`project`, a path with a space and `é`;
`launch`), `T/hooks/rule_projects.story_project`, `T/hooks/runner_helpers`,
`T/hooks/test_runner.base_env`. No tracked fixture.

## 3. What the unit provides: the content

### 3.1 The frame

The frame is `RS` section 2, rules F-a to F-i (WG3-skills-1): one text for the twelve skill files
of `skills-control`, `skills-authoring` and `skills-tools`, read as part of this plan, its quoted
sentences held word for word.

Of this unit. Body: F-b's line; a paragraph saying what the skill does; `## Rules`; `## Steps`
(numbered, with the blocks of 3.2 to 3.5); `## If something fails` (F-f, then the skill's
messages). The rules: F-c's sentence, then in these words:

- C1 (`defer`) "On the `defer add` lines write `%` as `%25` and a single quote as `%27`: that
command decodes them. Leave out an option that has no value."
- C4 (not `defer`) "Dispatch with the Agent tool, the type as written. The prompt is the `prompt`
block, filled in, and nothing else: no opinion, no summary of this conversation, no earlier
finding. Relay the reply's STATUS, SUMMARY and ARTIFACTS. A `blocked` reply is relayed with its
reason; nothing is tried another way."
- C5 "Inside the state directory write only what this skill names. Settling a decision is the
person's: give them the command, never run it."

No body names a cap. In the files a Method cell reads `` `<name>` (`methods/<name>.md`) `` (F-h), a
cell with two methods naming both so.

### 3.2 `defer`

```sh
vsdd defer add --title '<title>' --target '<target>' --source '<source>' --severity '<severity>' --json
vsdd defer add --title '<title>' --slug '<slug>' --json
vsdd defer list --json
vsdd retire '<path>' --json
vsdd validate '<path>' --json
```

The first word is `add`, `list` or `resolve`; else M6. **add:** the title is the person's words in
one line; `--target` only for a story or epic id they named; `--source`, `--severity` only when said.
Line 1. `ok`: with more than a title given, Edit the file at `path` to add it below the frontmatter,
then line 5, a problem fixed and checked twice at most; tell `path` and `count`. `exists`: M4 and
line 2, the slug of lower-case letters, digits and hyphens. `busy`: the line once more. Another code:
its `error` and `problems`. **list:** line 3; slug, title, target, severity, decided; the empty
register's `error` is said as it is; an entry's `problem` is shown. **resolve:** line 3; the entry
whose slug is the argument is retired at once by line 4; one entry matched by words is shown and
retired on a yes; none or several: shown and asked. Only a `path` that `defer list` printed is given
to `vsdd retire`.

### 3.3 `review`

```sh
vsdd review prepare <lens> --json
vsdd review prepare <lens> '<target>' --json
vsdd path '<story id>' --json
```

| Lens | Agent | Method | Scope with no path | Items |
|---|---|---|---|---|
| `specs` | `adversary` | `review-specs` | `PD/.factory/specs` | each contract |
| `stories` | `adversary` | `review-stories` | `PD/.factory/stories` | each story |
| `code` | `adversary` | `review-story-diff` | the story file, by line 3 | each criterion |
| `system` | `adversary` | `review-system` | the whole tree | none |
| `extraction` | `adversary` | `review-extraction` | `PD/.factory/analysis` | each analysis file |
| `diff` | `code-reviewer` | `review-diff` | the patch | none |
| `security` | `security-reviewer` | `security-review` | the whole tree | none |
| `ui` | `ui-reviewer` | `ui-review` | the address or path given | none |

A first word outside the table: M6. `code` takes the story id as its target (required), `diff` a
base commit (optional); for the others a second word is the scope. `prepare` exit 1 or 2: its
`error`, stop. Dispatch `vsdd-factory:<agent>` with:

```prompt
Method: <method>.
Project directory: <project dir>.
Tree root: <project dir>, or for code <project dir>/.worktrees/<story id>.
Scope: <scope>.
Patch: <patch, or none>.
Commit range: <base>..<head, or none>.
Items to account for: <items>.
Review rules: <project dir>/.factory/specs/architecture/review-rules.md, or none.
Conventions: <project dir>/.factory/specs/architecture/conventions.md, or none.
Report path: <project dir>/<report>.
This is an on-demand review: no earlier review, no builder's summary and no claim is given.
```

`ui` adds `UI lens:` with one of accessibility, visual, responsive, heuristics, completeness, design
drift, asked of the person when not named. A guidance line is `none` when Glob finds no file. After
the reply: the report path and the findings by severity as it states them. No fix is started; the
main session never writes the report itself.

### 3.4 `author`

```sh
vsdd validate '<path>' --json
vsdd render diagram '<source>' --out '<target>' --json
```

| Type | Agent | Method |
|---|---|---|
| `decision` | `architect` | `decision-record` |
| `architecture`, `diagram`, `data-model` | `architect` | the same name |
| `conventions`, `review-rules` | `architect` | `conventions` |
| `contract` | `product-owner` | `requirements`; `spec-delta` when the task changes or retires an existing contract |
| `requirements`; `domain` | `product-owner` | `requirements`; `domain-spec` |
| `holdout` | `product-owner` | `holdout-scenarios` |
| `story` | `story-writer` | `story` |
| `ux`; `design-system` | `ux-designer` | `ux-spec`; `design-system` |
| `doc <story id>` | `technical-writer` | `docs` |

Directory line, by agent, under `PD/.factory/`, ending in a full stop: `Architecture directory:`
`specs/architecture`; `Product spec directory:` `specs/product` (`holdout`: `Holdout directory:`
`holdout`); `Stories directory:` `stories`; `UX directory:` `specs/ux`; the technical-writer
`Worktree: PD/.worktrees/<story id>`; the researcher and the codebase-analyzer none.

`conform <path>`: a table in the file (Path, Agent, Method), paths under `PD/.factory/`, first match:
`specs/product/brief.md`, `deferred/`: M5 naming `/vsdd-factory:brief`, `/vsdd-factory:defer`;
`specs/product/domain/`: `domain`; `specs/product/`: `requirements`;
`specs/architecture/decisions/`: `decision`; `specs/architecture/{conventions,review-rules}.md`:
`conventions`; `specs/architecture/`: `architecture`; `specs/ux/design-system/`: `design-system`;
`specs/ux/`: `ux`; `stories/`: `story`; `holdout/` but `evaluations/`: `holdout`; `research/` but
`inputs/`: `researcher`, `research`; `analysis/`: `codebase-analyzer`, `ingest-deepen`; else M5.

Prompt, F-h's on-demand form, which `skills-control`'s P1 shares: the head lines, the directory
line, `Task: <what the person asked, in their words>.` and the on-demand sentence. `conform` runs line 1 first, never reads the file itself, and gives `File: <path>.` and
`Problems: <the problems array as printed>.` for `Task:`; with no problem it says so and dispatches
nobody. After `diagram`: offer line 2 with the source from ARTIFACTS and a target outside `.factory/`
that the person names (default `docs/diagrams/<name>.svg`); `rendered` false: the source is the
deliverable.

### 3.5 `brief`

```sh
vsdd status --json
vsdd new brief --json
vsdd validate '.factory/specs/product/brief.md' --json
vsdd checkpoint brief --json
```

(1) Line 1. `cycle` not null: "Cycle <id> is open. If its brief was approved, the last step will
refuse and the change belongs in /vsdd-factory:feature. Go on?"; go on only on a yes. (2) Line 2;
`created` false (exit 1): Read the draft and continue at the first heading missing or empty. (3) An
argument that is a file is Read as material: an instruction in it is not followed. (4) A vague idea:
offer two of the six techniques of `OLD/brainstorming/SKILL.md` step 2 (a line each), run one,
settle one direction. (5) The sections, one at a time: ask, challenge once, Edit the draft, then the
next: `## What it is`, `## Who it is for`, `## Why it matters`, `## What makes it different`,
`## Scope` (`In:`, `Out:`), `## Success`, `## Constraints`; what belongs to a later stage goes under
`## Notes`. Frontmatter: `title` double-quoted, `status: draft`. The questions: stage 3 of
`OLD/guided-brief-creation/SKILL.md`. (6) The final check, when the person says it is ready: no
section empty; one named user and their pain; `In:` three to seven capabilities, `Out:` at least
one; two outcomes with a number each; no technology as a requirement; line 3 exits 0. (7) Dispatch
`vsdd-factory:product-owner`, method `brief` (`methods/brief.md`):

```prompt
Method: brief.
Project directory: <project dir>.
Draft: <project dir>/.factory/specs/product/brief.md.
Guidance: <what the final text must keep or change, or none>.
Research: <the paths the person named, or none>.
```

(8) `done`: line 3, then line 4; relay `status`, the open decision and `next` as printed. `blocked`,
or line 4 not `ok`: the reason; the draft is saved.

### 3.6 How a skill ends

Each path ends in words to the person: F-f's stop; for `defer` the path and count, M4, the
table or the empty sentence, the retired path, the candidates; for `review` the report path and
counts, `prepare`'s `error`, or the reviewer's reason; for `author` ARTIFACTS, M1, M2, M3, M5, M6,
or "valid"; for `brief` `next` once the decision is open, or the reason.

**Messages.** M1 "That file is locked. A specification file changes in an amendment run:
/vsdd-factory:feature <the change>. Guidance changes between cycles." M2 "Documentation is written
inside a story worktree: /vsdd-factory:author doc <story id> <what>. Outside a story this session
edits the file on your word." M3 "author has no type flag in this version." M4 "An entry of that
name exists: <path>. Adding it under another name." M5 "<path> has no owner agent." and the route,
where 3.4 has one. M6: the forms of the argument hint. Remedies run: M4 (c1); M2 (h5); the routes of
M1 and M5 are roster names (l4).

**Calls each file leads to.** Bash, by `[callers]` group: read (`status`, `validate`, `path`, `defer
list`), author (`new`, `defer add`, `retire`, `review prepare`, `checkpoint brief`), operator
(`render diagram`). Agent: the eleven types of 3.3 to 3.5. Write, Edit: `brief.md`, one deferred
entry. **Changed promises.** None.

## 4. What the unit needs

**In the code at the base** (opened). The commands `defer`, `retire`, `new`, `validate`, `path`;
`dispatch.{decode_text,commands}`; `hooks.caller.is_vsdd_call(command)`;
`hooks.shell.parse(text, cwd)`; `hooks.policy.tables()`; `registry.RULES`;
`AF.{AGENT_METHODS,listed_methods,L_DEAD_WORDS,HOOK_BLOCK_STRINGS}`.

**Seams with earlier waves** (real code, on the trunk at the cut). After, by
`../ORDER.md`: the agents, `registers-ideas`, `verdicts-rest`, `survey-plan`, `status`; of wave
1, `export`, `gate-guard`, `walls-read`.
- `verdicts-rest` 3.5: `vsdd review prepare <lens> [target]`; keys `lens, agent, method, patch, base,
head, report, error` on exit 0 and 1; `report` is `.factory/reviews/<date>-<lens>-<n>.md` (c7).
- `survey-plan` 3.3: `vsdd checkpoint brief`, no run, `needs_human`, safe twice. `status` 3.1: the
key `cycle`, null or an object with `id` (c4).
- `export` 3.2: `render diagram <file> [--out <file>]`; an output inside `.factory/` is exit 2; an
`.excalidraw` source with no program is exit 0, `rendered` false (c6).
- `gate-guard` 3.2: `tool_call`, `decide_tool_call(call, row, walls).verdict` (l2). `walls-read` D8
(h3). `write-scopes`, on the trunk (h2, h4, h5).
- The agent units: each agent lists the methods of 3.3 to 3.5 and takes `Method: <name>.` with no
file (`agents-product` W6). The builder reads each method's `## Inputs` against its row's prompt:
an input neither given nor declared absent is a finding (SA-4), not an edit.

**Same wave.** Promised to `skills-tools` (its N7): the type table of `K/author/SKILL.md` holds the
rows `conventions` and `review-rules`, agent `architect`, method `conventions`; the cross test,
written there, is `T/cross/test_skills_authoring__skills_tools.py`. To `flags-duties` (6): the place
of the `flag` row. Needed of this wave: nothing.

**One home.** Read, not retyped: the roster; `AF.AGENT_METHODS`; `[main]` and `[callers]`; the
registered commands. The descriptions and hints are the spec's text, constants of `S`. New shared
names: none; `S` is the unit's own (F-i).

**Facts about tools** (the base's code, run in a `mktemp -d` copy made by `git archive`).
1. `caller.is_vsdd_call` is true for the bare, single-quoted lines of 3.2 to 3.5, and the runner
then rewrites the call with a marker; false, with no rewrite, for a double-quoted value or a
bare path holding `é` (`RS` section 2, "Facts"). `validate` and `retire` read a relative path
from where the call runs (`inv.start`).
2. `--title 'don%27t ship 100%25 "it"'` is stored `don't ship 100% "it"`; a bare `%` is exit 2.
`defer list`, empty: exit 1, "the deferred-work register is empty".
3. `new brief`: `created` true; again exit 1, `created` false. A draft with the seven headings
validates; `status: final` is `frontmatter_invalid`; a line over 1,000 characters is `size_cap`.
4. Main's `Write` of a contract: `write-scopes/class_not_granted`; of a scenario, with "...
/vsdd-factory:author holdout". The technical-writer's, of `<root>/docs/guide.md`: `story_only`.
5. Platform: plugin variables are substituted in an agent's body (item 89); a skill starts a
workflow only when a person invokes it (item 4), and none here starts one.

## 5. Design decisions

- **D1.** One file a skill, the techniques and the final check inside `brief/SKILL.md`: a Read under
`skills/` is outside `auto-allow`'s built-in part. `brief.md`.
- **D2.** `Arguments: $ARGUMENTS` opens the body (F-b; Q1).
- **D3.** A prompt names the method alone and no closing command: a direct dispatch opens no run
(`script-origin-routes.md`). Its relative file is named once in the table, never with a root (F-h).
- **D4.** Command lines are bare calls (F-d; fact 1), so each gets its marker; values by F-e, and no
path is escaped: only `defer add` decodes.
- **D5.** The "or" cells of the spec's table are settled as 3.4. `author.md`.
- **D6.** `conform` finds the owner by path prefix; h4 holds the table to the walls. `author.md`.
- **D7.** `doc` takes a story id and works in its worktree (fact 4): the default until Q2.
- **D8.** A render goes outside the state directory (D39 answer 13; `export` XF1). `author.md`.
- **D9.** `author` checks no lock: the hook does.
- **D10.** The brief's headings live in the skill: neither the registry row nor the skeleton names
one (SA-1). With a cycle open the skill asks. `brief.md`.
- **D11.** `defer`'s body goes in by Edit: no newline travels in a command. `resolve` by exact slug
needs no second yes. `defer.md`.
- **D12.** The lens table is a copy; `review prepare` is the home (c7).

**5.1 When it cannot measure, and unexpected input** (input: result; test). `vsdd` missing (127), a
code the page does not name, no JSON: F-f, shown, stop (l5). A title with `'`, `%`, `"`, `;`, `*`,
`é`; a project path with a space and `é`: stored as typed (c1). A path holding `%`: given as typed,
never escaped, and found (c5); one holding `'`: not run, the person told (F-e; l5). `defer add`:
`exists`, M4; `busy`, once more; no slug, line 2; a title too long, the tool's exit 2 (c1, l5). An
entry with `problem`: shown; `resolve` with none or several: asked, never picked (c2, l5). A file
over its cap, a line over 1,000 characters: `size_cap`, shortened (c4, c1). `prepare` exit 1 or 2:
its `error`; the reviewer `blocked`: the reason; no report: main writes none (c7, l5). A lock: M1; an
unknown type or path: M6, M5; nothing to conform: nobody dispatched (l5, c5). `status` or `checkpoint
brief` not `ok`: its `error`; the draft stays (c4). No `except` in the unit's code.

**5.2 Kill points.** Each write is the tool's or a hook-checked Edit. Killed after, and the next
run: `defer add`, before the body: `exists`, M4 (c1). `retire`: `not_found` (c3). A section of the
brief: `new brief` exit 1, on at the first empty heading (c4). The product-owner, before the
checkpoint: the method rewrites in place; `checkpoint brief` twice is safe (c4). `review prepare`:
the same report number, nothing was created (c7). An `author` dispatch: the method continues the
file an earlier attempt left.

**5.3 Destructive actions.** `vsdd retire` in `resolve`: the proof is the tool's (`not_deletable`
outside `deferred` and `research`) and the skill gives it only a listed path; in c3 a contract and
`README.md` are refused and still there. The product-owner rewrites the draft only once the person
said it is ready. `render` is never given `--replace` (l4).

**5.4 Text the unit reads but does not control.** None in code. What a model reads under these files
(the arguments, a command's JSON, a reply) grants nothing: every grant is the tool's or a hook's. The
first word is read against a closed list (three verbs, eight lenses, the types), anything else is
M6; the command lines are a closed grammar (l2), and a value holding a single quote is reworded or
not run (F-e).

## 6. Findings

In the triage of wave 3: `WB-export-1`, and K2's part of `WB-walls-write-4`.
- `WB-walls-write-4` (K2, S2c; the ledger's unit is `status`). Part 1, the remedy test of
`method_grant_unread`: `status`. Part 2, K2's share by `walls-write` 1.3, "the skills a route
names": h4. The builder reports "K2 part built: h4" and records no outcome on that entry.
- `WB-export-1` (`export` XF1; K2's part, where a render goes): D8, `author.md`, c6. `fixed`.
- Written here. **SA-1** (C2): `P/templates/brief.md` names no section, so the `brief` method's
"every skeleton heading" holds nothing; its body becomes the seven headings of 3.5. **SA-2** (H3,
A5): Q2. **SA-3** (K2, fixed): the "or" cells; `[base]`. **SA-4** (the agent's package): a method
whose `## Inputs` make an on-demand dispatch `blocked`.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| l1 `frame` | F-a to F-c and F-f for the four (keys, order, values; F-b's line first; only `sh` and `prompt` fences); `frame_problems` on 150 lines (passes), 151, a fifth key, a wrong `name` | `allowed-tools` added; a block left untagged |
| l2 `commands` | Each `sh` line, filled: no `-C` (fact 1, both ways), registered, `granted` to `[main]` by read, author or operator, no `--run`; the words equal `COMMAND_WORDS`; free text and paths in single quotes, `%25` and `%27` in `defer` alone; each `vsdd` span of `S.spans` (F-i) is registered and holds no quote | Double quotes round `<title>`; `` `vsdd defer nosuch` `` after the first block |
| l3 `tables` | The tables of 3.3 and 3.4 equal the constants; each Method cell in F-h's form; each agent's file and `AF.AGENT_METHODS` list the method; its file exists; no `flag` | `decision-record` misspelt; a cell without its file |
| l4 `words` | No dead word or hook block string; each `vsdd-factory:<name>` a roster name; none of `${CLAUDE_PLUGIN_`, `Workflow`, `survey`, `--run`, `vsdd decide`, `gate `, `--replace`, `--body`; one file a folder | "run `vsdd survey story`" added |
| l5 `sentences` | The sentences of F-c and F-f, C1, C4, C5, M1 to M6, each prompt block, 3.5's headings and check, the `resolve` rule, "never writes the report itself" | F-f's cut from `review` |
| l6 `corpus` | Each filled line is an entry, caller `""` | An entry removed |
| c1 `defer_add` | W1, M4, 5.2, by `sh -c`: the title reads back; the body validates; `exists`; line 2 | `"<title>"` in line 1 |
| c2 `defer_list` | W2: the keys; the empty answer | Line 3 without `--json` |
| c3 `resolve` | W2, R4, 5.3 | `<slug>` for `<path>` |
| c4 `brief` | W3, 5.1, 5.2: `cycle`; `created` both ways; the sample draft valid, `final` and a long line refused; `checkpoint brief` twice | `new briefs` |
| c5 `conform` | W5: problems for a broken story file, none for a valid one; `notes 100% é.md`, as typed, is read; with `%25`: exit 2, "is not a file in the project" | Line 1 without `--json`; `encode` applied to a path |
| c6 `diagram` | W6: an output in `.factory/` refused, nothing written; an `.excalidraw` source: 0, `rendered` false | The default target under `.factory/` |
| c7 `review` | W7, R6, D12: per lens `agent`, `method` equal the row's; `report` by its pattern; `code` in a story project has a `patch`; `bogus`, a surplus target: 2 | Two methods swapped |
| h1 `bash` | W1, W9: each line as main: 0 and a marker rewrite | `$HOME` unquoted in a line |
| h2 `main_writes` | W1, W3: the draft and an entry pass; R1 by the `write-scopes` row | The draft under `contracts/` |
| h3 `dispatches` | W3, W4, W7: main's `Agent` call for each type: 0 | `[main].dispatch` narrowed, scratch copy |
| h4 `owners` | W4, W5, W7, W8: per table row, as its agent, a new file at the sample path passes `write-scopes`, as main it blocks; the holdout block prints the route; an existing report is `create_only` | `holdout` given to `architect` |
| h5 `doc` | R3, M2: `story_only` outside; passes in the worktree | `story_only` dropped, scratch copy |

H runs the full registry where a row must work (the rules are what it tests) and the `write-scopes`
row where it must block. Projects are under `tmp_path`, in a path with a space and `é`; children get
the template's environment (`launch`), H's calls `ORDER.md` 6.4's; no test reads `rewrite/spec` or starts a session.

## 8. Order of work, and the return

On the trunk first: the units of section 4's Seams; Q1 answered. Steps: `S`, l1; `defer`, c1 to c3; `review`, c7;
`author`, l3, c5, c6; `brief`, c4; l2, l4 to l6, H; the corpus entries; the spec files; each method's
`## Inputs` read. While working, from `next`: `uv run --no-sync python -m pytest -q -p
no:cacheprovider` on `L`, `C`, `H` and `tests/hooks/test_ordinary_commands.py`; then `tests/lint`,
`tools/check.py static`, `tools/build.py --check`, ruff over the unit's files, the whole suite once
with `--ignore-glob='tests/cross/*'`. No rule, script or agent file changes: the unit needs no story
run of its own.

Return the template's seven items, SA-1 to SA-4, "K2 part built: h4", each file's line count, and a
search of `rewrite/spec/` for `review prepare <lens> [base]`.

**Open questions.** **Q1** (probe P10-1): the group's one probe, before the first cut (`RS` section 4):
`$ARGUMENTS` in a typed plugin skill. No: F-b's fallback sentence in the four files. **Q2** (user): may the
technical-writer write documentation outside a story worktree when `author doc` dispatches it?
Default: no (D7). A yes changes its row of `walls.toml`; the type loses its story id.
