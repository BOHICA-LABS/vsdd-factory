"""The round's own file: the one cell of ORCH-2115 that has no home in a
landed test file, through the real hook entry in process
(tests/hooks/runner_helpers.py::run_hook), nothing run by a shell.

The cell is the rider's own: a write into the state directory spelled
through a bare name that stands before a name character. It asserts a
refusal the base answered with a pass; its typed twin answers as it did.
No cell of ORCH-2146 stands here: this unit decodes nothing, and that
finding's own round writes its cells.
"""

from __future__ import annotations

import re

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env

TAG = re.compile(r"\[([a-z0-9-]+/[a-z0-9_]+) b-[0-9a-f]+\]")


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    """The story world the riders' cells were measured in: the project root
    with the holdout file, the source class and the tool of the option's
    value."""
    p = rule_projects.story_project(tmp_path_factory.mktemp("cfp440"), story="S-9.01")
    root, worktree = p.root, p.worktree
    for base in (root, worktree):
        (base / ".factory" / "holdout").mkdir(parents=True, exist_ok=True)
        (base / ".factory" / "holdout" / "HS-001.md").write_text("scenario\n")
        (base / "src").mkdir(exist_ok=True)
        (base / "src" / "module.py").write_text("x = 1\n")
        (base / "tool.py").write_text("tool\n")
    return p


def _fire(root, command, agent=None):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(root)
    payload["tool_input"] = {"command": command}
    if agent:
        payload["agent_type"] = agent
        payload["agent_id"] = "cfp440"
    else:
        payload.pop("agent_id", None)
        payload.pop("agent_type", None)
    return helpers.run_hook(payload, "gate", env=base_env(root))


def test_a_write_through_a_bare_name_is_refused_like_its_typed_twin(project):
    """ORCH-2115, the write side of the state directory: the word whose
    quotes read off glue the name to the letters behind it, and the rules
    refuse the resolved write where the typed word stood."""
    code, _out, err = _fire(
        project.root, 'X=.factory/hold; echo x > "$X"out/new.md')
    assert code != 0, err
    tags = set(TAG.findall(err))
    assert "write-scopes/shell_state_write" in tags, tags
    # the typed twin, for the same codes
    code, _out, err = _fire(
        project.root, 'X=.factory/hold; echo x > .factory/holdout/new.md')
    assert code != 0
    assert "write-scopes/shell_state_write" in set(TAG.findall(err))
