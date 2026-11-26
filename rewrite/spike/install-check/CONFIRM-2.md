# Marketplace install check: confirmation of the second correction pass

I checked the second correction pass (findings INST-5, INST-C-1 and INST-C-2) on 2026-11-25 without taking the
fixer's account on trust. I cloned `https://github.com/bohica-labs/claude-mp` again with no credentials, applied
`PATCH.diff`, and ran the check step verbatim myself. My scratch directory is
`/Users/jmagady/.vsdd-installs/ic-confirm2.XWLabE`, with logs in `logs/` and scripts in `bin/`. Nothing was pushed.
No pull request or issue was touched. Neither the scratch clone nor the mirror has a remote. In this repository I
wrote this file and the two findings files named at the end.

Outside a room I ran one `claude --version` in my ordinary shell, while listing the tools. Every other `claude`
command, the clone, and every `git` command that reads a remote ran in a clean room.

## Setup and the clean room

- `main` of the marketplace is still `ce3793a87d20dfac42e1781a2931714d6d2a8307` (`logs/00-clone.log`).
- The clean room is `bin/clean.sh`. It starts from `env -i` and sets only these:
  - a new, empty `HOME`, `TMPDIR` and `CLAUDE_CONFIG_DIR` for each run
  - `PATH`, `LANG` and `TERM`
  - `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_TERMINAL_PROMPT=0`
- Inside a room (`logs/01-probe-env.log`):
  - The environment holds only the variables above.
  - `git config --list --show-origin` prints nothing, and there is no `~/.ssh`.
  - The tools found are `/usr/bin/jq` `jq-1.7.1-apple`, git 2.50.1 (Apple Git-155) and claude `2.1.332 (Claude Code)`.
- With no credentials (`logs/02-ls-remote.log`):
  - `git ls-remote` on `secops-factory` prints `fatal: could not read Username for 'https://github.com': terminal
    prompts disabled` (exit 128). The GitHub API returns 404 for `secops-factory`, and 200 for `vsdd-factory` and
    `claude-mp`.
  - `v1.0.0-rc.25` peels to `51023185…` (tag object `fdfb5133…`), and `v1.0.0-rc.24` peels to `89f6f87c…`.
- Isolation:
  - After leg P1, `claude plugin marketplace list` in its room shows only `anthropic-plugin-directory` (built in)
    and `claude-mp` (`logs/30-P1-list.log`).
  - All 32 runs are listed in `rooms.txt`. Their 32 fake `HOME`s and 32 fake `TMPDIR`s hold 0 files
    (`logs/31-census.log`).
  - Every trial edit of `marketplace.json` was put back after its leg and checked with `cmp`.

## Verdict

| Finding | Result |
|---|---|
| INST-5 | **Dealt with.** All five corrections now match the runs (details below). The correction added small new inaccuracies, recorded as INST-C-2-1. |
| INST-C-1 | **Dealt with.** A relative-path entry now passes. A `github` source now gets a derived clone URL, and both assertions pass and fail on it. The `ls-remote ""` path is gone. |
| INST-C-2 | **Dealt with.** Each overclaim was withdrawn or replaced by a run. Small new inaccuracies are in INST-C-2-1. |
| New | **INST-C-1-1**: a valid entry whose `url` is GitHub `owner/repo` shorthand makes the step die after a good install. This was already true before this pass. **INST-C-2-1**: record nits added by this pass. |

## PATCH.diff (`logs/03-patch.log`)

- It touches one file, `.github/workflows/install-check.yml`, a new file of 144 lines (`git apply --numstat`). The
  diff is 150 lines and 7093 bytes, and it has a single `diff --git` header.
- `git apply --check` is clean on `ce3793a`.
- The applied blob is `42510051758091ad8cff6d87a5b936589454a926`, which matches `index 0000000..4251005`.
- The applied file is byte-identical (`cmp`) to the mirror copy, and `git diff` of it reproduces `PATCH.diff` byte
  for byte.
- No trial edit is in it, and nothing for the private source: no `secrets.`, token step, `continue-on-error`,
  `insteadOf`, credential helper or `if:`. The only "skip" in the file is the new ls-remote note (see below).
- `actionlint` 1.7.12 exits 0, and `shellcheck` 0.11.0 `-s bash` on the extracted step exits 0. My `yq` extraction is
  byte-identical to the fixer's `workflow-step.sh`.
- The baseline for the "old" legs is the fix-round file, taken from the fixer's clone at `2ec4fad` (blob `2f85103…`).
  Its step is identical to the confirmation's extracted step.

## Runs: the step, verbatim, in the clean room

The setup:

- Each leg applies one trial edition (`mkt/<L>.json`) and runs the step from the clone.
- The mirror is `git clone --mirror file:///Users/jmagady/dev2/vsdd-factory`, with three tags:
  - `cf-lw-old` at `486b6835`
  - `cf-lw-trial` at `6d2ae47e`
  - `cf-ann-trial`, an annotated tag (tag object `715e3474`) at `6d2ae47e`
- The plugin path is `next/plugins/vsdd-factory`, and its version is `1.0.0` at both commits.
- For each leg, `bin/leg.sh` records the room's `gitCommitSha`. It also compares the installed file list with
  `git ls-tree` of the commit that should have been installed. "Tree =" below means the two are identical.

| Leg | Entry | Exit | What the step printed | Installed |
|---|---|---|---|---|
| C | the marketplace as it stands | 1 | `vsdd-factory@1.0.0-rc.25: installed, validated, …`, then on stderr `✘ Failed to install plugin "secops-factory@claude-mp": … fatal: unable to get password from user` | `51023185`, tree = (1278 files) |
| P1 | `cf-lw-trial` / `6d2ae47e` | 0 | `installed record gitCommitSha equals marketplace entry sha`; `marketplace ref cf-lw-trial resolves to the entry sha …`; `vsdd-factory@1.0.0: installed, …` | `6d2ae47e`, tree = (127) |
| F1 | `cf-lw-trial` / `486b6835` | 1 | `ref/sha disagreement … resolves to: 6d2ae47e… but the entry pins sha 486b6835…` | `486b6835`: the sha won |
| P2 | `cf-ann-trial` / `6d2ae47e` | 0 | both assertion lines | `6d2ae47e`, tree = |
| F2 | `cf-ann-trial` / `486b6835` | 1 | disagreement; resolved `6d2ae47e…` and `715e3474…` | `486b6835` |
| P3 | no ref / `486b6835` (sha only) | 0 | the sha line only; the ref check does not apply | `486b6835`, tree = (41) |
| F3 | `cf-no-such-tag` / `6d2ae47e` | 1 | `ref/sha assertion for vsdd-factory: cf-no-such-tag not found in …` | `6d2ae47e` |
| F5 | as P1; a shim sets the record's sha to zeros | 1 | `sha mismatch for vsdd-factory: installed record 0000… != marketplace entry 6d2ae47e…` | tree = |
| F6 | as P1; a shim deletes `gitCommitSha` | 1 | `sha assertion for vsdd-factory: no gitCommitSha in …` | tree = |
| P4 | https git-subdir, `v1.0.0-rc.25` / `51023185`, rc.25 | 0 | both assertion lines, over https | `51023185`, tree = (1278) |
| F4 | as P4, but sha `89f6f87c`, rc.24 | 1 | disagreement: `51023185…`, `fdfb5133…`, `but the entry pins sha 89f6f87c…` | `89f6f87c`, tree = (1274) |
| N1 | `"source": "./plugins/demo"`, 0.1.0 | 0 | `demo@0.1.0: installed, validated, version matches marketplace entry` | `ce3793a` |
| N1v | as N1, entry version 0.2.0 | 1 | `version mismatch for demo: installed manifest 0.1.0 != marketplace entry 0.2.0` | — |
| N1old | N1 on the baseline step | **5** | stderr: `jq: error (at .claude-plugin/marketplace.json:17): Cannot index string with string "url"` | — |
| G1 | `github` `bohica-labs/vsdd-factory`, `v1.0.0-rc.25` / `51023185` | 0 | `ghleg: installed record gitCommitSha equals …`; `ghleg: marketplace ref v1.0.0-rc.25 resolves to the entry sha …` | `51023185`, subtree = (1278) |
| GF | as G1, but sha `89f6f87c`, rc.24 | 1 | `ref/sha disagreement for ghleg: v1.0.0-rc.25 in https://github.com/bohica-labs/vsdd-factory.git resolves to: …` | `89f6f87c`, subtree = (1274) |
| G1old | G1 on the baseline step | **128** | stderr: `fatal: bad repository ''` | — |
| N2 | sha `6d2ae47e` (abbreviated) | 1 | `validate .`: `Must be a full 40-character lowercase git commit SHA` | — |
| X1 | git-subdir with `"url": "bohica-labs/vsdd-factory"`, `v1.0.0-rc.25` / `51023185` | **128** | sha line, then stderr `fatal: 'bohica-labs/vsdd-factory' does not appear to be a git repository` | `51023185`, tree = (1278) |
| X1old | X1 on the baseline step | 128 | the same | — |

**Both ways, for each assertion the step adds.** Each check below passes on a correct entry and fails on a wrong
one:

- **The record sha:** passes in P1–P4 and G1; fails in F5 and F6.
- **The ref resolving to the sha:**
  - lightweight tag: P1 passes, F1 fails
  - annotated tag: P2 passes, F2 fails
  - missing ref: F3 fails
  - https: P4 passes, F4 fails
  - this pass's derived github URL: G1 passes, GF fails
- **The type guard:** N1 passes. N1v shows that the guard does not hide a real failure. N1old shows the crash on the
  baseline.

The "no clone url … skipped" note did not print in any leg. The validator rejects a `github` source with no `repo`
(`logs/05-validate-shapes.log`).

**The private source.** Leg C still fails at `secops-factory` with no credential, loudly, as in every earlier round.
Nothing was built to get past it. RESULTS.md says so plainly: "the step fails there loudly, by design — `fatal:
unable to get password from user` … No token step, skip or allow-list was built, and none is proposed here."

**INST-6.** I checked the facts behind the version pin myself:

- `install.sh`, fetched in a room (`logs/06-fetch.log`), accepts `[stable|latest|VERSION]`. It downloads the latest
  binary and runs `install "$TARGET"` with it.
- The 2.1.332 manifest lists `linux-x64` (`logs/07-manifest.log`).
- The install step itself has still not run anywhere.

## The record against the output

These are the claims a finding named, and the new ones this pass added.

| Claim (R = RESULTS.md, C = COMMANDS.md) | Holds? | Evidence |
|---|---|---|
| R 144–150: `README_MISSING` and `ICON_MISSING` come from the rc.25 plugin; the rewrite plugin prints only `PRIVACY_URL_MISSING` | Yes | My C, P4, F4 and G1 print both codes. My P1–P3 and F1 print only `PRIVACY_URL_MISSING`. |
| R 73 and 151–154, C 194–196: the sha-only leg was added; the citation is log 23 alone | Yes | My P3. `CHECK.md` row 23 is the sha-only probe, and row 25 is the leg with neither ref nor sha. |
| R 155–160, C 185–189: the credential explanation is an inference | Yes | It matches `CHECK.md` 90–92. No sentence still states it as fact. |
| R 38–52: room `git config` is empty; anonymous ls-remote works; "nothing leaked in"; P3a/P3b had no `env -i` but ran no claude or git | Yes | My room probes. The fixer's `logs/21-https-tags.log` and `30-P1-list.log`. The fix round's `run-probe.sh` runs only `jq`. |
| R 44–45, C 37 and 110, R 217: "all 23 fake HOMEs and TMPDIRs … 23 runs … 0 files" | **Count wrong** | The fixer's `rooms.txt` has 24 runs (G1 at 17:53 is the 24th), with 24 HOMEs and 24 TMPDIRs. All 48 are empty, so the claim of 0 files holds. → INST-C-2-1 |
| C 37–39: the round-3 setup git commands "ran in the ordinary shell and touch no credential" | **Not shown** | The https clone ran where `~/.gitconfig`'s `gh` helper was reachable. That no credential was used is an inference, because a public repository asks for none. My clean-room clone is the same commit, so no result changes. → INST-C-2-1 |
| R 19–21, C 43–45: jq is `/usr/bin/jq` `jq-1.7.1-apple` | Yes | `logs/01-probe-env.log` |
| R 171–175: leg A had one entry; with both entries the step has never passed without a credential | Yes | The fix round's `mkt-A.json`, and leg C of every round, including mine |
| R 176–180: the release rule is R1's; X1 changes only the `ref`; an "X1-shaped" entry with a sha passes (P4) and fails (F4) | Yes, with a nit | `plugin-release.md` step 2 writes `source.ref` and `source.sha` from one tag. `cutover-steps.md` X1 changes only the `ref`. But an entry that carries a sha is not X1's shape: X1's entry has no sha, so neither sha assertion will run on it. → INST-C-2-1 |
| R 181–184: the pin rests on `install.sh` and the 2.1.332 manifest; the install step never ran; the 2.1.332 printed is the local CLI | Yes | My fetch, as above |
| R 185–188 and 200–202: N4 holds over `file://` and over https | Yes | My P1–P4, F1–F6, G1 and GF |
| R 189–191: "would run"; the first run fails until INST-3 is decided | Yes | My leg C |
| R 10–15: every quote was printed in a scratch directory named with it | **One quote has no named source** | R 131's `fatal: bad repository` is in no log of `ic-fix2.dVj7KI`. It comes from the confirmation's probe. My G1old reproduces it. Also, R 83 labels the leg C quote block `logs/leg-C.out`, but two of its three lines are in `leg-C.err`. → INST-C-2-1 |
| R 3–6 and 192–193: the "closed" sentence is narrowed; this pass closes INST-5, INST-C-1 and INST-C-2 | Yes | As found here |
| R 115–140: what the workflow now does; N1, N1old, G1, Q1 and Q2 | Yes | My N1, N1old, G1, GF and G1old. Probe Q2 is the step's jq block, verbatim. |

## Still open

- **INST-C-1-1 (minor, new; it predates this pass).** This affects the workflow's ref/sha block (mirror and
  `PATCH.diff`).
  - The validator accepts a `git-subdir` or `url` source whose `url` is GitHub `owner/repo` shorthand. The CLI
    installs it at the pinned sha.
  - The step then runs `git ls-remote bohica-labs/vsdd-factory …`, which treats the shorthand as a local path, and
    dies with exit 128 and no message of its own (leg X1). The baseline step does the same (X1old).
  - Today's entries use full https URLs, so they are not affected.
  - The fix: in the same jq block, rewrite a scheme-less `owner/repo` url as `https://github.com/<owner>/<repo>.git`,
    or print the skip note for any url git cannot reach. Rerun X1, an X1 entry with a wrong sha (it must fail), and
    N1, P1–P4, F1–F6, G1 and GF. Then regenerate `PATCH.diff` and the mirror.
- **INST-C-2-1 (minor, new; added by this pass).** This affects RESULTS.md and COMMANDS.md. Make these corrections:
  - Change "23 runs, 23 HOMEs and 23 TMPDIRs" to 24 (or name the census time).
  - Mark "touch no credential" for the ordinary-shell clone as an inference, or rerun the clone in a room.
  - Attribute R 131's `fatal: bad repository` to the confirmation's probe, or to a log of this pass.
  - Label the leg C quote block `leg-C.out` and `leg-C.err`.
  - Stop calling an entry with a sha "the X1 shape". Say instead that X1 as specified carries no sha, so neither sha
    assertion runs on it.

INST-C-3 (the spec does not describe the workflow) stays with the orchestrating session. INST-3 (the private
source) stays with the user.

## Logs (in `/Users/jmagady/.vsdd-installs/ic-confirm2.XWLabE/`)

| File | What it holds |
|---|---|
| `logs/00-clone.log`, `logs/02-ls-remote.log` | the clean-room clone; anonymous reachability and the real tags |
| `logs/01-probe-env.log` | a room's environment, `git config`, jq, git and claude |
| `logs/03-patch.log`, `logs/04-mirror.log` | the PATCH.diff checks; the mirror and its tags |
| `logs/05-validate-shapes.log` | the validator on four source shapes |
| `logs/06-fetch.log`, `logs/07-manifest.log`, `dl/` | `install.sh` and the 2.1.332 manifest (never run) |
| `logs/leg-<L>.{out,err,exit,summary}`, `logs/tree-<L>.*` | every leg in the table |
| `logs/30-P1-list.log`, `logs/31-census.log`, `rooms.txt` | isolation: leg P1's room lists and the census |
| `bin/`, `mkt/`, `shim-zero/`, `shim-del/`, `workflow-step.sh`, `baseline-step.sh` | the wrapper, the leg runner, the trial editions, the shims, and the step after and before this pass |
