---
kind: command
id: obs
package: T3
sources: [BLUEPRINT.md#4.9, packaging.md#2.10, packaging.md#the-observability-stack]
---

# `vsdd obs`

Operator tool that runs the observability stack ([[packaging:observability-stack]]). Implemented by
`py/vsdd/cli/cmd_obs.py` over `py/vsdd/observe/stack.py`, a port of the old `bin/factory-obs` plus
`telemetry`:

- `vsdd obs up`
- `vsdd obs down`
- `vsdd obs status`
- `vsdd obs logs`
- `vsdd obs dashboard`
- `vsdd obs register`
- `vsdd obs unregister`
- `vsdd obs list`
- `vsdd obs reset`
- `vsdd obs telemetry` — writes the five environment settings that turn on Claude Code's own telemetry for a
  project into the project's `.claude/settings.local.json`.

`vsdd obs up` inside an initialised project registers the project automatically, which removes a manual step. The
stack itself is ported whole and stays opt-in; the event names it reads are the 1.0 event log's
([[topic:event-log]]). `vsdd obs` always passes `-p observability`, the compose project name.

## How it runs

`BASE` is `<plugin>/observability/docker-compose.yml`; `OVR` is
`$HOME/.config/vsdd-factory/obs/docker-compose.override.yml`; every compose call is
`docker compose -p observability -f BASE`, with `-f OVR` when it exists. Docker's own output of `up`, `down` and
`reset` goes to descriptor 2; the tool's stdout carries its answer only. Docker's output of `up`, `down`,
`reset`, `logs` has no timeout (a pull has no bound); `docker compose ls` gives up after 30 s.

Keys at exit 0 and 1: `up` — `registered`, `projects: [{path, name, state}]`, `override`, `owner`,
`compose_exit`; `down`, `reset` — `owner`, `compose_exit` (null, `ok` true, when nothing ran); `status` —
`owner`, `running`; `logs` — `compose_exit`, `lines`; `dashboard` — `url` (`http://localhost:<VSDD_OBS_GRAFANA_PORT
or 3000>`); `register`, `unregister` — `path`, `added`, `removed`; `list` — `registry`, `projects`; `telemetry` —
`file`, `changed: [key]`, `conflicts: [{key, found}]`. `state` is one of `mounted`, `not-initialised`, `missing`,
`invalid`; `owner` one of `absent`, `ours`, `foreign`. Exit 2 carries one refusal code per case below, with a
message that names the remedy:

- M1 (`foreign`): `a compose project "observability" exists, started from <files>, not by vsdd obs. If it is the
  pre-1.0 factory stack, run in your own terminal: vsdd obs up --adopt (its data is kept).`
- M2 (`no_record`): `nothing is recorded as started by vsdd obs; run: vsdd obs up, then: vsdd obs reset`
- M3 (`no_project`): `no initialised project is registered; run: vsdd obs register <path>`
- M4 (`telemetry`): `<KEY> is already set to <found> in <file>; nothing was written. Re-run with --replace.`

One lookup decides every mutating command (D11's ownership: `absent`, `ours`, `foreign`, or unreadable, from
`docker compose ls -a --format json` and the record `stack.json`): `absent` — `up` runs and records, `down` runs
nothing and says so, `reset` runs on a record and refuses with M2 without one; `ours` — all run; `foreign` — `up`
and `--adopt` aside, M1. One lock, `$HOME/.config/vsdd-factory/obs/lock` (`flock`, 10 s, then `busy`), held by
`up`, `down`, `reset`, `register`, `unregister` from their first read to their last write, the docker run
included. Every write goes through a temporary file and `os.replace`; leftover temporary files of the package's
own shape are removed under the lock. `up --adopt` is person-only ([[table:callers]]): it asks the caller before
docker is looked for.

`telemetry` sets, in `env` of `<root>/.claude/settings.local.json`: `CLAUDE_CODE_ENABLE_TELEMETRY=1`,
`OTEL_METRICS_EXPORTER=otlp`, `OTEL_LOGS_EXPORTER=otlp`, `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf`,
`OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:<VSDD_OBS_OTLP_HTTP_PORT or 4318>`. `--off` removes those holding
the value written; `--replace` extends both to differing values. Key order is kept.

## Decisions

- **D9 `up`.** Checks first (`docker` on `PATH`, `compose version`, the five `VSDD_OBS_*_PORT` variables), then
  under the lock: the owner lookup, which decides the M1 and M2 refusals; registers the
  project of the invocation if any; creates each mounted entry's events directory; writes `OVR`, then
  `stack.json`; runs. A mount is a long-form bind of the project's own events directory
  (`.factory/local/events`, never the override) at `/var/log/factory/<safe_name>`, read only, strings as JSON
  with `$` doubled. `safe_name`: the basename, each character outside `[A-Za-z0-9_-]` made `-`, outer `-`
  stripped, `factory` if empty, then `-` and 8 hex digits of the path's SHA-1 (`/srv/my proj`:
  `my-proj-128182da`).
- **D10 Registry.** `$HOME/.config/vsdd-factory/watched-factories`, the old format (an absolute path a line, `#`
  comments, blanks); other lines survive a rewrite byte for byte, carriage returns included. `register` of a PATH
  refuses a PATH that does not exist, resolves a relative one against the invocation's start directory, and
  registers `find_project_root(PATH)` — never an ancestor of a mistyped path. `unregister` drops the entry line
  itself when the PATH is one — an entry may be gone or not initialised — and falls to `find_project_root` only
  for an existing directory; a gone path nested in a registered project removes nothing. A PATH with a line
  break is refused by the registry writer before anything is written, for `up` and `register` alike; a PATH
  with a comma registers like any other path, and a legacy entry that carries one can still be dropped.
- **D11 Ownership.** `stack.json` = `{"config_files": [...], "previous": [...], "written": <stamp>}`. `absent`:
  the listing has no `observability`; `ours`: its `ConfigFiles` string is non-empty and equals the `",".join` of
  `config_files` or of a non-empty `previous` — an empty `ConfigFiles` and an empty `previous` own nothing; else
  `foreign`. Compose v2 only. The limit of the join: the owner test joins the plugin's compose base (`BASE`) and
  the override under `$HOME`, which is what `up` records — when the plugin root or `HOME` holds a comma, a
  foreign observability project whose differently split file list joins to the same string reads `ours`, while a
  stack that is ours always reads ours (compose and the record join with the same comma); no registry path enters
  the join.
- **D12 `telemetry`.** The five keys above; a conflict stands only when a differing value is there without
  `--replace`, and then nothing is written and the answer is M4, exit 1.
- **D13 `up --adopt` is person-only:** the caller check comes first, before docker is looked for.

## When it cannot measure, and unexpected input

- No `docker`; `compose version` not 0; `ls` not 0, over 30 s, or outside the grammar (an array of objects with
  string `Name` and `ConfigFiles`, at most one `observability`); a `ps -q` line outside `[0-9a-f]{12,64}`:
  exit 2; nothing written, no mutating call.
- `HOME` unset; a `VSDD_OBS_*_PORT` variable not an integer 1 to 65535: exit 2.
- Registry absent: no entries. Registry unreadable or not UTF-8: exit 2, untouched.
- An entry relative or not normalised: `invalid`; directory gone: `missing`; no initialised `factory.toml`:
  `not-initialised`; listed twice: mounted once. Two entries with one `safe_name`: exit 2, naming both.
- Nothing to mount: exit 2 with M3.
- A path with a space, `é`, `*`, `:`, `$`, `"`: PyYAML reads the path back from `OVR` (a `$` doubled, which is
  compose's own escape). A PATH with a newline: exit 2.
- `stack.json` absent, not JSON, wrong shape: no record, so `foreign` when a project is listed.
- Settings not JSON, not an object, `env` not an object, a symlink: exit 2, untouched.

Limits: a tool call cannot set a `VSDD_OBS_*_PORT` variable ([[rule:gate-guard]]); the shell that starts Claude
Code can. `obs reset` is not person-only; `obs up --adopt` is (D13, decision D39).

## Who may call it

Run by the main session. Every `obs` command works outside an initialised project but `obs telemetry`
([[topic:command-conventions]]).

Built by package T3 ([[package:T3]]). Warns of nothing
itself: `vsdd doctor` warns about Docker, which only the observability stack needs.
