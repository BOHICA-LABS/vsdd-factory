---
kind: packaging
id: terminal-shim
package: T1
sources: [packaging.md#2.10, BLUEPRINT.md#4.1]
---

# The terminal shim

`<plugin>/bin/` is on `PATH` only for the Bash tool, and the plugin's cache path changes with every version.
`vsdd doctor --install-shim` ([[command:doctor]]), which `setup` offers with the person's confirmation, writes
`~/.local/bin/vsdd`: a few lines of `sh` that find the plugin directory to use and run its `bin/vsdd`.

It does not use a recorded path, which changes with every update, or the newest directory in the plugin cache, which
may be another project's version: projects can pin different tags, and during the cutover the rc.25 directories have
no `bin/vsdd` at all. It reads `${CLAUDE_CONFIG_DIR:-~/.claude}/plugins/installed_plugins.json` and takes the
`vsdd-factory@<marketplace>` entry whose `projectPath` is the current directory (or the `-C` argument) or an ancestor
of it, the deepest match winning, and failing that the entry of scope `user`; two winners is a refusal. It then
checks that the install path has `bin/vsdd`; if it does not, it prints the command that reinstalls or updates the
plugin for this project (`claude plugin update <key> --scope <scope>`) and exits 2. A file that is not JSON, and no
matching entry, is the same refusal with the file named.

`vsdd doctor` keeps the shim's state, one digest against the file's SHA-256: `current` (the file is the shim this
release writes), `old` (a digest of an earlier release, replaced on install), `foreign` (a file this plugin did not
write, a symlink or a directory) and `absent`. The installer writes a `.vsdd-<pid>.tmp` beside the target and
renames it over the target, so a kill leaves the target whole; the next install removes a leftover whose bytes are a
non-empty prefix of the shim and whose pid is no longer alive — the installing process's own pid counting as a dead
one, since a name that carries it is that install's own earlier leftover — and no other file: an empty leftover, a
live process's temp and anything else beside the target are never touched. The installing run's own error path
unlinks the temporary file only when its own `open` had created it.

So the person-only commands (`vsdd decide`, `vsdd import`, `vsdd init --fresh`, `vsdd config set`,
`vsdd lock release --force`) always run the code of the version this project uses. With it, `vsdd decide`,
`vsdd lock release`, `vsdd config set`, `vsdd explain` and `vsdd doctor` work in a terminal, which is where the
designs send a person when a session cannot help.

Every message to a person names the in-session form first and the terminal form second
([[doc:conventions]]), because the in-session form needs no shim.

Built by package T1 with the rest of `vsdd doctor` ([[package:T1]]).
