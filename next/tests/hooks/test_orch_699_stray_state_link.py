"""ORCH-699: a stray state folder of a worktree read through a link of
another name. With ``<wt>/.factory`` (a stray state folder) and
``<wt>/lnk-dotfactory`` a link to it, the reads spelled through the link
``cat lnk-dotfactory/stray.md``, ``cat lnk-dotfactory/holdout/HS-009.md``,
``cd <wt> && cat lnk-dotfactory/stray.md`` and the Read tool on the same
paths answered ALLOW on the base, while the controls — ``cat
.factory/stray.md`` and the Read of ``<wt>/.factory/stray.md`` — were
blocked ``read-walls/stray_state_path``. The one home that fixes it is
``stray_state_path`` (hooks/paths.py): it tests the parts of the resolved
form beside the parts of the typed form. Every call here goes through the
real hook runner with the read-walls row, as ``test_walls_read_rule`` does
it; the direct test pins the function's own answers.

The bound: every call the base refuses is still refused, and three answers
moved to the control's code ``stray_state_path``, as the round's outcome
names them (the write wall's ``unclassified`` and ``class_not_granted`` and
the read wall's ``class_denied``, each for a call through a link that
reaches a stray state folder; the tests that pin them build their projects
classified, and under the table's break they fail on the code assertion,
not on the exit). A link that leads elsewhere — a destination with no
``.factory`` part — and a read of the project's own state directory, direct
or through a link that reaches it, answer as on the base."""

from __future__ import annotations

import os
import shlex
import subprocess
from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry

ROW = next(entry for entry in registry.RULES if entry.id == "read-walls")
WRITE_ROW = next(entry for entry in registry.RULES if entry.id == "write-scopes")

CONTROL_STRAY = "stray.md"
CONTROL_HOLDOUT = os.path.join("holdout", "HS-009.md")


def make(tmp_path, story="S-9.01"):
    """One factory project with a story worktree that holds a stray state
    folder, a link of another name to it, a source link to it, and a link
    that leads elsewhere."""
    return stray_fixture(helpers.make_project(tmp_path, story=story), story=story)


def stray_fixture(project, story="S-9.01"):
    """The stray state folder, its links and the source folders of
    ``make``, added to a project this module builds."""
    worktree = project / ".worktrees" / story
    stray = worktree / ".factory"
    (stray / "holdout").mkdir(parents=True, exist_ok=True)
    (stray / CONTROL_STRAY).write_text("stray\n", encoding="utf-8")
    (stray / CONTROL_HOLDOUT).write_text("HS-009\n", encoding="utf-8")
    os.symlink(".factory", worktree / "lnk-dotfactory")
    (worktree / "plain").mkdir(exist_ok=True)
    (worktree / "plain" / "note.md").write_text("note\n", encoding="utf-8")
    os.symlink("plain", worktree / "lnk-elsewhere")
    os.symlink(".factory", project / "state-lnk")
    (worktree / "src").mkdir(exist_ok=True)
    os.symlink("../.factory", worktree / "src" / "lnk-sf")
    return project, worktree


def project_under_dotfactory(tmp_path, tag, deep=False):
    """A project whose root's own path runs through a folder named
    ``.factory`` (``<tmp>/<tag>[/checkups]/.factory/factory-project``), with
    the stray fixture of ``make`` on it and source files of its own and of
    its story worktree. With ``deep`` the checkout sits two levels under the
    ``.factory``-named folder (a ``~/.factory/checkouts`` shape)."""
    under = tmp_path / tag / ".factory"
    if deep:
        under = under / "checkouts"
    project = helpers.make_project(under, story="S-9.01")
    (project / "src").mkdir(exist_ok=True)
    (project / "src" / "x.py").write_text("x = 1\n", encoding="utf-8")
    (project / "docs").mkdir(exist_ok=True)
    (project / "docs" / "n.md").write_text("n\n", encoding="utf-8")
    worktree = project / ".worktrees" / "S-9.01"
    (worktree / "src").mkdir(parents=True, exist_ok=True)
    (worktree / "src" / "y.py").write_text("y = 1\n", encoding="utf-8")
    return stray_fixture(project, story="S-9.01")


def link_to(tmp_path, project, name="proj", at=None):
    """A link of another name to ``project``, at ``<tmp>/work/<name>`` or
    under ``at``."""
    holder = Path(at) if at is not None else tmp_path / "work"
    holder.mkdir(parents=True, exist_ok=True)
    link = holder / name
    os.symlink(str(project), link)
    return link


class Spelled:
    """The two fields ``stray_state_path`` reads, with the root spelled as
    the call spells it — ``detect`` answers the resolved root, and the
    worlds of finding co-final-product-19-C2-1 are spelled through the
    link."""

    def __init__(self, root):
        self.root = Path(root)
        self.state_dir = Path(root) / ".factory"


def fire(project, payload, cwd, row=None):
    payload.setdefault("session_id", "sess_orch_699")
    payload["cwd"] = str(cwd)
    env = base_env(project)
    env["HOME"] = env.get("HOME", str(project.parent))
    env.setdefault("CLAUDE_PLUGIN_ROOT", str(helpers.PLUGIN))
    return helpers.run_hook(payload, "gate", entries=(row or ROW,), env=env)


def tool_payload(tool, tool_input):
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "tool_input": tool_input,
        "permission_mode": "default",
    }


def blocks(project, payload, cwd, code, row=None):
    row = row or ROW
    code_, _out, err = fire(project, payload, cwd, row=row)
    assert code_ == 10, err
    assert f"{row.id}/" in err, err
    assert f"{row.id}/{code}" in err, err
    return err


def allowed(project, payload, cwd):
    code_, _out, err = fire(project, payload, cwd)
    assert code_ == 0, err


def test_control_stray_reads_are_blocked(tmp_path):
    """The controls the finding measures against: a stray state folder read
    spelled through ``.factory`` itself, from the worktree, is blocked
    ``stray_state_path`` on Read and on Bash, and the printed remedy names
    the project's own state directory (break: the check dropped from the
    read wall)."""
    project, worktree = make(tmp_path)
    control = worktree / ".factory" / CONTROL_STRAY
    err = blocks(
        project,
        tool_payload("Read", {"file_path": str(control)}),
        worktree,
        "stray_state_path",
    )
    remedy = str(project / ".factory" / CONTROL_STRAY)
    assert remedy in err, err
    blocks(
        project,
        tool_payload("Bash", {"command": "cat .factory/stray.md"}),
        worktree,
        "stray_state_path",
    )


def test_read_through_a_dotfactory_link_blocked_like_the_control(tmp_path):
    """A Read spelled through ``<wt>/lnk-dotfactory`` answers what the
    control answers: blocked ``stray_state_path``, the project's own state
    path printed (finding ORCH-699; break: the resolved form's parts
    unsearched, or the resolution itself dropped — the link reads answer
    ALLOW again, as on the base)."""
    project, worktree = make(tmp_path)
    for leaf in (CONTROL_STRAY, CONTROL_HOLDOUT):
        link = worktree / "lnk-dotfactory" / leaf
        err = blocks(
            project,
            tool_payload("Read", {"file_path": str(link)}),
            worktree,
            "stray_state_path",
        )
        expected = str(project / ".factory" / leaf)
        assert expected in err, err


def test_cat_through_a_dotfactory_link_blocked_like_the_control(tmp_path):
    """The Bash forms of the finding answer what the control answers:
    ``cat lnk-dotfactory/stray.md``, ``cat lnk-dotfactory/holdout/HS-009.md``
    and ``cd <wt> && cat lnk-dotfactory/stray.md`` are blocked
    ``stray_state_path`` with the same tag as ``cat .factory/stray.md``
    (finding ORCH-699; break: the resolved form's parts unsearched)."""
    project, worktree = make(tmp_path)
    controls = [
        ("cat .factory/stray.md", worktree),
        ("cat %s" % shlex.quote(str(worktree / ".factory" / CONTROL_STRAY)), worktree),
    ]
    for command, cwd in controls:
        blocks(project, tool_payload("Bash", {"command": command}), cwd, "stray_state_path")
    link_calls = [
        "cat lnk-dotfactory/stray.md",
        "cat %s" % shlex.quote(str(worktree / "lnk-dotfactory" / CONTROL_HOLDOUT)),
        "cd %s && cat lnk-dotfactory/stray.md" % shlex.quote(str(worktree)),
    ]
    for command in link_calls:
        blocks(project, tool_payload("Bash", {"command": command}), worktree, "stray_state_path")


def test_links_that_lead_elsewhere_answer_as_before(tmp_path):
    """The bound holds: a link whose destination has no ``.factory`` part,
    and a read of the project's own state directory — direct, or through a
    link that reaches it — answer ALLOW, as on the base (break: the state
    containment dropped, and a link to the state directory is refused)."""
    project, worktree = make(tmp_path)
    allowed(
        project,
        tool_payload("Read", {"file_path": str(worktree / "lnk-elsewhere" / "note.md")}),
        worktree,
    )
    allowed(
        project,
        tool_payload("Read", {"file_path": str(project / ".factory" / "factory.toml")}),
        worktree,
    )
    allowed(
        project,
        tool_payload("Read", {"file_path": str(project / "state-lnk" / "factory.toml")}),
        worktree,
    )


def test_stray_state_path_answers_typed_and_resolved_alike(tmp_path):
    """The function's own answers: the link spelling and the ``.factory``
    spelling of the same stray read return one stray path; a link that leads
    elsewhere and the state directory itself return ``None`` (break: the
    resolved form's parts forgotten)."""
    from vsdd.hooks.paths import stray_state_path
    from vsdd.project import detect

    project, worktree = make(tmp_path)
    detected = detect(str(worktree))
    control = worktree / ".factory" / CONTROL_STRAY
    for link_call in (
        worktree / "lnk-dotfactory" / CONTROL_STRAY,
        worktree / "lnk-dotfactory" / CONTROL_HOLDOUT,
    ):
        stray = stray_state_path(str(link_call), detected)
        assert stray is not None, link_call
        assert stray == stray_state_path(
            str(worktree / ".factory" / os.path.relpath(link_call, worktree / "lnk-dotfactory")),
            detected,
        ), link_call
    assert stray_state_path(str(worktree / "lnk-elsewhere" / "note.md"), detected) is None
    assert stray_state_path(str(control), detected) is not None
    assert stray_state_path(str(project / "state-lnk" / "factory.toml"), detected) is None


def test_dotfactory_spelling_whose_destination_leaves_it_blocked(tmp_path):
    """A `.factory` spelling whose resolved form carries no ``.factory``
    part keeps the base's refusal: ``<wt2>/.factory`` a link to
    ``<wt2>/plain``, so only the typed half of the union gate holds the
    call. The Read and the ``cat`` are blocked ``stray_state_path`` with
    ``<root>/.factory/note.md`` printed, and the function answers that path
    (confirmation C1-1; break: the gate narrowed to the resolved form)."""
    from vsdd.hooks.paths import stray_state_path
    from vsdd.project import detect

    project = helpers.make_project(tmp_path, story="S-9.02")
    worktree = project / ".worktrees" / "S-9.02"
    (worktree / "plain").mkdir(parents=True, exist_ok=True)
    (worktree / "plain" / "note.md").write_text("note\n", encoding="utf-8")
    os.symlink("plain", worktree / ".factory")
    expected = Path(os.path.realpath(project)) / ".factory" / "note.md"
    err = blocks(
        project,
        tool_payload("Read", {"file_path": str(worktree / ".factory" / "note.md")}),
        worktree,
        "stray_state_path",
    )
    assert str(expected) in err, err
    blocks(
        project,
        tool_payload("Bash", {"command": "cat .factory/note.md"}),
        worktree,
        "stray_state_path",
    )
    assert stray_state_path(str(worktree / ".factory" / "note.md"), detect(str(worktree))) == expected


def test_printed_path_keeps_the_typed_forms_tail(tmp_path):
    """When both forms carry the segment, the printed path takes its tail
    from the typed form: for ``<wt>/.factory/a/b.md`` with ``a`` a link to
    ``<project>/stash/keep/.factory`` it is ``<root>/.factory/a/b.md``, the
    base's answer (confirmation C1-2; break: the tail from the resolved
    form, ``<root>/.factory/b.md``)."""
    from vsdd.hooks.paths import stray_state_path
    from vsdd.project import detect

    project, worktree = make(tmp_path, story="S-9.02")
    dest = project / "stash" / "keep" / ".factory"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "b.md").write_text("b\n", encoding="utf-8")
    os.symlink(str(dest), worktree / ".factory" / "a")
    call = worktree / ".factory" / "a" / "b.md"
    expected = Path(os.path.realpath(project)) / ".factory" / "a" / "b.md"
    err = blocks(
        project,
        tool_payload("Read", {"file_path": str(call)}),
        worktree,
        "stray_state_path",
    )
    assert str(expected) in err, err
    assert stray_state_path(str(call), detect(str(worktree))) == expected


def test_identity_half_skipped_when_the_typed_form_carries_the_segment(
    tmp_path, monkeypatch
):
    """The identity loop's resolved half answers only when the typed form
    carries no segment, so it can never take a base refusal back
    (confirmation C1-2). ``os.path.samefile`` answers True for the resolved
    prefix against the state directory — the bind-mount shape, the one way
    the half is reachable on Linux. Through a link of another name the half
    says inside (``None``); spelled through ``.factory`` itself the refusal
    stands though the resolved prefix answers True as well (break: the half
    dropped — the link case answers a stray path again)."""
    from vsdd.hooks.paths import stray_state_path
    from vsdd.project import detect

    project, worktree = make(tmp_path)
    detected = detect(str(worktree))
    root = Path(os.path.realpath(str(project)))
    state = Path(os.path.realpath(getattr(detected, "state_dir", root / ".factory")))
    real_samefile = os.path.samefile

    def with_identity(magic, run):
        def patched(a, b):
            pair = (os.fspath(a), os.fspath(b))
            if str(state) in pair and any(one == magic for one in pair):
                return True
            return real_samefile(a, b)

        os.path.samefile = patched
        try:
            return run()
        finally:
            os.path.samefile = real_samefile

    link_call = str(worktree / "lnk-dotfactory" / CONTROL_STRAY)
    link_prefix = os.path.dirname(os.path.realpath(link_call))
    inside = with_identity(
        link_prefix, lambda: stray_state_path(link_call, detected)
    )
    assert inside is None, inside

    dest = project / "stash" / "keep" / ".factory"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "b.md").write_text("b\n", encoding="utf-8")
    os.symlink(str(dest), worktree / ".factory" / "a")
    stash_call = str(worktree / ".factory" / "a" / "b.md")
    refused = with_identity(
        str(dest), lambda: stray_state_path(stash_call, detected)
    )
    assert refused == root / ".factory" / "a" / "b.md", refused


def test_write_through_the_link_blocked_stray_state_path(tmp_path):
    """The write wall's moved answer, pinned (confirmation C1-3): the
    implementer's Write spelled through ``lnk-dotfactory`` is blocked
    ``stray_state_path`` with ``Write <root>/.factory/new.md instead.``,
    where the base answered ``unclassified`` (break: the resolved form's
    parts unsearched — the write answers ``unclassified`` again)."""
    project, worktree = make(tmp_path)
    payload = tool_payload(
        "Write",
        {"file_path": str(worktree / "lnk-dotfactory" / "new.md"), "content": "x\n"},
    )
    payload["agent_type"] = "vsdd-factory:implementer"
    code_, _out, err = fire(project, payload, worktree, row=WRITE_ROW)
    assert code_ == 10, err
    assert "write-scopes/stray_state_path" in err, err
    assert "Write %s instead." % (project / ".factory" / "new.md") in err, err


def test_read_through_a_source_link_blocked_stray_state_path(tmp_path):
    """The read wall's moved answer, pinned (confirmation C1-3, ruling T5):
    the project is classified — ``[paths]`` ``source`` and ``tests``, as
    ``test_walls_read_rule.make`` writes it — so the holdout-evaluator's
    Read of a real ``<wt>/src/real.md`` is blocked ``class_denied`` (the
    base's later check, held by the control), and its Read spelled
    ``<wt>/src/lnk-sf/stray.md`` (``lnk-sf`` -> ``../.factory``) is blocked
    ``stray_state_path`` with ``<root>/.factory/stray.md`` printed. Under
    the break of the resolved form's search the stray read answers the
    control's ``class_denied`` again (exit 10): the row is measured by the
    code assertion, not by the exit."""
    project, worktree = make(tmp_path)
    (project / ".factory" / "factory.toml").write_text(
        'schema = 1\n[paths]\nsource = ["src/**"]\ntests = ["tests/**"]\n',
        encoding="utf-8",
    )
    (worktree / "src" / "real.md").write_text("real\n", encoding="utf-8")
    control = tool_payload("Read", {"file_path": str(worktree / "src" / "real.md")})
    control["agent_type"] = "vsdd-factory:holdout-evaluator"
    blocks(project, control, worktree, "class_denied")
    payload = tool_payload(
        "Read", {"file_path": str(worktree / "src" / "lnk-sf" / CONTROL_STRAY)}
    )
    payload["agent_type"] = "vsdd-factory:holdout-evaluator"
    err = blocks(project, payload, worktree, "stray_state_path")
    assert str(project / ".factory" / CONTROL_STRAY) in err, err


WORLD_FORMS = (
    ("Read", "src/x.py", ""),
    ("Bash", "cat src/x.py", ""),
    ("Read", "docs/n.md", ""),
    ("Read", ".worktrees/S-9.01/src/y.py", ""),
    ("Bash", "cat src/y.py", ".worktrees/S-9.01"),
)


def world_cells(tmp_path, tag, deep=False, at=None, name=None):
    """The project of ``project_under_dotfactory`` under ``tag``, reached
    through a link of another name. Answers the five forms of the thirty
    cells the bound does not name — the main session's and the
    implementer's Read of the project's and of the worktree's source and
    the ``cat`` of each, every cwd and path spelled through the link — and
    the function's own answers beside them. A Bash form's leaf is the
    command itself, its word relative to the cwd spelled through the
    link, and the command is run where it is asked: it must read the
    file, so the cell judged is the read the docstring names and not a
    word that names no file (finding co-final-product-19-r2-C2-3)."""
    from vsdd.hooks.paths import stray_state_path

    project, worktree = project_under_dotfactory(tmp_path, tag, deep=deep)
    link = link_to(tmp_path, project, name=name or tag, at=at)
    for tool, leaf, sub in WORLD_FORMS:
        target = str(link / leaf)
        command = leaf
        cwd = link / sub if sub else link
        if tool == "Bash":
            revealed = subprocess.run(
                ["sh", "-c", command],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                env={"PATH": "/usr/bin:/bin"},
                timeout=20,
            )
            assert revealed.returncode == 0, (command, revealed.stderr)
            assert revealed.stdout.strip() in ("x = 1", "y = 1"), (command, revealed.stdout)
        plain = tool_payload(
            tool, {"file_path": target} if tool == "Read" else {"command": command}
        )
        allowed(project, plain, cwd)
        caller = tool_payload(
            tool, {"file_path": target} if tool == "Read" else {"command": command}
        )
        caller["agent_type"] = "vsdd-factory:implementer"
        allowed(project, caller, cwd)
    detected = Spelled(link)
    for leaf in ("src/x.py", "docs/n.md", ".worktrees/S-9.01/src/y.py"):
        assert stray_state_path(str(link / leaf), detected) is None, leaf
    return project, worktree, link


def test_project_under_a_factory_folder_reads_its_own_source_through_a_link(
    tmp_path,
):
    """Worlds B1 and B2 of finding co-final-product-19-C2-1: a project whose
    root's own path runs through a folder named ``.factory``, reached
    through a link of another name — world B1 with the root and the path
    spelled through the link, world B2 with the root plain and the path
    through it. The main session's and the implementer's Read of the
    project's source and of its story worktree's own source, and the
    ``cat`` of each, answer 0 as on the base, and ``stray_state_path``
    answers ``None`` for them (break: the resolved root's own components
    counted again)."""
    world_cells(tmp_path, "b1")
    world_cells(tmp_path, "b2")


def test_a_home_checkout_under_a_factory_folder_reads_its_own_source(tmp_path):
    """World H of finding co-final-product-19-C2-1: a checkout kept two
    levels under a folder named ``.factory`` (a ``~/.factory/checkouts``
    shape), reached by a link that sits beside the ``.factory``-named
    folder, root and path spelled through the link. The same five forms
    answer 0 as on the base, and ``stray_state_path`` answers ``None``
    (break: the resolved root's own components counted again)."""
    world_cells(tmp_path, "h/home", deep=True, at=tmp_path / "h" / "home", name="proj")


def test_stray_folder_through_a_link_stays_refused_in_those_worlds(tmp_path):
    """In the same worlds B1 and H the ORCH-699 forms keep their refusal: a
    Read and a ``cat`` spelled through the worktree's ``lnk-dotfactory``
    are blocked ``read-walls/stray_state_path`` with the project's own
    state path printed (break: the resolved form's own search off)."""
    from vsdd.hooks.paths import stray_state_path

    for tag, deep, at in (("b1", False, None), ("h/home", True, tmp_path / "h" / "home")):
        name = "proj" if deep else tag
        project, worktree, link = world_cells(
            tmp_path, tag, deep=deep, at=at, name=name
        )
        call = link / ".worktrees" / "S-9.01" / "lnk-dotfactory" / CONTROL_HOLDOUT
        err = blocks(
            project,
            tool_payload("Read", {"file_path": str(call)}),
            worktree,
            "stray_state_path",
        )
        assert str(project / ".factory" / CONTROL_HOLDOUT) in err, err
        blocks(
            project,
            tool_payload(
                "Bash", {"command": "cat lnk-dotfactory/%s" % CONTROL_HOLDOUT}
            ),
            worktree,
            "stray_state_path",
        )
        detected = Spelled(link)
        assert stray_state_path(str(call), detected) == Path(
            os.path.realpath(project)
        ) / ".factory" / CONTROL_HOLDOUT


def test_world_a_and_b3_keep_the_bases_own_refusal(tmp_path):
    """Worlds A and B3 of finding co-final-product-19-C2-1: the path spelled
    plainly through the ``.factory`` of the root's own path (A with the
    root plain, B3 with the root through the link). Every read but the
    project's own state directory is refused ``stray_state_path`` — the
    base's own refusal, a named limit of 1.0: this round does not build it,
    and changing it is a ruling, not a repair (T6)."""
    for spelled_link in (False, True):
        tag = "a" if not spelled_link else "b3"
        project, worktree = project_under_dotfactory(tmp_path, tag)
        root = link_to(tmp_path, project, name="proj-%s" % tag) if spelled_link else project
        blocks(
            project,
            tool_payload("Read", {"file_path": str(project / "src" / "x.py")}),
            root,
            "stray_state_path",
        )
        allowed(
            project,
            tool_payload("Read", {"file_path": str(project / ".factory" / "factory.toml")}),
            root,
        )


def test_fold_forced_root_containment_decided_on_disk_spellings(
    tmp_path, monkeypatch
):
    """(T4) With the fold test forced, the containment that drops the
    resolved root's own ``.factory`` component is decided on the on-disk
    spellings, as the state containment is: the project reached through a
    link (the typed form carries no segment) reads its own source, spelled
    plainly and spelled through a case variant of a component below the
    root, which the on-disk respelling spells from the listing; a call that
    leaves the root under the same ``.factory``-named ancestor — through a
    link inside the project — still answers the stray path; and the
    worktree's stray folder reached through a link whose destination is
    spelled as a case variant (``lnk-upper`` -> ``.FACTORY``) is found
    through the resolved form's case variants and refused, although the
    root's own exact ``.factory`` candidate stops the exact search — the
    fill is decided after the filter (finding co-final-product-19-r2-C1-1;
    break: the fill gated on the exact search again). A case-sensitive
    worker cannot tell the raw prefixes from the on-disk spellings on a
    path it realizes; the on-disk route is the one the folding filesystems
    take (break: the resolved root's own components counted again)."""
    from vsdd.hooks import paths as paths_module
    from vsdd.hooks.paths import stray_state_path

    monkeypatch.setattr(paths_module, "_folds", lambda root: True)
    project, worktree = project_under_dotfactory(tmp_path, "fold")
    (worktree / ".FACTORY").mkdir(exist_ok=True)
    (worktree / ".FACTORY" / "x.md").write_text("x\n", encoding="utf-8")
    os.symlink(".FACTORY", worktree / "lnk-upper")
    link = link_to(tmp_path, project, name="proj-fold")
    os.symlink("../.factory/other-project/src/x.py", project / "out")
    detected = Spelled(link)
    root = Path(os.path.realpath(project))
    assert stray_state_path(str(link / "src" / "x.py"), detected) is None
    assert stray_state_path(str(link / "SRC" / "x.py"), detected) is None
    assert stray_state_path(str(link / ".worktrees" / "S-9.01" / "src" / "y.py"), detected) is None
    assert stray_state_path(str(link / ".factory" / "factory.toml"), detected) is None
    assert stray_state_path(str(link / "out"), detected) == (
        root / ".factory" / "other-project" / "src" / "x.py"
    )
    assert stray_state_path(
        str(link / ".worktrees" / "S-9.01" / "lnk-dotfactory" / CONTROL_HOLDOUT),
        detected,
    ) == root / ".factory" / CONTROL_HOLDOUT
    upper = link / ".worktrees" / "S-9.01" / "lnk-upper" / "x.md"
    assert stray_state_path(str(upper), detected) == root / ".factory" / "x.md"
    err = blocks(
        project,
        tool_payload("Read", {"file_path": str(upper)}),
        worktree,
        "stray_state_path",
    )
    assert str(root / ".factory" / "x.md") in err, err


def test_fold_forced_resolved_case_variants(tmp_path, monkeypatch):
    """(T4) The resolved form's case variants — the lines under ``if
    folds:`` that fill ``rindexes`` — are judged beside the typed ones: a
    worktree's stray folder reached through a link whose destination is
    spelled ``.FACTORY`` (a case variant; on this worker its own folder,
    on one that folds the same folder) is refused with the project's own
    state path, as the spelling through ``.factory`` answers, and the
    variant spellings of the state directory and of a link that leads
    elsewhere stay inside (break: the resolved form's case variants
    unfilled)."""
    from vsdd.hooks import paths as paths_module
    from vsdd.hooks.paths import stray_state_path

    monkeypatch.setattr(paths_module, "_folds", lambda root: True)
    project, worktree = make(tmp_path)
    (worktree / ".FACTORY").mkdir(exist_ok=True)
    (worktree / ".FACTORY" / "x.md").write_text("x\n", encoding="utf-8")
    os.symlink(".FACTORY", worktree / "lnk-upper")
    detected = Spelled(Path(os.path.realpath(project)))
    root = Path(os.path.realpath(project))
    assert stray_state_path(
        str(worktree / "lnk-upper" / CONTROL_STRAY), detected
    ) == root / ".factory" / CONTROL_STRAY
    assert stray_state_path(
        str(worktree / ".FACTORY" / CONTROL_STRAY), detected
    ) == root / ".factory" / CONTROL_STRAY
    assert stray_state_path(str(worktree / "lnk-upper" / "x.md"), detected) == (
        root / ".factory" / "x.md"
    )
    assert stray_state_path(str(worktree / "lnk-elsewhere" / "note.md"), detected) is None
    assert stray_state_path(str(project / "state-lnk" / "factory.toml"), detected) is None


def test_shallow_stray_beside_the_project_through_a_link(tmp_path):
    """(T2)b on the plain branch, with no fold forced: a stray state folder
    outside the root and shallower than it stays refused through a link of
    another name. ``<tmp>/.factory/s.md`` lies beside the project at
    ``<tmp>/factory-project`` and ``<wt>/lnk-shallow`` points at it; the
    resolved form lies outside the root, so every ``.factory`` component of
    it counts — the root's own components are dropped only when the
    resolved path lies under the root (finding co-final-product-19-C2-1,
    part 1; break: the plain branch treats the containment as settled
    true)."""
    from vsdd.hooks.paths import stray_state_path
    from vsdd.project import detect

    project, worktree = make(tmp_path)
    beside = tmp_path / ".factory"
    beside.mkdir(exist_ok=True)
    (beside / "s.md").write_text("s\n", encoding="utf-8")
    os.symlink(str(beside / "s.md"), worktree / "lnk-shallow")
    expected = Path(os.path.realpath(project)) / ".factory" / "s.md"
    assert (
        stray_state_path(str(worktree / "lnk-shallow"), detect(str(worktree)))
        == expected
    )
    err = blocks(
        project,
        tool_payload("Read", {"file_path": str(worktree / "lnk-shallow")}),
        worktree,
        "stray_state_path",
    )
    assert str(expected) in err, err


def test_fold_forced_containment_needs_the_disk_spelling(tmp_path, monkeypatch):
    """(T4) The containment that drops the resolved root's own component is
    decided on the on-disk spellings: a case-variant spelling of the root
    that ``os.path.exists`` and ``os.path.samefile`` swear is the root —
    ``<tmp>/B/.FACTORY/FACTORY-PROJECT`` for the real root
    ``<tmp>/b/.factory/factory-project``, a spelling no case-sensitive
    worker realizes — puts the resolved form under the root, and a project
    source read spelled through a link to that variant answers ``None``. On
    the raw spelling the resolved path lies outside the root and the answer
    is a stray path (finding co-final-product-19-C2-1, part 2; break: the
    containment answered on the raw spelling)."""
    from vsdd.hooks import paths as paths_module
    from vsdd.hooks.paths import stray_state_path
    from vsdd.project import detect

    monkeypatch.setattr(paths_module, "_folds", lambda root: True)
    project, worktree = make(tmp_path / "b" / ".factory")
    root = Path(os.path.realpath(project))
    phantom = tmp_path / "B" / ".FACTORY" / "FACTORY-PROJECT"
    real_exists, real_samefile = os.path.exists, os.path.samefile

    def fake_exists(p):
        return os.fspath(p) == str(phantom) or real_exists(p)

    def fake_samefile(a, b):
        pair = {os.fspath(a), os.fspath(b)}
        if pair == {str(phantom), str(root)}:
            return True
        return real_samefile(a, b)

    monkeypatch.setattr(os.path, "exists", fake_exists)
    monkeypatch.setattr(os.path, "samefile", fake_samefile)
    holder = tmp_path / "work"
    holder.mkdir(exist_ok=True)
    os.symlink(str(phantom), holder / "proj")
    call = holder / "proj" / "src" / "x.py"
    assert stray_state_path(str(call), detect(str(worktree))) is None


def test_fold_forced_shorter_alias_spelling_keeps_the_refusal(tmp_path, monkeypatch):
    """(T2)(a) on a second spelling of the root's own path of a shallower
    depth (finding co-final-product-19-r2-C2-1, case 1): ``<W>/s/p`` is the
    root ``<W>/s/a/b/c/factory-project`` by ``os.path.exists`` and
    ``os.path.samefile``, ``os.path.realpath`` resolves the link
    ``<W>/s/q`` -> ``<W>/s/p/.worktrees/S-9.01/.factory`` to its spelling
    through the alias, and a stray read spelled through the link keeps the
    ORCH-699 refusal: the function answers ``<root>/.factory/stray.md`` and
    the main session's Read is blocked ``read-walls/stray_state_path`` with
    that path, as the spelling through the plain root answers (break: the
    cut put back at ``len(root.parts)``)."""
    from vsdd.hooks import paths as paths_module
    from vsdd.hooks.paths import stray_state_path
    from vsdd.project import detect

    monkeypatch.setattr(paths_module, "_folds", lambda root: True)
    project, worktree = make(tmp_path / "s" / "a" / "b" / "c")
    alias = tmp_path / "s" / "p"
    link = tmp_path / "s" / "q"
    os.symlink(str(alias / ".worktrees" / "S-9.01" / ".factory"), link)
    real_exists, real_samefile, real_realpath = (
        os.path.exists,
        os.path.samefile,
        os.path.realpath,
    )

    def mapped(p, base, spelling):
        p = str(p)
        if p == str(base) or p.startswith(str(base) + os.sep):
            return str(spelling) + p[len(str(base)) :]
        return p

    def fake_exists(p):
        return real_exists(mapped(p, alias, project))

    def fake_samefile(a, b):
        try:
            return real_samefile(mapped(a, alias, project), mapped(b, alias, project))
        except OSError:
            return False

    def fake_realpath(p, *args, **kwargs):
        p = str(p)
        target = str(alias / ".worktrees" / "S-9.01" / ".factory")
        if p == str(link) or p.startswith(str(link) + os.sep):
            p = target + p[len(str(link)) :]
        return real_realpath(p, *args, **kwargs)

    monkeypatch.setattr(os.path, "exists", fake_exists)
    monkeypatch.setattr(os.path, "samefile", fake_samefile)
    monkeypatch.setattr(os.path, "realpath", fake_realpath)
    call = link / CONTROL_STRAY
    expected = Path(os.path.realpath(project)) / ".factory" / CONTROL_STRAY
    assert stray_state_path(str(call), detect(str(worktree))) == expected
    err = blocks(
        project,
        tool_payload("Read", {"file_path": str(call)}),
        worktree,
        "stray_state_path",
    )
    assert str(expected) in err, err


def test_fold_forced_longer_alias_spelling_reads_its_own_source(
    tmp_path, monkeypatch
):
    """(T2) on a second spelling of the root's own path of a deeper depth,
    through a folder named ``.factory`` (finding co-final-product-19-r2-C2-1,
    case 2): ``<W>/l/x/y/.factory/proj`` is the root
    ``<W>/l/factory-project`` by ``os.path.exists`` and
    ``os.path.samefile``, and the link ``<W>/l/work/proj`` points at that
    spelling. The cut is taken at the alias's own depth, so no component of
    the alias's own path is a segment of the resolved form and the project
    reads its own source as the base reads it: the function answers
    ``None`` and the main session's Read answers 0, where the raw root's
    depth answers ``<root>/.factory/proj/src/x.py``, a refusal the base
    does not give (break: the cut put back at ``len(root.parts)``)."""
    from vsdd.hooks import paths as paths_module
    from vsdd.hooks.paths import stray_state_path
    from vsdd.project import detect

    monkeypatch.setattr(paths_module, "_folds", lambda root: True)
    project, worktree = make(tmp_path / "l")
    alias = tmp_path / "l" / "x" / "y" / ".factory" / "proj"
    alias.mkdir(parents=True)
    (alias / "src").mkdir()
    (alias / "src" / "x.py").write_text("x = 1\n", encoding="utf-8")
    holder = tmp_path / "l" / "work"
    holder.mkdir(parents=True, exist_ok=True)
    link = holder / "proj"
    os.symlink(str(alias), link)
    real_exists, real_samefile = os.path.exists, os.path.samefile

    def spelled(p):
        p = str(p)
        return (
            str(project) + p[len(str(alias)) :]
            if p == str(alias) or p.startswith(str(alias) + os.sep)
            else p
        )

    monkeypatch.setattr(os.path, "exists", lambda p: real_exists(spelled(p)))
    monkeypatch.setattr(
        os.path, "samefile", lambda a, b: real_samefile(spelled(a), spelled(b))
    )
    call = link / "src" / "x.py"
    assert stray_state_path(str(call), detect(str(worktree))) is None
    allowed(project, tool_payload("Read", {"file_path": str(call)}), worktree)


def test_fold_forced_ordinary_path_lists_no_directory(tmp_path, monkeypatch):
    """The cost of the gate that respelled the resolved form on disk for
    every call (finding co-final-product-19-r2-C2-2): with the fold test
    forced, a call whose path holds no ``.factory``-like component answers
    ``None`` before any disk round — ``os.listdir`` is not called at all,
    where the gate made it five calls on an ordinary project, and the
    identity walk the containment makes is not taken either: neither
    ``os.path.exists`` nor ``os.path.samefile`` is called, where the gate
    opened again alone sent the ordinary path down the ancestors six
    ``exists`` and six ``samefile`` calls deep (breaks: the gate opened
    again and the containment spelled on disk; the gate opened again
    alone)."""
    from vsdd.hooks import paths as paths_module
    from vsdd.hooks.paths import stray_state_path
    from vsdd.project import detect

    monkeypatch.setattr(paths_module, "_folds", lambda root: True)
    project, worktree = make(tmp_path)
    deep = project / "src" / "a" / "b" / "c"
    deep.mkdir(parents=True, exist_ok=True)
    (deep / "x.py").write_text("x = 1\n", encoding="utf-8")
    detected = detect(str(worktree))
    calls = []
    real_listdir = os.listdir
    identity = {"exists": 0, "samefile": 0}
    real_exists, real_samefile = os.path.exists, os.path.samefile

    def counting(*args, **kwargs):
        calls.append(os.fspath(args[0]) if args else ".")
        return real_listdir(*args, **kwargs)

    def counting_exists(p):
        identity["exists"] += 1
        return real_exists(p)

    def counting_samefile(a, b):
        identity["samefile"] += 1
        return real_samefile(a, b)

    monkeypatch.setattr(os, "listdir", counting)
    monkeypatch.setattr(os.path, "exists", counting_exists)
    monkeypatch.setattr(os.path, "samefile", counting_samefile)
    assert stray_state_path(str(deep / "x.py"), detected) is None
    assert calls == [], calls
    assert identity["exists"] == 0, identity
    assert identity["samefile"] == 0, identity
