"""Path classes (plan hook-runner-b 3.1, 7; test_classes.py)."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, read_events
from vsdd.hooks.model import Advise, Ctx, RuleEntry

READER = "tests.hooks.test_classes"


def check(ctx, cfg):
    """The fixture rule of test_invalid_policy_is_the_rules_fault: it reads
    ``ctx.classes`` and says so. Imported by RuleEntry.load through READER."""
    return Advise("classes_probe", ",".join(ctx.classes))


def make_ctx(project, overrides=None, env_extra=None, tool="Edit"):
    payload = helpers.payload("PreToolUse/edit-main.json")
    payload["cwd"] = str(project)
    payload["tool_name"] = tool
    payload.update(overrides or {})
    return Ctx(payload, base_env(project, env_extra), "gate", str(project))


def edit(project, relative):
    return {"tool_input": {"file_path": str(project / relative)}}


def test_state_classes_innermost_first(tmp_path):
    project = helpers.make_project(tmp_path)
    (project / ".factory" / "specs" / "product").mkdir(parents=True)
    (project / ".factory" / "specs" / "product" / "brief.md").write_text("b\n")
    (project / ".factory" / "local" / "runs").mkdir(parents=True)
    (project / ".factory" / "local" / "runs" / "r.json").write_text("{}\n")

    brief = make_ctx(project, edit(project, ".factory/specs/product/brief.md"))
    # The contained class before its container; a state path is never "project".
    assert brief.classes == ("brief", "spec-product")

    run = make_ctx(project, edit(project, ".factory/local/runs/r.json"))
    assert run.classes == ("runs", "local")

    config = make_ctx(project, edit(project, ".factory/factory.toml"))
    assert config.classes == ("config",)

    # The same answer from the function itself, target or not:
    assert brief.classes_of(project / ".factory" / "specs" / "product" / "brief.md") == (
        "brief",
        "spec-product",
    )


def test_product_class_by_precedence(tmp_path):
    project = helpers.make_project(tmp_path)
    (project / ".factory" / "factory.toml").write_text(
        'schema = 1\n[paths]\ntests = ["src/**/tests.rs"]\nsource = ["src/**"]\n',
        encoding="utf-8",
    )
    (project / "src" / "parser").mkdir(parents=True)

    main = make_ctx(project, edit(project, "src/parser/tests.rs"))
    assert main.classes == ("tests", "project")

    # A product path in a story worktree is classed against the worktree root:
    worktree = project / ".worktrees" / "S-1.02"
    worktree.mkdir(parents=True)
    git_dir = project / ".git" / "worktrees" / "S-1.02"
    git_dir.mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "HEAD").write_text("ref: story/S-1.02\n", encoding="utf-8")
    inside = make_ctx(project, {
        "cwd": str(worktree),
        "tool_input": {"file_path": str(worktree / "src" / "parser" / "tests.rs")},
    })
    # cwd is inside the worktree, so it is also the caller's own:
    assert inside.classes == ("tests", "project", "own-worktree")
    # ... and, `where` naming the worktree, it is also the caller's own:
    assert inside.classes_of(worktree / "src" / "parser" / "tests.rs", where=str(worktree)) == (
        "tests",
        "project",
        "own-worktree",
    )

    # A path no glob matches is unclassified (still project):
    stray = make_ctx(project, edit(project, "readme.md"))
    assert stray.classes == ("unclassified", "project")


def test_computed_classes(tmp_path, monkeypatch):
    fake_temp = tmp_path / "temproot"
    fake_temp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(fake_temp))

    project = helpers.make_project(tmp_path)
    worktree = project / ".worktrees" / "S-1.02"
    worktree.mkdir(parents=True)
    git_dir = project / ".git" / "worktrees" / "S-1.02"
    git_dir.mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "HEAD").write_text("ref: story/S-1.02\n", encoding="utf-8")

    # project: inside the project, outside the state directory. tmp: the
    # system temporary directory. outside: under none of them.
    inside = make_ctx(project, edit(project, "a.rs"))
    assert inside.classes == ("unclassified", "project")
    assert make_ctx(project, {"tool_input": {"file_path": str(fake_temp / "f.rs")}}).classes == (
        "unclassified",
        "tmp",
    )
    assert make_ctx(project, {"tool_input": {"file_path": "/opt/vsdd-classes-probe/f.rs"}}).classes == (
        "unclassified",
        "outside",
    )

    # The plugin directory is neither project nor outside, when the platform
    # named it:
    plugin = tmp_path / "plugin"
    plugin_ctx = make_ctx(
        project,
        {"tool_input": {"file_path": str(plugin / "py" / "x.py")}},
        env_extra={"CLAUDE_PLUGIN_ROOT": str(plugin)},
    )
    assert plugin_ctx.classes == ("unclassified",)

    # own-worktree, by `where`, which defaults to the payload cwd:
    own = make_ctx(project, {
        "cwd": str(worktree),
        "tool_input": {"file_path": str(worktree / "n.md")},
    })
    assert "own-worktree" in own.classes
    # A path in no worktree is never own-worktree:
    assert "own-worktree" not in inside.classes
    # ... and `where` given by hand decides for a path of that worktree:
    assert "own-worktree" in make_ctx(project, edit(project, "a.rs")).classes_of(
        worktree / "n.md", where=str(worktree)
    )


def test_real_temporary_directory_is_tmp(tmp_path):
    """A real temporary file is ``tmp``: the system temporary directory is
    compared resolved, so macOS's ``/var`` symlink does not turn ``tmp``
    into ``outside`` (S3R-hook-runner-b-3)."""
    project = helpers.make_project(tmp_path)
    real_dir = Path(tempfile.mkdtemp(prefix="vsdd-classes-tmp-"))
    try:
        (real_dir / "f.rs").write_text("x\n", encoding="utf-8")
        ctx = make_ctx(project, {"tool_input": {"file_path": str(real_dir / "f.rs")}})
        assert ctx.classes == ("unclassified", "tmp")
    finally:
        shutil.rmtree(real_dir, ignore_errors=True)


def test_project_inside_temporary_directory_is_not_tmp(tmp_path):
    """A project may sit under the system temporary directory (Linux CI, a
    ramdisk); its paths are project and state paths, never also ``tmp`` —
    the regions of classes.toml's closing comment are separate
    (S3R-hook-runner-b-4)."""
    outer = Path(tempfile.mkdtemp(prefix="vsdd-classes-proj-"))
    try:
        project = helpers.make_project(outer / "deep")
        (project / "a.rs").write_text("x\n", encoding="utf-8")
        product = make_ctx(project, edit(project, "a.rs"))
        assert product.classes == ("unclassified", "project")
        state = make_ctx(project, edit(project, ".factory/factory.toml"))
        assert state.classes == ("config",)
    finally:
        shutil.rmtree(outer, ignore_errors=True)


def test_symlinked_target_classes_both_forms(tmp_path):
    """A write through a symlink is judged by the destination and by the
    place the call names (rule-model 2.5: class matching tests both the
    literal and the resolved path; S3R-hook-runner-b-6)."""
    project = helpers.make_project(tmp_path)
    (project / ".factory" / "specs" / "product").mkdir(parents=True, exist_ok=True)
    (project / "src").mkdir()
    (project / "src" / "main.rs").write_text("x\n", encoding="utf-8")
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n[paths]\nsource = [\"src/**\"]\n", encoding="utf-8"
    )
    link = project / ".factory" / "specs" / "product" / "brief.md"
    link.symlink_to(project / "src" / "main.rs")

    ctx = make_ctx(project, edit(project, ".factory/specs/product/brief.md"))
    # The literal form's state classes, innermost first, then the resolved
    # form's product class and project:
    assert ctx.classes == ("brief", "spec-product", "source", "project")
    # The same answer from the function given the literal path — the call
    # names the place, the symlink names the destination, and both count:
    assert ctx.classes_of(ctx.target_literal) == ctx.classes


def test_spelling_through_symlinked_alias_classes_both_forms(tmp_path):
    """A ``file_path`` spelled through a symlinked ancestor of the project
    still classes both forms: the spelling matches no spelling of the resolved
    root, so the literal is anchored at the resolved parent with the leaf kept
    literal (S3R-hook-runner-b-6). The macOS ``/var`` case, spelled
    portably."""
    project = helpers.make_project(tmp_path)
    (project / ".factory" / "specs" / "product").mkdir(parents=True, exist_ok=True)
    (project / "src").mkdir()
    (project / "src" / "main.rs").write_text("x\n", encoding="utf-8")
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n[paths]\nsource = [\"src/**\"]\n", encoding="utf-8"
    )
    link = project / ".factory" / "specs" / "product" / "brief.md"
    link.symlink_to(project / "src" / "main.rs")

    # The call spells the brief through an alias of tmp_path, an ancestor of
    # the root, so the literal is under no spelling of the resolved project
    # root — the case macOS ships for every /var-prefixed project:
    alias = tmp_path / "alias"
    alias.symlink_to(tmp_path, target_is_directory=True)
    spelled = alias / "factory-project" / ".factory" / "specs" / "product" / "brief.md"
    ctx = make_ctx(project, {"tool_input": {"file_path": str(spelled)}})
    assert ctx.classes == ("brief", "spec-product", "source", "project")


def test_in_project_symlink_outside_stays_outside(tmp_path):
    """An in-project symlink whose destination lies outside the project, the
    plugin directory and tmp keeps ``outside``: the union keeps every class of
    both forms (S3R-hook-runner-b-C1-1) — a wall admitting ``project`` must
    not wave /etc/hosts through the link."""
    project = helpers.make_project(tmp_path)
    (project / "src").mkdir()
    (project / "src" / "wall-peek").symlink_to("/etc/hosts")

    ctx = make_ctx(project, edit(project, "src/wall-peek"))
    assert ctx.classes == ("unclassified", "project", "outside")


def test_reference_class(tmp_path):
    """A path under ``.reference/`` is in the reference class and no product
    class, wherever its own subdirectories pretend otherwise (D5, F4)."""
    project = helpers.make_project(tmp_path)
    (project / ".reference" / "repo" / "src").mkdir(parents=True)
    ctx = make_ctx(project, edit(project, ".reference/repo/src/x.rs"))
    assert ctx.classes == ("reference", "project")


def test_slash_tmp(tmp_path, monkeypatch):
    """``/tmp`` is the temporary directory too (D6, F1): a path under it is
    ``tmp``, not ``outside``."""
    import shutil

    scratch = Path(tempfile.mkdtemp(prefix="vsdd-classes-slashtmp-", dir="/tmp"))
    try:
        (scratch / "x.md").write_text("x\n", encoding="utf-8")
        project = helpers.make_project(tmp_path)
        ctx = make_ctx(project, {"tool_input": {"file_path": str(scratch / "x.md")}})
        assert ctx.classes == ("unclassified", "tmp")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def test_plugin_under_tmp(tmp_path, monkeypatch):
    """The plugin directory is tested before the temporary directory: a
    plugin under ``/tmp`` is ``plugin``, never ``tmp`` (D6)."""
    import shutil

    plugin = Path(tempfile.mkdtemp(prefix="vsdd-classes-plugtmp-", dir="/tmp"))
    try:
        (plugin / "py").mkdir()
        (plugin / "py" / "x.py").write_text("x\n", encoding="utf-8")
        project = helpers.make_project(tmp_path)
        ctx = make_ctx(
            project,
            {"tool_input": {"file_path": str(plugin / "py" / "x.py")}},
            env_extra={"CLAUDE_PLUGIN_ROOT": str(plugin)},
        )
        assert ctx.classes == ("unclassified",)
    finally:
        shutil.rmtree(plugin, ignore_errors=True)


def test_alias_spelled_directory_symlink(tmp_path):
    """A path spelled through an alias of the root, whose leaf side runs
    through an in-project directory symlink, classes both forms: the
    spelling names source inside the project, the destination is outside
    (S3R-hook-runner-b-6)."""
    project = helpers.make_project(tmp_path)
    (project / "src").mkdir()
    (project / "src" / "dirlink").symlink_to("/etc")
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n[paths]\nsource = [\"src/**\"]\n", encoding="utf-8"
    )
    alias = tmp_path / "alias"
    alias.symlink_to(tmp_path, target_is_directory=True)
    spelled = alias / "factory-project" / "src" / "dirlink" / "hosts.conf"
    ctx = make_ctx(project, {"tool_input": {"file_path": str(spelled)}})
    assert ctx.classes == ("source", "project", "unclassified", "outside")


def test_case_variant(tmp_path, monkeypatch):
    """Where the filesystem folds case, a path typed with a variant spelling
    of a stored name is classed by its on-disk spelling (D7, F2), and a
    spelling through a case variant of the root's own name collapses onto one
    form, region state, the on-disk spelling (finding
    widen-walls-write-r3-C2-1). Where nothing folds — the twin, staged here
    by stubbing the fold test — the typed spelling stands."""
    from vsdd.hooks import paths

    project = helpers.make_project(tmp_path)
    if paths._folds(project):
        ctx = make_ctx(project, edit(project, ".FACTORY/factory.toml"))
        assert ctx.classes == ("config",)
        # A spelling through a case variant of the root's own name is one
        # form, region state, the on-disk classes (finding
        # widen-walls-write-r3-C2-1; break: the re-rooting applied to the
        # anchored form only).
        (project / ".factory" / "specs" / "product").mkdir(parents=True, exist_ok=True)
        (project / ".factory" / "specs" / "product" / "brief.md").write_text("b\n")
        governing = make_ctx(project, edit(project, "src/lib.rs")).project
        upper_root = project.parent / project.name.upper()
        forms = paths.forms_of(
            upper_root / ".factory" / "specs" / "product" / "brief.md", governing
        )
        assert len(forms) == 1, [(str(f.path), f.classes) for f in forms]
        assert forms[0].region == "state"
        assert forms[0].classes == ("brief", "spec-product")
        # The same collapse for a product path of a story worktree: the
        # classes of the case-variant spelling are the physical spelling's.
        story = helpers.make_project(tmp_path, story="S-9.01")
        (story / "src").mkdir(exist_ok=True)
        (story / "src" / "lib.rs").write_text("x\n")
        story_governing = make_ctx(story, edit(story, "src/lib.rs")).project
        upper_story = story.parent / story.name.upper()
        variant = paths.classes_of(
            upper_story / ".worktrees" / "S-9.01" / "src" / "lib.rs", story_governing
        )
        physical = paths.classes_of(
            story / ".worktrees" / "S-9.01" / "src" / "lib.rs", story_governing
        )
        assert variant == physical
    # The twin: a filesystem that does not fold keeps the typed spelling.
    monkeypatch.setattr(paths, "_folds", lambda root: False)
    ctx2 = make_ctx(project, edit(project, ".FACTORY/factory.toml"))
    assert ctx2.classes == ("unclassified", "project")


def test_forms_union(tmp_path):
    """``forms_of`` gives each form's classes apart, the place the call
    names first, with each form's region; ``classes_of`` is their union."""
    from vsdd.hooks import paths

    project = helpers.make_project(tmp_path)
    (project / ".factory" / "specs" / "product").mkdir(parents=True, exist_ok=True)
    (project / "src").mkdir()
    (project / "src" / "main.rs").write_text("x\n", encoding="utf-8")
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n[paths]\nsource = [\"src/**\"]\n", encoding="utf-8"
    )
    link = project / ".factory" / "specs" / "product" / "brief.md"
    link.symlink_to(project / "src" / "main.rs")

    governing = make_ctx(project, edit(project, "src/main.rs")).project

    forms = paths.forms_of(link, None, where=str(project))
    assert len(forms) == 1  # without a project there is one form
    assert paths.REGIONS == ("state", "project", "plugin", "tmp", "outside")
    assert forms[0].region == "tmp"  # the pytest tree is the temporary directory

    forms = paths.forms_of(link, governing, where=str(project))
    assert [form.region for form in forms] == ["state", "project"]
    assert forms[0].classes == ("brief", "spec-product")
    assert forms[1].classes == ("source", "project")
    assert paths.classes_of(link, governing, where=str(project)) == (
        "brief",
        "spec-product",
        "source",
        "project",
    )


def test_stray_state_path(tmp_path):
    """Check 5's one home: a ``.factory`` path inside a worktree strays; the
    real state path and every path without the segment do not. Where the
    filesystem folds case, a case variant of the segment strays too (D7,
    finding WR-walls-write-7)."""
    from vsdd.hooks import paths

    project = helpers.make_project(tmp_path, story="S-9.01")
    governing = make_ctx(project, edit(project, "src/lib.rs")).project
    root = Path(project).resolve()
    worktree = root / ".worktrees" / "S-9.01"

    # A stray copy that already exists on disk is still a stray copy: the
    # identity half must not read an existing .factory directory as the state
    # directory (finding widen-walls-write-r3-C2-2; break: the existence test
    # kept, the samefile half dropped).
    (worktree / ".factory" / "specs").mkdir(parents=True, exist_ok=True)
    strayed = paths.stray_state_path(worktree / ".factory" / "specs" / "prd.md", governing)
    assert strayed == root / ".factory" / "specs" / "prd.md"
    # deep nesting returns what follows the last .factory component
    strayed = paths.stray_state_path(worktree / ".factory" / "a" / "b.md", governing)
    assert strayed == root / ".factory" / "a" / "b.md"
    # the real state path, its resolved form and a path without the segment
    assert paths.stray_state_path(root / ".factory" / "specs" / "prd.md", governing) is None
    assert paths.stray_state_path(root / "src" / "lib.rs", governing) is None
    assert paths.stray_state_path(root / "src" / "lib.rs", None) is None

    # a case variant of the segment, where the filesystem folds
    if paths._folds(root):
        # the variant stray copy exists too, and still strays (finding
        # widen-walls-write-r3-C2-2)
        (worktree / ".FACTORY" / "specs").mkdir(parents=True, exist_ok=True)
        strayed = paths.stray_state_path(
            worktree / ".FACTORY" / "specs" / "prd.md", governing
        )
        assert strayed == root / ".factory" / "specs" / "prd.md"
        # a stray copy of the worktree spelled through a case variant of the
        # root's own name, its directory present, still strays (finding
        # widen-walls-write-r3-C2-2)
        upper = root.parent / root.name.upper()
        (upper / ".worktrees" / "S-9.01" / ".factory" / "specs").mkdir(
            parents=True, exist_ok=True
        )
        strayed = paths.stray_state_path(
            upper / ".worktrees" / "S-9.01" / ".factory" / "specs" / "prd.md",
            governing,
        )
        assert strayed == root / ".factory" / "specs" / "prd.md"
        # a case variant spelled under the state directory itself is inside
        # it, and strays not (finding WR-walls-write-C1-2)
        assert paths.stray_state_path(root / ".FACTORY" / "specs" / "brief.md", governing) is None
        # a case variant spelled through an alias of the project's parent is
        # inside the state directory too — the resolved form is respelled on
        # disk beside the typed one — and the worktree case variant under the
        # same alias still strays (finding WR-walls-write-C1-2, round 3)
        alias_tree = tmp_path / "factory-alias-tree"
        alias_tree.symlink_to(tmp_path, target_is_directory=True)
        alias_root = alias_tree / root.name
        assert (
            paths.stray_state_path(alias_root / ".FACTORY" / "specs" / "brief.md", governing)
            is None
        )
        strayed = paths.stray_state_path(
            alias_root / ".worktrees" / "S-9.01" / ".FACTORY" / "specs" / "prd.md", governing
        )
        assert strayed == root / ".factory" / "specs" / "prd.md"
        # a spelling through a case variant of the root's own name, or of an
        # ancestor's, is inside the state directory by identity: the on-disk
        # respell stops at the resolved root and realpath keeps the typed
        # case, so only samefile of the prefix up to the .factory-named
        # component decides it (finding WR-walls-write-C1-2; break: dropping
        # the samefile test in stray_state_path)
        upper = root.parent / root.name.upper()
        assert (
            paths.stray_state_path(upper / ".factory" / "specs" / "brief.md", governing)
            is None
        )
        assert (
            paths.stray_state_path(upper / ".FACTORY" / "specs" / "brief.md", governing)
            is None
        )
        grand = root.parent.parent / root.parent.name.upper() / root.name
        assert (
            paths.stray_state_path(grand / ".factory" / "specs" / "brief.md", governing)
            is None
        )
        assert (
            paths.stray_state_path(grand / ".FACTORY" / "specs" / "brief.md", governing)
            is None
        )
        # the worktree case variant under the case-variant root still strays
        strayed = paths.stray_state_path(
            upper / ".worktrees" / "S-9.01" / ".FACTORY" / "specs" / "prd.md", governing
        )
        assert strayed == root / ".factory" / "specs" / "prd.md"


def test_unlistable_directory(tmp_path):
    """On a folding filesystem, a directory that cannot be listed makes
    ``forms_of`` raise the ``OSError`` of ``os.listdir`` — the typed spelling
    is not silently kept (plan 3.1, changed promise (e); finding
    WR-walls-write-3). Skipped where nothing folds."""
    import os

    from vsdd.hooks import paths

    project = helpers.make_project(tmp_path)
    (project / "src" / "parser").mkdir(parents=True)
    (project / "src" / "parser" / "tests.rs").write_text("// x\n", encoding="utf-8")
    root = Path(project).resolve()
    if not paths._folds(root):
        pytest.skip("this filesystem does not fold case")
    governing = make_ctx(project, edit(project, "src/lib.rs")).project
    os.chmod(root / "src" / "parser", 0o311)
    try:
        with pytest.raises(OSError):
            paths.forms_of(root / "src" / "parser" / "TESTS.rs", governing)
    finally:
        os.chmod(root / "src" / "parser", 0o755)


def test_dotdot_after_symlink(tmp_path):
    """A path typed with ``..`` after a symlinked component adds the
    physical form: ``realpath`` of the raw text, whose ``..`` binds to the
    symlink's target, so a state directory reached that way is judged
    (finding WR-walls-write-8)."""
    from vsdd.hooks import paths

    project = helpers.make_project(tmp_path)
    governing = make_ctx(project, edit(project, "src/lib.rs")).project
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    link = scratch / "lnk"
    link.symlink_to(project / ".factory" / "specs" / "product")

    typed = scratch / "lnk" / ".." / "x.md"
    forms = paths.forms_of(typed, governing, where=str(scratch), raw=str(typed))
    regions = [form.region for form in forms]
    assert regions == ["tmp", "state"], [(str(f.path), f.region) for f in forms]
    physical = forms[1].path
    assert physical == (project.resolve() / ".factory" / "specs" / "x.md")
    # without the raw text the lexical forms alone are judged
    forms = paths.forms_of(typed, governing, where=str(scratch))
    assert [form.region for form in forms] == ["tmp"]


def test_invalid_policy_is_the_rules_fault(tmp_path, monkeypatch):
    import vsdd.hooks.policy as hooks_policy
    import vsdd.policy as vsdd_policy

    project = helpers.make_project(tmp_path)
    (project / ".factory" / "specs" / "product").mkdir(parents=True)
    (project / ".factory" / "specs" / "product" / "brief.md").write_text("b\n")
    (project / "src").mkdir()
    (project / "src" / "main.rs").write_text("x\n", encoding="utf-8")

    original_load = hooks_policy._load_table

    def broken(name):
        raise OSError(f"broken table {name}")

    def missing(name):
        raise FileNotFoundError(f"classes.toml missing ({name})")

    entries = (
        RuleEntry(
            id="classes-reader",
            on=(("PreToolUse", ("Edit",)),),
            kind="gate",
            fail="closed",
            module=READER,
        ),
    )

    def fire(file_path):
        payload = helpers.payload("PreToolUse/edit-main.json")
        payload["cwd"] = str(project)
        payload["tool_input"] = {"file_path": str(file_path)}
        code, out, err = helpers.run_hook(payload, "gate", entries=entries, env=base_env(project))
        assert code == 10, (out, err)
        assert "policy_invalid" in err
        assert any(event.get("code") == "policy_invalid" for event in read_events(project))

    # A state path: the class table the runner itself reads does not load.
    monkeypatch.setattr(hooks_policy, "_load_table", broken)
    monkeypatch.setattr(hooks_policy, "_policy", None)
    fire(project / ".factory" / "specs" / "product" / "brief.md")

    # A product path: the tables load for the runner, but the load
    # path_class makes for classes.toml fails — the same refusal, not a
    # leaked FileNotFoundError (S3R-hook-runner-b-5).
    monkeypatch.setattr(hooks_policy, "_load_table", original_load)
    monkeypatch.setattr(hooks_policy, "_policy", None)
    monkeypatch.setattr(vsdd_policy, "load", missing)
    fire(project / "src" / "main.rs")
