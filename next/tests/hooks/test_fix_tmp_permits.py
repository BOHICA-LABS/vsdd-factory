"""The scratch-file row of ORCH-468 (way (A)): what the auto-allow rule
answers for a builder's scratch file under the temporary directory, and
what stays out of the row.

The cells fire the real hook runner in the world
``tests/hooks/test_builder_sentence_permits.py`` builds — its ``world``
fixture and its helpers are imported, nothing there is edited — with the
judging stand-ins of ``tests/hooks/test_auto_allow_rows.py`` (a ``judges``
that answers from the environment). The target of every positive cell is a
file under the temporary directory that lies in no factory project; the
ruling's other limbs are each refused somewhere below: the second factory
project under the temporary directory, a link whose destination is
elsewhere, a device path, the platform's own directory spelled outside the
temporary directory, the scope ``off``, a judged rule silent and a judged
rule blocking. At ``core`` and ``extended``, for the implementer and the
test-writer — the callers whose rows grant ``git-commit``.

Measured on the round's base 99da6fec, 2026-12-04, before the product
changed: the positive cells (1 to 4) answered no decision — exit 0 and
nothing on stdout, the first confirmer's measure of fix-builder-sentence
again; the negative cells (5 to 12) answered as they still must. A break
of the row turns the cells its ``tests`` name.

The architect's change analysis (ORCH-493, the ruling of 2026-12-05) is
measured through the real hook launcher — a launch copy, the real
registry, no stand-in, no allowed tools, at ``core`` and at ``extended``:
the Write of a NEW file under the temporary directory and the closing
``vsdd feature route --run <id> --delta-file <tmp>/<name>.json`` answer
``allow`` while the project's one live run is of the workflow
``feature``; the same Write in a run of another workflow and the
product-owner's Write in a feature run get no permit. On the round's base
the Write answered exit 0 and no decision, the ruling's gap.

The platform's own folder of the temporary directory is measured too (the
ruling of 2026-12-05 on fix-tmp-permits-C1-3): nothing of the scratch
permit — the scratch row, the tmp-read row or the architect's create fact —
reaches `claude-<digits>/`, except under a `scratchpad` folder inside it,
where every answer is as it is outside the folder.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import types
import uuid
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_auto_allow_rows import ROW, STORY
from tests.hooks.test_builder_sentence_permits import SCOPES, world  # noqa: F401,F811
from tests.hooks.test_method_command_spelling_permits import (
    CALLERS,
    _project,
)
from vsdd.hooks import paths, registry
from vsdd.hooks.model import Ctx, RuleEntry
from vsdd.rules.auto_allow import _platform_folder_permits, _tmp_folds

WRITE_ROW = next(e for e in registry.RULES if e.id == "write-scopes")
READ_ROW = next(e for e in registry.RULES if e.id == "read-walls")

FULL_EDIT_JUDGING = ("write-scopes", "gate-guard")
FULL_READ_JUDGING = ("read-walls", "secrets")

#: The architect's row (ORCH-493): the one caller whose delta-analysis
#: Write this round's second fact names, beside the product-owner its
#: refusal cell asks for.
ARCHITECT = "vsdd-factory:architect"
PRODUCT_OWNER = "vsdd-factory:product-owner"

#: A builder's row (ORCH-468): the caller the platform-folder cells measure,
#: whose row grants `git-commit`.
IMPLEMENTER = "vsdd-factory:implementer"


def _reset_runs(root):
    """The runs of ``root`` emptied — the posture ``no live run`` is the
    cell's own doing (fix-tmp-permits-C2-1)."""
    import shutil

    shutil.rmtree(Path(root) / ".factory" / "local" / "runs", ignore_errors=True)


def _open_live_run(root, workflow="feature"):
    """The runs of ``root`` reset to exactly one live run, of ``workflow``,
    by the real runs store — the record the architect's create fact reads
    through ``vsdd.state.runs`` (ORCH-493). The reset makes each cell's
    posture exact: the world's roots are shared by the module's tests, and
    the fact reads the one live run, whatever ran before."""
    from vsdd.state import runs as runs_state

    _reset_runs(root)
    return runs_state.run_open(root, workflow=workflow, cycle="C-1",
                               session="ftp-architect")


def _open_second_live_run(root, workflow="discover"):
    """A second live run, of ``workflow``, beside the one `_open_live_run`
    stood — two runs live at once, the posture the create fact's
    one-live-run test refuses (ORCH-493; fix-tmp-permits-C2-1)."""
    from vsdd.state import runs as runs_state

    return runs_state.run_open(root, workflow=workflow, cycle="C-1",
                               session="ftp-architect-two")


def _delta_target(tmp: Path, tag: str) -> Path:
    """The architect's new file for one cell: a folder of the cell's own
    under this test's world (`tmp`), named by `tag` so no two cells meet on
    one path — never a fixed name in the shared /tmp, and no path under the
    temporary directory removed that the test did not make
    (fix-tmp-permits-C2-2). The folder is created by no test — the launcher
    only decides, it writes nothing."""
    return tmp / "architect-delta" / f"{tag}.json"


def _launcher_probe(tmp, root, tag, tool, tool_input, caller):
    """One PreToolUse call through the real hook launcher — a launch copy
    under ``tmp``, the real registry, no stand-in, no allowed tools — as
    ``test_auto_allow_rows.test_launcher_row`` plays it. ``tag`` names the
    copy's folder, one test's own. ``(code, stdout, stderr)`` of the
    launcher's run."""
    launch, plugin = helpers.launch_copy(tmp / f"launcher-copy-{tag}")
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "ftp-arch",
        "cwd": str(root),
        "permission_mode": "default",
        "agent_type": caller,
        "agent_id": "ftp-arch",
        "tool_input": tool_input,
    }
    environment = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
        "HOME": str(tmp),
        "LC_ALL": "C",
        "CLAUDE_PLUGIN_ROOT": str(plugin),
        # the launcher's temporary directory is this world's own, so the
        # platform-folder cells name <temporary directory>/claude-<digits>/
        # at its ruled place — the first part below the spelling
        # (fix-tmp-permits-r2-C1-2)
        "TMPDIR": str(tmp),
        # the launcher's python runs the plugin's package: no bytecode under
        # next/plugins (ORCH-234), as the rows test's launcher cell keeps it
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    done = helpers.launch("sh", launch, ["hook", "gate"], Path(root),
                          stdin_text=json.dumps(payload), env=environment)
    return done.returncode, done.stdout, done.stderr


def _decision_of(out: str):
    if not out.strip():
        return None
    parsed = json.loads(out)
    specific = parsed.get("hookSpecificOutput", {})
    return (specific.get("permissionDecision"),
            specific.get("permissionDecisionReason", ""))


def _spellings() -> tuple[tuple[str, Path], ...]:
    """The distinct resolved spellings of the temporary directory:
    ``paths.tmp_root()`` and ``paths.slash_tmp()`` — the same directory on
    Linux, two spellings where the platform separates them."""
    seen: set[str] = set()
    found: list[tuple[str, Path]] = []
    for label, base in (("tmp-root", paths.tmp_root()),
                        ("slash-tmp", paths.slash_tmp())):
        if str(base) not in seen:
            seen.add(str(base))
            found.append((label, base))
    return tuple(found)


SCRATCH_RELATIVE = ("fttp-scratch", "x", "note.md")


def _scratch_target(tmp: Path) -> Path:
    """The scratch file of the round's positive cells: under the temporary
    directory (the world's own temp root), in no project — and its `x`
    folder made by no test: a folder is made by the write (cell 1)."""
    return tmp.joinpath(*SCRATCH_RELATIVE)


def _forced_gate(rule_id: str) -> RuleEntry:
    """A judging stand-in of the rows test's own shape: a gate rule of
    ``rule_id`` that decides nothing unless ``FTTP_FORCE`` names it. The
    module is filed under its own slug for the length of the session — the
    slug is this test file's alone."""
    slug = "vsdd.rules.fttp_gate_" + rule_id.replace("-", "_")
    module = types.ModuleType(slug)

    def check(ctx, cfg=None, _rule_id=rule_id):
        force = json.loads(ctx.env.get("AA_JUDGE", "{}")).get(_rule_id, "")
        if force == "block":
            from vsdd.hooks.model import Block

            return Block("blocked", f"blocked by {_rule_id}", "the way out")
        return []

    module.check = check
    sys.modules[slug] = module
    return RuleEntry(
        id=rule_id,
        on=(("PreToolUse", ("Bash", "Edit", "Write", "Read", "Workflow")),),
        kind="gate",
        fail="closed",
        module=slug,
    )


def _probe(world, tool, tool_input, caller, scope, judging, entries=(ROW,),  # noqa: F811
           force=None, root=None, extra_env=None):
    """One PreToolUse call through the real hook runner, with the given
    entries and judging — the environment
    ``test_builder_sentence_permits._fire`` stands, grown by the judging
    and forcing of the row's cells. The decision is ``(decision, reason)``
    or ``None``."""
    _tmp, built = world
    scope_roots = built.get(scope)
    if root is None:
        root = scope_roots[0]
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "ftp-1",
        "cwd": str(root),
        "permission_mode": "default",
        "agent_type": caller,
        "agent_id": "ftp-1",
        "tool_input": tool_input,
    }
    environment = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
        "HOME": str(Path(root).parent),
        "AA_JUDGING": json.dumps(list(judging)),
        "AA_JUDGE": json.dumps(force or {}),
    }
    if extra_env:
        environment.update(extra_env)
    code, out, err = helpers.run_hook(payload, "gate", entries=list(entries),
                                      env=environment)
    assert code in (0, 10), (out, err)
    decision = None
    if out.strip():
        parsed = json.loads(out)
        specific = parsed.get("hookSpecificOutput", {})
        decision = (specific.get("permissionDecision"),
                    specific.get("permissionDecisionReason", ""))
    return code, decision, err


def _allow(code, decision, err, scope, row="edit"):
    assert code == 0, err
    assert decision is not None and decision[0] == "allow", (decision, err)
    assert f"auto-allow ({scope}): {row}" in decision[1], decision


# --- the row over the round's own scratch file ---------------------------------


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_write_of_a_new_scratch_file_is_permitted(world, scope, caller):  # noqa: F811
    """The Write of `<scratch>/x/note.md`, whose folder does not exist, by a
    builder whose row grants `git-commit`: the row `edit` permits, where
    write-scopes and gate-guard judge."""
    _tmp, _built = world
    target = _scratch_target(_tmp)
    assert not target.parent.exists(), target
    code, decision, err = _probe(world, "Write",
                                 {"file_path": str(target), "content": "hi\n"},
                                 caller, scope, FULL_EDIT_JUDGING)
    _allow(code, decision, err, scope)


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_edit_of_the_scratch_file_is_permitted(world, scope, caller):  # noqa: F811
    """The Edit of the same scratch file: the row `edit` permits."""
    _tmp, _built = world
    target = _scratch_target(_tmp)
    code, decision, err = _probe(world, "Edit",
                                 {"file_path": str(target), "old": "hi",
                                  "new": "ho"},
                                 caller, scope, FULL_EDIT_JUDGING)
    _allow(code, decision, err, scope)


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_read_back_is_permitted_by_tmp_read(world, scope, caller):  # noqa: F811
    """The Read of the scratch file back: the row of its own, `tmp-read`,
    permits, where read-walls and secrets judge."""
    _tmp, _built = world
    target = _scratch_target(_tmp)
    code, decision, err = _probe(world, "Read", {"file_path": str(target)},
                                 caller, scope, FULL_READ_JUDGING)
    _allow(code, decision, err, scope, row="tmp-read")


@pytest.mark.parametrize("spelling, base", _spellings())
@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_spellings_of_the_temporary_base(world, scope, caller,  # noqa: F811
                                             spelling, base):
    """The same three acts with the target spelled under the resolved
    temporary directory's own spellings — ``paths.tmp_root()`` and
    ``paths.slash_tmp()``; the deduped spellings are played, which are one
    where the machine gives the directory one spelling."""
    _tmp, _built = world
    target = base / "fttp-spelled" / "note.md"
    code, decision, err = _probe(
        world, "Write", {"file_path": str(target), "content": "hi\n"},
        caller, scope, FULL_EDIT_JUDGING)
    _allow(code, decision, err, scope)
    code, decision, err = _probe(world, "Edit",
                                 {"file_path": str(target), "old": "hi",
                                  "new": "ho"},
                                 caller, scope, FULL_EDIT_JUDGING)
    _allow(code, decision, err, scope)
    code, decision, err = _probe(world, "Read", {"file_path": str(target)},
                                 caller, scope, FULL_READ_JUDGING)
    _allow(code, decision, err, scope, row="tmp-read")


# --- the architect's change analysis (ORCH-493) ---------------------------------


@pytest.mark.parametrize("scope", SCOPES)
def test_the_architects_delta_write_through_the_launcher(world, scope):  # noqa: F811
    """The architect's Write of the change analysis — a NEW file under the
    temporary directory (methods/delta-analysis.md step 3) — through the
    real hook launcher, the real registry, no allowed tools, while the
    project's one live run is of the workflow `feature`: the row `edit`
    permits (ORCH-493, the ruling of 2026-12-05; on the round's base the
    same call answered exit 0 and no decision)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    _open_live_run(root)
    target = _delta_target(_tmp, f"delta-write-{scope}")
    code, out, err = _launcher_probe(
        _tmp, root, f"delta-write-{scope}", "Write",
        {"file_path": str(target), "content": "{}\n"}, ARCHITECT)
    assert code == 0, (out, err)
    decision = _decision_of(out)
    assert decision is not None and decision[0] == "allow", (out, err)
    assert "auto-allow" in decision[1] and "edit" in decision[1], decision


@pytest.mark.parametrize("scope", SCOPES)
def test_the_architects_route_closing_call_through_the_launcher(world, scope):  # noqa: F811
    """The closing `vsdd feature route --run <id> --delta-file <tmp>/<name>.
json` by the architect through the real launcher, the live feature run
    open: the row `vsdd` permits — gate-guard grants `route` for the
    architect's row, and the read walls do not refuse the temporary
    argument (ORCH-493)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    record = _open_live_run(root)
    target = _delta_target(_tmp, f"delta-route-{scope}")
    code, out, err = _launcher_probe(
        _tmp, root, f"delta-route-{scope}", "Bash",
        {"command": f"vsdd feature route --run {record['id']} --delta-file {target}"},
        ARCHITECT)
    assert code == 0, (out, err)
    decision = _decision_of(out)
    assert decision is not None and decision[0] == "allow", (out, err)
    # the reason of a granted vsdd call is the runner's caller-marker one,
    # not the permit's own: it names the vsdd call and carries the marker
    assert "vsdd" in decision[1], decision


@pytest.mark.parametrize("scope", SCOPES)
def test_the_architects_delta_write_in_another_workflow_gets_no_permit(world, scope):  # noqa: F811
    """The same Write while the project's one live run is of the workflow
    `cycle`: no permit — the fact names the workflow `feature` and nothing
    wider (ORCH-493)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    _open_live_run(root, "cycle")
    target = _delta_target(_tmp, f"delta-cycle-{scope}")
    code, out, err = _launcher_probe(
        _tmp, root, f"delta-cycle-{scope}", "Write",
        {"file_path": str(target), "content": "{}\n"}, ARCHITECT)
    assert code == 0, (out, err)
    assert out.strip() == "", (out, err)


@pytest.mark.parametrize("scope", SCOPES)
def test_the_architects_delta_write_with_two_live_runs_gets_no_permit(world, scope):  # noqa: F811
    """The same Write while TWO runs are live at once, `feature` and
    `discover`: no permit — the fact takes exactly one live run and nothing
    wider (ORCH-493; the gap fix-tmp-permits-C2-1 (2), pinned by the break
    row `ftp-architect-one-live-widened`, which this cell turns)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    _open_live_run(root)
    _open_second_live_run(root)
    target = _delta_target(_tmp, f"delta-two-live-{scope}")
    code, out, err = _launcher_probe(
        _tmp, root, f"delta-two-live-{scope}", "Write",
        {"file_path": str(target), "content": "{}\n"}, ARCHITECT)
    assert code == 0, (out, err)
    assert out.strip() == "", (out, err)


@pytest.mark.parametrize("scope", SCOPES)
def test_the_architects_delta_write_with_no_live_run_gets_no_permit(world, scope):  # noqa: F811
    """The same Write with the runs emptied: no permit — a live run that
    cannot be read, or none, permits nothing (ORCH-3; the gap
    fix-tmp-permits-C2-1 (2), pinned by the break row
    `ftp-architect-no-live-permits`, which this cell turns)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    _reset_runs(root)
    target = _delta_target(_tmp, f"delta-no-live-{scope}")
    code, out, err = _launcher_probe(
        _tmp, root, f"delta-no-live-{scope}", "Write",
        {"file_path": str(target), "content": "{}\n"}, ARCHITECT)
    assert code == 0, (out, err)
    assert out.strip() == "", (out, err)


@pytest.mark.parametrize("scope", SCOPES)
def test_the_product_owners_delta_write_gets_no_permit(world, scope):  # noqa: F811
    """The product-owner's Write of the same new file under the temporary
    directory, in a feature run: no permit — the fact names the architect's
    row and nothing wider (ORCH-493)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    _open_live_run(root)
    target = _delta_target(_tmp, f"delta-owner-{scope}")
    code, out, err = _launcher_probe(
        _tmp, root, scope, "Write",
        {"file_path": str(target), "content": "{}\n"}, PRODUCT_OWNER)
    assert code == 0, (out, err)
    assert out.strip() == "", (out, err)


# --- what the row still keeps out ----------------------------------------------


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_worktree_scratch_write_stays_blocked(world, scope, caller):  # noqa: F811
    """The Write of `scratch.py` at the worktree's root: write-scopes still
    refuses it (`unclassified`, its remedy under the temporary directory) —
    the row gives no permit past the block."""
    _tmp, built = world
    root, worktree, _printed = built[scope]
    code, _decision, err = _probe(
        world, "Write", {"file_path": str(worktree / "scratch.py"),
                         "content": "1\n"},
        caller, scope, FULL_EDIT_JUDGING, entries=[WRITE_ROW, ROW])
    assert code == 10, err
    assert "write-scopes/" in err, err
    assert "scratch files go under" in err, err


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_device_file_gets_no_permit(world, scope, caller):  # noqa: F811
    """The Write of `/dev/null`: a device path is of region `outside`, and
    the row answers nothing."""
    _tmp, _built = world
    code, decision, err = _probe(world, "Write",
                                 {"file_path": "/dev/null", "content": "1\n"},
                                 caller, scope, FULL_EDIT_JUDGING)
    assert code == 0, err
    assert decision is None, (decision, err)


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_platform_memory_file_gets_no_permit(world, scope, caller):  # noqa: F811
    """The Write of a file under the platform's own directory, spelled
    outside the temporary directory as the platform keeps it: of region
    `outside` for this caller, the row answers nothing."""
    _tmp, _built = world
    config = "/fttp-home/.fttp-claude-config"
    target = f"{config}/projects/-fttp-note/memory.md"
    code, decision, err = _probe(
        world, "Write", {"file_path": target, "content": "1\n"},
        caller, scope, FULL_EDIT_JUDGING,
        extra_env={"CLAUDE_CONFIG_DIR": config})
    assert code == 0, err
    assert decision is None, (decision, err)


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_file_of_a_second_project_gets_no_permit(world, scope, caller):  # noqa: F811
    """A file of a second factory project that stands under the temporary
    directory: no permit — through the real hook the context's project is
    found from the target first, so the file reads of the second project's
    own region and the fact keeps out on its region test. The walls' own
    read answer stands beside it: silent."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    holder = _tmp / "fttp-second"
    holder.mkdir(exist_ok=True)
    second = helpers.make_project(holder, story=STORY)
    (second / ".factory" / "factory.toml").write_text(
        'schema = 1\n\n[hooks.rules.auto-allow]\nscope = "core"\n',
        encoding="utf-8")
    target = second / "src" / "lib.rs"
    code, decision, err = _probe(
        world, "Write", {"file_path": str(target), "content": "1\n"},
        caller, scope, FULL_EDIT_JUDGING)
    assert code == 0, err
    assert decision is None, (decision, err)
    code, decision, err = _probe(
        world, "Read", {"file_path": str(target)},
        caller, scope, FULL_READ_JUDGING)
    assert code == 0, err
    assert decision is None, (decision, err)
    code, decision, err = _probe(
        world, "Read", {"file_path": str(target)},
        caller, scope, FULL_READ_JUDGING, entries=[READ_ROW, ROW])
    assert code == 0, err
    assert decision is None, (decision, err)
    assert root, root


def test_the_project_test_holds_the_second_project_of_region_tmp(world):  # noqa: F811
    """The second project under the temporary directory, measured at the
    fact with the caller's own project stood in as the context's (the
    posture the fork measured: the second project's file is of region `tmp`
    for this caller): the project test is what answers no permit — without
    it the row would approve a builder's write into another project."""
    from types import SimpleNamespace

    from vsdd.rules.auto_allow import _scratch_file

    _tmp, built = world
    root, worktree, _printed = built["core"]
    holder = _tmp / "fttp-second"
    holder.mkdir(exist_ok=True)
    second = helpers.make_project(holder, story=STORY)
    (second / ".factory" / "factory.toml").write_text(
        'schema = 1\n\n[hooks.rules.auto-allow]\nscope = "core"\n',
        encoding="utf-8")
    (second / "src").mkdir(exist_ok=True)
    target = second / "src" / "lib.rs"
    payload = {
        "hook_event_name": "PreToolUse", "tool_name": "Write",
        "session_id": "ftp-2", "cwd": str(worktree),
        "permission_mode": "default",
        "agent_type": "vsdd-factory:implementer", "agent_id": "ftp-2",
        "tool_input": {"file_path": str(worktree / "src" / "stats.py"),
                       "content": "1\n"},
    }
    ctx = Ctx(payload, {"VSDD_FACTORY_ROOT": str(root), "HOME": str(_tmp)},
              "gate", str(root))
    forms = paths.forms_of(
        Path(target), ctx.project, where=ctx.cwd, plugin_root="", raw=None)
    assert forms and all(form.region == "tmp" for form in forms), \
        [(str(f.path), f.region) for f in forms]
    stand_in = SimpleNamespace(
        target_literal=Path(target), row=ctx.row, project=ctx.project,
        cwd=ctx.cwd, env=dict(ctx.env), tool="Write",
        tool_input={"file_path": str(target), "content": "1\n"},
    )
    assert _scratch_file(stand_in) is False, target
    scratch = _scratch_target(_tmp)
    own = SimpleNamespace(
        target_literal=Path(scratch), row=ctx.row, project=ctx.project,
        cwd=ctx.cwd, env=dict(ctx.env), tool="Write",
        tool_input={"file_path": str(scratch), "content": "1\n"},
    )
    assert _scratch_file(own) is True, scratch


def test_the_architects_create_fact_answers_false_for_a_target_in_a_second_project(world):  # noqa: F811
    """The create fact stood at directly — the context's project is the
    caller's own, the target a NEW file of a second factory project under
    the temporary directory, one live feature run open: False. The project
    fact (a2) is load-bearing in the create fact too (the gap
    fix-tmp-permits-C2-1 (4), pinned by the break row
    `ftp-architect-project-dropped`, which this cell turns)."""
    from types import SimpleNamespace

    from vsdd.rules.auto_allow import _architect_delta_create

    _tmp, built = world
    root, _worktree, _printed = built["core"]
    _open_live_run(root)
    holder = _tmp / "fttp-second"
    holder.mkdir(exist_ok=True)
    second = helpers.make_project(holder, story=STORY)
    (second / ".factory" / "factory.toml").write_text(
        'schema = 1\n\n[hooks.rules.auto-allow]\nscope = "core"\n',
        encoding="utf-8")
    (second / "src").mkdir(exist_ok=True)
    target = second / "src" / "delta.json"
    # the context is built on the caller's own file — `Ctx.project` is found
    # from the target first, and the cell freezes the caller's own project —
    # while the stand-in judges the second project's new file
    payload = {
        "hook_event_name": "PreToolUse", "tool_name": "Write",
        "session_id": "ftp-4", "cwd": str(root),
        "permission_mode": "default",
        "agent_type": ARCHITECT, "agent_id": "ftp-4",
        "tool_input": {"file_path": str(root / "src" / "x.py"),
                       "content": "1\n"},
    }
    ctx = Ctx(payload, {"VSDD_FACTORY_ROOT": str(root), "HOME": str(_tmp)},
              "gate", str(root))
    stand_in = SimpleNamespace(
        target=Path(target), target_literal=Path(target), row=ctx.row,
        project=ctx.project, cwd=ctx.cwd, env=dict(ctx.env), tool="Write",
        tool_input={"file_path": str(target), "content": "{}\n"},
    )
    assert not target.exists(), target
    assert _architect_delta_create(stand_in) is False, target


def test_the_architects_create_fact_answers_false_when_the_runs_store_raises(world, monkeypatch):  # noqa: F811
    """The create fact stood at directly, `vsdd.state.runs.runs_list` made
    to raise: False — a live run that cannot be read permits nothing
    (ORCH-3; the gap fix-tmp-permits-C2-1 (2), pinned by the break row
    `ftp-architect-unreadable-permits`, which this cell turns)."""
    from types import SimpleNamespace

    from vsdd.rules.auto_allow import _architect_delta_create
    from vsdd.state import runs as runs_state

    _tmp, built = world
    root, _worktree, _printed = built["core"]
    _open_live_run(root)
    target = _delta_target(_tmp, "delta-runs-raise")

    def broken(project, *, live):
        raise RuntimeError("the runs store cannot be read")

    monkeypatch.setattr(runs_state, "runs_list", broken)
    payload = {
        "hook_event_name": "PreToolUse", "tool_name": "Write",
        "session_id": "ftp-5", "cwd": str(root),
        "permission_mode": "default",
        "agent_type": ARCHITECT, "agent_id": "ftp-5",
        "tool_input": {"file_path": str(target), "content": "{}\n"},
    }
    ctx = Ctx(payload, {"VSDD_FACTORY_ROOT": str(root), "HOME": str(_tmp)},
              "gate", str(root))
    stand_in = SimpleNamespace(
        target=Path(target), target_literal=Path(target), row=ctx.row,
        project=ctx.project, cwd=ctx.cwd, env=dict(ctx.env), tool="Write",
        tool_input={"file_path": str(target), "content": "{}\n"},
    )
    assert _architect_delta_create(stand_in) is False, target


def test_the_architects_create_fact_answers_false_when_the_project_is_none(world):  # noqa: F811
    """The create fact stood at directly, the context's project stood in as
    None, the target a NEW file under this world's own temporary directory
    that nobody creates: False — the fact's own `project is None` branch is
    load-bearing (fix-tmp-permits-r2-C1-1), the architect's twin of the
    scratch fact's `ftp-project-none-permits`: through the hook the
    context's project falls back to the session root and only a stand-in
    reaches the branch."""
    from types import SimpleNamespace

    from vsdd.rules.auto_allow import _architect_delta_create

    _tmp, built = world
    root, _worktree, _printed = built["core"]
    _open_live_run(root)
    target = _delta_target(_tmp, "delta-project-none")
    payload = {
        "hook_event_name": "PreToolUse", "tool_name": "Write",
        "session_id": "ftp-6", "cwd": str(root),
        "permission_mode": "default",
        "agent_type": ARCHITECT, "agent_id": "ftp-6",
        "tool_input": {"file_path": str(target), "content": "{}\n"},
    }
    ctx = Ctx(payload, {"VSDD_FACTORY_ROOT": str(root), "HOME": str(_tmp)},
              "gate", str(root))
    stand_in = SimpleNamespace(
        target=Path(target), target_literal=Path(target), row=ctx.row,
        project=None, cwd=ctx.cwd, env=dict(ctx.env), tool="Write",
        tool_input={"file_path": str(target), "content": "{}\n"},
    )
    assert not target.exists(), target
    assert _architect_delta_create(stand_in) is False, target


# --- the platform's own folder of the temporary directory -----------------------
#
# The ruling of 2026-12-05 on fix-tmp-permits-C1-3: the scratch permit does
# not reach `<temporary directory>/claude-<digits>/`, the folder where the
# platform keeps its sessions' task outputs and its bundled skills — except
# under a `scratchpad` folder inside it, where the platform tells a session
# to keep its own temporary files. The cells below measure the answer through
# the real launcher and hold it.


def _platform_target(tmp: Path, folder: str, name: str) -> Path:
    """A target under the platform's own folder of this world's temporary
    directory — `claude-<uid>/<project>/<session>/<folder>/<name>`, the
    project's part the platform's spelling of a working directory (a leading
    `-`, fix-tmp-permits-r2-C1-2), the middle parts named with `uuid` so no
    other process meets the path. The test creates nothing there and removes
    nothing: the launcher only decides."""
    return (tmp / f"claude-{os.getuid()}" / ("-" + uuid.uuid4().hex)
            / uuid.uuid4().hex / folder / name)


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("folder", ("tasks", "bundled-skills"))
def test_a_write_under_the_platforms_own_folder_gets_no_permit(world, scope, folder):  # noqa: F811
    """The implementer's Write under the platform's own folder of the
    temporary directory, `claude-<uid>/.../<folder>/`: no decision — the
    scratch permit does not reach the sessions' task outputs or the bundled
    skills (the ruling of 2026-12-05 on fix-tmp-permits-C1-3; held by the
    break row `ftp-platform-folder-permitted`). Measured on the round's
    base a6160e9b the same call answered `allow (core): edit` — the measure
    fix-tmp-permits-C1-3 recorded."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    target = _platform_target(_tmp, folder, "x.md")
    code, out, err = _launcher_probe(
        _tmp, root, f"platform-write-{folder}-{scope}", "Write",
        {"file_path": str(target), "content": "hi\n"}, IMPLEMENTER)
    assert code == 0, (out, err)
    assert out.strip() == "", (out, err)


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("folder", ("tasks", "bundled-skills"))
def test_a_read_under_the_platforms_own_folder_gets_no_permit(world, scope, folder):  # noqa: F811
    """The implementer's Read under the platform's own folder: no decision,
    the tmp-read row held out with the scratch row (the ruling of
    2026-12-05 on fix-tmp-permits-C1-3; held by the break row
    `ftp-platform-folder-permitted`)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    target = _platform_target(_tmp, folder, "x.md")
    code, out, err = _launcher_probe(
        _tmp, root, f"platform-read-{folder}-{scope}", "Read",
        {"file_path": str(target)}, IMPLEMENTER)
    assert code == 0, (out, err)
    assert out.strip() == "", (out, err)


@pytest.mark.parametrize("scope", SCOPES)
def test_the_architects_write_under_the_platforms_own_folder_gets_no_permit(world, scope):  # noqa: F811
    """The architect's Write of a NEW change analysis under the platform's
    own folder, one live feature run open: no decision — the create fact
    rests on the shared region fact (the ruling of 2026-12-05 on
    fix-tmp-permits-C1-3; held by the break row
    `ftp-platform-folder-permitted`)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    _open_live_run(root)
    target = _platform_target(_tmp, "tasks", "analysis.json")
    code, out, err = _launcher_probe(
        _tmp, root, f"platform-architect-{scope}", "Write",
        {"file_path": str(target), "content": "{}\n"}, ARCHITECT)
    assert code == 0, (out, err)
    assert out.strip() == "", (out, err)


@pytest.mark.parametrize("scope", SCOPES)
def test_a_write_under_a_scratchpad_of_the_platforms_folder_answers_as_today(world, scope):  # noqa: F811
    """The implementer's Write under a `scratchpad` folder INSIDE the
    platform's own folder — the place the platform tells a session to keep
    its temporary files: the row `edit` permits, as outside the folder
    (the ruling's one exception, 2026-12-05; held by the break row
    `ftp-platform-scratchpad-folded`). The launcher's answer is as the
    first round measured it under that folder (fix-tmp-permits-C1-3)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    target = _platform_target(_tmp, "scratchpad", "x.md")
    code, out, err = _launcher_probe(
        _tmp, root, f"platform-pad-write-{scope}", "Write",
        {"file_path": str(target), "content": "hi\n"}, IMPLEMENTER)
    assert code == 0, (out, err)
    decision = _decision_of(out)
    assert decision is not None and decision[0] == "allow", (out, err)
    assert "auto-allow" in decision[1] and "edit" in decision[1], decision


@pytest.mark.parametrize("scope", SCOPES)
def test_a_read_under_a_scratchpad_of_the_platforms_folder_answers_as_today(world, scope):  # noqa: F811
    """The implementer's Read of a file under a `scratchpad` folder inside
    the platform's own folder: the row `tmp-read` permits, as outside the
    folder (the ruling's one exception, 2026-12-05; held by the break row
    `ftp-platform-scratchpad-folded`)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    target = _platform_target(_tmp, "scratchpad", "x.md")
    code, out, err = _launcher_probe(
        _tmp, root, f"platform-pad-read-{scope}", "Read",
        {"file_path": str(target)}, IMPLEMENTER)
    assert code == 0, (out, err)
    decision = _decision_of(out)
    assert decision is not None and decision[0] == "allow", (out, err)
    assert "auto-allow" in decision[1] and "tmp-read" in decision[1], decision


@pytest.mark.parametrize("scope", SCOPES)
def test_the_architects_write_under_a_scratchpad_answers_as_today(world, scope):  # noqa: F811
    """The architect's Write of a NEW change analysis under a `scratchpad`
    folder inside the platform's own folder, one live feature run open: the
    row `edit` permits, as outside the folder (the ruling's one exception,
    2026-12-05; held by the break row `ftp-platform-scratchpad-folded`)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    _open_live_run(root)
    target = _platform_target(_tmp, "scratchpad", "analysis.json")
    code, out, err = _launcher_probe(
        _tmp, root, f"platform-pad-architect-{scope}", "Write",
        {"file_path": str(target), "content": "{}\n"}, ARCHITECT)
    assert code == 0, (out, err)
    decision = _decision_of(out)
    assert decision is not None and decision[0] == "allow", (out, err)
    assert "auto-allow" in decision[1] and "edit" in decision[1], decision


@pytest.mark.parametrize("scope", ("core", "extended"))
def test_a_write_named_by_slash_tmp_under_the_platforms_folder_gets_no_permit(world, scope):  # noqa: F811
    """The implementer's Write under the platform's own folder spelled by
    `paths.slash_tmp()` — /tmp/claude-<uid>/<run>/<session>/tasks/ — while
    the launcher's temporary directory is this world's own, as
    `_launcher_probe` gives it: no decision (fix-tmp-permits-r2-C1-2 (d);
    held by the break row `ftp-platform-slash-tmp-dropped`). The real folder
    /tmp/claude-<uid>/ is never written: the launcher only decides, and the
    parts are named with `uuid` so no other process meets the path."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    target = (paths.slash_tmp() / f"claude-{os.getuid()}" / uuid.uuid4().hex
              / uuid.uuid4().hex / "tasks" / "x.md")
    code, out, err = _launcher_probe(
        _tmp, root, f"slash-tmp-write-{scope}", "Write",
        {"file_path": str(target), "content": "hi\n"}, IMPLEMENTER)
    assert code == 0, (out, err)
    assert out.strip() == "", (out, err)


@pytest.mark.parametrize("scope", ("core", "extended"))
def test_a_read_named_by_slash_tmp_under_the_platforms_folder_gets_no_permit(world, scope):  # noqa: F811
    """The implementer's Read of the same /tmp-spelled form, the launcher's
    temporary directory at the world's own: no decision — the tmp-read row
    is held out with the scratch row (fix-tmp-permits-r2-C1-2 (d); held by
    the break row `ftp-platform-slash-tmp-dropped`)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    target = (paths.slash_tmp() / f"claude-{os.getuid()}" / uuid.uuid4().hex
              / uuid.uuid4().hex / "tasks" / "x.md")
    code, out, err = _launcher_probe(
        _tmp, root, f"slash-tmp-read-{scope}", "Read",
        {"file_path": str(target)}, IMPLEMENTER)
    assert code == 0, (out, err)
    assert out.strip() == "", (out, err)


@pytest.mark.parametrize("scope", ("core", "extended"))
@pytest.mark.skipif(
    not _tmp_folds(paths.slash_tmp()),
    reason="the spelling /tmp the target names folds no case here, so "
           "CLAUDE-<uid> is another folder and the answer would be wrong to "
           "hold; the cell runs wherever the platform folder's own predicate "
           "(`_tmp_folds`) folds at that spelling — the hosted macOS leg "
           "among them — and the stand-in cells hold the guard on this "
           "worker")
def test_a_write_under_a_folded_spelling_of_the_platforms_folder_gets_no_permit(world, scope):  # noqa: F811
    """The implementer's Write under a folded spelling of the platform's own
    folder — `CLAUDE-<uid>/`, the name as a case-folding file system reads
    it: no decision (fix-tmp-permits-r2-C2-3). Runs where the file system
    folds case at `paths.slash_tmp()`, the spelling the target names —
    the same predicate the product's gate reads; skipped elsewhere."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    target = (paths.slash_tmp() / f"CLAUDE-{os.getuid()}" / uuid.uuid4().hex
              / uuid.uuid4().hex / "tasks" / "x.md")
    code, out, err = _launcher_probe(
        _tmp, root, f"folded-write-{scope}", "Write",
        {"file_path": str(target), "content": "hi\n"}, IMPLEMENTER)
    assert code == 0, (out, err)
    assert out.strip() == "", (out, err)


def test_the_folded_match_of_the_platforms_folder_is_held(world, monkeypatch):  # noqa: F811
    """The guard of fix-tmp-permits-r2-C2-3 held on this worker too, by a
    real stand-in and no monkeypatch of the product's gate: a world folder
    `T` with a sibling link `t` to it — the file system folding case at the
    folder's own spelling, as `_tmp_folds` measures it — and the launcher's
    temporary directory at `T`: a form under
    `<T>/CLAUDE-1234/-p/s/tasks/x.md`, a folded spelling of the platform's
    folder, answers False at `_platform_folder_permits`. The world is read
    where it stands (fix-tmp-permits-r3-C2-1): the link is made only where
    no name `t` stands already — where the file system folds case, `t` IS
    `T` and the file system is its own stand-in — and False is asserted in
    both cases. Held by the break row `ftp-platform-folder-case-kept`."""
    _tmp, built = world
    root, _worktree, _printed = built["core"]
    fold = Path(tempfile.mkdtemp(dir=_tmp, prefix="ftp-fold-"))
    (fold / "T").mkdir()
    if not os.path.lexists(fold / "t"):
        (fold / "t").symlink_to(fold / "T")
    monkeypatch.setenv("TMPDIR", str(fold / "T"))
    monkeypatch.setattr(tempfile, "tempdir", None)
    folded = fold / "T" / "CLAUDE-1234" / "-p" / "s" / "tasks" / "x.md"
    assert _platform_folder_permits([folded]) is False, folded


def test_the_exact_match_of_the_platforms_folder_keeps_its_answer(world, monkeypatch):  # noqa: F811
    """The same stand-in world WITHOUT the sibling link — the file system
    reads case at the folder, `_tmp_folds` answers False: the exact name
    alone stands, and the folded spelling `CLAUDE-1234` is another folder,
    so the form is permitted (the probe's answer E06, kept where case is
    read; fix-tmp-permits-r2-C2-3). The world is read where it stands
    (fix-tmp-permits-r3-C2-1): where a name `t` stands beside `T` already
    — the file system folds case there — the exact match alone cannot be
    separated, and the cell skips. Held by the break row
    `ftp-platform-folder-fold-always`."""
    _tmp, built = world
    root, _worktree, _printed = built["core"]
    fold = Path(tempfile.mkdtemp(dir=_tmp, prefix="ftp-exact-"))
    (fold / "T").mkdir()
    if os.path.lexists(fold / "t"):
        pytest.skip("the world's file system folds case at the folder, so "
                    "`t` is `T` and the exact match alone cannot be "
                    "separated; held where case is read "
                    "(fix-tmp-permits-r3-C2-1)")
    monkeypatch.setenv("TMPDIR", str(fold / "T"))
    monkeypatch.setattr(tempfile, "tempdir", None)
    exact = fold / "T" / "CLAUDE-1234" / "-p" / "s" / "tasks" / "x.md"
    assert _platform_folder_permits([exact]) is True, exact


@pytest.mark.parametrize(
    "case",
    ("t-beside-t", "t-beside-uncased-123", "t-separate", "t-dangling",
     "t-loop", "no-cased-part"),
)
def test_tmp_folds_measures_the_nearest_cased_part(case, world):  # noqa: F811
    """The measuring predicate itself, held in stand-in worlds under this
    module's own temporary folder (fix-tmp-permits-r3-C2-2): the base's
    nearest part that has a cased letter is respelled under that part's
    OWN parent — so a base whose last part has no cased letter
    (`T/123`, the uncased deep in the base) is measured beside that part,
    not inside the base — and the identity of the respelling is held by
    `samefile`. Each case reads the world it is given (`lexists` of the
    other case right after the `mkdir`): the link-making cases make the
    link only where no `t` stands, and the cases that need a separate `t`
    skip where the file system folds and one stands already, the answer
    each branch gives in its world held as its own. The case `t-loop` holds
    the raise besides: a fault of the `samefile` read other than absence —
    a self-link standing at the respelling's name, `ELOOP` — raises, it is
    not answered as absence is. Held by the break rows
    `ftp-tmp-folds-base-parent`, `ftp-tmp-folds-samefile-dropped`,
    `ftp-tmp-folds-uncased-folds`, `ftp-tmp-folds-notfound-folds` and
    `ftp-tmp-folds-fault-swallowed`."""
    _tmp, _built = world
    fold = Path(tempfile.mkdtemp(dir=_tmp, prefix="ftp-measure-"))
    if case == "t-beside-t":
        (fold / "T").mkdir()
        if not os.path.lexists(fold / "t"):
            (fold / "t").symlink_to(fold / "T")
        assert _tmp_folds(fold / "T") is True
    elif case == "t-beside-uncased-123":
        (fold / "T" / "123").mkdir(parents=True)
        if not os.path.lexists(fold / "t"):
            (fold / "t").symlink_to(fold / "T")
        assert _tmp_folds(fold / "T" / "123") is True
    elif case == "t-separate":
        (fold / "T").mkdir()
        if os.path.lexists(fold / "t"):
            pytest.skip("the file system folds case: no separate `t` can "
                        "stand beside `T`")
        (fold / "t").mkdir()
        assert _tmp_folds(fold / "T") is False
    elif case == "t-dangling":
        (fold / "T").mkdir()
        if os.path.lexists(fold / "t"):
            pytest.skip("the file system folds case: the link's name is "
                        "taken")
        (fold / "t").symlink_to(fold / "missing")
        assert _tmp_folds(fold / "T") is False
    elif case == "t-loop":
        (fold / "T").mkdir()
        if os.path.lexists(fold / "t"):
            pytest.skip("the file system folds case: `t` is `T` and a "
                        "self-link cannot stand beside it")
        (fold / "t").symlink_to(fold / "t")
        with pytest.raises(OSError):
            _tmp_folds(fold / "T")
    else:
        assert _tmp_folds(Path("/")) is False


#: The walk of worlds the predicate `_tmp_folds` is measured over, each
#: cell ``(cell, the cased part, the uncased parts below it, the kind of
#: what stands beside the cased part at its own parent)``. The first
#: fifteen cells are the matrix the finding asks for: three shapes of the
#: base (``T``, ``T/123``, ``T/1/2``) times five standings beside ``T``.
#: The cells that follow are the report-taker's seeds the round's notes
#: name (zz_ftp_probe_r4_report.py: the chain of P20, the non-ASCII part
#: of P16, the part whose swapcase has another length of P17, the mount
#: point of P08, the second device of P21) and the world of the finding's
#: second case, the unsearchable parent.
_FOLD_WALK = (
    ("nothing-T", "T", (), "nothing"),
    ("nothing-T-123", "T", ("123",), "nothing"),
    ("nothing-T-1-2", "T", ("1", "2"), "nothing"),
    ("link-T", "T", (), "link"),
    ("link-T-123", "T", ("123",), "link"),
    ("link-T-1-2", "T", ("1", "2"), "link"),
    ("separate-T", "T", (), "separate"),
    ("separate-T-123", "T", ("123",), "separate"),
    ("separate-T-1-2", "T", ("1", "2"), "separate"),
    ("dangling-T", "T", (), "dangling"),
    ("dangling-T-123", "T", ("123",), "dangling"),
    ("dangling-T-1-2", "T", ("1", "2"), "dangling"),
    ("loop-T", "T", (), "loop"),
    ("loop-T-123", "T", ("123",), "loop"),
    ("loop-T-1-2", "T", ("1", "2"), "loop"),
    ("chain-T-123", "T", ("123",), "chain"),
    ("unicode-fold-E-acute-123", "É", ("123",), "link"),
    ("sharp-s-swapcase-lengthens", "ß", ("123",), "nothing"),
    ("unsearchable-parent-D-0600", "", (), "d0600"),
    ("real-mount-run-user", "", (), "mount"),
    ("link-to-another-device", "", (), "device"),
)


@pytest.mark.parametrize(
    "cell", [pytest.param(entry[0], id=entry[0]) for entry in _FOLD_WALK]
)
def test_tmp_folds_meets_its_oracle_over_a_walk_of_worlds(cell, world):  # noqa: F811
    """The guards of `_tmp_folds` held as a class, each world's answer
    fixed by how the world is built and not by chosen cases
    (fix-tmp-permits-r4-C2-1): the base's nearest part that has a cased
    letter (`T`, or the report-taker's non-ASCII `É`, or the sharp s whose
    swapcase has another length) stands last or over one or two uncased
    parts, and beside it, at the part's own parent, one of: nothing, a
    link to the part, a separate folder, a dangling link, a self-link, the
    chain `t -> u -> T`. The oracle: `True` where the link stands and
    where the file system folds case at the spelling — the fold read off
    the world itself, right after the `mkdir` of the part (`lexists` of
    the part's own swapcase beside it); `False` for nothing beside it, a
    separate folder, a dangling link and the unsearchable parent (`D` at
    mode 0600 — skipped for root, the mode restored in a `finally`); a
    fault of the `samefile` read other than absence raises, the self-link
    standing at the respelling's name (`ELOOP`). The second device (P21)
    is built where the worker offers a writable folder on another
    `st_dev` — `/dev/shm` here — and skipped with that reason where it
    does not (no test names a second device; the device equality stays
    held inside `os.path.samefile`); the real mount point
    `/run/user/<uid>` (P08, never written) is skipped where the worker
    has none. Held by name that the walk is not empty and
    that both answers are walked. Held by the break rows
    `ftp-tmp-folds-last-part-picked`, `ftp-tmp-folds-lexists-dropped` and,
    at the second device, `ftp-tmp-folds-device-equality-dropped`.
    Measured on the round's tree, 2026-12-06, on the Linux worker:
    twenty-one cells — five `True`, thirteen `False`, three that raise;
    the second device built at `/dev/shm`, whose `st_dev` differs from
    the temp folder's."""
    # The walk is not empty, by name, and both answers are walked: the
    # case-read world the finding named, the stand-in fold beside it, and
    # the world of the finding's second case, each held by its name.
    walked = {entry[0] for entry in _FOLD_WALK}
    assert "nothing-T-123" in walked
    assert "link-T-123" in walked
    assert "unsearchable-parent-D-0600" in walked
    kinds = {entry[3] for entry in _FOLD_WALK}
    assert "nothing" in kinds and "link" in kinds

    _tmp, _built = world
    fold = Path(tempfile.mkdtemp(dir=_tmp, prefix="ftp-walk-"))
    _cell, letter, below, kind = next(e for e in _FOLD_WALK if e[0] == cell)
    if kind == "d0600":
        if os.geteuid() == 0:
            pytest.skip("root reads through `D`'s mode: an unsearchable "
                        "parent cannot stand on this worker")
        d = fold / "d"
        (d / "D" / "T").mkdir(parents=True)
        os.chmod(d / "D", 0o600)
        try:
            assert _tmp_folds(d / "D" / "T") is False
        finally:
            os.chmod(d / "D", 0o700)
        return
    if kind == "mount":
        run_user = Path(f"/run/user/{os.geteuid()}")
        if not run_user.is_dir():
            pytest.skip(f"no /run/user/{os.geteuid()} on this worker: the "
                        "mount point between the cased part and the base "
                        "cannot be read (P08)")
        if os.path.lexists(run_user.parent.parent / "user".swapcase()):
            pytest.skip("the file system folds case at the mount's parent: "
                        "the respelling cannot be separated")
        assert _tmp_folds(run_user) is False
        return
    if kind == "device":
        # P21's world, built where the worker can write the second device:
        # a folder under /dev/shm stands on another `st_dev` than the
        # world's temp folder, so the link `t -> that folder` is a real
        # directory that is still not the same file as the part. The cell
        # holds the identity read at a real second device: `samefile`
        # answers False there, and narrowing the read to the respelling's
        # kind (`isdir`, the row `ftp-tmp-folds-device-equality-dropped`)
        # turns this cell. The device equality alone cannot be separated
        # from the inode inequality by any world a test can build: at the
        # second device the inodes differ too, the inode-only break turns
        # no test, and the equality rests on `os.path.samefile` comparing
        # `st_dev` and `st_ino`.
        # Where the worker offers no writable folder on another `st_dev`
        # than the world's temp folder (no /dev/shm, or /dev/shm on the
        # same device) the world is skipped with that reason; it is built
        # where /dev/shm is another device.
        shm = Path("/dev/shm")
        if (not shm.is_dir() or not os.access(shm, os.W_OK | os.X_OK)
                or os.stat(shm).st_dev == os.stat(_tmp).st_dev):
            pytest.skip("this worker offers no writable folder on another "
                        "st_dev than the world's temp folder (no /dev/shm, "
                        "or /dev/shm on the same device), so the link "
                        "`t -> a folder on another device` cannot be built "
                        "here; it is built where /dev/shm is another device")
        second = Path(tempfile.mkdtemp(dir=shm, prefix="ftp-second-device-"))
        try:
            (fold / "T" / "123").mkdir(parents=True)
            (fold / "t").symlink_to(second)
            assert _tmp_folds(fold / "T" / "123") is False
        finally:
            shutil.rmtree(second)
        return
    tree = fold / letter
    for part in below:
        tree = tree / part
    tree.mkdir(parents=True)
    # The fold read off the world itself, right after the `mkdir` of the
    # cased part: where the file system folds case, the part's alias
    # stands as soon as the part does.
    folds = os.path.lexists(fold / letter.swapcase())
    alias = fold / letter.swapcase()
    if kind == "nothing":
        wanted = folds
    elif kind == "link":
        if not folds:
            alias.symlink_to(fold / letter)
        wanted = True
    elif kind == "chain":
        if folds:
            pytest.skip("the file system folds case: the chain's own `t` "
                        "cannot stand beside the part")
        (fold / "u").symlink_to(fold / letter)
        alias.symlink_to(fold / "u")
        wanted = True
    elif kind == "separate":
        if folds:
            pytest.skip("the file system folds case: no separate `t` can "
                        "stand beside the part")
        alias.mkdir()
        wanted = False
    elif kind == "dangling":
        if folds:
            pytest.skip("the file system folds case: the link's name is "
                        "taken")
        alias.symlink_to(fold / "missing")
        wanted = False
    else:
        assert kind == "loop", kind
        if folds:
            pytest.skip("the file system folds case: `t` is the part and "
                        "a self-link cannot stand beside it")
        alias.symlink_to(alias)
        with pytest.raises(OSError):
            _tmp_folds(fold.joinpath(letter, *below))
        return
    got = _tmp_folds(fold.joinpath(letter, *below))
    assert got is wanted, (cell, got, wanted, folds)


def test_the_exception_meets_its_oracle_over_a_walk_of_forms():
    """The exception's shape held as a class, not by chosen cases
    (fix-tmp-permits-r3-C1-1): every form of a grammar under
    `<claude-1234>/` meets an oracle written from the page's clause —
    permit only when the first part begins with `-`, the third part is
    `scratchpad`, and at least one part lies under it. The grammar: a first
    part of `-p`, `p`, `bundled-skills`, `tasks` or `-`; a `scratchpad`
    absent, or standing at the index 0 (a bare `scratchpad` as the first
    part), 1, 2 or 3 below the folder, with 0, 1 or 2 parts under it; each
    base spelling, `paths.tmp_root()` and `paths.slash_tmp()`. The walk
    decides only — no folder, file or link is made at either spelling —
    and holds by name that it is not empty. Held by the break rows
    `ftp-platform-scratchpad-third-moved` and
    `ftp-platform-scratchpad-refused-name`."""

    firsts = ("-p", "p", "bundled-skills", "tasks", "-")
    slots = (None, 0, 1, 2, 3)
    unders = (0, 1, 2)

    def below_of(first, slot, under):
        under_parts = tuple(f"u{i}" for i in range(under))
        if slot is None:
            return (first, "sess", "tasks", "x.md")
        if slot == 0:
            return ("scratchpad",) + under_parts
        return (
            (first,)
            + tuple("m" for _ in range(slot - 1))
            + ("scratchpad",)
            + under_parts
        )

    def oracle(below):
        # The page's clause, word for word: the first part begins `-`, the
        # third part is `scratchpad`, at least one part lies under it.
        return (len(below) >= 4
                and below[0].startswith("-")
                and below[2] == "scratchpad")

    bases = (paths.tmp_root(), paths.slash_tmp())
    cases = [
        (base, first, slot, under)
        for base in bases
        for first in firsts
        for slot in slots
        for under in unders
    ]
    # The walk is not empty, by name: members of each kind the clause
    # separates — a permitting form, a refused first part, a moved
    # `scratchpad`, a form with no `scratchpad` at all — are walked.
    assert (paths.tmp_root(), "-p", 2, 1) in cases
    assert (paths.tmp_root(), "bundled-skills", 2, 1) in cases
    assert (paths.slash_tmp(), "tasks", 2, 2) in cases
    assert (paths.slash_tmp(), "p", None, 0) in cases
    permits = 0
    for base, first, slot, under in cases:
        below = below_of(first, slot, under)
        form = base.joinpath("claude-1234", *below)
        wanted = oracle(below)
        got = _platform_folder_permits([form])
        assert got == wanted, (base, first, slot, under, got, wanted)
        permits += wanted
    assert permits > 0
    assert permits < len(cases)


def test_the_platform_folders_name_meets_its_oracle_over_a_walk_of_names():
    """The platform folder's NAME matched as a whole, held as a class and
    not by chosen cases (fix-tmp-permits-r3-C2-3): the walk varies the
    folder's name — `claude-1234`, the platform's own shape; the near
    names `claude-12a`, `claude-1234x`, `claude-`, `xclaude-1234`; and the
    folded spelling `CLAUDE-1234` — under each base spelling of the
    temporary directory. The oracle, written from the page's clause: a
    form is excluded only when the name fullmatches `claude-<digits>`, or
    its folded spelling where the base folds (`_tmp_folds`); the form
    below the folder (`p/s/tasks/x.md`) is of no scratchpad shape, so the
    exclusion alone decides the answer. The walk decides only: no folder,
    file or link is made at either spelling of the temporary directory.
    Held by the break row `ftp-platform-folder-prefix`."""
    names = ("claude-1234", "claude-12a", "claude-1234x", "claude-",
             "xclaude-1234", "CLAUDE-1234")
    bases = (paths.tmp_root(), paths.slash_tmp())
    cases = [(base, name) for base in bases for name in names]
    # The walk is not empty, by name: the platform's own shape under each
    # spelling, and a near name beside it, are walked.
    assert (paths.tmp_root(), "claude-1234") in cases
    assert (paths.slash_tmp(), "claude-12a") in cases
    excluded = 0
    for base, name in cases:
        form = base.joinpath(name, "p", "s", "tasks", "x.md")
        wanted = (
            re.fullmatch(r"claude-\d+", name) is not None
            or (_tmp_folds(base)
                and re.fullmatch(r"claude-\d+", name, re.IGNORECASE)
                is not None)
        )
        got = _platform_folder_permits([form])
        assert got == (not wanted), (base, name, got, wanted)
        excluded += wanted
    assert excluded > 0
    assert excluded < len(cases)


def test_the_platform_folders_name_meets_its_oracle_where_the_base_folds(world, monkeypatch):  # noqa: F811
    """The folded twin of the walk above, held on a worker that reads case
    (fix-tmp-permits-r4-C1-2): the same six names walked at a stand-in
    folding base — a world folder `T` under this module's own temporary
    folder with a sibling link `t` to it, the launcher's temporary
    directory monkeypatched at `T` — where `_tmp_folds` answers True and
    the folded spelling of the folder's name applies. Where the file
    system folds case the link stands for nothing missing (`t` IS `T`),
    the world is its own stand-in, and the cell passes there too. The
    oracle, as above: a form is excluded only when the name fullmatches
    `claude-<digits>`, or its folded spelling where the base folds. The
    cell decides only: no folder, file or link is made at either spelling
    of the real temporary directory. Held by the break row
    `ftp-platform-folder-folded-prefix`."""
    _tmp, _built = world
    fold = Path(tempfile.mkdtemp(dir=_tmp, prefix="ftp-foldnames-"))
    (fold / "T").mkdir()
    folds = os.path.lexists(fold / "t")
    if not folds:
        (fold / "t").symlink_to(fold / "T")
    monkeypatch.setenv("TMPDIR", str(fold / "T"))
    monkeypatch.setattr(tempfile, "tempdir", None)
    assert _tmp_folds(paths.tmp_root()) is True
    names = ("claude-1234", "claude-12a", "claude-1234x", "claude-",
             "xclaude-1234", "CLAUDE-1234")
    cases = [(paths.tmp_root(), name) for name in names]
    # The walk is not empty, by name: the platform's own shape and a near
    # name beside it are walked.
    assert (paths.tmp_root(), "claude-1234") in cases
    assert (paths.tmp_root(), "claude-12a") in cases
    excluded = 0
    for base, name in cases:
        form = base.joinpath(name, "p", "s", "tasks", "x.md")
        wanted = (
            re.fullmatch(r"claude-\d+", name) is not None
            or (_tmp_folds(base)
                and re.fullmatch(r"claude-\d+", name, re.IGNORECASE)
                is not None)
        )
        got = _platform_folder_permits([form])
        assert got == (not wanted), (base, name, got, wanted)
        excluded += wanted
    assert excluded > 0
    assert excluded < len(cases)


def test_the_project_none_stand_in_answers_false(world):  # noqa: F811
    """With the context's project stood in as None and the target inside a
    second factory project under the temporary directory, the scratch fact
    answers False — the (a2) branch `project is None` is load-bearing
    (fix-tmp-permits-C1-1): a project-less context must not turn the fact
    into a permit for a write into another project."""
    from types import SimpleNamespace

    from vsdd.rules.auto_allow import _scratch_file

    _tmp, built = world
    root, _worktree, _printed = built["core"]
    holder = _tmp / "fttp-second"
    holder.mkdir(exist_ok=True)
    second = helpers.make_project(holder, story=STORY)
    (second / ".factory" / "factory.toml").write_text(
        'schema = 1\n\n[hooks.rules.auto-allow]\nscope = "core"\n',
        encoding="utf-8")
    (second / "src").mkdir(exist_ok=True)
    target = second / "src" / "lib.rs"
    payload = {
        "hook_event_name": "PreToolUse", "tool_name": "Write",
        "session_id": "ftp-3", "cwd": str(root),
        "permission_mode": "default",
        "agent_type": "vsdd-factory:implementer", "agent_id": "ftp-3",
        "tool_input": {"file_path": str(root / "src" / "x.py"),
                       "content": "1\n"},
    }
    ctx = Ctx(payload, {"VSDD_FACTORY_ROOT": str(root), "HOME": str(_tmp)},
              "gate", str(root))
    stand_in = SimpleNamespace(
        target_literal=Path(target), row=ctx.row, project=None,
        cwd=ctx.cwd, env=dict(ctx.env), tool="Write",
        tool_input={"file_path": str(target), "content": "1\n"},
    )
    assert _scratch_file(stand_in) is False, target


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("destination", ("project", "outside"))
def test_a_link_to_elsewhere_gets_no_permit(world, scope, caller, destination):  # noqa: F811
    """A link under the scratch folder: one to a file of the caller's own
    project and one to a path outside every region. The literal stands under
    the temporary directory, the resolved form does not — the forms are all
    read, and the row answers nothing."""
    _tmp, built = world
    root, worktree, _printed = built[scope]
    if destination == "project":
        (root / "src").mkdir(exist_ok=True)
        source = root / "src" / "lib.rs"
        source.write_text("fn main() {}\n", encoding="utf-8")
    else:
        source = Path("/etc/hosts")
    links = _tmp / "fttp-links"
    links.mkdir(exist_ok=True)
    link = links / f"link-{destination}"
    if not link.exists():
        link.symlink_to(source)
    code, decision, err = _probe(
        world, "Write", {"file_path": str(link), "content": "1\n"},
        caller, scope, FULL_EDIT_JUDGING)
    assert code == 0, err
    assert decision is None, (destination, decision, err)


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_no_permit_at_off(world, scope, caller):  # noqa: F811
    """The same Write in a project whose scope is `off`: no row of the
    rule's, so no permit."""
    _tmp, _built = world
    off_root, _off_worktree = _project(_tmp, "off")
    target = _scratch_target(_tmp)
    code, decision, err = _probe(
        world, "Write", {"file_path": str(target), "content": "hi\n"},
        caller, scope, FULL_EDIT_JUDGING, root=off_root)
    assert code == 0, err
    assert decision is None, (decision, err)


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_no_permit_while_the_judged_rule_stays_silent(world, scope, caller):  # noqa: F811
    """The row asks its judges at full strength: without write-scopes the
    Write answers nothing, and without read-walls the Read does."""
    _tmp, _built = world
    target = _scratch_target(_tmp)
    code, decision, err = _probe(
        world, "Write", {"file_path": str(target), "content": "hi\n"},
        caller, scope, ("gate-guard",))
    assert code == 0, err
    assert decision is None, (decision, err)
    code, decision, err = _probe(
        world, "Read", {"file_path": str(target)},
        caller, scope, ("secrets",))
    assert code == 0, err
    assert decision is None, (decision, err)


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_blocking_judge_stands(world, scope, caller):  # noqa: F811
    """A judged rule that blocks: the block stands, and no permit is
    reasoned past it — write-scopes blocking the Write, secrets blocking the
    Read."""
    _tmp, _built = world
    target = _scratch_target(_tmp)
    write_gate = _forced_gate("write-scopes")
    code, _decision, err = _probe(
        world, "Write", {"file_path": str(target), "content": "hi\n"},
        caller, scope, FULL_EDIT_JUDGING, entries=[write_gate, ROW],
        force={"write-scopes": "block"})
    assert code == 10, err
    assert "vsdd-factory blocked" in err, err
    read_gate = _forced_gate("secrets")
    code, _decision, err = _probe(
        world, "Read", {"file_path": str(target)},
        caller, scope, FULL_READ_JUDGING, entries=[read_gate, ROW],
        force={"secrets": "block"})
    assert code == 10, err
    assert "vsdd-factory blocked" in err, err
