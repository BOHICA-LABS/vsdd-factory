---
kind: packaging
id: observability-stack
package: T3
sources: [packaging.md#the-observability-stack]
---

# The observability stack

It ports whole, to `<plugin>/observability/`, and stays opt-in.

- `docker-compose.yml` (Loki, the readiness helper, the OpenTelemetry collector, Prometheus, Grafana and its image
  renderer) — Ported. The six images keep the old tags, the ones the pre-1.0 stack pinned (the live run of the
  stack beside the legacy volumes is probe Q1, still owed). `vsdd obs` always passes `-p observability`, the
  project name the old stack got by accident from its folder name, so the user's existing data volumes carry over.
- `otel-collector-config.yaml` — Ported, with its file receiver pointed at the 1.0 event log's location and field
  names ([[topic:event-log]]): the include is `/var/log/factory/*/*.jsonl`; the timestamp is parsed with
  `gotime` layout `2006-01-02T15:04:05Z07:00`, which reads both the writer's millisecond form and the launcher's
  whole seconds; `attributes.type` moves to `resource.event_type`, `rule` to `resource.rule`, `code` to
  `resource.code`, `severity` is copied, and the old `hook` and `reason` promotions are gone.
- `loki-config.yaml` — Ported with one list changed: the indexed stream labels are `service.name`, `event_type`,
  `rule`, `code`, `severity`.
- `prometheus-config.yaml`, three Grafana provisioning files — Ported unchanged.
- `claude-cost.json`, `claude-overview.json` — Ported unchanged. They read Claude Code's own telemetry, not factory
  events.
- `factory-overview.json`, `factory-today.json`, `factory-prs.json`, `factory-subagents.json`, `factory-roi.json` —
  Ported, with queries re-pointed at the 1.0 event names: `rule.block`, `rule.would_block`, `rule.advise`,
  `pr.created`, `agent_type` for the old `subagent`, labels `rule` and `code` for the old `hook` and `reason`; the
  panel the old `hook.block` severity split drew is now `rule.block` against `rule.would_block`; a `story_id`
  count over `agent.start` is a `subject` count over `step.recorded` with `workflow = "story"`; the
  completion-guard panels read `rule="merge-guard"` with `rule.block`; "Successful stops" is the count of
  `agent.stop`. A panel whose query needs `exit_class`, `last_step`, `open_to_merge_seconds` or the `pr-manager`
  agent is removed.
- `factory-obs` (482 lines of bash) — Ported to Python as `vsdd obs` ([[command:obs]]).
- The registry, `~/.config/vsdd-factory/watched-factories` — Kept, same path and format. `vsdd obs up` inside an
  initialised project registers it automatically, which removes a manual step.
- The generated compose override — Moved from inside the plugin directory, which is replaced on every update, to
  `~/.config/vsdd-factory/obs/`: one long-form read-only bind per registered project, the project's own events
  directory at `/var/log/factory/<safe-name>`, regenerated on every `up` from the registry; ownership is recorded
  beside it in `~/.config/vsdd-factory/obs/stack.json` (`config_files`, `previous`, `written`), which tells `ours`
  from `foreign` ([[command:obs]], D11).
- Sending events elsewhere (the old Datadog, Honeycomb, HTTP and gRPC sink crates) — Those crates were linked into
  the dispatcher and never switched on, so no user capability is lost. In 1.0 the hook runner writes one local file
  and never opens a connection. Anyone who wants events elsewhere adds an exporter to the collector, which is what a
  collector is for. `docs/observability.md` shows how ([[packaging:documentation]]).
- Turning on Claude Code's own telemetry for a project — New: `vsdd obs telemetry` writes the five environment
  settings into the project's `.claude/settings.local.json`. The old guide had people do it by hand, and only
  `prism` has it.

Lint L-OBS checks the compose file, the configurations and the dashboards ([[table:lint-checks]]); it is the
test `tests/unit/test_observe_stack_files.py`. Delivered by package T3 with `vsdd events` ([[package:T3]]).
