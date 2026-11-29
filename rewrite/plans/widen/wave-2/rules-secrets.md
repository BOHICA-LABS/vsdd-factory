# Unit plan: rules-secrets

Wave 2, Rules group. Package H2, the rule `secrets` only (the rest: `rules-bash`, wave 3). Brief
`rewrite/spec/packages/H2.md`. Spec (`SP` = `rewrite/spec`): `SP/rules/secrets.md` (`SPEC`),
`rules/auto-allow.md`, `topics/{rule-model,rule-testing,rule-tuning}.md`. Base: trunk `f8db295b`
with seam 1 (`49c010cb`); nothing uncommitted was planned against. Planned against promises, not
code: `wave-1/walls-read.md` 3.2, `session-rules.md` 3.5, 3.6, `auto-allow.md` 3.1, 3.3. Paths as
`ORDER.md`; `SEC` = `R/secrets.py`, `WC` = `H/webcalls.py`, `AA` = `R/auto_allow.py`; `impl`, `demo`
= the agent types of the implementer and the demo-recorder.

## 1. Scope

**1.1 Built.** The rule `secrets`: its row, `SEC`, and `WC`, the one reader of web addresses. On
`PreToolUse` it judges `Read`, `Grep`, `Bash`, `WebFetch`, `WebSearch`, the research tools and the
browser navigation tools, and logs `web.call`. Handed on by wave 1 (`wave-1/ORDER.md` 9): three
rows of `AA` that rest on this rule.

**1.2 Already there** (seam 1). No rule module. `config.py` loads `hooks.rules.secrets.secret_globs`;
`events.py` has `SECRET_NAME_RE`, `TOKEN_PATTERNS`; `jobs.product_ports`. The old hook, read only:
`plugins/vsdd-factory/{hooks/protect-secrets.sh,tests/protect-secrets.bats}`.

**1.3 Left out.**

| Item | Owner | Meanwhile |
|---|---|---|
| Variables named by `flags.key_env` | `flags-story` (3) fills `SEC.named_secret_variables` | `flags-core` loads the key; the rule does not read it (SPEC edit 5). T8 holds the hook empty |
| A git credential call behind a global option; `Segment.inner` in place of the one-level `-c` reading | `rules-bash` (3), a hunk in `SEC` on `rules-order`'s readers | Pass (D11, S1); the open list |
| HTTPie uploads; the main session's uploads | Nobody: SPEC names `curl`, `wget`, agents | The limit of 5.4 |

**1.4 Ordinary use.** Closed. Last cell: the test.

| # | Must work (led to by) | |
|---|---|---|
| W1 | `Read`, `Grep` of `.env.example`, `README.md`, `src/keys.py` | T1, T2 |
| W2 | `cat .env.example`; `ls .env*`; `test -f .env`; `source .env`; `cp .env.example .env`; `grep -n .env .gitignore`; `echo ".env" >> .gitignore` | T5 to T7 |
| W3 | `echo $PATH`; `printenv HOME`; `set -e`; `export FOO=1`; `env FOO=1 pytest -q`; `[ -n "$API_KEY" ] && echo set` | T8, T9 |
| W4 | `gh auth status`; `gh pr view 1`; `git commit -m x` | T10 |
| W5 | an agent's `WebFetch`, `WebSearch`, research query, `browser_navigate` to `http://127.0.0.1:28100/`; each logged | T12 |
| W6 | an agent: `curl -sS https://example.com/docs`; the main session: `curl -d x https://example.com/` | T14 |
| W7 | `demo`, after `vsdd env start` (`methods/demo.md`): `curl -sS -X POST -d '{"a":1}' http://127.0.0.1:<port>/api` | T15 |
| W8 | the corpus, as its own caller, as main and as `impl` | T22 |
| W9 | `vsdd hooks selftest`, `vsdd explain --last`, `vsdd rules`; `strength` `advise`, `off` | T20 |
| W10 | scope `extended`: `impl` `cd W && cat src/lib.rs`; W7; the researcher's `WebFetch`: approved | T25 to T27 |

| # | Must be blocked | |
|---|---|---|
| X1 | `Read`, `Grep` of every row of `SECRET_FILES` and of a `secret_globs` file | T1, T4 |
| X2 | `cat`, `grep` of `.env`; `cat < .env`; `sh -c 'cat .env'`; `cd sub && cat ../.env`; `cat ~/.aws/credentials`; `cat "$HOME/.ssh/id_rsa"` | T5 |
| X3 | `cp`, `mv`, `rsync`, `scp` of `.env`; `tar`, `zip` holding it; `curl -T .env <address>` | T7 |
| X4 | `echo $GITHUB_TOKEN`, `echo "${API_KEY}"`, `printf '%s' "$DB_PASSWORD"`; `printenv GITHUB_TOKEN` | T8 |
| X5 | `env`, `printenv`, `set`, `export -p`, `declare -x`, alone or piped to `grep` | T9 |
| X6 | `gh auth token`; `gh auth status --show-token`, `-t`; `git credential fill`; `git credential-osxkeychain get` | T10 |
| X7 | a web tool call whose input holds a secret variable's value or a token format | T12, T13 |
| X8 | an agent: `curl "https://example.com/?k=$API_KEY"`; `curl -d x https://example.com/`; an upload to a loopback port no product holds | T14, T15 |

**The corpus.** No entry is this rule's block: no `[[corpus_block]]`.

## 2. Files

**New.** `SEC` (3.1, 3.2). `WC` (3.4). `TH/test_rules_secrets_{files,shell,web,webcalls,runner,
auto_allow}.py`. `TH/cases/secrets.toml`: the behaviour cases of `protect-secrets.bats` as `[[case]]`
tables, two flipped (D1), and one for each new code that needs no product; launcher cases: `Read` of
`{root}/.env` (block), of `{root}/.env.example` (allow, `rule = "secrets"`).
`TH/payloads/PreToolUse/rules-secrets-*.json`. `X/test_hook_core__rules_secrets.py`.

**Extended.**
- `H/registry.py`, one whole row before `# <<< rules`: `RuleEntry(id="secrets", on=(("PreToolUse",
  ("Bash", "Read", "Grep", "WebFetch", "WebSearch", <the playwright atom>, <the research atom>)),),
  kind="gate", fail="closed", summary=...)`, the atoms as `TOOL_ATOMS` spells them. Not locked, not
  spike-exempt.
- **Asked for, hunks in other owners' files** (section 8). `AA`: the rows of 3.5; its registry
  row, changed in place (a named hunk, no added row), gains `WebFetch`, `WebSearch` and the two MCP
  atoms; in `TH/cases/auto-allow.toml` the rows `loopback` and those of the web tools flip from
  `none` to `allow`, with `judging` and a `pair`; `test_auto_allow_inputs.py::test_ties` gains the
  four atoms. `TH/cases/ordinary-commands.toml`, entries named `rules-secrets-*` (root, main):
  `test -f .env && echo present`; `grep -n .env .gitignore`; `printenv HOME`; `set -euo pipefail`;
  `gh auth status`; `[ -n "$API_KEY" ] && echo set`.

**Generated.** `P/hooks/hooks.json`, by `tools/build.py`.

**Spec files.** SPEC, edited with the code:
1. "Runs on" gains "and the browser navigation tools" (D2).
2. The first paragraph of "What it checks" becomes "How a command is read": 5.4 S1 and its limit;
   the `git commit -F` sentence is struck (`AU-P2-18`).
3. The file bullet: "the list is `SECRET_FILES` in `vsdd/rules/secrets.py`", its rows, "names are
   compared without case". The other bullets gain X5's and X6's new forms.
4. Web tools: D4, D5. Uploads: D6, D7, 3.4's grammar. Messages: 3.1's codes. Context: D3; "While
   `factory.toml` is invalid the configured globs are read from the file as it stands; a file
   that is not TOML has none in force, and every session start says it is invalid."
5. The feature-flags section gains "Until then `flags.key_env` is loaded and not read by the rule."

`SP/rules/auto-allow.md` (H6's), asked for as a hunk: in "extended", bullets 2 and 4 lose "not built".

**Not touched.** The hook core; `H/{shell,reads,policy}.py`; `V/{events,config}.py`; `G/`; the other
files of `TH/`. Another owner's test that fails only because this row now runs on its call is
reported, not edited. **Test support.** `runner_helpers`; `rule_projects.story_project` (T22, T25).
No record is written by hand: T15 starts a real product with `gates.env.start`.

## 3. Interfaces provided

**3.1 `vsdd.rules.secrets.check(ctx, cfg) -> Block | None`.** One builder, `_block(code, reason,
fix)`. `Bash`: each segment and, for a program of `shell.HEREDOC_SHELL_READERS`, the segments of
its `-c` string when that parses not opaque (one level): credentials, listing, variable, files,
address, upload. The first block returns.

| Path | Result | Runner |
|---|---|---|
| Nothing named, or nothing secret | `None`, after any `web.call` | 0, silent |
| A row of the code table | `Block` | 10; at `advise`, 0 with advice |
| `ctx.row` cannot load; `reads` missing or raising | the exception leaves | 10: `policy_invalid`; `rule_error` |

| Code | When | Fix, exact |
|---|---|---|
| `env_file_read_direct` | `Read`, `Grep` of a secret file | `Read a template (.env.example) instead, or ask the person for the value.` |
| `env_file_read_shell` | a READ program or an input redirect names one | `Check that it exists with ls; ask the person for a value.` |
| `env_file_copy` | a COPY source | `Copy a template instead: cp .env.example .env` |
| `env_file_archive` | an ARCHIVE program | `Leave the file out: --exclude=<name> (tar), -x <name> (zip).` |
| `secret_var_echo` | `echo`, `printf` with `$N` or `${N`; `printenv N`; N secret | `Do not print it. To test that it is set: [ -n "$<N>" ] && echo set` |
| `env_dump`; `secret_var_grep` when piped to `grep`, `egrep`, `fgrep`, `rg` | a LIST form | `Print one variable that is no secret: printenv <NAME>` |
| `credential_print` | X6 | `gh and git read the credential themselves. Check the login: gh auth status` |
| `web_secret` | X7, X8 | `Take the secret out of the address and the query.` |
| `upload_blocked` | an agent's upload outside 3.4's grammar, or to another host | `An agent uploads only to the product this run started: curl, option and value as separate words, to http://127.0.0.1:<port>/...` |
| `upload_port_unrecorded` | `loopback_call` holds for every port, not for `ports` | a row holding `env`: `Start the product first: vsdd env start --subject <story> --json` Else: `No product of this run listens there: return blocked.` |

A reason names the path, the variable's name, the program or the host; never a value or file text.

**3.2 Names of `SEC`** (its `__all__`). `SECRET_FILES: tuple[tuple[str, str], ...]`, `(anchor, glob)`:

```
name  .env  .envrc  .env.*  .mcp.json  *.pem  *.key
abs   /proc/*/environ
home  .aws/**  .ssh/**  .netrc  .docker/config.json  .config/gh/**  .npmrc  .claude/.credentials.json
      .claude.json  .git-credentials  .config/git/credentials  .cargo/credentials.toml  .cargo/credentials
      .pypirc  .gem/credentials  .kube/config  .config/gcloud/**  .azure/**
      .terraform.d/credentials.tfrc.json  .gnupg/**
```

- The `.claude` rows are SPEC's "Claude Code's credential files". `TEMPLATE_SUFFIXES = (".example",
  ".sample", ".template")`: a `.env.*` name ending in one is no secret.
- `is_secret_file(path: str, *, home: str, root: str = "", globs: Sequence[str] = ()) -> str | None`:
  the glob that matched; never raises. Judged: `abspath(path)` and its `realpath`; an existing
  directory as `<dir>/_`. `name` rows match the basename, `home` rows the path below `home` (`home`
  empty: at any depth), `abs` rows the whole path, by `globs.glob_regex`, casefolded. `globs`: D3.
- `secret_shaped(name) -> bool`: `events.SECRET_NAME_RE.fullmatch(name + "=x") is not None`.
- `named_secret_variables(ctx) -> frozenset[str]`: `frozenset()`; `flags-story` fills it. A name is
  secret when `secret_shaped(n) or n in named_secret_variables(ctx)`: one function.
- `token_format(text) -> bool` (D5). `EVENT_WEB_CALL = "web.call"`.
- `SELFTEST_CASES`: one, `env_file_read_direct`: the main session's `Read` of `{root}/.env`.

**3.3 `web.call`.** `ctx.log(EVENT_WEB_CALL, host=<h>)`, before the verdict: once for a web tool call
(the host, by `urlsplit`, of the input's first address; `""` when none); once for each address of a
`curl`, `wget` or `http` segment of an agent row. A host holding a secret value: `<redacted>`.

**3.4 `vsdd.hooks.webcalls`.** No function raises.

- `addresses(args: Sequence[str]) -> tuple[str, ...]`: each word, and the value of a `--name=value`
  word, that begins `http://` or `https://` in any case.
- `loopback_port(address) -> int | None`: the port, when this matches the whole text:
  `(?i)https?://(localhost|127\.0\.0\.1|\[::1\]):(\d{1,5})(/[^\s\\@]*)?`.
- `upload_flag(program: str, args) -> str | None`: the first upload word. `curl`: one matching
  `-[sSfivkgLN]*[dFT].*` or beginning `--data`, `--form`, `--upload-file`, `--json`. `wget`: one
  beginning `--post-data`, `--post-file`, `--body-data`, `--body-file` (its `-T` is a timeout).
- `loopback_call(program: str, args, ports: Collection[int]) -> bool`: `program` is `curl` and
  every word is a flag, a valued option with its value (the next word, or `--name=value`) or an
  address; there is an address; each address and `--url` value has `loopback_port(a) in ports`.

```
flags   -[sSfivkg]+ --silent --show-error --fail --include --verbose
valued  -X --request -H --header -d --data --data-raw --data-binary --json -F --form -T
        --upload-file -w --write-out -m --max-time --url; -o --output only with /dev/null
```

**3.5 The rows added to `AA`** (scope `extended`; its plan's 3.1 and 3.3; `ports` =
`jobs.product_ports(ctx.project.root)`):

| Row | Tools | Permits when |
|---|---|---|
| `web` | `WebFetch`, `WebSearch`, the research atom | a plugin agent's row; needs `secrets` |
| `loopback`, a Bash form | Bash | `WC.loopback_call(call.program, call.args, ports)`; the row's `vsdd` holds `env`; needs `secrets` |
| `loopback-browser` | the playwright atom | the name ends `browser_navigate`; the input's strings hold an address, each with `loopback_port in ports`; the row holds `env`; needs `read-walls`, `secrets` |

**Changed promises.** `ctx.judges("secrets")` is now true for a `Bash` call: `AA`'s `read` form
permits (T25; the limit of `wave-1/ORDER.md` 7 ends). A session start no longer calls
`[hooks.rules.secrets]` an unknown rule; the standard library's `secrets`, which `hooks/main.py`
imports, is not shadowed (T23).

## 4. Interfaces needed

**At the base** (each opened in seam 1): `model.{Block, Ctx, RuleEntry}`; `Ctx.{tool, tool_input,
env, cwd, command, target_literal, row, project, log}`; `cfg.options`; `shell.{parse, Segment,
HEREDOC_SHELL_READERS, shell_command_string}`; `globs.glob_regex`; `events.{SECRET_NAME_RE,
TOKEN_PATTERNS}`; `gates.jobs.product_ports(root, *, session_id=None) -> set[int]`; in tests
`gates.env.start`, `jobs.stop_products`.

**Seams.** In the base when the unit is cut, tested through real code. After `walls-read`
(`ORDER.md`): `reads.read_targets(seg: shell.Segment, home: str = "") -> tuple[str, ...]`, its 3.2
and 5.4 S1 (T5). After `auto-allow`, **an added After, asked for**: 3.5 (T25 to T27).
`session-rules` 3.5, 3.6: `Ctx.judges`, `SELFTEST_CASES` (T20). Stated to `jobs-rest`, which owns
`G/jobs.py`: `product_ports` keeps name and signature. Built at the same time, a promise with no
call: `hook-core` 3.6 masks the values of the environment's secret-named variables in every
event of a call. `X/test_hook_core__rules_secrets.py`: after each block of T12 to T15 no event
line holds the planted value.

**One home.** Read, never retyped: what a command reads (`reads`); segments (`shell`); secret names
and token formats (`events`; `SEC`'s typed views are tied by T8, T13); live ports (`jobs`); the `env`
group (`ctx.row`); the atoms (`registry`). New shared names: all of 3.2 and 3.4.

**Facts about tools** (1 to 3: `python3 -B` on seam 1's `py/`; 4, 5: a `mktemp -d` directory).
1. `shell.parse` of `env`, `/usr/bin/env`, `env -u FOO`: one segment, `program` `""`, `text` as
   typed. `cd "$DIR" && cat .env`: the second segment's `where` is `""`.
2. `SECRET_NAME_RE.fullmatch(n + "=x")`: true for `GITHUB_TOKEN`, `API_KEY`; false for `PATH`,
   `SSH_AUTH_SOCK`.
3. `TOKEN_PATTERNS`, searched as they are, match `risk-assessment-methodology` and `HTTP Bearer
   authorization_header format`.
4. `sh -c export` (sh, dash, bash), bash's `declare -x` and `declare -p`, `sh -c set` and a bare
   `env FOO=1` each printed a variable set by `env -i`.
5. curl 8.5.0: `curl -w '%{url_effective}' localhost:1/x` printed `http://localhost:1/x`; of two
   operands both were addresses. `wget --help`: `-T, --timeout=SECONDS`.
6. A settings `env` variable is in the hook's environment (item 78). A hook's `allow` is shown for
   `Edit`, `Write`, `Read`, Bash, `Workflow` (items 30, 79), not for a web or MCP tool. No probe
   recorded a web tool's input: no key of it is assumed.

## 5. Design decisions

- **D1.** The old hook's six codes are kept, the four file codes for every kind of secret file: its
  cases are harvested as written. Two old allow cases flip by SPEC: `env`, `env | grep PATH`.
- **D2.** The browser navigation tools are "web tools the matcher names" (`tables/events.toml`: they
  "carry data out"): judged and logged like `WebFetch`.
- **D3.** A `secret_globs` entry beginning `~/` is matched below `home`, one beginning `/` against
  the whole path, any other below the governing project's root.
- **D4.** A variable's value counts when its name is secret (3.2) and it has 8 characters or more,
  raw and as `urllib.parse.quote(value, safe="")`. In a shell address `$N` or `${N`, N secret,
  counts as the value. `${N:+...}` and `${N+...}` print no value and count nowhere.
- **D5.** A token format: a match of one of `events.TOKEN_PATTERNS` that begins the text or follows a
  character outside `[A-Za-z0-9_-]`, and holds a digit (fact 3).
- **D6.** Upload flags are per program (fact 5). The exception is read for `curl` only, where SPEC
  names wget too: one grammar; a blocked `wget` upload's fix names `curl`.
- **D7.** "The current run": the project's live products, of any session (a resumed run has the
  earlier session's).
- **D8.** For `grep`, `egrep`, `fgrep`, `rg`, `awk`, `sed`, `jq`, `yq` the first word not beginning
  `-` is the pattern and is not read, unless `-e`, `-f`, `--regexp` or `--file` stands before it.
- **D9.** For `cp`, `mv`, `rsync`, `scp`, `install`, `ln` the last word is the destination and is
  not read; for `curl` and `wget` every word is, a leading `@` or `<name>=@` cut first. In an ARCHIVE
  segment a word beginning `--exclude`, and the word after a bare `--exclude` or `-x`, are not read.
- **D10.** A segment whose `where` is unknown is read as if at `/`: only `name` rows can match. A
  word beginning `$HOME/` or `${HOME}/` is read with `home`. "An agent row": `ctx.row.name != "main"`.
- **D11.** `git` is read by its first argument only: `credential` then `fill`, or `credential-*`;
  also a program named `git-credential-*`. This and 3.1's one level stand until `rules-bash`.
- **D12.** `AA`'s `web` row permits plugin agents only (items 8, 10): the main session has no
  such tool.
- **D13.** With `ctx.project.config_error` set, `secret_globs` is read by `tomllib` from
  `state_dir / project.CONFIG_NAME` (`hooks.rules.secrets.secret_globs`, a list of strings).

Programs, by basename. READ: `cat less more head tail bat xxd od hexdump strings base64 nl cut sort
tac diff` and D8's eight. COPY: D9's eight. ARCHIVE: `tar zip 7z gzip bzip2 xz zstd`.
LIST: a segment with no program whose first word's basename is `env`; `printenv`, `set` or `export`
with no argument; `export -p`; `declare` or `typeset` with exactly `-x`, `-p`, `-xp` or `-px`.

**5.1 When it cannot measure, and unexpected input.**

| # | Input | Result | Test |
|---|---|---|---|
| 1 | `tool_input` no object; `command`, `file_path`, `path` absent or no string | names nothing: `None` | T21 |
| 2 | `reads` cannot be imported or raises; a policy table does not load | `rule_error`; `policy_invalid`: exit 10 | T21 |
| 3 | `product_ports` raises (the one `except Exception`: no ports, nothing logged) | the upload blocks | T21 |
| 4 | `factory.toml` invalid; not TOML, or the rule's own table faulty | D13: the globs as the file has them; the built-in list alone; the core announces `config.invalid` | T21 |
| 5 | `HOME` empty and `expanduser` gives nothing | `home` rows match at any depth | T3 |
| 6 | a path with a space, a non-ASCII letter or `[`; a link to a secret file; `.ENV` | judged like any other; blocked by its resolved form; blocked | T3 |
| 7 | an address `urlsplit` cannot read | host `""`; the text is still searched | T12 |
| 8 | a parse fault (one opaque segment, no program); a subshell; a substitution; an interpreter | not read: passes (S1) | T11 |

**5.2 Kill points and shared state.** None: the rule writes only events, one append each.

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.**

*S1, the `Bash` command.* An early block with no measured backstop: the template's default (D39,
answer 9). The grammar, for each segment with a program and for the one level of 3.1:
- files: the paths `reads.read_targets` gives for the words of a READ, COPY or ARCHIVE segment (on a
  copy of the segment with D8 to D10 applied) and, for any program, for its input redirects;
- variables: a word of `echo` or `printf` holding `$N` or `${N`; an operand of `printenv`;
- the LIST forms; `gh auth token`; `gh auth status` with `--show-token` or a cluster holding `t`; D11;
- for an agent row: `WC.addresses` of a `curl`, `wget` or `http` segment; `WC.upload_flag`.

All else passes without a word (T11). The limit, for SPEC: "In `Bash` the rule blocks what it can
read: a listed program or an input redirect naming a secret file, a secret variable printed, a
listing of the environment, a credential printed by `gh` or `git` and, for an agent, a secret in a
web address and an upload. A subshell, a substitution, a variable holding the path, a script, an
interpreter or a program outside the lists passes. Keep secrets out of the project tree and of the environment
Claude Code starts in; `secret_globs` adds files." A stricter answer changes the grammar only: a
pass list in place of the READ list; opaque segments; the main session's uploads.

*S2 to S4, closed.* `file_path`, `path`: the one path, both forms (`Grep`'s `glob` is not read: the
open list). A web tool's input: every string at any depth. `secret_globs`: `glob_regex`.

*S5, the upload exception and `AA`'s three rows: grants.* 3.4's closed grammar; all else is refused
the exception and the permit. A second checker, written from SPEC's sentence with `urlsplit`, and a
differential test over generated calls (T18).

**Amended on 2026-11-29** (by the orchestrating session, from findings of the build and of the fourth
round; the sentences above stand where this note does not name them).

- *`urlsplit` and `urllib.parse.quote` (3.3, D4, row 7 of the table; `WB-rules-secrets-1`).* Shipped
  Python imports nothing of `urllib`: the offline lint of `tools/check.py`
  (`shipped_python_is_offline_stdlib`) refuses it in every module under the plugin's `py/`. The rule
  therefore carries two spellings of its own. The host of an address is read by `_AUTHORITY_RE` of
  `SEC` (the text between `http://` or `https://` and the first `/`, `?`, `#` or blank). The
  percent-encoded value of D4 is `events._percent_encode`, byte for byte
  `urllib.parse.quote(value, safe="")`, and a test holds the two equal. The tests, S5's second checker
  among them, may import `urllib`; they are not shipped. The encoder is private to `events` and `SEC`
  calls it across the module line: a public name for it is H1's, through `close-out`
  (`WR-rules-secrets-F2-1`).
- *Files (section 2; `widen-rules-secrets-r4-C1-6`).* New, and the unit's own:
  `TH/fixtures/rules-secrets/`, the recorded help texts of the two programs
  (`curl-8.5.0-help-all.txt`, `curl-8.5.0-requires-parameter.txt`, `wget-1.25.0-help.txt`), from which
  the fourth round's tests take every option they try. Their line in `paths.txt` is
  `rules-secrets  own  next/tests/hooks/fixtures/rules-secrets/*`.

## 6. Findings

**`P3OPS-16`** (assigned). 1, the ten credential paths: `SECRET_FILES` (T1). 2, kept as data with a
case per entry: T1. 3, `gh auth status -t` and `--show-token`: T10. 4, the `git credential-*`
helpers: T10. Outcome: `fixed`.

**`AU-P2-18`** (assigned). 1, the "owned by the state design" claim: struck at the base. 2, the
`git commit -F` sentence: SPEC edit 2. 3, the missing key: built (`tables/config-keys.toml`;
`config.py`, `_HOOK_RULE_OWN_KEYS`); T4. Outcome: `fixed`.

**Handed on by wave 1**, no ledger id: `auto-allow`'s web and research atoms and its loopback form:
3.5, T25 to T27. **Assigned elsewhere:** `P3OPS-25` (`rules-bash`).

**Written by this unit**, in `extra-widen-rules-secrets.json`:
- H1 (the spec pass): `SP/tables/rules.toml`, `[rules.secrets].tools` gains `"WebFetch",
  "WebSearch", "the research tools", "the browser navigation tools"`.
- H1 (taken by `hook-core`, its 3.6): a `rule.block` logs a Bash command's first 200 characters,
  and `events.redact` leaves a secret variable's value there.
- H2 (`rules-bash`, a named hunk in `SEC`): `Segment.inner` in place of the one-level `-c`
  reading; D11 through `gitcmd.read`.
- H2, the open list: `(cat .env)`; `echo "$(cat .env)"`; `git -C d credential fill`; `curl example.com/?k=...`; `http POST` and `wget`
  uploads to the product; `python3 -c`; `cat $(echo .env)`; `prod.env`; a `Grep` by `glob`, or from
  above an unignored `.env`; a browser upload of a secret file.
- H6, only if its spec hunk is refused: section 2's text for `rules/auto-allow.md`.

## 7. Tests

Files `TH/test_rules_secrets_<x>.py`: `files` T1 to T4, `shell` T5 to T11, `web` T12 to T16,
`webcalls` T17, T18, `runner` T19 to T24, `auto_allow` T25 to T27; T<n> is the function
`test_t<n>_<its subject>`. Each test goes through
`hook_main.run` with `entries=` this row (the full registry: T20, T25 to T27, one leg of T22, the
case table) and asserts `secrets/<code>`. `HOME` is under `tmp_path`; the planted secret is
`VSDD_TEST_API_KEY`; token-shaped texts are built at run time. A
refusal's input is first shown accepted. One project has `spécs dir/.env`.

| Test | Proves | Break |
|---|---|---|
| T1 | each row of `SECRET_FILES` has a sample in the test: `Read` and `cat` block, a near miss passes | delete the row `.kube/config` |
| T2 | from SPEC: `.env`, `.env.local`, `.env.example.local` block; `.env.example`, `.env.local.sample`, `.environment` pass | test the suffix with `in` |
| T3 | 5.1 rows 5, 6; `Grep` at `~/.ssh` | judge the literal form only |
| T4 | D3's three anchors; the key absent; D13, the file TOML and not | ignore `cfg.options`; skip the raw read |
| T5 | X2, W2, D10, `sudo cat` | drop the redirect; drop D10 |
| T6 | D8: `grep .env .gitignore`, `grep .env` pass; `grep KEY .env`, `grep -e KEY .env` block | skip the first operand always |
| T7 | X3, D9: `cp .env.example .env`, `tar --exclude=.env` pass; `cp a .env b/` blocks | read the last word |
| T8 | X4, W3, D4's forms; `named_secret_variables` is empty and consulted; fact 2 | match `$N` only |
| T9 | X5 beside W3: `set` and `set -e`; `export -p` and `export FOO=1`; `printenv` and `printenv HOME`; the two codes | drop `export`; one code |
| T10 | X6, W4 | drop `-t` |
| T11 | 5.1 row 8: each form passes, no event | block an opaque segment |
| T12 | W5, X7 for each tool, both spellings; a value nested in a list; the event's host | scan `url` only |
| T13 | D4: 7 characters pass, 8 and 9 block, encoded blocks; D5 on fact 3's texts and three built tokens | `>` for `>=`; drop the boundary |
| T14 | W6; X8's first call; `http`; one event an address | judge main |
| T15 | W7, X8 with a real product (stopped at teardown, bound 10 s): a recorded port passes; another host, an unrecorded port, no scheme, `-x`, one of two unrecorded, `wget --post-data` block; `wget -T 10 <address>` is no upload | accept any loopback port; give wget `-T` |
| T16 | each fix of 3.1, run as the refused caller, passes; `env start`, then the same upload | name `cat` in a fix |
| T17 | 3.4: each function on each kind of input, corrupt text included; `-sSd`, `-d@f` are upload words, `-XPOST`, `-oTmp` are not | a port for `...@evil.com`; any `T` |
| T18 | S5: 2,000 generated calls, seed 0, agree with the second checker | accept `-x` |
| T19 | 3.1: each code: exit 10, the tag, the exact fix; `None`: exit 0, nothing printed | return a list |
| T20 | W9 | `locked=True`; another code |
| T21 | 5.1 rows 1 to 4 | catch the fault of `reads` and pass |
| T22 | W8: no `secrets` block | block every word that exists |
| T23 | the row's fields; its atoms in `hooks.json`; no unknown-rule notice; a spike runner's `cat .env` blocks; `main` imports the standard `secrets` | `spike_exempt=True` |
| T24 | for each block of T12 to T15: stderr and the rule's `reason`, `fix` and `host` lack the value (`command`: the cross test) | put the address in the reason |
| T25 | W10: `allow`; `cat .env` exits 10; at `advise`, no permit | drop the row |
| T26 | the researcher at `extended`: `allow`; at `core`, for main, with a secret: none | permit main |
| T27 | `demo`: `allow` on a recorded port, none on another; `impl`: none; the browser row | skip the `env` test |

## 8. Order of work, and what the builder returns

**Before the builder starts.** `walls-read` and `auto-allow` are on the stack it is cut from. For
the orchestrating session:
1. *Paths.* Granted (`ORDER.md` 2 and 8; `paths.txt`): `auto-allow` is an After, `hook-core`
   stands below this unit, section 2's hunks are sanctioned.
2. *The user.* (a) The default of `ORDER.md` 9.6 stands. (b) No key exempts a fixture `*.pem` or
   `*.key`, or a `.mcp.json`: only `strength` relaxes; an exemption key is a new capability. (c) D2, D6.
3. *Probe P-RS-1* (fact 6): in the default mode, does a hook's `allow` admit a plugin agent's
   `WebFetch`, `WebSearch` and MCP call with no prompt? No: the rows `web` and `loopback-browser`
   are dropped, and `setup` (K1) writes static rules.

**Steps.** 1. `WC`, T17, T18. 2. `SEC`: files, T1 to T4. 3. Shell, T5 to T11. 4. Web, T12 to T16.
5. The row; `tools/build.py`; the case table; T19 to T24. 6. The `AA` hunk, T25 to T27. 7. SPEC.
While working: the unit's test files, `tests/hooks/test_rule_tables.py`,
`test_ordinary_commands.py`, `test_auto_allow_*.py`; before reporting, every command of
`ORCHESTRATION.md` 3.

**Return**: the template's seven items; in (7), first any test of another owner this row breaks.

**Amended a second time on 2026-11-29** (the orchestrating session, with the unit's fifth and sixth rounds). The
refusal of a file word in a `curl` or `wget` command reads no option table and no option grammar, which
supersedes D9's list of candidates and 3.4's pattern for `upload_flag`. Every word after the program word is
searched, but for an `http://` or `https://` address and, for `wget` only, the word directly after a writer
word (`--output-document`, `--output-file`, `--append-output`, `--ca-certificate`, or a one-dash word ending in
`O`, `o` or `a`) when it begins with no `-` and holds no `:`, `{` or `[`. For `curl` no word is exempt but an
address: a config that curl finds (`-K`, a `.curlrc` through `HOME`, `CURL_HOME` or `XDG_CONFIG_HOME`) can set
`proto-default = file`, after which a word that falls out of an option's value is read from the disk, and no
reading of the shell for the ways those variables are set proved sound (measured on curl 8.5.0). Candidates are
cut from a word's characters and judged as literal names. An agent's upload is found by spelling. The accepted
cost, stated in `rules/secrets.md` with its way out: a `curl` download to a name of a secret class (`-o
ca.pem`, `-o server.key`, `-o .env`) and `--cacert` with such a name are refused. What the rule cannot see, a
config that names the file by itself, is the open list for `rules-bash`.

