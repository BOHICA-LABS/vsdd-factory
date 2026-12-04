# Releasing vsdd-factory

A release has no binaries, no bot commit, no release branch and no back-merge. A person does two
things: merges a version pull request, and merges the marketplace pull request. This is the
plugin's own release; `vsdd release` releases a project that uses the plugin.

## The procedure
1. Run `uv run --no-sync python tools/release.py prepare <x.y.z>`. It writes the version into
   `plugins/vsdd-factory/.claude-plugin/plugin.json`, moves the entries of `## [Unreleased]` under
   a `## <x.y.z> — <date>` heading in CHANGELOG.md, and writes the Claude Code version the release
   is tested through, read from the `claude` on the path or given as `--claude <path>`. It refuses,
   each refusal with its remedy printed: a version not above the newest released heading, or below
   `plugin.json`'s, and a tag that exists already (choose a higher version); no `## [Unreleased]`
   heading and no `## <x.y.z>` heading, and an `## [Unreleased]` that holds no entry (write the
   entries under `## [Unreleased]`); no version from the `claude` binary (pass --claude <path>); a
   Claude Code below the floor the roster names (update Claude Code). A version that is no
   `x.y.z` is a usage error: exit 2, with the usage line. Open a normal pull request with what
   it wrote; CI passes; merge it.
2. `.github/workflows/release.yml` runs on every push to `main` and to `develop`. Its `check` job
   first asks whether the tag `vsdd-factory--v<version>` exists:
   - `check` — the tag absent: every job runs; at this commit `release` and `marketplace` publish
     what is missing, at another the run ends. Its modes are `full`, `finish` and `none`.
   - `verify` — the static, unit and workflow tiers, and the story tier.
   - `e2e` — the end-to-end tier, on the version the release is tested through.
   - `tested` — the verdict of the tested version, published.
   - `untested` — the verdict of the untested runs, published.
   - `tag` — `claude plugin tag plugins/vsdd-factory --push`.
   - `release` — a release page whose notes are cut from the version's CHANGELOG section.
   - `marketplace` — the pull request in `bohica-labs/claude-mp` that moves the entry's `ref`
     and `sha`.
   A manual run takes the input `skip_e2e`.
3. In `bohica-labs/claude-mp`: review the pull request, its checks pass, merge it. Until it
   merges, no user can receive the release; reverting it is the rollback.

## What holds
- Every job is idempotent: an existing tag, release or pull request is detected and skipped.
- The tag and its commit are pinned together, and a tag is never moved; a bad release takes the
  next number.
- If `verify` fails, the fix is a normal pull request, and the push that merges it runs the
  release again at the new tip.
- A manual run with `skip_e2e` says in its summary that nothing was checked of the tested version.

## Secrets
- `CLAUDE_MP_PAT` — read by `marketplace`; a fine-grained token on `claude-mp` alone, Contents
  and Pull requests read and write. Without it the job warns and prints the command to run by
  hand in a clone of that repository, and the previous pin stands.
- `ANTHROPIC_API_KEY` — the jobs that start real sessions.

Set a secret in your own terminal, and paste the value at the prompt: no value goes into a file, a
commit, a log or a session.

    gh secret set CLAUDE_MP_PAT --repo BOHICA-LABS/vsdd-factory
    gh secret set ANTHROPIC_API_KEY --repo BOHICA-LABS/vsdd-factory
    gh secret list --repo BOHICA-LABS/vsdd-factory

## Why the marketplace is a separate repository
Publishing and rolling back are a change there, never a moved tag here. A user's machine receives
the plugin directory alone.

## Versions
After 1.0.0 the version follows semantic versioning over what a project depends on: the state
layout and project configuration, the names of skills and workflows, and the `vsdd` commands.
