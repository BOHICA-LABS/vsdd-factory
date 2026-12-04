# Marketplace install check — corrected record (second correction pass)

Supersedes the trial record and its first correction wherever they differ. This pass closes the
check's own findings on the record and the workflow: **INST-5** (five statements still wrong or
overstated), **INST-C-1** (the step crashed on a relative-path source) and **INST-C-2** (overclaims
the first correction added). INST-C-3 — the spec does not yet describe the workflow — is the
orchestrating session's. INST-1 stays withdrawn; INST-3 (the private `secops-factory` source) waits
for the user.

**Provenance.** Every quoted line below was printed by a command in one of the scratch directories
named with it: the builder's trial `~/.vsdd-installs/check.PP91VP/`, the independent check
(`CHECK.md`, `check-check.3gEbiA`), the fix round (`ic-fix.sMBitU`), the confirmation (`CONFIRM.md`,
`ic-confirm.rst9vD`) and this pass (`ic-fix2.dVj7KI`; all under `/Users/jmagady/.vsdd-installs/`,
logs in `logs/` there). The first correction's blanket sentence — every quote from its own scratch —
is withdrawn: some of its quotes came from the builder's `run2-n4.log` and from `CHECK.md`.

Setup: marketplace `bohica-labs/claude-mp` at `ce3793a87d20dfac42e1781a2931714d6d2a8307` (main; the
tip has not moved since the builder's trial), claude `2.1.332 (Claude Code)`, macOS 26.5.2 (25F84)
arm64, git 2.50.1 (Apple Git-155), actionlint 1.7.12, shellcheck 0.11.0, yq 4.52.2. The jq the
clean room resolves first is `/usr/bin/jq`, `jq-1.7.1-apple` (probe inside a room,
`ic-fix2/logs/21-https-tags.log`); the earlier records' "jq 1.6" is corrected wherever it stands.

## The true clean room

This pass's `clean.sh` (same as the fix round's except `TMPDIR`, which is a fresh empty directory
instead of the unchecked `/tmp`):

```sh
exec env -i \
  HOME="<fresh empty dir>" \
  PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/opt/homebrew/anaconda3/bin:/Users/jmagady/.local/bin" \
  TMPDIR="<fresh empty dir>" LANG="en_US.UTF-8" TERM="${TERM:-xterm-256color}" \
  GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 \
  CLAUDE_CONFIG_DIR="<fresh room>" \
  bash --noprofile --norc -e <script>
```

- `git config --list` inside a room prints nothing (`ic-fix2/logs/21-https-tags.log`): no system or
  global git setting — so no credential helper — is reachable. An anonymous `git ls-remote` to
  github.com works from the room (same log): the https legs run with no credential.
- **Nothing leaked in**: `claude plugin marketplace list` in leg P1's room shows only
  `anthropic-plugin-directory` (built in) and `claude-mp` (`ic-fix2/logs/30-P1-list.log`). This is
  the check the fix round never ran.
- **Nothing leaked out**: `find` over all 24 fake `HOME`s and all 24 fake `TMPDIR`s of this pass's
  24 runs sums to 0 files (24 is `rooms.txt` as the second confirmation counted it, leg G1 the last;
  an earlier form of this sentence said 23).
- All CLI state lands in the room (`.claude.json`, `settings.json`, `backups/`, `plugins/`).
- Scoping of the earlier claims: the fix round's empty fake `HOME`s showed "nothing leaked out"
  only; its `TMPDIR=/tmp` was never checked, and "nothing leaked in" was not shown by it. Its "every
  run, like every rerun in CHECK.md, used clean-run.sh" is false: `CHECK.md` used its own
  `clean.sh` (plus one `claude --version` outside any room), and its P3a/P3b probes ran under
  `run-probe.sh` with no `env -i` (they run no claude or git command). `~/.claude` was not pointed
  at (`CHECK.md`'s wording); "never touched" is withdrawn — no run demonstrated it.

## Runs of this pass: the step, verbatim, both ways

Method (as in the earlier rounds): fresh clone at `ce3793a`; the incoming `PATCH.diff` applied; the
fix committed on branch `r0-install-check-fix2` (commit `962bd5c`, workflow file only); the step's
`run:` extracted with `yq` and run verbatim in the clean room from the clone, one trial edition of
`.claude-plugin/marketplace.json` per leg, restored afterwards (`cmp`-checked). The mirror is
`git clone --mirror file:///Users/jmagady/dev2/vsdd-factory` with tags `cf-lw-old` (`486b6835`),
`cf-lw-trial` (`6d2ae47e`) and `cf-ann-trial` (annotated, `6d2ae47e`). The N1 legs use a one-file
uncommitted plugin `plugins/demo` (`demo`, version `0.1.0`) added to the clone for the leg.
`N1old` is the same leg against the baseline step (the fix-round file, blob `2f85103…`).

| Leg | Entry (`ref`/`sha`) | Exit | What it shows |
|---|---|---|---|
| C | the marketplace as it stands | 1 | fails, loudly, at `secops-factory` (below) |
| N1 | `"source": "./plugins/demo"` | 0 | the relative-path entry now passes: `demo@0.1.0: installed, validated, version matches marketplace entry` |
| N1old | same entry, pre-fix step | 5 | the bug on the baseline: `jq: error … Cannot index string with string "url"` |
| N2 | abbreviated sha `6d2ae47e` | 1 | `claude plugin validate .` refuses it: `Must be a full 40-character lowercase git commit SHA` |
| P1 | `cf-lw-trial` / `6d2ae47e` | 0 | both assertions pass; installed tree EQUAL to `6d2ae47e` (127 files); record sha `6d2ae47e` |
| P2 | `cf-ann-trial` (annotated) / `6d2ae47e` | 0 | both assertions pass; tree EQUAL |
| P3 | *(no ref)* / `486b6835` | 0 | **the sha-only leg, end to end**: record sha `486b6835`, tree EQUAL (41 files); `installed record gitCommitSha equals marketplace entry sha` |
| P4 | https `v1.0.0-rc.25` / `51023185…`, version rc.25 (an rc.25 entry with a sha) | 0 | both assertions over https; tree EQUAL (1278 files) |
| F1 | `cf-lw-trial` / `486b6835…` | 1 | `ref/sha disagreement … resolves to: 6d2ae47e… but the entry pins sha 486b6835…`; the room's record shows the sha won (tree `486b6835`) |
| F2 | `cf-ann-trial` / `486b6835…` | 1 | disagreement; the resolved list shows the peeled commit and the tag object |
| F3 | `cf-no-such-tag` / `6d2ae47e…` | 1 | `ref/sha assertion … not found in …` — a missing ref is ignored silently by the CLI; the assertion catches it |
| F4 | https `v1.0.0-rc.25` / `89f6f87c…`, version rc.24 | 1 | disagreement over https (`51023185…`, `fdfb5133…` vs pinned `89f6f87c…`); the sha won: record `89f6f87c`, tree EQUAL to rc.24 (1274 files) |
| F5 | as P1; a shim zeroes the record's `gitCommitSha` after install | 1 | `sha mismatch for vsdd-factory: installed record 0000… != marketplace entry 6d2ae47e…` |
| F6 | as P1; a shim deletes `gitCommitSha` | 1 | `sha assertion for vsdd-factory: no gitCommitSha in …/installed_plugins.json … (format observed in claude 2.1.332, not documented)` |
| G1 | github source `bohica-labs/vsdd-factory`, `v1.0.0-rc.25` / `51023185…`, version rc.25 | 0 | the github-type source installs and both assertions run against the derived url (below) |

Quotes, leg C (logs `logs/leg-C.out` and `logs/leg-C.err`: two of the three lines are in `.err`):

```text
vsdd-factory@1.0.0-rc.25: installed, validated, version matches marketplace entry
✘ Failed to install plugin "secops-factory@claude-mp": Failed to clone repository for git-subdir source: ...
fatal: unable to get password from user
```

Leg G1 (log `logs/leg-G1.out`) — the two assertions run on the derived url
`https://github.com/bohica-labs/vsdd-factory.git`, and the installed tree
(`plugins/cache/claude-mp/gf/1.0.0-rc.25/plugins/vsdd-factory`, repo layout preserved) is EQUAL to
`51023185` (1278 files):

```text
gf: installed record gitCommitSha equals marketplace entry sha
gf: marketplace ref v1.0.0-rc.25 resolves to the entry sha in the source repository
gf@1.0.0-rc.25: installed, validated, version matches marketplace entry
```

**Probe Q2** runs the step's new jq block verbatim on the three source shapes
(`logs/probe-Q2-derivation.out`):

```text
gf-probe     -> url=[https://github.com/bohica-labs/vsdd-factory.git] ref=[cf-lw-trial] sha=[6d2ae47e…]
rel-probe    -> url=[] ref=[] sha=[]
git-sub-probe-> url=[file:///x/plugin-repo.git] ref=[cf-lw-trial] sha=[6d2ae47e…]
```

**Probe Q1**: the marketplace grammar accepts a github-type source with `ref` and `sha` —
`claude plugin validate .` on such a manifest prints `✔ Validation passed with warnings` (the only
warning is the missing marketplace `description`), exit 0 (`logs/probe-Q1-validate.out`).

## What the workflow file now does (INST-C-1)

The fix-round step read `.source.url`, `.source.ref` and `.source.sha` directly. When an entry's
source is a relative-path string, `.source` is a string and jq dies with
`Cannot index string with string "url"` (exit 5) — leg N1old — after install and validate have
already passed. The step now reads the entry's source **once**, guarded:

```jq
.source | if type == "object" then . else {} end
| if (.source // "") == "github" and (.repo // "") != "" then
    {url: "https://github.com/\(.repo).git", ref: (.ref // ""), sha: (.sha // "")}
  else {url: (.url // ""), ref: (.ref // ""), sha: (.sha // "")} end
```

and, when both `ref` and `sha` are set and no url is derivable, prints
`<p>: source has no clone url; the ref/sha ls-remote assertion is skipped` instead of running
`git ls-remote ""` (which exits 128 with `fatal: bad repository ''`: a line no log of this pass holds;
it was printed by the confirmation's probe, `CONFIRM.md`, and again by leg G1old of the second
confirmation, `CONFIRM-2.md`). Leg N1 shows the relative-path
entry passing; P1–P4 and F1–F6 show the unchanged assertions still passing and failing loudly on the
same editions as the confirmation's legs; G1 shows the derived github url driving both assertions
end to end. `actionlint` on the file: exit 0. `shellcheck` on the extracted step: exit 0.

`PATCH.diff`: one file (`.github/workflows/install-check.yml`, 144 lines); `git apply --check` clean
on `ce3793a`; the applied blob `42510051758091ad8cff6d87a5b936589454a926` matches the diff's
`index 0000000..4251005` line; byte-identical (`cmp`) to the spike mirror. No trial edition and
nothing for the private source is in it — no `secrets.`, token, skip, `continue-on-error`,
`insteadOf` or credential helper.

## Corrections of record (INST-5), each with what shows it

1. **README_MISSING attribution.** Withdrawn: "the rewrite plugin's validate prints
   `README_MISSING`". The runs show: the marketplace's current `1.0.0-rc.25` plugin
   (`plugins/vsdd-factory`) prints `✘ … README_MISSING` — "a problem the plugin directory refuses a
   submission for" — and `⚠ … ICON_MISSING` (leg C here, quoted; also P4, F4, G1; CONFIRM's C, P4,
   F4; and, per `CHECK.md`, `secops-factory`). The rewrite plugin, at both `6d2ae47e` and
   `486b6835`, prints only the warning `PRIVACY_URL_MISSING` above `These plugin directory checks do
   not change the result below` (leg P1 here and in CONFIRM; the fix round's legs A and B).
2. **The sha-only leg, added.** Leg P3 above: exit 0, installed tree identical to `486b6835`
   (41 files), record sha `486b6835`. The citation is corrected to `CHECK.md` log 23 **alone**; log
   25 is the leg that sets neither `ref` nor `sha`. Before the confirmation, no sha-only entry had
   run through the step script; the confirmation's P3 was its first run and this P3 its second.
3. **Credential explanations marked as inference.** The statements "held only because git could use
   the user's credential" and "passed because of the credential leak" stated as fact what
   `CHECK.md` infers without having rerun it ("almost certainly … confirming it would mean using the
   user's token"). The record now reads: `CHECK.md` infers, from the configuration (the Xcode system
   gitconfig and `~/.gitconfig`'s `gh` helper, both unreachable in a true clean room), that the
   builder's clone succeeded via the user's credential; no run demonstrated or reran it.
4. **Clean-room and leak claims limited to what ran.** Done in "The true clean room" above: the
   fix-round evidence covers "nothing leaked out" of its fake `HOME`s; "nothing leaked in" and
   `TMPDIR` are shown by this pass's runs (P1-room `marketplace list`; 0 files across all fake
   `HOME`s and fresh `TMPDIR`s); the `clean-run.sh`-everywhere sentence is corrected; `~/.claude`
   "never touched" is reduced to "not pointed at".
5. **jq.** The rooms ran `/usr/bin/jq` `jq-1.7.1-apple` (probe in `ic-fix2/logs/21-https-tags.log`);
   "jq 1.6" is corrected here and in `COMMANDS.md`.

## Statements the first correction added without a run behind them (INST-C-2)

- Withdrawn: "the full check passing end to end was shown on a marketplace whose two entries were
  correct and readable (leg A)". Leg A's marketplace had **one** entry — `secops-factory` was
  removed for the leg, as its own text records. What runs show: a single-entry marketplace passes
  end to end (leg A; P1 here); a marketplace with both entries has never passed without a
  credential (leg C in the fix round, the confirmation, and here).
- Withdrawn: "release tooling must keep writing both from the same tag; the x1 pull request does".
  Shown instead: the release rule is R1's, in `rewrite/spec/packaging/plugin-release.md`; X1 is a
  future manual pull request and `cutover-steps.md`'s X1 changes only the `ref`. An rc.25 entry with a
  sha — https, ref `v1.0.0-rc.25`, sha set to the tag's commit `510231856583…`, version `1.0.0-rc.25` —
  passes end to end (leg P4); the same entry pinning rc.24's `89f6f87c…` fails loudly (leg F4). X1 as
  specified carries no sha, so it exercises neither sha assertion.
- The version pin (INST-6) restated: what supports it is the fetched `install.sh`, which accepts a
  VERSION argument, and the 2.1.332 release manifest, which lists `linux-x64` (confirmation). The
  install step itself has never run anywhere; the `2.1.332 (Claude Code)` every leg prints is the
  local CLI, not the pinned installer's.
- The N4 caveat is restored and then answered: the sha-pin evidence was `file://`-only when the
  first correction wrote "an entry's sha pins and is enforced". It now holds over https too, with
  the real annotated tags: P4 (pass) and F4 (fail) here, and the confirmation's legs of the same
  names.
- "Runs this check on every pull request and push" becomes "**would** run": the workflow is not
  merged, and as the marketplace stands its first CI run fails at `secops-factory` until INST-3 is
  decided.
- The "closed" sentence is narrowed: the first correction dealt with INST-2, INST-4 and INST-6;
  INST-5 is closed by this pass. Quotes are attributed per scratch directory (see Provenance).

## Verdicts

- **N3 holds for the CLI**: `validate`, `marketplace add`, install from a public source and
  `tag --dry-run` run with no credentials of any kind and keep all state in `CLAUDE_CONFIG_DIR`
  (`CHECK.md`'s runs; this pass's rooms agree). The check still fails on a private source.
- **N4**: an entry's `sha` pins the install, and the check enforces it; a `ref` set next to a `sha`
  is trusted only when it resolves to that sha. Tested over `file://` (P1–P3, F1–F3, F5, F6) and
  over https with the real annotated tags (P4 pass, F4 fail; G1 over https from a github source).
- **The private source.** `bohica-labs/secops-factory` cannot be read anonymously; the step fails
  there loudly, by design — `fatal: unable to get password from user` (leg C). The user chooses:
  make the repository public, give the workflow a read-only token, or remove the entry (INST-3). No
  token step, skip or allow-list was built, and none is proposed here.

## Logs of this pass (`~/.vsdd-installs/ic-fix2.dVj7KI/`)

| File | Contents |
|---|---|
| `logs/00-clone.log`, `logs/20-mirror.log` | the clone; the mirror and its tags |
| `logs/21-https-tags.log` | anonymous https tag peel (rc.25 → `51023185…`, rc.24 → `89f6f87c…`), the room's empty `git config --list`, and the room's `jq-1.7.1-apple` |
| `logs/leg-{C,N1,N1old,N2,P1,P2,P3,P4,F1,F2,F3,F4,F5,F6,G1}.{out,err,exit}` | the legs; `tree-<L>.{actual,expected}` the tree comparisons |
| `logs/probe-Q1-validate.out`, `logs/probe-Q2-derivation.out` | the github-shape probes |
| `logs/30-P1-list.log` | `marketplace list` in P1's room |
| `rooms.txt` | leg → room, fake `HOME`, fake `TMPDIR` for all 24 runs |
| `clean.sh`, `leg.sh`, `postleg.sh`, `shim-zero/claude`, `shim-del/claude`, `mkt/*.json` | wrapper, leg runner, post-check, the two shims, the trial editions |

The scratch clone is left on `r0-install-check-fix2` with no `origin` remote; the mirror has no
remote either. Nothing was pushed, and no pull request or issue was touched.
