# Unit plan: `auto-allow` (wave 1, group Rules)

Package H6, shared with `gate-guard`. Brief: `rewrite/spec/packages/H6.md`. Spec (`SP` =
`rewrite/spec`): `SP/rules/auto-allow.md` (`SPEC`), `topics/{tool-call-approval,
rule-model,caller-identity,hook-platform-facts}.md`, `config/hooks.md`, `tables/{rules,
command-families}.toml`. Base: trunk `6d2ae47e`, cut from `widen/seam-1`. Builds on `rewrite/plans/step-3/hook-runner*.md` and
`step-4/rules.md`. Paths as `ORDER.md`; `AA` = `R/auto_allow.py`; `W` = a story worktree
`<root>/.worktrees/S-1.02`; `imp` = `vsdd-factory:implementer`.

## 1. Scope

**1.1 Built.** The rule `auto-allow`: one module, its registry row, its tests. It returns `Permit` for
the built-in part and, by `[hooks.rules.auto-allow] scope`, for the `core` rows and for the `extended`
rows an allow-list can decide (3.1, 3.3). Every Bash decision is a match of the whole raw text against
a positive grammar (`ORCH-3`); nothing is approved because nothing dangerous was found.

**1.2 Already there** (at the base). `H/emit.py::finish` honours a Permit only with no `Block` and no
`Advise`, and sends the runner's marker rewrite with `allow` when a Permit stands, else `ask` for
the main session in a prompting mode. `_notices` calls `[hooks.rules.auto-allow]` an unknown rule
while it has no row. `V/config.py` validates the scope; `init --auto-allow` writes it.

**1.3 Left out.** Each gets no permit meanwhile (the prompt); `rows` is 1.4's test.

| Item | To | Test |
|---|---|---|
| Extended: "any Bash command by the spike runner" | Open question 1: no allow-list can decide it | `rows[spike-any]` |
| Extended: `curl`, `wget`, browser to a loopback port of `env start` | `rules-secrets` (2), with its reader of web addresses and a port lookup of G1 (`jobs-rest`): a form in `AA`, the playwright atom | `rows[loopback]` |
| Extended: `WebFetch`, `WebSearch`, the research tools | `rules-secrets` (2): the atoms and the form, which needs `secrets`; meanwhile they start no runner | `inputs::test_ties` |
| Extended: `git-read` beyond `status`, `diff`, `log` | `rules-bash` (3), after the one git reader (`SHARED-FILES.md`): an `AA.GIT` row each | `rows[git-show]` |
| `[[repo]]` command overrides | `hub-state` (4) | `rows[repo-command]` |
| `MultiEdit`, `NotebookEdit` | Nobody: SPEC names `Edit` and `Write`; it states the limit | `rows[multiedit]` |

**1.4 Ordinary use.** Each line is one or more `[[row]]` of `TH/cases/auto-allow.toml`, run by
`TH/test_auto_allow_rows.py::test_row[<id>]` through `hook_main.run` with `entries=`: this unit's
row and, for each id of the row's `judging`, the registered row or a stand-in gate of that id; where
marked L, through `py/launch.sh hook gate` under sh, bash and dash. `test = "pytest -q"`, `lint =
"ruff check ."`. J: the rules the row needs are judging (3.1).

Approved (`permissionDecision: "allow"`, the reason of 3.1):

| Id | Scope | Caller | Call (led to by) |
|---|---|---|---|
| `read-method` L | off | `imp` | `Read <plugin>/methods/tdd.md` (`P/agents/*.md`) |
| `vsdd-agent` | off | `imp` | `vsdd -C <root> config --json`; `vsdd -C <root> gate green --story S-1.02` (`P/methods/tdd.md`) |
| `vsdd-main` | off; core | main | `vsdd status`; `vsdd note x`, `vsdd checkpoint brief` (SPEC) |
| `test` L | core | `imp` | `cd W && pytest -q`; `cd W && pytest -q tests/test_x.py 2>&1 \| tail -20`; under `pro jé/`, `cd '<W>' && pytest -q` (`tdd.md`) |
| `commit` | core, J | `imp` | `git -C W add -A && git -C W commit -m leg5` (probe round 5); `cd W && git commit -m "Add the parser's happy path"` (`P/agents/implementer.md`) |
| `git-read` | core | `imp` | `cd W && git status --short`; `git -C W diff --stat`; `git -C W log --oneline -5 \| head -3` |
| `edit` | core, J | `imp`; product-owner | `Edit W/src/lib.rs`; `Write <root>/.factory/specs/product/prd.md` |
| `workflow` L | core | main | `Workflow {name: "vsdd-factory:story", args: "S-1.02"}` (SPEC) |
| `lint` | extended | `imp` | `cd W && ruff check .` (`tdd.md`) |
| `read-only` | extended, J | `imp` | `cd W && grep -rn 'TODO' src \| head -20`; `ls -la`; `cat src/lib.rs`; `rg -n foo src`; `find . -name '*.py' -type f` (SPEC) |
| `no-notice` | core | session start | no "unknown rules" notice for the key `init --auto-allow` wrote |
| `corpus` | extended | each | every corpus entry (seam 1's `tests.hooks.test_ordinary_commands.corpus()`), as its own caller: exit 0, no `rule.error` of this rule |

No permit (stdout empty unless stated); each row names its `pair`, the approved row it differs from
in one thing (`test_pairs`).

| Id | Calls |
|---|---|
| `scope` | every core row at `off`; every extended row at `core` |
| `cmd-tail` | `pytest -q ; id`, `&& curl x`, `$(id)`, `` `id` ``, `> /tmp/x`, `\| sh`; `sh -c 'pytest -q'`; `eval`, `xargs`, `env`, `X=1` before it; `pytest -qx` |
| `cmd-where` | in `W/src`; in another project's worktree; in an absent directory; `cd W \| pytest -q` |
| `git-forms` | `git commit -m x` at the root; `git push`; `git -c core.pager=x log`; `git diff --output=/tmp/x`; `git diff /etc/passwd /etc/hosts`; `git commit --no-verify -m x`; the adversary (no family); `merge-guard` not judging |
| `edit-forms` | a file of the main checkout; the main session; a link in `W` to outside; `write-scopes` or `gate-guard` not judging; a rule advises; a rule blocks (exit 10) |
| `workflow-forms` | `name` with `scriptPath`; with `script`; `scriptPath` with `resumeFromRunId`; `other:story`; `vsdd-factory:absent`; by an agent |
| `vsdd-forms` | `imp`: `vsdd survey story`; main at `off`: `vsdd note x` (decision `ask`); `vsdd decide x`; `vsdd status \| cat` |
| `read-forms` | `<plugin>/py/cli.py`; `<plugin>/agents/x.md`; a link under `methods/` to outside |
| `ro-forms` | `cat /etc/passwd`; `cat ../../x`; `find . -delete`; `rg --pre cat x`; `secrets` not judging; `grep -rn`, `rg`, `find`, `ls -R` by a row that denies a product class |
| `callers` | the clerk and `workflow-subagent`: `cd W && pytest -q` |
| `bypass` | every form of `TH/test_caller.py::LEDGER_BYPASS_FORMS`, as written and with `vsdd survey` replaced by `pytest -q`, `git status` and `cat` |

## 2. Files

**New.** `AA` (section 3). `TH/cases/auto-allow.toml`: the rows of 1.3 and 1.4 as `[[row]]` tables
(id, scope, caller, call, judging, pair, launcher, and `expect`: `allow`, `none`, `ask` or `block`);
the array is not `case`, so the fenced `test_rule_tables.py` and `test_rule_cases.py`, which know only
block and allow, pass over it. `TH/payloads/PreToolUse/auto-allow-{read,edit,workflow}.json`,
composed from the platform record (`Workflow` keys: items 62, 63), not captured.
`TH/test_auto_allow_{rows,grammar,inputs}.py`. The cross tests `X/test_session_rules__auto_allow.py`,
`X/test_gate_guard__auto_allow.py` and `X/test_walls_write__auto_allow.py`. Every fixture is a
tracked file.

**Extended.** `H/registry.py`, one whole row before `# <<< rules`, in the base's row form:
`RuleEntry(id="auto-allow", on=(("PreToolUse", ("Bash", "Edit", "Write", "Read", "Workflow")),),
kind="advisor", fail="open", summary="Approves the plugin's own routine tool calls at the scope the
project chose (off, core or extended), only when every other rule passes.")`.

No existing test is edited; a fenced test that a new approval fails is reported (`ORCHESTRATION.md`
6.2).

**Generated.** `P/hooks/hooks.json`, by `tools/build.py`: the matcher gains the row's new atoms.

**Spec files.** SPEC, edited with the code:
1. Registration: kind `advisor`. Result: "The runner honours a Permit only when no rule returned
   `Block` or `Advise`. A row that rests on another rule's judgement permits only while that rule
   judges the call at full strength."
2. A new section "How a command is read": 3.2, the leading `cd`, the parse that must agree, and "A
   command outside these forms is not refused: it meets the ordinary permission prompt. To have a
   routine command approved, run it as one of them."
3. Core: edits "by a plugin agent, with `Edit` or `Write`"; the configured-commands bullet becomes D5;
   the git bullet names 3.3's table.
4. Extended: the other configured commands; the read-only bullet as 3.3's tables, with the limit on
   recursive readers; the rows of 1.3, the web tools among them, as "not built", with owners; "with
   `extended` both expect none" becomes "an experiment spike still meets prompts for commands
   outside the forms".
5. Caller marker: "A rewrite grants nothing (item 39), so no static rule matches the prefixed command:
   in `core` every granted `vsdd` call gets a Permit; at `off` the main session's state-changing calls
   ask."

**Not touched.** `H/` but the row; `V/config.py`; `V/policy/`; `R/{gate_guard,write_scopes}.py`;
`TH/{runner_helpers,rule_projects,_helpers}.py`, `TH/fixture_rules/`, `TH/test_caller.py` (imported);
`SP/topics/` (F4 carries the text). Test support: `TH/runner_helpers.py`; the rows test appends
the scope and `[commands]`. `rule_projects.story_project` and `U/_repo.make_project` in the cross
tests.

## 3. Interfaces provided

**3.1 `vsdd.rules.auto_allow.check(ctx, cfg) -> Permit | None`.** `SCOPES = ("off", "core",
"extended")`; a row of scope s applies when the configured scope's index is at least s's. `ROOT` and
`NAME` below are `gate_guard.PLUGIN_ROOT` and `PLUGIN_NAME` (4). One function builds the result:
`_permit(scope, ids)` = `Permit(f"auto-allow ({scope}): {', '.join(ids)}")`. `check` returns `None`
before it reads the call when no row of the configured scope names the tool.

| Row id | Scope | Tools | Permits when |
|---|---|---|---|
| `plugin-read` | off | Read | `ctx.target` (resolved) is under the resolved `ROOT/{methods,templates,assets}` |
| `vsdd` | off | Bash | `caller.is_vsdd_call(ctx.command)` and gate-guard grants it (4); for the main session below `core`, only through the group `read` |
| `edit` | core | Edit, Write | a plugin agent's row; `target_literal` and `target` both lie in a worktree (D4) or under `<root>/.factory`; needs `write-scopes`, `gate-guard` |
| `workflow` | core | Workflow | no `agent_type`, no `agent_id`; the input's keys are within `{"name", "args"}`; `name` is `<NAME>:<w>`, `<w>` matching `[a-z][a-z0-9-]*`, and `ROOT/workflows/<w>.js` is a file |
| the Bash forms | | Bash | 3.2, 3.3: every call of the text is approved |

"Needs": `ctx.judges(id)` is true for each (4). A plugin agent's row: `ctx.row.name` begins
`<NAME>:`. A shell caller (every Bash form but `vsdd`): that or `main`, without `tool_only`.

| Path | `check` | Runner: exit, stdout |
|---|---|---|
| A row permits, no rule spoke | `Permit` | 0; `permissionDecision: "allow"`, the reason, and for a marked `vsdd` call `updatedInput` |
| It permits; a rule advised or blocked | `Permit` | 0, advice only; or 10, stderr only |
| No row; outside the grammar; cannot measure (5.1) | `None` | 0; nothing, or the runner's own decision for a `vsdd` call |
| A policy table does not load; the core has no `Ctx.judges` | `policy.PolicyInvalid` (a `RuntimeError`) leaves, from `ctx.row`; `AttributeError` leaves | 0; `rule.error`, `fail` `open` |

Nothing else leaves `check`, whatever the payload holds (`inputs::test_never_raises`). No message
names a remedy. **Changed promises:** a session start no longer calls `[hooks.rules.auto-allow]`
unknown; `Workflow` now starts the runner.

**3.2 `read_command(text: str) -> tuple[Call, ...] | None`.** `Call(program: str, args: tuple[str,
...], raw: tuple[str, ...], joiner: str, dup: bool)`, frozen: `args` decoded, `raw` as typed, `joiner`
`""`, `"&&"` or `"|"`, `dup` for a closing `2>&1`. `None` for a text outside the grammar or over 8,192
characters; never an exception. The text is tokens separated by spaces or tabs:

```
TOKEN = && | "|" | 2>&1 | BARE | [BARE=]'…' | [BARE=]"…"
BARE  = one or more of A-Za-z0-9_@%+=:,./- , not starting with =
'…'   = no ' and no character below U+0020 or U+007F     (ORCH-2's)
"…"   = none of " $ ` \ ! and no such control character
```

`&&` and `|` separate calls and never stand first, last or together. `2>&1` is only the last token of
a call. A call's first token is a BARE word with no `=`, beginning with a letter, a digit, `_`, `.` or
`/`. Nothing else anywhere.

**3.3 The Bash forms.** For a text that is no plain `vsdd` call: `read_command`; the parse agrees
(D3); a shell caller; an optional leading `cd <one argument not starting with ->` joined by `&&` (a
`cd` elsewhere approves nothing); then each call is approved by the first form that holds, with
`where` the parse's for its segment, or there is no permit:

| Form | Scope | Holds when |
|---|---|---|
| `filter` | core | it follows `\|`: `head`, `tail` or `wc` with options of `READ` and no operand; or `grep` with options of `READ` but `r`, and one operand (none with `-e`) |
| `command` | core: `build`, `test`; extended: the other string keys of `[commands]` but `test_report` | D5 |
| `git` | core | `git [-C <dir>] <sub> …`, `<sub>` in `GIT`, no other word before it; words by `_words`; every operand inside the worktree; the row's `commands` holds `FAMILY[sub]` or `*`; `add` and `commit` need `merge-guard` |
| `read` | extended | the program is in `READ`; words by `_words`; every operand and value inside the worktree; needs `read-walls`, `secrets`; a recursive reader (`rg`, `find`, `grep` with `r`, `ls` with `R`) only for a row whose `read_deny` names no product class (`[_product].precedence`) |

`_words(words, opt) -> (operands, values) | None`, left to right: after `--` all are operands; a word
in `valued` takes the next as its value; a word in `flags`, a `--name=…` with `name=` in `prefixes`,
`-` with letters all in `clusters`, and a whole match of a `numeric` pattern pass; any other word
starting `-` gives `None`; the rest are operands. "Inside the worktree":
`os.path.realpath(os.path.join(where, word))` is the worktree's resolved root or below it.

`Opt(clusters="", valued=(), prefixes=(), numeric=(), flags=())`, written here as `c; v; p; n; f`.
`FAMILY`: `add`, `commit` are `git-commit`; `status`, `diff`, `log` are `git-read`.

```
GIT
add     c Auvn; f --all --update
commit  c aqv; v -m -am; p --message=; f --all --quiet --amend --no-edit --allow-empty
status  c sbz; p --porcelain=; f --short --branch --porcelain -uno -uall
diff    c wbp; n -U\d+; p --unified=; f --stat --name-only --name-status --cached --staged
log     c p; v -n; n -\d+; p --max-count= --format= --pretty= --since= --author= --grep=;
        f --oneline --stat --name-only --name-status --graph --all
READ
ls      c aAlhRtdFSr; f -1 --all
cat     c nbsveEtTA
head, tail  c qv; v -n -c; n -\d+ -n[+-]?\d+; p --lines= --bytes=
wc      c lwcm
grep    c rnilLcvwxEFPohHsqI; v -e -A -B -C -m; n -[ABCm]?\d+; p --color= --include= --exclude=
        --exclude-dir=; f --line-number --ignore-case
rg      c nNilcvwxFoSsuHI; v -e -A -B -C -m -g -t; n -[ABC]\d+; p --color= --glob= --type=;
        f --line-number --ignore-case --files-with-matches --files --hidden --no-ignore
find    v -name -iname -path -type -maxdepth -mindepth -newer -mtime -size; f -print -print0 -prune
        -empty -o -a -not
```

## 4. Interfaces needed

**At the base** (each opened; all public): `model.{Permit, Ctx, RuleEntry}`; `Ctx.{event, tool,
tool_input, cwd, agent_type, agent_id, row, project, target, target_literal, command}`;
`ctx.project.{root, config, policy}`; `config.get("commands")`, `get("component")`; `PolicyRow.{name,
get}`; `policy.PolicyInvalid`; `caller.is_vsdd_call`; `shell.{parse, Segment, Redirect}` (a `2>&1`
parses as `Redirect("2>&", "1")`); `registry.{matches, TOOL_ATOMS}`; `vsdd.project.detect(path)`
(`.root`, `.worktree.kind`, `.worktree.path`).

**Seams** (units built at the same time).
- **`session-rules`, the hook core** (its 3.5): `Ctx.judges(rule_id: str) -> bool`. True only when the rows selected for this call (the runner's selection, or the
  `entries=` given to `run`) hold a row with that id, of kind `gate` and fail `closed`, with
  `_applies(entry, ctx)` true and `_rule_cfg(entry, ctx).strength == "block"`; false for any other
  id and on any exception. `AA` calls `ctx.judges(id)`; on a base without it the call is the
  rule's crash (3.1), never a silent "no". Own tests patch `Ctx.judges` with one fixture built to
  these words. Cross test `X/test_session_rules__auto_allow.py`, on
  `rule_projects.story_project` with `red()`: judging gives `allow`; quarantined, `advise`, fail
  open and kind `advisor` give none; a block, exit 10.
- **`gate-guard`** (its 3.2): `gate_guard.PLUGIN_ROOT: Path`,
  `PLUGIN_NAME: str`; `tool_call(segment) -> ToolCall | None`; `decide_tool_call(call, row, walls)
  -> Decision` with `verdict` (`none`, `unreadable`, `person_only`, `granted`, `not_granted`) and
  `groups`, the row's granting groups. `AA` imports
  `vsdd.rules.gate_guard` by `importlib`; `AA._groups(ctx, segment)` returns `groups` when
  `tool_call` gives a call and its verdict is `granted`, else `()`: `None` and every other verdict
  are no permit. Own tests stand the module in. Cross test
  `X/test_gate_guard__auto_allow.py`: rows `vsdd-agent`, `vsdd-main`, `vsdd-forms`, a call with a
  quoted `$` word, `plugin-read` and `workflow`.
- **`walls-write`**: only the rule id `write-scopes`. `X/test_walls_write__auto_allow.py`, on
  `U/_repo.make_project` (a mounted state directory) with `[paths]`: row `edit`, and `imp` writing
  `prd.md` (exit 10).

**One home for each fact.** Read, never retyped: the plain `vsdd` call (`caller.is_vsdd_call`); a
segment's directory (`shell.parse`); worktrees (`project.detect`); the scope and command keys
(`ctx.project`); granted subcommands and the plugin's root and name (gate-guard); which rule
judges (the hook core). Typed views, tied by `inputs::test_ties`: the argument grammar (ORCH-2's
on every text without `"`, `&`, `|`, `>`, against `caller.is_vsdd_call`; F3); `FAMILY` against
`SP/tables/command-families.toml`; the row's `on` against the first five tools of
`SP/tables/rules.toml`, each an atom of `registry.TOOL_ATOMS`. New shared names, home `AA`:
`check`, `SCOPES`, `read_command`, `Call`, `Opt`, `GIT`, `FAMILY`, `READ`.

**Facts about tools.**
- The grammar means the same in every shell: 300 generated texts of it, run with `-c` under `/bin/sh`, `bash`, `bash --posix`, `dash`, `zsh` and `zsh
  --emulate sh` in a `mktemp -d` directory with stub programs alone on `PATH`: in all 1,800 runs
  exactly the stubs named ran, with the decoded arguments, exit 0, no file created.
- `cd sub | pwd` prints the starting directory in sh, bash, dash and zsh; `true | cd sub && pwd` prints
  `sub` in zsh only; `shell.parse` gives the next segment `sub` (F1). So a `cd` counts only first.
- git 2.50.1, in a repository: `git diff <T>/one <T>/two` prints the diff of two files outside it and
  `--output=<T>/out.txt` writes there.
- `SP/platform.md`: a rewrite with no decision grants nothing and matches no allow rule (item 39);
  `scriptPath` wins over `name` (63); a hook's `allow` holds for Bash and `Workflow` (30, 38).

## 5. Design decisions

- **D1.** Kind `advisor` (`gate` means "can block": the coverage tests want a blocking launcher case of
  each), fail open, not locked, not spike-exempt.
- **D2.** "Every other rule returned nothing" is held by `emit.finish`, and by `ctx.judges` where a
  row's proof is another rule's judgement.
- **D3.** One grammar for all Bash text, and the parse as second gate: `ctx.command` is not opaque and
  has one segment a call with the same `program`, `args` and `joiner`, no assignment, and no redirect
  but a `dup`'s `2>&1`. So `env pytest`, which the parse reads as `pytest`, approves nothing. Beyond
  ORCH-2: the double-quoted literal, `&&`, `|`, `2>&1`, each a fixed token.
- **D4.** "Worktree" is the story or spike worktree that holds the call's `where`: `detect(where)`
  has a `worktree` of that kind and `ctx.project`'s root.
- **D5.** Configured commands (`P3SEAM-09`, `P3OPS-15`): `[commands]` and each `[[component]]`'s. A
  string that reads as one call with no `dup` matches a call with the same program whose `raw` begins
  with its `raw`; `where` is the resolved root of the main checkout or of a worktree. Any other
  non-empty string matches only the whole text, stripped, optionally after `cd <argument> &&`.
- **D6.** Edits: plugin agents only (SPEC: "by an agent"), `Edit` and `Write` only.
- **D7.** `plugin-read` knows the running plugin by the code's own location (item 67), not the
  environment.
- **D8.** Programs are approved by listed words, never by words to refuse; every other word must lie
  inside the worktree, so the rule need not know which words are paths. `GIT` is an allow-list over
  this rule's own token grammar, not a second reader of git's meaning (`SHARED-FILES.md`):
  `merge-guard` still judges every call.
- **D9.** A permit is not logged: `tables/event-types.toml` has no type for one.

**5.1 When it cannot measure; unexpected input.** Each: no permit; tests in `inputs` (7) unless named.

| Case | Logged | Test |
|---|---|---|
| `factory.toml` invalid; the rule's table faulty; a scope outside `SCOPES` | `config.invalid`, by the core | `test_config` |
| A policy table missing | `rule.error` (the one exception that leaves) | `test_policy` |
| `command`, `file_path`, `name` absent or no string; `tool_input` no object; a text over the cap | nothing | `test_never_raises` |
| `where` empty, absent or in another project; `ROOT/workflows` absent | nothing | `rows[cmd-where]`, `rows[workflow-forms]` |
| gate-guard's module absent (`ImportError`, the one handler); `Ctx.judges` absent at a row that needs it | nothing; `rule.error` | `test_absent_providers` |
| An empty configured command; no `[commands]`; one with `é` or a glob (exact text only) | nothing | `test_examples` |
| An operand with `..`, a link out of the worktree, an absolute path outside; a path with a space and `é` | nothing | `test_examples`, `rows[ro-forms]`, `rows[test]` |

**5.2 Kill points and shared state.** None: the rule writes nothing.

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** All are grants: what is not read gets no permit.

| Surface | Grammar | Tests |
|---|---|---|
| Bash text; configured strings | 3.2 (a configured string: else exact); closed | `grammar::test_checker` (a second reader written from SPEC, differential over generated texts), `test_shells`, `test_bypass`, `test_examples` |
| Words of git and the eight programs | 3.3; closed | `rows`, `inputs::test_words` |
| Paths; `Workflow` input | resolved containment; the key set | `rows[*-forms]` |
| `vsdd` arguments | gate-guard's reader | its plan; the cross test |

Known forms outside the grammar, one ledger entry (`AA-1`, H6), not code: a here-document or
multi-line commit message; `~` in a bare word (`HEAD~1`); `;`, `||`, a redirect to a file; an
assignment before a command; `python3 -c`; an operand beginning `/`; `cd` into a subdirectory.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `ORCH-3` | 1 allow-list on the raw text: 3.2, 3.3, D5 (`rows`, `test_checker`). 2 stated in SPEC: edit 2. 3 the ledger's bypass forms: `test_bypass` | `fixed` |
| `P3OPS-15` | 1 one call and plain arguments: built, with three fixed tokens the finding did not foresee (D3). 2 never an opaque command: D3 (`test_parse_agrees`). 3 cases: `rows[cmd-tail]` | `fixed` |
| `P3SEAM-09` | 1 core is `build` and `test`, component keys too: D5 (`rows[scope]`, `test_examples`). 2 the others in extended: `rows[lint]`. 3 SPEC edit 3. The alternative is not taken | `fixed`; F5 |
| `P3BLD-25` | 1 the probe: answered, item 39. 2 a Permit for every granted `vsdd` call, beside the runner's `updatedInput`: `rows[vsdd-main]`. 3 SPEC edit 5 | `fixed` |
| `D36-15` | The four cases: `rows[workflow]`, `rows[workflow-forms]` (round 7's inline scripts carried the requested name: refused) | `fixed` |

Not planned here: `AU-S2-06`, `D33-4`, `S3B-hook-runner-4`. Written by this plan:
- **F1 (H5, `rules-order`).** `shell.parse` gives a segment after `cd X |` the directory `X`; no shell
  does. Fix: a `cd` in a pipeline changes no later segment.
- **F2, F3 (H1, `hook-core`).** `caller.MARKER_SCHEMA` names `<plugin>/py/schemas/…`, which does not
  exist. Publish ORCH-2's argument pattern in `H/caller.py`; `AA` then imports it.
- **F4 (`SP/topics/tool-call-approval.md`; E1, `e2e-smoke`).** "with `extended` both expect none"
  becomes SPEC edit 4's sentence.
- **F5 (K1, `skills-control`).** `setup` says: `core` approves the build and test commands, `extended`
  the others too.

## 7. Tests

`rows` = `TH/test_auto_allow_rows.py`, `grammar` = `…_grammar.py`, `inputs` = `…_inputs.py`.

| Test | Proves | Break |
|---|---|---|
| `rows::test_row[<id>]` | 1.3, 1.4, the runner paths of 3.1, D36-15 | Drop the row's condition: a `needs`, the scope, `-C` only, the key set, containment |
| `rows::test_pairs`, `test_closed` | Each refusal has its approved pair; the table's ids are this plan's | Remove a `pair` |
| `grammar::test_paths` | 3.2: every return shape, the cap, never raises | Allow `2>&1` mid-call |
| `grammar::test_checker` | 5.4: the second reader agrees on every one- and two-character change of 12 base texts | Add `~` to BARE; allow `;` |
| `grammar::test_shells` | The first fact of 4, 40 texts, bounded 120 s | Allow `$` inside `"…"` |
| `grammar::test_bypass` | `ORCH-3` part 3 | Skip the text match when the parse is plain |
| `grammar::test_parse_agrees` | D3, with `shell.parse` patched to differ | Drop the comparison |
| `inputs::test_examples` | By hand from SPEC: the nine pairs of scope and row scope; `pytest -q` exact, an argument more, a token short, `pytest -qx`; an empty and an absent command; a non-plain string exact and a word more; a component's `test`; operands `src`, `.`, `..`, absolute inside, a link out | Compare scopes by name; `startswith` on the text |
| `inputs::test_words` | `_words` on each table: a listed word, an unlisted one, a value missing | Pass unknown `-` words |
| `inputs::test_config`, `test_policy`, `test_never_raises`, `test_absent_providers` | 5.1 | Default the scope to `core`; catch `Exception` |
| `inputs::test_ties`, `test_corpus` | The ties of 4, the row's kind, fail and atoms; `corpus` of 1.4, by seam 1's loader | Rename a family; raise in `check` |
| `X/…` (three) | The seams of 4 | not run here |

On the stack: an own test names its rows through `entries=`, never the whole registry (there
`write-scopes` wants `[paths]` and a mounted state directory, `tests-first` red evidence: the cross
tests' fixtures). Environment: projects under `tmp_path`; the copy of `launch_copy` holds `workflows/story.js` and the
stand-in; children get a closed stdin and an explicit environment (`LC_ALL=C`, `HOME` and
`VSDD_EVENTS_DIR` under `tmp_path`); paths are compared resolved.

## 8. Order of work and the return

Before the start: seam 1 below; `wave-1/ORDER.md` 6 holds the three promises of section 4.
1. `read_command` and `grammar`. 2. `Opt`, the tables, the forms, the tool rows, `check`. 3. The
registry row, `tools/build.py`, `--check`. 4. The case table, the payloads, `rows`, `inputs`. 5. SPEC.
6. The cross tests, written, not run. While working: `uv run --no-sync python -m pytest -q
tests/hooks/test_auto_allow_*.py`; before reporting, `ORCHESTRATION.md` 3's commands, once.

The return: the template's seven items. In (7): the three cross tests; any use of `judges` or of
gate-guard's 3.2 other than section 4's.

**Open questions.** 1. (User.) Extended promises approval of any Bash command of a spike runner in its
spike worktree; an allow-list cannot read "every path" of an arbitrary command. Default: not built.
2. (User.) Should `core` also approve `lint` and
`format_check`? Default: no, as `P3SEAM-09` reads D4. 3. (Probe P8-7.) In the default mode, is a hook's `allow` honoured for `Edit`, `Write`, a `Read`
outside the project, and a Bash call of parts joined by `&&` and `|`?
