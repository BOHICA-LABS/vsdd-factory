"""The survey's refusal (O-OPEN; plan widen/wave-4/origin-refusals.md 7,
``op``): the row ``shipped_script`` judged after ``usage``, through the real
``bin/vsdd``; the state directory compared before and after each refusal."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.unit import story_ready
from tests.unit.caller_markers import verdict, write

LAUNCHER = (
    Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"
)

STORY = "S-9.01"


def launcher(root, *args, key: str | None = None) -> tuple[int, dict, str]:
    """One whole ``bin/vsdd`` run — the person's route — with the rewritten
    command's key in the environment."""
    import os

    environ = {"HOME": str(Path(root).parent), "PATH": os.environ.get("PATH", "")}
    if key is not None:
        environ["VSDD_CALLER"] = key
    proc = subprocess.run(
        [str(LAUNCHER), "-C", str(root), *args],
        capture_output=True, text=True, env=environ, timeout=300,
    )
    data = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, data, proc.stderr


def surveyed(tmp_path):
    """A project whose story admits: the admitted twin every refusal is
    refused beside (wave-3 ORDER.md 6.4: the admitted case runs after)."""
    work = Path(tmp_path) / "proj"
    root = story_ready.make_project(work, story=STORY)
    rule_projects.set_kind(root, STORY, "feature")
    rule_projects.set_keys(root, "paths", source=["src/**"],
                           tests=["tests/**", "src/**/tests.rs"])
    return root


def snapshot(root: Path) -> dict:
    """The state directory, without the events the refusal alone writes."""
    state = {}
    base = Path(root) / ".factory"
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        relative = str(path.relative_to(root))
        if "/events/" in relative:
            continue
        state[relative] = path.read_bytes()
    return state


def origin_events(root: Path) -> list[dict]:
    from vsdd.events import events_dir_for

    directory = events_dir_for(root)
    found = []
    if directory is None or not directory.is_dir():
        return found
    for path in sorted(directory.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            event = json.loads(line)
            if event.get("type") == "origin.refused":
                found.append(event)
    return found


def test_shipped(tmp_path):
    """U1: the clerk step of a shipped run, the whole command ``vsdd survey
    story --subject S-9.01 --json`` — the run opens and the row is listed
    met."""
    root = surveyed(tmp_path)
    key = write(root, session_id=story_ready.SESSION)
    code, data, err = launcher(root, "survey", "story", "--subject", STORY, "--json",
                               key=key)
    assert code == 0, (err, data)
    assert data["ok"] is True, data
    assert data["run_id"], data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["shipped_script"]["met"] is True
    assert rows["shipped_script"]["detail"] == ""


@pytest.mark.origin_refused
def test_refused(tmp_path):
    """R1: ``survey`` from an inline run, from a file, a direct dispatch, the
    main session, a marker with no ``origin``, and with no marker at all —
    each exit 1, the rows listed, one event, nothing else written."""
    root = surveyed(tmp_path)
    cases = [
        ("inline", verdict("not_shipped", keys=[]), "not_shipped"),
        ("file", verdict("no_saved_copy", keys=["scriptPath"], workflow="story",
                         name="vsdd-factory:story"), "not_shipped"),
        ("direct", verdict("direct_dispatch"), "direct_dispatch"),
        ("main", verdict("main_session"), "main_session"),
        ("no_origin", None, "unjudged"),
    ]
    for name, origin, code_expected in cases:
        before = snapshot(root)
        events_before = len(origin_events(root))
        key = write(root, session_id=f"sess-op-{name}", origin=origin)
        code, data, err = launcher(root, "survey", "story", "--subject", STORY,
                                   "--json", key=key)
        assert code == 1, (name, code, err, data)
        assert data["ok"] is False, (name, data)
        assert data["run_id"] == "", (name, data)
        rows = {row["name"]: row for row in data["preconditions"]}
        assert rows["project_ready"]["met"] is True, (name, rows)
        assert rows["hooks_alive"]["met"] is True, (name, rows)
        row = rows["shipped_script"]
        assert row["met"] is False, (name, row)
        assert row["detail"].startswith(f"[origin/{code_expected}] "), (name, row)
        # The refusal names no run, takes no lock, writes but the event.
        assert snapshot(root) == before, name
        now = origin_events(root)
        assert len(now) == events_before + 1, (name, now)
        event = now[-1]
        assert event["check"] == "open", event
        assert event["code"] == code_expected, event
        assert event["command"] == "survey", event
        assert event["run"] == "", event
        # The error leads with the remedy: the tag, then the filled do.
        assert f"shipped_script: [origin/{code_expected}]" in data["error"], name
        # The real answer is a valid survey answer, not only this test's
        # hand-built object (plan 3.3: the 20 keys).
        from vsdd.schema import is_valid
        from vsdd.state.store import _registry, schema_of

        assert is_valid(data, schema_of("survey"), _registry()), name

    # With no marker at all: the hooks_alive row is unmet with the rest, the
    # event still written — under the terminal session's name (D36-7).
    before = snapshot(root)
    seen = len(origin_events(root))
    code, data, err = launcher(root, "survey", "story", "--subject", STORY, "--json")
    assert code == 1, (err, data)
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["hooks_alive"]["met"] is False
    assert rows["shipped_script"]["met"] is False
    assert rows["shipped_script"]["detail"].startswith("[origin/unjudged] ")
    assert snapshot(root) == before, "the no-marker refusal wrote state"
    events = origin_events(root)
    assert len(events) == seen + 1, events
    event = events[-1]
    assert event["check"] == "open", event
    assert event["code"] == "unjudged", event
    assert event["command"] == "survey", event
    assert "state" not in event, event
    assert event.get("session_id", "") == "terminal", event


@pytest.mark.origin_refused
def test_file_alike(tmp_path):
    """A copy and an edited copy of a shipped script are told alike: one
    ``detail``, the wording ``file``."""
    root = surveyed(tmp_path)
    copy = verdict("no_saved_copy", keys=["scriptPath"], workflow="story",
                   name="vsdd-factory:story")
    edited = verdict("not_shipped", keys=["scriptPath"], workflow="", name="")
    first = write(root, session_id="sess-copy", origin=copy)
    second = write(root, session_id="sess-edited", origin=edited)
    details = []
    for key in (first, second):
        code, data, err = launcher(root, "survey", "story", "--subject", STORY,
                                   "--json", key=key)
        assert code == 1, (err, data)
        rows = {row["name"]: row for row in data["preconditions"]}
        details.append(rows["shipped_script"]["detail"])
    assert details[0] == details[1]
    assert "[origin/not_shipped]" in details[0]


def test_could_run(tmp_path):
    """``check`` without ``origin`` lists no row — the route's could-run
    form keeps its answer; the survey's object is a valid survey answer."""
    from vsdd.cli.dispatch import empty_of
    from vsdd.schema import is_valid
    from vsdd.state import preconditions
    from vsdd.state.store import _registry, schema_of

    root = surveyed(tmp_path)
    rows = preconditions.check(root, "story", hooks_alive=True)
    assert "shipped_script" not in {row["name"] for row in rows}
    rows = preconditions.check(root, "story", hooks_alive=True, origin=None)
    names = [row["name"] for row in rows]
    assert names.index("hooks_alive") < names.index("shipped_script")
    answer = empty_of("survey")
    answer.update({
        "ok": False, "error": "shipped_script: x",
        "subject": STORY, "project_dir": str(root), "plugin_root": str(root),
        "preconditions": rows,
        "next": {"kind": "", "command": "", "args": {}},
    })
    assert is_valid(answer, schema_of("survey"), _registry())


@pytest.mark.origin_refused
def test_path_table(tmp_path):
    """3.3's second path, tested on ``judge`` directly (``--repo`` is not
    built at ``usage``): ``next.args.repo`` for ``api``, not for ``a b``."""
    import pytest

    from vsdd.state.surveys import FRAMES, Stop
    from vsdd.state.surveys import row_origin

    root = surveyed(tmp_path)
    frame = FRAMES["story"]

    class Ctx:
        pass

    def run_with(repo):
        ctx = Ctx()
        ctx.root = root
        ctx.frame = frame
        ctx.subject = STORY
        ctx.inv = type("Inv", (), {"caller_key": None})()
        ctx.args = type("Args", (), {"repo": repo})()
        ctx.output = {}
        ctx.module = None
        with pytest.raises(Stop) as stopinfo:
            row_origin.judge(ctx)
        return ctx.output, stopinfo.value

    for repo, expected in (("api", "api"), ("a b", None)):
        output, stop = run_with(repo)
        assert stop.code == 1
        nxt = output["next"]
        assert nxt == {
            "kind": "workflow", "command": "story",
            "args": {"subject": STORY, **({"repo": repo} if expected else {})},
        }, (repo, nxt)
        names = [row["name"] for row in output["preconditions"]]
        assert names == ["project_ready", "hooks_alive", "shipped_script"]
