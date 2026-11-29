# Wave 2: what each unit's launch notes carry

Kept by the orchestrating session, as `../wave-1/LAUNCH-NOTES.md` is for wave 1. A unit's plan was closed
before these were known; the plan in a unit's worktree is the one its base commit holds, so a later
correction reaches the unit through the `notes` argument of `rewrite/workflows/widen-build-unit.js`.
Where a note and the plan differ, the note holds.

## Every unit

- The user answered the 23 questions of the wave's planning with "adopt" (decision D40,
  `rewrite/spec/decisions-later-2.md`): every default the plans build stands, and the walled spike gets
  a unit in wave 3 (`spike-walled`).
- A plan's base line reads the commit the unit is cut from, not `f8db295b`.
- Run your own test files while you work and the whole suite once before you report, inside your turn
  (the waiting rule of `rewrite/tools/make_unit_args.py`); a file you changed outside your lines of
  `paths.txt` is named in your return as a hunk; the check command is `tools/check.py static`.
- Never clean or empty a directory you did not make.

## From probe round 9 (`rewrite/spike/probes-round-9/CHECK.md`, which holds over each group's `RESULTS.md`)

The independent check's list, unit by unit, word for word:

- spike-bounds (row 1, yes): cut as planned. 3.4 needs no further proof of the runner's own worktree. Do not assume the platform's agent worktree outlives an agent that changed nothing: it is removed after such an agent finishes.
- agents-analysis and agents-architect (row 2, yes): both D7s keep /tmp as planned. registers-spikes, spike-bounds and gate-plan (spike open --question-file, spike record --json-file, feature route --delta-file) are unchanged.
- artifacts-rule (row 3, no): take 'a row of edits.result'. Add two rows to ED.result, or answer edit_unmeasured for both: (a) a CRLF target is matched with its line ends folded to LF and written back CRLF, new_string included; (b) an old_string found only after curly/straight quote folding is applied, and new_string takes the file's quote style. Remove MultiEdit from 3.1, e::examples, the matchers, the atom lists and the lint and test constants (PR9-tools-2, without its 'byte-for-byte new_string' sentence). Judge file_path exactly as the hook gives it: absolute, dot segments resolved, links not followed, and it is where the file lands. Trailing whitespace needs no row, because hooks already see it stripped for non-.md/.mdx paths. F7 closes with these rows. Withdraw PR9-tools-3's claims about the typed path and the stray folder.
- rules-secrets (row 4, yes): as planned. The web and loopback-browser rows stay. Carry MCP test servers by --mcp-config: a project .mcp.json gives nothing under --strict-mcp-config.
- agents-product and agents-support (row 5, yes): as planned. Tools lines stay quoted and keep both spellings, because the plugin spelling resolves for the plugin's own server and the bare spelling when the project or user registers the same server. Withdraw PR9-agents-1 and do not demote the plugin-spelled twins.
- agents-analysis (row 6, yes on the check's rerun): as planned. skills-tools (3) does not write the method's path into the skill body.
- status (row 7, yes): as planned. Both launcher lines stay plain text, with no JSON fallback.
- rules-order (row 8): the model's Skill call fires no UserPromptExpansion, so not_typed gains no field. Scheduled prompts and other sessions' messages stay unmeasured; keep that open question, or ask the user before any intake rule relies on them. A late hook without onFailure lets the prompt run, so the 'no' branch applies: RO-3 blocks K1. Whether onFailure: block on this event ends the prompt is unmeasured.
- doctor (row 9, yes): D3's session source stands for a Bash child of a main session, a step and a sandboxed call. A true npm install and Linux stay open. A hook process of a session launched clean has no CLAUDE_CODE_EXECPATH, so D3 must not be read from a hook.
- doctor (row 10, yes from the check's legs): D6 and M8 as planned. settings.local.json beats settings.json (k10-d2), and M8's empty commit and pr in settings.json remove the platform trailer (k10-d1). Add PR9-session-3's command-line sentence, and a note that a model may still write its own 'Generated with Claude Code' line in a free-form commit.
- origin-manifest (row 11, agree): cut with ASCII_ONLY = False and leave section 3 item 2 unapplied. The digest is available on PostToolUse only (PreToolUse keys: name). It was measured at 105,895 bytes, not 110 KB. The Linux leg stays with origin-proof.
- gate-wave (row 12, yes): as planned, with no cap on a wave result. Shown up to 52,000 bytes.
- prelude (3) and schemas stage 2 (row 13, yes): use the text of schemas section 6. survey.config.tier_override is typed as a oneOf of null and an object, 'none' stays null, and S/survey.py::_tier_override is unchanged.
- P3's planning (row 14, no): take 'P3's design'. CLAUDE_CODE_SKIP_PROMPT_HISTORY=0 is read as unset (history and transcript are kept), so P3 must read the variable by truthiness. origin-manifest's session-records row ('non-empty means off') would wrongly report =0 as off; its builder should test truthiness, or the row should state which values it treats as set.
- e2e-smoke (row 15, yes on the check's rerun): the entrance stands as planned. The runner's calls carry agent_id, agent_type and the dispatcher's session_id; each async launch's PostToolUse carries the agentId; overlapping dispatches stay distinct; an agent's own Agent call carries its agent_type. Note that dispatches without run_in_background were launched async.
- E2 (P9-16, not a table row): rewrite E2RUN-2's problem statement around the shell-snapshot failure, citing pathcheck a.json/b.json and the check's zi, zs and zw. Mark PR9-session-1, PR9-tools-1 and PR9-agents-3 superseded. Keep probe.py's variable strip as hygiene only, not as the cause. Make run_attempt prepend <plugin>/bin to the PATH it hands the session (zp shows that survives the fallback). Narrow the stand-in test to assert the strip alone. The platform item names the mechanism and no variable list. PR9-agents-2 stands: probe.py adds --strict-mcp-config whenever user settings are off, which removes the plugin's own MCP servers.
- Before committing rewrite/spike/probes-round-9/, apply the redactions listed in CHECK.md section 5: the home name, the whole shell PATH in tools/P9-16, the per-user temporary folder, the kept credential_expires_at key and the over-long envelope lines. Delete .agents-scratch-tmp and session/20/.

## From the builds of wave 1 and the first real run, handed on after the planning close

- `status` (S2b, H9): `WR-records-locks-6`, `-7`, `-C2-1` (the state push's fault handling as one handler;
  a named hunk in `S/commits.py`); `WR-session-rules-10` and `-C1-1` (`hooks selftest` and `explain` on
  malformed or unreadable input); `WSR-2`. Texts: `rewrite/findings/pending/`.
- `hook-core` (H1): `E2RUN-9` (the rewrite of a vsdd call puts the plugin's `bin/` first on that call's
  path); `WR-session-rules-C2-1`; `WB-session-rules-2`; `WR-auto-allow-F1-2` (an `env_only` mode for
  `runner_helpers.launch` and `run_hook`), `WB-auto-allow-3` (`caller.MARKER_SCHEMA` names a file that does
  not exist), `WB-auto-allow-4` (the argument pattern of `ORCH-2` published; a named hunk in
  `rules/auto_allow.py`); from `gate-guard`: `WB-gate-guard-3` (with `Ctx.new_content` built, an
  Edit of a settings file is judged by its result; `test_p6`'s monkeypatch is retired) and `-4` (one home in
  the core for 'the program is the tool', the reader of a vsdd call and the plugin's root and name; the
  rule's names stay as aliases).
- `rules-order` (H5): `WR-walls-write-11`, `WR-walls-write-F2-2` (`WW-6`), `WB-walls-write-2`, `WSR-3`,
  `WR-gate-guard-11`, `E2RUN-6` part 3 (the blocked read-only command of the first real run goes into
  the corpus of ordinary commands); `WB-auto-allow-2` (major: a `cd` in a pipeline moves no later
  segment), `WR-auto-allow-F1-3` (the `CDPATH` limit of a bare relative `cd`), `WR-auto-allow-F1-1` (four
  filter-command rows for the corpus); from `gate-guard`: `WR-gate-guard-F2-1` (the four case
  commands quote their placeholders, or both loaders substitute quoted values; the rule unit's expected
  failure `test_wr11_foreign_tables_quote_the_placeholders` then passes) and `-F1-1` (two `uv run` entries
  for the corpus whose arguments are ancestors of the plugin).
- `delivery-pr` (G4a): `E2RUN-5` (a delivery called with no session leaves no `pr.merged` event).
- `jobs-rest` (G1): `ORCH-12`. (`WR-registers-spikes-C2-2`, the test of `tests/unit/test_jobs.py` that raced its job, was
  fixed by seam 3, which is on the trunk: nothing is left of it for you.)
- `spike-bounds` (H8): `WR-registers-spikes-14` with `-F1-1` (the asking step is not checked against the
  dispatch; `-F1-1` gives the fix and three acceptance tests).
- `schemas` (C1): `WB-records-locks-1`.
- `lint` (B0, B6): `WB-auto-allow-7` (`test_auto_allow_inputs.py::test_ties` is on the list of `CI-F2`);
  from seam 2: `seam-2-C1-1` (drop the literal 51 from `test_design_schemas_is_the_spec_schema_table`: the
  set equality holds the list, and the check's message is then the whole remedy; a hunk line is in
  `paths.txt`), `seam-2-C1-2` (`method_file_problems` reports the id-to-path sentence in a method with no
  `path`-form owner; SA-e carries the one departure), `seam-2-C1-3` (the `_spec_dir` helpers of
  `test_agent_files.py` and `test_seam_2_schema_names.py` give way to `design_path`; both are on `CI-F2`'s
  list). Texts: `rewrite/findings/results/widen-seam-2.json`, `result.still_open`. From `gate-guard`: a lint that
  refuses an unquoted placeholder in the shell text of a case file (`WR-gate-guard-F2-1`).
- `config-set` (S1): `widen-init-detect-r3-C1-1` (one more row of the differential test against `make`);
  `WB-catalogue-6` (a raw command such as `vsdd new` has no help form, and a value that is exactly the
  token `--json` is taken by the dispatcher's splitter).
- `walls-read` (wave 1, C2): `WB-gate-guard-1` (the note in `policy/walls.toml` names the code homes);
  `WB-catalogue-2` and `WR-catalogue-F1-1` (`vsdd path` of a walled id: a `[reveals]` entry or a stated
  limit, and `commands/path.md` says the command's own wall rule; a hunk line is in `wave-1/paths.txt`).
- What `catalogue` built as an interim and names for a later unit (its plan's 1.3, as built):
  `artifacts-rule` takes the specification lock in `validate` and `new` (until then `vsdd new` carries the
  interim rule on `.factory/specs`); `verdicts-rest` stamps a review report with `artifacts.next_id`
  (`vsdd new review-report` exits 2 naming the gap); `flags-core` adds the kind `flag` (its path is
  `_unknown` today); `survey-build` (wave 3) appends the status `proven` to `catalogue.STATUS_ROWS`, a row
  `(kinds, name, predicate)` with `predicate(root, entry, ctx) -> bool`; `team-records` mints inside a
  sync through `next_id`; `close-out` folds the private frontmatter emitters and number allocators, the
  two criterion readers and the four statements of delivered (`WB-catalogue-1`, `-3`, `-4`, `-8`).
- `survey-plan` and `survey-story` (S3, S4): what `cycles` built and left (`P3OPS-14`, `CL-R2`): the named
  hunk in `S/decisions.py` (`built=True` for `amend` and `open-spike`, `settlement_wants` before the record
  and `settlement_sync` after); the unit stays blocked while its decision's request is active; the route
  rows and `requests.requests_queued` in place of `route._request_queued`; the calls of `cycle_open`,
  `requests_reconcile`, the toolchain and `standing_prune`; the fenced survey code calls
  `cycles.own_spec_status` for the amendment mark. Until the hunk lands, settling `amend` or `open-spike`
  refuses `not_built`. The cycle id width has one name, `cycles.CYCLE_ID_MAX` (40).
- `survey-plan` (S3): `WB-registers-ideas-1` (major): the settle step of the `ideas` decision calls
  `registers.apply_selection(project, values, decided, *, config, wait=3.0)` with the decision's values and
  settled date, so that a registered idea leaves `proposed`; it raises `StoreRefused` (`bad_selection`,
  `duplicate_id`, `unknown_idea`) or `StoreCorrupt` before any write.
- `jobs-rest` (G1): the race of `test_job_outlives_killed_starter` (`WR-export-17` and four more records) is fixed by
  seam 3, which is on the trunk: the test holds its job behind a gate file. Keep that shape if you touch the test.
- `config-set` (S1): `WR-session-rules-F2-1` (the loader exposes public defaults for the hook strength and
  the auto-allow scope; `hooks/model.py` reads them in place of its own `DEFAULT_STRENGTH` and
  `DEFAULT_SCOPE`).
- `team-core` (M6): `WR-records-locks-F1-5` (it takes over both remote readings of the push:
  `commits.push_remote(root)`, with its refusal `remote_ambiguous`, and `mount.state_remotes`).
- `survey-plan` and `survey-story` (S3): `WR-records-locks-F1-4` (`commits.push(root)` replaces
  `checkpoint._push_gap(root)`; `admit` asks `locks.lock_holder`; the five direct reads of
  `delivery.merged_sha` become `decisions.story_done` at close-out).
- `hook-core` (H1): `WB-walls-write-3` (the Path classes sentences of `topics/rule-model.md`, word for word
  in the finding).
- `status` (S2c): `WB-walls-write-4` (the remedy test of `method_grant_unread`, once `rules-order` has
  flipped the `@<method>` grants).
- `hook-core` (H1): `observe` is not in your tree: it is in its last fix pass in its own worktree and lands
  before you close. Document the seven OBS-1 rows in `rewrite/spec/tables/event-types.toml` as your plan
  says. The exemptions of `tests/unit/test_observe_event_types.py` (`KNOWN_UNDOCUMENTED`, the
  expected-failure mark) are emptied in a round after your unit is replayed above `observe`
  (`wave-2/ORDER.md` 8, "`hook-core` and `observe`"); name that as owed in your return.
- `hook-core` (H1): `gate-guard` and `auto-allow` are not in your tree either. What the lines above ask of
  their files (the named hunk in `rules/auto_allow.py`, the retired monkeypatch of `gate-guard`'s `test_p6`,
  the aliases in `rules/gate_guard.py`) is owed when your unit is replayed above them: build your own side
  (the public names and homes in the hook core) and list each of those three as deferred, with the unit
  and the file.
- `agents-support` (A5): `WB-export-4` (XF4): where your method first cites `assets/demo/demo-ci.yml`,
  confirm its five steps by parsing the file, the vhs-action pin of 2026-11-25 among them.
- `jobs-rest` (G1): `WR-observe-F2-2` (your hunk of `tests/unit/test_env.py`:
  `test_stop_products_by_subject_session_and_ports` saw `stop_products` answer `[]` under load for a product
  whose port `product_ports` had just answered; pin down which side races).
- `lint` (B6): `WB-preview-3`: with L-SKILL, L-XREF and L-DEAD built for every skill directory, tests 1 and 2 of
  `tests/lint/test_preview_skill.py` shrink to the preview's own facts (the roster row, the guide classes, the
  file list); name the hunk in your return.
- `rules-secrets` (H2, with its hunks in `R/auto_allow.py`): `ORCH-13`: the plugin-read row also approves a `Read`
  under the plugin's `skills/` directory (the preview skill reads `skills/preview/guide.md`, and a person is
  prompted for it today); one name in `_plugin_read`, a row in the case table, the sentence of
  `spec/rules/auto-allow.md`. Text: `rewrite/findings/sources/extra-orchestrator-widen-wave1.json`.
- `rules-order` (H5): `widen-gate-guard-r4-C2-3`: `tests/hooks/test_tests_first.py::test_heredoc_opener_line_keeps_its_tail`
  goes through the runner's 4 s deadline and fails under load (`tests-first/runner_timeout`); the test takes the
  deadline out of what it measures (the row's deadline patched for its calls, or the verdict asserted through
  `vsdd.rules.tests_first.check` in process); the deadline stays measured in the runner's own tests.
- `hook-core` (H1), for the round that follows its replay above `observe`: beside the exemptions it takes out of
  `tests/unit/test_observe_event_types.py`, the scan's two open classes: `STACK-observe-1` (an import in a nested block of a
  function, a wrapper imported inside the calling function, a module imported inside a function and used as
  `module.NAME`: one lookup of the imports in force at the emit) and `widen-observe-r3-C1-1` (`module.NAME` is never
  resolved; `import pkg.m as m` is not read). Texts: `rewrite/findings/pending/outcomes--orchestrator-widen-observe.json`.
- `lint` (B6): `widen-ci-r3-C2-1` (major): `coverage_problems` and `second_coverage_problems` of
  `tests/lint/test_ci_workflow.py` each refuse a `testpaths` list in which one entry lies under another (it cannot be
  measured); example E2c. Text: `rewrite/findings/pending/outcomes--orchestrator-widen-ci.json`.
- `survey-story` (S3, S4): `widen-cycles-r4-C2-1`: with the not-built branches of the settlement gone, the staged
  'no spikes module' case of `test_cycles_settlement.py::test_t11_reconcile_and_not_built` goes with them; if a branch
  stays, the case runs while the spike request is still active and asserts its status.

## From the planning close of wave 3 (`rewrite/plans/widen/wave-3/RESOLUTIONS.md` section 3, item 4), each a correction of a wave 2 plan at its cut

- `spike-bounds` (H8): the step-key admission, which is the fix of `WR-registers-spikes-14` and `-F1-1`
  (`rewrite/plans/widen/wave-3/ORDER.md` 9.3), as probe P10-13 corrected it (round 10:
  `rewrite/spike/probes-round-10/CHECK.md` sections 2 and 6; platform item 108,
  `rewrite/spec/topics/platform-proven-8.md`; finding `PR10-steps-1`). What 9.3 says of the run
  record does not hold: `workflows/wf_<run id>.json` does not exist while a step runs, and the `SubagentStart`
  payload carries no label. No reader of the run record is built. Instead: the schema `spike-admission` gains an
  optional property `step` (string). At a workflow step's first guarded `PreToolUse` (not at its
  `SubagentStart`, where the line may not be written yet) the hook reads the step's label from the step
  journal: the file `journal.jsonl` in the directory that holds the step's transcript `agent-<agent_id>.jsonl`,
  the line of type `started` whose `agentId` is the payload's `agent_id`, its `label`. A label that matches
  `^spike \d+: (.+)$` records an admission of that agent with `step` set to the group. `spike open --run <id>
  --step <key>` refuses `asker_mismatch` when an admission of the calling agent names another step. The journal
  is an undocumented platform file: a missing or unreadable file, a missing line or another shape is no error
  and no block; the runner then keeps today's reading (an admission with no step), and
  `rewrite/spec/rules/spike-bounds.md` says so in its limit. The file `agent-<agent_id>.meta.json` beside the
  transcript holds the same label as `description`; it is not read. Whether this way is taken is with the user
  (`rewrite/STATE.md`, item 24): it is the default at your cut, and a later line of your notes on it holds over
  this one.
- `agents-builders` (A4): RB-5 of wave 3's planning: the commit sentence of `plugins/vsdd-factory/methods/tdd.md`
  and of each other method of yours that commits ("Git writes: ...") holds the words "with no attribution
  line". A later rule (bash-git, wave 3) refuses a commit whose message carries an AI attribution line, and
  each builder commit that carries the model's own "Generated with Claude Code" line would be refused once.
- `agents-support` (A5): RB-5 of wave 3's planning: the commit sentence ("Git writes: ...") of each method of
  yours that commits holds the words "with no attribution line", for the reason the builders' methods have it:
  a later rule (bash-git, wave 3) refuses a commit whose message carries an AI attribution line.
- `rules-order` (H5): RB-1 of wave 3's planning: in `rewrite/spec/rules/merge-guard.md`, "runs `gh pr merge`"
  becomes "runs the host tool's merge command (`host.MERGE_ARGV`)".
- `lint` (B6): ST-4 of wave 3's planning: `AF.subcommand_problems` and `SL.mention_problems` collect spans by
  `` `([^`]+)` `` over a whole text, so a span after a fenced block is never checked: both take the blocks out
  first and read them by their lines; T15 gains the case "a misspelt command in backticks after a block is
  found".
- `verdicts-rest` (G3): a walk of `.factory/holdout/evaluations/*` takes only names that match `CYCLE_ID_RE`;
  `_spikes` (the folder a later unit of wave 3 adds for walled spikes) is none. And the join over
  `ITEM_SOURCES` gets the public name `verdicts.items(root, workflow, subject) -> list[str] | None`, so that
  the survey of wave 3 needs no hunk there.
- `status` (S2c): a walk of `.factory/holdout/evaluations/*` takes only names that match `CYCLE_ID_RE`;
  `_spikes` is none. Your `spike_worktrees` repair is one callable in a file a later unit can name (the survey
  upkeep of wave 3 calls it). The example of `rewrite/spec/topics/status-report.md` reads `"command": "wave"`
  (SC-2).
- `lint` (B6): `ORCH-15`: the two `astral-sh/setup-uv` steps of `next/.github/workflows/ci.yml` restore and save a
  GitHub Actions cache (the action's `enable-cache` defaults to `auto`, which is true on a hosted runner for a
  push that is no tag push), while the lint's T12 says a job downloads nothing cached and G8 looks only at
  `actions/cache` and `actions/download-artifact`. Give both steps `with: enable-cache: false` and widen G8 to
  that input (a hunk in `tests/lint/test_ci_workflow.py` beside CI-F1's; name it in your return). Text:
  `rewrite/findings/sources/extra-orchestrator-next-yml.json`. The root `.github/workflows/next.yml` is generated
  from `ci.yml` by the orchestrating session after you land (`rewrite/tools/gen_next_yml.py`); you never edit it.
  Keep `ci.yml`'s steps in block style, and say in your return which run lines you add or change call git.
- `jobs-rest` (G1): `ORCH-18`: `tests/unit/test_jobs.py::test_escapee_of_an_earlier_attempt_neither_delays_nor_authorises`
  asserts an absolute bound of 5.0 s and took 8.03 s in a whole-suite run under load (3 s alone). Make it measure
  what it guards against a control in the same run, or in process; the break (the attempt waits for the escapee)
  still fails. Text: `rewrite/findings/sources/extra-orchestrator-next-yml.json`.
- `lint` (B6): `ORCH-19`: tests that start the real launcher leave Python's bytecode under the person's real cache
  folder (`launch.sh` sets `PYTHONPYCACHEPREFIX` under `${XDG_CACHE_HOME:-$HOME/.cache}/vsdd-factory/pycache`, a tree that
  mirrors each source path, and every temporary copy of the plugin is a new path): 1.5 GB in four days. The
  environment that `tests/hooks/runner_helpers.py` builds for `launch` and `run_hook` gets an `XDG_CACHE_HOME` under
  the test's own temporary folder (a named hunk in that file), and a check fails a run that wrote under the real
  cache folder. Text: `rewrite/findings/sources/extra-orchestrator-next-yml.json`.
- `baseline` (G7): `WB-config-set-7`: `rewrite/spec/commands/gate-ingest.md` says the ingest gate passes at "the configured
  share" and no key of the key list holds such a share: name the key that holds it, or state the fixed share. Text:
  `rewrite/findings/sources/extra-widen-config-set.json` (on the trunk once the unit config-set has landed).
- `hook-core` (H1), for the round that follows its replay above the unit config-set: `WR-config-set-F2-1` (`hooks/model.py`
  binds `DEFAULT_STRENGTH` and `DEFAULT_SCOPE` from the loader's public pair; the comment says they are derived) and
  `WB-config-set-4` (`[coverage]` and `[perf]` join the fingerprinted sections and `records/config-fingerprint.md`).
- `hook-core` (H1), for the round that follows its replay above the unit team-core: `D33-2` part 1 (`[team]` joins the
  fingerprinted sections and `records/config-fingerprint.md`), with `[coverage]` and `[perf]` of `WB-config-set-4`.
- `lint` (B6), for its next round: `WR-team-core-C1-2`: the check `launcher_inert_outside_factory_projects` of
  `tools/check.py` holds the inert path to 500 ms of wall-clock time and fails under load (1,303 ms measured; it passes
  alone): judge what the inert path does (a stand-in `uv` or `python` on the path records any call; nothing is touched)
  in place of the time. Text: `rewrite/findings/sources/extra-widen-team-core-confirm.json` (on the trunk once the unit
  team-core has landed).
- `rules-order` (H5, H7): from the unit hook-core (H1): `WR-hook-core-F1-2`: `hooks/writes.py` imports
  `free_text_value_words` from `.shell` and never uses it (ruff F401 under the default rule set): drop the name from
  the from-import when you rewrite the file. Text: `rewrite/findings/sources/extra-widen-hook-core-fix.json` (on the
  trunk once the unit hook-core has landed).
- `jobs-rest` (G1): a further sighting of `WR-observe-F2-2` (`widen-hook-core-r3-C1-4`):
  `tests/unit/test_env.py::test_stop_products_by_subject_session_and_ports` failed in the whole-suite run of
  hook-core's third round (`assert [] == ['demo-2']` at line 924, a load average of about 450) and passed alone in
  3.7 s. Text: `rewrite/findings/sources/extra-widen-hook-core-r3-confirm.json` (on the trunk once the unit
  hook-core has landed).
- `hook-core` (H1), its fourth round (`widen-hook-core-r4`, launched 2026-11-28 07:13, before the unit lands): on the
  tree replayed above `gate-guard`, `auto-allow`, `preview` and `config-set` the unit's cross test with `auto-allow`
  failed (`STACK-hook-core-2`: the rule has no `ARGUMENT_PATTERN`), so what the unit owes above the landed units is
  built in that round and not on the trunk afterwards: `WB-auto-allow-4`, `WB-gate-guard-3` and `-4`,
  `WR-config-set-F2-1`, what is left of `WB-config-set-4` and `D33-2` part 1 (`SECTIONS` already holds `team`,
  `flags`, `coverage` and `perf`), and the three findings its third confirmation left
  (`widen-hook-core-r3-C2-1`, `-C2-2`, `-C1-3`). The lines above that speak of a round following its replay are
  carried by it.
- `wave-checks` (G6a): from the unit gate-wave: `WR-gate-wave-C2-2`: with your first row that runs in its own tree
  (mutation), extend `tests/unit/test_gate_wave_job.py::test_kill_mid_measure_is_bounded` to two lanes running, as the
  plan's 5.2 first kill row asks: kill the worker mid-measure; the next attach kills both command groups, removes the
  key's `_tmp-*` trees, forces `.worktrees/_integration` and finishes within 60 s (a named hunk). Text:
  `rewrite/findings/sources/extra-widen-gate-wave-confirm-2.json`.
- `jobs-rest` (G1): from the unit gate-wave: `WB-gate-wave-5` (a product that `vsdd env start` runs for a subject
  that is no story stands in the project root, and the wave gate's rounds force `.worktrees/_integration` beneath it:
  pin the product's working directory to a tree the gate does not force, or state the limit), and a further sighting
  of `ORCH-18`'s test (`WR-gate-wave-C2-3`: `assert 5.39 < 5.0` at a load average near 500; it passed alone).
  Texts: `rewrite/findings/sources/extra-widen-gate-wave.json` and `-confirm-2.json`.
- `baseline` (G7, G2): from the unit gate-wave: `WR-gate-wave-F1-1` (`gatelib` gets the public name `base_cases`
  beside the private one, as promise N2 names it; `gate_wave` then reads the public entry, and the expected-failure
  mark of `tests/unit/test_gate_wave_cli.py::test_gatelib_exposes_base_cases` goes: a named hunk) and
  `WB-gate-wave-3` (a JUnit report without a file attribute: the wave gate's suite finding is located by the
  classname-prefix rule of the junit module before it falls back to `.factory/factory.toml`). `gates/gatelib.py`
  is yours and the unit gate-wave holds one hunk in it (the helper `serve_own_run` has its public name). The cross
  test `tests/cross/test_baseline__gate_wave.py` is gate-wave's and runs for the first time on your tree; the round
  `fix-gate-wave` corrects it first (`WR-gate-wave-15`). Texts: `rewrite/findings/sources/extra-widen-gate-wave.json` and `-fix.json`.
- `status` (S2c): from the unit gate-wave: `WB-gate-wave-7`: `jobs.prune`, or the checkpoint's sweep, removes the
  `.worktrees/_tmp-*-<key>` trees and the `.factory/local/tmp/<key>.*` files of a job key that holds no lock and is
  older than the retention window. Text: `rewrite/findings/sources/extra-widen-gate-wave.json`.
- `schemas` (C1), for its next round: from the unit gate-wave: `WB-gate-wave-8`: the evidence schema declares the
  wave record's own fields (`base`, `table`, `checks`, `failed`). Text: `rewrite/findings/sources/extra-widen-gate-wave.json` (on the trunk
  once the unit gate-wave has landed).
- `survey-story` (S3, S4): from the unit survey-plan: `widen-survey-plan-r3-C1-2` part 2 and `widen-survey-plan-r3-C2-2`:
  the default events directory gets one home. `vsdd/events.py` gains `events_dir_default(project_root) -> Path`, used as
  `events_dir_for`'s last line; `state/surveys/notify.py::_failed`'s fallback calls it in place of the retyped path
  (`test_t22_an_unresolvable_events_directory_is_loud` stands; break: another literal in the fallback); the case
  environment of the hooks selftest (`cli/cmd_hooks.py`) sets `VSDD_EVENTS_DIR` to `str(events_dir_default(root))`, with a
  unit test that `events_dir_for(root) == events_dir_default(root)` when the variable is unset and a selftest test that a
  case's events land under it. Three hunk lines stand for you in `paths.txt`. Texts:
  `rewrite/findings/sources/extra-widen-survey-plan-r3-confirm.json` and `-confirm-2.json` (on the trunk once the unit
  survey-plan has landed).
- `importer` (S5): from the unit survey-plan: `WB-survey-plan-1`: route row 4's 'could run' test is the feature frame's
  baseline predicate, and a closed standing import or ingest closure with an approved standing spec decision stood in
  for the baseline record until the unit baseline read it. You write an import's baseline by your own path (P5): show by
  a test that a project imported that way passes row 4 before its measurement story, with baseline on your tree, or
  name the limit on the route's page. Text: `rewrite/findings/sources/extra-widen-survey-plan.json`.
- `rules-secrets` (H2): from the unit hook-core: the remainder of `STACK-hook-core-2`, a hunk in
  `tests/cross/test_auto_allow__hook_core.py::test_reader_takes_what_the_pattern_takes`: `body_pool` gains the blank
  (`safe + " \x01\x7fé~$&|>"`), so that the differential draws quoted bodies with a blank as its docstring says, and
  the test asserts that the reader and the core's pattern agree on `a='x y'` and `'a b.c/d'`. Break: `' '` added to
  `_SINGLE_FORBIDDEN` fails the cross test. No product code changes for it. Text:
  `rewrite/findings/outcomes/widen-hook-core-r4-confirm-2.json` (on the trunk once the unit hook-core has landed).
- `doctor` (T1): from the unit delivery-pr (G4a): `WB-delivery-pr-2`: the gh double answers a pull request's live
  branch head and computes `mergeable` anew unless a test pins the value (`control.force` with `mergeable`,
  `control.pin_next` for the next create). Keep the live head as the default in your hunk of the double. Text:
  `rewrite/findings/sources/extra-widen-delivery-pr.json`.
- `jobs-rest` (G1): from the unit delivery-pr (G4a): the remainder of `E2RUN-5`: a delivery with no session (a person
  at a terminal) writes its `pr.merged` event under the fixed name `terminal`; the job events `job.started` and
  `job.done` of such a delivery are still to be written in the job layer, under the same name. Acceptance: with no
  caller marker and no session, both events are left. Text: `rewrite/findings/outcomes/widen-delivery-pr.json`.
- `spike-bounds` (H8): landed tests stand in the module you ship. `tests/unit/test_registers_spikes_limits.py` and
  `test_registers_spikes_open.py` (the unit registers-spikes) put a stand-in under `sys.modules['vsdd.hooks.admissions']`,
  written when the module did not exist. With your real module on the tree, run those files in one process with your
  own tests before you report. A stand-in that replaces a whole module breaks every other reader of that module in the
  same test (seen three times in this wave: `config-set` with `team-core`, `gate-wave` with `gate-plan`, `delivery-pr`
  with `team-core`): where one of those tests fails or no longer tests anything, it patches the one attribute of your
  real module instead (a named hunk in that test file; say it in your return), with the real result types.
- `artifacts-rule` (H4): landed tests stand in the module you ship. `tests/hooks/test_hook_core_ctx.py` (the unit
  hook-core) puts a stand-in under `sys.modules['vsdd.hooks.edits']`, and `Ctx.new_content` raises its
  `ContextUnavailable` while that module is absent (gate-guard's `test_p6` asserts `settings_unmeasured` on that
  ground, through real payloads). With your real `hooks/edits.py` on the tree, run `tests/hooks/test_hook_core_ctx.py`
  and `tests/hooks/test_gate_guard_paths.py` in one process with your own tests before you report: a stand-in that
  replaces the whole module must become a patch of one attribute of the real one, and a test that asserted the
  absent-module answer states what is true once the result can be computed (named hunks; say each in your return).
- `wave-checks` (G6a): from the round fix-gate-wave: (1) a departure from promise 3.3 of the unit gate-wave that your
  rows are built to: a finding's key is cut by one cutter, `treejob._key_of`, over 190 characters (not 200) or when it
  holds a quote, a backslash, a C0 control or DEL: a 173-character head with those characters replaced by `_`, then `~`
  and 16 hex of the SHA-256 of the whole key; the check of a finding is carried with it (`Measured.check_of`, the
  private `_check` that `fixstories._body` reads), never parsed from the key's tail. Build your rows through
  `treejob.finding`. (2) `fix-gate-wave-C1-1`, yours with five hunk lines in `paths.txt`: the guarantee that a key is
  carried verbatim on a fix story's source line becomes the reader's own rule, in one public predicate
  `treejob.carried(key)` (true only when `source: "<key>"` is one line by `str.splitlines`, within the flat-line limit,
  and `frontmatter.parse` reads it back as exactly the key); `_key_of` returns a carried key as it is and digests any
  other (every character that is not printable, a quote or a backslash replaced by `_`); `fixstories._one` answers a
  refusal line for a key that is not carried, before the lookup and the write; `_UNSAFE_KEY` and the test's
  `_UNSAFELY_CARRIED` go; the sentence of `rewrite/spec/commands/gate-wave.md` about a key that cannot be carried, the
  docstring of `fixstories` and the comment of `test_source_round_trips` state the read-back rule;
  `fix::source_round_trips` becomes a generated differential (a fixed seed, a few hundred keys over an alphabet with
  `"`, `\`, the pair `\"`, U+0085, U+2028, U+2029, tab, CR, U+00A0, non-ASCII letters and spaces) through both doors:
  a raw key is either answered as a line or stored, read back equal, served again under the same id and given back
  by `story_unit.build(...)['fixes']`; every key `treejob.finding` makes is served. Breaks: the read-back clause dropped
  (a second call mints a second story); the old character class back in `_key_of` (a path with U+2028 becomes a
  line). (3) Two nits beside it: the comment near `gate_wave.py` line 740 still says 'the key's 200-character cap';
  `treejob` imports the artifacts module's private `_FLAT_LINE_LIMIT` (leave it: the name is another unit's). Texts:
  `rewrite/findings/sources/extra-fix-gate-wave-confirm.json` and
  `rewrite/findings/outcomes/fix-gate-wave-confirm-2.json` (on the trunk once the round has landed).
- `spike-bounds` (H8, with its hunks in `H/paths.py` and `R/read_walls.py`): from the round fix-walls-read (H3):
  `fix-walls-read-C1-3`: the physical form of a typed path is derived three times (`paths._forms`,
  `read_walls._read_tool`, `reads.search_root`); they agree today. `hooks/paths.py` gains
  `physical_form(raw, where) -> Path | None`, built from `_forms`' raw branch (the realpath of the typed text joined to
  `where`; None without a `..` component); `_forms` calls it, `read_walls._read_tool` calls it with `ctx.cwd`, and
  `reads.search_root` calls it on the joined text (a hunk in `hooks/reads.py`, added to `paths.txt` at your cut). Tests
  that must stay green: T10's link Read, T12's `src/link` rows, `test_walls_write_rule.py::test_dotdot_after_symlink_write_blocks`.
  Break: the helper's `..` test dropped fails all three. And a departure of walls-read 3.2 that your rows are built
  to: `reads.search_root` returns three values, `(lexical, physical, rest)`, and a search root is judged at every form.
  From the round's second round (2026-11-28), also yours: `fix-walls-read-r2-C2-1`: `_spike_block` resolves each
  candidate path and tests it against the unresolved `Path('/tmp')`; on macOS `/tmp` resolves to `/private/tmp`, so the
  spike runner's `Read` of `/tmp/x` is refused `spike_walls_unbuilt`, against D11. Your replacement of `_spike_block`
  tests against the resolved `/tmp` (`paths._slash_tmp()`, given a public name); T21 gains the spike runner's `Read` of
  `/tmp/walls-read-spike/x`, passing; break: `Path('/tmp')` left unresolved (on Linux the row reads through a link to
  the temporary root, so that the break fails there too). **Not yours, and not to be touched:** the reader of a `Grep`
  glob in `rules/read_walls.py` (`_grep_glob_form`, `_glob_overrides`, `_gitignore_match`, `_parts_match`,
  `_wildmatch`) and its tests: the round `fix-walls-glob` on the trunk rebuilds it (`fix-walls-read-r2-C1-2`) while
  you build, and you meet its change when your unit is replayed.
  Texts: `rewrite/findings/sources/extra-fix-walls-read-confirm.json` (on the trunk once the round has landed).
- `survey-story` (S3, S4): from the spec round of 2026-11-28 (`widen-spec-round-2-C1-6`), in your hunk of
  `rewrite/spec/commands/checkpoint.md`: the notify contract has one home now, `rewrite/spec/config/notify.md`. Lines 53
  to 54 of the checkpoint page become 'a configured [[config:notify]] channel sends one notification for each decision
  this call opened; a failure is a `notify.failed` event, never silence', and the D12 bullet becomes '- D12: when a
  decision opens, the configured channel sends one notification, as [[config:notify]] states.'

- `survey-story` (S3, S4): from the unit baseline (G7, G2): `WB-baseline-SP-1`: `rewrite/spec/commands/survey.md`
  says that the survey's story stage calls the baseline's take job for a baseline nobody measured (keyed by the
  commit; its answer rides in the stage's metrics) and that its remeasure passes `at` when a red stage is at an
  earlier commit; `rewrite/spec/topics/story-life.md` links `[[record:baseline]]` at the stage where the baseline
  is taken.
- `importer` (S5): from the unit baseline (G7, G2): `BL-2`: an import writes its contract ids through
  `baseline.create(contracts=...)`; an ingest's record is created with none, and nothing refills them. If your
  import path can hand the recovered ids to `create(replace=True)` at its settle point, build it with a test that
  the baseline's `contracts` list is non-empty; else say so in your return: `survey-build` of wave 3 holds the
  ingest's half.
- `jobs-rest` (G1): from the unit agents-support (A5, A1): `WB-agents-support-5`: in
  `rewrite/spec/topics/long-commands.md`, the paragraph that begins "The platform's notice at that moment" says the
  re-run rule is given "in the clerk's rules, where it applies to the job commands the clerk relays"; the clerk's two
  shipped sentences cover `story deliver` only, and the clerk cannot know which other command is a job. The clause
  becomes "`story deliver`, until the relay says which command is a job" (the unit's D7; the relay's own line is
  `prelude`'s, wave 3).
- `jobs-rest` (G1): from the unit wave-checks (G6a): `WB-wave-checks-4` (its plan's WC-4): a wave check that runs in
  a tree of its own leaves `.worktrees/_tmp-<check>-<job key>` and files under `.factory/local/tmp/<job key>.*`; the
  frame removes them on the next run of the same job, and nothing removes them when that job is gone for good (a
  killed worker, another head). Your reaper removes a `_tmp-*` tree and the temporary files whose recorded job no
  longer exists, or you say in your return why that belongs to the status sweep (S2c) and write the finding for it.
- `agents-architect` (A2b): from the unit agents-product (A2a): the architect's half of `WB-agents-product-2` (its
  D8): `methods/requirements.md` pins a `## Criticality` section in `prd.md` that states each capability's
  criticality; your `architecture` method gives each `[[module]]` row of `modules.toml` the highest criticality of
  the capabilities it serves, and the module map's spec page says so (the sentence for `rewrite/spec/artifacts/prd.md`
  is the spec round's). And from its third round (`WR-agents-product-C1-1`): `methods/intake.md` names the
  architect's fixed-name files by their registry places (`overview.md` and `modules.toml` under the architecture
  directory), and its lint derives those places from `policy/artifacts.toml`: your methods name the same places, and
  a test of yours never types a place the registry gives.
- `rules-order` (H5): from the unit agents-analysis (A3): `WR-agents-analysis-12` with `-F1-1`: two read-only commands
  the codebase-analyzer may improvise to count the source files it covered are refused at the project root as
  `merge-guard`/`opaque_git`, measured through the real hook runner with the full registry: `wc -l $(git ls-files
  src)` and `for f in $(git ls-files src); do wc -l "$f"; done`. The pipe form `git -C <root> ls-files -z | xargs -0
  wc -l` passes, and `methods/ingest-broad.md` names it. Your M2 lists `$(git ...)` substitutions as blocked by
  design: either both commands join the corpus with caller `vsdd-factory:codebase-analyzer` and a `[[corpus_block]]`
  naming `merge-guard`/`opaque_git`, or the reader takes a substitution whose only git segment is a read verb
  (`ls-files`, `log`, `show`, `rev-parse`, `diff --stat`) with no `-C` and no `cd` as plain. Texts:
  `rewrite/findings/sources/extra-widen-agents-analysis-review.json` and `-fix.json`.
- `spike-bounds` (H8): from the unit agents-analysis (A3): `WB-agents-analysis-3`: the corpus's `where` takes `root`
  and `worktree` only, and the spike runner's working directory is the platform's throwaway worktree, which is
  neither; the three entries `agents-analysis-1` to `-3` stand at `root`. Give the corpus loader a third `where` for
  a spike worktree (a hunk in seam 1's loader), or say in the corpus's head note that spike-runner entries stand at
  root as the nearest mount and why that does not understate your rule. With it the remainders of `PR3-4` (the wall
  probe that verifies the shell route) and `S5P-N7` (your bounds over the runner), and the cross test
  `tests/cross/test_spike_bounds__agents_analysis.py`, which skips until your row is in the shipped registry and
  first runs on your tree: make it pass as written, or say in your return why a line of it is wrong.

## The root workflow, for every unit that changes `next/.github/workflows/ci.yml`

- The root `.github/workflows/next.yml` is generated from `ci.yml` by `rewrite/tools/gen_next_yml.py`, which the
  orchestrating session runs after your unit lands; you never edit the root file. Write a job's steps in block
  style (a `setup-uv` step in flow style is refused by the generator's proof). The generator refuses, for a person
  to decide: a step's `working-directory`, a job's `defaults`, `volumes`, `hashFiles(`, the workspace variables,
  checkout's `path` and `repository`, an action it does not know, and any line of a run text that names `git`
  until that line has been read and added to its reviewed list. So say in your return which run lines of your job
  call git, and for each whether it behaves the same when the working directory is `next/` and the repository's
  top level is one level up.

