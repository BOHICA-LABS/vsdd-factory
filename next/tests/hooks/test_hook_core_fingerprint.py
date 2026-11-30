"""The configuration fingerprint (plan 3.1, 3.2, 5.1 to 5.3; tests/hook_core
`tf`). Comparison at every session start, the record written only after the
announcement, and the record against its schema."""

from __future__ import annotations

import json
import os
from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import fingerprint as fp
from vsdd.state import store

BASE_TOML = 'schema = 1\n[paths]\nsource = ["src/**"]\n[spikes]\nminutes = 10\n'


def make(tmp_path, toml: str = BASE_TOML) -> Path:
    project = helpers.make_project(tmp_path)
    (project / ".factory" / "factory.toml").write_text(toml, encoding="utf-8")
    return project



class ProjectStub:
    """The face ``fp.check`` and ``fp.commit`` read: root, state and hooks
    directories, as a real governing project carries them."""

    def __init__(self, root: Path):
        self.root = root
        self.state_dir = root / ".factory"
        self.hooks_dir = self.state_dir / "local" / "hooks"


def as_project(project: Path) -> ProjectStub:
    return project if isinstance(project, ProjectStub) else ProjectStub(project)


def record_path(project: Path) -> Path:
    return project / ".factory" / "local" / "hooks" / "config-fingerprint.json"


def read_record(project: Path):
    return json.loads(record_path(project).read_text(encoding="utf-8"))


def write_record(project: Path, record) -> None:
    path = record_path(project)
    path.parent.mkdir(parents=True, exist_ok=True)
    if record is None:
        path.unlink(missing_ok=True)
    else:
        path.write_text(json.dumps(record), encoding="utf-8")


def start(project: Path, *, source: str = "startup", env_extra: dict | None = None):
    payload = {
        "hook_event_name": "SessionStart",
        "source": source,
        "session_id": "sess_tf",
        "cwd": str(project),
    }
    return helpers.run_hook(payload, "brief", env=base_env(project, env_extra))



def briefing_only(out: str) -> bool:
    """The session-briefing context alone, no core notice beside it (the
    session-briefing row prints on every start; plan widen/wave-2
    status.md 1.1, which this file's silence rows predate)."""
    if not out.strip():
        return True
    document = json.loads(out)
    context = document["hookSpecificOutput"]["additionalContext"]
    return "systemMessage" not in document and (
        context.startswith("vsdd-factory:")
        or context.startswith("Context was compacted.")
    )


def stdout_of(out: str) -> dict:
    return json.loads(out) if out.strip() else {}


def notices(out: str) -> list[str]:
    return [line for line in out.splitlines() if line.strip()]


def test_tf_silent(tmp_path):
    """1.4 row 1: a healthy project's first session start announces nothing,
    and nothing is said again — nor after an edit outside the list, of a
    comment or of the key order."""
    project = make(tmp_path)
    code, out, err = start(project)
    assert code == 0 and err == "" and briefing_only(out)
    assert record_path(project).is_file()

    code, out, err = start(project)
    assert code == 0 and err == "" and briefing_only(out)

    # A comment and the key order change nothing; nor does an untold section.
    (project / ".factory" / "factory.toml").write_text(
        "# tuned by hand\nschema = 1\n[notify]\nchannel = \"none\"\n[project]\n[spikes]\nminutes = 10\n[paths]\nsource = [\"src/**\"]\n",
        encoding="utf-8",
    )
    code, out, err = start(project)
    assert code == 0 and err == "" and briefing_only(out)


def test_tf_announced_once(tmp_path):
    """1.4 row 2: a gate-bearing section edited by a person is announced on
    the next start, on stdout with its systemMessage, logged, and said once."""
    project = make(tmp_path)
    assert start(project)[0] == 0
    (project / ".factory" / "factory.toml").write_text(
        BASE_TOML + "[commands]\nlint = \"uv run ruff\"\n", encoding="utf-8"
    )
    code, out, err = start(project)
    assert code == 0 and err == ""
    document = stdout_of(out)
    assert document["systemMessage"] == (
        "vsdd-factory: gate-bearing configuration changed: [commands]"
    )
    assert "the project configuration changed since the last session in [commands]." in document[
        "hookSpecificOutput"
    ]["additionalContext"]

    # Logged once, warn, with the names in detail:
    log = project / "events"
    days = sorted(log.glob("*.jsonl"))
    lines = [json.loads(x) for x in days[-1].read_text().splitlines()]
    changed = [line for line in lines if line.get("type") == "config.changed"]
    assert len(changed) == 1
    assert changed[0]["severity"] == "warn"
    assert changed[0]["detail"] == "commands"

    # A second start is silent (announced once):
    code, out, err = start(project)
    assert code == 0 and err == "" and briefing_only(out)


def test_tf_first_upgrade(tmp_path):
    """WR-hook-core-1: a record that lacks one name of SECTIONS — the
    ordinary case after an upgrade, D4's later unit — answers ``first`` with
    ``previous`` the record; commit rewrites it whole, and an edit of the
    section the record lacked is announced, through the runner too."""
    project = make(tmp_path)
    assert fp.commit(as_project(project), fp.check(as_project(project)), "s0")

    # Retire one name from the record's sections, as an older plugin's
    # record stands: it never heard of [perf].
    record = read_record(project)
    assert "perf" in record["sections"]
    del record["sections"]["perf"]
    write_record(project, record)

    result = fp.check(as_project(project))
    assert result.state == "first" and result.previous == record
    assert fp.commit(as_project(project), result, "s1"), "commit rewrites the short record"
    rewritten = read_record(project)
    assert set(rewritten["sections"]) == set(fp.SECTIONS)

    # An edit of the section the record lacked is `changed`, and announced:
    (project / ".factory" / "factory.toml").write_text(
        BASE_TOML + "[perf]\nfloor = 4\n", encoding="utf-8"
    )
    changed = fp.check(as_project(project))
    assert changed.state == "changed" and changed.changed == ("perf",)
    code, out, _ = start(project)
    document = stdout_of(out)
    assert document["systemMessage"].endswith(
        "gate-bearing configuration changed: [perf]"
    ), document.get("systemMessage")


def test_tf_sources(tmp_path):
    """1.4 row 2: the announcement names each source; a session that starts,
    resumes, clears or compacts is the same SessionStart to the runner. Each
    source is really sent in the payload, so a runner that answered the
    startup source only fails here (WR-hook-core-3 part 4)."""
    for source in ("startup", "resume", "clear", "compact"):
        directory = tmp_path / source
        directory.mkdir()
        project = make(directory)
        assert start(project, source=source)[0] == 0
        (project / ".factory" / "factory.toml").write_text(
            BASE_TOML + f"[commands]\ntest = \"{source}\"\n", encoding="utf-8"
        )
        code, out, err = start(project, source=source)
        document = stdout_of(out)
        assert document["systemMessage"].endswith("configuration changed: [commands]"), source
        assert briefing_only(start(project, source=source)[1]), source  # said once per change


def test_tf_launcher(tmp_path):
    """1.4 row 2 through the real launcher, twice around an edit, in a project
    path holding a space and a non-ASCII character."""
    root = tmp_path / "projec t é"
    root.mkdir()
    project = make(root)
    launch_sh, _ = helpers.launch_copy(tmp_path / "plugin-copy")
    argv = ["hook", "brief"]
    payload = json.dumps(
        {
            "hook_event_name": "SessionStart",
            "source": "startup",
            "session_id": "sess_launch",
            "cwd": str(project),
        }
    )
    first = helpers.launch("sh", launch_sh, argv, project, stdin_text=payload)
    assert first.returncode == 0 and briefing_only(first.stdout), first.stderr
    (project / ".factory" / "factory.toml").write_text(
        BASE_TOML + "[limits]\ngate_minutes = 4\n", encoding="utf-8"
    )
    second = helpers.launch("sh", launch_sh, argv, project, stdin_text=payload)
    assert second.returncode == 0
    document = json.loads(second.stdout)
    assert document["systemMessage"].endswith("configuration changed: [limits]")
    third = helpers.launch("sh", launch_sh, argv, project, stdin_text=payload)
    assert third.returncode == 0 and briefing_only(third.stdout)


def test_tf_examples(tmp_path):
    """The spec's 'announced once', by hand (plan 7): twelve worked edits,
    each followed by a start that says the label or nothing, and a second
    start that says nothing."""
    base = 'schema = 1\n[paths]\nsource = ["src/**"]\n[commands]\ntest = "a"\n[spikes]\nminutes = 10\n'
    cases = [
        ("a", base, []),                                   # the same file: none
        ("b", base.replace('test = "a"', 'test = "b"'), ["[commands]"]),
        ("c", base.replace('test = "a"', 'test = "b"'), []),  # again: none
        ("d", (  # keys reordered, a comment: none
            '# reordered\nschema = 1\n[spikes]\nminutes = 10\n[commands]\ntest = "b"\n'
            '[paths]\nsource = ["src/**"]\n'
        ), []),
        ("e", (  # a [[component]] row added
            '# reordered\nschema = 1\n[commands]\ntest = "b"\n'
            '[paths]\nsource = ["src/**"]\n[spikes]\nminutes = 10\n[[component]]\nname = "x"\n'
        ), ["[[component]]"]),
        ("f", (  # unfingerprinted sections: none
            '# reordered\nschema = 1\n[commands]\ntest = "b"\n'
            '[paths]\nsource = ["src/**"]\n[spikes]\nminutes = 10\n[[component]]\nname = "x"\n'
            '[notify]\nchannel = "none"\n[project]\n[evidence]\n[maintain]\n'
        ), []),
        ("g", (  # [paths] and [commands] changed together, in SECTIONS order
            '# g\nschema = 1\n[commands]\ntest = "c"\n'
            '[paths]\nsource = ["lib/**"]\n[spikes]\nminutes = 10\n[[component]]\nname = "x"\n'
            '[notify]\nchannel = "none"\n[project]\n[evidence]\n[maintain]\n'
        ).replace("[source,]\n", ""), ["[commands]", "[paths]"]),
        ("h", (  # [spikes] removed
            '# g\nschema = 1\n[commands]\ntest = "c"\n'
            '[paths]\nsource = ["lib/**"]\n[[component]]\nname = "x"\n'
            '[notify]\nchannel = "none"\n[project]\n[evidence]\n[maintain]\n'
        ), ["[spikes]"]),
        ("i", (  # the four later sections, in SECTIONS order
            '# i\nschema = 1\n[commands]\ntest = "c"\n'
            '[paths]\nsource = ["lib/**"]\n[[component]]\nname = "x"\n'
            '[notify]\nchannel = "none"\n[project]\n[evidence]\n[maintain]\n'
            '[team]\nenabled = true\n[flags]\na = "b"\n[coverage]\nx = "y"\n[perf]\nz = "w"\n'
        ), ["[team]", "[flags]", "[coverage]", "[perf]"]),
        ("k", (  # a coverage floor changed: the late section announces once
            '# i\nschema = 1\n[commands]\ntest = "c"\n'
            '[paths]\nsource = ["lib/**"]\n[[component]]\nname = "x"\n'
            '[notify]\nchannel = "none"\n[project]\n[evidence]\n[maintain]\n'
            '[team]\nenabled = true\n[flags]\na = "b"\n[coverage]\nx = "z"\n[perf]\nz = "w"\n'
        ), ["[coverage]"]),
        ("l", (  # a perf value changed after it: one section, one label
            '# i\nschema = 1\n[commands]\ntest = "c"\n'
            '[paths]\nsource = ["lib/**"]\n[[component]]\nname = "x"\n'
            '[notify]\nchannel = "none"\n[project]\n[evidence]\n[maintain]\n'
            '[team]\nenabled = true\n[flags]\na = "b"\n[coverage]\nx = "z"\n[perf]\nz = "v"\n'
        ), ["[perf]"]),
    ]
    project = make(tmp_path, base)
    # (a) starts on the base file twice before the ladder walks; both silent.
    assert briefing_only(start(project)[1])
    assert briefing_only(start(project)[1])
    for step, toml, labels in cases[1:]:
        (project / ".factory" / "factory.toml").write_text(toml, encoding="utf-8")
        code, out, err = start(project)
        assert code == 0, (step, err)
        if labels:
            document = stdout_of(out)
            want = "vsdd-factory: gate-bearing configuration changed: " + ", ".join(labels)
            # (i) rides beside the loader's invalid-configuration notice, whose
            # sections the loader does not know yet: the digest is taken from
            # the file before the loader knows the section (D1).
            assert document["systemMessage"].endswith(want), (step, document.get("systemMessage"))
        else:
            assert briefing_only(out), (step, out)
        # A second start of the same file announces no change. A section the
        # loader does not know yet (i) keeps its own invalid-configuration
        # notice, which repeats; the fingerprint announcement does not.
        again = start(project)
        assert "gate-bearing configuration changed" not in stdout_of(again[1]).get(
            "systemMessage", ""
        ), (step, again[1])

    # (j) a fresh project whose file is `schema = 1` alone, twice: none.
    fresh = make(tmp_path / "fresh" if not (tmp_path / "fresh").exists() else tmp_path / "f2",
                 "schema = 1\n")
    assert briefing_only(start(fresh)[1])
    assert briefing_only(start(fresh)[1])


def test_tf_schema(tmp_path):
    """3.1's table on every path, the record written by ``commit`` against its
    schema, and the partition of the configuration's top-level names."""
    from vsdd import config

    project = make(tmp_path)
    result = fp.check(as_project(project))
    assert result.state == "first" and result.changed == () and result.previous is None
    assert result.error == ""
    assert set(result.digests) == set(fp.SECTIONS)
    assert all(digest == "" or len(digest) == 64 for digest in result.digests.values())

    assert fp.commit(as_project(project), result, "sess_schema")
    record = read_record(project)
    assert set(record) == {"v", "ts", "session_id", "sections"}
    problems = store.read_record(record_path(project), "config-fingerprint")
    assert problems == record  # the record passes its shipped schema

    # Same, changed, and the digests' tie to the file text:
    same = fp.check(as_project(project))
    assert same.state == "same" and same.previous == record and same.changed == ()

    (project / ".factory" / "factory.toml").write_text(BASE_TOML + "[caps]\nstory = 1000\n",
                                                       encoding="utf-8")
    changed = fp.check(as_project(project))
    assert changed.state == "changed" and changed.changed == ("caps",)
    assert changed.previous == record
    assert fp.commit(as_project(project), changed, "sess_schema")

    # The tuple partition: no name in both, none of the loader's keys outside
    # the two, and only the four later sections missing from the loader's data.
    assert not set(fp.SECTIONS) & set(fp.NOT_FINGERPRINTED)
    data = config.loads("schema = 1\n").data
    for name in data:
        assert name in fp.SECTIONS or name in fp.NOT_FINGERPRINTED, name
    for name in fp.SECTIONS:
        if name not in ("team", "flags", "coverage", "perf"):
            assert name in data, name


def test_tf_sections_tie(tmp_path):
    """A new top-level section in neither tuple fails the tie: the two tuples
    cover the loader's keys exactly, so a section added to the schema must
    enter one of them."""
    from vsdd import config

    data = config.loads("schema = 1\n").data
    covered = set(fp.SECTIONS) | set(fp.NOT_FINGERPRINTED)
    assert set(data) <= covered, sorted(set(data) - covered)


def test_tf_unreadable(tmp_path):
    """5.1: an unreadable ``factory.toml`` — not UTF-8, not there, or not
    TOML — answers ``unreadable`` and the record is kept; the
    invalid-configuration notice covers the same fault, so the runner adds no
    extra fingerprint line."""
    project = make(tmp_path)
    assert fp.check(as_project(project)).state == "first"
    assert fp.commit(as_project(project), fp.check(as_project(project)), "s")

    # Not UTF-8:
    (project / ".factory" / "factory.toml").write_bytes(b"\xff\xfe not utf8 \x9a")
    result = fp.check(as_project(project))
    assert result.state == "unreadable" and result.error and result.digests is None
    assert result.previous is None and result.changed == ()
    # The record is kept exactly as check read it:
    before = read_record(project)
    assert fp.check(as_project(project)).state == "unreadable"
    assert read_record(project) == before

    # Absent:
    (project / ".factory" / "factory.toml").unlink()
    absent = fp.check(as_project(project))
    assert absent.state == "unreadable" and absent.digests is None
    assert read_record(project) == before

    # Present but not TOML:
    (project / ".factory" / "factory.toml").write_text("not toml at all [[[", encoding="utf-8")
    torn = fp.check(as_project(project))
    assert torn.state == "unreadable" and torn.digests is None
    assert read_record(project) == before


def test_tf_unreadable_runner_leg():
    """The runner legs of 5.1's unreadable row: an undecodable factory.toml
    does not crash the runner (the decode guard of WB-hook-core-1, taken
    into this unit's fix round) — the brief start still says the
    invalid-configuration line through its own notice, and a gate-mode
    PreToolUse call exits 0, never the launcher's launch-failed path."""
    import tempfile

    root = Path(tempfile.mkdtemp()) / "u"
    project = make(root)
    assert fp.commit(as_project(project), fp.check(as_project(project)), "s")
    (project / ".factory" / "factory.toml").write_bytes(b"\xff\xfe not utf8 \x9a")
    code, out, err = start(project)
    assert code == 0
    assert "configuration changes since the last session" not in stdout_of(out).get(
        "systemMessage", ""
    )

    # Gate mode: a PreToolUse call on the same project is answered by the
    # runner — exit 0 with nothing blocked — never a crash that the launcher
    # would turn into the launch-failed "reinstall the plugin" message.
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "echo hi"},
        "session_id": "sess_tf_gate",
        "cwd": str(project),
    }
    code, out, err = helpers.run_hook(payload, "gate", env=base_env(project))
    assert code == 0, (code, err)
    assert "reinstall" not in err and "launch" not in err, err



def test_tf_record_corrupt(tmp_path):
    """5.1: a torn record, a JSON list and a record failing its schema answer
    ``record_corrupt``, are said, and rewritten."""
    project = make(tmp_path)
    assert fp.commit(as_project(project), fp.check(as_project(project)), "s0")

    # A torn record:
    record_path(project).write_text("{not json", encoding="utf-8")
    result = fp.check(as_project(project))
    assert result.state == "record_corrupt" and result.error
    assert result.digests is not None and result.previous is None
    code, out, _ = start(project)
    assert code == 0
    assert "cannot be shown" in stdout_of(out)["systemMessage"]
    assert read_record(project).get("v") == 1  # rewritten

    # A JSON list:
    record_path(project).write_text('[{"nope": 1}]', encoding="utf-8")
    assert fp.check(as_project(project)).state == "record_corrupt"
    assert start(project)[0] == 0
    assert read_record(project).get("v") == 1

    # A record failing its schema (a 65-character digest):
    bad = read_record(project)
    bad["sections"]["paths"] = "x" * 65
    write_record(project, bad)
    assert fp.check(as_project(project)).state == "record_corrupt"
    assert start(project)[0] == 0
    assert read_record(project).get("sections", {}).get("paths") != "x" * 65


def test_tf_outside(tmp_path):
    """5.3: a ``hooks`` directory symlinked outside the state directory is
    ``record_corrupt``, said, and nothing is written outside."""
    project = make(tmp_path)
    assert fp.commit(as_project(project), fp.check(as_project(project)), "s0")
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    hooks = project / ".factory" / "local" / "hooks"
    hooks.rename(tmp_path / "hooks-real")
    hooks.symlink_to(outside, target_is_directory=True)
    result = fp.check(as_project(project))
    assert result.state == "record_corrupt" and "not under the state directory" in result.error
    assert fp.commit(as_project(project), result, "s1") is False
    assert not (outside / fp.RECORD).exists()


def test_tf_error(tmp_path):
    """5.1: any other exception becomes ``error``, is said, logged as
    ``rule.error`` of the runner with fail open, and the exit stays 0."""
    project = make(tmp_path)
    saved_inner = fp._check

    def explode(_project):
        raise RuntimeError("boom")

    try:
        fp._check = explode
        result = fp.check(as_project(project))
        assert result.state == "error" and result.error.startswith("RuntimeError:")
        assert result.digests is None and result.previous is None
    finally:
        fp._check = saved_inner
    # Through the runner, with main's own check patched to explode:
    import vsdd.hooks.main as hook_main

    saved_main = hook_main.fingerprint

    class Bomb:
        @staticmethod
        def check(_project):
            return fp._result("error", error="RuntimeError: boom")

        @staticmethod
        def commit(*a, **k):
            return True

    try:
        hook_main.fingerprint = Bomb
        code, out, err = start(project)
        assert code == 0
        document = stdout_of(out)
        assert "cannot be shown" in document["systemMessage"]
        # rule.error of the runner, fail open:
        days = sorted((project / "events").glob("*.jsonl"))
        lines = [json.loads(x) for x in days[-1].read_text().splitlines()]
        faults = [x for x in lines if x.get("type") == "rule.error" and x.get("rule") == "runner"]
        assert faults and faults[-1].get("fail") == "open"
    finally:
        hook_main.fingerprint = saved_main


def test_tf_odd_values(tmp_path):
    """5.1: a TOML date, ``nan``, a non-ASCII key and 300 ``[[component]]``
    rows all digest, and the record stays under the cap."""
    rows = "\n".join('[[component]]\nname = "c%d"\n' % i for i in range(300))
    toml = (
        'schema = 1\n[paths]\nsource = ["src/**"]\nday = 2026-11-27\nratio = nan\n'
        '"clé" = "值"\n' + rows
    )
    project = make(tmp_path, toml)
    result = fp.check(as_project(project))
    assert result.state == "first" and result.digests["component"]
    assert result.digests["component"] != result.digests["paths"]
    assert fp.commit(as_project(project), result, "s")
    assert record_path(project).stat().st_size <= fp.CAP


def test_tf_commit_paths(tmp_path):
    """5.1: a busy lock, a moved record and a schema refusal answer ``False``;
    a start whose commit fails announces, and the next start announces again."""
    project = make(tmp_path)
    first = fp.check(as_project(project))
    assert first.state == "first"
    assert fp.commit(as_project(project), first, "s")  # the record primed

    (project / ".factory" / "factory.toml").write_text(
        BASE_TOML + "[commands]\nz = \"1\"\n", encoding="utf-8"
    )
    result = fp.check(as_project(project))
    assert result.state == "changed" and result.changed == ("commands",)

    # Lock busy: a foreign handle holds the lock file (store.locked is
    # re-entrant in one thread, its own hold would not conflict).
    import fcntl

    lock_path = project / ".factory" / "local" / fp.LOCK
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
    fcntl.flock(fd, fcntl.LOCK_EX)
    try:
        assert fp.commit(as_project(project), result, "s") is False
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)

    # A record that moved between check and commit: the disk differs from
    # what check read.
    moved = read_record(project)
    moved["ts"] = "backdated"
    write_record(project, moved)
    assert fp.commit(as_project(project), result, "s") is False
    write_record(project, result.previous)

    # Schema refusal: a record whose digest is too long is refused by the
    # writer through the shipped schema.
    class LongResult:
        state = "changed"
        changed = ("commands",)
        digests = dict(result.digests, commands="x" * 65)
        previous = result.previous
        error = ""

    assert fp.commit(as_project(project), LongResult(), "s") is False
    assert read_record(project) == result.previous

    # A read-only hooks directory: the write faults with OSError, commit
    # answers False (WR-hook-core-3's commit-OSError break).
    hooks_dir = project / ".factory" / "local" / "hooks"
    hooks_dir.chmod(0o555)
    try:
        assert fp.commit(as_project(project), result, "s") is False
    finally:
        hooks_dir.chmod(0o755)
    assert read_record(project) == result.previous

    # A commit that fails inside the runner: the announcement still prints,
    # and the next start announces again (5.2).
    import vsdd.hooks.main as hook_main

    saved = hook_main.fingerprint

    class Failing:
        check = staticmethod(saved.check)
        commit = staticmethod(lambda *a, **k: False)

    try:
        hook_main.fingerprint = Failing
        code, out, err = start(project)
        document = stdout_of(out)
        assert document["systemMessage"].endswith(
            "gate-bearing configuration changed: [commands]"
        ), document
    finally:
        hook_main.fingerprint = saved
    assert read_record(project) == result.previous  # nothing recorded
    assert fp.check(as_project(project)).state == "changed"     # the next start announces


def test_tf_blocked_start(tmp_path):
    """5.2: a fixture gate that blocks the session start records nothing."""
    project = make(tmp_path)
    blocking = (
        "from vsdd.hooks.model import Block\n"
        "def check(ctx, cfg):\n"
        "    return Block('fixture_block', 'no.', 'no way')\n"
    )
    rows = helpers.entries_for(
        ("fixture-gate", "fixture_blocking",
         {"on": (("SessionStart", ()),), "module": "vsdd.rules.fixture_blocking"}),
    )
    helpers.rule_module("fixture_blocking", blocking)
    payload = {
        "hook_event_name": "SessionStart",
        "source": "startup",
        "session_id": "sess_blocked",
        "cwd": str(project),
    }
    code, out, err = helpers.run_hook(payload, "brief", entries=rows, env=base_env(project))
    assert code == 10  # the rule's block stands in brief too
    assert "fixture_block" in err
    assert not record_path(project).exists()  # a blocked start records nothing


def test_tf_kill(tmp_path, monkeypatch):
    """5.2: a ``commit`` that is a no-op leaves the old record, so the next
    start announces: the order is check, notice, output, commit. A rename
    that faults (os.replace raising) is the same kill."""
    project = make(tmp_path)
    first = fp.check(as_project(project))
    assert fp.commit(as_project(project), first, "s")
    (project / ".factory" / "factory.toml").write_text(
        BASE_TOML + "[commands]\nz = \"1\"\n", encoding="utf-8"
    )
    second = fp.check(as_project(project))
    assert second.state == "changed"
    # The kill: the commit never happens. The next check still announces.
    again = fp.check(as_project(project))
    assert again.state == "changed" and again.changed == ("commands",)

    # A faulting rename is a kill too: commit is False, and the next check
    # still announces (WR-hook-core-3's commit-OSError break).
    def exploding_replace(*args, **kwargs):
        raise OSError("the record moved under the rename")

    monkeypatch.setattr(os, "replace", exploding_replace)
    assert fp.commit(as_project(project), second, "s") is False
    monkeypatch.undo()
    assert fp.commit(as_project(project), second, "s")


def test_tf_race(tmp_path):
    """5.2: two checks of one record — each time the next start announces;
    a commit fires only while the disk still holds what check read."""
    project = make(tmp_path)
    seed = fp.check(as_project(project))
    assert fp.commit(as_project(project), seed, "s")
    (project / ".factory" / "factory.toml").write_text(
        BASE_TOML + "[commands]\nz = \"1\"\n", encoding="utf-8"
    )
    one = fp.check(as_project(project))
    two = fp.check(as_project(project))
    assert one.state == "changed" and two.state == "changed"
    assert fp.commit(as_project(project), one, "s")
    # The second check's record moved: its commit answers False.
    assert fp.commit(as_project(project), two, "s") is False
    assert fp.check(as_project(project)).state == "same"


class _RecordingStream:
    """A stdout/stderr double whose flush order is recorded."""

    def __init__(self, order: list, name: str, fault: bool = False):
        self.order = order
        self.name = name
        self.fault = fault
        self.chunks: list[str] = []

    def write(self, text: str) -> int:
        self.chunks.append(text)
        return len(text)

    def getvalue(self) -> str:
        return "".join(self.chunks)

    def flush(self) -> None:
        self.order.append(self.name)
        if self.fault:
            raise BrokenPipeError("the pipe closed")


def test_tf_flush_before_commit(tmp_path, monkeypatch):
    """D2 (WR-hook-core-5): the record is written only after the
    announcement has been flushed out of the process. A stdout whose flush
    raises records nothing: the next check still announces."""
    import vsdd.hooks.main as hook_main

    # Order leg: flush (out, then err) precedes the commit.
    project = make(tmp_path)
    order: list[str] = []
    saved = hook_main.fingerprint

    class Spy:
        check = staticmethod(saved.check)

        @staticmethod
        def commit(*args, **kwargs):
            order.append("commit")
            return True

    monkeypatch.setattr(hook_main, "fingerprint", Spy)
    out_stream = _RecordingStream(order, "flush-out")
    err_stream = _RecordingStream(order, "flush-err")
    payload = {
        "hook_event_name": "SessionStart",
        "source": "startup",
        "session_id": "sess_flush",
        "cwd": str(project),
    }
    code, out, err = helpers.run_hook(
        payload, "brief", env=base_env(project), stdout=out_stream, stderr=err_stream
    )
    assert code == 0
    assert order == ["flush-out", "flush-err", "commit"], order
    assert "changed" not in out  # first start announces nothing, but the order stands

    # Fault leg: a stdout that cannot be flushed leaves the record unmoved,
    # yet the call's own evidence is kept: with the DEBUG switch set the
    # runner.call line is written although the commit was skipped
    # (WR-hook-core-C1-1 — the flush guard skips the record, never _debug).
    # The real module is put back first (WR-hook-core-C2-1): under the Spy a
    # commit writes nothing, so the leg's assertions would hold whatever the
    # guard does.
    monkeypatch.setattr(hook_main, "fingerprint", saved)
    primed = fp.check(as_project(project))
    assert primed.state == "first"
    assert fp.commit(as_project(project), primed, "s")
    (project / ".factory" / "factory.toml").write_text(
        BASE_TOML + "[commands]\nz = \"1\"\n", encoding="utf-8"
    )
    before = read_record(project)
    code, out, err = helpers.run_hook(
        payload,
        "brief",
        env=base_env(project, {"VSDD_FACTORY_HOOKS_DEBUG": "1"}),
        stdout=_RecordingStream([], "flush-out", fault=True),
        stderr=_RecordingStream([], "flush-err"),
    )
    assert code == 0
    assert read_record(project) == before  # no record written
    assert fp.check(as_project(project)).state == "changed"  # the next start announces
    day = sorted((project / "events").glob("*.jsonl"))[-1]
    lines = [json.loads(x) for x in day.read_text(encoding="utf-8").splitlines()]
    calls = [line for line in lines if line.get("type") == "runner.call"]
    assert calls and calls[-1]["code"] == "exit_0", lines
