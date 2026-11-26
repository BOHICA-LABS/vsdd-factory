# Resolutions of the seam review, wave 1, group "tools"

The integrating step for `REVIEW-tools.md`, 2026-11-25. One line per finding. "Fixed" means the four
plans (`observe.md`, `export.md`, `preview.md`, `ci.md`) now say it; where a fix also needs a file this
step may not write, the line ends "Close:" and the action is repeated in the list below. Code read at
the trunk commit `6d2ae47e`. Sizes after the corrections: `observe` 27,984, `export` 27,992, `preview`
27,987, `ci` 27,977 bytes; each keeps its eight sections.

| Id | Severity | Outcome | What was done |
|---|---|---|---|
| WG1-tools-1 | major | fixed | `observe`: every child's `PATH` is one private directory of `sh` wrappers (`support.tool_dir`: the real `uv`, `sys.executable` as `python3`, `sh`, `dirname`, `cat`, and the docker double when the row wants Docker), with no system directory; a no-`docker` row first asserts `shutil.which("docker", path=PATH)` is `None` (T9); section 8 holds the reviewer to the double too. The review's "wrappers for `uv` and `sys.executable` only" does not start the launcher: tried under `env -i`, `bin/vsdd --version` exits 0 with `sh` and `dirname` wrapped as well, 127 without them. `ci` 3.2 has the sentence, with `/bin` added (a link to `/usr/bin` on Ubuntu) |
| WG1-tools-2 | major | needs-a-person | The `--port` option is new syntax, so it is put to the user and not built (`observe` Q3, default: none). Meanwhile `commands/obs.md` and OBS-3 state the limit: a tool call cannot set a `VSDD_OBS_*_PORT` variable, the shell that starts Claude Code can. If the answer is yes, the ports must reach Docker through the child's environment, not the generated override: tried with `docker compose config` (v5.5.0), an override's `ports` are appended, so `3001:3000` beside the base file publishes 3000 and 3001. Fixed here: the test switches are `EXPORT_TEST_ENGINES`, `EXPORT_TEST_ENGINES_CACHE` (`export`) and `CI_LIVE_VALIDATE` (`ci`). `gate-guard` is unchanged |
| WG1-tools-3 | major | fixed; `reset` answered by the user on 2026-11-25: not person-only ("no, this doesnt need to be restricted"), so no `gate-guard` row for it | `observe` D13: `up --adopt` calls `inv.require_person("obs up --adopt")` before any docker call; O9 and T10 hold it (`VSDD_CALLER` set, and `stdin_tty` false: exit 2, nothing reaches the double); M1 says "run in your own terminal". `observe` Q2 goes to the user with the fact that at scope `core` `obs reset` runs unprompted and deletes the data volumes; until the answer `commands/obs.md` says `obs reset` is not person-only. `obs telemetry --replace` and `--off`, `export pdf --replace`, `render diagram --replace` are unchanged: each needs its flag and the proofs of 5.3. Close: the `gate-guard` row |
| WG1-tools-4 | major | fixed | The preferred form. `preview`'s tests 7 to 28 and their helpers are `next/tests/unit/test_preview_{support,cli,server}.py`; tests 1 to 6, which start no Node, stay in `next/tests/lint/test_preview_skill.py`. `ci.yml` is unchanged; `ci` 3.2 says `static` sets up no Node and no lint test starts it, and its seams sentence names the choice. Close: the `paths.txt` line |
| WG1-tools-5 | major | fixed | `preview` test 14 asserts `walls-write`'s promise (the screen directory is `tmp` under the server's `TMPDIR`); its negative case is `/opt/vsdd-preview-probe/a.html`, never created, as `walls-write` does it. The review's negative (a base under the test's `HOME`) would fail on Linux too, where `tmp_path`, and so that `HOME`, is under `/tmp`. M5 reads "... Remove it, or start Claude Code with TMPDIR set to a private directory, then run /vsdd-factory:preview start again." N3 states the promise; the cross test is `X/test_walls_write__preview.py` (test 29). Close: the promise and the `paths.txt` line |
| WG1-tools-6 | major | fixed in the plans | `observe` and `ci` section 8 give the corrected flag, and CI-F3 names the five places exactly. Close: the five places are the orchestrating session's |
| WG1-tools-7 | major | fixed in the plans; needs a probe | `preview` Q1 says the unit is not closed before the answer and that a "no" is a plan change in which the close names the fallback; `preview` Q2 and `export` Q1 are one sandbox probe; `export` Q2 is item 24 on Linux, with XF3 writing the macOS result into item 24. Close: the three entries of `probes-7` |
| WG1-tools-8 | minor | fixed | `observe` section 4 states the promise as the review words it; D4 skips an agent line whose `agent_id` is absent or empty; the cross test also asserts that `OV.queries.AGENT_START` and `AGENT_STOP` equal `model.EVENT_AGENT_START` and `EVENT_AGENT_STOP`. Close: the promise, the names in `session-rules`, the `paths.txt` line, the remainder |
| WG1-tools-9 | minor | fixed in part, rejected in part | Fixed: OBS-2's resolution now names the three readers, a public `events_dir_of(environ, root)`, and that `obs up` mounts each project's own directory, never the override. Rejected: the "meanwhile" change in `observe`. It would restate a private function and the `.factory/local/events` layout in a second place, for a variable that is a test override and that no tool call can set (`gate-guard`). `observe` keeps `events_dir_for`, and its tests run with `VSDD_EVENTS_DIR` unset in the test process and in every child (7.2) |
| WG1-tools-10 | minor | fixed | `observe` T14 asserts that the undocumented set lies within `KNOWN_UNDOCUMENTED`, and keeps the strict expected failure for "empty"; the outcome text gives H1 the hunk of `U/test_observe_event_types.py`. Close: the hunk in that wave's `paths.txt`, and the rule for every wave's planners |
| WG1-tools-11 | minor | fixed | `observe` T15 holds the SHA-256 digests as literals and no test reads `OLD`. `ci`'s CI-F2 lists every test that reads `rewrite/spec` (`tests/unit/test_{policy,state_decisions,cmd_env,state_facade}.py`, `tests/lint/test_roster_lint.py`, `observe`'s `test_observe_{event_types,stack_files}.py`) with one resolution: a home under `next/` before X3, nothing skipped |
| WG1-tools-12 | minor | fixed | `ci` 3.2 names the hunk `lint` takes when CI-F1 lands (the `Lint suite` step deleted; T7 counts `tools/check.py static` as the run of `tests/lint`; `tests/lint/test_ci_workflow.py` in wave 2's `paths.txt`); CI-F1's resolution and row U6 say so |
| WG1-tools-13 | minor | fixed | One finding, `export`'s XF2 (T1, B0): `doctor`'s one Node line calls `ENG.node_status` and names the `npx` servers, the export engines and the preview server; it carries the `repo-layout.md` sentence. `preview` F4 is withdrawn. `preview` keeps `NODE_MIN = 20`, held by the cross test `X/test_export__preview.py`: `NODE_MIN <= NODE_FLOOR[0]` (test 30). Close: the promise and the `paths.txt` line |
| WG1-tools-14 | minor | fixed | `export` D5: the resolved target lies under the project root or the temporary directory (the resolved `gettempdir()` and `/tmp`), checked first; exit 2 with "`<target>` is outside the project; nothing was written. Name a file inside it with --out". `eng::test_target_refused` uses `/opt/vsdd-export-probe/x.pdf`, never created (a sibling of the project is under `/tmp` on Linux). XF6 asks H3 for a public `tmp_roots()` in `hooks/paths.py`, which D5 then calls |
| WG1-tools-15 | minor | fixed | The first form: `export`'s helpers are `py/vsdd/export/{__init__,engine,markdown}.py`, as `observe` has `py/vsdd/observe/`; no `cmd_` module holds `COMMANDS = ()`; `observe`'s OBS-4 names both sub-packages for `python-package.md`. `doctor` imports `vsdd.export.engine.node_status`. Close: the `paths.txt` line; without it the plan falls back to the review's second form, which is a plan change |
| WG1-tools-16 | minor | fixed | `export` imports `vsdd.gates.gate_demo.SCRIPT_CAP` in its asset test and re-parses nothing; 1.3, XF1 and Q3 cite the `[asset]` row |
| WG1-tools-17 | minor | fixed in the plans | Each plan's 1.4 names the rows that join the corpus. Close: the entries |
| WG1-tools-18 | minor | fixed | One finding, `export`'s XF5 (B1): the `registry.npmjs.org` row also serves the engines' set-up commands and the preview server's `npm ci`; the two browser download hosts are taken from the trial's output and either named or declared outside the sandbox; a change of the list is `lint`'s edit of `MANIFEST_HOSTS`. `preview` F3 is withdrawn |
| WG1-tools-19 | minor | fixed | `demo-ci.yml` pins `charmbracelet/vhs-action@f6d7db07a432fcd3b06772628d36a57f96d95dcf  # v2.1.1` (`git ls-remote` on 2026-11-25: the commit of the tags `v2`, `v2.1` and `v2.1.1`); the asset test holds every `uses` outside `actions/` to `@<40 hex>` |
| WG1-tools-20 | minor | fixed in the plans | Each plan's section 2 names the lines it asks for. Close: the lines |

## Left for the close

1. `paths.txt`, one owner each:
   - `observe own next/tests/cross/test_session_rules__observe*.py`
   - `export own next/plugins/vsdd-factory/py/vsdd/export/*`
   - `preview own next/tests/unit/test_preview_*.py`
   - `preview own next/tests/cross/test_walls_write__preview*.py`
   - `preview own next/tests/cross/test_export__preview*.py`
   - spec files: `observe` `rewrite/spec/commands/{events,events-schema,obs}.md`,
     `rewrite/spec/packaging/observability-stack.md`; `export`
     `rewrite/spec/commands/{export-pdf,render-diagram}.md`, `rewrite/spec/packaging/plugin-assets.md`;
     `preview` `rewrite/spec/skills/preview.md`; `ci` `rewrite/spec/packaging/ci.md`.
2. Promises for `wave-1/ORDER.md` and `../ORDER.md` section 6, each with its cross test:
   - `session-rules` to `observe`: `lifecycle-log` writes `agent.start` and `agent.stop` through
     `Ctx.log`, with `session_id`, `agent_type`, `agent_id` (non-empty for a subagent) and `cwd`; the
     names are `hooks/model.py::EVENT_AGENT_START` and `EVENT_AGENT_STOP`, which `session-rules`' plan
     must spell. Remainder for `observe`: import the two names once `session-rules` is in the trunk.
   - `walls-write` to `preview`: `tmp` is the resolved `tempfile.gettempdir()` and the resolved `/tmp`,
     and no caller's file-tool write in `tmp` is blocked.
   - `export` to `preview`: `vsdd.export.engine.NODE_FLOOR: tuple[int, int, int]`.
   Stacking: `observe` above `session-rules`; `preview` above `walls-write` and `export`.
3. `gate-guard` (rules group): `"obs up --adopt"` in `HUMAN_ONLY` and in
   `rewrite/spec/tables/callers.toml`; its test s7 then holds `observe` D13 on the stack.
4. The orchestrating session, before a unit is cut from seam 1: `--ignore-glob='tests/cross/*'` for
   `--ignore=tests/cross` in `ORCHESTRATION.md` section 3, `SCRIPTS.md`, `wave-1/ORDER.md` section 3
   item 0, `rewrite/workflows/widen-build-unit.js` and `widen-fix-open.js`.
5. `probes-7`: (a) are `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` substituted in a plugin
   skill's body, as a new platform item (`preview` Q1; `preview` is not closed before the answer); (b)
   one Bash-sandbox probe: loopback listen, a detached child, the plugin's data directory, `TMPDIR`
   against the hook runner's, `npx` with the npm cache and the two browser caches (`preview` Q2,
   `export` Q1); (c) item 24 on Linux, recorded as waiting for a Linux machine (`export` Q2, XF3).
6. Seam 1's corpus, caller main, at the project root: `observe` O1, O2, O6 (`vsdd events ...`,
   `vsdd obs ...`); `export` W1, W4, W6 (`vsdd export pdf ...`, `vsdd render diagram ...`);
   `preview`'s three `node "<plugin>/skills/preview/app/preview.mjs" start|stop|status ...` lines.
7. For every wave's planners: an event type at its emit site is a string literal or a module-level
   constant, or `tests/unit/test_observe_event_types.py` fails. The H1 unit gets a hunk in that file,
   in its wave's `paths.txt`, to drop the exemptions and the expected-failure mark with OBS-1's rows.
8. Notes that left `export`'s plan for room, for the rules group: the words `export pdf` and
   `render diagram` are in group `operator`; neither command is read-only (each writes a file and
   starts `npx`); the source and `--css` are plain path arguments, and the tool applies no wall.
9. OBS-1's rows, shortened in `observe`'s plan to "each with the extras its emit site passes":
   `env.started`, `env.stopped`, `job.started`, `job.done`, `job.lost` (extra: id, command, detail);
   `notify.failed` (extra: decision, channel, detail); `decision.opened` (extra: decision, kind,
   subject, run, summary).

## For the user

- `observe` Q2: is `vsdd obs reset` person-only, as `up --adopt` now is? At scope `core` the main
  session runs it with no prompt, and it deletes the stack's data volumes. Default: no.
- `observe` Q3: should `vsdd obs up` take `--port <service>=<n>` (services `grafana`, `loki`,
  `otlp-http`, `prometheus`, `renderer`), so that a session can move a busy port? Default: no option;
  the variables are set in the shell that starts Claude Code.
- `export` Q3: may the main session add a derived render to `.factory/specs/*/assets/`, where the
  `[asset]` kind of `artifacts.toml` places `svg` and `png` files, after the specification is
  approved? Default: no (R2 refuses it).

## What was cut to stay under 28 KB

Every plan was within 80 bytes of the limit before the corrections, so each addition was paid for in
the same plan. Continuation lines lost their indentation in `observe`, `export` and `preview` (not in
`ci`'s YAML). In `observe`, the kill table of 5.2 and the table of 5.4 became prose, and OBS-1's
extras went to item 9 above. In `export`, the test column of 1.4 became one sentence above the table,
and the notes to the rules group went to item 8. In `ci`, the return list became "the template's seven
items". Elsewhere, sentences that repeated the spec, the template or another part of the same plan
were shortened or dropped (version numbers and timings in the facts, reasons in `preview` D6, "no
aggregate job" in `ci` D5). No path table, test or break was removed.
