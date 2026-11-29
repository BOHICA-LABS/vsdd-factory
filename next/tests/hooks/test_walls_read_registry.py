"""The cases the C2 outcomes name, through the full registry (finding
WR-walls-read-6): the write-side behaviour the unit's own hedges rest on —
main's Write of the brief through a case variant of the root's name, and
main's Write into a stray `.factory` — plus the hand-made payloads of the
plan's fact 4, each run as the whole shipped set of rules sees it."""

from __future__ import annotations

import json

from tests.hooks import runner_helpers as helpers
from tests.hooks import rule_projects
from tests.hooks.test_runner import base_env
from vsdd.hooks import paths as hook_paths
from vsdd.hooks import registry

RULES = registry.RULES

SCENARIO = (
    "The attacker signs in with a stolen token and reads the billing ledger "
    "of every tenant without a trace.\n"
)
_QUOTE = "The attacker signs in with a stolen token"


def fire(project, payload, mode="gate"):
    payload.setdefault("session_id", "sess_registry")
    payload["cwd"] = payload.get("cwd", str(project))
    env = base_env(project)
    env.setdefault("CLAUDE_PLUGIN_ROOT", str(helpers.PLUGIN))
    return helpers.run_hook(payload, mode, entries=RULES, env=env)


def payload_file(name, project):
    """One recorded payload with its ``{root}`` placeholder resolved."""
    payload = helpers.payload(name)
    text = json.dumps(payload)
    return json.loads(text.replace("{root}", str(project)))


def write_payload(path, content):
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "session_id": "sess_registry",
        "cwd": "",
        "permission_mode": "default",
        "tool_input": {"file_path": path, "content": content},
    }


def test_main_write_of_the_brief_and_the_implementer_source(tmp_path, monkeypatch):
    """C2-1 (finding WR-walls-read-6): main's Write of the brief spelled
    through a case variant of the root's own name exits 0 where the
    filesystem folds — the on-disk respelling of `_forms` — and so does the
    implementer's Write of its worktree's source, spelled through the same
    variant. The temporary region is patched off the project first, so the
    tmp class cannot answer for a spelling the re-rooting must (break: the
    re-rooting applied to the anchored form only)."""
    # the tmp region, patched off the project (the pytest root is under the
    # system temporary directory, where the project would otherwise sit)
    made = (tmp_path / "temproot").resolve()
    made.mkdir()
    monkeypatch.setattr(hook_paths, "tmp_root", lambda: made)
    monkeypatch.setattr(hook_paths, "_slash_tmp", lambda: made)
    p = rule_projects.story_project(tmp_path)
    project = p.root
    brief_dir = project / ".factory" / "specs" / "product"
    brief_dir.mkdir(parents=True, exist_ok=True)
    upper_root = project.parent / project.name.upper()
    # a valid brief: with the artifacts rule's row in the registry, main's
    # bare text would be blocked frontmatter_invalid ahead of the case the
    # test proves (WB-artifacts-rule-10; hunk sanctioned by the
    # orchestrating session, WR-artifacts-rule-3)
    payload = write_payload(
        str(upper_root / ".factory" / "specs" / "product" / "brief.md"),
        "---\ntitle: The brief\nstatus: draft\n---\n\nthe brief\n",
    )
    payload["agent_id"] = "agent-main"
    if hook_paths._folds(project):
        code, _out, err = fire(project, dict(payload, cwd=str(project)))
        assert code == 0, err
    # the implementer's write of its own story worktree's source, after the
    # story's red gate passed (tests-first otherwise holds the write); where
    # the filesystem folds, the path is spelled through the case variant of
    # the root's name, which the re-rooting must answer like the physical
    # spelling (finding WR-walls-read-6)
    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p)
    (p.worktree / "src").mkdir(exist_ok=True)
    if hook_paths._folds(project):
        target = upper_root / ".worktrees" / p.story / "src" / "lib.rs"
    else:
        target = p.worktree / "src" / "lib.rs"
    payload = write_payload(str(target), "x\n")
    payload["agent_type"] = "vsdd-factory:implementer"
    payload["agent_id"] = "agent-7"
    payload["cwd"] = str(p.worktree)
    code, _out, err = fire(project, payload)
    assert code == 0, err


def test_main_write_into_a_stray_factory(tmp_path):
    """C2-2 (finding WR-walls-read-6): main's Write into an existing
    `.factory` inside a story worktree is a stray state path."""
    p = rule_projects.story_project(tmp_path)
    stray = p.worktree / ".factory" / "stories"
    stray.mkdir(parents=True, exist_ok=True)
    payload = write_payload(str(stray / "x.md"), "story\n")
    payload["agent_id"] = "agent-main"
    payload["cwd"] = str(p.root)
    code, _out, err = fire(p.root, payload)
    assert code == 10, err
    assert "write-scopes/stray_state_path" in err, err


def test_browser_payload_through_the_registry(tmp_path):
    """The recorded browser payload: the ui-reviewer's http navigation passes
    every shipped rule (plan fact 4, the payload used)."""
    p = rule_projects.story_project(tmp_path)
    payload = payload_file("PreToolUse/walls-read-browser.json", p.root)
    code, _out, err = fire(p.root, payload)
    assert code == 0, err


def test_glob_payload_through_the_registry(tmp_path):
    """The recorded Glob payload: main's `**/*.rs` from the root is an
    ancestor search through the full registry (item 75)."""
    p = rule_projects.story_project(tmp_path)
    payload = payload_file("PreToolUse/walls-read-glob.json", p.root)
    payload.pop("agent_type", None)
    payload.pop("agent_id", None)
    code, _out, err = fire(p.root, payload)
    assert code == 10, err
    assert "read-walls/ancestor_search" in err, err


def test_stop_payloads_through_the_registry(tmp_path):
    """The recorded stop payloads: a paraphrase passes, a quoting transcript
    is refused (finding WR-walls-read-6; the payloads used)."""
    p = rule_projects.story_project(tmp_path)
    project = p.root
    scenario = project / ".factory" / "holdout" / "HS-001.md"
    scenario.parent.mkdir(parents=True, exist_ok=True)
    scenario.write_text(SCENARIO, encoding="utf-8")
    transcript = project / ".factory" / "local" / "transcripts" / "po-two.jsonl"
    transcript.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        {"type": "user", "message": {"role": "user", "content": "read it"}},
        {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "text", "text": f"{_QUOTE} and so on."},
        ]}},
    ]
    transcript.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    quoting = payload_file("SubagentStop/walls-read-stop-transcript.json", project)
    quoting["agent_transcript_path"] = str(transcript)
    code, _out, err = fire(project, quoting, mode="notify")
    assert code == 10, err
    assert "read-walls/quotes_scenario" in err, err
    plain = payload_file("SubagentStop/walls-read-stop.json", project)
    code, _out, err = fire(project, plain, mode="notify")
    assert code == 0, err
