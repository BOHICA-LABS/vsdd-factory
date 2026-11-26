# Unit plan: `preview` (wave 1, K3a)

Brief `rewrite/spec/packages/K3a.md`; spec `rewrite/spec/skills/preview.md`, with `topics/skill-file.md`,
`packaging/repo-layout.md`, `rules/write-scopes.md`. Base, and planned against: commit `6d2ae47e`. The
slice built nothing of K3a.

`P` = `next/plugins/vsdd-factory`; `K` = `P/skills/preview`; `A` = `K/app`; `TL`, `U`, `X` =
`next/tests/{lint,unit,cross}`; `OLD` = `plugins/vsdd-factory/skills/visual-companion` (read only); `SD` =
a session directory; `DD` = the `--data` directory.

## 1. Scope

**1.1 Built.** The skill `preview` (`K/SKILL.md`, `K/guide.md`) and its server, a Node application in `A/` with
no build step: a command (`start`, `stop`, `status`) and a loopback HTTP and WebSocket server that shows the
newest screen of `SD/content`, tells open pages of a change, records clicks, and shows `.excalidraw` files in
a canvas whose three pinned packages `start` installs into the plugin's data directory. It is the old
`visual-companion`, "kept" (`agents-skills.md` 3.2).

**1.2 Already there.** The roster rows `preview = "person"` and `skill_file_lines = 150`;
`test_frontmatter.py::test_plugin_frontmatter_agrees`, which parses every `P/skills/**/*.md` starting `---`.

**1.3 Left out, and to whom.** Approval without a prompt: `rules/auto-allow.md` lists no such call (H6). The
general L-SKILL, L-XREF, L-DEAD, L-SIZE: `lint` (B6), F5. Sessions with the Bash sandbox on: Q2; meanwhile
each case fails loudly (5.1 rows 4, 6; a blocked Write carries its rule's message). Not ported: D6.

**1.4 Ordinary use.** `<cmd>` = `node "${CLAUDE_PLUGIN_ROOT}/skills/preview/app/preview.mjs"`; (S) SKILL.md,
(G) guide.md; T: the test.

| # | Must work (W), must be refused (B) | T |
|---|---|---|
| W1 | `<cmd> start --project <root> --data "${CLAUDE_PLUGIN_DATA}"`: the address answers (S) | 7 |
| W2 | Again: answered from the record, one server (S) | 9 |
| W3 | A fragment in `screen_dir` shows framed at `/`, a full document as written; an open page is told within 3 s (G) | 20, 26 |
| W4 | A click on a `data-choice` element is one line of `events_file` (G) | 24 |
| W5 | A drawing, packages installed: canvas page, scripts, JSON; an edit is saved (G) | 19, 25, 27 |
| W6 | A drawing, not installed: the remedy page; after an installing `start` the same server shows it | 16 |
| W7 | `<cmd> stop --project <root>`: stopped; again `not_running`. `<cmd> status --project <root>` (S) | 7, 9, 11 |
| W8 | A project path, and a `TMPDIR`, with a space and a non-ASCII letter | 13 |
| W9 | The server outlives the Bash call (S) | 9 |
| W10 | One install; a later `start` runs no `npm` | 15 |
| W11 | `screen_dir` is in the hook runner's class `tmp` | 14 |
| B1 | 403: a foreign `Host`; an upgrade with a foreign or no `Origin`; `identity` or `stop` without the token | 23 |
| B2 | 404, nothing read: a path leaving `content/`, a symlink, a name outside the grammar | 21, 22 |
| B3 | Nothing written: a drawing save for a file that is absent, not a drawing or a symlink | 25 |
| B4 | `refused`, nothing written: a base that is not this user's private directory | 12 |
| B5 | 404: `/vendor/` outside the three package directories | 27 |

The corpus: this unit reads no shell text; its three commands join it (N2).

## 2. Files

**New.** `K` holds exactly these (test 3):
- `K/SKILL.md` (3.1). `K/guide.md`: how to write a screen, from `OLD/visual-guide.md` less its platform,
launch and clean-up parts; no frontmatter; at most 150 lines; side by side: two `<iframe src="/screen/…">`.
- `A/package.json`: `name` `vsdd-factory-preview`, `version` `1.0.0`, `private`, `"type": "module"`,
`engines.node` `>=20`; dependencies exactly `@excalidraw/excalidraw` `0.17.6`, `react` and `react-dom`
`18.3.1`; no scripts.
- `A/preview.mjs` (3.2), `A/server.mjs` (3.3), `A/lib/rules.mjs` (section 4), `A/lib/paths.mjs` (`tempRoot`,
paths, record, probe), `A/lib/install.mjs` (`ensureDeps`), `A/lib/ws.mjs` (frames, from
`OLD/scripts/server.cjs`).
- `A/web/`: `frame.html`, `helper.js` (from `OLD/scripts/`; the page global is `window.preview`),
`viewer.html`, `viewer.js` (plain script), `notice.html` (waiting, not installed).
- `TL/test_preview_skill.py` (tests 1 to 6: no Node, which CI's `static` job lacks);
`U/test_preview_{support,cli,server}.py` (`support`: helpers, no test); `X/test_walls_write__preview.py`,
`X/test_export__preview.py`.

**Extended.** None.

**Generated.** `A/package-lock.json`, by npm, never by hand: in a `mktemp -d` with a copy of `A/package.json`,
`npm install --package-lock-only --omit=dev --ignore-scripts --no-audit --no-fund`. Run 2026-11-25 (npm
11.19.0): `lockfileVersion` 3, six packages (the three, `scheduler`, `loose-envify`, `js-tokens`), each with
a sha512 integrity.

**Spec file.** `rewrite/spec/skills/preview.md`, added under "What it does":
- "The command is `node <plugin>/skills/preview/app/preview.mjs start|stop|status [--project <dir>]
[--data <dir>]`; it prints one JSON object and exits 0, 1 (not started, not stopped) or 2 (usage,
environment). It needs Node.js 20 or later, and is built for sessions with the Bash sandbox off
([[doc:platform]], item 41)."
- "One server per project directory, on `127.0.0.1`; it stops after more than 30 minutes with no request,
page message or change of a screen, or when its record no longer names it; `stop` signals no process. Its
session directory, `<temporary directory>/vsdd-preview-<uid>/<key>/`, is in the class `tmp`, which every
caller may write ([[rule:write-scopes]]). A screen is a file of its `content/` named with letters, digits,
`.`, `_`, `-`, at most 100 characters, ending `.html` or `.excalidraw`, at most 5 MiB. None is kept."
- "The packages (`@excalidraw/excalidraw` 0.17.6, `react` and `react-dom` 18.3.1) are used as browser builds:
nothing is compiled. `start` installs them with `npm ci` into `<data directory>/preview/`; if that fails the
server still starts and a `.excalidraw` screen says what is missing."

**Not touched.** `P/skills/.gitkeep` (the layout check needs it); `TL/roster.toml`; `next/tools/`; `ci.yml`.

**Test support.** No project builder fits (no factory project). The helper builds, under `tmp_path`, a
project directory, `TMPDIR`, `HOME`, `DD`, a `bin/` with a stand-in `npm` (an `sh` script it writes, which
logs its arguments and directory; `FAKE_NPM` is `ok`, `fail`, `hang` or `partial`) and a raw-socket WebSocket
client. No tracked fixture. A missing `node` fails.

## 3. Interfaces this unit provides

**3.1 The skill file.** Frontmatter, exactly: `name: preview`; `description: Starts or stops the local preview
server that shows mockups and diagrams in a browser while designing.`; `disable-model-invocation: true`;
`argument-hint: "<start or stop>"`. The body, the file at most 150 lines, in order: (1) `start` or `stop`; no
argument means `start`; anything else: run `status`, show `message`. (2) The three commands of 1.4 in one
fenced block: one Bash call each, nothing added; `--project` is the directory the session started in.
(3) Relay `message`; after `start` give `url` and read `${CLAUDE_PLUGIN_ROOT}/skills/preview/guide.md`.
(4) Each screen: `status` first (`not_running`: `start`); a new file by the Write tool, never the shell, in
`screen_dir`, named as the spec says; next turn read `events_file`, one JSON object a line, an unparsable
last line ignored. (5) A non-zero exit or output that is not one JSON object: show `message` or the last
line and stop; never look for the file elsewhere, start the server another way or end a process: only the
person runs a `kill` a message names. (6) It stops after 30 idle minutes; screens are not kept.

**3.2 The command.** `node A/preview.mjs <start|stop|status> [--project <dir>] [--data <dir>]`; `--project`
defaults to the working directory; `--data` goes with `start` only. One function, `result(status, fields)`,
prints one JSON line with twelve keys on every path: `ok`, `command`, `status`, `message`, `url`, `pid`,
`project`, `session_dir`, `screen_dir`, `events_file`, `viewer` (`"installed"`, `"missing"`, null),
`viewer_reason`.

| Path | `status`, `ok`, exit | Null |
|---|---|---|
| start: no live server (no, a stale or an unreadable record) | `started`, true, 0 | `viewer_reason`, unless `viewer` is `missing` (5.1 row 8) |
| start: the record names a live server | `already_running`, true, 0 | the same |
| start: the server exits or is not ready in 20 s | `failed`, false, 1 | `url`, `pid`, `viewer`, `viewer_reason` |
| stop: the port closes within 10 s | `stopped`, true, 0 | the same four |
| stop, status: no live server | `not_running`, true, 0 | the same four |
| stop: still answering after 10 s | `failed`, false, 1 | `viewer`, `viewer_reason` |
| status: live | `running`, true, 0 | `viewer`, `viewer_reason` |
| environment (5.1 rows 1 to 4) | `refused`, false, 2 | all from `url` on |
| a bad verb, option or value; `--data` without `start` | `usage`, false, 2 | the same; `command` if unknown |

**Errors.** Neither program has a catch-all: a `try`
names the codes it handles (5.1); anything else ends the process with Node's trace and exit 1.

**Messages**, exact; each remedy is run by the test in brackets:
- M1 `Preview is at <url>. Write each screen as a new .html or .excalidraw file in <screen_dir>.` (or
`Preview is already running at …`).
- M2 [16], added when `viewer` is `missing`: ` Diagrams (.excalidraw) cannot be shown: <reason>. Run
/vsdd-factory:preview start again once that is fixed.` Reasons, closed: `no data directory was given`; `the
data directory is not an absolute path`; `the data directory cannot be written (<code>)`; `npm is not on
PATH`; `npm failed: <its last line>`; `npm did not finish in 75 seconds`; `<file> is missing after the
install`.
- M3 [11] `No preview server is running for <project>. Start one with /vsdd-factory:preview start.`
- M4 [10] `The preview server (pid <pid>) did not stop. End it with: kill <pid>`
- M5 [12] `<base> is not a private directory of this user. Remove it, or start Claude Code with TMPDIR
set to a private directory, then run /vsdd-factory:preview start again.` (Set for one command only,
`TMPDIR` would put `SD` outside the runner's `tmp`.)
- M6 `Preview needs Node.js 20 or later; this is <version>.`

**3.3 The server.** `node A/server.mjs --session <dir> --project <dir> [--idle-ms <n>]`, on `127.0.0.1`,
port 0. `Host` must be `127.0.0.1:<port>` or `localhost:<port>`, else 403. `GET` only, but `POST
/__preview/stop`: another method 405, another path 404. Routes:
- `/`: the newest screen, as `/screen/<name>` gives it; none: the waiting page.
- `/screen/<name>`: `.html`: the file, framed unless it starts (white space skipped, any case) with
`<!doctype` or `<html`, the helper and `window.__PREVIEW_SCREEN__` added inline before the last `</body>`,
else at the end; `.excalidraw`: the canvas page (`viewer.js` inline), or the not-installed page.
- `/files/<name>`: a file of `content/` with an `ASSET_TYPES` extension; `/drawing/<name>`: the drawing as
JSON; `/vendor/<path>`: a regular file under `<deps>/node_modules/` and a `VENDOR_PREFIXES` prefix, `<deps>`
being the line of `state/deps`, read at each request.
- `/__preview/screens`: `{"screens":[{name,mtime_ms,size}],"ignored":[{name,reason}]}`; reasons `name`,
`kind`, `size`, `unreadable`.
- `/__preview/identity`, `POST /__preview/stop`: 200 `{"pid":n}` when `X-Preview-Token` equals the record's,
else 403.
- Upgrade at `/__preview/ws?screen=<name>`: `Origin` must be `http://` plus an allowed `Host`.

A page sends one JSON object a text frame: `{type:"click"|"choice", choice, text?, id?}` becomes a line of
`state/events.jsonl`, `{"ts","screen","type","choice","text","id"}`; `{type:"drawing", name, json}` saves a
drawing (5.3). The server sends `{type:"changed", name}` (not for its own save): a page showing `/` or that
name reloads. **Record** `state/server.json`, mode 0600: `pid`, `port`, `token` (32 hex, the server's),
`url`, `project`.

**Changed promises.** None: a new package.

## 4. Interfaces this unit needs

**At the base commit**, each opened there:
- `vsdd.frontmatter.split(text) -> tuple[dict, str]` (test 1); 3.1's frontmatter, run through that file in a
scratch directory, parses, and PyYAML agrees.
- `vsdd.hooks.paths.classes_of(path, project, where=None, plugin_root="") -> tuple[str, ...]`: with
`project=None`, a path under `realpath(tempfile.gettempdir())` gives `("tmp",)` (test 14; N3).
- `tools/check.py`: `plugin_layout` refuses a `package.json` at the plugin root only; `git check-ignore
--no-index` on the planned paths printed nothing.

**Seams.**
- N1, `ci` (B7): nothing of `ci.yml`: tests 7 to 28 are in `tests/unit`, which its `unit` job runs with
Node from `.nvmrc` on both systems.
- N2, seam 1 (`wave-1/ORDER.md` 3, item 5): the three commands of 1.4 are in the corpus, written with
`{plugin}`, caller `""`, `where` `root`.
- N3, `walls-write`, the promise (`wave-1/ORDER.md` 6): a file-tool write each of whose forms lies in
region `tmp` (the resolved `gettempdir()` or the resolved `/tmp`, not inside the project or the plugin
directory) and has no `.factory` component passes for every caller. Cross test
`X/test_walls_write__preview.py` (29), in a factory project (`runner_helpers.make_project`): the main
session's `Write` of `<screen_dir>/a.html`, through
`tests/hooks/runner_helpers.run_hook` under the same `TMPDIR`, is not blocked; of
`/opt/vsdd-preview-probe/a.html` it is (`write-scopes/outside_project`).
- N4, probe P8-1: Q1.
- N5, `export` (T5): `vsdd.export.engine.NODE_FLOOR: tuple[int, int, int]`. Cross test
`X/test_export__preview.py` (30): `NODE_MIN <= NODE_FLOOR[0]`.

**One home.** `A/lib/rules.mjs` holds, and no other file restates: `SCREEN_RE`
`^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$` with the endings `.html`, `.excalidraw`; `ASSET_TYPES` (`.png .jpg .jpeg
.gif .svg .webp .css .js .json .woff2`); `VENDOR_PREFIXES` (`react/umd/`, `react-dom/umd/`,
`@excalidraw/excalidraw/dist/`); `FILE_MAX=5242880`, `FRAME_MAX=6291456`, `EVENT_MAX=4096`,
`EVENTS_FILE_MAX=1048576`, `POLL_MS=250`, `IDLE_MS=1800000`, `READY_MS=20000`, `STOP_MS=10000`,
`PROBE_MS=2000`, `INSTALL_MS=75000`, `NODE_MIN=20`; `newest`, `idleExpired(last, now, limit)`,
`nodeOk(version)`. The temporary directory's home is Python's `tempfile.gettempdir()`, which the hook runner
uses; `tempRoot` is this unit's view of it (test 13).

**Facts about tools**, each run in a `mktemp -d` (macOS, Node 24.21.0, npm 11.19.0):
- A Node child spawned `{detached: true}`, its output to a file, and `unref()`ed: its parent gone and the
parent's group signalled, it still answered HTTP.
- `npm ci --omit=dev --ignore-scripts --no-audit --no-fund` on the lock: `added 6 packages in 28s`, exit 0,
50 MB; no lock: exit 1 (`EUSAGE`); `--fetch-retries=0` and a dead registry: exit 1 in 1.4 s.
- `@excalidraw/excalidraw@0.17.6`'s `dist/excalidraw.production.min.js` makes `ExcalidrawLib` from the
globals `React` and `ReactDOM`, and loads assets from `window.EXCALIDRAW_ASSET_PATH`, else `unpkg.com`. A
page setting that to the local `dist/` and loading the three scripts, in Chromium: two canvases, `onChange`
fired, every request local. Its typings export `serializeAsJSON(elements, appState, files, "local")`.
- `fs.renameSync(dir, nonEmptyDir)`: `ENOTEMPTY` (POSIX allows `EEXIST`). `process.kill(pid, 0)`: `ESRCH` for
a dead pid, `EPERM` for another user's.
- `TMPDIR` set (a symlink, a trailing slash): Node's `os.tmpdir()` and Python's `gettempdir()` resolve alike.
`TMPDIR` unset, `TEMP=A`, `TMP=/tmp`: Node `/tmp`, Python `A` (D3).

## 5. Design decisions

- **D1 No build step.** `/vendor/` serves the packages' UMD builds; `viewer.js` calls
`React.createElement(ExcalidrawLib.Excalidraw, …)`. The old Vite build compiled and wrote into the plugin;
0.17.6 is the last release with a UMD build.
- **D2 Install at the first `start` given `DD`**, by `ensureDeps({appDir, dataDir, limitMs})`. Target
`DD/preview/deps-<16 hex of sha256(lock)>`: present means done. Else a stage `DD/preview/stage-<pid>-<8 hex>`
(plain `mkdir`) with `.vsdd-preview-stage` (the pid) and copies of the two package files; there `npm ci`
with the options of section 4 and `--fetch-retries=0`, standard input closed; the three entry files
checked; `rename`. A failure never stops HTML preview: the next `start` retries, and the running server
finds the packages through `state/deps`. Older targets stay (another project may serve from them).
- **D3 `SD` is `<tempRoot>/vsdd-preview-<uid>/<16 hex of sha256(real project path)>`**, made 0700. A Write by
the main session is blocked in `.factory/local/` (code only) and `DD` (`outside`), never in `tmp`.
`tempRoot()`: the first of `TMPDIR`, `TEMP`, `TMP` naming a directory, else `/tmp`, resolved.
- **D4 One record, no lock, no delete.** A listening server writes `server.json` (temporary name, rename),
then every `POLL_MS` reads it and exits if it is absent, unreadable or bears another token. Of two servers
started at once the later writer stays; a stale record is replaced.
- **D5** `stop` signals nothing: token probe, `POST stop`, wait for the port to close, else M4. The token is
never sent to a page. `content/` is listed every `POLL_MS` and compared by name, size and time: `fs.watch`
differs between the two systems. Written for Node 20; the checks run `.nvmrc`'s 24 (F2).
- **D6 Not ported:** `screen.json` (never read) and the history list (a screen stays at
`/screen/<name>`); `--host`, `--url-host`, `--foreground` (the spec says local); the owner-process watch
(item 29); emptying events at a new screen (a line names its screen; a starting server empties the file).

**5.1 When it cannot measure, and input it does not expect.**

| # | Case | Result | Test |
|---|---|---|---|
| 1 | Node below 20 | `refused`, M6 | 8 |
| 2 | `--project` not a directory | `refused`, naming it | 7 |
| 3 | Base a symlink, another user's, or open to others | `refused`, M5 | 12 |
| 4 | A directory of `SD` cannot be made | `refused`, the code in `message` | 7 |
| 5 | Record absent, unreadable or not of 3.3's shape; probe unanswered in 2 s or not 200 with a `pid` | No live server (D4) | 9, 10 |
| 6 | Server child not spawned, exited, or not ready in 20 s | `failed`, the log's last line; the child ended | 7 |
| 7 | Port still answers 10 s after `stop` | `failed`, M4 | 10 |
| 8 | Each reason of M2 | `viewer` `missing`; stage removed; the server starts | 17 |
| 9 | Another install won the rename (`ENOTEMPTY`, `EEXIST`) | `installed`; own stage removed | 17 |
| 10 | `content/` gone; no screen | Made again; the waiting page | 20, 28 |
| 11 | An entry outside the grammar, not a regular file, over `FILE_MAX`, unreadable | 404; listed ignored | 22 |
| 12 | A frame over `FRAME_MAX`, unmasked or malformed | Socket closed | 28 |
| 13 | A message outside 3.3's forms or over `EVENT_MAX`; `events.jsonl` at `EVENTS_FILE_MAX`; a drawing whose `json` is no object or over `FILE_MAX` | Dropped, logged | 24, 25, 28 |

**5.2 Kill points and shared state.** A file that is read back is written as `.<name>.tmp-<pid>` beside it
(outside the grammar) and renamed. Nothing prunes `SD`: the system cleans its temporary directory.

| Session | `start` | `stop` | `status` | Server killed | Record replaced |
|---|---|---|---|---|---|
| none | spawn: `started` | `not_running` | `not_running` | - | - |
| live | `already_running` | post: `stopped` | `running` | stale | the old server exits |
| stale | spawn, new record: `started` | `not_running` | `not_running` | - | live |

The command is one loop over this table. `start`: directories; install; `state/deps`; spawn; wait until the
record bears the child's pid and the probe answers. Killed in the install: the next `start` removes the stage
(5.3) and installs (test 18). Killed after the spawn: the server finishes alone; the next `start` is
`already_running` (test 9). Shared: `server.json` (D4); an install target (D2: one rename, the loser
discards its own stage); `state/deps`, a drawing (replaced whole).

**5.3 Destructive actions**, each with its proof and the test in which the proof fails:
- Removing this call's stage: made by this process with a plain `mkdir`, kept in a variable, never listed
(17). Ending a child (`npm` over its time, a server not ready): the handle `spawn` gave (17).
- Removing a stage a killed call left: by `lstat` a directory directly in `DD/preview/`, named
`stage-<pid>-<hex>`, holding the regular file `.vsdd-preview-stage` with that pid; `kill(pid, 0)` gives
`ESRCH` (18: no marker, a live pid, a symlink).
- Replacing a drawing: a name of the grammar ending `.excalidraw`, by `lstat` an existing regular file (25).
Emptying `events.jsonl`, replacing `server.json` and `state/deps`: in `SD`, under the base proven private;
by `lstat` a regular file or nothing (12).

**5.4 Text the unit reads but does not control.** Every surface is closed; none is open.
- A grant rests on the request line and headers (a file served, the server stopped) and on a page's messages
(an event line, a drawing written). Grammar: 3.3's routes and message forms, known keys only, `SCREEN_RE`,
`ASSET_TYPES`, `VENDOR_PREFIXES`; a path is decoded once, and a `/`, `\`, NUL or `..` then left in a name
refuses. Else 404, 403, 405, or dropped. Tests 21 (a second checker, in Python from the spec's sentences,
against the server over 2,000 generated paths), 22 to 25, 27.
- No grant: names in `content/` (22), an HTML screen's first bytes (20), the command's arguments (7), `npm`'s
output (17). Known forms outside the grammar: none.

## 6. Findings

None is assigned (`triage/widen-wave1.json`). The builder writes these in `extra-widen-preview.json`:
- F1 (B8): Q1 and its probe. F2 (B7): Node 20 to 23 are not exercised.
- F3, F4: withdrawn. `export`'s XF5 (B1, the `registry.npmjs.org` row) and XF2 (T1, B0: `doctor`'s one
Node line; `repo-layout.md`) carry the preview server's sentences.
- F5 (B6): tests 1 and 2 hold one skill to L-SKILL, L-XREF and L-DEAD until the general checks exist.

## 7. Tests

`TL/test_preview_skill.py`: 1 to 6; `U/test_preview_cli.py`: 7 to 19; `U/test_preview_server.py`: 20 to
28; the cross tests: 29, 30. Each is `test_<name>`.

| # | Name | Proves | Break |
|---|---|---|---|
| 1 | `frontmatter` | 3.1's keys and values; name = folder; roster `person`; both `.md` within 150 lines | Add a key |
| 2 | `words` | Each `${CLAUDE_PLUGIN_ROOT}/…` exists; only `vsdd-factory:preview`; `K` has no `vsdd <word>`, L-DEAD word, `visual-companion`, `brainstorm`, `$ARGUMENTS` | Rename guide.md; add `brainstorm` |
| 3 | `file_list` | Section 2's list exactly; no file over 256 KB | Add `A/dist/x.js` |
| 4 | `lock` | Exact versions, no scripts; lock: version 3, the six packages, npm-registry `resolved`, sha512 | `^18.3.1` |
| 5 | `no_remote` | No `http(s)://` in `K` but the registry (lock), loopback, `www.w3.org` | An unpkg URL |
| 6 | `guide_classes` | Each class in guide.md's samples is a selector of frame.html | Rename `.options` |
| 7 | `commands` | W1, W7 run from SKILL.md's own lines, variables filled in; each row of 3.2: keys, types, exit; 5.1 rows 2, 4, 6 | Misspell the file in SKILL.md; drop a key |
| 8 | `node_floor` | `nodeOk`: `19.9.0` no; `20.0.0`, `24.21.0` yes; `x` no | `>` for `>=` |
| 9 | `record` | W2, W7, W9, 5.2: a second `start`: the same pid; the command's group signalled: the server answers; SIGKILL: `not_running`, then a new pid; another token in the record: the old server gone in 5 s; two starts at once, five times: both `ok`, one address, one process; the command killed as the record appears: `already_running` | Always spawn; `detached: false`; no tick test |
| 10 | `stop_no_signal` | A stand-in answering `identity`, not `stop`: `failed`, M4, alive; `kill <pid>` as printed ends it. One answering 403: `not_running`, no `stop` sent | Signal in `stop`; no probe |
| 11 | `stop_remedy` | W7: process gone, port closed; M3, then `start` works | `stopped` without waiting |
| 12 | `private_base` | B4: a 0755 base and a symlink refused, nothing inside; 0700 accepted; M5's remedy starts | Drop the mode test |
| 13 | `temp_root` | Five environments by hand (`TMPDIR`; `TEMP` only; `TMP` only; both, differing; none) against `python -c`; W8 | `os.tmpdir()` |
| 14 | `tmp_class` | W11: a Python child with the server's `TMPDIR` gives `classes_of(<screen_dir>/a.html, None)` holding `tmp`; `/opt/vsdd-preview-probe/a.html`, never created, not (on Linux `tmp_path` is under `/tmp`, `tmp` by `walls-write`) | Base under `HOME` (macOS) |
| 15 | `install_once` | W10: `npm`'s arguments and directory, the two files as shipped, `state/deps`; then no `npm` | Skip the directory test |
| 16 | `viewer_remedy` | W6, M2: the same pid then shows the canvas | Read `state/deps` once |
| 17 | `install_fail` | 5.1 rows 8, 9, a case a reason: its text, stage gone, `/` answers; the hung `npm` ended (`limitMs` 500); a winner untouched | Accept exit 0 without the files |
| 18 | `stage_prune` | 5.3: three failing proofs untouched, a marked dead stage removed; killed under a hung `npm`: the next `start` installs | Prune by name |
| 19 | `page_scripts` | `helper.js`, `viewer.js` in `node:vm` with stand-in globals: a click sends the event; the drawing is fetched and rendered; a change sends `serializeAsJSON`'s text once, 500 ms later | Send each change |
| 20 | `routes` | W3; 3.3's routes; newest by time, then name; none; the cases of the old `tests/visual-companion.bats` | Sort ascending |
| 21 | `path_diff` | 5.4 | Decode twice |
| 22 | `names` | B2; 5.1 row 11; 100 characters yes, 101 no; 5,242,880 bytes yes, one more no | `<` for `<=` |
| 23 | `host_origin_token` | B1, each first accepted when right | Accept an absent `Origin` |
| 24 | `click_event` | W4; 5.1 row 13's message forms | Copy unknown keys |
| 25 | `drawing_save` | W5, B3; 5.1 row 13's drawing forms | Drop the `lstat` |
| 26 | `change_once` | An outside write: `changed` within 3 s; the server's own save: none in 2 s | Announce every change |
| 27 | `vendor` | W5, B5: the asset path set before the three scripts, in order; each 200 | A fourth prefix |
| 28 | `idle_caps` | `idleExpired` at 0, 1,799,999, 1,800,000: no; 1,800,001: yes; `--idle-ms 400` exits within 5 s, a request postpones it; 5.1 rows 10, 12, 13 | `>=` for `>` |
| 29 | `write_allowed` (cross) | N3 | `tempRoot` from `HOME` |
| 30 | `node_floor_tie` (cross) | N5 | `NODE_MIN=23` |

Environment: as the template's section 7. A child's `PATH` is the stand-in `bin`, then `node`'s directory
(for "npm is not on PATH", a directory with only a link to `node`). Each test ends its servers. Waits are
the bounds given; none passes by a fixed sleep.

## 8. Order of work, and what the builder returns

Cut after probe P8-1. (1) `A/package.json`, then the lock by its generator. (2) `A/lib/`; tests 8, 13.
(3) `server.mjs`, `A/web/`; tests 19 to 28. (4) `preview.mjs`, `install.mjs`; tests 9 to 18. (5) `SKILL.md`,
`guide.md`; tests 1 to 7. (6) The spec file; the two cross tests, written and not run. (7) The checks of
`ORCHESTRATION.md` 3. While working: `uv run --no-sync python -m pytest -q -p no:cacheprovider
tests/lint/test_preview_*.py tests/unit/test_preview_*.py`; the whole suite once. Touch nothing but `K`,
the test files and the spec file; no test writes into the plugin tree.

Return the template's seven items; with them F1, F2, F5, N1 to N5, and a search of `rewrite/spec/` for
`visual-companion`.

Open questions. **Q1** (probe P8-1): are `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` substituted
in a plugin skill's body? Round 7 proved the first for an agent body only (`platform-proven-5.md`).
Probe: a typed skill of a scratch plugin holding both, its expanded text read from the transcript. The
unit is cut after the answer; a "no" is a plan change. **Q2** (probe P8-8, with `export`'s): with the
Bash sandbox on, may a Bash call listen on loopback, leave a detached child
and write the plugin's data directory, and is its `TMPDIR` the hook runner's?
