---
kind: rule
id: secrets
package: H2
sources: [hooks.md#2.10, hooks.md#2.11.1, BLUEPRINT.md#5.4]
---

# secrets

Carries over the old `protect-secrets` hook (both entries), with the same reason codes so the old test
cases can be harvested as [[topic:rule-testing]] describes.

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse`, tools `Read`, `Grep`, `Bash`; plus the web tools the matcher names (`WebFetch`, `WebSearch`, the research tools) and the browser navigation tools |
| Result | `Block` |
| Fails | closed — "a secret or a holdout scenario cannot be unread" |
| Relax | yes (`[hooks.rules.secrets]`) |
| Spike exemption | no (the safety rules still apply inside a spike) |

## How a command is read

The rule judges a parsed command: `shell.py` splits it into segments at `;`, `&&`, `||`, `|` and
newlines, and, for a program of `HEREDOC_SHELL_READERS`, the segments of its `-c` string — one
level, every inner segment judged, a nested interpreter's own `-c` call among them; only outer
segments are entered, so no second level is. For each segment it judges, in order: the credential printers, the
environment listings, the secret variables, the files, and — for an agent row — the web addresses and
the uploads. The first block returns.

In `Bash` the rule blocks what it can read: a listed program or an input redirect naming a secret
file, a secret variable printed, a listing of the environment, a credential printed by `gh` or `git`
and, for an agent, a secret in a web address and an upload. A variable holding the path, a script, an
interpreter or a program outside the lists passes. What a segment runs inside itself is read where
the parser reads it. Keep secrets out of
the project tree and of the environment Claude Code starts in; `secret_globs` adds files.

Blocked:

- `Read` or `Grep` of `.env`, `.env.*` and `.envrc` (templates named `.example`, `.sample`, `.template`
  are allowed), of `.mcp.json` (it holds live keys in most projects), of home credential files
  (`~/.aws/**`, `~/.ssh/**`, `~/.netrc`, `~/.docker/config.json`, `~/.config/gh/**`, `~/.npmrc`, Claude
  Code's credential files), of `*.pem` and `*.key`, of `/proc/*/environ`, and of the configured
  `secret_globs` (`[hooks.rules.secrets]`, [[table:hooks-config-keys]]). The list is
  `SECRET_FILES` in `vsdd/rules/secrets.py`, the `(anchor, glob)` rows `name`, `abs` and `home`; names
  are compared without case, and both the literal and the resolved form of a path are judged.
- Shell reads of the same files by a listed read program (`cat`, `grep` and their fellows), by an
  input redirect of any program — read as at `/` when the segment's directory is unknown, where
  only the `name` rows can match, with a `$HOME/`-prefixed word read below the home — and shell
  copies (`cp`, `mv`, `rsync`, `scp`, `install`, `ln` — the destination — the last word, or the
  `-t`/`--target-directory` value of `cp`, `mv`, `ln` and `install` — is not read)
  and archives (`tar`, `zip`, `7z`, `gzip`, `bzip2`, `xz`, `zstd` — a word beginning `--exclude`, and
  the word after a bare `--exclude` or `-x`, are not reads). For `grep`, `egrep`, `fgrep`, `rg`,
  `awk`, `sed`, `jq` and `yq` the first word not beginning `-` is the pattern and is not read, unless
  `-e`, `-f`, `--regexp` or `--file` stands before it. For `curl` and `wget` the rule is closed
  toward refusal by a net over the programs' words, which reads no option table and no option
  grammar: a correction of any table cannot turn a refused command into a passing one. For wget,
  every word after the program word is searched but an address — a word that begins `http://` or
  `https://` in any case — and but the word directly after a writer word (wget's `--output-document`,
  `--output-file`, `--append-output` or `--ca-certificate`, or a word of one leading `-` whose last
  character is `O`, `o` or `a`) that itself begins with no `-` and holds no `:`, no `{` and no `[`:
  wget has no address scheme that reads a local file, so a word that falls out of an option's value
  is an address of the network, and the word after a writer word is the file wget writes. For curl
  no word is exempt but an address: a config curl may read with no word of the command saying so —
  a `.curlrc` found through `HOME`, `CURL_HOME` or `XDG_CONFIG_HOME` — can set `proto-default` and
  make an operand after a writer word a `file:` address, and the ways a shell can set those names
  (a prefix assignment, `env`, `export`, `set -a`, `declare -x`, a sourced script) leave no trace
  in the words, so the exemption is taken out rather than conditioned. From each
  searched word the file names it can carry are taken by its characters: the word itself; every
  suffix from its third character on when it begins with exactly one `-`; what follows the first
  `=` when it begins `--`, and what follows every further `=` inside that value; what follows
  every `@` and every `<`, both to the end and to the next `,` or `;`, with one pair of surrounding
  double quotes taken off; in a word that holds `{`, every run of characters between `{`, `,` and
  `}` as typed; and the path of a `file:` address. The word as typed goes once through the reader (`reads`, the shell's own glob);
  every candidate is judged as a literal name, resolved against the call's directory and the home,
  with no glob step; a candidate longer than 4096 characters is skipped, and no candidate is
  judged twice. A candidate the rule's own matcher names a secret file is a file word, and the
  command is refused. A secret among the file words blocks as `env_file_copy`, before the address
  and upload checks run.
- `gh auth token` and `git credential fill`, `gh auth status` with `--show-token` or a cluster
  holding `t`, and the `git credential-*` helpers.
- `echo` or `printf` of a secret-shaped variable (`$NAME`, `${NAME}`; the `${NAME+...}` and
  `${NAME:+...}` forms print no value and count nowhere), and `printenv` of one. The listings:
  `env` bare, after leading assignments or behind `command`, with flags but no command of its own
  (`env -0` dumps, `env FOO=1 pytest -q` runs `pytest`; the values of `-u`/`--unset`,
  `-C`/`--chdir`, `-P` and `-L`/`-U` are option values, not a command, so `env -u FOO` dumps, and a
  short-option cluster is walked letter by letter, so `env -0u FOO` dumps too; `env --version` and
  `env --help` print no environment and pass; `-S` means a command); `printenv`, `set` and `export`
  with no argument; `export -p`;
  `declare` and `typeset` bare or with exactly `-x`, `-p`, `-xp` or `-px` (bare: a departure from
  the plan's LIST, which stands them only with the flags — `declare` with no argument prints every
  variable) — the same piped to `grep`, `egrep`, `fgrep` or `rg`; piped to `wc`, which prints only
  counts, it passes.

Because the net reads no option table, some commands are refused though the program would read no
file there, and such a refusal is accepted; the way out is a name that is no secret file — and, for
wget, the separate spelling. Give wget's writer value as its own word (`-O <name>`, not `-O<name>`,
`--output-document=<name>` or `--ca-certificate=<name>`). Every spelling of curl's output is
judged, and a glued `-o<name>` is also searched by its suffixes, so write `-o <name>` for a name
whose tail is a secret class (`-ofoo.env`); `--data-raw` and `--form-string` with a secret file's
name are refused, as are a client certificate or key (`--cert`, `--key`) and a word without a
scheme of its own (`curl example.com/.envrc`). Because no word of a curl segment is exempt but an
address, a download to a name that is a secret class is refused whatever stands before it
(`-o ca.pem`, `--cacert ca.pem`, `-o .env`, `--connect-timeout 10 -o ca.pem`); the way out is the
person running the command themselves, or a name that is no secret class. The limit, with the
others the page has: a name
that only an expansion builds — a shell variable, a quote, a glob of the shell that matches
nothing yet, curl's own `{}` and `[]` in an upload name — and wrapper programs and `git credential`
behind a global option are not read by this rule, and neither is a curl or wget configuration the
command reaches in a way this page does not list — the rc under the `HOME`, `CURL_HOME`,
`XDG_CONFIG_HOME` or `WGETRC` the session started with, or a file one configuration names inside
another. The item 10 reading of the open list
(widen-rules-secrets-r4-C1-7) is rules-bash's and is built: wget's `-e`/`--execute` value is read
whatever its spacing (`post_file = .env` as the dense `post_file=.env`), a `-K`/`--config` file —
apart, attached (`-Kcfg`) or spelled `--config=` — is read whole, every `key = value` line's value
judged a candidate, a wget `-e`/`--execute` value the same way, and the rc file the command's own
`HOME`, `CURL_HOME`, `XDG_CONFIG_HOME` or `WGETRC` assignment — or an `export` of one of them in
an earlier segment — points at is read the same way —
a configuration that exists and cannot be read fails closed (`env_file_config`). A directory a
copy or archive program is handed is read whole in one listing — no depth limit, no symbolic
link followed, up to 2,000 entries, the source operands alone (a copy's last operand and — for
`cp`, `mv`, `ln` and `install`, which read `-t`/`--target-directory` as getopt reads a cluster —
a one-dash word read letter by letter, a valued letter (`-S`, and install's `-m`, `-o`, `-g`)
taking the rest of the word or else the next word and ending the cluster, only a `t` read as the
option naming the destination, and the unique prefixes of `--target-directory` accepted as
getopt_long accepts them; its `-t` or `--target-directory` value;
`rsync` and `scp` have no target option — zip's first operand
and tar's `-f` value are destinations; a valued letter the table leaves, install's BSD `-B`,
`-D`, `-f`, `-M` and `-T`, is read as a flag of the cluster) — so
`tar -czf x.tgz .`, `cp -r . /tmp/backup`, `zip -r x.zip .` and `rsync -a ./ host:dir` refuse when
a secret file stands inside the tree; a tree past the 2,000-entry budget, or with a
directory that cannot be listed, refuses with the command's own code and names which — it never
passes unread. A web-configuration variable the command assigns or exports with an expansion
(`HOME=$PWD`, `CURL_HOME="$(pwd)"`) fails closed the same way: where the rc stands is a question
for run time.

Web tools: every call is logged as `web.call` with its host, and a call is blocked when any string of
its input, at any depth, holds the value of a secret-named environment variable of eight characters
or more (raw, or percent-encoded byte for byte as `urllib.parse.quote(value, safe="")` spells it,
which `_percent_encode` in `py/vsdd/events.py` computes without importing `urllib`) or a
common token format — a match of one of `events.TOKEN_PATTERNS` that begins the text or follows a
character outside `[A-Za-z0-9_-]` and holds a digit. A web tool expands no variable: the `$NAME`
reading is the shell address's alone.

Shell web addresses: the same log and the same check apply to every web address in a `curl`, `wget` or
`http` command an agent row runs in Bash, because a `GET` address can carry data out as well as an
upload can; this is what bounds a spike runner, which has both web tools and a shell. In a shell
address `$NAME` or `${NAME}` of a secret variable counts as the value.

Uploads: for agents, `curl` and `wget` with an upload word are blocked. The word is found by
spelling alone: for curl a word of one leading `-` that holds `d`, `F` or `T` anywhere after the
dash (`-sSd`, `-d@f`, and a glued value holding one of the letters, `-XGET` or `-odownload.html`
too), or a `--X`/`--X=v` word whose `X` is a prefix, one character or longer, of `--data`,
`--data-ascii`, `--data-binary`, `--data-raw`, `--data-urlencode`, `--form`, `--form-string`,
`--json` or `--upload-file`, or begins with one of them; for wget the same against `--post-data`,
`--post-file`, `--body-data` and `--body-file` (its `-T` is a timeout). A blocked upload's fix
names the separate spelling. The exception: every target address is loopback (`localhost`,
`127.0.0.1`, `[::1]`) on a port that `vsdd env start` recorded for the current run — the live
products of the project, of any session, so a resumed run keeps the earlier session's. The
exception's grammar is `webcalls.loopback_call`: `curl` only, every word a flag (`-[sSfivkg]`, or
`--silent`, `--show-error`, `--fail`, `--include`, `--verbose`; `-L` is refused, for it follows a
307/308 redirect and resends the request body to any host), a valued option with its value (the next
word, or `--name=value` for one of the listed valued options), `-o`/`--output` only with
`/dev/null`, and every address and `--url` value loopback on a recorded port. That exception lets
the holdout
evaluator and the demo recorder exercise the `POST` and `PUT` endpoints of the product the tool
started; without it, scenarios for an API product would all score as not run. The case table has an
allowed loopback upload, a blocked upload to another host, and a blocked upload to a loopback port
the run did not start; a `wget` upload's fix names `curl`, whose grammar the exception reads.

## Limit

The rule reads the command's words, the tree its one listing gives it, and the credential spellings
its tables hold — no further. A recursive copy of a directory that holds a secret file is refused
through the listing: the entries it names are what the walk judges, and nothing past the listing's
classes or the 2,000-entry budget is read. `git credential fill` is
refused by its spelling alone, the helper configuration unread: `git -c credential.helper=
credential fill` with the emptied helper is refused with the rest, and the reading of the helper's
value is D11's planned limit.

## Messages

Covered by the shared block format and event log: see [[topic:rule-model]] and [[table:event-types]]
(`web.call` and the `rule.block` fields). The codes, and their `Instead:` lines:
`env_file_read_direct`, `env_file_read_shell`, `env_file_copy`, `env_file_archive`,
`secret_var_echo`, `env_dump`, `secret_var_grep`, `credential_print`, `web_secret`,
`upload_blocked` and `upload_port_unrecorded` — each fix is exact, and `py/vsdd/rules/secrets.py`
carries it; a reason names the path, the variable's name, the program or the host, never a value or
file text.

## Context

- Adopted decision D11 puts the old git rules on by default; `secrets` is part of the general-safety
  triple with [[rule:bash-destructive]] and [[rule:bash-git]].
- The design (its sources, above): `secrets` covers `.mcp.json`, home credential files, key
  files, `gh auth token`, `git credential fill`, bare `env` and `printenv`; web tool calls are logged,
  and a URL or query that contains a known secret value or token format is blocked; loopback uploads
  are allowed as above.
- `secret_globs` is this rule's own key under `[hooks.rules.secrets]`; like every key of `[hooks]` only a
  person can change it (see [[topic:rule-tuning]]). A configured glob beginning `~/` is matched below
  the home directory, one beginning `/` against the whole path, any other below the governing
  project's root. While `factory.toml` is invalid the configured globs are read from the file as it
  stands; a file that is not TOML has none in force, and every session start says it is invalid.

## Feature flags (decision D31; built with package F2)

In a project that uses feature flags, the variables that `flags.key_env` names are secret variables
whatever their names look like: the rule blocks a command whose text names one (`$NAME`, `${NAME}`),
with the code `flag_key_named`, before its own walk judges the segments — the one block in addition to
what it blocks for every secret-shaped variable ([[config:flags]], F-KEY). With the configuration
invalid the names are read by `tomllib` from `flags.key_env` and `flags.approved.key_env` as the file
stands; a file that is not TOML has none in force. The values of the planted names ride the web call's
mask list as any secret value does. A name built at run time, a here-document or a program that reads
the variable itself passes: start Claude Code without the key in its environment. The `${NAME:+set}`
and `${NAME+set}` forms print no value and pass.
