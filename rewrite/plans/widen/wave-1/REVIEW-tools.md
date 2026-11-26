# Seam review: wave 1, planning group "tools"

Units: `observe` (T3), `export` (T5), `preview` (K3a), `ci` (B7). Plans read in full:
`wave-1/{observe,export,preview,ci}.md`. Read with them: `../SHARED-FILES.md`, `../ORDER.md` sections
1 to 6, `wave-1/ORDER.md`, `wave-1/paths.txt`, `../ORCHESTRATION.md`, `../UNIT-TEMPLATE.md`,
`../REVIEW-CHECKLIST.md`, and the plans of the other groups where a seam crosses them (`session-rules`,
`gate-guard`, `auto-allow`, `walls-read`, `walls-write`, `catalogue`, `records-locks`). Code read at the
trunk commit `6d2ae47e5c8fe375fac069e5fa28a16f07a85d7f` (`git show <commit>:<path>`); the checkout's
uncommitted files were read only to see what the slice is changing under the plans.

Paths as in `../ORDER.md`: `P` = `next/plugins/vsdd-factory`, `V` = `P/py/vsdd`, `C` = `V/cli`,
`H` = `V/hooks`, `U`, `TH`, `X` = `next/tests/{unit,hooks,cross}`, `TL` = `next/tests/lint`;
`OLD` = `plugins/vsdd-factory` (the old system).

## Verdict

The four units fit together and with the base code: they write disjoint files, register their
commands the way the dispatcher at the base finds them, and none needs code another unit of this
wave writes, except `observe`'s need of `session-rules`, which has the shape the event-type table
already gives. No blocker. Seven majors must be corrected in the plans before a unit is cut: two
collide with rules the rules group builds (`gate-guard`'s `VSDD_*` rule; the person-only list and
`auto-allow`), two are tests that would pass on this Mac and fail in CI or on Linux (real Docker
in `/usr/bin`; `walls-write`'s new `/tmp` class), one is a CI job that lacks the Node a lint test
needs, one is an orchestration command line that does not leave out the cross tests (reproduced
here), and one is a platform fact `preview` stands on that no probe is set to answer.

## Build order

All four can be built at the same time. Their lines in `paths.txt` are disjoint (`C/cmd_events*`,
`C/cmd_obs*`, `V/observe/*`, `P/observability/*`, `U/test_observe_*`; `C/cmd_export*`, `C/cmd_render*`,
`P/assets/*`, `U/test_export_*`; `P/skills/preview/*`, `TL/test_preview_*`; `next/.github/workflows/ci.yml`,
`TL/test_ci_*`), their spec files are disjoint, and no unit reads another's code. None must wait for
another to be built. Stacking only: `observe` goes above `session-rules`, so that
`X/test_session_rules__observe.py` first runs with its provider below it. `preview`'s test 14 must be
corrected (WG1-tools-5) rather than ordered: it fails on Linux whichever side of `walls-write` it sits.

## Findings

### WG1-tools-1 (major): observe's "no docker" rows meet the real Docker on Linux and in CI

Plans: `observe`, `ci`.

`observe` 7.2, "Environment": children get exactly `PATH` = the double's directory, the directories
of `uv` and `sys.executable`, `/usr/bin`, `/bin`; in-process runs pass the same mapping. The rows that
need `docker` absent (1.4 O10 "`obs up` with no `docker`"; 5.1 h; T9 `test_cannot_measure`) drop the
double but keep `/usr/bin`. On this Mac docker is `/usr/local/bin/docker` (OrbStack), so the row
passes here. Distribution packages and GitHub's Ubuntu runner image (the `unit` job of `ci.yml`, both
Ubuntu legs) install it as `/usr/bin/docker`. There the row finds a real Docker: `compose version`
exits 0, `compose ls` lists the real projects, and then:
- on a runner (no project): owner `absent`, so `up` writes the override under the test's `HOME` and
  runs the real `docker compose -p observability ... up -d`: six images pulled, ports 3000, 3100,
  4318, 9090 and 8081 bound on the runner, and the test, which expects exit 2, fails after minutes;
- on a Linux machine with the pre-1.0 stack: owner `foreign`, M1, exit 2: the test passes for the
  wrong reason.

`ci` 3.2 lists what the runner brings ("git, sh, bash, dash and a Node from the image") and says a
test that needs another tool brings a double; it does not say which tools are on the image and must
be hidden from a test that needs them absent. `export` already handles this ("A program that must be
absent is tested in process with `environ={"PATH": <an empty directory>}`: `/usr/bin` may hold it").

Also: REVIEW-CHECKLIST step 6 has the reviewer run every row of 1.4 through `bin/vsdd`. This machine
holds a legacy `observability` project (observe's fact 2); `vsdd obs up --adopt` then `vsdd obs reset`
against the real Docker would delete its volumes. The plan forbids the real docker to the builder only.

Resolution. `observe`: every row that needs a program absent runs with a `PATH` of one private
directory holding only `sh` wrappers that `exec` the real `uv` and `sys.executable` (export's
`launcher_env`), or in process with `PATH` an empty directory; the test first asserts
`shutil.which("docker", path=<that PATH>) is None`. Section 8 adds: "The reviewer, like the builder,
runs the `obs` rows only with the double." `ci` 3.2 adds: "The Ubuntu image also has `docker` in
`/usr/bin` and `node`, `npm`, `npx` in `/usr/local/bin`: a test that needs a program absent must not
put `/usr/bin` or `/usr/local/bin` on its `PATH`." Break: put `/usr/bin` back on the row's `PATH` with a
fake `/usr/bin/docker` in a scratch root; the assertion fails.

### WG1-tools-2 (major): `VSDD_OBS_*` port variables are blocked by gate-guard for every caller

Plans: `observe`, `gate-guard` (rule owner); `export`, `ci` (test-only variables).

`observe` reads `VSDD_OBS_GRAFANA_PORT` and `VSDD_OBS_OTLP_HTTP_PORT`, and the ported compose file
interpolates `VSDD_OBS_{LOKI,PROMETHEUS,RENDERER}_PORT` (`OLD/tools/observability/docker-compose.yml`
lines 17 to 20, 39, 94, 106, 129, 172). The old stack's documented remedy for a busy port is
`VSDD_OBS_GRAFANA_PORT=8080 factory-obs up` (`OLD/tools/observability/README.md` lines 36, 37, 171).
`rules/gate-guard.md` blocks "a Bash command that assigns a `VSDD_*` variable itself (for every
caller ...)" and a settings-file write "that sets any `VSDD_*` environment variable"; `gate-guard`'s
plan builds both (1.4 R4 `vsdd_variable`, D6 `settings_disables`). So in 1.0 neither
`VSDD_OBS_GRAFANA_PORT=3001 vsdd obs up` in the main session's Bash nor the variable in
`.claude/settings.local.json` gets through: the only route left is the person's own shell before
Claude Code starts. Grafana's 3000 is the port a person's dev server most often holds, so this is on
the path of ordinary use once the `observe` skill (K3b) and `docs/observability.md` port the old
guidance. OBS-3 meanwhile asks H1 to document the five as rows of `tables/environment.toml`.

The same rule meets the test-only switches `VSDD_TEST_ENGINES`, `VSDD_TEST_ENGINES_CACHE` (`export`)
and `VSDD_CI_LIVE` (`ci`) wherever the 1.0 plugin's hooks are active (developing the plugin with
`claude --plugin-dir next/plugins/vsdd-factory` inside an initialised project).

Resolution. `observe`: give the ports a route that needs no variable: `vsdd obs up --port <service>=<n>`
(repeatable; services `grafana`, `loki`, `otlp-http`, `prometheus`, `renderer`), stored in
`stack.json` and written into the generated override's `ports`; `dashboard` and `telemetry` read the
stored value. The compose file keeps `${VSDD_OBS_*:-default}` for a person's terminal, and
`commands/obs.md` says a tool call cannot set those variables. OBS-3's rows say the same. The
`gate-guard` rule is not weakened. Test: `obs_cli::test_ports` (`--port grafana=3001` gives the
override's port, `dashboard`'s URL and `telemetry`'s endpoint; `--port grafana=0`, `x=1`, a repeat:
exit 2). `export` and `ci`: name the test switches without the `VSDD_` prefix (for example
`EXPORT_TEST_ENGINES`, `CI_LIVE_VALIDATE`), or write in each plan that those runs are made from a
terminal.

### WG1-tools-3 (major): `obs up --adopt` and `obs reset` rest on "the person's word", which nothing enforces

Plans: `observe`, `gate-guard`, `auto-allow`.

`observe` 5.3: `up --adopt` and `reset` (`down -v` deletes the stack's data volumes) are proved by
"5.2's owner table; `--adopt` is the person's word". Nothing checks that a person typed it. The main
row holds `operator` (`V/policy/walls.toml` line 236: `operator = ["doctor", "events", "obs", "export",
"render", "hooks", "repos scan"]`), and `auto-allow` at scope `core` permits every `vsdd` call the
caller's row grants (`rules/auto-allow.md`, `core`: "A `vsdd` call the caller's row grants"; the
`auto-allow` plan, 3.1 row `vsdd`). M1's own text tells the reader to run
`vsdd obs up --adopt`. So the main session's model can, with no prompt, adopt a compose project named
`observability` that is not the pre-1.0 factory stack (its containers recreated from our files), and
a later `reset` deletes its volumes as ours. Q2 asks the user only about `reset`, with default "no".
The same holds, with smaller stakes, for `obs telemetry --replace` and `--off` (a person's settings
file) and `export pdf --replace`, `render diagram --replace`.

Resolution. `observe`: `up --adopt` calls `inv.require_person("obs up --adopt")` before the lookup;
M1 keeps its text, now a command for the person. The seam review gives `gate-guard` one row:
`"obs up --adopt"` in `HUMAN_ONLY` and in `rewrite/spec/tables/callers.toml` (`wave-1/ORDER.md`
allows `gate-guard` "a row the group's seam review gives it"; its test s7 then holds the call on the
stack). Q2 goes to the user now with this fact added: at `core`, `vsdd obs reset` runs without a
prompt. Until the answer, `commands/obs.md` states that limit. Tests: `obs_cli::test_owner_table` gains
`--adopt` with `caller_key` set and with `stdin_tty` false: exit 2, the double saw no mutating call.

### WG1-tools-4 (major): the CI job that runs `tests/lint` has no Node, and preview's Node tests live there

Plans: `preview`, `ci`.

`preview` puts 22 Node-driven tests (7 to 28) in `TL/test_preview_*.py` and returns N1: "the CI job
that runs pytest over `tests/lint` has Node of `.nvmrc`'s major on `PATH`". `ci`'s `static` job
(`uv sync --frozen`; `tools/check.py static`; `pytest -q tests/lint`) has no `setup-node` step, and the
`ci` plan answers "observe, export and preview need nothing of `ci.yml`". At the base no lint test
starts Node (`git grep` over `next/tests`: only `tests/conformance/test_conformance.py`, which runs in
`unit`, which has Node from `.nvmrc`). So preview's tests would run on whatever Node the Ubuntu image
carries, or fail if it carries none or one below 20. Also, `unit` ignores `tests/lint/*`, so the server
and command tests, the ones whose behaviour differs between the two systems (`TMPDIR` behind a symlink
on macOS, `ENOTEMPTY` against `EEXIST`, process groups), never run on the macOS legs.

Resolution, either:
- (preferred) the planning close moves the Node-driven tests to `next/tests/unit/test_preview_{cli,server}.py`
  (a `paths.txt` line `preview own next/tests/unit/test_preview_*.py`), with test 7 (`commands`) moved
  from the skill file to the cli file; `TL/test_preview_skill.py` keeps tests 1 to 6, which need no
  Node. `unit` then runs them on both systems with `.nvmrc`'s Node, and `ci.yml` is unchanged; or
- `ci`'s `static` job gains `- uses: actions/setup-node@v7` with `node-version-file: .nvmrc` before the
  lint step (T5 already holds every such step), and `ci` 3.2 lists Node among `static`'s tools.

Either way `ci`'s "need nothing" sentence is corrected to name the choice.

### WG1-tools-5 (major): preview's test 14 fails on Linux once `walls-write` lands; M5's remedy leads into the wall

Plans: `preview`, `walls-write`.

`preview` test 14 (`tmp_class`): "W11 through `classes_of`; another `TMPDIR` on the Python side:
`outside`". `walls-write` 3.1, changed promise (b): "Under `/tmp`: `tmp`, not `outside`", and D6:
"`tmp` is the resolved `gettempdir()` and the resolved `/tmp`". On Linux pytest's `tmp_path` lies under
`/tmp/pytest-of-<user>/`, so a screen directory under the test's Node `TMPDIR` is in `tmp` after
`walls-write` whatever the Python side's `TMPDIR` is. The second half of test 14 then fails on a stack
holding both units, on every Linux machine and in CI. On macOS (`/private/var/folders/...`) it passes,
so the builder will not see it.

Second part. M5 (`<base> is not a private directory of this user. Remove it or set TMPDIR, then run
/vsdd-factory:preview start again.`) is run by test 12 only as far as `start`. If the person sets
`TMPDIR` for the command alone, the session directory moves somewhere the hook runner's `tmp` class
does not cover, and the main session's `Write` of the next screen is blocked `outside_project`
(`walls-write` 3.2). The remedy works only when `TMPDIR` is set in the shell that starts Claude Code,
or names a directory under `/tmp`.

Resolution. Test 14 asserts `walls-write`'s promise, not the base's: the screen directory is `tmp`
for the hook runner's `TMPDIR`; the negative case uses a base outside both the Python side's
`gettempdir()` and `/tmp` (made under the test's `HOME`, which `preview`'s helper already puts under
`tmp_path`; on Linux, skip that one case with a stated reason only if `tmp_path` itself is under
`/tmp`). M5 becomes "... Remove it, or start Claude Code with `TMPDIR` set to a private directory, then
run /vsdd-factory:preview start again." The planning close lists N3 and adds
`X/test_walls_write__preview.py` (the main session's `Write` of `<screen_dir>/a.html` through the hook
runner: allowed) to `paths.txt`.

### WG1-tools-6 (major): `--ignore=tests/cross` does not leave the cross tests out (CI-F3, reproduced)

Plans: `ci` (finder), `observe`; it bears on the rules group.

`ci` reports CI-F3. Reproduced here, pytest 8.4.2 (`next/.venv`), in a scratch directory with
`testpaths = ["tests/a", "tests/cross"]` and a failing `tests/cross/test_x.py`:
`--ignore=tests/cross`: `1 failed, 1 passed`; `--ignore=tests/cross/` and the absolute path: the same;
`--ignore-glob='tests/cross/*'`: `1 passed`. The ineffective line is in `ORCHESTRATION.md` section 3
(line 88), `rewrite/workflows/widen-build-unit.js` line 59, `widen-fix-open.js` line 58, `SCRIPTS.md`,
and `wave-1/ORDER.md` section 3 item 0 ("a unit's own run leaves them out with `--ignore=tests/cross`").
Seam 1 adds `tests/cross` to `testpaths`, and the five rule units are cut from `widen/seam-1`: each
unit's own full run then collects its own cross test, which fails without its provider, and the
builder and reviewer see a red suite they cannot make green. `observe` is cut from the trunk, where
`tests/cross` is not in `testpaths`, so its own runs are unaffected; its cross test meets the same rule
at `unit.sh check full`.

Resolution (the orchestrating session, before any unit is cut from seam 1): replace the flag with
`--ignore-glob='tests/cross/*'` in the five places, and in seam 1's item 0. `observe` section 8 and
`ci` section 8 quote the corrected line.

### WG1-tools-7 (major): the platform fact preview's ordinary use rests on has no probe scheduled

Plans: `preview`, `export`.

`preview` Q1: are `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` substituted in a plugin skill's
body? Every line of its SKILL.md that runs or reads anything depends on it (1.4 W1, W7; 3.1 items 2
and 3). `rewrite/spec/platform.md` has no item for it (the agent-file twin is risk V1 of
`topics/risks-agents.md`); test 7 fills the variables in itself, so nothing in the unit measures the
platform half. `probes-7`'s list (`wave-1/ORDER.md` section 2) does not hold it. Nor does it hold the
sandbox probes both units return (`preview` Q2: loopback listen, a detached child, the data directory,
`TMPDIR`; `export`: `npx`'s cache and the browser caches under the Bash sandbox, XF2) or `export`'s
Linux leg of item 24, which needs a Linux machine the probe rounds have not had (items 29, 43).

Resolution. The planning close adds to `probes-7`: (a) the substitution probe, as `preview` Q1
words it, as a new platform item; (b) one sandbox probe covering both units' questions. It records
item 24's Linux leg as waiting for a Linux machine, with `export`'s macOS-only result written into
item 24 (XF3). `preview` is not closed before (a) is answered; if the answer is no, the skill gains a
fallback the close names (for example the plugin root taken from `vsdd --version`'s launcher path),
which is a plan change.

### WG1-tools-8 (minor): observe's need of session-rules is not recorded as a promise

Plans: `observe`, `session-rules`.

`observe` returns the need (D4 pairs `agent.start` and `agent.stop` by `(session_id, agent_id)`);
`../ORDER.md` section 6 and `wave-1/ORDER.md` do not list it, and `X/test_session_rules__observe.py`
is not in `paths.txt`. The shape is safe: `session-rules` 3.1 logs both through `Ctx.log`, which adds
`agent_type` and `agent_id` (`H/model.py` lines 414 to 431 at the base), and `tables/event-types.toml`
gives them as extras. Two details need the promise's text:
1. `Ctx.log` writes `agent_id` as `""` when the payload lacks it (`EventLog.build` drops only `None`).
   `observe` D4 skips "an agent line with no `agent_id`"; it must read "absent or empty", or two
   agents' lines would pair under the key `(session, "")`.
2. `session-rules` adds "an `EVENT_*` name for each event of 3.1" to `H/model.py` without spelling them;
   `observe` defines `OV.queries.AGENT_START`, `AGENT_STOP` meanwhile (a second home).

Resolution. The close writes the promise in `wave-1/ORDER.md`: "`lifecycle-log` writes `agent.start`
and `agent.stop` through `Ctx.log`: `session_id` the payload's, `agent_type`, `agent_id` (non-empty
for a subagent), `cwd`; the names `H/model.py::EVENT_AGENT_START`, `EVENT_AGENT_STOP`", adds the cross
test's line to `paths.txt`, and records for `observe` the remainder "import the two names in place of
its own once stacked" (or a tie test). `observe` D4 says "absent or empty".

### WG1-tools-9 (minor): three readers of the event log across days, resolving the directory two ways

Plans: `observe`, `session-rules`.

`observe` builds `OV.log.read` over every daily file; `session-rules` builds `explain`'s own reader
over every daily file, newest first (3.2; `te::test_last` reads two days); the slice's uncommitted
`V/delivery/deliver.py` (line 651) scans the log for `pr.merged` a third way. `explain` finds the
directory with `main.events_dir_of(inv.environ, inv.root)`, which reads the invocation's mapping;
`observe` with `events_dir_for(root)`, which reads `os.environ` (`V/events.py` line 289). An in-process
run given `VSDD_EVENTS_DIR` in its mapping reads two directories. And `obs up` mounts
`events_dir_for(entry)` for every registered project: with `VSDD_EVENTS_DIR` set in the process, every
project mounts the same directory under a different name.

Resolution. Nothing can be shared inside the wave. OBS-2's resolution (H1, `hook-core`, wave 2:
`EventLog.days()` and a `read` that keeps objects and never raises) names all three callers as its
users. Meanwhile `observe` resolves the invocation's own directory as `explain` does
(`inv.environ.get("VSDD_EVENTS_DIR") or events_dir_for(root)`), and `obs up` mounts
`<entry>/.factory/local/events`, never the override.

### WG1-tools-10 (minor): observe's T14 turns red when anyone documents a type, and binds every unit's emit sites

Plans: `observe`.

T14 asserts the undocumented set *equals* `KNOWN_UNDOCUMENTED`. When H1 adds OBS-1's rows to
`tables/event-types.toml` (a spec edit), the set shrinks and T14 fails until someone edits
`U/test_observe_event_types.py`, which no later unit owns. And part 2's grammar (a string literal or a
module-level name bound to one, through wrappers) constrains every unit that adds an emit site; no
other plan knows it. In wave 1 it holds: the only new emits are `session-rules`'s, through `EVENT_*`
constants, all five types present in the table.

Resolution. Assert a subset (`undocumented - KNOWN_UNDOCUMENTED == set()`), keep the strict expected
failure for "empty". OBS-1's resolution says the H1 unit gets a hunk in `U/test_observe_event_types.py`
(in its wave's `paths.txt`) to drop the exemptions and the mark. The close tells every wave's planners:
"an event type at its emit site is a string literal or a module-level constant; anything else fails
`test_observe_event_types.py`".

### WG1-tools-11 (minor): tests that read files outside `next/`

Plans: `observe`, `ci`.

`observe` T14 and T16 read `rewrite/spec/tables/event-types.toml`; T15 checks "byte copies by SHA-256
taken from `OLD`". If T15 reads `OLD/tools/observability/` at run time, it fails in the reviewer's
scratch copy of `next/` (REVIEW-CHECKLIST, "Rules") and after cutover. `ci`'s CI-F2 names only
`tools/check.py`'s `SPEC_DIR`, but at the base `U/test_policy.py:27`, `U/test_state_decisions.py:18`,
`U/test_cmd_env.py:346`, `U/test_state_facade.py:15` and `TL/test_roster_lint.py:1002, 1303` read
`rewrite/spec` too; after step X3 the `static` and `unit` jobs fail on them as well.

Resolution. `observe` T15: the digests are literals in the test. CI-F2's text lists every test that
reads `rewrite/spec` (the six above, plus `observe`'s two) and one resolution for all: the tables they
read get a home under `next/` before X3, never a skip.

### WG1-tools-12 (minor): ci's rule for later units contradicts its own finding CI-F1

Plans: `ci`.

CI-F1 hands `lint` a `tools/check.py static` that runs the lint suite, as `packaging/check-command.md`
says. Then the `static` job runs `tests/lint` twice. Removing the `Lint suite` step breaks `ci`'s T7
(E3, "`tests/lint` is run by no job"), and 3.2 lets a later unit change only the `unit` job's
`--ignore-glob` and edit no `test_ci_*.py`. "`ci.yml` needs no edit when that lands" is therefore not
so.

Resolution. 3.2 names the hunk `lint` takes when CI-F1 lands: delete the `Lint suite` step, and T7's
coverage counts `tools/check.py static` as a run of `tests/lint` once the subcommand does (a sanctioned
edit of `test_ci_workflow.py` in wave 2's `paths.txt`). CI-F1's resolution says so.

### WG1-tools-13 (minor): two Node floors, and two findings about doctor's one Node line

Plans: `export`, `preview`.

`export`: `ENG.NODE_FLOOR = (22, 13, 0)`, `node_status` for `doctor` (XF2). `preview`: `NODE_MIN = 20`
in `A/lib/rules.mjs`, `engines.node` `>=20`, and F4 asking `doctor` to say the preview server needs
Node too. `commands/doctor.md` has one Node warning. F4 also edits `repo-layout.md`'s "Node is used
only to run tests/workflows", which `export`'s run-time `npx` contradicts as well.

Resolution. One finding for T1 replaces XF2 and F4: `doctor`'s Node line calls `ENG.node_status`
(the higher floor) and names what needs Node (the `npx` servers, the export engines, the preview
server). `preview` keeps its own floor, inside Node, with a test that it is not above `NODE_FLOOR`'s
major.

### WG1-tools-14 (minor): `export --out` writes outside the project

Plans: `export`, `walls-write`.

`export` D5 refuses only `<root>/.factory`, `.worktrees`, `.git`; `--out` may name any existing
directory with the right suffix: the home directory, the installed plugin directory. `walls-write`
builds "A file tool's write outside the project and the temporary directory is blocked for every
caller", and `gate-guard` blocks writes into the installed plugin. `export` is main-only and writes
`.pdf`, `.svg`, `.png` only, so the harm is a stray file, not code.

Resolution. D5 adds: the resolved target lies under the project root or the temporary directory
(`walls-write`'s regions `project` and `tmp`); else exit 2, "`<target>` is outside the project; name a
file inside it with --out". Test in `eng::test_target_refused`.

### WG1-tools-15 (minor): two shapes for a tool's helper code

Plans: `export`, `observe`.

`observe` puts its helpers in a new sub-package `V/observe/` (OBS-4 for `python-package.md`).
`export` puts its helpers in `C/cmd_export_engine.py` and `C/cmd_export_markdown.py` with
`COMMANDS = ()`, because its lines give it only `cmd_export*.py`. Both work with the dispatcher at the
base (`_family_modules` imports every `cmd_export*` stem for `vsdd export`; `_load_command` accepts an
empty tuple). But `doctor` (wave 2) will import `node_status` from a command module.

Resolution. The close gives `export` `V/export/*` as `observe` has `V/observe/*` (OBS-4 then names both
sub-packages); or it keeps the plan and records in `python-package.md` that a `cmd_` module may hold
`COMMANDS = ()`. Either is fine; the close picks one.

### WG1-tools-16 (minor): export re-parses a cap; its R2 meets an artifact row

Plans: `export`, `catalogue`.

`ast::test_parse_and_caps` reads the `[demo-evidence]` "script" cap from `artifacts.toml` itself; the
existing home is `vsdd.gates.gate_demo.SCRIPT_CAP` (parsed once from `cap_note`, `G/gate_demo.py`
lines 29 to 45). And `artifacts.toml`'s `[asset]` row (line 225) places
`.factory/specs/*/assets/<name>.(svg, png, ...)`, written by "the owner of the directory": the registry
already expects rendered diagrams where `export` R2 refuses them. XF1 and `export`'s first user
question cover the decision; they should carry that the kind exists.

Resolution. Import `gate_demo.SCRIPT_CAP` (a public name; `G/` stays untouched). The question to the
user cites the `[asset]` row.

### WG1-tools-17 (minor): the tools' ordinary commands are not in the corpus

Plans: `preview`, `observe`, `export`.

The four rule units take `TH/cases/ordinary-commands.toml` as rows that must pass. Seam 1's sources
(`wave-1/ORDER.md` section 3 item 2) are two test files and the probe transcripts, which hold none of
this group's commands: `preview`'s three `node "<plugin>/skills/preview/app/preview.mjs" ...` lines
(N2), `observe`'s `vsdd events ...` and `vsdd obs ...`, `export`'s `vsdd export pdf ...` and
`vsdd render diagram ...`, all run by the main session at the project root. Checked by hand and not
blocked by the planned grammars (`gate-guard` D5's `tool_bypass` reads only `py/` entries; the four
families are in `operator`; `walls-read` R1 reads their path words against the main row), but nothing
will hold it.

Resolution. The close gives seam 1 these entries, taken from the three plans' 1.4 tables, caller
`main`, location the project root.

### WG1-tools-18 (minor): network hosts for the two Node features

Plans: `export`, `preview`.

`preview` F3 edits `packaging/plugin-manifest.md`'s `registry.npmjs.org` row. `export`'s set-up
commands reach the same registry and also download from Playwright's browser host and the
Chrome-for-Testing storage host, which neither `network.hosts` nor the table names. `tools/check.py`
pins the nine hosts (`MANIFEST_HOSTS`, lines 166 to 176).

Resolution. One finding for B1, written by one of the two units, covers both rows and the two
download hosts; any change to the list is `lint`'s edit of `MANIFEST_HOSTS`.

### WG1-tools-19 (minor): a shipped CI template pins a third-party action by tag

Plans: `export`, `ci`.

`export`'s `P/assets/demo/demo-ci.yml` uses `charmbracelet/vhs-action@v2`. `ci` D12 and G3 pin every
action outside `actions/*` by commit, and the template is copied into a person's repository.

Resolution. Pin by commit with the tag in a comment; `ast::test_parse_and_caps` holds that every
non-`actions/` `uses` is `@<40 hex>`.

### WG1-tools-20 (minor): `paths.txt` lacks lines the four plans need

Plans: `observe`, `export`, `preview`, `ci`.

To add at the planning close: `observe own next/tests/cross/test_session_rules__observe*.py`; the
spec files, one owner each: `observe` `rewrite/spec/commands/{events,events-schema,obs}.md`,
`rewrite/spec/packaging/observability-stack.md`; `export` `rewrite/spec/commands/{export-pdf,render-diagram}.md`,
`rewrite/spec/packaging/plugin-assets.md`; `preview` `rewrite/spec/skills/preview.md`; `ci`
`rewrite/spec/packaging/ci.md`. With WG1-tools-4 (preferred form):
`preview own next/tests/unit/test_preview_*.py`. With WG1-tools-5:
`preview own next/tests/cross/test_walls_write__preview*.py`.

## Checked and found to fit

- Registration. The dispatcher at the base finds `cmd_<family>[_<x>].py` in `vsdd.cli` by the first
  word (`_family_modules`), accepts `COMMANDS = ()` (`_load_command` loops over the entries only),
  resolves the longest registered prefix of the leading non-option words (so `events report daily`,
  `events grep <code>`, `obs register <path>`, `export pdf <file>` resolve, and bare `events`, `obs`,
  `events report` exit 2), honours `needs="none"`, and on `Refuse` with `--json` prints exactly
  `{"ok": false, "error": ...}` when the command has no `output`. `Invocation.start`, `root`, `environ`,
  `plugin_root` exist. No family glob of this group matches another unit's module (`cmd_events*` does
  not match `cmd_env.py`; `cmd_render*` none of `cmd_report*`, `cmd_refs*`, `cmd_retire*`, `cmd_rules*`).
  `catalogue` plans no edit of `C/dispatch.py`.
- Callers. `events`, `obs`, `export`, `render` are in `[callers].operator`, held by the main row
  only; `obs` is in `command-conventions.md`'s list of commands that work outside a project;
  `obs telemetry` needing a project agrees with it.
- Walls. `walls-read` R1 reads every word of every segment, the words of a `vsdd` call included, so
  `vsdd export pdf .factory/holdout/x.md` is held by the main row's `holdout` deny.
- Validator. `claude plugin validate --strict` (2.1.332) on a copy of the base plugin with a skill
  shaped as `preview`'s (`SKILL.md` with its frontmatter, `guide.md`, `app/package.json`, an `.mjs`, an
  HTML file): exit 0, `provides.skills` `["vsdd-factory:preview"]`; `provides` always carries
  `agents`, `skills`, `workflows` as lists, as `ci` 5.4's grammar requires.
- Ignore rules. `git check-ignore --no-index` on a sample of every planned shipped path of the four
  units: nothing ignored. No ignored and untracked file is under `next/tests/` today beyond `ci`'s
  `CACHES`, so `ci` T18 starts green.
- Base helpers the plans cite: `store.parse_time`, `store.write_via_tmp` (unchanged by `records-locks`),
  `schema.is_valid`, `project.find_project_root`, `frontmatter.split`, `policy.load`,
  `hooks.paths.classes_of`, `runner_helpers.run_hook`, the five `EVENT_RULE_*` constants: all present
  with the cited signatures. `catalogue` keeps `[demo-evidence]`'s caps and `[design-system]`'s cells.
- The slice's uncommitted `gate_demo.py` change only moves the demo directory into `demo_dir()`; the
  layout `export`'s demo assets cite (`.factory/demo/<cycle>/<story>/`, `.factory/local/media/`, branch
  `factory-artifacts`) holds.

## Note for the integrator

Each plan is between 27,928 and 27,974 bytes, against the template's 28 KB. The corrections above
add text; the integrator cuts elsewhere in the same plan to stay under the limit.
