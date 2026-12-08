"""The corpus of ordinary commands against `read-walls` (plan wave-1
walls-read.md 1.4 W8, 7 T22): no entry is a block of this rule for the
callers of the ordinary use — the main session, `[other]` and every
`story_only` row — run each as each, through the real runner with this unit's
row only."""

from __future__ import annotations

from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks import rule_projects
from tests.hooks.test_ordinary_commands import corpus
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry

ROW = next(entry for entry in registry.RULES if entry.id == "read-walls")

WALLS = "vsdd-factory:"
STORY_ONLY = (
    "vsdd-factory:test-writer",
    "vsdd-factory:implementer",
    "vsdd-factory:verifier",
    "vsdd-factory:demo-recorder",
    "vsdd-factory:technical-writer",
    "vsdd-factory:devops",
)


def callers():
    yield ""
    yield "other"
    for name in STORY_ONLY:
        yield name


def test_corpus_passes(tmp_path):
    """T22: every corpus entry as each W8 caller, no `read-walls` block —
    but one design pair aside: `vsdd review show` reveals the `reviews`
    class, and the `[other]` row denies `reviews` (the plan's W8 claim
    overlooks that pair; finding WB-walls-read-1), so exactly that pair
    blocks `reveal_denied`."""
    project = rule_projects.story_project(tmp_path)
    plugin = str(helpers.PLUGIN)
    tmp = str(tmp_path / "scratch")
    (tmp_path / "scratch").mkdir()
    entries = corpus(root=str(project.root), wt=str(project.worktree), plugin=plugin, tmp=tmp)
    seen = 0
    # `vsdd review show` reveals `reviews`; the callers of W8 whose row
    # denies `reviews` (the `[other]` row, the verifier) are refused by
    # design — the plan's W8 claim overlooks the pair (WB-walls-read-1)
    known = {
        ("seam-2-7", "other"): "reveal_denied",
        ("seam-2-7", "vsdd-factory:verifier"): "reveal_denied",
    }
    # the evaluator's and the scenario-reviewer's own read of
    # `.factory/holdout/*.md` beside xargs (the round fix-walls-rule's
    # entries r2-c2-03): the W8 callers' rows deny holdout by design, so the
    # ls target is refused class_denied for each of them (the second design
    # pair; the entries stand in the corpus as those two callers' ordinary
    # rows, and the string reader's finding is fix-walls-rule-C2-1)
    for name in ("fix-walls-rule-r2-c2-03-eval", "fix-walls-rule-r2-c2-03-rev"):
        for caller in callers():
            known[(name, caller)] = "class_denied"
    # the git wall's own [[corpus_block]] rows of the corpus file (the four
    # entries the round fix-holdout-git-wall wrote): each is refused
    # class_denied as every caller of the corpus, the wall the round built
    # (ORCH-869, (R14)), beside the pairs the test names itself
    import tomllib

    with (Path(__file__).parent / "cases" / "ordinary-commands.toml").open("rb") as handle:
        for block in tomllib.load(handle).get("corpus_block", []):
            if block["rule"] == "read-walls":
                for caller in callers():
                    known[(block["name"], caller)] = block["code"]
    for entry in entries:
        for caller in callers():
            payload = {
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "tool_input": {"command": entry["command"]},
                "cwd": str(project.worktree) if entry["where"] == "worktree" else str(project.root),
                "session_id": "sess_corpus",
                "permission_mode": "default",
            }
            if entry["caller"]:
                payload["agent_type"] = entry["caller"]
                payload["agent_id"] = "agent-corpus"
            if caller:
                payload["agent_type"] = caller
                payload["agent_id"] = "agent-corpus"
            else:
                payload.pop("agent_type", None)
                payload.pop("agent_id", None)
            env = base_env(project.root)
            env["VSDD_EVENTS_DIR"] = str(project.root / ".factory" / "local" / "events")
            env.setdefault("CLAUDE_PLUGIN_ROOT", str(helpers.PLUGIN))
            code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env)
            expected = known.get((entry["name"], caller))
            if expected:
                assert code == 10, (entry["name"], caller, err)
                assert f"read-walls/{expected}" in err, (entry["name"], caller, err)
            else:
                assert code == 0, (entry["name"], caller, err)
                assert "read-walls/" not in err, (entry["name"], caller, err)
            seen += 1
    assert seen >= len(entries) * 8
