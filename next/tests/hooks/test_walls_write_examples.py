"""The ordinary use of the write-scopes rule (plan 1.4): every ``[[scope_case]]``
of ``cases/write-scopes.toml`` runs through the real hook runner with
``entries=`` naming this unit's row — plus tests-first's where the case needs
it — and asserts exit 0, or exit 10 with the tag ``write-scopes/<code>``.

The fixtures: the named projects of ``rule_projects.CASE_PROJECTS`` and, for
the cases that need a fuller ``[paths]``, the richer projects built below.
The wall-off case stands the promise of wave-1 ORDER P8 in (the switch is
session-rules' to build; the stand-in lives only here)."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry
from vsdd.hooks.model import Ctx

TABLE = helpers.NEXT / "tests" / "hooks" / "cases" / "write-scopes.toml"

CONFIG_PROBE = Path("/opt/vsdd-walls-write-config-probe")

RELAXED_WRITE = ("spec-product", "spec-arch", "spec-ux")


def scope_cases() -> list[dict]:
    table = tomllib.loads(TABLE.read_text(encoding="utf-8"))
    return table.get("scope_case", [])


def corpus_blocks() -> list[dict]:
    return tomllib.loads(TABLE.read_text(encoding="utf-8")).get("corpus_block", [])


def _row(rule_id: str):
    return next(entry for entry in registry.RULES if entry.id == rule_id)


FULL_KEYS = dict(
    docs=["README.md", "docs/**"],
    harness=["fuzz/**"],
    ci=[".github/workflows/*.yml"],
    manifests=["Cargo.toml"],
    repo_config=["scripts/setup.sh"],
)


def _plain(tmp_path, **kwargs):
    p = rule_projects.story_project(tmp_path, **kwargs)
    rule_projects.red(p)
    return p


def plain_story(tmp_path):
    p = _plain(tmp_path)
    return p.root, p.worktree, {"root": str(p.root), "worktree": str(p.worktree)}


def repo_setup_story(tmp_path):
    """A chore story whose method is the kind's own ``repo-setup``: the
    devops ``@repo-setup`` grants hold (cases m1, m3; decision D5)."""
    p = _plain(tmp_path, kind="chore")
    return p.root, p.worktree, {"root": str(p.root), "worktree": str(p.worktree)}


def ci_story(tmp_path):
    """A chore story whose own ``impl_method`` key is ``ci``: the devops
    ``@repo-setup`` grants do not hold (case m2; decision D5)."""
    p = _plain(tmp_path, kind="chore")
    rule_projects.set_front(p.root, p.story, "impl_method", "ci")
    return p.root, p.worktree, {"root": str(p.root), "worktree": str(p.worktree)}


def toolchain_story(tmp_path):
    """A chore story whose own ``impl_method`` key is ``toolchain``: the
    devops ``@toolchain`` create grants hold (cases m4 and m5; ORCH-480,
    the harness chore of a codebase with no suite)."""
    p = _plain(tmp_path, kind="chore")
    rule_projects.set_front(p.root, p.story, "impl_method", "toolchain")
    return p.root, p.worktree, {"root": str(p.root), "worktree": str(p.worktree)}


def toolchain_story_harness(tmp_path):
    """The toolchain chore with ``[paths]`` classing the runner's folder as
    ``harness``, as the bare brownfield leg's application wrote it
    (``harness = ["tools/**"]``; ORCH-1455): the runner is of the class
    harness and the ``harness:create@toolchain`` clause holds (case m10)."""
    p = _plain(tmp_path, kind="chore")
    rule_projects.set_front(p.root, p.story, "impl_method", "toolchain")
    from tests.unit._repo import set_keys

    set_keys(p.root, "paths", harness=["tools/**"], source=["tally/**"])
    return p.root, p.worktree, {"root": str(p.root), "worktree": str(p.worktree)}


def plain_before_red(tmp_path):
    p = rule_projects.story_project(tmp_path)
    return p.root, p.worktree, {"root": str(p.root), "worktree": str(p.worktree)}


def full_story(tmp_path):
    p = _plain(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(p.root, "paths", **FULL_KEYS)
    return p.root, p.worktree, {"root": str(p.root), "worktree": str(p.worktree)}


def linked_brief(tmp_path):
    p = _plain(tmp_path)
    brief = p.root / ".factory" / "specs" / "product" / "brief.md"
    brief.parent.mkdir(parents=True, exist_ok=True)
    (p.root / "src").mkdir(exist_ok=True)
    (p.root / "src" / "main.rs").write_text("// main\n", encoding="utf-8")
    if brief.exists() or brief.is_symlink():
        brief.unlink()
    brief.symlink_to(p.root / "src" / "main.rs")
    return p.root, p.worktree, {"root": str(p.root), "worktree": str(p.worktree)}


def unmounted(tmp_path):
    root = helpers.make_project(tmp_path)
    return root, root, {"root": str(root)}


FIXTURES = {
    "plain": plain_story,
    "plain-before-red": plain_before_red,
    "repo-setup-story": repo_setup_story,
    "ci-story": ci_story,
    "toolchain-story": toolchain_story,
    "toolchain-story-harness": toolchain_story_harness,
    "full": full_story,
    "linked-brief": linked_brief,
    "unmounted": unmounted,
}


def case_setup(tmp_path, case: dict):
    fixture = case.get("project")
    if fixture is None:
        root = helpers.make_project(tmp_path)
        return root, root, {"root": str(root)}
    if fixture in FIXTURES:
        return FIXTURES[fixture](tmp_path)
    return rule_projects.case_project(fixture, tmp_path)


def substitute(value, values: dict):
    if isinstance(value, str):
        for key, replacement in values.items():
            value = value.replace("{" + key + "}", replacement)
        return value
    if isinstance(value, dict):
        return {key: substitute(item, values) for key, item in value.items()}
    return value


def apply_set(payload: dict, changes: dict) -> dict:
    for dotted, value in (changes or {}).items():
        target = payload
        parts = dotted.split(".")
        for part in parts[:-1]:
            target = target[part]
        target[parts[-1]] = value
    return payload


@pytest.fixture
def relaxed_main_row(monkeypatch):
    """The P8 promise, stood in: with ``[hooks] main_session_wall = false``
    in the governing project, ``Ctx.row`` answers the ``main`` row with the
    three spec classes added to ``write``."""
    original = Ctx.row

    def row(self):
        base = original.fget(self)
        if base.name != "main":
            return base
        wall = True
        project = self._cache.get("_promise_project")
        try:
            project = self.project
            value = project.config.get("hooks", "main_session_wall")
            wall = value is not False
        except Exception:
            wall = True
        if wall:
            return base
        data = dict(base.data)
        data["write"] = list(base.data.get("write", [])) + list(RELAXED_WRITE)
        import vsdd.hooks.policy as hooks_policy

        return hooks_policy.PolicyRow("main", data, base.spike)

    monkeypatch.setattr(Ctx, "row", property(row))


def cc_slug(text: str) -> str:
    """The slug Claude Code derives from a session directory: every
    character outside letters and digits becomes a dash (probe round 8)."""
    return re.sub(r"[^A-Za-z0-9]", "-", text)


@pytest.mark.parametrize("case", scope_cases(), ids=[case["name"] for case in scope_cases()])
def test_scope_case(case, tmp_path, relaxed_main_row):
    """One ordinary use: allow, or exit 10 with the tag write-scopes/<code>."""
    root, cwd, values = case_setup(tmp_path, case)
    values.setdefault("config", str(CONFIG_PROBE))
    values.setdefault("slug", cc_slug(str(root)))
    import tempfile

    values.setdefault("tmp", str(Path(tempfile.gettempdir()).resolve()))
    payload = helpers.payload(case["payload"])
    payload["cwd"] = str(cwd)
    payload = substitute(payload, values)
    changes = substitute(case.get("set") or {}, values)
    prepared = changes.pop("prepare", None)
    payload = apply_set(payload, changes)
    if prepared:
        path = Path(prepared)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("prepared\n", encoding="utf-8")

    entries = [_row("write-scopes")]
    if case.get("tests_first"):
        entries.append(_row("tests-first"))

    env = base_env(root)
    if case.get("config"):
        env["CLAUDE_CONFIG_DIR"] = str(CONFIG_PROBE)
    if case.get("wall_off"):
        from tests.unit._repo import set_keys

        set_keys(root, "hooks", main_session_wall=False)

    code, _out, err = helpers.run_hook(payload, "gate", entries=tuple(entries), env=env)
    expect = case["expect"]
    if expect["outcome"] == "allow":
        assert code == 0, err
        return
    assert code == 10, err
    assert f"write-scopes/{expect['code']}" in err, err
    if expect.get("fix_contains"):
        assert expect["fix_contains"] in err, err


def test_corpus_blocks_name_entries():
    """Every ``[[corpus_block]]`` of this table names a corpus entry and a
    reason; the plan's 1.4 [w19] row expects the shipped corpus to pass
    unblocked except where one of these names it."""
    blocks = corpus_blocks()
    from tests.hooks.test_ordinary_commands import corpus

    names = {entry["name"] for entry in corpus()}
    for block in blocks:
        assert block["name"] in names, block
        assert block["code"] and block["reason"], block
