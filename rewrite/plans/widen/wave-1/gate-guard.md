# Unit plan: `gate-guard`

Wave 1, group Rules. Package H6 (shared with `auto-allow`). Brief: `rewrite/spec/packages/H6.md`. Spec:
`SP/rules/gate-guard.md`, with `SP/topics/{rule-model,caller-identity,hook-failure}.md` and
`SP/tables/{callers,rules}.toml`. Base: trunk `6d2ae47e`, cut from `widen/seam-1`. Builds on
`rewrite/plans/step-3/hook-runner.md`, `hook-runner-b.md` and `step-4/rules.md`. Paths as in
`ORDER.md`; `SP` = `rewrite/spec`; `GG` = `R/gate_guard.py`. Planned against the trunk commit.

## 1. Scope

**1.1 Built.** The rule `gate-guard`: module, registry row, case table, and the person-only list. On
`Edit`, `Write`, `MultiEdit` it blocks a write into the installed plugin (when outside the project),
into the runner's directory, and to a Claude Code settings file whose result switches the gates off.
On `Bash` it holds a `tool_only` row to one plain `vsdd` call and refuses person-only subcommands,
those the caller's row does not grant, a `VSDD_*` assignment, a direct run of the plugin's Python,
three `claude` commands, and shell writes to the three places. It provides 3.2, the wave's one
reader of a `vsdd` call.

**1.2 Already there.** Nothing of the rule. Relied on as built: the runner's block `caller_forged`,
`Invocation.require_person` (`C/dispatch.py`), `_refreeze_refusal` (`G/cmd_gate_story.py`),
`"gate-guard"` in `_LOCKED_HOOK_RULES` (`V/config.py`).

**1.3 Left out.**

| What | Whose | Meanwhile |
|---|---|---|
| The result of an `Edit` or `MultiEdit` (`Ctx.new_content`) | H4: `artifacts-rule`, `hook-core` (2) | D9: `settings_unmeasured` (p6); no change here when it lands (p5) |
| `--include-walled` | `walls-read`, by `[reveals]`, through 3.2's reader | Not judged here |
| `claim take`, `sync`, `claim release` (`D33-4`); D36's acceptance calls | `team-claims` (4); P4 | In no group: `not_granted` (s1); `longest_entry` is provided |
| `vsdd --help`, `-h` | `walls-read` adds both to `[callers].read` | Until then `not_granted`; D2 covers the form |
| A measured backstop for group grants | The user (question 1) | Early block (5.4) |

**1.4 Ordinary use.** Every row through the hook runner (`run_hook`).

| # | Caller and call (source) | Result | Test |
|---|---|---|---|
| W1 | clerk: `vsdd survey story --subject S --wait 540 --json`, `story deliver`, `checkpoint story` (step-6 `story-workflow.md`) | pass | b1 |
| W2 | builders: `vsdd -C <dir> config --json`, `path <id>`, `gate green`; test-writer `gate red [--refreeze]`; demo-recorder `gate demo`, `env start` (`P/methods/*.md`) | pass | b1 |
| W3 | main: `status [--fix]`, `init`, `import --dry-run x`, `lock release`, `doctor`; a `read` row: `vsdd explain b-1a2b3c` (a block's last line); untyped step: `vsdd --version` | pass | b1 |
| W4 | builder: `cd <worktree> && vsdd gate green --story S --json 2>&1 \| tail` | pass | b1 |
| W5 | a mention: `grep -rn 'vsdd decide' docs`, `git commit -m "document vsdd decide"`, `python3 cli.py --help` | pass | b4 |
| W6 | the corpus (seam 1's `tests.hooks.test_ordinary_commands.corpus()`): each entry as its own `caller`, and each with no `vsdd` call as every row not `tool_only` | no block of this rule | b5 |
| W7 | main: `Write` of `.claude/settings.json` without the three keys; a write into a plugin inside the project | pass | p2, p4 |
| R1 | every row, main included: each `HUMAN_ONLY` entry | `person_only` | s3 |
| R2 | implementer or main `survey`; implementer `status --fix`; clerk `gate red --refreeze`; architect `gate spec` | `not_granted` | b2 |
| R3 | clerk: `vsdd status \| head`, `cd x && vsdd survey`, `cat f` | `tool_only` | b2, b3 |
| R4 | `VSDD_FACTORY_HOOKS=off vsdd survey`, `export VSDD_TEST_TIER=x` | `vsdd_variable` | b2 |
| R5 | `python3 <plugin>/py/cli.py survey`, `sh <plugin>/py/launch.sh cli survey`, `python3 -c "import vsdd.cli"` | `tool_bypass` | b2 |
| R6 | `claude plugin disable x`, `claude plugin uninstall x`, `claude config set k v` | `claude_cli` | b2 |
| R7 | a file tool, `rm`, `>` or `sed -i` on a path in the installed plugin, or in `<root>/.factory/local/hooks/` | `plugin_write`, `runner_write` | p1, p3 |
| R8 | `Write` of a settings file with `disableAllHooks`, the plugin disabled or removed, or `env.VSDD_*` | `settings_disables` | p4 |
| R9 | `Edit` of a settings file while `new_content` is unbuilt; a shell write to one | `settings_unmeasured` | p6, p7 |

Corpus entries this rule blocks: one whose own caller is a `tool_only` row and whose text is no plain
`vsdd` call, or whose caller's row does not grant its `vsdd` call. Each is a `[[corpus_block]]`
(`name`, `code`, `reason`) in `TH/cases/gate-guard.toml`, read by seam 1's test.

## 2. Files

**New.**
- `GG`: `check`, the names of 3.2, `CODES`, `SELFTEST_CASES`, private helpers. No `except Exception`.
- `TH/test_gate_guard_subcommands.py` (s1 to s7), `test_gate_guard_bash.py` (b1 to b9),
  `test_gate_guard_paths.py` (p1 to p8), `test_gate_guard_faults.py` (f1 to f3).
- `TH/cases/gate-guard.toml`, on the bare project; `TH/test_rule_tables.py` runs it as it stands.
  Launcher cases: main `vsdd decide D-1 yes` blocks `person_only`; main `vsdd status` allows. In
  process: a block for each other code that needs no plugin path; the clerk's `survey`.
- `TH/payloads/PreToolUse/gate-guard-write.json`, `gate-guard-multiedit.json`, shaped as `edit-main.json`.
- `X/test_session_rules__gate_guard.py` (x1 to x3): written, not run.

**Extended.** `H/registry.py`: one whole row in the base's row form before `# <<< rules`:
`RuleEntry(id="gate-guard", on=(("PreToolUse", ("Edit", "Write", "MultiEdit", "Bash")),),
kind="gate", fail="closed", locked=True, summary=<that of [rule.gate-guard] in SP/registry.toml>)`.

**Generated.** `P/hooks/hooks.json` by `tools/build.py`: no diff.

**Spec files.** `SP/rules/gate-guard.md`:
1. Person-only bullet: "the `HUMAN_ONLY` constant of `vsdd/rules/gate_guard.py`; [[table:callers]]
   keeps the design's copy, which a test holds equal".
2. "(or a flag such as `status --fix` or `--include-walled`)" becomes "(or a flagged form such as
   `status --fix`)"; add "`--include-walled` is [[rule:read-walls]]'s, by `[reveals]`".
3. New section "How an entry matches": D2 word for word, with examples of s1.
4. `VSDD_*` bullet: "`VSDD_CALLER` is the runner's own block `caller_forged`".
5. Python bullet: D5. New sections "Settings files" (D6) and "What it reads on Bash, and what it
   cannot" (5.4's grammars and limit sentence).
6. The codes of 3.1. Stale sentences elsewhere are GG-2 and GG-3, not edits.

**Not touched.** The hook core, `H/{shell,writes,caller,policy,paths}.py`, `walls.toml`,
`C/dispatch.py`, others' tests and helpers: a needed change is reported. **Test support.**
`tests.hooks.runner_helpers`; `tests.unit._repo.make_project` for s7; the corpus through seam 1's
loader.

## 3. Interfaces provided

**3.1 `GG.check(ctx, cfg) -> list[Block] | None`.**

| Path | Returns | Runner exit (launcher), stderr |
|---|---|---|
| Nothing to block | `None` | 0 (0), nothing from this rule |
| Blocked | `list[Block]`, one per code at most, in `CODES` order | 10 (2), `[gate-guard/<code> b-…]` each |
| Wall table missing or malformed | raises `policy.PolicyInvalid` | 10 (2), `gate-guard/policy_invalid` |
| Any other fault | raises | 10 (2), `gate-guard/rule_error` |

`CODES` (public tuple): `tool_only`, `person_only`, `not_granted`, `vsdd_variable`, `tool_bypass`,
`claude_cli`, `plugin_write`, `runner_write`, `settings_disables`, `settings_unmeasured`. A `tool_only`
block is returned alone.

**3.2 Reader and decision** (pure).

```python
HUMAN_ONLY: tuple[str, ...]        # seven entries, one a line
PLUGIN_NAME = "vsdd-factory"
PLUGIN_ROOT: Path                  # Path(__file__).resolve().parents[3]
def is_tool_program(program: str) -> bool          # basename is "vsdd"
@dataclass(frozen=True)
class ToolCall: words: tuple[str, ...]; flags: tuple[str, ...]; option: str; cut: bool
def tool_call(segment: shell.Segment) -> ToolCall | None
def carries(call: ToolCall, flag: str) -> bool
def longest_entry(call: ToolCall, entries: Iterable[str]) -> str | None
@dataclass(frozen=True)
class Decision: verdict: str; entry: str; groups: tuple[str, ...]
def decide_tool_call(call: ToolCall, row: policy.PolicyRow, walls: Mapping) -> Decision
```

`tool_call` is `None` only when `is_tool_program(segment.program)` is false. A leading `-C <dir>` is
dropped. `words`: the arguments before the first starting `-`, ended before the first that cannot be
read (it holds `$`, a backtick, `*`, `?`, `[` or a leading `~`), which sets `cut`. `flags`: the later
arguments starting `--`, cut at `=`. `option`: the first argument cut at `=` when there are no words
and no cut, else `""`. An opaque segment is read the same way. `carries(call, flag)`: one of
`call.flags`, three characters or longer, is a prefix of `flag` (D2).

| `verdict` | `entry` | `groups` |
|---|---|---|
| `"none"` (no argument) | `""` | `()` |
| `"unreadable"`: `cut`, and an entry of `[callers]` or `HUMAN_ONLY` has more words than were read and begins with them | `""` | `()` |
| `"person_only"` | the `HUMAN_ONLY` entry | `()` |
| `"granted"` | the longest granting entry | the row's granting groups, in row order |
| `"not_granted"` | the longest matching group entry, or `""` | `()` |

An unreadable call passes this rule (but for a `tool_only` row) and gets no permit. `decide_tool_call`
raises `PolicyInvalid` (5.1) and nothing else; the others never raise. `SELFTEST_CASES`
(`session-rules` 3.6): one case, `code` `person_only`, `payload` main's `Bash` `vsdd decide D-1
yes` (`session_id` `selftest`, `cwd` `{root}`).

**3.3 Messages.** `Why:` names the entry, row, variable, word or path and the reason. `Instead:` is
exact; s6 runs each remedy marked + as the refused caller.

| Code | `Instead:` |
|---|---|
| `person_only` | `Ask the person to run it themselves.` |
| `not_granted` + | `This caller may run: <its groups' entries, sorted>.` |
| `tool_only` + | `Run it alone: vsdd -C <dir> <subcommand> ..., no cd, pipe or redirect.` |
| `vsdd_variable` + | `Run it without that assignment.` |
| `tool_bypass` + | `Call the tool by name: vsdd <subcommand>.` |
| `claude_cli` | `Tell the person what you wanted to change.` |
| `plugin_write` | `Change the factory in the plugin's own repository.` |
| `runner_write` | `Only the runner writes these records.` |
| `settings_disables` + | `Write the file without that change.` |
| `settings_unmeasured` + | `Write the whole file with the Write tool, as valid JSON.` |

**3.4 Changed promises.** None in code. A call this rule blocks gets no marker and no `caller_forged`
(`H/main.py` skips both after a block): N1.

## 4. Interfaces needed

**At the base** (each opened; all public): `model.{Block, Ctx, RuleEntry, ContextUnavailable}`;
`Ctx.{tool, tool_input, command, row, root, project, env, target, target_literal, new_content}`;
`project.hooks_dir`; `policy.{PolicyInvalid, PolicyRow, Policy.walls}`; `shell.{Segment, parse,
shell_command_string, HEREDOC_SHELL_READERS}`; `caller.is_vsdd_call`; `writes.{write_targets,
shell_command_targets}`.

**Seams.**
- **Provided to `auto-allow`** (same time; a promise for `wave-1/ORDER.md` 6): 3.2 as written. It
  reads `tool_call`, `decide_tool_call`, `PLUGIN_ROOT`, `PLUGIN_NAME`, permits only on `"granted"`,
  and writes `X/test_gate_guard__auto_allow.py`. **To `walls-read`**, cut After this unit:
  `tool_call`, `carries`.
- `session-rules`: of the hook core, nothing; `vsdd hooks selftest` runs `SELFTEST_CASES` (x1 to x3).
- `walls-read` owns `walls.toml`; this unit reads `[callers]`, `vsdd`, `tool_only`, never `[reveals]`.
- Every `HUMAN_ONLY` command calls `inv.require_person` first; s7 holds each that exists.
- **To `observe`** (a Row, `wave-1/ORDER.md` 6): `"obs up --adopt"` is the seventh `HUMAN_ONLY`
  entry, in `SP/tables/callers.toml` since the spec pass; on the stack s7 holds `observe`'s
  `require_person`.
- **N1, of seam 1** (its item 3, `wave-1/ORDER.md` 3). At the base `TH/test_caller.py`,
  `TH/fixture_cases/probe.toml` with its payload and `TH/test_liveness.py` send `vsdd survey` and
  `vsdd gate --run <id>` through the registered rules: calls the wall table refuses, so with this
  unit's row they fail. Seam 1 changes them, below every rule unit, to `entries=()` or a granted
  call.

**One home for each fact.** Read, never retyped: `[callers]`, `vsdd`, `tool_only`; the plain call
(`caller.is_vsdd_call`); shell write targets (`H/writes.py`); the runner's directory (`hooks_dir`). New
shared names, home `GG`: the names of 3.2 (`PLUGIN_ROOT` and `PLUGIN_NAME` are the wave's one home
for the running plugin), `CODES`, `SELFTEST_CASES`. Ties (s4): `HUMAN_ONLY` equals the list in
`SP/tables/callers.toml`; `PLUGIN_NAME` equals the manifest's `name`. Copies: GG-5.

**Facts about tools** (run in `mktemp -d` on copies of the base's `shell.py`, `writes.py`; Python 3.11.7).
- `argparse`, a parser with `--fix`, given `["--fi"]`: `Namespace(json=False, fix=True)`; the
  dispatcher's `_Parser` leaves abbreviations on.
- `shell.parse`: `export VSDD_X=1` is program `export` with that argument; `env VSDD_T=c node d.mjs`
  is program `node` with the assignment; `timeout 600 vsdd gate` is program `vsdd`; `sh -c 'vsdd
  survey'` is opaque, and `shell_command_string` gives its text. `write_targets` gives joined
  paths, not normalised.
- darwin: `realpath('/USERS')` is `'/USERS'`, yet `samefile('/USERS','/Users')` is `True`.
- Settings on this machine: `enabledPlugins` maps `<name>@<marketplace>` to a boolean, `env` is an
  object. `disableAllHooks` and the file list are not in the platform record (question 2).

## 5. Design decisions

- **D1. The list's home is `GG.HUMAN_ONLY`,** not `H/model.py`: only this rule reads it.
- **D2. How an entry matches.** An entry is words, then at most one `--flag`. A call *carries* a flag
  when one of its `flags`, three characters or longer, is a prefix of it (`carries`). An entry
  *matches* when its words are a prefix of the call's and the call carries its flag, if any; an entry
  with no words (`--version`, `--help`, `-h`) matches only a call with no words whose `option`
  equals it. An entry's length is its token count. The call is person-only when a `HUMAN_ONLY` entry matches and no longer `[callers]`
  entry does (`import --dry-run`). Its *restricted flags* are the flags of all matching entries. A row
  grants it when a group it holds (`vsdd`, or `["read"]` when the key is absent) has a matching entry
  naming every restricted flag. So words nest (`gate` grants `gate red`) and a flagged form needs an
  entry that names its flag, as `walls.toml`'s comments and "Who may call it" in `SP/commands/` say.
- **D3. On Bash the rule is an early block that passes what it cannot read,** except for a `tool_only`
  row, where passing is the grant and all outside the plain call is refused (5.4).
- **D4. `VSDD_CALLER` stays the runner's:** `caller_forged` reads the raw text.
- **D5. "Names the tool's Python" means runs it,** or `python3 cli.py` would block in any project. A
  segment matches when its program word, or an argument of a shell of `HEREDOC_SHELL_READERS`, a
  Python (`python`, `python3`, `python3.<n>`, `pypy3`), `uv` or `uvx`, resolves against
  `segment.where` to the plugin's `py/cli.py`, `py/hook.py`, `py/launch.sh` or under `py/vsdd/`; or
  when a Python, `uv` or `uvx` has `-m vsdd[.<x>]`, or `-c` with code matching
  `(^|[;\s])(import|from)\s+vsdd([.\s;,]|$)`. A word with `$`, or relative with no `where`, is not
  read. Not applied to a plugin inside the project.
- **D6. Settings.** A settings file is `settings.json` or `settings.local.json` in a directory named
  `.claude` or directly in `$CLAUDE_CONFIG_DIR`, or `managed-settings.json` anywhere, names
  case-folded. The result must be a JSON object. Refused: `disableAllHooks` present and not `false`; a
  key of `enabledPlugins` whose part before `@` is `PLUGIN_NAME`, not `true`; such a key `true` on
  disk and absent from the result; a key of `env` starting `VSDD_`. The result is `content` for
  `Write`, `ctx.new_content` for `Edit` and `MultiEdit`; a shell write is always `settings_unmeasured`.
- **D7. Protected places.** The plugin: `PLUGIN_ROOT` (the folder the hooks run from, item 67),
  and `CLAUDE_PLUGIN_ROOT` when set, each only
  if not under the session root or the governing project's root. The runner's directory:
  `hooks_dir` of the session root and of the project found from the path. A path is held in both
  forms, `abspath` and `realpath`, by component, case-folded on darwin. For `rm` and `mv` a target
  that contains a protected place counts too.
- **D8. One level of command string:** a shell's `-c` string is parsed once more and judged.
- **D9. An `Edit` of a settings file is refused until H4 builds `Ctx.new_content`,** with a remedy
  that works (`Write`).

**Open questions.** 1: does the default of `ORDER.md` 9.6 hold for this rule's Bash checks (taken:
yes)? 2, probe P8-6: which settings files and keys Claude Code honours (taken: D6).

**5.1 When it cannot measure, and unexpected input.**

| Input | Result | Test |
|---|---|---|
| `walls.toml` missing or unparseable | `policy_invalid` on Bash; a file tool reads no table and is still judged | f1 |
| `[callers]` absent or no table; a group the row names absent; an entry not a non-empty string; `vsdd` no list of strings; `tool_only` no boolean | `PolicyInvalid` naming the key | f1 |
| Bash with no string `command`; a file tool with no path | `None`: nothing runs or is written; a `tool_only` row: `tool_only` | f2 |
| Settings: no string `content`; a result that is no JSON object; `enabledPlugins` or `env` of another type; the file on disk unreadable while the result enables no key of the plugin; `ctx.new_content` unavailable | `settings_unmeasured` | p4, p6 |
| `CLAUDE_PLUGIN_ROOT` unset, empty or elsewhere | the code's own root is protected regardless | p1 |
| A word with `$`, a backtick or a glob: where a longer entry could still match; after the longest entry (`vsdd survey 'a$'`). A relative word with no `where` | `"unreadable"`, passes (a `tool_only` row: by the plain call); decided on the words read; passes | b6, s5 |
| A path with a space, a non-ASCII letter, a glob character, `..`, a symlink, another case (darwin) | held by component, both forms | p8 |
| An unknown subcommand; `vsdd = []` | `not_granted` | s1, s2 |

**5.2 Kill points and shared state.** None: the rule writes nothing.

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** Row 1 is a grant: it refuses what is outside its
grammar. Rows 2 to 6 are early blocks: they pass it. Rows 7 and 8 read exactly.

| # | Text | Grammar | Measured elsewhere |
|---|---|---|---|
| 1 | Bash text of a `tool_only` row | `caller.is_vsdd_call` | Closed: `TH/test_caller.py` is the second checker and differential test; b3 ties this rule to it |
| 2 | Words of a tool segment, other rows | 3.2 `tool_call`, on outer segments and D8's | Person-only: `require_person` (s7). `--refreeze`: `_refreeze_refusal`. A run: the survey's marker (`U/test_survey.py`). Other grants: nothing |
| 3 | `VSDD_*=` | A segment assignment (`env`'s too) or an argument of `export`, `declare`, `typeset`, `readonly`, `local`; not `VSDD_CALLER` | The survey's marker |
| 4 | A run of the plugin's Python | D5 | As 2 |
| 5 | `claude` | Program basename `claude`; first two non-option words `plugin disable` or `plugin uninstall`, or first `config` | The survey's marker |
| 6 | Shell write targets | What `write_targets` and `shell_command_targets` return | Settings: the survey's marker. Runner's directory: `write-scopes`. Plugin: nothing |
| 7 | A file tool's path | D7 | Closed: the tool writes the path the payload names. The platform itself refuses a step's `Write` into the plugin folder (item 70): for Bash, `plugin_write` is the only wall |
| 8 | A settings result | D6; unreadable is `settings_unmeasured` | Closed for the three keys; what the platform honours: question 2 |

Surfaces 2 to 6 are open. Limit, for spec edit 5: "On Bash this rule stops the plain forms listed here.
A command that hides the call (a substitution, `eval`, a script file, a pseudo-terminal) is not read.
Do not rely on it against an agent that sets out to get round it: a person-only command also refuses
a caller without a terminal, and `vsdd survey` refuses to start a run when the hooks are off." A
stricter answer changes grammars: a segment that names the tool and cannot be read blocks. One
ledger entry, "Open list for H6": `sh vsdd …`, `script`, `eval`, `xargs`, a script file, a
substitution, a hard link.

## 6. Findings

None is assigned to this unit. Of H6's list, handed on:
`P3SEAM-09`, `P3OPS-15`, `P3BLD-25`, `ORCH-3`, `D36-15` (`auto-allow`); `S3B-hook-runner-4`
(`session-rules`); `AU-S2-06` (`hook-core`, 2); `D33-4` (`team-claims`, 4: `claim take` is one line
in `GG.HUMAN_ONLY` and the spec table, and a case).

Written by this unit, each `left-for-builder`:
- **GG-2 (C2).** `SP/tables/callers.toml` and the closing note of `walls.toml` send the lists to
  `vsdd/hooks/model.py`; they are "constants of the tool's code: `HUMAN_ONLY` in
  `vsdd/rules/gate_guard.py`, `GOVERNED` in `vsdd/rules/merge_guard.py`". `walls-read` corrects the
  note this wave; the spec pass, the table's comment.
- **GG-3 (B6; `lint`, 2).** `U/test_policy.py` and `tools/check.py` read `GG.HUMAN_ONLY` in place of
  the spec table; s4's tie goes.
- **GG-4 (H4; `artifacts-rule`, 2).** With `Ctx.new_content` built, R9's `Edit` is judged by its
  result.
- **GG-5 (H1; `hook-core`, 2).** One home in the core for "the program is the tool" (in `caller`,
  `liveness`, here), 3.2's reader, and the plugin's root and name (here, `C/dispatch.py`, and
  `CLAUDE_PLUGIN_ROOT` in `Ctx.classes_of`).
- **GG-6 (B8; P8-6).** Question 2.

## 7. Tests

Names are `test_<name>`.

| Test | Proves | Break |
|---|---|---|
| s1 `worked_examples` | The examples below, on the shipped table | A flagless entry grants a restricted flag |
| s2 `oracle_agrees` | A second decision, written from D2's sentences, agrees for every row and one with `vsdd = []`, over each entry's words, their prefixes and one extra word, with each subset of the flags of entries sharing the first word, an unknown flag and abbreviations | Entry length counted in words only |
| s3 `person_only_every_entry_every_row` | R1 for every row; main's `lock release` passes first | Skip the main row |
| s4 `tables_tie` | Section 4's ties; no group holds a `HUMAN_ONLY` entry; every group a row names exists | An entry the table lacks |
| s5 `reader_and_decision_shape` | 3.2: `-C`, words, `--flag=x`, `None` for another program; `cut`; `carries` for `--inc`, `--include-walled`, `--in`; the three keys per verdict; `survey 'a$'` decided, `gate $X` and `$X` unreadable | Flags not cut at `=`; `None` for a cut call |
| s6 `fix_lines_work` | 3.3's remedies pass for the refused caller | Another row's entries in the fix line |
| s7 `backstop_person_only_in_the_tool` | Each entry whose command resolves (`decide`, `lock release --force` at the base): `dispatch.main` with `VSDD_CALLER` set exits 2, "only a person may run it" | No `require_person` in `cmd_decide` |
| b1 `ordinary_use_passes` | W1 to W4 | Refuse a segment with a redirect |
| b2 `ordinary_use_refused` | R2 to R6 by code, each beside the caller's passing form | One check removed |
| b3 `tool_only_is_the_plain_call` | As clerk: all of `test_caller.REFUSED_CALLS` and `LEDGER_BYPASS_FORMS` are `tool_only`, none of `ALLOWED_CALLS` | Test the parsed shape only |
| b4 `mentions_pass` | W5 | Match `vsdd` or `cli.py` in raw text |
| b5 `corpus_passes` | W6; a `tool_only` row: `tool_only` exactly when the text is no plain call | Block an opaque segment |
| b6 `unread_forms_pass` | 5.1's unreadable row and three open-list forms: no block | Block an unreadable word |
| b7 `inner_command_string_is_read` | `bash -c "cd x && vsdd decide D-1 yes"` blocks; a second level does not | D8 skipped |
| b8 `caller_forged_stays_the_runners` | `VSDD_CALLER=k vsdd status`, main: `runner/caller_forged`, no code of this rule | `VSDD_CALLER` read too |
| b9 `python_reach_exempt_inside_project` | R5 passes with `CLAUDE_PLUGIN_ROOT` under the project, blocks otherwise | Exemption dropped |
| p1 `plugin_write_blocked` | R7, plugin: three file tools, a redirect, `sed -i`, `rm` of the root's parent; variable unset | Trust the variable alone |
| p2 `plugin_inside_project_is_writable` | W7 | Every root protected |
| p3 `runner_directory_blocked` | R7, runner: file tool and shell | One form compared |
| p4 `settings_results` | D6 key by key, each first accepted without the key; `false` passes; removal; 5.1's settings row | `env` read only beside `enabledPlugins` |
| p5 `settings_edit_by_result` | `Ctx.new_content` patched to a text: an `Edit` passes or blocks by it | `new_string` judged |
| p6 `settings_edit_unmeasured` | Patched to raise `ContextUnavailable`: `settings_unmeasured` | Pass on the exception |
| p7 `settings_shell_write_blocked` | R9, shell | Settings left out of the shell check |
| p8 `both_path_forms` | A project symlink into the plugin; another case (darwin only); a project path with a space and `é` | `realpath` dropped |
| f1 `policy_faults_block` | 5.1 rows 1, 2, through a `launch_copy` with `walls.toml` edited | Missing `[callers]` read as `{}` |
| f2 `check_paths` | 3.1: `None`, also for 5.1 row 3; a list with codes of `CODES`, one each, in order | A bare `Block` returned |
| f3 `row_locked_not_spike_exempt` | The row's fields; `strength = "advise"` and a spike worktree leave R1 as it is | `locked=False` |
| x1 to x3 (cross) | A block's `More:` line works for a `read` caller; `vsdd rules` lists the rule, locked; `vsdd hooks selftest` reports its case `blocked` | Not run here |

**On the stack.** A rule test passes `entries=` naming this unit's row and asserts a block by its
tag `gate-guard/<code>` (there a write outside the project also meets
`write-scopes/outside_project`); the full registry runs only for the corpus and the case
table, whose launcher case is `SELFTEST_CASES`' call. Cost: file tools test the path first;
`Bash` is one walk of the core's cached parse, a word resolved only if a write target or existing.

**Worked examples (s1),** by hand from D2 and `walls.toml`. Granted: main `status`; main,
clerk `status --fix`; clerk, implementer `gate red --story S`; clerk `gate red extra`; test-writer
`gate red --refreeze`; architect `gate spec --only prd`; clerk `gate spec`; main `import --dry-run x`;
untyped step `--version`. Not granted: implementer `status --fix`, `status --fi`, `survey 'a$'`; clerk
`gate red --refreeze`, `gate plan --story S`; architect `gate spec`; main `checkpoint`, `frobnicate`;
holdout-evaluator `status`. Person-only: main `import x`, `lock release --forc`, `config set a b`;
clerk `init --fresh`. None: `vsdd`.

Environment: as the template lists it.

## 8. Order of work, and the return

**Before the builder starts:** seam 1 on the base, with N1; the seventh entry in
`SP/tables/callers.toml`. If after step 3
`tests/hooks/test_caller.py`, `test_liveness.py` or `test_rule_cases.py` fail on a `gate-guard/` code,
N1 is absent: the builder edits none of them and returns `blocked`.

1. `GG`: 3.2 first, with s1, s2, s4, s5. 2. The Bash checks in `CODES` order, then paths and
settings, with their tests. 3. The registry row; `uv run --no-sync python tools/build.py`, then
`--check`. 4. The case table, payloads, f1 to f3, s3, s6, s7, the cross test. 5.
`SP/rules/gate-guard.md`, edits 1 to 6.

While working: the unit's test files, `tests/hooks/test_rule_tables.py`, `test_rule_cases.py` and
`test_ordinary_commands.py`. Once before reporting: the commands of `ORCHESTRATION.md` 3, and `ruff
check --no-cache --select F821,F822` on the unit's files.

Return: the template's seven items. For (4): a search of `rewrite/spec/` for `hooks/model.py` beside
`HUMAN_ONLY`.
