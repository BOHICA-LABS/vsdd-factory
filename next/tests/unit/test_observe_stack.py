"""The ``vsdd obs`` internals (plan 7.2, T6, T7, T8).

T6 ``stack::test_registry``, ``test_override``: 5.1 i, j, l, D9's
``safe_name``, surviving comments, the refusal of a hand-written override.
T7 ``stack::test_owner_differential``: 5.4's first row over generated
listings, and 5.1 m. T8 ``stack::test_settings``: 5.1 n and D12.
"""

from __future__ import annotations

import json
import random

import pytest
import yaml

from vsdd.observe import stack

DAY_STAMP = "2026-11-25T09:00:00.000Z"


def test_safe_name_matches_the_worked_example():
    """D9: ``/srv/my proj`` is ``my-proj-128182da``."""
    assert stack.safe_name("/srv/my proj") == "my-proj-128182da"
    # the shape: outside [A-Za-z0-9_-] a -, outer - stripped, 8 hex of SHA-1
    assert stack.safe_name("weird///name!.") == "name-" + stack.safe_name("weird///name!.").rsplit("-", 1)[-1]
    assert stack.safe_name("---") == "factory-" + stack.safe_name("---").rsplit("-", 1)[-1]


def test_registry_states(tmp_path):
    """5.1 j: relative or not normalised is ``invalid``; a gone directory is
    ``missing``; no initialised .factory is ``not-initialised``; listed twice
    is mounted once."""
    root = tmp_path / "proj"
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text("x = 1\n", encoding="utf-8")
    gone = tmp_path / "gone"
    plain = tmp_path / "plain"
    plain.mkdir()
    assert stack.entry_state(str(root)) == "mounted"
    assert stack.entry_state(str(gone)) == "missing"
    assert stack.entry_state(str(plain)) == "not-initialised"
    assert stack.entry_state("relative/path") == "invalid"
    assert stack.entry_state(f"{tmp_path}/./proj") == "invalid"  # not normalised
    # listed twice: mounted once, in order
    entries = [str(root), str(root)]
    mounted, rows = stack.classify(entries)
    assert [str(m) for m in mounted] == [str(root)]
    assert len(rows) == 2


def test_registry_read_and_write(tmp_path):
    """5.1 i: an absent registry has no entries; an unreadable one is a
    StackError and stays untouched. Comments survive a rewrite byte for
    byte; exactly one path line is added or dropped (5.3)."""
    cfg = tmp_path
    assert stack.read_registry(cfg) == [] and stack.registry_entries([]) == []

    registry = stack.registry_path(cfg)
    original = (
        "# a comment\n"
        "\n"
        "  # indented comment\n"
        "/first/proj\n"
        "/second/proj\n"
    )
    registry.write_text(original, encoding="utf-8")
    lines = stack.read_registry(cfg)
    assert stack.registry_entries(lines) == ["/first/proj", "/second/proj"]

    assert stack.write_registry_line(cfg, lines, add="/third/proj", drop=None) is True
    after = stack.read_registry(cfg)
    assert stack.registry_entries(after) == ["/first/proj", "/second/proj", "/third/proj"]
    # every comment and blank byte for byte, in order
    assert [line for line in after if line.lstrip().startswith("#") or not line.strip()] == [
        "# a comment", "", "  # indented comment",
    ]

    assert stack.write_registry_line(cfg, stack.read_registry(cfg), add=None, drop="/first/proj") is True
    assert stack.registry_entries(stack.read_registry(cfg)) == ["/second/proj", "/third/proj"]
    # adding an entry already present changes nothing
    assert stack.write_registry_line(cfg, stack.read_registry(cfg), add="/second/proj", drop=None) is False
    # a file born empty is seeded with the header comment
    fresh = tmp_path / "fresh"
    assert stack.write_registry_line(fresh, [], add="/p", drop=None) is True
    assert stack.read_registry(fresh)[0].startswith("#")


def test_registry_unreadable(tmp_path):
    """5.1 i: not UTF-8 is a refusal, and the file is untouched."""
    cfg = tmp_path
    registry = stack.registry_path(cfg)
    registry.write_bytes(b"\xff\xfe\xff\n")
    with pytest.raises(stack.StackError) as excinfo:
        stack.read_registry(cfg)
    assert excinfo.value.code == "registry_unreadable"
    assert registry.read_bytes() == b"\xff\xfe\xff\n"


def test_registry_rewrite_keeps_carriage_returns(tmp_path):
    """WR-observe-14 (D10): a rewrite is byte for byte — CRLF lines keep
    their carriage returns, and a CRLF-carried entry still compares equal to
    its plain path."""
    cfg = tmp_path
    registry = stack.registry_path(cfg)
    registry.write_bytes(b"# c\r\n/hosted/proj\r\n/other/proj\r\n")
    lines = stack.read_registry(cfg)
    assert stack.registry_entries(lines) == ["/hosted/proj", "/other/proj"]
    assert stack.write_registry_line(cfg, lines, add="/third/proj", drop=None) is True
    assert registry.read_bytes() == b"# c\r\n/hosted/proj\r\n/other/proj\r\n/third/proj\n"
    lines = stack.read_registry(cfg)
    assert stack.write_registry_line(cfg, lines, add=None, drop="/hosted/proj") is True
    assert registry.read_bytes() == b"# c\r\n/other/proj\r\n/third/proj\n"


def test_registry_line_break_refused_before_any_write(tmp_path):
    """WR-observe-4 (5.1 l): the writer refuses a path with a line break
    before anything is written — shared by ``up`` and ``register``."""
    cfg = tmp_path
    registry = stack.registry_path(cfg)
    registry.write_bytes(b"")
    with pytest.raises(stack.StackError) as excinfo:
        stack.write_registry_line(cfg, [], add="/odd\npath", drop=None)
    assert excinfo.value.code == "path_line_break"
    with pytest.raises(stack.StackError) as excinfo:
        stack.write_registry_line(cfg, ["/p"], add=None, drop="/p\r")
    assert excinfo.value.code == "path_line_break"
    assert registry.read_bytes() == b""


def test_registry_of_one_blank_line_survives_a_register(tmp_path):
    """WR-observe-C1-4 (D10): a registry holding a single newline is not an
    empty file — its blank line survives the next register byte for byte,
    which seeds no header over it."""
    cfg = tmp_path
    registry = stack.registry_path(cfg)
    registry.write_bytes(b"\n")
    lines = stack.read_registry(cfg)
    assert stack.write_registry_line(cfg, lines, add="/x/y", drop=None) is True
    assert registry.read_bytes() == b"\n/x/y\n"


def test_events_dir_of_project_ignores_the_override(tmp_path, monkeypatch):
    """WR-observe-C1-2 (obs.md D9): the mounted source is each project's own
    ``.factory/local/events`` even where ``VSDD_EVENTS_DIR`` stands — the
    override is a test convenience of the writer, never the stack's mount."""
    one = tmp_path / "one"
    two = tmp_path / "two"
    monkeypatch.setenv("VSDD_EVENTS_DIR", "/tmp/shared-events")
    assert stack.events_dir_of_project(one) == one / ".factory" / "local" / "events"
    assert stack.events_dir_of_project(two) == two / ".factory" / "local" / "events"
    text = stack.override_text(
        [
            {"root": one, "name": stack.safe_name(one)},
            {"root": two, "name": stack.safe_name(two)},
        ]
    )
    assert str(one / ".factory" / "local" / "events") in text
    assert str(two / ".factory" / "local" / "events") in text
    assert "/tmp/shared-events" not in text


def test_override_written_and_refusal(tmp_path):
    """5.3: absent OVR is written; a hand-written one is refused; the
    written one is regenerable."""
    cfg = tmp_path
    mounts = [{"root": tmp_path / "proj a", "name": "proj-a-1281"}]
    ovr = stack.write_override(cfg, mounts)
    text = ovr.read_text(encoding="utf-8")
    assert text.splitlines()[0].startswith("# Generated by vsdd obs")
    # writable again: the file is ours
    assert stack.write_override(cfg, mounts) == ovr
    # hand-written: refused
    hand = tmp_path / "hand"
    hand_ovr = stack.ovr_path(hand)
    hand_ovr.parent.mkdir(parents=True, exist_ok=True)
    hand_ovr.write_text("# my own override\nservices: {}\n", encoding="utf-8")
    with pytest.raises(stack.StackError) as excinfo:
        stack.write_override(hand, mounts)
    assert excinfo.value.code == "override_foreign"
    assert hand_ovr.read_text(encoding="utf-8").startswith("# my own override")


def test_override_yaml_round_trip(tmp_path):
    """5.1 l: a path with a space, é, *, :, $ or a quote reads back from the
    written OVR; compose's one escape is the doubled ``$``."""
    tricky_roots = [
        tmp_path / "pro j é",
        tmp_path / "star*dir",
        tmp_path / "col:on",
        tmp_path / "dollar$dir",
        tmp_path / 'quo"te',
    ]
    mounts = [{"root": root, "name": stack.safe_name(root)} for root in tricky_roots]
    text = stack.override_text(mounts)
    loaded = yaml.safe_load(text)
    volumes = loaded["services"]["otel-collector"]["volumes"]
    assert len(volumes) == len(tricky_roots)
    for mount, entry in zip(mounts, volumes):
        assert entry["type"] == "bind"
        assert entry["read_only"] is True
        assert entry["target"] == f"/var/log/factory/{mount['name']}"
        source = mount["root"] / ".factory" / "local" / "events"
        if "$" in str(mount["root"]):
            # compose's own convention: the file holds $$ where the path has $
            assert entry["source"] == str(source).replace("$", "$$")
        else:
            assert entry["source"] == str(source)
    # no YAML special line slips out of the flow mapping
    for line in text.splitlines():
        if line.strip().startswith("- {"):
            json.loads(line.strip()[2:])  # the mount is one JSON object


def test_owner_differential():
    """T7: 5.4's first row — the grant over 500 generated listings. ``owner``
    agrees with an independent reference that splits the listed string on
    the comma and compares tuples: absent when nothing is listed, ours by
    the record's lists (a non-empty one), foreign otherwise. WR-observe-2:
    the empty cases are generated too, and an empty ``ConfigFiles`` or an
    empty ``previous`` is never ``ours``."""
    rng = random.Random(7)
    base_files = ["/plugins/observability/docker-compose.yml",
                  "/cfg/obs/docker-compose.override.yml"]
    old_files = ["/old/factory/docker-compose.yml"]

    def reference(listing, record):
        if listing is None:
            return "absent"
        listed = tuple((listing.get("ConfigFiles") or "").split(","))
        if record is not None:
            for key in ("config_files", "previous"):
                files = tuple(record.get(key) or ())
                if files and listed == files:
                    return "ours"
        return "foreign"

    our_row = {"Name": "observability", "Status": "running", "ConfigFiles": ",".join(base_files)}
    record = {"config_files": base_files, "previous": old_files, "written": DAY_STAMP}
    for iteration in range(500):
        # a generated listing: strangers, maybe ours by either list, maybe a
        # copy, maybe an empty ConfigFiles (the double's no-stack row)
        rows = []
        if rng.random() < 0.75:
            rows.append({"Name": f"project-{rng.randrange(1000)}", "Status": "exited",
                         "ConfigFiles": f"/x/{rng.randrange(1000)}.yml"})
        observability = None
        if rng.random() < 0.6:
            pick = rng.choice([base_files, old_files, ["/someone/elses.yml"], [], None])
            files = "" if pick is None else ",".join(pick)
            observability = {"Name": "observability", "Status": "running", "ConfigFiles": files}
            rows.append(observability)
        if rng.random() < 0.4 and rows:
            strangers = [row for row in rows if row["Name"] != "observability"]
            if strangers:
                rows.append(dict(rng.choice(strangers)))
        listing = stack.listing_of(json.dumps(rows)) if rows else None
        observed = stack.owner(listing, record)
        assert observed == reference(listing, record), (listing, record)
        # the join matters: ours by the first file, a stranger by the second
        mixed = {"Name": "observability", "Status": "running",
                 "ConfigFiles": ",".join([base_files[0], "/someone/elses.yml"])}
        assert stack.owner(mixed, record) == reference(mixed, record)
        # the extremes, each pass; the record's previous alternates with []
        record["previous"] = old_files if iteration % 2 else []
        assert stack.owner(None, record) == "absent"
        assert stack.owner(None, None) == "absent"
        assert stack.owner(dict(our_row), record) == "ours"
        if record["previous"]:
            assert stack.owner({**our_row, "ConfigFiles": ",".join(old_files)}, record) == "ours"
        assert stack.owner(dict(our_row), None) == "foreign"
        assert stack.owner({"Name": "observability", "Status": "-", "ConfigFiles": "/b.yml"}, record) == "foreign"
        # an empty ConfigFiles is ours against nothing (WR-observe-2: every
        # first up writes previous [], and the old join read it as ours)
        assert stack.owner({**our_row, "ConfigFiles": ""}, record) == "foreign"
        assert stack.owner({**our_row, "ConfigFiles": ""}, None) == "foreign"


def test_listing_grammar():
    """5.4: outside the grant a refusal — no JSON array, non-string fields,
    two ``observability`` rows."""
    stack.listing_of('[{"Name":"other","Status":"-","ConfigFiles":""}]')
    stack.listing_of("[]")
    for bad in ["not json", '{"Name":"x"}', '[{"Name":"observability"}]',
                '[{"Name":"observability","ConfigFiles":4}]',
                '[{"Name":"observability","Status":"-","ConfigFiles":"a"},{"Name":"observability","Status":"-","ConfigFiles":"b"}]']:
        with pytest.raises(stack.StackError) as excinfo:
            stack.listing_of(bad)
        assert excinfo.value.code == "ls_grammar"
    one = stack.listing_of('[{"Name":"observability","Status":"running","ConfigFiles":"a,b"}]')
    assert one["ConfigFiles"] == "a,b"


def test_record_shapes(tmp_path):
    """5.1 m: absent, not JSON and wrong shape all mean no record."""
    cfg = tmp_path
    assert stack.read_record(cfg) is None
    stack.record_path(cfg).parent.mkdir(parents=True, exist_ok=True)
    stack.record_path(cfg).write_text("{not json", encoding="utf-8")
    assert stack.read_record(cfg) is None
    stack.record_path(cfg).write_text("[1,2]", encoding="utf-8")
    assert stack.read_record(cfg) is None
    stack.record_path(cfg).write_text('{"config_files": []}', encoding="utf-8")
    assert stack.read_record(cfg) is None
    stack.record_path(cfg).write_text(
        json.dumps({"config_files": ["/a"], "previous": [], "written": DAY_STAMP}),
        encoding="utf-8",
    )
    record = stack.read_record(cfg)
    assert record["config_files"] == ["/a"]
    written = stack.write_record(cfg, ["/b"], record["config_files"])
    assert written["previous"] == ["/a"] and written["config_files"] == ["/b"]


def _settings(tmp_path, body: str):
    path = tmp_path / ".claude" / "settings.local.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


GOOD_SETTINGS = json.dumps({
    "permissions": {"allow": ["Bash(ls:*)"]},
    "env": {"EXISTING": "keep-me", "OTEL_METRICS_EXPORTER": "console"},
})


def test_telemetry_write_keeps_order_and_rest(tmp_path):
    """D12: a good file gains the five keys, keeps the rest and its order."""
    path = _settings(tmp_path, GOOD_SETTINGS)
    original = path.read_bytes()
    environ = {}
    _, changed, conflicts = stack.telemetry_edit(path, environ)
    # the file already holds OTEL_METRICS_EXPORTER at another value: M4, nothing written
    assert conflicts == [{"key": "OTEL_METRICS_EXPORTER", "found": "console"}]
    assert path.read_bytes() == original
    # --replace writes every key, keeps the rest and the key order
    _, changed, conflicts = stack.telemetry_edit(path, environ, replace=True)
    assert conflicts == []
    assert set(changed) == set(stack.TELEMETRY_KEYS)
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["permissions"] == {"allow": ["Bash(ls:*)"]}
    env = document["env"]
    assert list(env) == ["EXISTING", "OTEL_METRICS_EXPORTER", "CLAUDE_CODE_ENABLE_TELEMETRY",
                         "OTEL_LOGS_EXPORTER", "OTEL_EXPORTER_OTLP_PROTOCOL",
                         "OTEL_EXPORTER_OTLP_ENDPOINT"]
    assert env["OTEL_EXPORTER_OTLP_ENDPOINT"] == "http://localhost:4318"
    assert env["EXISTING"] == "keep-me"
    # a port variable names the endpoint (D12)
    _, changed2, _ = stack.telemetry_edit(path, {"VSDD_OBS_OTLP_HTTP_PORT": "9999"}, replace=True)
    assert "OTEL_EXPORTER_OTLP_ENDPOINT" in changed2
    env = json.loads(path.read_text(encoding="utf-8"))["env"]
    assert env["OTEL_EXPORTER_OTLP_ENDPOINT"] == "http://localhost:9999"


def test_telemetry_off_and_bytes_untouched(tmp_path):
    """M4's brother: --off removes the values we wrote, keeps a differing
    one; a file that needs no change keeps its bytes."""
    path = _settings(tmp_path, GOOD_SETTINGS)
    _, _, _ = stack.telemetry_edit(path, {}, replace=True)
    document = json.loads(path.read_text(encoding="utf-8"))
    document["env"]["OTEL_LOGS_EXPORTER"] = "somewhere-else"  # differs from ours now
    path.write_text(json.dumps(document, indent=2), encoding="utf-8")
    before = path.read_bytes()
    _, changed, conflicts = stack.telemetry_edit(path, {}, off=True)
    assert conflicts == []
    assert "OTEL_LOGS_EXPORTER" not in changed  # a differing value is kept
    assert set(changed) == set(stack.TELEMETRY_KEYS) - {"OTEL_LOGS_EXPORTER"}
    env = json.loads(path.read_text(encoding="utf-8"))["env"]
    assert env["OTEL_LOGS_EXPORTER"] == "somewhere-else"
    assert "OTEL_METRICS_EXPORTER" not in env
    # an env without any of the five: --off writes nothing
    untouched = _settings(tmp_path / "plain", json.dumps({"env": {"A": "1"}}))
    before = untouched.read_bytes()
    _, changed, _ = stack.telemetry_edit(untouched, {}, off=True)
    assert changed == [] and untouched.read_bytes() == before


def test_telemetry_refusals(tmp_path):
    """5.1 n: not JSON, not an object, a non-object env, a symlink — each a
    refusal and the file untouched."""
    environ = {}
    bodies = ["{not json", '"a string"', '[1, 2]']
    for body in bodies:
        path = _settings(tmp_path / body.replace(" ", "_").replace("[", "").replace('"', ''), body)
        before = path.read_bytes()
        with pytest.raises(stack.StackError) as excinfo:
            stack.telemetry_edit(path, environ)
        assert excinfo.value.code == "settings_invalid"
        assert path.read_bytes() == before
    path = _settings(tmp_path / "env_not_object", '{"env": "flat"}')
    with pytest.raises(stack.StackError):
        stack.telemetry_edit(path, environ)
    real = _settings(tmp_path / "real", "{}")
    link = tmp_path / "link-settings.json"
    link.symlink_to(real)
    with pytest.raises(stack.StackError) as excinfo:
        stack.telemetry_edit(link, environ)
    assert excinfo.value.code == "settings_invalid"
    assert stack.telemetry_values({})["CLAUDE_CODE_ENABLE_TELEMETRY"] == "1"


def test_port_variables(tmp_path):
    """5.1 g: a port variable not an integer 1 to 65535 is a refusal — and
    the digits must be plain ASCII, because compose interpolates the raw
    text: no ``4_318``, no space, no ``+``, no non-ASCII digits (WR-observe-3)."""
    assert stack.port_of({}, "VSDD_OBS_GRAFANA_PORT", 3000) == 3000
    assert stack.port_of({"VSDD_OBS_GRAFANA_PORT": ""}, "VSDD_OBS_GRAFANA_PORT", 3000) == 3000
    assert stack.port_of({"VSDD_OBS_GRAFANA_PORT": "8080"}, "VSDD_OBS_GRAFANA_PORT", 3000) == 8080
    for bad in ("0", "65536", "x", "3000.5", "4_318", " 4318", "+4318", "١٣٤٥٦", "123456"):
        with pytest.raises(stack.StackError) as excinfo:
            stack.port_of({"VSDD_OBS_GRAFANA_PORT": bad}, "VSDD_OBS_GRAFANA_PORT", 3000)
        assert excinfo.value.code == "port_invalid", bad
    # all five variables at once: each checked, each defaulted
    checked = stack.ports({})
    assert checked == {
        "VSDD_OBS_GRAFANA_PORT": 3000,
        "VSDD_OBS_LOKI_PORT": 3100,
        "VSDD_OBS_OTLP_HTTP_PORT": 4318,
        "VSDD_OBS_PROMETHEUS_PORT": 9090,
        "VSDD_OBS_RENDERER_PORT": 8081,
    }
    with pytest.raises(stack.StackError) as excinfo:
        stack.ports({"VSDD_OBS_LOKI_PORT": "abc"})
    assert excinfo.value.code == "port_invalid" and "VSDD_OBS_LOKI_PORT" in str(excinfo.value)


def test_clean_tmp_only_our_names(tmp_path):
    """5.3: a leftover temporary file of this package's shape goes, a stranger's stays."""
    obs_dir = tmp_path / "obs"
    obs_dir.mkdir()
    ours = obs_dir / ".docker-compose.override.yml.1234.ab12.tmp"
    ours.write_text("x", encoding="utf-8")
    stranger = obs_dir / ".docker-compose.override.yml.bak"
    stranger.write_text("keep", encoding="utf-8")
    registry_tmp = tmp_path / ".watched-factories.55.a1b2.tmp"
    registry_tmp.write_text("y", encoding="utf-8")
    stack.clean_tmp(tmp_path)
    assert not ours.exists() and not registry_tmp.exists()
    assert stranger.exists()


def test_lock_busy(tmp_path, monkeypatch):
    """5.2: a held lock gives ``busy``; the wait is 0.2 s in this test."""
    monkeypatch.setattr(stack, "_LOCK_WAIT", 0.2)
    import fcntl
    import os

    with stack.obs_lock(tmp_path):
        lock_fd = os.open(stack.lock_path(tmp_path), os.O_RDWR)
        try:
            with pytest.raises(stack.StackError) as excinfo:
                with stack.obs_lock(tmp_path):
                    pass
            assert excinfo.value.code == "busy"
        finally:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)
    # freed: acquirable again
    with stack.obs_lock(tmp_path):
        pass


def test_write_via_tmp_under_cfg(tmp_path):
    """Every write of the package goes through ``write_via_tmp``: here to
    prove the primitive lands whole outside a .factory tree."""
    target = tmp_path / "obs" / "stack.json"
    written = stack.write_record(tmp_path, ["/a"], [])
    assert written["config_files"] == ["/a"]
    assert json.loads(target.read_text(encoding="utf-8"))["config_files"] == ["/a"]
