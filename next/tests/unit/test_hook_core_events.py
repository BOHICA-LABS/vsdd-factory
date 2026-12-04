"""The event log's public faces (plan 3.6, OBS-2; tests/hook_core `te`): the
directory tie, `days`, `read`, and the secret mask of `Ctx.log` (row 8)."""

from __future__ import annotations

import json
import urllib.parse
from datetime import date, datetime, timezone
from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd import events
from vsdd.events import EventLog


def _log(project: Path) -> EventLog:
    return EventLog(project / "events", "sess_te")


def test_te_dir_tie(tmp_path, monkeypatch):
    """`events.events_dir_of` equals `main._events_dir_of` and the directory
    `Ctx._event_log` writes into, with and without override and root."""
    from vsdd.hooks import main as hook_main
    from vsdd.hooks.model import Ctx

    project = tmp_path / "proj"
    (project / ".factory").mkdir(parents=True)
    env = base_env(project)
    monkeypatch.delenv("VSDD_EVENTS_DIR", raising=False)

    clean = {"HOME": env["HOME"]}
    # Without override:
    assert events.events_dir_of(clean, None) is None
    assert events.events_dir_of(clean, str(project)) == (
        project / ".factory" / "local" / "events"
    )
    assert events.events_dir_of(clean, "") is None  # an empty root is no root (WR-hook-core-15)
    # A None environment mapping is the no-override answer at the project root
    # (WR-hook-core-C1-1: the branch is reached by a test).
    assert events.events_dir_of(None, str(project)) == (
        project / ".factory" / "local" / "events"
    )
    assert events.events_dir_of(env, None) == project / "events"  # override wins
    assert events.events_dir_of(env, str(project)) == project / "events"
    assert hook_main.events_dir_of(env, None) == project / "events"
    assert hook_main.events_dir_of({}, str(project)) == (
        project / ".factory" / "local" / "events"
    )
    assert hook_main.events_dir_of(clean, None) is None
    ctx = Ctx({"hook_event_name": "SessionStart", "cwd": str(project)}, env, "gate", str(project))
    assert ctx._event_log().directory == events.events_dir_of(env, str(project))

    # With override:
    overridden = base_env(project, {"VSDD_EVENTS_DIR": str(project / "events")})
    assert events.events_dir_of(overridden, None) == project / "events"
    assert hook_main.events_dir_of(overridden, str(project)) == project / "events"
    ctx = Ctx(
        {"hook_event_name": "SessionStart", "cwd": str(project)}, overridden, "gate", str(project)
    )
    assert ctx._event_log().directory == project / "events"

    # os.environ's override is beside the point: the call logs by its own
    # environment, so a var the ambient shell holds but the call does not
    # cannot move the log (WR-hook-core-9).
    monkeypatch.setenv("VSDD_EVENTS_DIR", str(project / "ambient-override"))
    own = {"HOME": env["HOME"]}
    ctx = Ctx({"hook_event_name": "SessionStart", "cwd": str(project)}, own, "gate", str(project))
    assert ctx._event_log().directory == project / ".factory" / "local" / "events"


def test_te_days(tmp_path):
    """`days` lists the daily files ascending; a non-daily file (`notes.jsonl`,
    a stray text, a `.jsonl` whose stem is a bare ISO date without dashes, a
    sibling directory) is not a day (WR-hook-core-10); never raises."""
    log = _log(tmp_path)
    assert log.days() == []  # no directory

    log.log("rule.error", "error", rule="r", error="e")
    log.log("runner.slow", "warn", code="exit_0")
    assert log.days() == [datetime.now(timezone.utc).date()]

    (tmp_path / "events" / "notes.jsonl").write_text("stray\n", encoding="utf-8")
    (tmp_path / "events" / "2020-01-02.jsonl").write_text("{}\n", encoding="utf-8")
    # The three names of WR-hook-core-10: not a daily file, not a file, and
    # the basic ISO form the reader does not read back.
    (tmp_path / "events" / "2020-01-03.txt").write_text("stray\n", encoding="utf-8")
    (tmp_path / "events" / "2020-01-06").mkdir()
    (tmp_path / "events" / "20200104.jsonl").write_text("{}\n", encoding="utf-8")
    assert log.days() == [date(2020, 1, 2), datetime.now(timezone.utc).date()]
    assert log.read(date(2020, 1, 4)) == []  # the basic-ISO name is no day of ours


def test_te_read(tmp_path):
    """5.1: a non-UTF-8 byte, a torn line and a JSON list line are skipped;
    objects only come back; a missing day is `[]`; never raises."""
    log = _log(tmp_path)
    assert log.read() == []

    today = datetime.now(timezone.utc).date()
    log.log("rule.error", "error", rule="r", error="e")
    path = tmp_path / "events" / f"{today.isoformat()}.jsonl"
    text = path.read_text(encoding="utf-8")
    path.write_bytes(
        text.encode("utf-8")
        + b'\xff\xfe not utf8\n'
        + b'{"torn":\n'
        + b'[{"v": 1}]\n'
    )
    read = log.read(today)
    assert all(isinstance(item, dict) for item in read)
    # The well-formed line survives; the non-UTF-8 bytes, the torn line and
    # the JSON list line are skipped.
    assert len(read) == 1
    assert read[0]["type"] == "rule.error"
    assert log.read(date(2019, 1, 1)) == []


def _env_rule_source(kind: str) -> str:
    """A fixture rule of the named shape: a block, or an advise."""
    if kind == "block":
        return (
            "from vsdd.hooks.model import Block\n"
            "def check(ctx, cfg):\n"
            "    return Block('fixture_mask', 'the secret is judged', 'rotate it')\n"
        )
    return (
        "from vsdd.hooks.model import Advise\n"
        "def check(ctx, cfg):\n"
        "    return Advise('fixture_advise', 'mind the secret')\n"
    )


def _masked_commands(project, event_type: str) -> list[str]:
    """The `command` fields of one event type's lines in the newest day file."""
    day = sorted((project / "events").glob("*.jsonl"))[-1]
    return [
        json.loads(x).get("command", "")
        for x in day.read_text(encoding="utf-8").splitlines()
        if json.loads(x).get("type") == event_type
    ]


def test_te_masked(tmp_path):
    """1.4 row 8 and 5.1, over three calls (WR-hook-core-3): a block, an
    advise alone, and a pass whose event carries the command — no log line
    holds a secret value or its percent-encoded form, a value longer than the
    cut is masked whole (no fragment survives the 200-character window), and
    8 characters or more are masked while 7 are not."""
    helpers.rule_module("fixture_mask_block", _env_rule_source("block"))
    helpers.rule_module("fixture_mask_advise", _env_rule_source("advise"))
    blocking = helpers.entries_for(
        ("fixture-mask", "fixture_mask_block", {"module": "vsdd.rules.fixture_mask_block"}),
    )
    advising = helpers.entries_for(
        ("fixture-advise", "fixture_mask_advise", {"module": "vsdd.rules.fixture_mask_advise"}),
    )

    project = helpers.make_project(tmp_path)
    (project / ".factory" / "factory.toml").write_text(
        'schema = 1\n[hooks.rules.fixture-mask-would]\nstrength = "advise"\n',
        encoding="utf-8",
    )
    would = helpers.entries_for(
        ("fixture-mask-would", "fixture_mask_block", {"module": "vsdd.rules.fixture_mask_block"}),
    )
    secret = "a/b+c=d@e9-xyz"  # reserved characters: the encoded form differs
    encoded = urllib.parse.quote(secret, safe="")

    def run(project, entries):
        # The secret starts past character 190 of the command and runs past
        # 200: a cut taken before the mask would keep a fragment of it.
        prefix = "curl https://h/?e=" + encoded + "&p=" + "e" * 144 + "&k="
        command = prefix + secret
        assert command.index(secret) >= 190 and len(command) > 200
        payload = dict(helpers.payload("PreToolUse/bash-main.json"), cwd=str(project))
        payload["tool_input"] = {"command": command}
        return helpers.run_hook(
            payload, "gate", entries=entries,
            env=base_env(project, {"VSDD_TEST_API_KEY": secret}),
        )

    # Leg 1, the block: rule.block lines are read.
    code, out, err = run(project, blocking)
    assert code == 10 and out == ""
    for rendered in _masked_commands(project, "rule.block"):
        assert secret not in rendered, rendered
        assert encoded not in rendered, rendered
        assert "<redact" in rendered, rendered  # the marker (possibly cut) stands
        assert len(rendered) <= 200, rendered
        # No 8-character fragment of the secret survives anywhere:
        assert not any(secret[i : i + 8] in rendered for i in range(len(secret) - 7)), rendered

    # Leg 2, the advise alone: the call passes, and rule.advise is read.
    code, out, err = run(project, advising)
    assert code == 0, err
    for rendered in _masked_commands(project, "rule.advise"):
        assert secret not in rendered, rendered
        assert encoded not in rendered, rendered

    # Leg 3, the pass whose event carries the command: a Block at advise
    # strength relaxes to rule.would_block on an exit-0 call.
    code, out, err = run(project, would)
    assert code == 0, err
    assert "vsdd-factory advice" in out, out
    for rendered in _masked_commands(project, "rule.would_block"):
        assert secret not in rendered, rendered
        assert encoded not in rendered, rendered

    # The threshold: a 7-character value is kept, 8 and 9 masked. Each case
    # runs in its own project, so no earlier case's line is read back.
    for index, (value, wanted) in enumerate((("AbCdEf7", False), ("AbCdEfgh", True), ("AbCdEfghi", True))):
        case = helpers.make_project(tmp_path / f"case{index}") / "factory-project"
        command = f"curl https://h/?k={value}"
        payload = dict(helpers.payload("PreToolUse/bash-main.json"), cwd=str(case))
        payload["tool_input"] = {"command": command}
        code, out, err = helpers.run_hook(
            payload, "gate", entries=blocking,
            env=base_env(case, {"VSDD_TEST_API_KEY": value}),
        )
        assert code == 10
        rendered = _masked_commands(case, "rule.block")[-1]
        assert (value not in rendered) is wanted, (value, rendered)
        if not wanted:
            assert value in rendered


def test_te_masked_faults(tmp_path, monkeypatch):
    """WR-hook-core-2: the mask never fails open. A secret variable holding a
    lone surrogate, beside `VSDD_TEST_API_KEY`, is masked raw and
    percent-encoded, and a tuple field of `ctx.log` is walked; a fault while
    the mask is computed leaves every string field '<redacted>' — never the
    raw value."""
    rule = (
        "from vsdd.hooks.model import Block\n"
        "def check(ctx, cfg):\n"
        "    ctx.log('rule.advise', 'info',\n"
        "            bundle=('txt ' + ctx.env.get('VSDD_TEST_API_KEY', ''), 'tail'))\n"
        "    return Block('fixture_faults', 'judged the call', 'rotate both')\n"
    )
    helpers.rule_module("fixture_faults_src", rule)
    entries = helpers.entries_for(
        ("fixture-faults", "fixture_faults_src", {"module": "vsdd.rules.fixture_faults_src"}),
    )
    key_value = "S3cretValueOf8plus"
    surrogate = "abc\udcffdefgh"
    command = f"curl https://h/?s={surrogate}&k={key_value}"

    def call(project):
        payload = dict(helpers.payload("PreToolUse/bash-main.json"), cwd=str(project))
        payload["tool_input"] = {"command": command}
        return helpers.run_hook(
            payload, "gate", entries=entries,
            env=base_env(project, {"VSDD_TEST_API_KEY": key_value,
                                   "VSDD_SURROGATE_TOKEN": surrogate}),
        )

    project = helpers.make_project(tmp_path)
    code, out, err = call(project)
    assert code == 10 and err, err
    day = sorted((project / "events").glob("*.jsonl"))[-1]
    whole = day.read_text(encoding="utf-8", errors="replace")
    assert key_value not in whole, whole
    assert surrogate not in whole, whole
    assert "abc%FFdefgh" not in whole, whole  # the surrogate's escaped spelling
    bundles = [
        json.loads(x).get("bundle")
        for x in whole.splitlines()
        if json.loads(x).get("type") == "rule.advise"
    ]
    assert bundles, whole
    assert bundles[0] == ["txt <redacted>", "tail"], bundles  # a tuple field is walked

    # A fault while the mask is computed: every string field is masked
    # wholesale, and the raw values of the call are written nowhere.
    def broken(_env):
        raise RuntimeError("no mask for you")

    monkeypatch.setattr(events, "secret_values", broken)
    fault_project = helpers.make_project(tmp_path / "fault")
    code, out, err = call(fault_project)
    assert code == 10 and err, err
    day = sorted((fault_project / "events").glob("*.jsonl"))[-1]
    whole = day.read_text(encoding="utf-8")
    lines = [json.loads(x) for x in whole.splitlines()]
    assert any(line.get("type") == "rule.block" for line in lines)
    for line in lines:
        if line.get("type") == "rule.block":
            assert line.get("command") == "<redacted>", line
    # The wholesale mask reaches nested fields too, not only the fields that
    # are themselves strings (WR-hook-core-2's fault leg): the rule.advise
    # bundle is written all-'<redacted>' and the raw value nowhere.
    assert key_value not in whole, whole
    bundles = [
        json.loads(x).get("bundle")
        for x in whole.splitlines()
        if json.loads(x).get("type") == "rule.advise"
    ]
    assert bundles and bundles[0] == ["<redacted>", "<redacted>"], bundles


def test_te_redact_values_fault_masks_wholesale(monkeypatch):
    """WR-hook-core-2 part b: a fault of the walk answers the wholesale mask,
    never the raw value — a nested tuple, and a list nested past the
    interpreter's recursion limit, come back masked, and redact_values never
    raises."""
    secret = "S3cretValueOf8plus"

    def broken(_value, _secrets):
        raise RuntimeError("walk fault")

    monkeypatch.setattr(events, "_replace_values", broken)
    masked = events.redact_values({"x": (secret,), "y": {"z": [secret, 5, None]}}, [secret])
    assert masked == {"x": ("<redacted>",), "y": {"z": ["<redacted>", 5, None]}}

    # The same answer without a stub, from depth: the iterative walk of
    # _mask_all stands where the recursive one faults (1100 deep).
    monkeypatch.undo()
    deep = [secret]
    for _ in range(1100):
        deep = [deep]
    out = events.redact_values({"x": deep}, [secret])

    def strings_of(value):
        found = []
        stack = [value]
        while stack:
            item = stack.pop()
            if isinstance(item, str):
                found.append(item)
            elif isinstance(item, dict):
                stack.extend(list(item.keys()) + list(item.values()))
            elif isinstance(item, (list, tuple, set, frozenset)):
                stack.extend(item)
        return found

    assert set(strings_of(out)) == {"x", "<redacted>"}, sorted(strings_of(out))


def test_te_prune_warns_when_it_cannot_delete(tmp_path, monkeypatch):
    """WB-session-rules-2: a daily file that cannot be deleted is named in
    one warn event, so a stuck mount never trims `pruned` in silence."""
    log = _log(tmp_path)
    old = "2020-01-02"
    victim = tmp_path / "events" / f"{old}.jsonl"
    victim.parent.mkdir(parents=True, exist_ok=True)
    victim.write_text('{"v": 1}\n', encoding="utf-8")

    saved_unlink = Path.unlink

    def refusing_unlink(self, *args, **kwargs):
        if self == victim:
            raise OSError("stuck mount")
        return saved_unlink(self, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", refusing_unlink)
    removed = log.prune(retention_days=1)
    assert removed == []
    newest = sorted((tmp_path / "events").glob("*.jsonl"))[-1]
    lines = [json.loads(x) for x in newest.read_text().splitlines()]
    warns = [line for line in lines if line.get("type") == "prune.refused"]
    assert warns and warns[0]["severity"] == "warn"
    assert old in warns[0]["detail"]


def test_te_percent_encode_ties_to_urllib():
    """The shipped encoder is exactly urllib.parse.quote(s, safe=""); the
    standard function is kept out of the shipped module by the offline check."""
    import urllib.parse

    from vsdd.events import _percent_encode

    sample = "".join(chr(c) for c in range(0, 300) if not 0xD800 <= c <= 0xDFFF) + " Å 中 %"
    assert _percent_encode(sample) == urllib.parse.quote(sample, safe="")


def test_te_secret_values_folds_planted_names():
    """WR-rules-secrets-F2-1 (rules-secrets D4): the ``names`` fold of
    ``secret_values`` returns a planted name's value and its percent-encoded
    form beside the values of the environment's own secret variables, and a
    name absent from the environment adds nothing. The planted name carries
    no KEY/TOKEN/SECRET/PASSWORD/PASSWD/CREDENTIAL/AUTHORIZATION/COOKIE
    word, so the name-shaped loop returns nothing for it: only the fold
    does."""
    own = "s3cr3t value"
    planted = "st4ge wheel v3"
    env = {"DEPLOY_API_KEY": own, "DEPLOY_MARKER": planted, "PATH": "/usr/bin", "LOG": "x"}
    plain = events.secret_values(env)
    assert plain == [own, urllib.parse.quote(own, safe="")], plain
    folded = events.secret_values(env, names=["DEPLOY_MARKER"])
    assert folded == [
        own, urllib.parse.quote(own, safe=""),
        planted, urllib.parse.quote(planted, safe=""),
    ], folded
    # a name absent from the environment adds nothing to the fold
    assert events.secret_values(env, names=["DEPLOY_MARKER", "NOT_SET_ANYWHERE"]) == folded


def test_te_mask_walks_sets_and_cycles(monkeypatch):
    """WR-hook-core-C2-2: the mask's set branches are reached and pinned.
    `_replace_values` walks a set field and a frozenset field of a mapping;
    `mask_all` — entered through `redact_values` with its walk broken —
    reshapes a set and a frozenset as their own kind with every string
    masked; and its `seen` test makes a cyclic value come back instead of
    looping, its back edge the marker and not the raw node
    (widen-hook-core-r3-C1-2). Breaks: mask_all rebuilding a frozenset as a
    set, a back edge kept the original node, or the frozenset branch of
    `_replace_values` dropped — each fails here."""
    import signal

    secret = "S3cretValueOf8plus"

    # The set and frozenset branches of the walk: a set or frozenset field is
    # masked leaf by leaf, the field's own kind kept.
    assert events.redact_values({"s": {secret, "plain"}}, [secret]) == {
        "s": {"<redacted>", "plain"}
    }
    assert events.redact_values({"f": frozenset({secret})}, [secret]) == {
        "f": frozenset({"<redacted>"})
    }

    # The set and frozenset branches of the wholesale mask, reached with the
    # walk broken (the fault path of Ctx.log's no-secrets leg).
    def broken(_value, _secrets):
        raise RuntimeError("walk fault")

    monkeypatch.setattr(events, "_replace_values", broken)
    # every string leaf is masked, a non-string leaf passes, and the kind is
    # the value's own — a frozenset comes back a frozenset, not a set:
    assert events.redact_values({secret, "plain"}, [secret]) == {"<redacted>"}
    whole_masked = events.redact_values(frozenset({secret, 42}), [secret])
    assert type(whole_masked) is frozenset, type(whole_masked)
    assert whole_masked == frozenset({"<redacted>", 42})

    # The `seen` test: a value that contains itself comes back instead of
    # looping, and the back edge lands on the marker — the raw secret is
    # reachable through no path of the masked value.
    monkeypatch.undo()
    saved_handler = signal.getsignal(signal.SIGALRM)

    def ring(_signum, _frame):
        raise TimeoutError("the wholesale mask looped")

    signal.signal(signal.SIGALRM, ring)
    signal.alarm(5)
    try:
        cyclic = [secret]
        cyclic.append(cyclic)
        masked = events.mask_all(cyclic)
        assert masked[0] == "<redacted>"
        assert masked[1] == "<redacted>", masked
        assert secret not in repr(masked)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, saved_handler)


def test_te_mask_shared_containers_keep_their_kind():
    """widen-hook-core-r3-C2-1: the rebuild is post-order, so a container
    two paths share without a cycle keeps its own kind on every path — only
    a cycle's back edge carries the marker. Differential: mask_all against a
    plain recursive reference mask over acyclic values with shared nodes
    (lists, dicts, tuples, a set of tuples, a frozenset), the finding's
    shared case stated, and no recursion in the product (a value nested past
    the recursion limit comes back). Break: the pre-order rebuild of the
    earlier round, and the shared case comes back with the marker string
    where the inner container stood."""
    import sys

    secret = "S3cretValueOf8plus"

    def reference(value):
        """The plain recursive reference mask: every str leaf to the marker,
        each container rebuilt as its own kind, dict keys kept."""
        if isinstance(value, str):
            return "<redacted>"
        if isinstance(value, dict):
            return {key: reference(item) for key, item in value.items()}
        if isinstance(value, list):
            return [reference(item) for item in value]
        if isinstance(value, tuple):
            return tuple(reference(item) for item in value)
        if isinstance(value, frozenset):
            return frozenset(reference(item) for item in value)
        if isinstance(value, set):
            return {reference(item) for item in value}
        return value

    shared_list = [secret, "plain", 7]
    shared_dict = {"deep": secret}
    shared_tuple = (secret, "plain")
    shared_set = {(secret, "plain")}  # a set of tuples
    shared_frozenset = frozenset({("plain", secret)})
    deep = [secret]
    for _ in range(50):  # the same containers behind many paths
        deep = [deep, shared_list, shared_dict]
    sample = {
        "shared list twice": [shared_list, shared_list],
        "shared across kinds": {
            "a": [shared_tuple, shared_list],
            "b": (shared_frozenset, shared_set),
            "c": {"inner": shared_dict, "n": 42},
        },
        "the finding's case": [[shared_list], [shared_list]],
        "deep with shares": deep,
    }
    assert events.mask_all(sample) == reference(sample)

    # the shared case, stated: two paths reach one list, and each keeps the
    # list's kind with the secret masked — no marker string where the
    # container stood
    shared = [secret]
    got = events.mask_all({"x": [[shared], [shared]]})
    assert got == {"x": [[reference(shared)], [reference(shared)]]}
    assert secret not in repr(got)

    # no recursion in the product: a tower far past the recursion limit is
    # walked and rebuilt, every string leaf masked
    tower = [secret]
    for _ in range(sys.getrecursionlimit() + 500):
        tower = [tower]
    masked = events.mask_all(tower)
    while isinstance(masked, list) and masked and isinstance(masked[0], list):
        masked = masked[0]
    assert masked == ["<redacted>"]


def test_te_model_imports_no_underscore_name_of_events():
    """WR-hook-core-C2-3 (UNIT-TEMPLATE [K8]): model.py calls events only
    through public names — no `_events._<name>` of another module. Break:
    a call of `_events._mask_all` in hooks/model.py fails here."""
    package = helpers.NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd"
    source = (package / "hooks" / "model.py").read_text(encoding="utf-8")
    assert "_events._" not in source, [
        line for line in source.splitlines() if "_events._" in line
    ]



