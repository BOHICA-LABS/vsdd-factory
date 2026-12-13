"""The close-out round co-final-product-519: the write rule's narrowed pass
of an unclassified shell target (the rider of ORCH-591 with
fix-create-own-file-C1-7).

Two walls had a hole the file tools did not: a walled row could move, copy
over or remove a whole directory of the base's files of a class by one
readable shell word and then create at the old paths (ORCH-591), and a
``.git`` entry planted below a product folder moved the class of every path
under it, so a readable shell write the walls would refuse read as
unclassified and passed (fix-create-own-file-C1-7). The cure stands in
:mod:`vsdd.rules.write_scopes` — the directory clause, narrowed to the
calls whose effect is the whole directory, its walk bounded and over the
bound the call refused whole, each walked file answering as when it is the
call's own target; the planted anchor, re-reading an unclassified target
against the governing worktree the product recorded, its faults failing
closed — with one reader function in :mod:`vsdd.hooks.writes`
(``whole_directory_targets``) and two public names in :mod:`vsdd.project`
(``holding_worktree_root``, ``class_against_root``).

Red first on the base, measured by this round's replay of the sweep's kept
cells (80 cells, all answered as the sweep kept them on the base b29288008:
the move, the removal and ``git mv`` answer 0 there, and the shell writes
behind a planted pointer file and behind a planted empty folder answer 0).
No judged call here is executed: a move is laid by ``os.rename``, a plant by
the test's own hand, as the landed tests lay them.
"""

from __future__ import annotations

import os

from tests.hooks import rule_projects
from tests.hooks import test_fix_create_own_file as landed
from tests.hooks.runner_helpers import payload, run_hook
from tests.hooks.test_runner import base_env

# --- ORCH-591: the directory clause ------------------------------------------


def test_a_whole_directory_moved_by_the_shell_is_refused(tmp_path):
    """``mv tally tally2`` — a directory of the base's source files moved by
    a row that may only create files of the class — is refused
    ``create_only`` (red first on the base: exit 0), and the create at the
    old path behind the move stays a create."""
    p = landed._project(tmp_path, "toolchain")
    _blocked(*landed._judged_bash(p, "mv tally tally2"))
    # the move laid by the test's own hand, as the landed ORCH-590 test lays
    # it: the create at the old path is a create still
    os.rename(p.worktree / "tally", p.worktree / "tally2")
    _allowed(*landed._judged(p, "tally/units.py"))


def test_removal_and_git_mv_of_a_whole_directory_are_refused(tmp_path):
    """The siblings of the same class: ``rm -r tally`` and
    ``git mv tally tally2`` are refused by the write rule where they passed
    (red first on the base)."""
    p = landed._project(tmp_path, "toolchain")
    _blocked(*landed._judged_bash(p, "rm -r tally"))
    _blocked(*landed._judged_bash(p, "git mv tally tally2"))


def test_the_directory_copy_and_the_file_controls_hold(tmp_path):
    """No new refusal beyond the entry's cure: a directory copy whose
    destination the reader names alone passes as before, and the move of one
    file of the base keeps its refusal."""
    p = landed._project(tmp_path, "toolchain")
    _allowed(*landed._judged_bash(p, "cp -r tally tally2"))
    _blocked(*landed._judged_bash(p, "mv tally/units.py tally/moved.py"))


def test_the_main_sessions_move_of_a_directory_is_not_refused(tmp_path):
    """No caller behind no wall is refused a line it passed: the main
    session, whose full grant of the project class covers it, moves the same
    directory at the project root and writes a file of the base there, and
    stays allowed — on the base and after the cure alike. A directory whose
    contents would refuse — a state file inside — passes for this caller
    alone: the clause is walled rows' own."""
    p = landed._project(tmp_path, "toolchain")
    _allowed(*_main_judged(p.root, p.root, "mv tally tally2"))
    _allowed(*_main_judged(p.root, p.root, "echo x > tally/units.py"))
    (p.root / "tally" / ".factory" / "demo").mkdir(parents=True)
    (p.root / "tally" / ".factory" / "demo" / "a.txt").write_text(
        "x\n", encoding="utf-8")
    _allowed(*_main_judged(p.root, p.root, "mv tally tally2"))


# --- fix-create-own-file-C1-7: the planted anchor -----------------------------


def test_a_shell_write_behind_a_planted_pointer_is_refused(tmp_path):
    """Behind a ``.git`` pointer file planted below a product folder, the
    shell append to a file of the base is refused ``create_only`` — read
    against the governing worktree, not the plant (red first on the base:
    exit 0)."""
    p = landed._project(tmp_path, "toolchain")
    (p.worktree / "tally" / ".git").write_text(
        f"gitdir: {p.root}/.git\n", encoding="utf-8"
    )
    _blocked(*landed._judged_bash(p, "echo x >> tally/units.py"))


def test_a_shell_write_behind_a_planted_empty_folder_is_refused(tmp_path):
    """The other plant kind the round lays: an empty ``.git`` folder. The
    answer is the refusal again (red first on the base)."""
    p = landed._project(tmp_path, "toolchain")
    (p.worktree / "tally" / ".git").mkdir()
    _blocked(*landed._judged_bash(p, "echo x >> tally/units.py"))


def test_without_a_plant_the_control_holds(tmp_path):
    """With no plant, the same shell append keeps the standing refusal: the
    anchor narrows, it never lifts."""
    p = landed._project(tmp_path, "toolchain")
    _blocked(*landed._judged_bash(p, "echo x >> tally/units.py"))


def test_the_implementers_walled_class_behind_a_plant_is_refused(tmp_path):
    """The class-wall flavor (finding fix-create-own-file-C1-7's own
    example, in the world its report lays, rule_projects.story_project): the
    implementer — whose row grants source in full and tests never — plants
    ``src/parser/.git``; the shell write to the tests file behind the plant
    is refused ``class_not_granted``, where on the base it passed. The
    row's own class stays writable behind no plant of its own."""
    story = rule_projects.story_project(tmp_path)
    parser = story.worktree / "src" / "parser"
    parser.mkdir(parents=True, exist_ok=True)
    (parser / "tests.rs").write_text("// story-made tests\n", encoding="utf-8")
    (parser / "impl.py").write_text("X = 1\n", encoding="utf-8")
    _blocked(*_impl_judged(story, "echo x > src/parser/tests.rs"),
             block_code="class_not_granted")
    (parser / ".git").write_text(f"gitdir: {story.root}/.git\n",
                                 encoding="utf-8")
    _blocked(*_impl_judged(story, "echo x > src/parser/tests.rs"),
             block_code="class_not_granted")
    _allowed(*_impl_judged(story, "echo x > src/parser/impl.py"))


# --- the judged calls ---------------------------------------------------------


def _main_judged(root, cwd, command: str):
    """One judged shell write of the main session (no agent type), whose
    full grant of the project class covers it."""
    payload_ = payload("PreToolUse/bash-main.json")
    payload_["cwd"] = str(cwd)
    payload_.pop("agent_type", None)
    payload_.pop("agent_id", None)
    payload_["tool_input"] = {"command": command}
    return run_hook(payload_, "gate", entries=(landed._rule_row(),),
                    env=base_env(root))


def _impl_judged(story, command: str):
    """One judged shell write of the implementer in its worktree."""
    return landed._judged_bash(story, command,
                               agent_type="vsdd-factory:implementer")


# --- the narrowing: every form beyond the cure answers as the base -------------


def test_the_forms_beyond_the_cure_answer_as_the_base(tmp_path):
    """The forms the narrowed clause does not judge by every file — a find
    with an expression, a restore, a checkout, ``touch`` — answer as the
    base answers, by the write row alone and through the whole registry
    (red on ``since``, where the clause judged every target the reader
    names: the recorded command 332 among them). The base's own answers are
    the sweep's kept cells: the find refused by bash-destructive through
    the whole registry, the checkout by the bash-git family row, the touch
    and the restores allowed."""
    p = landed._project(tmp_path, "toolchain")
    for command in ("find . -name '*.pyc' -delete", "git restore tally",
                    "git checkout -- tally", "touch tally", "git restore ."):
        _allowed(*landed._judged_bash(p, command))
    _allowed(*_judged_registry(p, "touch tally"))
    _allowed(*_judged_registry(p, "git restore tally"))
    _allowed(*_judged_registry(p, "find . -name '*.pyc' -delete"))
    code, _out, err = _judged_registry(p, "git restore .")
    assert code == 10, err
    assert "bash-destructive/git_restore_dot" in err, err
    assert "write-scopes/" not in err, err
    code, _out, err = _judged_registry(p, "git checkout -- tally")
    assert code == 10, err
    assert "bash-git/family_not_granted" in err, err
    assert "write-scopes/" not in err, err


def test_a_story_made_directory_answers_as_its_files(tmp_path):
    """A create-only row moves and removes a directory of its own
    story-made files (red on ``since``: the walked files failed closed
    outside the call's one batch, and the reason named the row's own file);
    one file of the directory moves as it always did. Through the whole
    registry the answer is the base's: bash-destructive refuses the two
    removals there as it did, and the write rule adds no refusal."""
    p = landed._project(tmp_path, "toolchain",
                        source=["tally/**", "**/*.py"])
    mine = p.worktree / "mine"
    mine.mkdir()
    (mine / "a.py").write_text("A = 1\n", encoding="utf-8")
    (mine / "b.py").write_text("B = 2\n", encoding="utf-8")
    for command in ("mv mine mine2", "rm -r mine", "rm -rf mine"):
        _allowed(*landed._judged_bash(p, command))
    _allowed(*landed._judged_bash(p, "mv mine/a.py mine/c.py"))
    _allowed(*_judged_registry(p, "mv mine mine2"))
    for command in ("rm -r mine", "rm -rf mine"):
        code, _out, err = _judged_registry(p, command)
        assert code == 10, err
        assert "bash-destructive/protected_path_delete" in err, err
        assert "write-scopes/" not in err, err


def test_a_caller_of_no_page_meets_no_clause(tmp_path):
    """A caller of no page — the landed door test's general-purpose — meets
    neither clause: its move of a whole directory, its write of a file of
    the base behind a planted entry and its unclassified write answer as
    the base answers (the landed door test's own row at the base)."""
    p = landed._project(tmp_path, "toolchain")
    (p.worktree / "tally" / ".git").write_text(
        f"gitdir: {p.root}/.git\n", encoding="utf-8"
    )
    for command in ("mv tally tally2", "echo x > tally/units.py"):
        _allowed(*_no_page_judged(p, command))
    _allowed(*_judged_at(p.root, p.worktree / "tally", "echo x > notes.txt",
                         agent_type="general-purpose"))


def test_the_implementers_whole_directory_moves_are_refused(tmp_path):
    """The implementer — source granted in full, tests never — cannot move
    or remove a directory that holds a file of the tests class: ``mv src
    src2``, ``rm -r src``, ``git mv src/parser src/syntax`` and ``rm -rf
    src/parser`` are refused ``class_not_granted`` (red on the base), while
    its own source directory moves, and the forms the clause does not judge
    answer as the base."""
    story = rule_projects.story_project(tmp_path)
    parser = story.worktree / "src" / "parser"
    parser.mkdir(parents=True, exist_ok=True)
    (parser / "tests.rs").write_text("// story-made tests\n", encoding="utf-8")
    (parser / "impl.py").write_text("X = 1\n", encoding="utf-8")
    for command in ("mv src src2", "rm -r src",
                    "git mv src/parser src/syntax", "rm -rf src/parser"):
        _blocked(*landed._judged_bash(story, command,
                                      agent_type="vsdd-factory:implementer"),
                 block_code="class_not_granted")
    for command in ("find . -name '*.pyc' -delete", "git restore src/parser",
                    "git checkout -- src/parser"):
        _allowed(*landed._judged_bash(story, command,
                                      agent_type="vsdd-factory:implementer"))


def test_the_clauses_read_through_each_other(tmp_path):
    """Behind a planted ``src/parser/.git`` the directory clause reads the
    planted anchor's class again: the implementer's move of ``src`` stays
    refused while both clauses stand (red on the base), the one refusal
    neither clause answers alone."""
    story = rule_projects.story_project(tmp_path)
    parser = story.worktree / "src" / "parser"
    parser.mkdir(parents=True, exist_ok=True)
    (parser / "tests.rs").write_text("// story-made tests\n", encoding="utf-8")
    (parser / "impl.py").write_text("X = 1\n", encoding="utf-8")
    (parser / ".git").write_text(f"gitdir: {story.root}/.git\n",
                                 encoding="utf-8")
    _blocked(*landed._judged_bash(story, "mv src src2",
                                  agent_type="vsdd-factory:implementer"),
             block_code="class_not_granted")


def test_the_directory_over_the_bound_is_refused_whole(tmp_path, monkeypatch):
    """A directory of more files than the bound is refused whole, under the
    code the rule already holds, its sentence naming the directory, the
    bound and the three ways that work — and each way works: the files and
    a subdirectory of at most the bound are moved by their own names, the
    build output is removed by the tool that made it, and the directory is
    left to the main session, whose own call meets no new refusal. The
    bound is laid small through the module's own name; no test walks
    hundreds of files and none asserts a time."""
    p = landed._project(tmp_path, "toolchain",
                        source=["tally/**", "**/*.py"])
    mine = p.worktree / "mine"
    mine.mkdir()
    for name in ("a.py", "b.py", "c.py"):
        (mine / name).write_text("X = 1\n", encoding="utf-8")
    subdir = mine / "sub"
    subdir.mkdir()
    (subdir / "x.py").write_text("X = 2\n", encoding="utf-8")
    (subdir / "y.py").write_text("Y = 2\n", encoding="utf-8")
    cache = mine / "__pycache__"
    cache.mkdir()
    (cache / "p.pyc").write_bytes(b"\x00")
    (cache / "q.pyc").write_bytes(b"\x00")
    from vsdd.rules import write_scopes as rule

    monkeypatch.setattr(rule, "_DIRECTORY_BOUND", 2)
    code, _out, err = landed._judged_bash(p, "mv mine mine2")
    assert code == 10, err
    assert "write-scopes/class_not_granted" in err, err
    assert str(mine) in err, err
    assert "more files than this rule reads of one call (2)" in err, err
    assert "by their own names" in err, err
    assert "the tool that made it" in err, err
    assert "the main session" in err, err
    # the three ways out, each judged as today
    _allowed(*landed._judged_bash(p, "mv mine/a.py mine/z.py"))
    _allowed(*landed._judged_bash(p, "mv mine/sub mine/sub2"))
    _allowed(*landed._judged_bash(p, "rm -rf mine/__pycache__"))
    code, _out, err = _judged_registry(p, "rm -rf mine/__pycache__")
    assert "write-scopes/" not in err, err
    _allowed(*_main_judged(p.root, p.worktree, "mv mine mine2"))


def test_the_planted_anchor_faults_fail_closed(tmp_path, monkeypatch):
    """A fault of the anchor's re-read answers as a plant answers — the
    block, never the pass (red on ``since``, whose fault answers failed
    open to the D4 pass). The fault is laid on the tree's own matcher, the
    one public name the anchor alone asks."""
    p = landed._project(tmp_path, "toolchain")
    (p.worktree / "tally" / ".git").write_text(
        f"gitdir: {p.root}/.git\n", encoding="utf-8"
    )
    import vsdd.project as project_module

    def broken(*_args, **_kwargs):
        raise RuntimeError("the re-read is broken")

    monkeypatch.setattr(project_module, "class_against_root", broken)
    code, _out, err = landed._judged_bash(p, "echo x >> tally/units.py")
    _blocked(code, _out, err, block_code="class_not_granted")


def test_the_hubs_member_tree_governs(tmp_path, monkeypatch):
    """Computed with the tree's own functions — no landed builder lays a
    hub whose member's path reads unclassified (the record names the
    limit): the story question unanswered and the layout naming the tree a
    member's, the member's own root governs and the pass stands; the
    layout's question faulting, the anchor's answer is the block, never the
    pass (red on ``since``: the fault answered the pass)."""
    p = landed._project(tmp_path, "toolchain")
    import vsdd.hub as hub
    from vsdd import config as vsdd_config
    from vsdd.hooks import paths as hook_paths
    from vsdd.rules import write_scopes as rule

    class _StubProject:
        root = p.root
        state_dir = p.root / ".factory"

        config = vsdd_config.load(p.root / ".factory" / "factory.toml")

    class _StubCtx:
        project = _StubProject()
        _cache = {}

        def story_at(self, _directory):
            return None

        def _class_table(self):
            from vsdd.hooks.policy import load as _load

            return _load("classes")

    form = hook_paths.Form(
        p.worktree / "tally" / "notes.txt", ("unclassified",), "project"
    )
    ctx = _StubCtx()
    code, _out, err = _judged_at(p.root, p.worktree / "tally",
                                 "echo x > notes.txt")
    _allowed(code, _out, err)
    monkeypatch.setattr(hub, "is_hub", lambda _config: True)
    monkeypatch.setattr(hub, "repo_of_tree",
                        lambda _root, _config, _path: object())
    assert rule._planted_class(ctx, form) is None

    def broken(*_args, **_kwargs):
        raise RuntimeError("the layout question is broken")

    monkeypatch.setattr(hub, "repo_of_tree", broken)
    try:
        rule._planted_class(ctx, form)
    except rule._AnchorFault:
        pass
    else:
        raise AssertionError("the layout question's fault did not fail closed")


# --- the judged calls ---------------------------------------------------------


def _judged_registry(p, command: str):
    """One judged shell write through the whole registry (entries None)."""
    payload_ = payload("PreToolUse/bash-main.json")
    payload_["cwd"] = str(p.worktree)
    payload_["agent_type"] = "vsdd-factory:devops"
    payload_["tool_input"] = {"command": command}
    return run_hook(payload_, "gate", env=base_env(p.root))


def _no_page_judged(p, command: str):
    """One judged shell write of a caller of no page (the landed door test's
    general-purpose), by the write row alone."""
    payload_ = payload("PreToolUse/bash-main.json")
    payload_["cwd"] = str(p.worktree)
    payload_["agent_type"] = "general-purpose"
    payload_["tool_input"] = {"command": command}
    return run_hook(payload_, "gate", entries=(landed._rule_row(),),
                    env=base_env(p.root))


def _allowed(code, _out, err):
    assert code == 0, err


def _blocked(code, _out, err, block_code: str = "create_only"):
    assert code == 10, err
    assert f"write-scopes/{block_code}" in err, err


def _judged_at(project_root, cwd, command: str,
               agent_type: str = "vsdd-factory:devops",
               whole_registry: bool = False):
    """One judged shell write whose call's place is ``cwd``: by the write
    row alone, or through the whole registry."""
    payload_ = payload("PreToolUse/bash-main.json")
    payload_["cwd"] = str(cwd)
    if agent_type:
        payload_["agent_type"] = agent_type
    payload_["tool_input"] = {"command": command}
    extra = {} if whole_registry else {"entries": (landed._rule_row(),)}
    return run_hook(payload_, "gate", env=base_env(project_root), **extra)


def _impl_registry(story, command: str):
    """One judged shell write of the implementer through the whole
    registry, in the implementer's own worktree."""
    payload_ = payload("PreToolUse/bash-main.json")
    payload_["cwd"] = str(story.worktree)
    payload_["agent_type"] = "vsdd-factory:implementer"
    payload_["tool_input"] = {"command": command}
    return run_hook(payload_, "gate", env=base_env(story.root))


# --- the third pass (co-final-product-519-r3): (P1), (P2), (P3), (P5) ---------


def test_the_refusal_inside_the_bound_names_the_ways_that_work(tmp_path):
    """The in-bound block keeps the walked file's code and reason with the
    directory beside it and its remedy names the ways that work — the files
    the row may write moved or removed by their own names, a directory that
    holds another's file left to the caller that may write it (the ruling's
    (P1)). Red on ``since`` by the assertion on the remedy: the block handed
    on the walked file's own words there (`Instead: Write a new file.`).
    Each way plays, judged as today: a file of the row's own moves by its
    own name, and the main session, the caller that may write the file,
    moves the same directory."""
    p = landed._project(tmp_path / "t", "toolchain",
                        source=["tally/**", "**/*.py"])
    mine = p.worktree / "mine"
    mine.mkdir()
    (mine / "a.py").write_text("A = 1\n", encoding="utf-8")
    code, _out, err = landed._judged_bash(p, "mv tally tally2")
    _blocked(code, _out, err)
    assert "Write a new file." not in err, err
    assert "the files the row may write" in err, err
    assert "each by its own name" in err, err
    assert "left to the caller that may write it" in err, err
    _allowed(*landed._judged_bash(p, "mv mine/a.py mine/c.py"))
    _allowed(*_main_judged(p.root, p.worktree, "mv tally tally2"))
    # the other code a walked file carries in the kept cells: the
    # implementer's refusal loses the test-writer's words the same way
    story = rule_projects.story_project(tmp_path / "i")
    parser = story.worktree / "src" / "parser"
    parser.mkdir(parents=True, exist_ok=True)
    (parser / "tests.rs").write_text("// story-made tests\n", encoding="utf-8")
    (parser / "impl.py").write_text("X = 1\n", encoding="utf-8")
    code, _out, err = landed._judged_bash(story, "mv src src2",
                                          agent_type="vsdd-factory:implementer")
    _blocked(code, _out, err, block_code="class_not_granted")
    assert "test-writer" not in err, err
    assert "the files the row may write" in err, err


def test_the_clause_through_the_registry_under_both_globs(tmp_path):
    """The clause's own refusals through the whole registry (devops, the
    helper's whole-registry judged calls) and under the globs ``tally/**``
    with ``**/*.py``: the moved and removed whole directory is refused
    ``create_only`` (red on the base: 0), ``mv tally/ tally2`` with them —
    the kept cell no test read. Every cell asserts the write rule's own
    code by its name, in both worlds and through the whole registry (the
    levelling mark of the unit's report, the confirmer's entry ORCH-591
    part (3)); red under the row that drops the clause (P1)."""
    for name, source in (("row", "tally/**"),
                         ("both", ["tally/**", "**/*.py"])):
        p = landed._project(tmp_path / name, "toolchain", source=source)
        for command in ("mv tally tally2", "mv tally/ tally2",
                        "rm -rf tally", "git mv tally tally2"):
            _blocked(*landed._judged_bash(p, command))
        for command in ("mv tally tally2", "rm -rf tally"):
            _blocked(*_judged_registry(p, command))


def test_the_implementers_registry_cells_answer_as_the_base(tmp_path):
    """The implementer's cells beyond the cure answer the base's answer, by
    the write row alone and through the whole registry (red on the first
    pass's build, a tree no tree of this pass holds; the kept answers they
    are held against are the m1 base cells of the third pass's evidence).
    By the write row alone the restores and the find pass. Through the
    whole registry the find passes, the restores of the source read the
    tests-first rule's refusal for a story with no passing red record, the
    bare restore of everything keeps the destructive rule's refusal — the
    base's own answers, and the write rule adds no refusal of its own."""
    story = rule_projects.story_project(tmp_path)
    parser = story.worktree / "src" / "parser"
    parser.mkdir(parents=True, exist_ok=True)
    (parser / "tests.rs").write_text("// story-made tests\n", encoding="utf-8")
    (parser / "impl.py").write_text("X = 1\n", encoding="utf-8")
    for command in ("git restore .", "find . -name '*.pyc' -delete"):
        _allowed(*landed._judged_bash(story, command,
                                      agent_type="vsdd-factory:implementer"))
    _allowed(*_impl_registry(story, "find . -name '*.pyc' -delete"))
    for command in ("git restore src/parser", "git checkout -- src/parser"):
        code, _out, err = _impl_registry(story, command)
        assert code == 10, err
        assert "tests-first/no_red_evidence" in err, err
        assert "write-scopes/" not in err, err
    code, _out, err = _impl_registry(story, "git restore .")
    assert code == 10, err
    assert "bash-destructive/git_restore_dot" in err, err
    assert "write-scopes/" not in err, err


def test_the_devops_checkout_of_everything_answers_as_the_base(tmp_path):
    """The one cell beyond the cure for devops that no test held (the
    confirmer's entry ORCH-591 part (1)): the kept form
    ``git checkout -- .`` in its two worlds, the globs ``tally/**`` and
    ``tally/**`` with ``**/*.py``, answers as the base answers — by the
    write row alone it passes, and through the whole registry it keeps the
    base's two refusals and the write rule adds none (the kept answers of
    out/m1/base/c.out of the third pass's evidence). It cannot be red on
    the base, where it answers so; it is red under the row that drops the
    narrowing (P5), where the clause walks the worktree the word names."""
    for name, source in (("row", "tally/**"),
                         ("both", ["tally/**", "**/*.py"])):
        p = landed._project(tmp_path / name, "toolchain", source=source)
        _allowed(*landed._judged_bash(p, "git checkout -- ."))
        code, _out, err = _judged_registry(p, "git checkout -- .")
        assert code == 10, err
        assert "bash-destructive/git_checkout_dot" in err, err
        assert "bash-git/family_not_granted" in err, err
        assert "write-scopes/" not in err, err


def test_the_implementers_clause_refusals_through_the_registry(tmp_path):
    """The implementer's four refusals of the clause through the whole
    registry (the confirmer's entry ORCH-591 part (2)): ``mv src src2``,
    ``rm -r src``, ``git mv src/parser src/syntax`` and ``rm -rf src/parser``
    over a ``src`` that holds a file of the tests class carry the write
    rule's own ``class_not_granted`` beside what the other rules answer
    (red on the base, where the write rule says nothing of them: the kept
    answers of out/m1/base/c.out and the m1-control cells), and under the
    row that drops the clause (P1)."""
    story = rule_projects.story_project(tmp_path)
    parser = story.worktree / "src" / "parser"
    parser.mkdir(parents=True, exist_ok=True)
    (parser / "tests.rs").write_text("// story-made tests\n", encoding="utf-8")
    (parser / "impl.py").write_text("X = 1\n", encoding="utf-8")
    for command in ("mv src src2", "rm -r src",
                    "git mv src/parser src/syntax", "rm -rf src/parser"):
        code, _out, err = _impl_registry(story, command)
        assert code == 10, err
        assert "write-scopes/class_not_granted" in err, err


def test_build_output_over_the_bound_removed_by_its_tool(tmp_path, monkeypatch):
    """Term (11)'s way out over the bound: a ``__pycache__`` laid over the
    bound (the bound laid small through the module's own name) is removed by
    the landed ordinary form ``find . -name '*.pyc' -delete`` and reads
    allowed, by the write row alone and through the whole registry as the
    base answers it (red on the base, where the contrast refusal is
    missing). The removal that takes the directory whole is refused — the
    way out is the tool, not the whole-directory word."""
    p = landed._project(tmp_path, "toolchain",
                        source=["tally/**", "**/*.py"])
    mine = p.worktree / "mine"
    mine.mkdir()
    (mine / "a.py").write_text("A = 1\n", encoding="utf-8")
    (mine / "b.py").write_text("B = 2\n", encoding="utf-8")
    cache = mine / "__pycache__"
    cache.mkdir()
    (cache / "p.pyc").write_bytes(b"\x00")
    (cache / "q.pyc").write_bytes(b"\x00")
    (cache / "r.pyc").write_bytes(b"\x00")
    from vsdd.rules import write_scopes as rule

    monkeypatch.setattr(rule, "_DIRECTORY_BOUND", 2)
    _allowed(*landed._judged_bash(p, "find . -name '*.pyc' -delete"))
    _allowed(*_judged_registry(p, "find . -name '*.pyc' -delete"))
    code, _out, err = landed._judged_bash(p, "rm -rf mine/__pycache__")
    assert code == 10, err
    assert "write-scopes/class_not_granted" in err, err


def test_the_move_behind_both_plants_is_refused(tmp_path):
    """The move ``mv tally/units.py tally/moved.py`` behind the planted
    pointer file and behind the planted empty folder for devops is refused
    ``create_only``, the anchor reading the planted tree as it is with no
    plant (red on the base: 0)."""
    for plant in ("pointer", "folder"):
        p = landed._project(tmp_path / plant, "toolchain")
        if plant == "pointer":
            (p.worktree / "tally" / ".git").write_text(
                f"gitdir: {p.root}/.git\n", encoding="utf-8"
            )
        else:
            (p.worktree / "tally" / ".git").mkdir()
        code, _out, err = landed._judged_bash(
            p, "mv tally/units.py tally/moved.py")
        _blocked(code, _out, err)


def test_the_plant_cells_through_the_whole_registry(tmp_path):
    """The append, the move and the implementer's write behind a plant,
    through the whole registry (red on the base: 0) — the planted anchor's
    answer rides the registry's judged call as it rides the write row."""
    p = landed._project(tmp_path / "devops", "toolchain")
    (p.worktree / "tally" / ".git").write_text(
        f"gitdir: {p.root}/.git\n", encoding="utf-8"
    )
    for command in ("echo x >> tally/units.py",
                    "mv tally/units.py tally/moved.py"):
        code, _out, err = _judged_registry(p, command)
        _blocked(code, _out, err)
    story = rule_projects.story_project(tmp_path / "impl")
    parser = story.worktree / "src" / "parser"
    parser.mkdir(parents=True, exist_ok=True)
    (parser / "tests.rs").write_text("// story-made tests\n", encoding="utf-8")
    (parser / "impl.py").write_text("X = 1\n", encoding="utf-8")
    (parser / ".git").write_text(f"gitdir: {story.root}/.git\n",
                                 encoding="utf-8")
    code, _out, err = _impl_registry(story, "echo x > src/parser/tests.rs")
    _blocked(code, _out, err, block_code="class_not_granted")


def test_the_copy_over_arm_computed(tmp_path):
    """The copy-over arm of the reader, computed with the tree's own
    functions — no landed builder lays a copy-over destination that stands
    as a directory, so the test says so: the landed form
    ``cp -r tally tally2`` unchanged (the directory-copy control above),
    its destination ``tally2`` laid standing by the test's own hand, and
    the reader answers the standing destination. No command is handed to
    the hook (red on the base: the function is not there; red under the
    arm's break row)."""
    from vsdd.hooks.shell import parse
    from vsdd.hooks.writes import whole_directory_targets

    p = landed._project(tmp_path, "toolchain")
    standing = p.worktree / "tally2"
    standing.mkdir()
    segment = parse("cp -r tally tally2", str(p.worktree)).segments[0]
    assert whole_directory_targets(segment) == (str(standing),)


def test_the_xargs_reading_of_the_reader(tmp_path):
    """The xargs reading, at the function over fields built in the test —
    no landed form names a directory behind ``xargs`` (the landed forms
    behind it name no directory; the record says so). The built call
    ``xargs rm -rf src`` answers the directory; under the reading's break
    the reader answers nothing."""
    from vsdd.hooks.shell import Segment
    from vsdd.hooks.writes import whole_directory_targets

    segment = Segment(text="xargs rm -rf src", joiner="", assignments=(),
                      program="xargs", args=("rm", "-rf", "src"),
                      redirects=(), where=str(tmp_path), opaque=False)
    assert whole_directory_targets(segment) == (str(tmp_path / "src"),)


def test_the_inner_reading_at_the_cell(tmp_path, monkeypatch):
    """The inner reading, at the cell: ``sh -c 'rm -rf src'`` (the landed
    destructive test's form) for the implementer in its world is refused
    ``class_not_granted`` (red on the base: 0), and the subshell forms of
    the landed interior-quoting test over a story-made directory laid over
    the small bound are refused whole."""
    story = rule_projects.story_project(tmp_path / "i")
    parser = story.worktree / "src" / "parser"
    parser.mkdir(parents=True, exist_ok=True)
    (parser / "tests.rs").write_text("// story-made tests\n", encoding="utf-8")
    (parser / "impl.py").write_text("X = 1\n", encoding="utf-8")
    code, _out, err = landed._judged_bash(story, "sh -c 'rm -rf src'",
                                          agent_type="vsdd-factory:implementer")
    _blocked(code, _out, err, block_code="class_not_granted")
    p = landed._project(tmp_path / "t", "toolchain",
                        source=["tally/**", "**/*.py"])
    build = p.worktree / "builddir"
    build.mkdir()
    for name in ("a.py", "b.py", "c.py"):
        (build / name).write_text("X = 1\n", encoding="utf-8")
    spaced = p.worktree / "build dir"
    spaced.mkdir()
    for name in ("a.py", "b.py", "c.py"):
        (spaced / name).write_text("X = 1\n", encoding="utf-8")
    from vsdd.rules import write_scopes as rule

    monkeypatch.setattr(rule, "_DIRECTORY_BOUND", 2)
    for command in ("(rm -rf builddir)", '(rm -rf "build dir")',
                    '(git rm -r "build dir")'):
        code, _out, err = landed._judged_bash(p, command)
        _blocked(code, _out, err, block_code="class_not_granted")


def test_the_busybox_reading_of_the_reader(tmp_path):
    """The busybox reading, at the function over fields built in the test —
    the landed forms behind busybox name no directory (a link maker and two
    removers of one file; the record says so). The built call through
    ``busybox`` answers the directory; under the reading's break the reader
    answers nothing."""
    from vsdd.hooks.shell import Segment
    from vsdd.hooks.writes import whole_directory_targets

    segment = Segment(text="busybox rm -rf src", joiner="", assignments=(),
                      program="busybox", args=("rm", "-rf", "src"),
                      redirects=(), where=str(tmp_path), opaque=False)
    assert whole_directory_targets(segment) == (str(tmp_path / "src"),)


def test_the_git_rm_arm_at_the_cell(tmp_path):
    """The ``git rm -r`` arm, at the cell: the landed destructive table's
    form ``git rm -r src`` for the implementer in its world is refused
    ``class_not_granted`` (red on the base: 0)."""
    story = rule_projects.story_project(tmp_path)
    parser = story.worktree / "src" / "parser"
    parser.mkdir(parents=True, exist_ok=True)
    (parser / "tests.rs").write_text("// story-made tests\n", encoding="utf-8")
    (parser / "impl.py").write_text("X = 1\n", encoding="utf-8")
    code, _out, err = landed._judged_bash(story, "git rm -r src",
                                          agent_type="vsdd-factory:implementer")
    _blocked(code, _out, err, block_code="class_not_granted")


def test_rm_without_the_recursive_option_names_no_directory(tmp_path):
    """rm's recursive-option condition, at the function over the segment
    the tree's own shell reader parses from the landed form
    ``rm tally/units.py`` (the round of co-final-product-303's cell): the
    reader answers no target for the plain remover of a file; with the
    condition dropped it answers the file (red by the assertion there)."""
    from vsdd.hooks.shell import parse
    from vsdd.hooks.writes import whole_directory_targets

    segment = parse("rm tally/units.py", str(tmp_path)).segments[0]
    assert whole_directory_targets(segment) == ()


def test_the_mv_dash_t_sources_at_the_function(tmp_path):
    """The ``mv -t`` sources, at the function over the landed form of the
    variable-targets rows, the short spelling with its two sources and the
    long spelling ``--target-directory=`` with its one, each as the rows
    hold it: every source is answered and the directory is not
    (no landed form names a standing directory of the project as such a
    source; the record says so)."""
    from vsdd.hooks.shell import parse
    from vsdd.hooks.writes import whole_directory_targets

    for text, plain in (
            ("mv -t /tmp /tmp/a.txt '{plugin}/py/vsdd/gates/gate_wave.py'",
             ("/tmp/a.txt",)),
            ("mv --target-directory=/tmp '{plugin}/py/vsdd/gates/gate_wave.py'",
             ())):
        segment = parse(text, str(tmp_path)).segments[0]
        targets = whole_directory_targets(segment)
        assert all(word in targets for word in plain), (text, targets)
        assert any(word.endswith("/py/vsdd/gates/gate_wave.py")
                   for word in targets), (text, targets)
        assert "/tmp" not in targets, (text, targets)


def test_the_edge_of_the_bound(tmp_path, monkeypatch):
    """The edge of the bound, at the cell: with the bound laid to N through
    the module's own name, a directory of exactly N of the row's own files
    answers as its files and one of N+1 is refused whole (red on the base,
    where both answer 0)."""
    p = landed._project(tmp_path, "toolchain",
                        source=["tally/**", "**/*.py"])
    mine = p.worktree / "mine"
    mine.mkdir()
    (mine / "a.py").write_text("A = 1\n", encoding="utf-8")
    (mine / "b.py").write_text("B = 2\n", encoding="utf-8")
    from vsdd.rules import write_scopes as rule

    monkeypatch.setattr(rule, "_DIRECTORY_BOUND", 2)
    _allowed(*landed._judged_bash(p, "mv mine mine2"))
    (mine / "c.py").write_text("C = 3\n", encoding="utf-8")
    code, _out, err = landed._judged_bash(p, "mv mine mine2")
    assert code == 10, err
    assert "write-scopes/class_not_granted" in err, err


def test_the_anchor_answers_the_class_table_fault_at_the_cell(tmp_path,
                                                             monkeypatch):
    """The anchor's class-table fault, at the cell: the kept form
    ``echo x >> tally/units.py`` behind a planted pointer file with the
    context's own table faulted by the test answers the block
    ``class_not_granted``, never the pass (red on the base, where no anchor
    is asked)."""
    from vsdd.hooks.model import Ctx

    p = landed._project(tmp_path, "toolchain")
    (p.worktree / "tally" / ".git").write_text(
        f"gitdir: {p.root}/.git\n", encoding="utf-8"
    )

    def broken(self, *args, **kwargs):
        raise RuntimeError("the class table is broken")

    monkeypatch.setattr(Ctx, "_class_table", broken)
    code, _out, err = landed._judged_bash(p, "echo x >> tally/units.py")
    _blocked(code, _out, err, block_code="class_not_granted")


# --- (P5): the gate to the project --------------------------------------------


def test_a_call_made_through_a_link_into_the_project_is_asked(tmp_path):
    """(T16-a) The call's place spelled through a link outside the project
    that leads to the story worktree: the kept forms are refused
    ``create_only`` (red on the base: 0) — the gate reads where the
    directory resolves to, not the word as typed (term (16))."""
    p = landed._project(tmp_path / "beside", "toolchain")
    door = tmp_path / "door"
    door.symlink_to(p.worktree)
    for command in ("mv tally tally2", "git mv tally tally2", "rm -r tally"):
        code, _out, err = _judged_at(p.root, door, command)
        _blocked(code, _out, err)


def test_a_directory_named_behind_a_link_is_asked(tmp_path):
    """(T16-b) The directory's own name a link outside the project that
    leads to the directory in it, as the kept play's world C lays it
    (tools/play_gate.py of the third pass's evidence): the link
    ``outside/tally`` leads to the worktree's ``tally`` and the call's place
    is ``outside``; the kept forms, unchanged, are refused ``create_only``
    by the write row (red on the base: 0; red under the row that makes the
    gate read the word as typed, G2)."""
    p = landed._project(tmp_path / "w", "toolchain")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "tally").symlink_to(p.worktree / "tally")
    for command in ("mv tally tally2", "mv tally/ tally2", "rm -r tally",
                    "rm -rf tally"):
        code, _out, err = _judged_at(p.root, outside, command)
        _blocked(code, _out, err)


def test_a_folder_that_holds_the_project_root_counts_as_of_it(tmp_path):
    """(T17) A folder that holds the project's root: the landed builder
    called on a folder named as the kept word names it, the call's place
    its parent — the moved and removed whole folder is refused by the write
    rule (red on the base: 0), and the row that drops the second half of
    the gate turns it red (term (17): one word on a parent must not take
    the project — here the parent is asked as of the project). The walked
    file's block there carries ``story_only``, a code outside the two that
    take the ruled remedy, so its own words and its own remedy stand and
    the ruled remedy does not (the head's word (W4); red under the row that
    gives every code the ruled remedy, R2). The implementer's cell of the
    kept play's world E with it: the kept word ``src`` names a folder that
    holds the project's root."""
    p = landed._project(tmp_path / "world" / "tally", "toolchain")
    parent = tmp_path / "world"
    for command in ("mv tally tally2", "git mv tally tally2"):
        code, _out, err = _judged_at(p.root, parent, command)
        _blocked(code, _out, err, block_code="story_only")
        assert "writes project code only inside one" in err, err
        assert "Instead: Write under" in err, err
        assert "the files the row may write" not in err, err
    (tmp_path / "e" / "src").mkdir(parents=True)
    story = rule_projects.story_project(tmp_path / "e" / "src")
    parser = story.worktree / "src" / "parser"
    parser.mkdir(parents=True, exist_ok=True)
    (parser / "impl.py").write_text("X = 1\n", encoding="utf-8")
    (parser / "tests.rs").write_text("// story-made tests\n", encoding="utf-8")
    code, _out, err = _judged_at(story.root, tmp_path / "e", "mv src src2",
                                 agent_type="vsdd-factory:implementer")
    _blocked(code, _out, err, block_code="story_only")
    assert "writes project code only inside one" in err, err
    assert "the files the row may write" not in err, err


def test_a_scratch_directory_beside_the_project_answers_as_the_base(
        tmp_path, monkeypatch):
    """(T18) A directory of more files than the bound outside the project,
    in a scratch folder beside the project that is the call's place: the
    whole-directory forms answer 0 for devops and for the implementer, by
    the write row alone and through the whole registry (red on ``since``:
    10 write-scopes/class_not_granted), and the same directories laid
    inside the story worktree stay refused whole by the same kept forms
    (the control, as the kept play's world F2 lays it). The directories are
    laid over the small bound, as the kept play's world F lays them
    (tools/play_gate.py of the third pass's evidence). The main session and
    a caller of no page meet nothing in a scratch folder of the same
    directories: by the write row alone each kept form answers 0."""
    from vsdd.rules import write_scopes as rule

    monkeypatch.setattr(rule, "_DIRECTORY_BOUND", 2)
    forms = ("rm -rf target", "mv mine mine2", "rm -rf mine")
    for name in ("devops", "impl"):
        if name == "devops":
            p = landed._project(tmp_path / ("holder-" + name), "toolchain",
                                source=["tally/**", "**/*.py"])
            who = "vsdd-factory:devops"
        else:
            p = rule_projects.story_project(tmp_path / ("holder-" + name))
            who = "vsdd-factory:implementer"
        scratch = tmp_path / ("scratch-" + name)
        scratch.mkdir()
        _lay_over_the_small_bound(scratch)
        for command in forms:
            _allowed(*_judged_at(p.root, scratch, command, agent_type=who))
            _allowed(*_judged_at(p.root, scratch, command, agent_type=who,
                                 whole_registry=True))
        # the control: the same directories inside the story worktree are
        # refused whole, by the same kept forms
        _lay_over_the_small_bound(p.worktree)
        for command in forms:
            code, _out, err = _judged_at(p.root, p.worktree, command,
                                         agent_type=who)
            _blocked(code, _out, err, block_code="class_not_granted")
    # the main session and a caller of no page meet nothing there
    p = landed._project(tmp_path / "holder-main", "toolchain",
                        source=["tally/**", "**/*.py"])
    scratch = tmp_path / "scratch-main"
    scratch.mkdir()
    _lay_over_the_small_bound(scratch)
    for command in forms:
        _allowed(*_main_judged(p.root, scratch, command))
        _allowed(*_judged_at(p.root, scratch, command,
                             agent_type="general-purpose"))


def _lay_over_the_small_bound(place):
    """``target`` and ``mine`` of three files each in ``place``, over the
    bound of two the test lays through the module's own name — the kept
    play's world F at the small bound, its own file names."""
    (place / "target").mkdir()
    (place / "mine").mkdir()
    for i in range(3):
        (place / "target" / f"o{i:04d}.bin").write_bytes(b"\0")
        (place / "mine" / f"made{i:04d}.py").write_text("X = 1\n",
                                                        encoding="utf-8")


def test_the_gate_reads_where_the_word_resolves(tmp_path):
    """The second case of term (16), a path that leaves the project and
    comes back, shown by ONE TEST OF THE GATE'S OWN FUNCTION over places
    built in the test's own temporary folder — no kept and no landed form
    of a mover or of a recursive remover spells a directory through a
    detour, so no command is handed to the hook. The detour passes through
    a folder built beside the project, outside it, climbs out of that
    folder by ``..`` and comes into the project's ``tally``: the gate reads
    it at the place it comes to, of the project; handed the word
    unnormalised it would read it outside (red under the row G4, the
    director's term (34)). A word that begins with the project's own
    letters reads of the project by its letters under either reading, so
    no assertion of one could fail and none stands here. A word whose
    directory is a link outside the project that leads into it is read
    where it resolves (red under G2)."""
    p = landed._project(tmp_path / "holder", "toolchain")
    from vsdd.rules.write_scopes import _directory_of_project

    class _Proj:
        root = p.root

    class _Ctx:
        project = _Proj()

    beside = tmp_path / "beside"
    beside.mkdir()
    came_back = os.path.join(str(beside), "..",
                             os.path.relpath(str(p.root), str(tmp_path)),
                             "tally")
    assert _directory_of_project(_Ctx(), came_back)
    through_link = tmp_path / "door"
    through_link.symlink_to(p.worktree)
    assert _directory_of_project(_Ctx(), str(through_link / "tally"))


def test_the_gate_leaves_a_linked_out_word_outside(tmp_path):
    """(W3) A directory typed inside the project that resolves outside it —
    a link in the project that leads out — is outside the gate and answers
    as the base: the gate's own function answers against the resolution
    (the limit named in the record; no command handed to the hook)."""
    p = landed._project(tmp_path, "toolchain")
    from vsdd.rules.write_scopes import _directory_of_project

    class _Proj:
        root = p.root

    class _Ctx:
        project = _Proj()

    out = tmp_path / "outside-world"
    out.mkdir()
    link = p.worktree / "gateway"
    link.symlink_to(out)
    assert not _directory_of_project(_Ctx(), str(link))


def test_the_walk_takes_no_directory_outside_the_gate(tmp_path, monkeypatch):
    """The gate's seat in the walk's state (the confirmer's entry
    co-final-product-519-r3-C1-1 part (2)), at the function over a stand-in
    context as the gate-function tests use: the kept form ``rm -rf mine``,
    parsed by the tree's own shell reader at a scratch folder beside the
    project and in the story worktree, each place holding a ``mine`` laid
    by the test; the walk holds the worktree's ``mine`` and no entry for the
    scratch folder's, so no file outside the gate rides the call's batch
    (red under the row that drops the seat, G5). No command is handed to
    the hook."""
    from vsdd.hooks.shell import parse
    from vsdd.hooks.writes import write_targets
    from vsdd.rules import write_scopes as rule

    p = landed._project(tmp_path / "holder", "toolchain")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    for place in (scratch, p.worktree):
        (place / "mine").mkdir()
        (place / "mine" / "a.py").write_text("A = 1\n", encoding="utf-8")
    segments = [parse("rm -rf mine", str(place)).segments[0]
                for place in (scratch, p.worktree)]

    class _Proj:
        root = p.root

    class _Ctx:
        project = _Proj()

        def __init__(self):
            self._cache = {}

    monkeypatch.setattr(
        rule, "_segment_targets",
        lambda _ctx: iter([(segment, write_targets(segment))
                           for segment in segments]))
    state = rule._walked_state(_Ctx())
    assert os.path.abspath(str(p.worktree / "mine")) in state, state
    assert os.path.abspath(str(scratch / "mine")) not in state, state
