---
kind: packaging
id: cutover-steps
package: CO2
sources: [packaging.md#the-repository-and-the-marketplace, BLUEPRINT.md#2.3, BLUEPRINT.md#9.6, decisions.md#D33]
---

# Cutover of the repository and the marketplace

Steps X0 to X8. Package CO2 depends on everything above and on three proofs passed: E3, E4 and the team
proof M5 ([[package:CO2]], [[packaging:proof-greenfield]], [[packaging:proof-brownfield]],
[[packaging:proof-team]]). The team proof is a gate by decision D33, so that 1.0 ships with team use
proven and offered; when it has passed is stated in its own file.

| Step | Who | What |
|---|---|---|
| X0 | builder | Rehearse. In `~/Dev/vantage` (its old state file is 109 bytes, so it is effectively empty), run `claude --plugin-dir <repo>/next/plugins/vsdd-factory`. Confirm the hooks stay inert on old state and the session starts cleanly with the stale `agent` setting present. Nothing is installed or changed. |
| X1 | person | Merge a pull request in `claude-mp` that changes the entry's `ref` from `main` to `v1.0.0-rc.25` and sets its `sha` to the commit that tag names (`51023185658350afaacaa931a175103d915d14ba`), the pin assumption N4 describes, which `install-check` then holds. This is the same commit, so nothing changes for anyone, but installs no longer follow `main`. |
| X2 | person | Tag `archive/rc-line` at the tip of `origin/develop` and push it. |
| X3 | builder | The promotion commit on `rewrite/v1`: delete the old tree, move every entry of `next/` to the root, the dot-entries too (the glob `git mv next/* .` leaves them), delete `.github/workflows/next.yml`. Then `uv run python tools/check.py` must pass ([[packaging:check-command]]). `git diff --stat -M -B` should show renames and deletions only. A second commit prepares 1.0.0 (below). |
| X4 | person | Open the pull request to the integration branch. Update the required checks ([[packaging:ci]]). Merge. |
| X5 | person | Release 1.0.0 ([[packaging:plugin-release]]). The marketplace pull request also rewrites the entry's description. Merge it after `install-check` passes ([[packaging:install-check]]). |
| X6 | person | Collapse the branches (decision D25, [[doc:decisions]]: fast-forward `main`, make it the default, delete `develop`), and close the open dependency pull requests and feature branches that target Rust code. |
| X7 | person, with the tool | Migrate the projects ([[packaging:cutover-projects]]), run where the projects are. |
| X8 | builder | When the last project is done and `rewrite/STATE.md` says so, first `uv run --no-sync python -B tests/design/fill.py --write`, then delete `rewrite/`, in one commit: the copy must be made and committed before the deletion, or a test between the two measures neither home. |

What the promotion commit deletes is listed in [[packaging:cutover-deletions]]; the archive tag of step X2 and the
marketplace pin of step X1 are what make it safe; neither may be skipped. X3's dot-entries are `.github/` (with
`release.yml`, `e2e.yml` and `ci.yml`), `.nvmrc`, `.gitignore`, `.gitattributes` and `.semgrep.yml`; their move is
what makes `release.yml` the root's at X4 and X5. X3 is made in a fresh clone; with `-B` the files whose path
both trees share show as renames from `next/` (plain `-M` shows them as modified); in a checkout that has been
used, the empty folders the moves leave are removed and `git status --ignored` is read. The merge of X4 is the first release run — a push to the
integration branch, which `release.yml` runs on, in full when the version of `plugin.json` has no tag. A release
waits on `verify`, the six story legs and the ten `origin` jobs ([[packaging:plugin-release]]). The first run
of `e2e.yml` on GitHub's runners comes before the first release where a dispatch from the branch is possible;
otherwise the first release is expected to stop at `e2e`, and is started again when the probe's screens are
known. Two preparations belong before that merge. The promotion pull request holds a second commit, `uv run
python tools/release.py prepare 1.0.0` — its `prepare` writes the one `TESTED_THROUGH` line that names the
Claude Code the release was tested through, taken from the machine that ran the proofs — made after
origin-proof has landed, because the landed test of the doctor's origin row replaces the empty line literally
and a prepared tree no longer holds it. And before X4 the owner sets `ANTHROPIC_API_KEY` and a working
`CLAUDE_MP_PAT` as repository secrets in their own terminal — the end-to-end job and the catalogue pin read
them — or decides that the first release is started by hand with `skip_e2e` after the merge's own run has
stopped.

Decision D27 ([[doc:decisions]]) settles the last step: run `tools/cutover.py plan`, pilot on `vantage`, migrate
all eight within two weeks, and add no legacy marketplace entry.
