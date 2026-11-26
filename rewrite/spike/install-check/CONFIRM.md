# Marketplace install check: confirmation of the fix round

I checked the fix round of findings INST-2, INST-4, INST-5 and INST-6 on 2026-11-25. I did not take the
fixer's word: I cloned `https://github.com/bohica-labs/claude-mp` again, applied `PATCH.diff`, and ran the
check step verbatim myself. My scratch directory is `/Users/jmagady/.vsdd-installs/ic-confirm.rst9vD`; the logs
are in its `logs/` folder. Nothing was pushed, no pull request or issue was touched, and the scratch clone has no
`origin` remote. In this repository I wrote this file and the two findings files named at the end.

Setup: `main` is still `ce3793a87d20dfac42e1781a2931714d6d2a8307` (`logs/00-clone.log`). I used claude `2.1.332
(Claude Code)`, git 2.50.1, and `/usr/bin/jq` `jq-1.7.1-apple`, which is the jq the clean-room `PATH` finds
first. I also used actionlint, shellcheck and yq 4.52.2.

**Clean room** (`clean.sh`). It starts from `env -i` and sets only:

- `HOME`: a new, empty directory for each run
- `TMPDIR`: a new, empty directory for each run
- `CLAUDE_CONFIG_DIR`: a new room for each run
- `PATH`, `LANG` and `TERM`
- `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_TERMINAL_PROMPT=0`

Inside the room, `git config --list` printed nothing. Every one of the 16 fake `HOME` and `TMPDIR` directories is
still empty. After leg P1, `claude plugin marketplace list` in its room shows only the built-in directory and
`claude-mp` (`logs/30-P1-list.log`). Every trial edit of `marketplace.json` was put back after its leg, and the
runner script checked that with `cmp`.

## Verdict

| Finding | Result |
|---|---|
| INST-2 | **Dealt with.** COMMANDS.md states the `file://` rule in the rehearsal recipe. The quoted rejection is in the builder's `run2-n4.log`. |
| INST-4 | **Dealt with in the workflow.** Both assertions pass on a correct entry and fail on a wrong one, including with an annotated tag and over https. The release rule is already in `plugin-release.md`. The fix brings one new problem (INST-C-1) and leaves the spec out of step with the workflow (INST-C-3). |
| INST-5 | **Not fully fixed.** Some corrections are still wrong or say more than the logs show (see below). |
| INST-6 | **Dealt with.** The workflow sets `permissions: contents: read`, pins `CLAUDE_CODE_VERSION: "2.1.332"` once at the top, and still prints `claude --version`. `install.sh` accepts a VERSION argument (it checks it against a version pattern, then runs `claude install "$TARGET"`). The 2.1.332 release manifest lists `linux-x64`. The install step itself has not run anywhere. |
| New | INST-C-1 (a workflow regression), INST-C-2 (new overclaims in RESULTS.md), INST-C-3 (the spec does not describe the workflow) |

## PATCH.diff

- One file: `.github/workflows/install-check.yml`, a new file of 130 lines. The diff is 136 lines and 6122 bytes.
- `git apply --check` is clean on `ce3793a`.
- The applied file's blob is `2f85103a4cfc60d7b59cc2a5f5c7adb327228b9e`, which matches the diff's `index` line.
- The applied file is byte-identical (`cmp`) to the mirror copy at `.github/workflows/install-check.yml`.
- `git diff --cached` of the applied file reproduces `PATCH.diff` byte for byte.
- No trial edit and nothing for the private source is in it. A search found no `secrets.`, token, skip,
  `continue-on-error`, `insteadOf` or credential helper.
- `actionlint` exits 0, and `shellcheck -s bash` on the extracted step exits 0. My extracted step is identical to
  the fixer's `workflow-step.sh`.

## Runs: the check step, verbatim, in the clean room

I extracted the step's `run:` script from the applied YAML with `yq` and ran it from the clone. Each leg had one
trial edit of `marketplace.json`.

The mirror is `git clone --mirror file:///Users/jmagady/dev2/vsdd-factory`, with three tags:

- `cf-lw-old`: lightweight, at `486b6835`
- `cf-lw-trial`: lightweight, at `6d2ae47e`
- `cf-ann-trial`: annotated, at `6d2ae47e` (tag object `ca888c97`)

The plugin path in the mirror is `next/plugins/vsdd-factory`, and its version is `1.0.0` at both commits.

The real `v1.0.0-rc.25` and `v1.0.0-rc.24` tags are annotated tags. Over https, with no credential, they peel to
`51023185` (the tip of `main`) and `89f6f87c` (`logs/21-https-tags.log`).

Every leg except C, N1 and N2 has `secops-factory` removed, so that a leg can exit 0. I compared each leg's
installed tree with `git ls-tree` of the commit it should have installed.

| Leg | Entry `ref` / `sha` | Exit | What the step printed | Installed (`gitCommitSha`, tree) |
|---|---|---|---|---|
| C | the marketplace as it stands | 1 | `vsdd-factory@1.0.0-rc.25: installed, validated, …` then `✘ Failed to install plugin "secops-factory@claude-mp": … fatal: unable to get password from user` | `51023185`, tree equal |
| P1 | `cf-lw-trial` / `6d2ae47e` | 0 | `installed record gitCommitSha equals marketplace entry sha`; `marketplace ref cf-lw-trial resolves to the entry sha …` | `6d2ae47e`, 127 files equal |
| P2 | `cf-ann-trial` (annotated) / `6d2ae47e` | 0 | both assertion lines | `6d2ae47e`, equal |
| P3 | none / `486b6835` (**the sha-only leg**) | 0 | sha line; ref/sha check skipped, as designed | `486b6835`, 41 files equal |
| P4 | https, `v1.0.0-rc.25` / `51023185`, version rc.25 (the X1 shape) | 0 | both assertion lines | `51023185`, 1278 files equal |
| F1 | `cf-lw-trial` / `486b6835` | 1 | `ref/sha disagreement … resolves to: 6d2ae47e… but the entry pins sha 486b6835…` | `486b6835`: the sha won |
| F2 | `cf-ann-trial` / `486b6835` | 1 | disagreement; the resolved list shows the peeled commit and the tag object | `486b6835` |
| F3 | `cf-no-such-tag` / `6d2ae47e` | 1 | `ref/sha assertion for vsdd-factory: cf-no-such-tag not found in …` | `6d2ae47e`: a missing ref is ignored silently |
| F4 | https, `v1.0.0-rc.25` / `89f6f87c`, version rc.24 | 1 | disagreement: `51023185…`, `fdfb5133…`, `but the entry pins sha 89f6f87c…` | `89f6f87c` (rc.24): the sha won over https |
| F5 | as P1; a test shim sets the record's sha to zeros after install | 1 | `sha mismatch for vsdd-factory: installed record 0000… != marketplace entry 6d2ae47e…` | tree equal to `6d2ae47e` |
| F6 | as P1; a test shim deletes `gitCommitSha` after install | 1 | `sha assertion for vsdd-factory: no gitCommitSha in …/installed_plugins.json … (format observed in claude 2.1.332, not documented)` | — |
| N1 | a relative-path entry, `"source": "./plugins/demo"` | **5** | install and validate pass, then `jq: error … Cannot index string with string "url"` | `ce3793a` |
| N1pre | N1 run with the builder's pre-fix step (blob `765cf25`) | 0 | `demo@0.1.0: installed, validated, version matches marketplace entry` | — |
| N2 | an abbreviated sha `6d2ae47e` | 1 | `validate .` refuses it: `Must be a full 40-character lowercase git commit SHA` | — |

F5 and F6 are the only way to make the record-sha assertion fail during a real run. The CLI always lands on the
sha, so I used a shim, `shim/claude`. It calls the real CLI and then edits the record. It simulates a CLI that did
not land on the sha (F5) and a record whose format has changed (F6).

**The private source.** Leg C fails at `secops-factory` with no credential, as the fixer's leg C did. Nothing in the
workflow gets around this. RESULTS.md says so plainly: "No token step, skip or allow-list was built for it, and
none is proposed here". COMMANDS.md says the same in its leg C. The decision stays with the user (INST-3).

## The record against the output

These are the claims a finding named, plus the new ones the correction added.

| Claim (RESULTS line unless C = COMMANDS) | Holds? | Evidence |
|---|---|---|
| Leg A, leg B, leg C and probes P3a/P3b, as quoted (49–98) | Yes | The fixer's logs, and its room records (`6d2ae47e`, `486b6835`, `51023185`); I reproduced them as P1, F1, C, F5 and F6 |
| Variant B relabelled; attempt 2's validate "not in the recorded output"; "honoured together does not follow"; the builder never ran the workflow file (131–145) | Yes | `CHECK.md` |
| PATCH.diff facts, actionlint and shellcheck (115–121) | Yes | As above |
| "The rewrite plugin's validate prints `README_MISSING`" (140–142) | **No** | `README_MISSING` (and `ICON_MISSING`) are printed for the marketplace's current `1.0.0-rc.25` plugin (legs C, P4, F4) and, per `CHECK.md`, for `secops-factory`. The rewrite plugin, at both `6d2ae47e` and `486b6835`, prints only `PRIVACY_URL_MISSING` (the fixer's legs A and B; my P1–P3 and F1). |
| "A real sha-only entry pins correctly (CHECK.md logs 23, 25)" (133; C 146) | **Partly** | True, but log 25 is the leg with neither ref nor sha. The sha-only leg was never added to the record, and the new step never ran on one. My P3 is that leg. |
| The builder's pass "held only because git could use the user's credential" (127–130); "Passed because of the credential leak" (C 137–138) | **Stated as fact** | `CHECK.md` calls this an inference ("almost certainly … did not rerun it") |
| "Every run of the fix round, like every rerun in CHECK.md, used clean-run.sh" (20–21) | **No** | `CHECK.md` used its own `clean.sh`, plus one `claude --version` outside it. P3a and P3b ran under `run-probe.sh` with no `env -i`. They run no claude or git, so this does no harm. |
| An empty fake `HOME`, so "nothing leaked in, nothing leaked out" (33–36) | **Partly** | The four HOMEs are empty, which shows "nothing leaked out" of HOME. "Nothing leaked in" was not shown, because no `marketplace list` was run, and `TMPDIR=/tmp` was never checked. My runs show both. |
| `~/.claude` "was never touched" in round 1 (20) | **Not shown** | `CHECK.md` says only "not pointed at" |
| jq 1.6 (12; C 30) | **No** | The wrapper's `PATH` finds `/usr/bin/jq`, `jq-1.7.1-apple` |
| "closed findings INST-2, INST-4, INST-5 and INST-6" (5–7) | **No** | INST-5 is still open |
| "Every quoted line below was printed by a command whose log sits in ic-fix.sMBitU" (7–9) | **No** | The `Invalid git URL` quote comes from the builder's `run2-n4.log`, and the sha-only facts from `CHECK.md` |
| **"The full check passing end to end was shown on a marketplace whose two entries were correct and readable (leg A, exit 0)" (146–147)** | **No** | Leg A's marketplace (`mkt-A.json`) had one entry, because `secops-factory` was removed, as line 51 says. With both entries, the step has never passed without a credential. |
| "Release tooling must keep writing both from the same tag; the x1 pull request does" (108–109) | **Second half not shown** | X1 is a person's future pull request, and `cutover-steps.md` X1 changes only the `ref`. R1 (`plugin-release.md`) writes ref and sha from one tag. |
| The pin, "and the step still prints the version it ran: 2.1.332" (110–114) | **Misleading** | The install step never ran. The 2.1.332 that was printed was the local CLI. What supports the pin is `install.sh` and the release manifest. |
| N4 verdict: "an entry's sha pins and is enforced" (158–159) | **Not shown by the fixer** | Its evidence is `file://` only, and it dropped `CHECK.md`'s caveat that https was untested. It holds now: P4 and F4 ran over https with the real annotated `v1.0.0-rc.25`. |
| "The workflow file … runs this check on every pull request and push" (160–161) | **Not yet** | It is not merged. As the marketplace stands, its first run fails at `secops-factory`. |
| C 38–41 and 65 | Nits | The YAML edit between "apply … the builder's patch" and commit `fc1d810` is not recorded, and the working directory for `clean-run.sh` is not given |

## Still open

- **INST-5 (minor), not fixed**, in RESULTS.md and COMMANDS.md:
  - Attribute `README_MISSING` to the `1.0.0-rc.25` plugin and `secops-factory`. Say that the rewrite plugin prints
    only `PRIVACY_URL_MISSING`.
  - Add the sha-only leg (P3 here), and cite log 23 alone.
  - Mark the credential explanation as an inference.
  - Limit the clean-room and leak claims to what was run, or cite these runs.
  - Correct the jq version.
- **INST-C-1 (minor), new**, in the workflow lines 82–90 (mirror and PATCH.diff):
  - The step reads `.source.url`, `.ref` and `.sha` with no type guard. For a relative-path entry,
    `.source` is a string, and the step dies with jq exit 5 after a good install (N1). The pre-fix step passes the
    same entry (N1pre).
  - A `github` source that sets ref and sha has no `url`, so the step would run `git ls-remote ""`. That prints
    `fatal: bad repository ''` and exits 128 (probe).
  - Fix: read the source once with `if type == "object" then … else "" end`. Build the URL of a `github` source
    as `https://github.com/<repo>.git`, or skip the ls-remote check when there is no URL, and say so. Then rerun
    N1 and P1–F6.
- **INST-C-2 (minor), new**, in RESULTS.md (lines 5–9, 108–114, 146–147 and 158–162):
  - Withdraw the "two entries … end to end" sentence.
  - Withdraw the "x1 pull request does" sentence, and the implication that the pinned install ran.
  - Restore the N4 caveat, or cite P4 and F4.
  - Say "would run", and say that the first run fails until INST-3 is decided.
  - Fix the provenance sentence and the "closed" sentence.
- **INST-C-3 (minor), new**, in `rewrite/spec/packaging/install-check.md`, which fixes what the workflow does:
  - It does not mention the sha assertion, the ref/sha `git ls-remote` assertion, the observed record format,
    the pinned `CLAUDE_CODE_VERSION`, or `contents: read`.
  - The orchestrator should add them. They are outside the fix round's bounds and outside mine.

## Logs (in `/Users/jmagady/.vsdd-installs/ic-confirm.rst9vD/`)

| File | What it holds |
|---|---|
| `logs/00-clone.log` | the clean-room clone and the `git ls-remote` probes |
| `logs/10-legC.*` | leg C |
| `logs/leg-<L>.{out,err,exit,summary}` | legs P1–P4, F1–F6, N1, N1pre and N2 |
| `logs/20-mirror.log` | the mirror and its tags |
| `logs/21-https-tags.log` | the real https tags |
| `logs/30-P1-list.log` | the P1 room's marketplace and plugin lists |
| `mkt/<L>.json` | each trial entry |
| `clean.sh`, `leg.sh`, `shim/claude` | the wrapper, the leg runner and the test shim |
| `workflow-step.sh`, `builder-step.sh` | the extracted step, after and before the fix |
| `dl/install.sh`, `dl/manifest-2.1.332.json` | the installer and the release manifest |
| `rooms.txt` | the room, HOME and TMPDIR used by each leg |
