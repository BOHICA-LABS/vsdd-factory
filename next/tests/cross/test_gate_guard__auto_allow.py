"""The cross test of ``gate-guard``'s promise to ``auto-allow`` (wave-1
ORDER.md P12): the real ``vsdd.rules.gate_guard`` grants the ``vsdd`` calls,
knows the plugin's root and name, and reads what the grammar reads. It runs
when ``auto-allow`` is stacked above ``gate-guard``. The ``vsdd`` rows are
measured with ``AA.check`` — the runner allows an agent's marked ``vsdd``
call on its own, so a runner decision alone proves nothing (WR-8, part 5) —
and the main-session decisions come from the runner. No test writes under
the shipped plugin tree (WR-9)."""

from __future__ import annotations

import pytest

from tests.hooks import runner_helpers as helpers
from vsdd.hooks.model import Ctx, RuleConfig
from vsdd.hooks.registry import RULES


def _entries(*rule_ids):
    """This unit's row and the named rows, each matched exactly (WR-8, part
    1) — a rule whose unit has not landed skips the test."""
    rows = []
    for rid in ("auto-allow", *rule_ids):
        found = next((row for row in RULES if row.id == rid), None)
        if found is None:
            pytest.skip(f"the {rid} row lands with its unit")
        rows.append(found)
    return tuple(rows)


@pytest.fixture()
def entries():
    return _entries("gate-guard")


def _root(ready):
    return ready[0].PLUGIN_ROOT


def _scope(ready, scope):
    """A case project of ``scope``: the scope line of its configuration
    rewritten (the fixtures of the rows tests wrote ``off``)."""
    _gate_guard, _tmp, root, worktree = ready
    config = root / ".factory" / "factory.toml"
    body = config.read_text(encoding="utf-8")
    marker = "scope = "
    at = body.find(marker)
    if at >= 0:
        end = body.find("\n", at)
        body = body[:at] + f"scope = \"{scope}\"" + body[end:]
        config.write_text(body, encoding="utf-8")
    return root, worktree


def _run(root, worktree, command, tool="Bash", caller="vsdd-factory:implementer"):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess-cross",
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": (
            {"command": command} if tool == "Bash" else
            {"name": "vsdd-factory:story", "args": "S-1.02"} if tool == "Workflow" else
            {"file_path": command}
        ),
    }
    if caller:
        payload["agent_type"] = caller
        payload["agent_id"] = "cross"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    return helpers.run_hook(
        payload, "gate", entries=_entries("gate-guard"),
        env={"VSDD_FACTORY_ROOT": str(root),
             "VSDD_EVENTS_DIR": str(root / ".factory" / "events")},
    )


def _check_ctx(root, command, caller="vsdd-factory:implementer"):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "s",
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": {"command": command},
    }
    if caller:
        payload["agent_type"] = caller
        payload["agent_id"] = "cross"
    return Ctx(payload, {"VSDD_FACTORY_ROOT": str(root)}, "gate", str(root))


def test_vsdd_agent_granted(ready):
    """The implementer's granted ``vsdd`` call: the rule's permit stands
    beside the runner's marker rewrite — measured with ``AA.check``, which
    the runner's own decision cannot replace."""
    gate_guard, _tmp, root, _worktree = ready
    from vsdd.rules import auto_allow

    permit = auto_allow.check(
        _check_ctx(root, "vsdd -C '{}' gate green --story S-1.02".format(root)),
        RuleConfig(options={"scope": "off"}),
    )
    assert permit is not None
    assert permit.reason == "auto-allow (off): vsdd"
    assert gate_guard.PLUGIN_NAME == "vsdd-factory"


def test_vsdd_survey_gets_no_permit(ready):
    """A subcommand the caller's row does not grant: no auto-allow permit —
    the decision, if any, is the runner's marker rewrite alone."""
    _gate_guard, _tmp, root, _worktree = ready
    from vsdd.rules import auto_allow

    permit = auto_allow.check(
        _check_ctx(root, "vsdd survey story"), RuleConfig(options={"scope": "off"})
    )
    assert permit is None


def test_vsdd_main_reads(ready, entries):
    """The main session's read-only ``vsdd`` call is permitted: the allow is
    the measure, because the runner asks when no permit stands. The reason
    need not name this rule — for a ``vsdd`` call the runner answers with its
    own caller-marker wording when it allows (WR-C1-1)."""
    _gate_guard, _tmp, root, _worktree = ready
    code, out, err = _run(root, _root(ready), "vsdd status", caller="")
    assert code == 0, err
    assert '"permissionDecision": "allow"' in out, out


def test_vsdd_note_asks_at_off(ready, entries):
    """The main session's state-changing ``vsdd`` call asks at ``off``: no
    permit, and the runner's own ask decision."""
    _gate_guard, _tmp, root, _worktree = ready
    code, out, err = _run(root, _root(ready), "vsdd note x", caller="")
    assert code == 0, err
    assert '"permissionDecision": "ask"' in out, out
    assert "auto-allow" not in out, out


def test_vsdd_decide_person_only_refused(ready, entries):
    """A person-only subcommand: the real gate refuses it for every caller,
    the main session's model included, so this rule gives no permit at any
    scope and nothing asks — the runner answers with gate-guard's block
    (SP/rules/gate-guard.md, promise P12: the permit stands only on
    ``granted``). Measured with ``AA.check`` first, as the header asks for
    every ``vsdd`` row."""
    root, _worktree = _scope(ready, "core")
    from vsdd.rules import auto_allow

    for scope in ("off", "core", "extended"):
        permit = auto_allow.check(
            _check_ctx(root, "vsdd decide x", caller=""),
            RuleConfig(options={"scope": scope}),
        )
        assert permit is None, scope
    code, out, err = _run(root, _root(ready), "vsdd decide x", caller="")
    assert code == 10, err
    assert "gate-guard/person_only" in err, err
    assert '"permissionDecision": "allow"' not in out, out
    assert "auto-allow" not in out, out
    _scope(ready, "off")


def test_quoted_dollar_word(ready, entries):
    """A ``vsdd`` call with a quoted ``$`` word is outside the grammar for
    both readers: no permit, no marker rewrite, silent runner."""
    _gate_guard, _tmp, root, _worktree = ready
    code, out, err = _run(root, _root(ready), "vsdd note 'a$b'", caller="")
    assert code == 0, err
    assert "auto-allow" not in out, out


def test_plugin_read(ready, entries):
    """A ``Read`` under the plugin's own ``methods/``: the permit stands with
    the real gate-guard's PLUGIN_ROOT."""
    _gate_guard, _tmp, root, _worktree = ready
    code, out, err = _run(
        root, _root(ready), str(_root(ready) / "methods" / "tdd.md"), tool="Read"
    )
    assert code == 0, err
    assert '"permissionDecision": "allow"' in out, out


def test_workflow_named(ready, entries):
    """A named workflow start by the main session: permitted when the real
    plugin ships the workflow file — which no test writes (WR-9)."""
    _gate_guard, _tmp, root, _worktree = ready
    root, _worktree = _scope(ready, "core")
    code, out, err = _run(
        root, _root(ready), "", tool="Workflow", caller=""
    )
    assert code == 0, err
    if not (_root(ready) / "workflows" / "story.js").exists():
        pytest.skip("the story workflow lands with the story-workflow unit")
    assert '"permissionDecision": "allow"' in out, out
    assert "auto-allow (core): workflow" in out, out


def _porcelain():
    """The porcelain listing of ``next/plugins`` with the sha256 of every
    file it lists — ``--untracked-files=all``, so no directory collapses, and
    a deleted file counts as absent. The listing alone misses a rewrite of a
    file that is already modified and a new file in an already-untracked
    directory (WR-auto-allow-C2-2)."""
    import hashlib
    import subprocess
    from pathlib import Path

    repo = Path(__file__).resolve().parents[3]
    done = subprocess.run(
        ["git", "--no-optional-locks", "status", "--porcelain", "-z",
         "--untracked-files=all", "next/plugins"],
        cwd=repo, capture_output=True, text=True, timeout=120,
    )
    assert done.returncode == 0, done.stderr
    hashes: dict[str, str] = {}
    for entry in done.stdout.split("\0"):
        if not entry.strip():
            continue
        # `XY path`, the rename's second half (`path`) carrying no status
        path = entry[3:] if len(entry) > 2 and entry[2] == " " else entry
        try:
            hashes[path] = hashlib.sha256((repo / path).read_bytes()).hexdigest()
        except OSError:
            hashes[path] = ""  # deleted: absent, its sha is the empty string
    return done.stdout, hashes


@pytest.fixture(scope="module")
def shipped_tree():
    """The shipped plugin tree, snapshotted before the module's tests and
    re-measured after them: no test wrote under it (WR-9, WR-C1-1) — the
    porcelain listing and every listed file's content, so a rewrite of a file
    the checkout already carries modified is seen too (WR-auto-allow-C2-2)."""
    before = _porcelain()
    yield
    after = _porcelain()
    assert after == before, "the shipped plugin tree changed during the module"


@pytest.fixture(scope="module")
def ready(shipped_tree, tmp_path_factory):
    """The real gate-guard module, and one case project per asked scope."""
    try:
        from vsdd.rules import gate_guard
    except ImportError:
        pytest.skip("gate-guard lands with its unit")
    from tests.hooks.test_auto_allow_rows import make_case_project

    tmp = tmp_path_factory.mktemp("x-gg-aa")
    root, worktree = make_case_project(tmp, "off")
    methods = gate_guard.PLUGIN_ROOT / "methods"
    if not methods.is_dir() or not (methods / "tdd.md").exists():
        pytest.skip("the plugin's methods/ files land with the agents units")
    return gate_guard, tmp, root, worktree
