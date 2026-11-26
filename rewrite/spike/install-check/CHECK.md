# Marketplace install check: check of the record

I checked the R0 trial record (`RESULTS.md`, `COMMANDS.md`, `PATCH.diff`, the workflow file, and
`rewrite/findings/sources/extra-install-check.json`) against the commands themselves, on 2026-11-25.
I used a fresh scratch directory, `/Users/jmagady/.vsdd-installs/check-check.3gEbiA`, and a fresh clone of
`https://github.com/bohica-labs/claude-mp`. The clone's `main` is still at
`ce3793a87d20dfac42e1781a2931714d6d2a8307`, so it is the same commit the builder used. The setup was claude
`2.1.332 (Claude Code)`, macOS 26.5.2 (25F84) on arm64, git 2.50.1 (Apple Git-155), jq 1.6, actionlint 1.7.12
and shellcheck. Logs are in `<scratch>/logs/`, numbered in the order they ran.

I stayed inside the same limits as the builder. Nothing was pushed and no pull request was opened. The only file
I wrote in the repository is this one. Every `claude` command ran inside a clean room in the scratch directory,
with one exception: a single `claude --version` in my ordinary shell while I was checking which tools were
installed. I removed the `origin` remote from my scratch mirror so that it cannot push into the repository.

## Verdict

- **PATCH.diff: correct.** It contains the workflow file and nothing else, and the trial edit is not in it.
- **N3 (no credentials, `CLAUDE_CONFIG_DIR` honoured): holds for the CLI.** This rests on cleaner evidence than
  the builder had, because my runs had no git credentials either.
- **The check as patched fails when run with no credentials.** The `secops-factory` source repository is
  private. The builder's run passed only because git could still use the user's GitHub credential.
- **N4 (a tag `ref` plus `sha` installs correctly): holds locally.** But two of the record's N4 statements are
  wrong:
  - **INST-1 is wrong.** The leg the builder called "sha only" set neither `ref` nor `sha`. With a real sha-only
    entry, the sha pins correctly.
  - **"ref and sha honoured together" is wrong.** When the two disagree, the `sha` wins and the `ref` is
    ignored, with no warning.

## How the recheck ran

- **Clean room.** The builder's `run-claude.sh` removes only the `ANTHROPIC_*` and `CLAUDE_*` variables and keeps
  the real `HOME`. My wrapper, `<scratch>/clean.sh`, starts from an empty environment (`env -i`) and sets only
  these:
  - `HOME` set to a new, empty directory for each room
  - `PATH`, `TMPDIR`, `LANG` and `TERM`
  - `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_TERMINAL_PROMPT=0`
  - `CLAUDE_CONFIG_DIR` set to a new room

  This matters on this machine:
  - The Xcode system gitconfig sets `credential.helper=osxkeychain`.
  - `~/.gitconfig` sets `credential.https://github.com.helper = !/opt/homebrew/bin/gh auth git-credential`.
  - A CI runner has neither. Its own `GITHUB_TOKEN` can read only `claude-mp`.
- **Clone.** I cloned with the clean-room environment (`logs/00-clone.log`). The repository has no `.github`
  directory and two `git-subdir` entries, both with `"ref": "main"` and no `sha`.
- **Workflow.** I applied `PATCH.diff` and pulled the check step's `run:` script out of the applied YAML with
  `yq`, into `<scratch>/workflow-step.sh`. I ran that script verbatim with
  `bash --noprofile --norc -e`. The only change was that `CLAUDE_CONFIG_DIR` pointed at a new scratch room
  instead of `${{ runner.temp }}/…`. I did not run the `actions/checkout` and `Install Claude Code` steps.

## PATCH.diff

| Check | Result |
|---|---|
| Files in the diff | One: `.github/workflows/install-check.yml`, a new file (`create mode 100644`), 72 lines |
| `git apply --check` on `ce3793a` | Clean |
| Blob hash of the applied file | `765cf25618790e357e5c1804877b30b8f99918a4`, which matches the diff's `index 0000000..765cf25` line |
| Same as the spike copy `.github/workflows/install-check.yml` | Byte-identical |
| Same as the builder's commit `695ead0a` | Byte-identical; the builder's commit also touches only that one file |
| Trial edit absent | No `file://`, `plugin-repo`, `scratch`, `"ref"` or `"sha"` in the file. The trial edit is still uncommitted in the builder's clone (`M .claude-plugin/marketplace.json`) |
| `actionlint` / `shellcheck` on the extracted step | Both clean (exit 0) |

The workflow matches the spec's commands. It adds three things, all consistent with the spec:

- `|| true` after the `find | head` pipeline. Under `pipefail`, a missing cache directory would otherwise end
  the script before the "populated nothing" message is printed.
- A rule that a missing entry `version` fails the check.
- The version assertion, which the spec describes in prose.

## Run 1: the workflow step, verbatim, with no credentials (`logs/10-run1-workflow.log`)

| Step | Output |
|---|---|
| `claude --version` | `2.1.332 (Claude Code)` |
| `claude plugin validate .` | `✔ Validation passed` |
| `claude plugin marketplace add "$PWD"` | `✔ Successfully added marketplace: claude-mp (declared in user settings)` |
| install `vsdd-factory` | `✔ Successfully installed`, cached at `room1/plugins/cache/claude-mp/vsdd-factory/1.0.0-rc.25/`, validate `✔ Validation passed` |
| `vsdd-factory` version assertion | `vsdd-factory@1.0.0-rc.25: installed, validated, version matches marketplace entry` |
| install `secops-factory` | **`✘ Failed to install plugin "secops-factory@claude-mp": Failed to clone repository for git-subdir source: Cloning into '…/room1/plugins/cache/temp_subdir_….clone'...` / `fatal: unable to get password from user`** |
| Step exit | **1** |

Why `secops-factory` fails:

- With no credentials, `git ls-remote https://github.com/bohica-labs/secops-factory.git` prints
  `fatal: could not read Username for 'https://github.com': terminal prompts disabled` (exit 128). The same
  command on `vsdd-factory` lists `refs/heads/main` (`logs/01-ls-remote.log`).
- With no credentials, `api.github.com/repos/bohica-labs/<repo>` returns 404 for `secops-factory` and 200 for
  `vsdd-factory` and `claude-mp`. The repository is private.
- The builder's room1 still records `gitCommitSha 2ca9063…` for `secops-factory`, so its clone did succeed.
- The builder's wrapper kept the real `HOME`, so git could reach the `gh auth git-credential` helper. That is
  almost certainly how the clone succeeded. I inferred this from the configuration and did not rerun it,
  because confirming it would mean using the user's token.
- On a GitHub runner the workflow will fail the same way. This is a prediction; I have not run it in CI.

This may well be a true positive. Anyone who installs from this marketplace without access to that repository
will hit the same failure.

Isolation (`logs/11-run1-list.log`):

- `claude plugin marketplace list` in the room shows only `anthropic-plugin-directory` (built in) and `claude-mp`
  (folder).
- All state appeared in the room: `.claude.json`, `backups/`, `settings.json`, `plugins/known_marketplaces.json`,
  `plugins/installed_plugins.json` and `plugins/cache`.
- **Every fake `HOME` from every run is still empty (0 files).** Claude wrote nothing to its temporary directory
  either. That is direct evidence for "nothing leaked out", which the builder's output did not show.

## N3 and `tag`

- **Builder's probe** (`logs/13-tag-cache.log`): I ran `claude plugin tag <room1 cache dir> --dry-run` again. It
  printed the same refusal, `✘ … is not inside a git repository. Dependency tags are resolved via git ls-remote,
  so the plugin must live in a git repo.` (exit 1).
- **Extra probe** (`logs/14-tag-gitclone.log`): in a scratch clone with no remote, I ran
  `claude plugin tag next/plugins/vsdd-factory --dry-run` with no credentials. It printed
  `✔ Dry run — would create tag vsdd-factory--v1.0.0 at HEAD` (exit 0) and created no tag. So `tag` also runs
  with no credentials. A real `--push` would need git push rights, which is a separate matter.
- **Result:** `validate`, `marketplace add`, `install` from a public source, and `tag --dry-run` all run with no
  credentials of any kind and keep their state in `CLAUDE_CONFIG_DIR`. N3 holds for the CLI. The check itself
  still needs a git read credential for any private source.

## N4: one leg rerun the builder's way, plus three probes

The setup followed the builder's:

- `git clone --mirror file:///Users/jmagady/dev2/vsdd-factory`
- in that mirror, `scratch-old-2026-11-25` tagged at `486b6835` and `scratch-trial-2026-11-25` tagged at `HEAD`
  (`6d2ae47e`)
- an uncommitted edit to the `vsdd-factory` entry in the clone
- a new room for each leg, then `marketplace add`, `install`, `find`, `validate` (`<scratch>/n4leg.sh`)

I used a stronger test than the single file `py/vsdd/hooks/main.py`. For each leg I compared the installed
plugin's full file list with `git ls-tree` at each commit: 41 files at `486b6835` and 127 at `6d2ae47e`. I also
read the `gitCommitSha` recorded in the room's `installed_plugins.json`.

| Leg | Entry `ref` / `sha` | Installed tree | Recorded `gitCommitSha` | Validate | Log |
|---|---|---|---|---|---|
| **Attempt 3, rerun as the builder ran it** | old tag (`486b6835`) / `486b6835` | identical to `486b6835` | `486b6835` | passed, exit 0 | `21` |
| Attempt 2, rerun | trial tag (`6d2ae47e`) / `6d2ae47e` | identical to `6d2ae47e` | `6d2ae47e` | passed, exit 0 | `26` |
| Sha only (never actually run by the builder) | none / `486b6835` | **identical to `486b6835`: the sha pins** | `486b6835` | passed, exit 0 | `23` |
| `ref` and `sha` disagree (new probe) | old tag (`486b6835`) / `6d2ae47e` | **identical to `6d2ae47e`: the sha wins, the ref is ignored, no warning** | `6d2ae47e` | passed, exit 0 | `24` |
| Neither (what the builder's "variant B" really was) | none / none | identical to `6d2ae47e` (branch tip) | `6d2ae47e` | passed, exit 0 | `25` |
| Workflow step run against the attempt 3 edit | as attempt 3 | — | — | step exit 1: `version mismatch for vsdd-factory: installed manifest 1.0.0 != marketplace entry 1.0.0-rc.25` | `22` |

From these runs, the CLI reads a `git-subdir` source in this order: the `sha` if it is set, otherwise the
`ref`, otherwise the default branch. All of this was tested against a `file://` mirror only. The `https`
behaviour is still for the X1 pull request.

The last row is the check's own negative control: the workflow refuses a version mismatch.

## The record against the output, claim by claim

| Claim | Where | Holds? | Evidence |
|---|---|---|---|
| Every run had "no credentials anywhere"; Run 1 "passed, credential-free"; "the wrapper guarantees the credential-free state" | RESULTS header and Run 1, COMMANDS | **No** | The wrapper kept the real `HOME`, so git could use `~/.gitconfig`'s `gh` helper. With no credentials, the `secops-factory` install fails. |
| "~/.claude and home configuration were never pointed at, read, or written" | COMMANDS | **Partly** | `~/.claude` was not pointed at. But git did read the home configuration (`~/.gitconfig`). |
| `validate .`, `marketplace add`, `vsdd-factory` install, cache path, version match | Run 1 | Yes | `run1.log`, and my rerun |
| The installed `vsdd-factory` validate passed with "warnings only" | Run 1 | Wording | It passed. But `README_MISSING` is printed as `✘ Found 1 problem the plugin directory refuses a submission for`, not as a warning, along with "do not change the result below". |
| `secops-factory` installs and validates with six hook-quoting warnings | Run 1 | Only with credentials | As printed in `run1.log`. That output also has a `✘ README_MISSING` and a `PRIVACY_URL_MISSING` warning that the record does not mention. |
| Isolation: "nothing leaked in" | Run 1 | Yes | `marketplace list` |
| Isolation: "nothing leaked out" | Run 1 | Not shown by the builder; **shown now** | All of my fake `HOME` directories stayed empty |
| `tag` refused for a non-auth reason | N3 | Yes | Reproduced. My extra probe also shows `tag --dry-run` succeeding with no credentials. |
| "`install-check` needs no API key" | N3 | Yes for an API key | But it needs a git read token for `secops-factory`, or that repository must be public |
| Attempt 1: a bare path is rejected (INST-2) | N4 | Yes | `run2-n4.log` |
| Attempt 2: installed, cached at `…/1.0.0/`, "the installed plugin validated" | N4 | **Validate not shown** | `run3-n4-fileurl.log` stops after `Provides:` with no result and no exit code. My rerun of attempt 2 validates, exit 0. |
| Attempt 3: the installed tree matched the tagged commit, and validate passed | N4 | Yes | My rerun gives the identical file list |
| Attempt 3: "ref and sha are genuinely honoured together, not tolerated and ignored" | N4 | **No** | In attempt 3 the ref and sha named the same commit, so the run could not tell them apart. When they disagree, the sha decides and the ref is ignored. |
| Variant A: a tag ref alone pins | N4 | Yes | Discriminator; room5a records `486b6835` |
| Variant B: "sha only … the sha was ignored" | N4, Verdicts | **No** | The builder's own `run5-n4-variants.log` prints an entry with neither `ref` nor `sha`, and the leftover edit in the builder's clone has neither. COMMANDS.md describes it correctly ("with `ref` removed too"). A real sha-only entry pins. |
| The rewrite plugin has "nothing to fix" (README, icon, quoted `${CLAUDE_PLUGIN_ROOT}`) | Noise | Facts true, record incomplete | README, icon and three quoted `"${CLAUDE_PLUGIN_ROOT}` are all present at `6d2ae47e`. But every rewrite validate prints `⚠ PRIVACY_URL_MISSING`. `plugin-manifest.md` leaves that field out on purpose, and the warning does not change the result. |
| The workflow file "runs exactly this check" | RESULTS end | Not shown by the builder; **shown now** | The builder's Run 1 used a hand-written harness (see the `== step:` echo lines in `run1.log`). My verbatim run of the step script performs the check, and fails on `secops-factory`. |

**Totals.** I checked the builder's 15 step entries and the 2 findings entries, 17 claims in all. **12 are
supported.** These 5 are not:

- the `secops-factory` install described as a credential-free pass
- attempt 2's "validate passed"
- attempt 3's "ref and sha honoured together"
- variant B
- INST-1

## The entries of `extra-install-check.json`

- **INST-1: not supported; withdraw it.** It says an entry with `sha` and no `ref` silently installs the branch
  tip. The leg behind it set no `sha`. A real sha-only entry installs the sha's tree (log 23). The fallback in
  `packaging-assumptions.md`, "pin by `sha` alone", works locally.
- **INST-2: supported** by `run2-n4.log`'s `Invalid git URL … or a local file:// address with no host`. The
  wording "fails before touching the network" is an inference and was not observed.

I have not written these to the ledger; that is for the orchestrator. I propose two new entries:

- **Private plugin source blocks the check when run with no credentials.** Origin: marketplace install check.
  This blocks the R0 pull request. `bohica-labs/secops-factory` cannot be read anonymously, and
  `install secops-factory@claude-mp` fails with `fatal: unable to get password from user`. The workflow as
  patched will fail on its first CI run. The fix is the user's choice of one of these:
  - make the repository public
  - give the workflow a read-only token for it, as a secret wired in with `url.<…>.insteadOf` or a credential
    helper, and record N3 as "no Anthropic credential; a git read credential for private sources"
  - remove the entry
- **When `ref` and `sha` disagree, the `sha` silently wins.** Origin: marketplace install check; severity minor.
  If an entry's `sha` is stale or mistyped, the install puts in a different commit from the one its tag names
  and still reports success. The version assertion catches this only when the two commits have different
  versions. Proposed fix: have `install-check` assert that the room's `installed_plugins.json`
  `.plugins["<p>@claude-mp"][0].gitCommitSha` equals the entry's `sha` when one is set. Optionally, also check
  that a tag `ref` resolves to that `sha` with `git ls-remote`. That file format was observed in 2.1.332 and is
  not documented.

## Notes on the workflow, for the pull request

- **Private source.** This needs the decision described above; without it the first CI run fails.
- **Permissions.** No `permissions:` block is set. `permissions: contents: read` would be enough.
- **Claude Code version.** `curl -fsSL https://claude.ai/install.sh | bash` installs whatever version is
  current. That is either an intended test of what users get, or something to pin. The log prints
  `claude --version` either way.
- **Small gaps, shared with the spec.** The name `claude-mp` is hard-coded, and a marketplace with no plugins
  passes without checking anything.
- **Side observation, outside R0.** The validator prints `mcp.context7.com` and `mcp.tavily.com` without
  "(declared)", although both are in the rewrite's `network.hosts`.

## Logs (in `/Users/jmagady/.vsdd-installs/check-check.3gEbiA/logs/`)

| Log | What it holds |
|---|---|
| `00-clone.log` | the clone |
| `01-ls-remote.log` | the credential-free reachability check of the plugin repositories |
| `10-run1-workflow.log` | the verbatim workflow step |
| `11-run1-list.log` | the room's marketplace and plugin lists |
| `12-tag-help.log` | `tag --help` |
| `13-tag-cache.log` | the builder's tag probe |
| `14-tag-gitclone.log` | the tag dry-run in a git clone |
| `20-n4-prep.log` | the mirror and tags |
| `21-n4-tagsha.log` | the attempt 3 rerun |
| `22-n4-workflow-negative.log` | the workflow step against the attempt 3 edit |
| `23-n4-shaonly.log` | the sha-only probe |
| `24-n4-mismatch.log` | `ref` and `sha` disagreeing |
| `25-n4-nopin.log` | neither `ref` nor `sha` |
| `26-n4-attempt2.log` | the attempt 2 rerun |

The scratch clone is left on branch `r0-install-check-recheck` with the workflow file untracked and
`marketplace.json` restored.
