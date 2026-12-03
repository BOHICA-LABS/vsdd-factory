"""Lint L-OBS (OBS-5): the shipped observability stack (plan 7.2, T15, T16).

The YAML files parse, every image carries a tag other than ``latest``, every
``./`` source exists, the collector points at the 1.0 log (D7), the six
byte-copied files have not moved (SHA-256 literals — no test reads the old
plugin), and the dashboards speak 1.0 (D8): no old field name, every
``event_type`` a key of [[table:event-types]], every selector label indexed
by Loki.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import tomllib
import yaml

from tests.design import design_path

WORKTREE = Path(__file__).resolve().parents[3]
STACK = WORKTREE / "next" / "plugins" / "vsdd-factory" / "observability"
PLUGIN = WORKTREE / "next" / "plugins" / "vsdd-factory"
TABLE = design_path("tables/event-types.toml")

#: The indexed Loki labels of D7's one list, in the label spelling.
INDEXED_LABELS = {"service_name", "event_type", "rule", "code", "severity"}

#: Old names the 1.0 dashboards must not carry (D8).
OLD_NAMES = [
    "hook.block",
    "hook.action",
    "hook=",
    '"hook"',
    "pr.opened",
    "story_id",
    "{{subagent}}",
    "labels.subagent",
    "exit_class",
    "last_step",
    "open_to_merge_seconds",
    "pr-manager",
    "reason,",
    "by (reason",
]

_BYTE_COPIES = {
    "prometheus-config.yaml": (
        "d9557e85b1ba06618e2a62b6359747c19511de094336ce1388bfe6e336048b1b"
    ),
    "grafana-provisioning/dashboards/provider.yaml": (
        "13374f14d10ecc08ed9a446e6d437d1317f1a1176cc15c33defa5f88b90a1830"
    ),
    "grafana-provisioning/datasources/loki.yaml": (
        "34487d1f8e3aaaf342bf026306202bc01a3382655958d45661b08323b75de61b"
    ),
    "grafana-provisioning/datasources/prometheus.yaml": (
        "5a7aad7936a66034c52a54c78bd3f52c0a525d5946299253d1deb6ea4e89fa26"
    ),
    "grafana-dashboards/claude-cost.json": (
        "2e935572c64d54b0b7c3d58f0610baf28d926e047102ac3c91fe165f1be1edf8"
    ),
    "grafana-dashboards/claude-overview.json": (
        "6f431aaab02b79c5285391ecde23f6a902129415701043294231dba833a4a208"
    ),
}


def test_stack_tree_complete():
    """The fourteen files of the stack, at the plugin's ``observability/``,
    with no ``.gitkeep`` left over (plan 2 deletes it)."""
    expected = {
        "docker-compose.yml",
        "otel-collector-config.yaml",
        "loki-config.yaml",
        "prometheus-config.yaml",
        "grafana-provisioning/dashboards/provider.yaml",
        "grafana-provisioning/datasources/loki.yaml",
        "grafana-provisioning/datasources/prometheus.yaml",
        "grafana-dashboards/claude-cost.json",
        "grafana-dashboards/claude-overview.json",
        "grafana-dashboards/factory-overview.json",
        "grafana-dashboards/factory-prs.json",
        "grafana-dashboards/factory-roi.json",
        "grafana-dashboards/factory-subagents.json",
        "grafana-dashboards/factory-today.json",
    }
    present = {
        str(path.relative_to(STACK))
        for path in STACK.rglob("*")
        if path.is_file() and ".gitkeep" not in path.parts
    }
    assert present == expected, present ^ expected
    assert not (STACK / ".gitkeep").exists()


def test_byte_copies_hold():
    """The unchanged files carry their pinned SHA-256."""
    for name, digest in _BYTE_COPIES.items():
        blob = (STACK / name).read_bytes()
        assert hashlib.sha256(blob).hexdigest() == digest, name


def test_configs_parse_and_images_are_tagged():
    """L-OBS: the YAML parses; each image has a tag other than ``latest``;
    each ``./`` source exists."""
    compose = yaml.safe_load((STACK / "docker-compose.yml").read_text(encoding="utf-8"))
    assert set(compose["services"]) == {
        "loki", "loki-ready", "otel-collector", "prometheus", "grafana", "renderer",
    }
    for name, service in compose["services"].items():
        image = service["image"]
        assert ":" in image and not image.endswith(":latest"), name
    for config in ("otel-collector-config.yaml", "loki-config.yaml", "prometheus-config.yaml"):
        parsed = yaml.safe_load((STACK / config).read_text(encoding="utf-8"))
        assert parsed, config
    # every relative bind source is a file or directory of the stack
    for service in compose["services"].values():
        for mount in service.get("volumes", []):
            source = str(mount).split(":")[0]
            if source.startswith("./"):
                assert (STACK / source[2:]).exists(), source
    # the project name is a fact of the commands — `vsdd obs` always passes
    # `-p observability` — so the file declares none that would compete
    blob = (STACK / "docker-compose.yml").read_text(encoding="utf-8")
    assert re.search(r"(?m)^name:", blob) is None, blob


def test_collector_points_at_the_1_0_log():
    """D7: the include, the gotime layout, the four moves, severity copied."""
    collector = yaml.safe_load(
        (STACK / "otel-collector-config.yaml").read_text(encoding="utf-8")
    )
    filelog = collector["receivers"]["filelog"]
    assert filelog["include"] == ["/var/log/factory/*/*.jsonl"]
    stamp = filelog["operators"][0]["timestamp"]
    assert stamp["layout_type"] == "gotime"
    assert stamp["layout"] == "2006-01-02T15:04:05Z07:00"
    moves = {(op["type"], op.get("from"), op.get("to")) for op in filelog["operators"]
             if op["type"] in ("move", "copy")}
    assert ("move", "attributes.type", "resource.event_type") in moves
    assert ("move", "attributes.rule", "resource.rule") in moves
    assert ("move", "attributes.code", "resource.code") in moves
    assert ("copy", "attributes.severity", "resource.severity") in moves
    sources = {op.get("from") for op in filelog["operators"] if op["type"] in ("move", "copy")}
    assert "attributes.hook" not in sources and "attributes.reason" not in sources
    # against the shipped event schema: the promoted names are its properties
    schema = json.loads(
        (PLUGIN / "schemas" / "event.schema.json").read_text(encoding="utf-8")
    )
    properties = set(schema["properties"])
    for name in ("type", "rule", "code", "severity", "ts"):
        assert name in properties, name


def test_loki_indexes_the_dashboard_labels():
    """D7's one list: the indexed attributes serve every dashboard query."""
    loki = yaml.safe_load((STACK / "loki-config.yaml").read_text(encoding="utf-8"))
    attributes = (
        loki["limits_config"]["otlp_config"]["resource_attributes"]["attributes_config"][0]
        ["attributes"]
    )
    assert attributes == ["service.name", "event_type", "rule", "code", "severity"]


def _event_type_keys():
    table = tomllib.loads(TABLE.read_text(encoding="utf-8"))
    return set(table["event-types"])


def test_dashboards_speak_1_0():
    """T16: valid JSON; datasource uids within the shipped pair and the
    expression system; no old name of D8; every ``event_type`` a table key;
    every selector label indexed by Loki."""
    keys = _event_type_keys()
    seen_uids = set()
    for name in sorted((STACK / "grafana-dashboards").glob("factory-*.json")):
        document = json.loads(name.read_text(encoding="utf-8"))
        assert document["uid"] not in seen_uids  # uids stay unique
        seen_uids.add(document["uid"])
        # the checks run over everything but the prose: a description of
        # Claude Code's own telemetry may name its query_source values
        def strip_descriptions(node):
            if isinstance(node, dict):
                node.pop("description", None)
                for value in node.values():
                    strip_descriptions(value)
            elif isinstance(node, list):
                for value in node:
                    strip_descriptions(value)
        strip_descriptions(document)
        blob = json.dumps(document, ensure_ascii=False)
        for old in OLD_NAMES:
            assert old not in blob, f"{name}: old name {old!r} survives"
        for panel in document["panels"]:
            for target in panel.get("targets", []) or []:
                expression = target.get("expr") or ""
                if not expression:
                    continue
                for selector in re.findall(r"\{([^}]*)\}", expression):
                    for label in re.findall(r"(\w+)[=~]", selector):
                        assert label in INDEXED_LABELS, (name, label, expression[:90])
                for value in re.findall(r'event_type=~?"?([a-z_.|]+)"?', expression):
                    # an alternative list (`=~"a|b"`) names each of its parts
                    for one in value.split("|"):
                        if one:
                            assert one in keys, (name, one)


def test_completion_guard_and_successful_stops_are_shipped():
    """WR-observe-11 (D8): the completion-guard panel and ``Successful
    stops`` are shipped, re-pointed at the 1.0 event names — not removed."""
    prs = json.loads((STACK / "grafana-dashboards" / "factory-prs.json").read_text(encoding="utf-8"))
    guard = next(p for p in prs["panels"] if p.get("title") == "PR workflows blocked / incomplete")
    expr = guard["targets"][0]["expr"]
    assert 'event_type="rule.block"' in expr and 'rule="merge-guard"' in expr
    subs = json.loads(
        (STACK / "grafana-dashboards" / "factory-subagents.json").read_text(encoding="utf-8")
    )
    stops = next(p for p in subs["panels"] if p.get("title") == "Successful stops")
    expr = stops["targets"][0]["expr"]
    assert 'event_type="agent.stop"' in expr
    assert "exit_class" not in expr  # the old field is gone with the old shape


#: Pre-1.0 spellings no shipped config may carry (WR-observe-12): the old
#: log path and its glob, the old tool layout, the old env indirection, the
#: old hook/reason field pair.
STALE_STRINGS = (
    ".factory/logs",
    "events-*",
    "factory-obs",
    "XDG_CONFIG_HOME",
    "tools/observability",
    "hook/reason",
)


def test_configs_speak_1_0():
    """WR-observe-12: the three hand-kept configs carry no pre-1.0
    spelling — the log is the 1.0 event log, mounted, and the fields are the
    1.0 ones, in comments as anywhere."""
    for name in ("docker-compose.yml", "otel-collector-config.yaml", "loki-config.yaml"):
        blob = (STACK / name).read_text(encoding="utf-8")
        for stale in STALE_STRINGS:
            assert stale not in blob, f"{name}: {stale!r} survives"
