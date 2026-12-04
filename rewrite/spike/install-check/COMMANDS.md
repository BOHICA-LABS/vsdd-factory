# Marketplace install check — commands run, in order (corrected)

Trial of 2026-11-25 against `bohica-labs/claude-mp` at
`ce3793a87d20dfac42e1781a2931714d6d2a8307` (main, PR #22). The tip has not moved since. Rounds:

- **Round 1** — the builder's trial. Its commands ran as recorded here, but its wrapper kept the
  real `HOME`, so git read `~/.gitconfig` and its `gh` credential helper: those runs were not
  credential-free (corrected per `CHECK.md`).
- **Round 2** — the fix round (findings INST-2, INST-4, INST-5, INST-6), in scratch
  `/Users/jmagady/.vsdd-installs/ic-fix.sMBitU/`. Checked by the confirmation in
  `/Users/jmagady/.vsdd-installs/ic-confirm.rst9vD/` (`CONFIRM.md`); all round-2 logs named below sit
  in the fix-round directory.
- **Round 3** — this second correction pass (findings INST-5, INST-C-1, INST-C-2), in scratch
  `/Users/jmagady/.vsdd-installs/ic-fix2.dVj7KI/`. All round-3 logs named below sit in that
  directory's `logs/` folder.

## Wrappers

Round 2's `clean-run.sh`, quoted from the record (round 3's `clean.sh` is identical except that
`TMPDIR` is a fresh empty directory, not `/tmp`; both are `env -i`, fake empty `HOME`, fresh
`CLAUDE_CONFIG_DIR`, git's system and global configuration off — no credential helper and no user
setting reachable):

```sh
exec env -i \
  HOME="$FAKEHOME" \
  PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/opt/homebrew/anaconda3/bin:/Users/jmagady/.local/bin" \
  TMPDIR="/tmp" LANG="en_US.UTF-8" TERM="${TERM:-xterm-256color}" \
  GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 \
  CLAUDE_CONFIG_DIR="$ROOM" \
  bash --noprofile --norc -e "$@"
```

Every claude command of round 2 ran under `clean-run.sh`; every claude command of round 3 — and the
git commands that ran inside its rooms (the assertions' `git ls-remote`, the `git config --list`
probe, the anonymous https peel) — ran under round 3's `clean.sh`, which appends leg → room →
HOME → TMPDIR to `rooms.txt` (24 runs). Round 3's setup git commands (clone, apply, commits, tags,
diffs, `ls-tree`) ran in the ordinary shell, where the user's `gh` credential helper was reachable:
that they used no credential is an inference (no run shows that the helper went unused), not a
measurement.
`CHECK.md`'s reruns used its own `clean.sh` wrapper, and its P3a/P3b probes ran under `run-probe.sh`
with no `env -i` — they run no claude or git command.

Platform: macOS 26.5.2 (25F84) arm64, git 2.50.1 (Apple Git-155), claude `2.1.332 (Claude Code)`,
actionlint 1.7.12, shellcheck 0.11.0, yq 4.52.2. The jq the rooms resolve is `/usr/bin/jq`,
`jq-1.7.1-apple` — probe inside a round-3 room (`ic-fix2/logs/21-https-tags.log`: `command -v jq`
→ `/usr/bin/jq`, `jq --version` → `jq-1.7.1-apple`); the "jq 1.6" recorded earlier is corrected.

## Round 3: clone, patch, branch, mirror

```sh
git clone https://github.com/bohica-labs/claude-mp claude-mp          # logs/00-clone.log
git -C claude-mp apply --check $REPO/rewrite/spike/install-check/PATCH.diff   # clean
git -C claude-mp apply       $REPO/rewrite/spike/install-check/PATCH.diff
git -C claude-mp checkout -b r0-install-check-fix2                    # commit 2ec4fad (the fix-round file, blob 2f85103)
# ... the INST-C-1 edit ...
git -C claude-mp commit -q -m "ci: guard the entry's source type ..." # commit 962bd5c, workflow file only

git clone --quiet --mirror file:///Users/jmagady/dev2/vsdd-factory plugin-repo.git  # logs/20-mirror.log
git -C plugin-repo.git tag cf-lw-old  486b6835946fecb3778d94451a824b7efab83a61
git -C plugin-repo.git tag cf-lw-trial 6d2ae47e5c8fe375fac069e5fa28a16f07a85d7f
git -C plugin-repo.git tag -a cf-ann-trial -m "annotated scratch tag" 6d2ae47e5c8fe375fac069e5fa28a16f07a85d7f
git -C plugin-repo.git remote remove origin    # and the clone's; neither can push
```

## Round 3: the check step, run verbatim, leg by leg

Extraction and leg runner:

```sh
yq '.jobs.install-check.steps[] | select(.name == "Marketplace install check") | .run' \
  claude-mp/.github/workflows/install-check.yml > workflow-step.sh
# leg.sh: applies one trial edition of .claude-plugin/marketplace.json, runs the step script
# verbatim under clean.sh from the clone, writes logs/leg-<L>.{out,err,exit}, restores the
# marketplace, verifies the restore with cmp
VSD_LEG=P1 bash leg.sh mkt/P1.json workflow-step.sh
```

The trial editions (`mkt/*.json`) are generated with `jq -n` from one shape — one `vsdd-factory`
entry over the mirror or https — varying `ref`, `sha` and `version`; the mirror legs use path
`next/plugins/vsdd-factory` and version `1.0.0` (the plugin manifest's version at both commits);
N1's edition is a single `demo` entry with `"source": "./plugins/demo"`, version `0.1.0`, and a
one-file uncommitted `plugins/demo/.claude-plugin/plugin.json` added to the clone for the leg.
Leg C runs with no trial edit. Legs F5/F6 prepend a shim directory to the room's `PATH`
(`VSD_SHIM=$SCRATCH/shim-zero` / `shim-del`); the shim forwards to the real claude and, after a
successful `plugin install`, sets the record's `gitCommitSha` to zeros (F5) or deletes the field
(F6) in `$CLAUDE_CONFIG_DIR/plugins/installed_plugins.json`.

After each leg, `postleg.sh <leg> <expected-commit> <source-path> <repo> <plugin>` prints the room,
the recorded `gitCommitSha`, and `cmp` of the installed file list against
`git ls-tree -r --name-only <commit> -- <source-path>`. Outcomes are in `RESULTS.md`'s table; each
leg's exit is in `logs/leg-<L>.exit`.

Anonymous https tag peel, room git config, and jq, one probe (round 3; logs/21-https-tags.log):

```sh
VSD_LEG=https-peel bash clean.sh probe-https.sh
# git ls-remote https://github.com/bohica-labs/vsdd-factory.git "refs/tags/v1.0.0-rc.25" "^{}" ...
#   → v1.0.0-rc.25^{} 51023185658350afaacaa931a175103d915d14ba
#   → v1.0.0-rc.24^{} 89f6f87cf476b1f57d979962eabf0d9b20a49e69
# git config --list → (empty)   jq --version → jq-1.7.1-apple
```

Github-source probes (Q1, Q2): `mkt/Q1.json` is a one-entry manifest whose source is
`{"source": "github", "repo": "bohica-labs/vsdd-factory", "ref": "…", "sha": "…"}`;
`claude plugin validate .` on it passes (`logs/probe-Q1-validate.out`). `probe-q2.sh` runs the step's
new jq block verbatim against the three source shapes (github object, relative-path string,
git-subdir object) — output in `logs/probe-Q2-derivation.out`. Leg G1 then runs the whole step on a
github-source edition end to end (`logs/leg-G1.out`, exit 0).

Isolation probes (round 3): `claude plugin marketplace list` re-running in leg P1's room
(`logs/30-P1-list.log`), and `find` over all 24 fake `HOME`s and `TMPDIR`s — 0 files.

Lint and patch regeneration (round 3):

```sh
actionlint claude-mp/.github/workflows/install-check.yml                 # exit 0
{ echo '#!/bin/bash'; cat workflow-step.sh; } > workflow-step-shebang.sh
shellcheck -s bash workflow-step-shebang.sh                              # exit 0
git -C claude-mp diff ce3793a87d20dfac42e1781a2931714d6d2a8307 r0-install-check-fix2 \
  -- .github/workflows/install-check.yml > PATCH.new                     # 150 lines, 7093 bytes
```

Apply-check on the base commit (done via a stash/checkout detour; a detached worktree at `ce3793a`
does the same):

```sh
git -C claude-mp apply --check PATCH.new      # clean on ce3793a
git -C claude-mp apply PATCH.new
git -C claude-mp hash-object .github/workflows/install-check.yml
# 42510051758091ad8cff6d87a5b936589454a926 — matches the diff's index 0000000..4251005 line
```

Copied to the repository: `rewrite/spike/install-check/.github/workflows/install-check.yml` and
`PATCH.diff`, each `cmp`-byte-identical to the clone's file and diff.

## Round 2: clone, branch, mirror (as run, with the two corrected sentences)

```sh
git clone https://github.com/bohica-labs/claude-mp claude-mp     # logs-clone.txt
git -C claude-mp apply --check ../PATH/TO/PATCH.diff            # clean
git -C claude-mp apply ../PATH/TO/PATCH.diff                    # the builder's patch
git -C claude-mp checkout -b r0-install-check-fix               # + commit fc1d810 (workflow file only)
```

Rehearsal mirror. **A local mirror used as a source must be written as a `file://` address with no
host** (INST-2): a bare absolute path as `source.url` is rejected — `Invalid git URL … Supported:
https, http, ssh …, user@host:path, or a local file:// address with no host` — so the install fails
before it can use the mirror. Quoted from the builder's `run2-n4.log` (round 1), not from a round-2
log; the round-2/3 mirror legs use the `file://` form throughout.

```sh
git clone --mirror file:///Users/jmagady/dev2/vsdd-factory plugin-repo.git
git -C plugin-repo.git tag scratch-old-2026-11-25  486b6835946fecb3778d94451a824b7efab83a61
git -C plugin-repo.git tag scratch-trial-2026-11-25 6d2ae47e5c8fe375fac069e5fa28a16f07a85d7f
```

Step extraction and leg invocation (round 2):

```sh
yq '.jobs.install-check.steps[] | select(.name == "Marketplace install check") | .run' \
  .github/workflows/install-check.yml > workflow-step.sh
VSD_SCRATCH=$SCRATCH bash clean-run.sh workflow-step.sh > logs-legX.out 2> logs-legX.err
```

Legs A (correct entry, exit 0), B (ref/sha disagree, exit 1) and C (marketplace as it stands,
exit 1 at `secops-factory`) and the record-sha guards P3a/P3b are as recorded in the previous
`RESULTS.md`; their quotes stand. The `Invalid git URL` quote in the INST-2 correction belongs to
round 1's `run2-n4.log`, as the confirmation noted.

Observed state, leg A's room (`room.UvH3mX`):

```sh
jq '.plugins["vsdd-factory@claude-mp"][0] | {gitCommitSha, version}' \
  "$ROOM/plugins/installed_plugins.json"
# {"gitCommitSha":"6d2ae47e5c8fe375fac069e5fa28a16f07a85d7f","version":"1.0.0"}
```

## Round 1 (builder), as the commands actually stood

Scratch `/Users/jmagady/.vsdd-installs/check.PP91VP/`, clone at `ce3793a`, branch
`r0-install-check` (commit `695ead0a`, workflow file only), rooms `room1`…`room5b`, and a wrapper
that stripped only `ANTHROPIC_*`/`CLAUDE_*` variables — it kept the real `HOME`, so git could read
`~/.gitconfig` (helper: `gh auth git-credential`). Claims of a credential-free run rest on that
wrapper and do not hold.

- Run 1 (`run1.log`): the spec's commands by hand, plus the version assertion. `CHECK.md` infers —
  from the configuration, without rerunning it ("almost certainly … confirming it would mean using
  the user's token") — that the leg passed only because git could use the user's credential. Stated
  as fact in earlier corrections; now marked as the inference it is. `secops-factory` installs only
  with a credential (shown positively by every round's leg C).
- N4 rehearsal with the mirror: attempt 1 — bare path rejected (`run2-n4.log`); attempt 2 —
  `file://` URL, `ref`=tag + `sha` of the same commit (`run3-n4-fileurl.log`; stops after
  `Provides:` — validate not shown; `CHECK.md`'s rerun validates, exit 0); attempt 3 — older tag +
  sha of that same commit (`run4-n4-oldtag.log`); variant A — `ref` only; variant B — **neither
  `ref` nor `sha`** (`run5-n4-variants.log`), earlier mislabelled "sha only". A real sha-only entry
  pins correctly (`CHECK.md` log 23; first run through the step script: confirmation leg P3; second:
  round-3 leg P3).

Commands of round 1 were run with the builder's weaker wrapper; they have not been rerun that way.
Where round 1's record disagreed with `CHECK.md`, this page follows `CHECK.md`.
