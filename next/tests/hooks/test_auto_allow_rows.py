"""The rows of the auto-allow rule, run through the real hook runner
(plan widen wave 1 ``auto-allow.md`` 1.3, 1.4 and 7).

The case table ``cases/auto-allow.toml`` is an array of ``[[row]]`` tables —
not ``[[case]]``, which the fenced table tests read — and every row runs
through ``hook_main.run`` with ``entries=`` naming this unit's row and, for
each id the row's ``judging`` lists, a fixture gate of that id. The two
providers this rule rests on are stood in by one fixture module written to
the promise (wave-1 ORDER.md P9, P12): ``vsdd.rules.gate_guard`` and, on the
base's ``Ctx``, a ``judges`` that answers from the environment. Projects sit
under ``tmp_path``; children get a closed stdin and an explicit environment.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from vsdd.gates import env as gates_env
from vsdd.gates.jobs import stop_products
from vsdd.hooks.model import Ctx, RuleEntry
from vsdd.hooks.registry import RULES

CASES = Path(__file__).resolve().parent / "cases" / "auto-allow.toml"

ROW = next(row for row in RULES if row.id == "auto-allow")

STORY = "S-1.02"

#: The stand-in for ``vsdd.rules.gate_guard``: the promise of wave-1
#: ORDER.md P12 — PLUGIN_ROOT, PLUGIN_NAME, ToolCall, tool_call, and
#: decide_tool_call with its five verdicts — plus a ``check`` that decides
#: nothing, so the registry's ``gate-guard`` row works where the stand-in is
#: written over a launch copy's module (WR-7, part 3). ``Ctx.judges`` (P9) is
#: never installed here at import: the test's monkeypatch binds the
#: environment-answer to the class for each test, whatever the stacked hook
#: core carries (WR-7, part 1). Its PLUGIN_ROOT is the plugin the module
#: itself lives in: ``parents[3]`` of this file.
STANDIN_SOURCE = '''\
"""Stand-in for vsdd.rules.gate_guard: the promise of wave-1 ORDER.md P12."""
from dataclasses import dataclass
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[3]
PLUGIN_NAME = "vsdd-factory"


@dataclass(frozen=True)
class ToolCall:
    words: tuple
    flags: tuple
    option: str
    cut: bool


@dataclass(frozen=True)
class Decision:
    verdict: str
    entry: str
    groups: tuple


_GROUP_OF = {
    "status": "read",
    "diff": "read",
    "log": "read",
    "config": "read",
    "note": "author",
    "checkpoint": "author",
    "gate": "story-gate",
    "survey": "pipeline",
}


def tool_call(segment):
    program = segment.program.rsplit("/", 1)[-1]
    if program != "vsdd":
        return None
    return ToolCall(words=tuple(segment.args), flags=(), option="", cut=False)


def decide_tool_call(call, row, walls):
    words = list(call.words)
    index = 0
    while index < len(words) and words[index] == "-C":
        index += 2
    if index >= len(words):
        return Decision("none", "", ())
    sub = words[index]
    if sub == "decide":
        return Decision("person_only", "decide", ())
    group = _GROUP_OF.get(sub)
    if group is None:
        return Decision("none", sub, ())
    granted = tuple(row.get("vsdd") or ())
    if group in granted:
        return Decision("granted", sub, (group,))
    return Decision("not_granted", sub, ())


def check(ctx, cfg=None):
    """The registry's gate-guard row needs one: it grants nothing here."""
    return []
'''

#: The fixture files of the stand-in plugin tree: paths relative to the
#: plugin root the stand-in's ``PLUGIN_ROOT`` resolves to.
STANDIN_FILES = (
    "methods/tdd.md",
    "templates/note.md",
    "assets/style.css",
    "workflows/story.js",
    "skills/status/SKILL.md",
    "agents/x.md",
)

#: A link under ``methods/`` to a file outside the plugin: ``plugin-read``
#: refuses it, because ``target`` resolves outside.
STANDIN_LINKS = (
    ("methods/link-out", "/etc/hosts"),
)


def _write_standin_tree(root: Path) -> Path:
    """One plugin tree with the files the rows read, and the stand-in module
    at ``py/vsdd/rules/gate_guard.py`` so its ``parents[3]`` is the root. The
    module file is written only where none exists (WR-7, part 3): a launch
    copy that already carries the real ``gate_guard.py`` keeps it."""
    (root / "py" / "vsdd" / "rules").mkdir(parents=True, exist_ok=True)
    for relative in STANDIN_FILES:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# stand-in\n", encoding="utf-8")
    for link, target in STANDIN_LINKS:
        path = root / link
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.symlink_to(target)
    module_path = root / "py" / "vsdd" / "rules" / "gate_guard.py"
    if not module_path.exists():
        module_path.write_text(STANDIN_SOURCE, encoding="utf-8")
    return root


def _install_standin(monkeypatch, plugin_root: Path):
    """Load the stand-in source as ``vsdd.rules.gate_guard`` in process. The
    module is in ``sys.modules`` before its body runs: the dataclasses of the
    promise resolve their fields against it. ``Ctx.judges`` (P9) is bound for
    this test only — never at import, so the stacked hook core's own
    ``judges`` is not fought with (WR-7, part 1)."""
    import types

    module_path = _write_standin_tree(plugin_root) / "py" / "vsdd" / "rules" / "gate_guard.py"
    module = types.ModuleType("vsdd.rules.gate_guard")
    module.__file__ = str(module_path)
    monkeypatch.setitem(sys.modules, "vsdd.rules.gate_guard", module)
    exec(compile(STANDIN_SOURCE, str(module_path), "exec"), module.__dict__)
    _patch_judges(monkeypatch)
    return module


def _patch_judges(monkeypatch):
    """``Ctx.judges`` answering from the environment: True for the ids
    ``AA_JUDGING`` lists, at full strength (a ``gate`` of fail ``closed``
    whose strength is ``block``), False otherwise — and False on any
    exception. Bound by ``monkeypatch`` for each test, whatever the base or
    the stacked hook core carries."""
    import vsdd.hooks.model as model_module

    def judges(self, rule_id):
        try:
            named = json.loads(self.env.get("AA_JUDGING", "[]"))
        except Exception:
            return False
        return rule_id in named

    monkeypatch.setattr(model_module.Ctx, "judges", judges, raising=False)


def _load_rows() -> list[dict]:
    return tomllib.loads(CASES.read_text(encoding="utf-8"))["row"]


def _replace(value, paths):
    if isinstance(value, str):
        for key, resolved in paths.items():
            value = value.replace(key, resolved)
        return value
    if isinstance(value, dict):
        return {k: _replace(v, paths) for k, v in value.items()}
    return value


def _payload(row: dict, paths: dict) -> dict:
    tool = row["tool"]
    name = {
        "Bash": "PreToolUse/bash-main.json",
        "Read": "PreToolUse/auto-allow-read.json",
        "WebFetch": "PreToolUse/rules-secrets-webfetch.json",
        "Edit": "PreToolUse/auto-allow-edit.json",
        "Write": "PreToolUse/auto-allow-edit.json",
        "Workflow": "PreToolUse/auto-allow-workflow.json",
        "Skill": "PreToolUse/auto-allow-skill.json",
    }[tool]
    payload = helpers.payload(name)
    payload["tool_name"] = tool  # the Write rows share the Edit template
    if row["caller"]:
        payload["agent_type"] = row["caller"]
        payload["agent_id"] = "aa-" + row["id"]
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    payload["cwd"] = paths["{root}"]
    if tool == "Bash":
        payload["tool_input"] = {"command": _replace(row["call"], paths)}
    elif tool in ("Read", "Edit", "Write"):
        payload["tool_input"] = {"file_path": _replace(row["call"], paths)}
    else:
        payload["tool_input"] = _replace(dict(row.get("input", {})), paths)
    return payload


def _entries(row: dict, monkeypatch, plugin_root: Path):
    """The unit's row plus, for each id the row's ``judging`` lists, a fixture
    gate of that id."""
    _install_standin(monkeypatch, plugin_root)
    entries = [ROW]
    plan = {}
    for judged in row.get("judging", []) or []:
        slug = "vsdd.rules.aa_judge_" + judged.replace("-", "_")
        module = types_module(slug)

        def check(ctx, cfg=None, _judged=judged):
            force = json.loads(ctx.env.get("AA_JUDGE", "{}")).get(_judged, "")
            if force == "advise":
                from vsdd.hooks.model import Advise

                return Advise("advised", f"advice from {_judged}")
            if force == "block":
                from vsdd.hooks.model import Block

                return Block("blocked", f"blocked by {_judged}", "the way out")
            return []

        module.check = check
        monkeypatch.setitem(sys.modules, slug, module)
        entries.append(
            RuleEntry(
                id=judged,
                on=(("PreToolUse", ("Bash", "Edit", "Write", "Read", "Workflow")),),
                kind="gate",
                fail="closed",
                module=slug,
            )
        )
    plan = {judged: row.get("force", "") or "" for judged in row.get("judging", []) or ()}
    env = {"AA_JUDGE": json.dumps(plan)}
    judging = list(row.get("judging", []) or ())
    env["AA_JUDGING"] = json.dumps(judging)
    return entries, env


def types_module(name: str):
    import types

    return types.ModuleType(name)


FACTORIES = (
    "schema = 1\n",
    "[hooks.rules.auto-allow]\n",
    'scope = "{scope}"\n',
    "\n[commands]\n",
    'test = "pytest -q"\n',
    'build = "npm run build"\n',
    'lint = "ruff check ."\n',
    'test_report = "cat build/report.xml"\n',
    'run = """sleep 30"""\n',
)


def make_worktree_readable(root: Path, story: str) -> None:
    """The story worktree as a repository git reads: a real standalone git
    directory laid out inside the linked gitdir the pointer file names, the
    fixture's files committed, so the reading of the write verbs' operands —
    which the file-backed pointer layout alone cannot answer — is a
    measurement the rule can make (ORCH-602,
    fix-git-write-rows-r4-C1-3)."""
    worktree = root / ".worktrees" / story
    git_dir = root / ".git" / "worktrees" / story
    scratch = root / ".worktrees" / f".{story}.init"
    subprocess.run(
        ["git", "init", "-q", "-b", f"story/{story}", str(scratch)],
        check=True, capture_output=True,
    )
    shutil.rmtree(git_dir)
    shutil.move(str(scratch / ".git"), str(git_dir))
    shutil.rmtree(scratch)
    (worktree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    # the back pointer git writes for a linked worktree (fix-worktree-own-pointer
    # asks for it): the folder above was replaced whole
    (git_dir / "gitdir").write_text(f"{worktree / '.git'}\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=str(worktree),
                   check=True, capture_output=True)
    subprocess.run(
        ["git", "-c", "user.email=t@t", "-c", "user.name=T", "commit", "-qm", "seed"],
        cwd=str(worktree), check=True, capture_output=True,
    )


def make_case_project(tmp: Path, scope: str, story: str = STORY):
    """One factory project with the scope and the commands of the cases: a
    story worktree, a source file, a file whose name holds a backslash, a
    symlink to outside, and a path with a space and an accent, under ``tmp``.
    ``<root>/link-in`` is a link outside the worktree that points into it —
    the ``target_literal`` containment of the edit row reads it (WR-4,
    part 7)."""
    holder = Path(tmp) / "pro jé"
    holder.mkdir(parents=True, exist_ok=True)
    root = helpers.make_project(holder, story=story)
    worktree = root / ".worktrees" / story
    (worktree / "src").mkdir(parents=True, exist_ok=True)
    (worktree / "src" / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")
    (worktree / "src" / "l\\ib.rs").write_text("fn escaped() {}\n", encoding="utf-8")
    (worktree / "link-out").symlink_to("/etc")
    link_in = root / "link-in"
    if not link_in.exists():
        link_in.symlink_to(worktree / "src" / "lib.rs")
    make_worktree_readable(root, story)
    # the other story's worktree, a real repository: the git-rm-other-story
    # row removes ``src/lib.rs`` in it, and since the index reading of the
    # rm and restore operands (fix-git-write-rows-r2-C2-1) a worktree git
    # cannot read answers no permit — the worktree the row names has to be
    # one git reads (fix-git-write-rows-r3).
    other_wt = root / ".worktrees" / "S-1.03"
    # a linked worktree of the project as the first story's is (a folder with
    # a git directory of its own is no worktree of the project:
    # fix-worktree-by-place, fix-worktree-own-pointer)
    helpers._linked_worktree(root, "S-1.03", "story/S-1.03")
    (other_wt / "src").mkdir()
    (other_wt / "src" / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")
    make_worktree_readable(root, "S-1.03")
    config = root / ".factory" / "factory.toml"
    config.write_text("".join(FACTORIES).replace("{scope}", scope), encoding="utf-8")
    return root, worktree


def _second_project(tmp: Path):
    holder = Path(tmp) / "other project"
    holder.mkdir(parents=True, exist_ok=True)
    return helpers.make_project(holder, story="S-1.02")


# --- the row runs -------------------------------------------------------------


def _paths(root, worktree, plugin_root, other):
    return {
        "{root}": str(root),
        "{wt}": str(worktree),
        "{plugin}": str(plugin_root),
        "{other}": str(other),
        "{tmp}": str(root.parent.parent / "scratch"),
    }


#: The rows whose call holds the ``{port}`` placeholder (the loopback rows of
#: rules-secrets' case block): the only rows a live product serves
#: (WR-rules-secrets-15).
def _needs_port(row: dict) -> bool:
    return "{port}" in json.dumps(row)


def _stand_live_run(root, workflow):
    """The runs of ``root`` reset to exactly one live run, of ``workflow``,
    by the real runs store (ORCH-493: the rows' world holds a live feature
    run, for the architect's create fact; a row whose fact must read
    another workflow stands it by naming ``live``)."""
    import shutil

    from vsdd.state import runs as runs_state

    shutil.rmtree(root / ".factory" / "local" / "runs", ignore_errors=True)
    return runs_state.run_open(root, workflow=workflow, cycle="C-1", session="aa-rows")


@pytest.fixture()
def world(tmp_path, monkeypatch):
    plugin_root = tmp_path / "standin-plugin"
    _write_standin_tree(plugin_root)
    root, worktree = make_case_project(tmp_path, "core")
    other = _second_project(tmp_path)
    (root / ".worktrees" / "_integration").mkdir(parents=True, exist_ok=True)
    _stand_live_run(root, "feature")
    yield tmp_path, plugin_root, root, worktree, other, monkeypatch


@pytest.fixture()
def port_world(world, monkeypatch):
    """The world with one live product: started for the rows whose call
    holds ``{port}``, stopped in the fixture's teardown (WR-rules-secrets-15)."""
    _tmp_path, _plugin_root, root, _worktree, _other, monkeypatch = world
    monkeypatch.setattr(gates_env, "SETTLE_SECONDS", 0.3)
    output, start_code = gates_env.start(root, "demo-1", None)
    assert start_code == 0, output
    try:
        yield world, output["port"]
    finally:
        stop_products(root, grace=1.5)


def _run_row(world, row, scope=None, port=None):
    tmp_path, plugin_root, root, worktree, other, monkeypatch = world
    config = root / ".factory" / "factory.toml"
    config.write_text(
        "".join(FACTORIES).replace("{scope}", scope or row["scope"]), encoding="utf-8"
    )
    paths = _paths(root, worktree, plugin_root, other)
    paths["{port}"] = str(port or 28100)
    live = row.get("live")
    if live is not None:
        _stand_live_run(root, live)
    exists = row.get("exists")
    if exists:
        target = Path(_replace(exists, paths))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("{}\n", encoding="utf-8")
    payload = _payload(row, paths)
    entries, env = _entries(row, monkeypatch, plugin_root)
    environment = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
        "HOME": str(tmp_path),
        "AA_JUDGING": env["AA_JUDGING"],
        "AA_JUDGE": env["AA_JUDGE"],
    }
    # For the rows whose call holds {tmp}: that folder is the temporary
    # directory the hook sees, so a `claude-<digits>` part under it is the
    # platform's own folder at its ruled place — the first part below the
    # temporary directory's spelling (fix-tmp-permits-r2-C1-2). The hook
    # runs in this process: tempfile's own global is what paths.tmp_root
    # reads, the environment word is kept beside it for the record.
    saved_tempdir = tempfile.tempdir
    if "{tmp}" in json.dumps(row):
        environment["TMPDIR"] = paths["{tmp}"]
        tempfile.tempdir = paths["{tmp}"]
    try:
        code, out, err = helpers.run_hook(
            payload, "gate", entries=entries, env=environment)
    finally:
        tempfile.tempdir = saved_tempdir
    return code, out, err


DECISION = "permissionDecision"


def _run_row_expect(world, row, port=None):
    code, out, err = _run_row(world, row, port=port)
    kind = row["expect"]
    if kind == "allow":
        assert code == 0, err
        decision = _decision(out)
        assert decision is not None and decision[0] == "allow", (out, err)
        if row["tool"] != "Bash" or not row["call"].lstrip().startswith("vsdd"):
            assert "auto-allow" in decision[1], out
    elif kind == "none":
        assert code == 0, err
        assert out.strip() == "", (out, err)
    elif kind == "ask":
        assert code == 0, err
        decision = _decision(out)
        assert decision is not None and decision[0] == "ask", (out, err)
    elif kind == "advise":
        assert code == 0, err
        assert "advice" in out and DECISION not in out, (out, err)
    elif kind == "block":
        assert code == 10, (out, err)
        assert "vsdd-factory blocked" in err, err


@pytest.mark.parametrize(
    "row_id",
    [row["id"] for row in _load_rows() if not _needs_port(row)],
)
def test_row(world, row_id):
    """Each row whose call holds no ``{port}`` runs through the real hook
    runner with this unit's row and its judging fixtures, and comes out as
    its ``expect`` says — no product started for them
    (WR-rules-secrets-15)."""
    rows = {row["id"]: row for row in _load_rows()}
    _run_row_expect(world, rows[row_id])


@pytest.mark.parametrize(
    "row_id",
    [row["id"] for row in _load_rows() if _needs_port(row)],
)
def test_port_row(port_world, row_id):
    """The rows whose call holds ``{port}``: the same, against the one live
    product the fixture started for them."""
    world, port = port_world
    rows = {row["id"]: row for row in _load_rows()}
    _run_row_expect(world, rows[row_id], port=port)


def _decision(out: str):
    if not out.strip():
        return None
    parsed = json.loads(out)
    specific = parsed.get("hookSpecificOutput", {})
    decision = specific.get(DECISION)
    if decision is None:
        return None
    return decision, specific.get("permissionDecisionReason", "")


def _approved():
    return [row for row in _load_rows() if not row.get("pair")]


def _refusals():
    return [row for row in _load_rows() if row.get("pair")]


def test_pairs():
    """Every refusal names its pair — the approved row it differs from in one
    thing — and only the approved rows may go without one."""
    ids = {row["id"] for row in _load_rows()}
    for row in _load_rows():
        if row["expect"] == "allow":
            continue
        assert row.get("pair"), f"{row['id']} names no pair"
    for row in _refusals():
        assert row["pair"] in ids, row["id"]


def test_closed():
    """The table's ids are the plan's: every refusal has its approved pair,
    and the ids the plan names are all here."""
    ids = [row["id"] for row in _load_rows()]
    assert len(ids) == len(set(ids))
    plan = {
        "read-method", "vsdd-agent", "vsdd-agent-gate", "vsdd-main",
        "vsdd-main-note", "vsdd-main-brief", "test", "test-tail", "test-head-n",
        "filter-grep", "test-spaced", "commit", "commit-message", "git-status",
        "git-rm-file", "git-mv-file", "git-restore-file", "git-rm-recursive", "git-rm-outside", "git-mv-outside", "git-restore-source", "git-clean-f", "git-rm-no-merge-guard",
        "git-rm-other-story", "git-restore-s", "git-rm-glob", "git-rm-magic", "git-restore-magic", "git-rm-folder", "git-rm-recursive-file",
        # the round of 2026-12-05 (fix-git-write-rows r2 and r2-2): a folder, the empty operand, the
        # guard's lone branches, and git's fourth glob character with the pathspec magic beside it
        "git-restore-folder", "git-restore-root", "git-restore-worktree", "git-restore-dot", "git-mv-folder", "git-rm-empty", "git-rm-question", "git-restore-bracket", "git-restore-exclude", "git-restore-backslash", "git-rm-exclude", "git-rm-bracket",
        "git-diff", "git-log", "edit", "edit-write", "edit-po", "workflow",
        "lint", "read-only", "ro-cat", "ro-ls", "ro-rg", "ro-find",
        "edit-tmp", "edit-tmp-edit", "read-tmp", "edit-tmp-other-project",
        "edit-tmp-at-off", "edit-tmp-reviewer", "edit-tmp-main",
        "edit-tmp-no-write-scopes", "edit-tmp-blocked", "read-tmp-at-off",
        "read-tmp-no-read-walls", "read-tmp-other-project", "read-tmp-reviewer",
        "edit-tmp-architect-feature", "edit-tmp-architect-other-workflow",
        "edit-tmp-architect-existing", "edit-tmp-po-feature",
        "read-tmp-no-secrets", "read-tmp-main",
        "edit-tmp-architect-edit", "edit-tmp-architect-in-project",
        "edit-tmp-in-platform-folder", "edit-tmp-in-platform-folder-skills",
        "edit-tmp-architect-in-platform-folder",
        "edit-tmp-architect-in-platform-folder-skills",
        "read-tmp-in-platform-folder", "read-tmp-in-platform-folder-skills",
        "edit-tmp-scratchpad", "read-tmp-scratchpad",
        "edit-tmp-architect-scratchpad",
        "edit-tmp-work-claude", "read-tmp-work-claude",
        "edit-tmp-scratchpad-skills", "read-tmp-scratchpad-skills",
        "edit-tmp-scratchpad-last",
        "edit-tmp-scratchpad-tasks-first", "edit-tmp-scratchpad-old-spelling",
        "edit-tmp-scratchpad-fourth", "edit-tmp-scratchpad-second",
        "read-tmp-scratchpad-tasks-first", "read-tmp-scratchpad-old-spelling",
        "edit-tmp-in-platform-folder-skills-pad-deep",
        "edit-tmp-in-platform-folder-pad-last",
        "scope-test-at-off", "scope-git-at-off", "scope-lint-at-core",
        "cmd-tail-semi", "cmd-tail-curl", "cmd-tail-subst", "cmd-tail-backtick",
        "cmd-tail-redirect", "cmd-tail-pipe-sh", "cmd-tail-sh-c", "cmd-tail-eval",
        "cmd-tail-xargs", "cmd-tail-env", "cmd-tail-assign", "cmd-tail-fused",
        "cd-opt", "cd-relative",
        "cmd-where-src", "cmd-where-other", "cmd-where-absent", "cmd-where-pipe",
        "git-commit-at-root", "git-push", "git-log-config", "git-opt-before",
        "git-opt-after-c", "git-diff-output",
        "git-diff-outside", "git-commit-noverify", "git-adversary",
        "git-no-merge-guard", "edit-main-file", "edit-main-session",
        "edit-link-out", "edit-link-in", "edit-no-write-scopes",
        "edit-no-gate-guard", "edit-advised", "edit-blocked", "wf-scriptpath",
        "wf-script", "wf-resume", "wf-other", "wf-absent", "wf-agent",
        "skill", "skill-agent", "skill-workflow", "skill-other", "skill-absent",
        "skill-bare", "skill-extra-key", "skill-clerk", "skill-unlisted",
        "skill-workflow-agent",
        "vsdd-survey-main", "vsdd-note-at-off", "vsdd-decide", "vsdd-piped",
        "read-py", "read-agents", "read-link", "ro-etc", "ro-updown",
        "ro-delete", "ro-pre", "ro-newer", "ro-no-secrets", "ro-deny-grep",
        "ro-deny-rg", "ro-deny-find", "ro-deny-ls", "filter-grep-r",
        "filter-grep-operand", "filter-head-operand", "callers-clerk",
        "callers-subagent", "callers-other",
        "read-skills", "web-researcher", "web-main",
        "loopback-demo", "loopback-unjudged", "loopback-foreign",
        "loopback-impl", "git-show",
        "ta-branch-contains-head",  # rules-bash, WR-rules-bash-19: the table gained the row
    }
    assert set(ids) == plan, (set(ids) ^ plan)


def test_core_rows_refused_at_off(world):
    """Every core row at ``off``, and every extended row at ``core``: no
    permit — the pairs of the scope rows, run over all of them."""
    rows = {row["id"]: row for row in _load_rows()}
    for row in _approved():
        if row["scope"] == "core":
            code, out, err = _run_row(world, rows[row["id"]], scope="off")
            assert code == 0 and out.strip() == "", (row["id"], out, err)
        if row["scope"] == "extended":
            code, out, err = _run_row(world, rows[row["id"]], scope="core")
            assert code == 0 and out.strip() == "", (row["id"], out, err)


# --- the session start ----------------------------------------------------------


def test_no_notice_for_the_scope(world):
    """A session start no longer calls ``[hooks.rules.auto-allow]`` unknown:
    the key ``init --auto-allow`` wrote is a registered rule's."""
    _tmp_path, _plugin_root, root, _worktree, _other, _monkeypatch = world
    payload = {
        "hook_event_name": "SessionStart",
        "session_id": "sess-start",
        "cwd": str(root),
    }
    code, out, err = helpers.run_hook(payload, "brief", entries=(), env={
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
    })
    assert code == 0, err
    assert "unknown rules" not in out, out
    assert "auto-allow" not in out, out


# --- the launcher ----------------------------------------------------------------


def _launcher_world(tmp_path):
    """A launch copy that holds the stand-in: its source is written to the
    copy's ``py/vsdd/rules/gate_guard.py``, so the stand-in's PLUGIN_ROOT is
    the copy itself, whose ``methods/`` and ``workflows/`` it also carries."""
    launch, plugin = helpers.launch_copy(tmp_path)
    _write_standin_tree(plugin)
    return launch, plugin


LAUNCHER_ROWS = ("read-method", "test", "workflow", "skill")
SHELLS = (
    ("sh", ["/bin/sh"]),
    ("bash", ["bash"]),
    ("dash", ["dash"]),
)


@pytest.mark.parametrize("row_id,shell_name,argv", [
    (row_id, shell_name, argv)
    for row_id in LAUNCHER_ROWS
    for shell_name, argv in SHELLS
])
def test_launcher_row(world, row_id, shell_name, argv):
    """The launcher rows run under sh, bash and dash: the payload on a closed
    stdin, an explicit environment, and the decision on the launcher's
    stdout."""
    tmp_path, _plugin_root, root, worktree, other, monkeypatch = world
    rows = {row["id"]: row for row in _load_rows()}
    row = rows[row_id]
    launch, plugin = _launcher_world(tmp_path / f"copy-{row_id}-{shell_name}")
    from tests.hooks.runner_helpers import launch as run_launch

    payload = _payload(row, _paths(root, worktree, plugin, other))
    environment = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(tmp_path / "events"),
        "HOME": str(tmp_path),
        "LC_ALL": "C",
        "CLAUDE_PLUGIN_ROOT": str(plugin),
        "AA_JUDGING": json.dumps(list(row.get("judging", []) or [])),
        "AA_JUDGE": "{}",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    done = run_launch(
        argv[0],
        launch,
        ["hook", "gate"],
        Path(payload["cwd"]),
        stdin_text=json.dumps(payload),
        env=environment,
    )
    assert done.returncode == 0, (done.stdout, done.stderr)
    decision = _decision(done.stdout)
    assert decision is not None and decision[0] == "allow", (done.stdout, done.stderr)


# --- direct checks of the vsdd row's grant matrix -------------------------------


def test_vsdd_grant_matrix(world, monkeypatch):
    """The ``vsdd`` row permits when gate-guard grants the call; for the main
    session below ``core`` only through the group ``read``."""
    tmp_path, plugin_root, root, _worktree, _other, monkeypatch = world
    _install_standin(monkeypatch, plugin_root)
    from vsdd.hooks.model import RuleConfig
    from vsdd.rules import auto_allow

    def attempt(command, scope, caller=""):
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
            payload["agent_id"] = "a"
        ctx = Ctx(payload, {
            "VSDD_FACTORY_ROOT": str(root),
            "HOME": str(tmp_path),
        }, "gate", str(root))
        return auto_allow.check(ctx, RuleConfig(options={"scope": scope}))

    monkeypatch.setenv("AA_JUDGING", json.dumps(["merge-guard"]))
    assert attempt("vsdd status", "off").reason == "auto-allow (off): vsdd"
    assert attempt("vsdd note x", "off") is None
    assert attempt("vsdd note x", "core").reason == "auto-allow (core): vsdd"
    assert attempt("vsdd checkpoint brief", "core") is not None
    assert attempt("vsdd survey story", "core", "vsdd-factory:implementer") is None
    assert attempt("vsdd -C '%s' config --json" % root, "off",
                   "vsdd-factory:implementer").reason == "auto-allow (off): vsdd"
    assert attempt("vsdd -C '%s' gate green --story S-1.02" % root, "off",
                   "vsdd-factory:implementer") is not None
    assert attempt("vsdd decide x", "core") is None
    assert attempt("vsdd status | cat", "core") is None
