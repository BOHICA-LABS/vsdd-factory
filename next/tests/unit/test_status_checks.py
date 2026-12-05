"""The core checks of the status section (plan widen/wave-2/status.md 3.3,
5.1). tc."""

from __future__ import annotations

import json
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fresh_repo import repo  # noqa: E402
from vsdd.state import status_checks  # noqa: E402


def _mounted(tmp_path, name="proj"):
    root = repo(tmp_path, name)
    from _repo import run_init

    run_init(root, "init")
    return root


def _obj(condition="ready"):
    return {"condition": condition, "problems": [], "locks": [], "cycle": {}}


def test_clean_project_is_silent(tmp_path):
    root = _mounted(tmp_path)
    obj = _obj()
    problems = status_checks.checks(root, obj, None)
    # a clean mounted project raises no check at all
    codes = [problem["code"] for problem in problems]
    assert not [c for c in codes if c != "unpushed_state"], codes


def test_mount_check_is_silent_the_object_carries_the_problem(tmp_path):
    """The object already carries ``mount_broken`` from the one home
    ``_mount_problem``; the check does not add it a second time (finding
    WR-status-4). The command path is ordinary use."""
    root = _mounted(tmp_path)
    problems = status_checks.checks(root, _obj(condition="partial"), None)
    assert problems == []
    assert status_checks.checks(root, _obj(condition="ready"), None) == []


def test_records_check_names_a_corrupt_closure(tmp_path):
    root = _mounted(tmp_path)
    cycle_dir = root / ".factory" / "cycles" / "product-1"
    cycle_dir.mkdir(parents=True, exist_ok=True)
    (cycle_dir / "cycle.json").write_text("{ nope", encoding="utf-8")
    problems = status_checks.checks(root, _obj(), None)
    codes = [p["code"] for p in problems]
    assert "records_corrupt" in codes


def test_commands_check_ties_to_route_row_13(tmp_path):
    root = _mounted(tmp_path)
    from .state_fixtures import approve_spec, open_cycle
    from vsdd.state.route import next_step

    open_cycle(root)
    approve_spec(root)
    unset = [p for p in status_checks.checks(root, _obj(), None) if p["code"] == "commands_unset"]
    route_here = next_step(root)
    # the tie: route row 13 answers only when commands_unset does, for the
    # gate keys test and test_report
    row_13 = (
        route_here["kind"] == "human"
        and "lines to add to factory.toml" in route_here["args"]["reason"]
    )
    assert bool(unset) == row_13
    assert unset, "with the specification approved and no [commands], both answer"
    # and once the commands are set, both go quiet — the keys set in the
    # table the configuration already holds, so the file stays valid TOML,
    # and the approval is renewed over the changed specification set
    config = root / ".factory" / "factory.toml"
    text = config.read_text(encoding="utf-8")
    assert 'test = ""' in text and 'test_report = ""' in text
    config.write_text(
        text.replace('test = ""', 'test = "true"')
        .replace('test_report = ""', 'test_report = "r.xml"'),
        encoding="utf-8")
    approve_spec(root)
    again = [p for p in status_checks.checks(root, _obj(), None) if p["code"] == "commands_unset"]
    assert not again
    route_now = next_step(root)
    assert "lines to add to factory.toml" not in route_now["args"].get("reason", "")
    # a recovered non-gate key such as lint is unset while the gate keys are
    # set: commands_unset names lint, and route row 13 is silent
    path = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "[commands]\nlint = \"uv run --no-project python tools/lint_check.py\"\n",
        encoding="utf-8")
    approve_spec(root)
    lint_unset = [p for p in status_checks.checks(root, _obj(), None)
                  if p["code"] == "commands_unset"]
    assert lint_unset and "lint" in lint_unset[0]["text"], lint_unset
    route_lint = next_step(root)
    assert "lines to add to factory.toml" not in route_lint["args"].get("reason", "")


def test_counts_check_warns_at_forty(tmp_path, monkeypatch):
    """The bound is the registry's deferred-item ``max_files`` row, and the
    warning is strict ``>`` like ``register_limit``: 41 entries warn, 40 do
    not (finding WR-status-6)."""
    root = _mounted(tmp_path)
    import vsdd.state.registers as registers
    from vsdd.state.artifacts import registry

    limit = registry().kinds["deferred-item"].max_files
    assert limit == 40, "the registry row is the one home of the bound"
    monkeypatch.setattr(
        registers, "defer_list", lambda _root, *a, **k: {"entries": [{"id": i} for i in range(limit + 1)]}
    )
    problems = status_checks.checks(root, _obj(), None)
    assert [p["code"] for p in problems if p["code"] == "deferred_many"] != []
    monkeypatch.setattr(
        registers, "defer_list", lambda _root, *a, **k: {"entries": [{"id": i} for i in range(limit)]}
    )
    problems = status_checks.checks(root, _obj(), None)
    assert [p for p in problems if p["code"] == "deferred_many"] == []


def test_blind_check_answers_check_failed(tmp_path, monkeypatch):
    root = _mounted(tmp_path)

    def broken(_root, _obj, _inv):
        raise RuntimeError("blind")

    monkeypatch.setattr(status_checks, "_check_lock", broken)
    problems = status_checks.checks(root, _obj(), None)
    assert [p["code"] for p in problems] == ["check_failed"]
    assert "the lock check could not run" in problems[0]["text"]


def test_hub_layout_answers_hub_unchecked(tmp_path):
    root = _mounted(tmp_path)
    config = root / ".factory" / "factory.toml"
    text_toml = config.read_text(encoding="utf-8")
    assert 'layout = "single"' in text_toml
    config.write_text(text_toml.replace('layout = "single"', 'layout = "hub"'), encoding="utf-8")
    problems = status_checks.checks(root, _obj(), None)
    # the built answer (hub-state built the hub section): no unchecked hub
    # is named here, the hub's own section carries its members
    assert [p["code"] for p in problems if p["code"] == "hub_unchecked"] == []


# ---------------------------------------------------------- tc::rows (caps) --

def _write_state_file(root, rel, text):
    path = root / ".factory" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_caps_check_reads_kinds_and_counts_waivers(tmp_path):
    """tc::caps: a ``[caps]`` row names a kind; the kind's files are found
    through the registry, a raised cap that is exceeded is ``cap_raised``,
    and the files waived past their kind's default cap are counted
    (finding WR-status-6)."""
    root = _mounted(tmp_path)
    from _repo import set_keys
    from vsdd.state.artifacts import registry

    default = registry().kinds["deferred-item"].max_bytes
    size = default + 900  # over the kind's default cap, whatever it is
    _write_state_file(root, "deferred/big-note.md", "x" * size)
    raised_cap = min(default // 2, 100) or 1  # a raised cap is at most twice the default
    set_keys(root, "caps", **{"deferred-item": raised_cap})
    problems = status_checks.checks(root, _obj(), None)
    raised = [p for p in problems if p["code"] == "cap_raised"]
    assert raised and f"deferred/big-note.md is {size} bytes" in raised[0]["text"]
    # waived: the same file rides the waiver, and the waiver is counted
    set_keys(root, "caps", waived=["deferred/big-note.md"])
    problems = status_checks.checks(root, _obj(), None)
    waived = [p for p in problems if p["code"] == "cap_waived"]
    assert waived and "1 file(s)" in waived[0]["text"], problems
    assert not [p for p in problems if p["code"] == "cap_raised"]


def test_caps_check_is_silent_without_caps(tmp_path):
    root = _mounted(tmp_path)
    _write_state_file(root, "deferred/big-note.md", "x" * 9000)
    assert status_checks.checks(root, _obj(), None) is not None
    problems = [p for p in status_checks.checks(root, _obj(), None) if "cap" in p["code"]]
    assert problems == []


# ---------------------------------------------------- tc::rows (git faults) --

def test_uncommitted_and_unpushed_faults_are_never_clean(tmp_path, monkeypatch):
    """tc::rows: a git fault is a loud check, never a clean answer; only a
    missing upstream is silent (finding WR-status-6). The fake git answers
    what ``check`` asks — empty without it, a fault with it — so a check
    passing ``check=False`` goes quiet and fails this test, and every
    measuring call carries the bound of seconds."""
    root = _mounted(tmp_path)
    import vsdd.state.gitrun as gitrun
    from vsdd.state.status_checks import CHECK_SECONDS

    calls: list[tuple[tuple, dict]] = []

    def fake_git(cwd, *args, **kwargs):
        calls.append((args, kwargs))
        if kwargs.get("check"):
            raise gitrun.GitError("fatal: not a git repository", 128, "fatal: not a git repository")
        return ""

    monkeypatch.setattr(gitrun, "git", fake_git)
    problems = status_checks.checks(root, _obj(), None)
    named = [p["text"] for p in problems if p["code"] == "check_failed"]
    assert any("uncommitted" in text for text in named), named
    assert any("unpushed" in text for text in named), named
    # both checks measure under the check's bound of seconds, bounded
    measuring = [
        kwargs for args, kwargs in calls
        if kwargs.get("check") and ("--porcelain" in args or "rev-list" in args)
    ]
    assert len(measuring) == 2, calls
    assert all(kwargs.get("timeout") == CHECK_SECONDS for kwargs in measuring)


def test_jobs_check_names_records_by_their_key(tmp_path):
    """Jobs records have a ``key``, not an ``id`` (finding WR-status-6)."""
    root = _mounted(tmp_path)
    store = root / ".factory" / "local" / "jobs"
    store.mkdir(parents=True, exist_ok=True)
    record = {
        "kind": "job",
        "key": "0123456789abcdef",
        "state": "running",
        "workflow": "wave",
        "subject": "W-01",
    }
    (store / "0123456789abcdef.json").write_text(json.dumps(record), encoding="utf-8")
    problems = status_checks.checks(root, _obj(), None)
    named = [p for p in problems if p["code"] == "jobs_running"]
    assert named and "0123456789abcdef" in named[0]["text"], problems
