"""The write-scopes rule against the rows of the plan's 3.2: outcome, exit
code and the three non-empty fields of every Block, the remedies, and the
inputs the rule cannot measure (5.1). The rule runs with ``entries=`` naming
its own row; the full registry runs only for the case tables."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry
from vsdd.hooks.model import Ctx, RuleConfig

ROW = next(entry for entry in registry.RULES if entry.id == "write-scopes")

OUTSIDE = "/opt/vsdd-walls-write-probe"


def run_rule(payload, root, env_extra=None):
    return helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(root, env_extra))


def make_ctx(root, payload_changes=None, env_extra=None, tool="Write"):
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["tool_name"] = tool
    payload["cwd"] = str(root)
    payload.pop("agent_type", None)
    payload.pop("agent_id", None)
    payload.update(payload_changes or {})
    return Ctx(payload, base_env(root, env_extra), "gate", str(root))


@pytest.fixture(scope="module")
def story(tmp_path_factory):
    """The surveyed story with red evidence and the plain [paths]."""
    p = rule_projects.story_project(tmp_path_factory.mktemp("walls-write-story"))
    rule_projects.red(p)
    return p


# --- every row of 3.2 --------------------------------------------------------


def _assert_blocked(root, payload_changes, code, tool="Write", env_extra=None):
    ctx = make_ctx(root, payload_changes, env_extra, tool=tool)
    block = ROW.load()(ctx, RuleConfig())
    assert block is not None, code
    assert block.code == code, (block, code)
    assert block.reason.strip() and block.fix.strip(), block
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["tool_name"] = tool
    payload["cwd"] = str(root)
    for key, value in (payload_changes or {}).items():
        if key == "tool_input":
            payload["tool_input"] = dict(value)
        else:
            payload[key] = value
    exit_code, _out, err = run_rule(payload, root, env_extra)
    assert exit_code == 10, err
    assert f"write-scopes/{code}" in err, err
    return block


def test_path_table(story, tmp_path_factory):
    """Each blocking row of 3.2: the code, exit 10 in process, and a Block
    whose reason and fix are non-empty."""
    p = story
    # no_target: a file tool names no path
    _assert_blocked(p.root, {"tool_input": {"content": "x"}}, "no_target")
    # stray_state_path: a state path inside the story worktree
    _assert_blocked(
        p.root,
        {
            "agent_type": "vsdd-factory:product-owner",
            "tool_input": {"file_path": f"{p.worktree}/.factory/specs/product/prd.md"},
        },
        "stray_state_path",
    )
    # shell_state_write: a Bash write into the state directory
    _assert_blocked(
        p.root,
        {"tool_input": {"command": "echo x > .factory/demo/a.txt"}},
        "shell_state_write",
        tool="Bash",
    )
    # state_unmounted: the state directory not mounted
    unmounted = helpers.make_project(tmp_path_factory.mktemp("ww-unmounted"))
    _assert_blocked(
        unmounted,
        {"tool_input": {"file_path": f"{unmounted}/.factory/specs/product/brief.md"}},
        "state_unmounted",
    )
    # class_read_only: the project configuration
    _assert_blocked(
        p.root,
        {"tool_input": {"file_path": f"{p.root}/.factory/factory.toml"}},
        "class_read_only",
    )
    # class_read_only through the reference class, too (the grant never
    # reaches a none-class):
    _assert_blocked(
        p.root,
        {"tool_input": {"file_path": f"{p.root}/.reference/repo/src/x.rs"}},
        "class_read_only",
    )
    # class_code_only: evidence is written by the commands
    _assert_blocked(
        p.root,
        {"tool_input": {"file_path": f"{p.root}/.factory/local/evidence/e.json"}},
        "class_code_only",
    )
    # outside_project: beyond the project and the temporary directory
    _assert_blocked(
        p.root,
        {"tool_input": {"file_path": f"{OUTSIDE}/x"}},
        "outside_project",
    )
    # story_only: project code outside a story worktree
    _assert_blocked(
        p.root,
        {
            "agent_type": "vsdd-factory:implementer",
            "tool_input": {"file_path": f"{p.root}/src/lib.rs"},
        },
        "story_only",
    )
    # unclassified: a product path no class matches
    _assert_blocked(
        p.root,
        {
            "agent_type": "vsdd-factory:implementer",
            "tool_input": {"file_path": f"{p.worktree}/scripts/build.sh"},
        },
        "unclassified",
    )
    # create_only: an existing file behind a :create grant
    (p.root / ".factory" / "reviews").mkdir(parents=True, exist_ok=True)
    (p.root / ".factory" / "reviews" / "R-1.md").write_text("old\n", encoding="utf-8")
    _assert_blocked(
        p.root,
        {
            "agent_type": "vsdd-factory:adversary",
            "tool_input": {"file_path": f"{p.root}/.factory/reviews/R-1.md"},
        },
        "create_only",
    )
    # a @<method> grant whose method the caller's stage does not carry is
    # class_not_granted (decision D5: the grants are read; rules-order's
    # flip, reported)
    _assert_blocked(
        p.root,
        {
            "agent_type": "vsdd-factory:devops",
            "tool_input": {"file_path": f"{p.worktree}/src/main.rs"},
        },
        "class_not_granted",
    )
    # class_not_granted: the implementer never writes tests
    _assert_blocked(
        p.root,
        {
            "agent_type": "vsdd-factory:implementer",
            "tool_input": {"file_path": f"{p.worktree}/tests/test_x.py"},
        },
        "class_not_granted",
    )


def test_exit_zero_when_every_form_passes(story):
    """An allowing call exits 0 through the runner, and the rule answers
    None in process."""
    p = story
    payload = helpers.payload("PreToolUse/edit-agent.json")
    payload["cwd"] = str(p.worktree)
    payload["tool_input"] = {"file_path": f"{p.worktree}/src/lib.rs"}
    from tests.hooks.test_runner import base_env as env_for

    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env_for(p.root))
    assert code == 0, err
    ctx = make_ctx(p.root, {
        "agent_type": "vsdd-factory:implementer",
        "cwd": str(p.worktree),
        "tool_input": {"file_path": f"{p.worktree}/src/lib.rs"},
    }, tool="Edit")
    assert ROW.load()(ctx, RuleConfig()) is None


# --- the remedies ------------------------------------------------------------


def _block_of(root, payload_changes, tool="Write"):
    ctx = make_ctx(root, payload_changes, tool=tool)
    block = ROW.load()(ctx, RuleConfig())
    assert block is not None
    return block


def _apply_printed_paths_line(root, fix: str) -> None:
    """Apply the [paths] change the unclassified fix prints, exactly as it
    is printed and as a person would (finding WR-walls-write-4): the merged
    line replaces the class's line ("make the line read ..."); the bare add
    line is inserted under [paths] beside the class's line, as "add to
    [paths]" says."""
    import re

    directive = fix.split("Ask the person to ", 1)[1].split("; scratch files go under", 1)[0]
    merged = re.match(
        r"make the \[paths\] line in \.factory/factory\.toml read (\w+) = \[(.*)\]",
        directive,
    )
    fresh = re.match(r"add (\w+) = \[(.*)\] to \[paths\] in \.factory/factory\.toml", directive)
    assert merged or fresh, directive
    key, items = (merged or fresh).groups()
    printed = f"{key} = [{items}]"
    path = Path(root) / ".factory" / "factory.toml"
    lines = path.read_text(encoding="utf-8").splitlines()
    if merged:
        replaced = False
        for index, line in enumerate(lines):
            if line.startswith(f"{key} = "):
                lines[index] = printed
                replaced = True
                break
        if not replaced:
            lines.insert(lines.index("[paths]") + 1, printed)
    else:
        lines.insert(lines.index("[paths]") + 1, printed)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


REMEDY_CODES = (
    "shell_state_write",
    "stray_state_path",
    "outside_project",
    "story_only",
    "create_only",
    "unclassified",
    "config_invalid",
)


@pytest.mark.parametrize("code", REMEDY_CODES)
def test_remedy(monkeypatch, tmp_path_factory, tmp_path, code):
    """The remedy of each remedied code of 3.2: the refused caller performs
    the printed fix, and the write passes."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)

    if code == "shell_state_write":
        # the write made by the Write tool, as the fix says
        block = _block_of(
            p.root,
            {
                "agent_type": "vsdd-factory:demo-recorder",
                "cwd": str(p.root),
                "tool_input": {"command": "echo x > .factory/demo/a.txt"},
            },
            tool="Bash",
        )
        assert "Write" in block.fix
        ctx = make_ctx(p.root, {
            "agent_type": "vsdd-factory:demo-recorder",
            "tool_input": {"file_path": f"{p.root}/.factory/demo/a.txt", "content": "x\n"},
        })
        assert ROW.load()(ctx, RuleConfig()) is None

    elif code == "stray_state_path":
        block = _block_of(
            p.root,
            {
                "agent_type": "vsdd-factory:product-owner",
                "cwd": str(p.worktree),
                "tool_input": {"file_path": f"{p.worktree}/.factory/specs/product/prd.md"},
            },
        )
        printed = block.fix.split("Write ", 1)[1].split(" instead", 1)[0]
        assert printed == f"{p.root}/.factory/specs/product/prd.md"
        ctx = make_ctx(p.root, {
            "agent_type": "vsdd-factory:product-owner",
            "tool_input": {"file_path": printed, "content": "prd\n"},
        })
        assert ROW.load()(ctx, RuleConfig()) is None

    elif code == "outside_project":
        import tempfile

        from vsdd.hooks import paths as paths_module

        made = tmp_path_factory.mktemp("remedy-tmp")
        monkeypatch.setattr(tempfile, "tempdir", str(made))
        monkeypatch.setattr(paths_module, "tmp_root", lambda: (made / "T").resolve())
        block = _block_of(p.root, {"tool_input": {"file_path": f"{OUTSIDE}/x"}})
        scratch = block.fix.split("under ", 1)[1].rstrip(".")
        assert scratch == str((made / "T").resolve())
        ctx = make_ctx(p.root, {"tool_input": {"file_path": f"{scratch}/x", "content": "x\n"}})
        assert ROW.load()(ctx, RuleConfig()) is None

    elif code == "story_only":
        changes = {
            "agent_type": "vsdd-factory:implementer",
            "tool_input": {"file_path": f"{p.root}/src/lib.rs"},
        }
        assert _block_of(p.root, changes).code == "story_only"
        fixed = dict(changes)
        fixed["cwd"] = str(p.worktree)
        fixed["tool_input"] = {"file_path": f"{p.worktree}/src/lib.rs"}
        ctx = make_ctx(p.root, fixed)
        assert ROW.load()(ctx, RuleConfig()) is None

    elif code == "create_only":
        (p.root / ".factory" / "reviews").mkdir(parents=True, exist_ok=True)
        (p.root / ".factory" / "reviews" / "R-2.md").write_text("old\n", encoding="utf-8")
        changes = {
            "agent_type": "vsdd-factory:adversary",
            "tool_input": {"file_path": f"{p.root}/.factory/reviews/R-2.md"},
        }
        assert _block_of(p.root, changes).code == "create_only"
        fixed = dict(changes)
        fixed["tool_input"] = {"file_path": f"{p.root}/.factory/reviews/R-3.md"}
        ctx = make_ctx(p.root, fixed)
        assert ROW.load()(ctx, RuleConfig()) is None

    elif code == "unclassified":
        # the printed [paths] line applied exactly as printed makes the
        # write pass, for a nested path and for a file of the worktree root
        # alike (finding WR-walls-write-4)
        for relative in ("scripts/build.sh", "build.sh"):
            changes = {
                "agent_type": "vsdd-factory:implementer",
                "cwd": str(p.worktree),
                "tool_input": {"file_path": f"{p.worktree}/{relative}"},
            }
            block = _block_of(p.root, changes)
            assert block.code == "unclassified", relative
            _apply_printed_paths_line(p.root, block.fix)
            ctx = make_ctx(p.root, changes)
            assert ROW.load()(ctx, RuleConfig()) is None, relative

    else:
        assert code == "config_invalid"
        (p.root / ".factory" / "factory.toml").write_text(
            "not toml at all ===\n", encoding="utf-8"
        )
        changes = {
            "agent_type": "vsdd-factory:implementer",
            "cwd": str(p.worktree),
            "tool_input": {"file_path": f"{p.worktree}/src/lib.rs"},
        }
        ctx = make_ctx(p.root, changes)
        block = ROW.load()(ctx, RuleConfig())
        assert block is not None and block.code == "config_invalid", block
        (p.root / ".factory" / "factory.toml").write_text(
            'schema = 1\n[paths]\nsource = ["src/**"]\n', encoding="utf-8"
        )
        ctx = make_ctx(p.root, changes)
        assert ROW.load()(ctx, RuleConfig()) is None


def test_fix_is_the_route(story):
    """A route names another writer: the implementer's tests wall sends the
    caller to the test-writer (D10's route line)."""
    p = story
    block = _block_of(
        p.root,
        {
            "agent_type": "vsdd-factory:implementer",
            "cwd": str(p.worktree),
            "tool_input": {"file_path": f"{p.worktree}/tests/test_x.py"},
        },
    )
    assert block.code == "class_not_granted"
    assert block.fix == (
        "Tests are written by the test-writer; a wrong test is named in test_defects."
    ), block.fix


# --- 5.1: what the rule cannot measure ---------------------------------------


def test_policy_fault(monkeypatch, story):
    """A grant outside the grammar, and a class write that is none of the
    three, are the runner's policy_invalid, never a quiet pass."""
    import vsdd.hooks.policy as hooks_policy

    p = story
    real = hooks_policy.tables()
    broken_walls = dict(real.walls)
    broken_walls["vsdd-factory:implementer"] = {
        **real.walls["vsdd-factory:implementer"],
        "write": ["source:nonsense"],
    }

    def fire(env_extra=None):
        payload = helpers.payload("PreToolUse/edit-agent.json")
        payload["cwd"] = str(p.worktree)
        payload["tool_input"] = {"file_path": f"{p.worktree}/src/lib.rs"}
        code, _out, err = run_rule(payload, p.root, env_extra)
        assert code == 10, err
        assert "policy_invalid" in err, err

    monkeypatch.setattr(
        hooks_policy, "_policy",
        hooks_policy.Policy(walls=broken_walls, classes=real.classes),
    )
    fire()

    broken_classes = dict(real.classes)
    broken_classes["source"] = {**real.classes["source"], "write": "sometimes"}
    monkeypatch.setattr(
        hooks_policy, "_policy",
        hooks_policy.Policy(walls=real.walls, classes=broken_classes),
    )
    fire()


def test_invalid_config(tmp_path):
    """A configuration that does not parse: config_invalid where a product
    class would decide, an agent's Bash included; a row whose region grant
    decides (main, other) passes in the project region, by file tool and by
    readable redirect (5.1; finding WR-walls-write-2)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    (p.root / ".factory" / "factory.toml").write_text("= broken[\n", encoding="utf-8")
    # The implementer's row has no region grant: the write is refused.
    for tool, payload_name in (("Write", "PreToolUse/walls-write-write.json"),):
        payload = helpers.payload(payload_name)
        payload["tool_name"] = tool
        payload["cwd"] = str(p.worktree)
        payload["agent_type"] = "vsdd-factory:implementer"
        payload["agent_id"] = "cfg-file"
        payload["tool_input"] = {"file_path": f"{p.worktree}/src/lib.rs"}
        code, _out, err = run_rule(payload, p.root)
        assert code == 10, err
        assert "write-scopes/config_invalid" in err, err
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["tool_name"] = "Bash"
    payload["cwd"] = str(p.worktree)
    payload["agent_type"] = "vsdd-factory:implementer"
    payload["agent_id"] = "cfg"
    payload["tool_input"] = {"command": f"cp x {p.worktree}/src/lib.rs"}
    code, _out, err = run_rule(payload, p.root)
    assert code == 10, err
    assert "write-scopes/config_invalid" in err, err
    # The main row's project grant decides first: every project-region write
    # passes, file tool and shell (the region-grant pass of 3.2).
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload.pop("agent_type", None)
    payload.pop("agent_id", None)
    payload["cwd"] = str(p.root)
    payload["tool_input"] = {"file_path": f"{p.root}/README.md"}
    code, _out, err = run_rule(payload, p.root)
    assert code == 0, err
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload.pop("agent_type", None)
    payload.pop("agent_id", None)
    payload["cwd"] = str(p.root)
    payload["tool_input"] = {"command": "echo x > notes.txt"}
    code, _out, err = run_rule(payload, p.root)
    assert code == 0, err
    # The spike-runner's own-worktree grant decides the same way: from its
    # own worktree the write passes despite the broken file; from the main
    # checkout it is refused (finding WR-walls-write-2: the own-worktree leg
    # of _check_region_grant is the only thing between the two).
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["tool_name"] = "Write"
    payload["cwd"] = str(p.worktree)
    payload["agent_type"] = "vsdd-factory:spike-runner"
    payload["agent_id"] = "cfg-spike"
    payload["tool_input"] = {"file_path": f"{p.worktree}/x.rs"}
    code, _out, err = run_rule(payload, p.root)
    assert code == 0, err
    payload["cwd"] = str(p.root)
    payload["tool_input"] = {"file_path": f"{p.root}/x.rs"}
    code, _out, err = run_rule(payload, p.root)
    assert code == 10, err
    assert "write-scopes/config_invalid" in err, err
    # A state write is still refused for its own reason first: the shell
    # check does not reach the configuration.
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(p.root)
    payload["tool_input"] = {"command": "echo x > .factory/demo/a.txt"}
    code, _out, err = run_rule(payload, p.root)
    assert code == 10, err
    assert "write-scopes/shell_state_write" in err, err


def test_unreadable_mount(story, monkeypatch):
    """A mount that cannot be read answers none: the state write is refused
    with state_unmounted."""
    from vsdd.state import mount

    p = story
    monkeypatch.setattr(mount, "detect", lambda root: "none")
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["cwd"] = str(p.root)
    payload["tool_input"] = {"file_path": f"{p.root}/.factory/deferred/D-9.md"}
    code, _out, err = run_rule(payload, p.root)
    assert code == 10, err
    assert "write-scopes/state_unmounted" in err, err


def test_no_target(story):
    """A file tool with no path, or one that is not a string."""
    p = story
    for bad in (None, "", 123):
        ctx = make_ctx(p.root, {"tool_input": {"file_path": bad}})
        block = ROW.load()(ctx, RuleConfig())
        assert block is not None and block.code == "no_target", bad


def test_fault_blocks(story, monkeypatch):
    """Story detection that raises is the rule's error, exit 10, and the
    event log names rule_error."""
    p = story

    def boom(directory):
        raise OSError("story detection failed")

    monkeypatch.setattr(Ctx, "story_at", boom)
    payload = helpers.payload("PreToolUse/edit-agent.json")
    payload["cwd"] = str(p.worktree)
    payload["tool_input"] = {"file_path": f"{p.root}/src/lib.rs"}
    code, _out, err = run_rule(payload, p.root)
    assert code == 10, err
    assert "rule_error" in err, err


def test_fault_blocks_on_a_raising_config_error(story, monkeypatch):
    """A project configuration reader that raises is the rule's error, not
    a quiet pass (finding WR-walls-write-10: _config_error catches
    nothing)."""
    p = story
    project = make_ctx(p.root).project

    def boom(self):
        raise RuntimeError("configuration reader failed")

    monkeypatch.setattr(type(project), "config_error", property(boom))
    payload = helpers.payload("PreToolUse/edit-agent.json")
    payload["cwd"] = str(p.worktree)
    payload["tool_input"] = {"file_path": f"{p.worktree}/src/lib.rs"}
    code, _out, err = run_rule(payload, p.root)
    assert code == 10, err
    assert "rule_error" in err, err


def test_unlistable_directory_is_rule_error(tmp_path):
    """On a folding filesystem, a directory that cannot be listed raises the
    ``OSError`` of ``os.listdir``: the runner answers rule_error, exit 10,
    and the frozen test file is not edited behind the wall (plan 3.1;
    finding WR-walls-write-3). Skipped where nothing folds."""
    import os
    import sys

    from vsdd.hooks import paths

    if sys.platform == "win32":
        pytest.skip("no folding check on Windows")
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    if not paths._folds(Path(p.root).resolve()):
        pytest.skip("this filesystem does not fold case")
    parser = p.worktree / "src" / "parser"
    parser.mkdir(parents=True, exist_ok=True)
    (parser / "tests.rs").write_text("// frozen\n", encoding="utf-8")
    os.chmod(parser, 0o311)
    try:
        payload = helpers.payload("PreToolUse/edit-agent.json")
        payload["cwd"] = str(p.worktree)
        payload["tool_input"] = {"file_path": f"{p.worktree}/src/parser/TESTS.rs"}
        code, _out, err = run_rule(payload, p.root)
        assert code == 10, err
        assert "rule_error" in err, err
    finally:
        os.chmod(parser, 0o755)


def test_odd_names(story):
    """A path with a space, a non-ASCII letter and glob punctuation is
    classed as text: source here, so the implementer may write it."""
    p = story
    name = "src/naïve dir/a b[1].rs"
    ctx = make_ctx(
        p.root,
        {
            "agent_type": "vsdd-factory:implementer",
            "cwd": str(p.worktree),
            "tool_input": {"file_path": f"{p.worktree}/{name}"},
        },
    )
    from vsdd.hooks import paths

    classes = paths.classes_of(f"{p.worktree}/{name}", ctx.project, where=str(p.worktree))
    assert "source" in classes, classes
    block = ROW.load()(ctx, RuleConfig())
    assert block is None, block
    payload = helpers.payload("PreToolUse/edit-agent.json")
    payload["cwd"] = str(p.worktree)
    payload["tool_input"] = {"file_path": f"{p.worktree}/{name}"}
    code, _out, err = run_rule(payload, p.root)
    assert code == 0, err


def test_dotdot_after_symlink_write_blocks(tmp_path):
    """The rule itself measures the physical form of a ``file_path`` typed
    with ``..`` after a symlinked component: the implementer's Write of
    ``<tmp>/lnk/../x.md``, with ``lnk`` pointing at the product
    specification directory, lands in the state directory and is refused
    with class_not_granted (finding WR-walls-write-8: ``_raw_file_field``
    feeding the raw text to ``forms_of``)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    (scratch / "lnk").symlink_to(p.root / ".factory" / "specs" / "product")
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["tool_name"] = "Write"
    payload["cwd"] = str(scratch)
    payload["agent_type"] = "vsdd-factory:implementer"
    payload["agent_id"] = "dotdot"
    payload["tool_input"] = {"file_path": str(scratch / "lnk" / ".." / "x.md")}
    code, _out, err = run_rule(payload, p.root)
    assert code == 10, err
    assert "write-scopes/class_not_granted" in err, err


# --- D11: the platform paths -------------------------------------------------


def _cc_slug(text: str) -> str:
    """The slug Claude Code derives from a session directory: every
    character outside letters and digits becomes a dash (probe round 8)."""
    import re

    return re.sub(r"[^A-Za-z0-9]", "-", text)


def test_platform_paths(story, monkeypatch):
    """The main session's memory and plan writes pass — the memory folder of
    this project's slug, for the file tool (D11, D39 answer 6); every other
    outside write keeps outside_project, an agent's memory write and another
    project's memory folder included, and the saved-workflow path carries
    its own fix line (D36-19). The probe configuration lives beside the
    outside probe: the pytest temporary tree is the temporary directory,
    whose region passes for every caller."""
    p = story
    config = Path("/opt/vsdd-walls-write-config-probe")
    env = {"CLAUDE_CONFIG_DIR": str(config)}
    slug = _cc_slug(str(p.root))

    def ctx_for(path, agent_type=None, cwd=None):
        changes = {"tool_input": {"file_path": str(path)}}
        if agent_type:
            changes["agent_type"] = agent_type
        if cwd:
            changes["cwd"] = str(cwd)
        return make_ctx(p.root, changes, env_extra=env)

    row = ROW.load()
    for path in (
        config / "projects" / slug / "memory" / "MEMORY.md",
        config / "plans" / "widen.md",
    ):
        assert row(ctx_for(path), RuleConfig()) is None, path
        block = row(ctx_for(path, "vsdd-factory:implementer"), RuleConfig())
        assert block is not None and block.code == "outside_project", path

    for path in (
        config / "settings.json",
        config / "projects" / slug / "other.md",
        config / "projects" / slug / "workflows" / "scripts" / "x.js",
        # another project's memory folder is not this session's
        config / "projects" / "another-project" / "memory" / "M.md",
    ):
        block = row(ctx_for(path), RuleConfig())
        assert block is not None and block.code == "outside_project", path

    workflow_block = row(
        ctx_for(config / "projects" / slug / "workflows" / "scripts" / "x.js"),
        RuleConfig(),
    )
    assert "Keep a workflow of your own as a file in the project" in workflow_block.fix
    plain_block = row(ctx_for(config / "settings.json"), RuleConfig())
    assert "Keep a workflow of your own" not in plain_block.fix

    # Memory under a deeper project component is not the platform's shape.
    block = row(
        ctx_for(config / "projects" / "a" / "b" / "memory" / "M.md"), RuleConfig()
    )
    assert block is not None and block.code == "outside_project"
