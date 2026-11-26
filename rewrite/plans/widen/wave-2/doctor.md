# Unit plan: `doctor` (wave 2, package T1)

Brief `rewrite/spec/packages/T1.md`. Spec (`SP` = `rewrite/spec`): `commands/doctor.md`,
`packaging/{sandbox-needs,terminal-shim}.md`. **Base:** trunk `f8db295b` with seam 1 (`49c010cb`).
**Planned against** (After, not yet code): `../wave-1/session-rules.md`
3.4, `init-detect.md` 3.1 to 3.3, `export.md` 3.3, `gate-guard.md` W3; `delivery-pr.md` 3.4 to 3.6
and `team-core.md` 3.3 as their seam reviews correct them. Paths as `../ORDER.md`; `DR` =
`V/doctor`; `HM` = `D/host.py`; `DD` = `next/tests/doubles/gh`. Tests `tt`, `tc`, `tm`, `tp`, `ts`,
`td`, `tsh`: `U/test_doctor_{table,cli,machine,project,sandbox,delivery,shim}.py`; `th`:
`TH/test_doctor_hooks.py`.

## 1. Scope

**1.1 Built.** `vsdd doctor [--json]`: a table of checks over the machine, the project, the eight
sandbox needs, hook liveness, the gates' selftest and delivery (in `pr` mode the two branches'
protection, through `HM`); `--install-shim` and the shim; the row form later units add to.

**1.2 Already there.** Nothing of T1; `doctor` is in `[callers].operator` of `walls.toml`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| Every team line (`D33-22`, T1's part too) | `team-sync` (3), rows of `team` | `[team] enabled = true`: a line `team.pending`, unmeasured. `tp:team` |
| O-INSTALL's row, module and eight cases; O-REPORT (`D36-14`, section 6) | `origin-manifest` (2), else `origin-report` (4); never this unit | No manifest exists |
| A hub's repositories | `hub-state` (4), a row | `project.layout = "hub"`: a line `delivery.hub`, unmeasured, no call. `td:lines` |

**1.4 Ordinary use.** No shell text is read: no corpus row.

| # | Must work (source) | Test |
|---|---|---|
| 1 | `vsdd doctor` alone, by the main session's Bash tool (`SP/skills/setup.md` 4) | `th:live`, `tc:paths` |
| 2 | In any of the five conditions; an invalid `factory.toml`; a path with a space and `é` | `tp:conditions` |
| 3 | In a terminal, by the shim; `--json`; `--install-shim`, twice (`setup` 6) | `th:no_marker`, `tsh:runs`, `tc:paths`, `tsh:install` |
| 4 | `pr` mode: a line a branch. `local` mode: no call | `td:lines` |
| R1 | Exit 2: an unknown option; `--install-shim` over a file the plugin did not write | `tc:paths`, `tsh:install` |
| R2 | fail, exit 1: no marker off a terminal; a sandbox need; a gate's case not blocking | `th:no_marker`, `ts:needs`, `th:selftest` |
| R3 | Blocked by `gate-guard`: a subagent's call | `th:live` |

## 2. Files

**New.** `C/cmd_doctor.py` (`needs="none"`). `DR/__init__.py`, `DR/table.py` (3.2), `DR/report.py`
(3.1), `DR/proc.py` (4), `DR/checks_{machine,project,sandbox,hooks,delivery}.py`, `DR/shim.py`,
`DR/shim.sh` (3.5). The eight test files, `U/_doctor_support.py`.

**Extended** (hunks: `paths.txt`). `HM`: 3.4. `DD/control.py`: `set_api(dir,
answers)`, `answers` being `{<path>: [<status>, <body>]}`; `DD/gh_double.py`: one `HANDLERS` row,
`("api",)`, answering `api -i <path>` from it as fact 6 says, 404 for no entry. No existing test
changes. Asked too: `DR/table.py` on the additive list. **Generated.** None.

**Spec files** (sections headed D33, D36 left alone). `commands/doctor.md`: D1, D3, D4, D6, D7, D9,
D10, the limits of 3.2, 1.3's lines, `project.storybook`. `packaging/sandbox-needs.md`: the lock
sentence names `git update-index --force-write-index` in the `.factory` mount; a clause a row from
D8. `packaging/terminal-shim.md`: D11, 3.5, M7. Findings, not edits: F1 (B3)
`packaging/python-package.md` lists `py/vsdd/doctor/`; F2 (S1) `init` gives no warning when the
report names no files (`commands/gate-red.md`); F3 (K1): 3.2, section 6.

**Not touched.** `C/{dispatch,cmd_hooks}.py`, `V/config.py`, `V/policy/`, `S/`, `G/`, `P/py/launch.sh`,
`tools/`, `DR/checks_origin.py`. **Test support.** `U/_repo.py`, `U/_fresh_repo.py`,
`TH/runner_helpers.py`, `DD` (`control.fail`: a refused or slow call); `U/_doctor_support.py`: a
`PATH` of `sh` stand-ins and `DD/gh`, `doctor(root, *args, environ, tty, caller)`. No fixture file.

## 3. Interfaces this unit provides

**3.1 `vsdd doctor [--json] [--install-shim]`.** No schema, no event type. One builder, `report.build`.
Keys on every path: `state` (a condition), `root` str; `checks`, a list of `{id, section, status,
summary, fix: str, data: dict}`; `branches`, a list of `{branch, login, answer, reason: str}`;
`counts` `{ok, warn, fail, unmeasured, skipped: int}`; `shim` `{path, action: str}`.

| Path | `ok` | Exit | Values |
|---|---|---|---|
| Checked, no line fail | true | 0 | Every row gave a line or more; `shim.action` `none` |
| Checked, a line fail | false | 1 | The same |
| `--install-shim`: `written`, `replaced`, `unchanged` | true | 0 | `checks`, `branches` empty, counts 0 |
| Usage; the shim refused (M3, no `HOME`, a failed write) | - | 2 | The dispatcher's error object alone |

Nothing is pending or cached; what cannot be measured is a line, never exit 2 (so an invalid
`factory.toml`). Text: ok lines; `Warnings:` (warn, unmeasured); `Failed:`; `doctor: <n> ok, <n>
warnings, <n> unmeasured, <n> failed, <n> skipped`. A line: `<STATUS> <id>: <summary>`, then `fix:`.

**3.2 The table** (`DR/table.py`, additive).

```python
SECTIONS = ("machine", "project", "sandbox", "hooks", "delivery", "team", "origin")
STATUSES = ("ok", "warn", "fail", "unmeasured", "skipped")
Check(id, section, run, needs="none")  # run "pkg.module:function"; needs none|project|config|ready
Line(id, status, summary, fix="", data={})
Env  # inv, start, root | None, top (root, else git's top level, else start), condition,
     # config | None, config_error, environ, plugin_root, deadline, cache; terminal (D4)
CHECKS  # a tuple, one row a line, between "# >>> checks" and "# <<< checks"
run_checks(env, checks=CHECKS) -> list[Line]
```

A row's function, `(env) -> Iterable[Line]`, gives a line or more, each id the row's or `<row id>.<x>`,
`x` matching `[a-z0-9][a-z0-9.-]*`. `run_checks`: section order, then file order; past `env.deadline`
(90 s) one unmeasured line, but a row begun before it runs to its end (a child: 10 s; the selftest:
60 s a case), so F3 has `setup` run `vsdd doctor` with the Bash tool's `timeout` at 600000;
`needs` unmet: skipped with no project, else unmeasured. **A later unit adds** its module and one row; where its spec says "does not change the exit status"
its lines are never fail and its function never raises for a missing input (5.1). The first:
`origin.install` (`origin-manifest.md` 3.3); `jobs-rest` adds `machine.curl`.

| Row (`needs`): reads | When not ok |
|---|---|
| `machine.uv`, `machine.python`: `uv --version`; `uv python find --no-python-downloads '>=3.11'` | unmeasured; fail, the launcher's `msg_py_floor` |
| `machine.git`: `gitrun.git(start, "--version")` | fail; no floor off a team |
| `machine.host-tool`: `HM.tool_status`, kept in `env.cache` | Absent, no login: fail in `pr` mode, else warn; `no_answer` unmeasured |
| `machine.claude`: 3.3 against `engines["claude-code"]` (`>=N.N.N`) of `plugin.json` | Below: fail; unread: unmeasured |
| `machine.node`: `ENG.node_status(environ)` | warn: the `npx` servers, the export engines, the preview server need it |
| `machine.docker`: `which`. `machine.shim`: `shim.state` | warn (only `vsdd obs` needs it; not `current`) |
| `machine.attribution`: D6. `project.test-report` (config): D7 | warn (M8); unmeasured |
| `project.state`: `env.condition`; `ready`, `none` are ok | `legacy`, `unmounted`: warn, `/vsdd-factory:setup`; `partial`: fail, `/vsdd-factory:status --fix` |
| `project.config`, `project.events` (project): `env.config_error`; `probe_write(main.events_dir_of(env.environ, root))` | fail |
| `project.detect` (config): `run-port`, `path-classes` of `detection.check_fields(root, config=config)` | `missing`, `unclassed`: warn, its message, 10 files; unmeasured |
| `project.storybook` (config): `<root>/.mcp.json` `mcpServers.storybook` | `project.ui` false: skipped; absent: warn, M5; no JSON object: unmeasured |
| `sandbox.needs`: D8. `hooks.live` (project): D4 | fail (M4, M1); unmeasured; skipped |
| `hooks.selftest`: `cmd_hooks.selftest(plugin_root, environ)` | 1: fail, naming each case not `blocked`; `Refuse`: unmeasured |
| `delivery.mode`, `delivery.branches`, `team.pending` (config): D9, D10, 1.3 | warn (M2; M9); unmeasured; team off: skipped |

**3.3 `checks_machine.claude_version(environ) -> dict`** (the `origin` row reads `version`). Never
raises. Keys `version` (`"N.N.N"` or `""`), `source` (`session`, `path`, `""`), `path_version`,
`reason`. `session`: the last part of `$CLAUDE_CODE_EXECPATH`; `path`: the first word of `claude
--version`; each only when `N.N.N`. The session's wins; where they differ the line prints both.

**3.4 The hunk in `HM`.** `DR/` never writes the host tool's name (`D33-18`; `delivery-pr`'s
`th::tool_named_once`): a text takes it from `tool` or `HostError.message`. The keyword
`environ=None` on `plain_run` (`None`: as built), and two functions that never raise: each asks GET
only, through `plain_run(cwd, timeout=timeout, environ={**environ, "GH_PROMPT_DISABLED": "1"})`,
and maps `HostError.code` alone: `missing` `tool_missing`; `login` `not_logged_in`;
`timeout`, `failed` `no_answer`; `unreadable` `answer_unreadable`.
- `tool_status(cwd, *, environ, timeout=10.0) -> dict`: `tool`, `found`, `login`, `reason` (`""` or
  one of those four), from `api -i user`.
- `protection(cwd, repo: Repo, branch, *, environ, timeout=10.0) -> dict`: `branch`, `answer`
  (`protected`, `not protected`, unmeasured), `reason` (`""`; `no_rule`, `bypass`; those four,
  `rules_unreadable`): D10. `checks_delivery` adds `login` and what it finds before any call:
  `no_remote`, `remote_ambiguous`, `host_unserved`.

**3.5 The shim.** `shim.state(environ)`: `absent`; `current` (the file's SHA-256 is `shim.sh`'s); `old`
(in `OLD_SHIMS`); `foreign` (anything else, a symlink or a directory too). `shim.install(environ)`:
`absent` writes, `old` replaces, `current` leaves; `foreign` and no `HOME` raise `Refuse`. `shim.sh`
(POSIX `sh`, first line `#!/bin/sh`: L-SH reads it): `uv` found as the launcher finds it, else its
`msg_uv_missing_cli`, exit 2; the directory is `$2` when `$1` is `-C`, else `$PWD`; the resolver
(D11), Python on the standard input of the launcher's `uv run` with `--no-project python - <dir>`
for `--script`, prints the install path, or M6 or M7 with exit 2; then `exec sh "<path>/bin/vsdd"
"$@"`.

**3.6 Messages.** A remedy that is a command is run by the test named; M4 to M6 and M9 are pinned.
- M1 (`th:no_marker`): "no caller marker: the hooks did not run for this call. Run `vsdd doctor` alone.
  If that fails too the hooks are off: enable the plugin, remove `disableAllHooks` and
  `VSDD_FACTORY_HOOKS=off`, restart Claude Code."
- M2 (`td:lines`): "a remote is configured (<names>) and delivery.mode is local. For pull requests a
  person sets `mode = "pr"` under `[delivery]` in .factory/factory.toml."
- M3 (`tsh:install`): "<path> is not a shim this plugin wrote; move it aside and run again".
- M4: "allow writes to <path> in the Bash sandbox or switch it off: a factory run needs it off in 1.0".
- M5: "register the project's Storybook server as `storybook`; only <root>/.mcp.json is read".
- M6: "vsdd: vsdd-factory is not installed for <dir> (<file>: <why>); install it with /plugin".
- M7 (`tsh:runs`): "vsdd: this project's plugin copy (<key> <version>) has no bin/vsdd; run: claude
  plugin update <key> --scope <scope>".
- M8 (`tm:attribution`): `add "attribution": {"commit": "", "pr": ""} to <top>/.claude/settings.json`.
- M9: `SP/commands/doctor.md`'s fix sentence; unmeasured: "<branch> may be unprotected: <the
  reason's sentence>".

**Errors.** Only `dispatch.Refuse` leaves `run`; no new class. **Changed promises.** None: the
keyword on `plain_run` defaults to what was built.

## 4. Interfaces this unit needs

**At the base** (each opened). `C/dispatch.py`: `Command`, `Reply`, `Refuse`, `Invocation` (`config`
raises `ConfigError`). `S/gitrun.py::git`, `GitError`; `S/mount.py::detect`; `S/callers.py::caller`
(raises `StoreCorrupt`); `S/store.py::locked(project, name, wait)` (a file lock; `StoreBusy`);
`V/config.py::Config`; `G/junit.py`: `read_report`, `Case`, `file_from_classname`; `G/gatelib.py`:
`report_relative`, `tracked_of_class`.

**Promised** (After). Wave 1: `cmd_hooks.selftest(plugin_root, environ) -> (dict, int)`
(`session-rules` 3.4); `vsdd.hooks.main.events_dir_of(environ, root) -> Path | None`
(`session-rules`; `hook-core` keeps the name over `events.events_dir_of`);
`detection.check_fields(root, config=config) -> dict` with `checks`, `unclassed` (`init-detect`
3.1, 3.2); `vsdd.export.engine.node_status(environ) -> dict` (`export` 3.3). Wave 2:
`delivery-pr`'s `plain_run`, `serves(address) -> Repo | None`, `HostError`, `remote.address(root,
remote) -> str`, `DD`; `team-core`'s
`remotes.branch_remote(root, branch) -> Choice` (`status`, `remote`, `message`, `.ok`; raises
`GitError`), the one reading of a branch's remote, and its loader rows for `[team] enabled`. Asked
of the close: `team-core` and `export` join this unit's After. No unit is built at the same time:
no cross test. `origin-manifest`, cut later, adds a row and reads 3.3.

**One home.** Existing: the above; the launcher's `interpreter_ok`, `find_uv`, messages (`tsh:install`
reads `P/py/launch.sh`); `require_person`'s test (D4). **New shared names:** `DR/table.py`'s;
`DR/proc.py`: `run(argv, *, environ, cwd=None, timeout=10.0) -> Ran(code, out, err, reason)` (`reason`
`""`, `missing`, `timeout`, `cannot_start`; never raises),
`probe_write(directory) -> str` (the error or `""`); `claude_version`; `report_names_files`;
`HM.tool_status`, `HM.protection`; `control.set_api`.

**Facts about tools** (run in `mktemp -d`; git 2.50.1, uv 0.12.23, gh 2.104.0).
1. In a linked worktree whose admin directory is read-only or holds a foreign `index.lock`, `git
   update-index -q --refresh` exits 0 (no test); `git update-index --force-write-index` exits 128,
   the foreign lock left; else 0, the index bytes and a staged file unchanged. The lock's path: `git
   -C .factory rev-parse --git-path index.lock`.
2. `git config --get --type=bool commit.gpgsign`: unset exit 1; set prints `true`.
3. `GIT_OBJECT_DIRECTORY=<tmp>/objects GIT_ALTERNATE_OBJECT_DIRECTORIES=<repo>/.git/objects git
   commit-tree -S <id of git hash-object -t tree /dev/null> -m x`: exit 0, its object under `<tmp>`,
   none in the repository; a failing `gpg.program`: exit 1. `git var GIT_AUTHOR_IDENT` with no
   identity: 128.
4. A Bash child of this session (Claude Code 2.1.331): `CLAUDE_CODE_EXECPATH=<..>/versions/2.1.331`;
   `claude --version`: `2.1.332 (Claude Code)`. Seen once: Q2.
5. `installed_plugins.json` here (seen, not documented): `{"plugins": {"<name>@<marketplace>":
   [{"scope", "installPath", "version", "projectPath" on a project entry}]}}`.
6. GitHub documents `rules/branches/{b}` and `rulesets/{id}` `current_user_can_bypass` (`always`,
   `pull_requests_only`, `never`, `exempt`), not who may read them: Q1. The tool's help: `api -i`
   prints the status line and headers, an empty line, the body; exit 4 needs a login.

## 5. Design decisions

- **D1 Statuses** (written bare). Only fail stops a factory run and gives exit 1.
  Unmeasured is printed with the warnings and counted apart: never a pass. Skipped: does not apply.
- **D2 A row is data,** imported when it runs; one that crashes is a fail line and the rest runs,
  so `doctor` runs with the manifest missing.
- **D3 The Claude Code version** is the session's where the environment gives it (fact 4), else that
  of the `claude` on `PATH`, said to be that.
- **D4 `hooks.live`.** A terminal is what `Invocation.require_person` tests: no caller key, a terminal
  on input. Key and marker: ok. Key without marker, `StoreCorrupt`, no key on a terminal:
  unmeasured. No key off one: fail, M1: a call the runner cannot mark reads like hooks off.
- **D6 Attribution.** Files, highest first: `<top>/.claude/settings.local.json`,
  `<top>/.claude/settings.json`, `${CLAUDE_CONFIG_DIR:-~/.claude}/settings.json`. Off: the first with
  an `attribution` object has `commit` and `pr` `""`; or none has one and the first with
  `includeCoAuthoredBy` has `false`. Else warn; no JSON object: unmeasured. The line says managed
  and command-line settings are not read.
- **D7 `project.test-report`.** `report_relative(config)` empty, or `JUnitError`: warn. No file at
  `<root>/<path>`, or no case: unmeasured. `report_names_files(cases, tests_files)`: some case has a
  `file` attribute or `file_from_classname` finds its file; else warn.
- **D8 The eight needs,** lines `sandbox.<x>`, by `probe_write` unless said. `state-dir` (project):
  `<root>/.factory/local`. `worktrees-dir` (project): `<root>/.worktrees`, made when absent, removed
  only if this call made it. `git-worktrees` (ready): fact 1 in `<root>/.factory`, under
  `store.locked(root, "flush.lock", wait=3.0)` (a state flush commits there): 0 ok; `StoreBusy`, an
  `OSError` on the lock, or git's lock there: unmeasured; else fail.
  `signing` (project): fact 2 unset or `false`: skipped; no identity: unmeasured; else fact 3 in
  a `mkdtemp` directory, removed after: 0 ok, else fail. `uv-cache`: what `uv cache dir` prints.
  `bytecode-cache`: `$PYTHONPYCACHEPREFIX`'s parent (unset: unmeasured). `git-remote` (project):
  `git ls-remote --heads` of three names of `git remote`; none: skipped. `host-api` (config): `pr`
  mode, the cached `tool_status`: `""` ok, `no_answer` fail, else unmeasured.
- **D9 `delivery.mode`.** `local`: an ok line, "the integration and release branches are guarded by
  the rule merge-guard only, which cannot see git run by a script, make or an interpreter", no call;
  with a remote also M2, a warn. `pr`: an ok line.
- **D10 Which interfaces answer.** First, for both branches, `branch_remote(root,
  branches.integration)`: `none`, `no_remote`: `no_remote`; `ambiguous`, `other_ref`, a `GitError`:
  `remote_ambiguous`, with its message. Then `serves(remote.address(root, <remote>))`: `None`, or no
  address: `host_unserved`. Then `tool_status`'s login. With `R` = `repos/<o>/<r>`: A,
  `R/rules/branches/<b>`, and for each ruleset with a `pull_request` rule `R/rulesets/<id>`:
  `current_user_can_bypass` `never` or `pull_requests_only` holds; `always`, `exempt`: a bypass; else
  unread. B, when A holds nothing: `R/branches/<b>/protection`. 200 with an object
  `required_pull_request_reviews` holds; but a bypass when the login is in
  `bypass_pull_request_allowances.users`, or `enforce_admins.enabled` is false and `R`
  `.permissions.admin` true; and unread when `teams` or `apps` is not empty. 404: `R/branches/<b>`
  `.protected` true is unread; its 404 `answer_unreadable`. **Answer:** something holds: `protected`;
  else something unread: unmeasured, `rules_unreadable`; else a bypass: `not protected`, `bypass`;
  else `not protected`, `no_rule`. No status line: 3.4's mapping. `<b>`: percent-encoded but `/`.
- **D11 The resolver.** The file: `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/
  installed_plugins.json`; grammar: fact 5, keys `vsdd-factory@<x>`. Paths are compared resolved. An
  entry matches when `projectPath` is the directory or an ancestor; the longest wins. None: the
  entries of `scope` `user`. Two winners: refused. No file, another shape, none: M6.

**5.1 When it cannot measure.** Each case is a line, never ok: 3.2's right column and D4 to D10
give its status, never `protected` for a cause of the host (`tm:tools`, `tp:*`, `th:no_marker`,
`tm:attribution`, `td:causes`). A row that raises, does not import, or returns an unknown status or
an id outside 3.2's grammar: one fail line, "the check crashed: <Type>: <text>", nothing logged, the
rest runs; the loop's `except Exception` is the only broad one; after 90 s the rows left are
unmeasured (`tt:loop`). No `HOME`: unmeasured; `--install-shim` exit 2 (`tsh:install`). A name with
a space, a non-ASCII letter or a glob character is one argument word (`tp:conditions`, `td:judge`).
`installed_plugins.json` outside D11: exit 2, M6 (`tsh:resolve`).

**5.2 Kill points and shared state.** No record or ref is written. One lock is taken, the store's
`flush.lock` (an `flock`, gone with its holder), around D8's index test. `probe_write` creates
`.vsdd-doctor-<pid>-<8 hex>.tmp` with `O_EXCL`, holding `vsdd-doctor <name>\n`, then unlinks it; a
later one there removes leftovers of that pattern that hold their own name. A kill after the
`mkdir` of `.worktrees/`, or in the signing test, leaves an empty directory. The shim is written to
`.vsdd-<pid>.tmp` beside the target, then `os.replace`: a kill leaves the target whole; the next
install removes such a file whose bytes are a prefix of `shim.sh`. The shim's states: one table of
state against action.

**5.3 Destructive actions,** proof first. Replacing `~/.local/bin/vsdd`: a regular file whose SHA-256
is `shim.sh`'s or in `OLD_SHIMS` (`tsh:install`). Unlinking a probe file, `rmdir` of `.worktrees/`,
removing the signing directory: this call made it, or the leftover holds its own name (`ts:needs`,
`ts:signing`). A foreign index lock: never (`ts:lock`).

**5.4 Text the unit reads but does not control.** Nothing grants or blocks. Every surface is
closed by a grammar: tool versions (an anchored `N.N.N`), JSON objects, `junit.read_report`, D10,
D11; anything else is unmeasured, never `protected` (the shim: exit 2). The host's shapes are from
documentation (Q1); a form found later is one ledger entry.

## 6. Findings

Outcomes: `left-for-builder`, "Built here: <a>; remainder for <b>", unless said.
- **`PR4-1`, `PR4C-06`,** both `fixed`: (1) the two spec rows: in the spec; (2) a commit's lock in an
  existing linked worktree, not `worktree add`: D8, `ts:lock`; (3) "the sandbox off": the spec, M4;
  (4) units name the sandbox and undo nothing: at the base; (5) signing: `ts:signing`.
- **`ORCH-7`:** (1) no guard at the ref: backlog item 4; (2) the check, its lines: 3.4, D9, D10; (3)
  `setup`: K1; (4) the documents: D2; (5) `merge-guard` not widened: H5. Built: the protection
  check, the mode lines; K1: `setup`'s step; D2: the documents.
- **`D36-14`** is `origin-manifest`'s (the triage), which writes its outcome with O-INSTALL's row
  and the eight cases (`origin-report`, if it was cut without `doctor`); O-REPORT: `origin-report`.
  No outcome here. Built for it: the table, the row form, `claude_version`; warnings leave the
  exit status (D1); a run with the manifest missing (D2).
- **`P3COV-12`:** (1) the check: `project.storybook`, built; (2) `setup`'s step: K1, F3 "register
  the project's Storybook server under the name `storybook`".
- **`P3COV-13`,** the first alternative, which D38 implies (the other, `setup` creating the remote
  and protecting its branches, is a new capability, the user's to ask for: not built): (1) the line:
  D9, built; (2) K1, F3 "A person creates the remote and sets `delivery.mode`".
- Not here: `D33-22` (the function: `team-core`; every line: `team-sync`); JR-4 (`jobs-rest`'s
  row `machine.curl`); `user-answers-1125b-C2-1` (settled in `../ORDER.md`). XF2, partial: T1's
  Node line is `machine.node` (B0's sentence: `lint`).

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `tt:loop` | Ids unique, each `run` imports; 5.1's loop cases on a fixture table, a bad id too; section order | A duplicate id; the `except` removed |
| `tc:paths` | 3.1: keys, types, exit per path, in process and by `P/bin/vsdd`, in and outside a project; `--bogus` exit 2; unmeasured alone exits 0 | ok false on warn |
| `tm:tools` | Each tool row ok on stand-ins; then gone, failing, slow, garbled | A missing tool ok |
| `tm:claude` | Floor `2.1.331`: `2.1.330`, `2.1.4` fail; `2.1.331`, `2.2.0` ok; `2.1`, `""` unmeasured. 3.3's sources | Compared as text |
| `tm:attribution` | D6 by hand, a case a clause; the local file over the project's; bad JSON unmeasured; M8 applied ok | Unset read as off |
| `tp:conditions`, `tp:team` | The five conditions; `schema = 99`: exit 1, the loader's text; a project at `pro j é/`. `[team] enabled = true`, really loaded: `team.pending` unmeasured, exit 0; off: skipped | `partial` ok; a path split |
| `tp:detect` | Events directory under a file fail; `run-port` `missing` warn, fixed as told ok; a file in no class; Storybook's lines | An error read ok |
| `tp:report` | D7 by hand: no key warn; no file, no case unmeasured; `file` set ok; a class naming one tests file ok; two with neither warn | A fileless case counted |
| `ts:needs` | All ok; each need broken alone: that line fail, its path, M4; no remote skipped; a killed probe's file goes next run, a stranger's stays; a `.worktrees/` it made goes | An error swallowed; removed by name |
| `ts:lock` | Real mount ok, index bytes equal; foreign lock unmeasured, kept; `flush.lock` held by a child: unmeasured, no git run; `GitError` 128 fail | `--refresh`; the lock deleted; no `locked` |
| `ts:signing` | D8's four cases; after a passing `gpg.program`, `git count-objects -v` is equal | No `GIT_OBJECT_DIRECTORY` |
| `th:live` | `run_hook(<Bash vsdd doctor>, "gate", entries=())`, then doctor with that key: ok, marker gone; an implementer's call: blocked by `gate-guard` | ok for any key |
| `th:no_marker` | D4: no key off a terminal fail, exit 1, M1; through the hook ok; the three unmeasured cases; no project skipped | unmeasured for the first |
| `th:selftest` | Real selftest ok; `VSDD_FACTORY_HOOKS=off` fail; `Refuse` unmeasured | Exit 1 ignored |
| `td:judge` | D10 by hand, A and B each: none, held, bypass, unread; `pull_requests_only` held; `never` beside `exempt` held; `enforce_admins` off, no admin: held; branch 404; a branch `rel/é 1` | `always` held |
| `td:lines` | `branches` keys; `protected` with ok, others under `Warnings:`, exit 0; one branch one line; hub; `local`: no call, M2 with a remote, gone once `mode = "pr"` | A local call |
| `td:causes` | Each cause (every `HostError` code, every `Choice` not `.ok`, `serves` `None`): reason, sentence, never `protected`; `control.calls`: only `api -i`; one `tool_status` for both rows | A default `protected`; `-X PUT` |
| `tsh:install` | Absent written 0755; again `unchanged`; old digest `replaced`; a kill keeps the old file; foreign, symlink, directory, no `HOME`: exit 2, untouched; M3's remedy. The digest pin; the launcher ties of the shim and `machine.python` | Written in place; the pin unmoved |
| `tsh:resolve` | D11 by hand: the directory; below; `/a/proj2` beside `/a/proj` none; nested: the nearer; else the user entry; nothing M6; two user entries; `-C`; a space and `é` | A text prefix match |
| `tsh:runs` | `sh -n` passes on `shim.sh`, line 1 `#!/bin/sh`. The shim, `HOME` in `tmp_path`, runs the resolved copy; no `bin/vsdd`: exit 2, M7, fixed by a `claude` stand-in doing that command | The newest copy run |

Environment: the template's; `HOME`, `PATH` from the test; no test reads `rewrite/spec`.

## 8. Order of work, and what the builder returns

**Before the start,** on the stack: `session-rules`, `init-detect`, `export`, `team-core`,
`delivery-pr`. **Steps:** the modules in section 2's order, each with its test file; 3.4's hunks
before `checks_delivery`; then the spec files, F1 to F3. While working: `cd next && uv run
--no-sync python -m pytest -q tests/unit/test_doctor_*.py tests/hooks/test_doctor_hooks.py`; at the
end the whole run with `--ignore-glob='tests/cross/*'`, `tools/check.py static`, `tools/build.py
--check`, and `ruff check --no-cache` on the unit's files: no finding in a new file, none added in
`HM`; with `lint` below they meet `lint.md` 3.2 too. **Not to touch:** section 2's list; `HM`, `DD`
beyond the hunks. **Return:** the template's seven items; each name of an After unit that differed.

**Open questions.** Probes, in full in `RESOLUTIONS-tools.md`: Q1 (D10's calls), Q2 (D3), Q3 (D6,
M8); a no changes those. The user's: `P3COV-13`.
