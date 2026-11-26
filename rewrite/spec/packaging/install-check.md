---
kind: packaging
id: install-check
package: R0
sources: [packaging.md#2.8, packaging.md#2.13, BLUEPRINT.md#9.1]
---

# The marketplace install check

`install-check` is a workflow in `bohica-labs/claude-mp`, run on every pull request and push there. It is the check
that would have caught the five releases (rc.2 to rc.6) that installed nothing and reported success. It has no
dependency and protects cutover step X1, so it is built first (package R0, [[package:R0]]).

```sh
export CLAUDE_CONFIG_DIR="$(mktemp -d)"                 # a clean room; the runner's own state is untouched
claude plugin validate .
claude plugin marketplace add "$PWD"
for p in $(jq -r '.plugins[].name' .claude-plugin/marketplace.json); do
  claude plugin install "$p@claude-mp"
  manifest=$(find "$CLAUDE_CONFIG_DIR/plugins/cache/claude-mp/$p" -path '*/.claude-plugin/plugin.json' | head -1)
  [ -n "$manifest" ] || { echo "install of $p populated nothing"; exit 1; }
  claude plugin validate "$(dirname "$(dirname "$manifest")")"
done
```

It also asserts that the installed manifest's `version` equals the entry's, and two things about the pin:

- For an entry that sets `sha`: the commit the install recorded equals it. The record is the field `gitCommitSha` of
  the clean room's `plugins/installed_plugins.json`, a format seen on Claude Code 2.1.332 and not documented, so the
  check fails loudly when the field is absent.
- For an entry that sets `ref` and `sha`: the ref names that sha in the source repository (`git ls-remote`, a
  tag's own commit included). When the two disagree the platform installs the sha and ignores the ref without a
  word, so a stale sha would install the wrong commit and report success.

An entry whose source has no clone address, such as a relative path, is checked for install, validation and
version only, and the step says so. The workflow may only read the repository (`permissions: contents: read`),
and it installs the Claude Code version named in one variable at its top and prints it. The file as tried, the
patch against the marketplace repository and the record of the trial are in `rewrite/spike/install-check/`.

It needs no API key if plugin commands work without credentials, which is assumption N3 below. A plugin whose
source repository the runner cannot read fails the check at its install: how the check treats a private source
is for the user to decide (ledger entry `INST-3`), and the pull request waits for that and for the user's word.

What it rests on, from the assumptions of the packaging design ([[packaging:packaging-assumptions]]):

- **N3** — `claude plugin validate`, `marketplace add`, `install` and `tag` run in CI with no credentials, and honour
  `CLAUDE_CONFIG_DIR`. R0 is the test; if it fails, `install-check` runs with a key, or is run by hand before each
  marketplace merge. Held in a clean room on macOS with Claude Code 2.1.332 for `validate`, `marketplace add`, an
  install from a public source and `tag --dry-run`; the first run in CI is still the test.
- **N4** — a `git-subdir` entry whose `ref` is a tag and which also sets `sha` installs correctly. Tested by R0 on
  the X1 pull request, which pins `v1.0.0-rc.25` ([[packaging:cutover-steps]]). Held locally, over https, for that
  tag with its commit; the pull request's own run is the test of record.
- The check is the mitigation for the risk of silent marketplace install failure
  ([[topic:risks-packaging]]).
