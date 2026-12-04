"""The round fix-retire-physical's own (fix-release-seam-C1-2): the retire
unlinks only a path that, resolved physically -- every link followed, ``..``
applied after the links -- stands inside the project and inside the class
that allows deletion. A path through a directory link that leaves the
project is refused with its reason and the file outside the project stands,
however the path is spelled and whichever way the retire is reached: the
function, the command ``vsdd retire``, the checkpoint's retire of a done
record's ``data.superseded``. A directory swapped for a link after the
class decision -- or at the last reading before the unlink -- takes the
deletion to the file that was judged, never through the link.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from vsdd.state import registers

from .test_registers_ideas_support import project, vsdd

VICTIM = "2026-11-30-victim.md"
TEXT = "the file outside the project\n"


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _outside(tmp_path, name=VICTIM, text=TEXT) -> Path:
    """A directory beside the project with a file one level above ``deep``."""
    deep = Path(tmp_path) / "outdir" / "deep"
    deep.mkdir(parents=True, exist_ok=True)
    victim = deep.parent / name
    victim.write_text(text, encoding="utf-8")
    return victim


def _linked(root: Path, klass: str, name: str, target) -> Path:
    """``.factory/<klass>/<name>``, a link to ``target``."""
    link = root / ".factory" / klass / name
    link.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(target, link)
    return link


def _refused(result, victim: Path) -> None:
    assert result["ok"] is False and result["code"] == "not_deletable", result
    assert victim.read_text(encoding="utf-8") == TEXT, "the file outside the project was touched"


@pytest.mark.parametrize("klass", ["research", "deferred"])
def test_a_relative_path_through_a_directory_link_is_refused(tmp_path, monkeypatch, klass):
    """The process stands in the project, the session's ordinary stance."""
    root = project(tmp_path)
    victim = _outside(tmp_path)
    _linked(root, klass, "sub", victim.parent / "deep")
    monkeypatch.chdir(root)
    result = registers.retire(root, f".factory/{klass}/sub/../{VICTIM}", config=_config(root))
    _refused(result, victim)


@pytest.mark.parametrize("spelling", ["sub/../", "sub/./../", "sub/..//", "hop/../", "rel/../"])
def test_an_absolute_path_through_a_directory_link_is_refused(tmp_path, spelling):
    """An absolute path, from anywhere: a link, a link to a link (``hop``)
    and a relative link (``rel``)."""
    root = project(tmp_path)
    victim = _outside(tmp_path)
    sub = _linked(root, "research", "sub", victim.parent / "deep")
    _linked(root, "research", "hop", sub)
    _linked(
        root,
        "research",
        "rel",
        os.path.relpath(victim.parent / "deep", root / ".factory" / "research"),
    )
    path = f"{root}/.factory/research/{spelling}{VICTIM}"
    result = registers.retire(root, path, config=_config(root))
    _refused(result, victim)


def test_two_levels_deep_through_the_link_is_refused(tmp_path):
    """Two ``..`` after the link, the spelling staying inside the class: the
    physical form is two levels above the link's target, outside."""
    root = project(tmp_path)
    deep2 = Path(tmp_path) / "outdir" / "deep" / "deep2"
    deep2.mkdir(parents=True, exist_ok=True)
    victim = Path(tmp_path) / "outdir" / "second-victim.md"
    victim.write_text(TEXT, encoding="utf-8")
    _linked(root, "research", "sub", deep2.parent)
    result = registers.retire(
        root, f"{root}/.factory/research/sub/deep2/../../{victim.name}", config=_config(root)
    )
    _refused(result, victim)


def test_the_command_refuses_it(tmp_path):
    """``vsdd retire <path>`` through the dispatcher, with the refusal's own
    words in the error (fix-retire-physical-C1-1 (d))."""
    root = project(tmp_path)
    victim = _outside(tmp_path)
    _linked(root, "research", "sub", victim.parent / "deep")
    code, payload, err = vsdd(root, "retire", f"{root}/.factory/research/sub/../{VICTIM}")
    assert code != 0 and payload.get("ok") is False, (code, payload, err)
    assert "resolves through a link to" in str(payload.get("error", "")), payload
    assert victim.read_text(encoding="utf-8") == TEXT


#: The three layouts of fix-retire-physical-C1-1 (1), each a directory link
#: that carries a ``..`` into another class: the file stands where the
#: ``..`` lands, one level short of the link's own target.
CROSS_CLASS = {
    "spec": (
        ".factory/specs/product/2026-11-30-prd-x.md",
        ".factory/research/to-spec",
        ".factory/specs/product/d",
    ),
    "inputs": (
        ".factory/research/inputs/2026-11-30-x.txt",
        ".factory/research/to-inputs",
        ".factory/research/inputs/feed",
    ),
    "deferred": (
        ".factory/research/2026-11-30-r.md",
        ".factory/deferred/to-research",
        ".factory/research/d",
    ),
}


@pytest.mark.parametrize("layout", sorted(CROSS_CLASS))
def test_a_link_into_another_class_is_refused(tmp_path, layout):
    """A directory link that carries a ``..`` into another class -- a spec
    file, a research-inputs file, a research report through the deferred
    class -- is refused by the function and by ``vsdd retire``, and the file
    stands byte for byte (fix-retire-physical-C1-1)."""
    target_s, link_s, link_target_s = CROSS_CLASS[layout]
    root = project(tmp_path)
    target = root / target_s
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"the {layout} file\n", encoding="utf-8")
    (root / link_target_s).mkdir(parents=True, exist_ok=True)
    (root / link_s).parent.mkdir(parents=True, exist_ok=True)
    os.symlink(root / link_target_s, root / link_s)
    typed = f"{root}/{link_s}/../{target.name}"
    bytes_before = target.read_bytes()

    result = registers.retire(root, typed, config=_config(root))
    assert result["ok"] is False and result["code"] == "not_deletable", result
    assert target.read_bytes() == bytes_before, "the file of another class was touched"

    code, payload, err = vsdd(root, "retire", typed)
    assert (
        code != 0 and payload.get("ok") is False and payload.get("code") == "not_deletable"
    ), (code, payload, err)
    assert target.read_bytes() == bytes_before, "the file of another class was touched"


def test_the_leaf_swapped_under_the_realpath_leaves_the_other_report(tmp_path, monkeypatch):
    """The leaf a link to another report of the class when the physical form
    is taken, a regular file by the leaf check -- the writer's swap made
    inside a wrapped ``os.path.lexists``: the unlink lands on the file the
    path names, and the link's former target stands
    (fix-retire-physical-C1-2)."""
    root = project(tmp_path)
    research = root / ".factory" / "research"
    research.mkdir(parents=True, exist_ok=True)
    other = research / "2026-11-30-other.md"
    named = research / "2026-11-30-named.md"
    other.write_text("other\n", encoding="utf-8")
    os.symlink(other, named)
    real_lexists = os.path.lexists

    def swapping_lexists(target):
        answer = real_lexists(target)
        if str(target).endswith(named.name) and os.path.islink(target):
            os.remove(target)
            named.write_text("swapped in the race\n", encoding="utf-8")
        return answer

    monkeypatch.setattr(os.path, "lexists", swapping_lexists)
    result = registers.retire(root, named, config=_config(root))
    assert result["ok"] is True, result
    assert not named.exists(), "the file the path names was not the one unlinked"
    assert other.read_text(encoding="utf-8") == "other\n", "the link's former target was unlinked"


def test_a_leaf_swapped_after_the_leaf_check_is_not_a_file(tmp_path, monkeypatch):
    """The leaf replaced by a link to a same-named twin outside the project
    after ``_deletable_leaf`` answers: the walk reads the leaf through the
    last handle, sees the link and answers ``not_a_file`` before anything is
    unlinked (fix-retire-physical-C1-1)."""
    root = project(tmp_path)
    twin_out = Path(tmp_path) / "outdir"
    twin_out.mkdir()
    twin = twin_out / "2026-11-30-twin.md"
    twin.write_text("twin\n", encoding="utf-8")
    report = root / ".factory" / "research" / "2026-11-30-report.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("inside\n", encoding="utf-8")
    real_leaf_check = registers._deletable_leaf

    def swapped_leaf(literal):
        answer = real_leaf_check(literal)
        if answer and not os.path.islink(literal):
            os.remove(literal)
            os.symlink(twin, literal)
        return answer

    monkeypatch.setattr(registers, "_deletable_leaf", swapped_leaf)
    result = registers.retire(root, report, config=_config(root))
    assert result["ok"] is False and result["code"] == "not_a_file", result
    assert os.path.islink(report), "the link standing in the leaf's place is gone"
    assert twin.read_text(encoding="utf-8") == "twin\n", "the twin outside the project was touched"


def test_a_component_gone_before_the_walk_is_not_found(tmp_path, monkeypatch):
    """The leaf's directory renamed away after ``_deletable_leaf`` answers:
    the walk of handles reaches a missing component, answers ``not_found``
    and the moved report stands (fix-retire-physical-C1-1)."""
    root = project(tmp_path)
    research = root / ".factory" / "research"
    report = research / "2026-11-30-report.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("inside\n", encoding="utf-8")
    real_leaf_check = registers._deletable_leaf

    def gone_component(literal):
        answer = real_leaf_check(literal)
        if answer:
            os.rename(research, research.with_name("research-moved"))
        return answer

    monkeypatch.setattr(registers, "_deletable_leaf", gone_component)
    result = registers.retire(root, report, config=_config(root))
    assert result["ok"] is False and result["code"] == "not_found", result
    moved = research.with_name("research-moved") / report.name
    assert moved.read_text(encoding="utf-8") == "inside\n", "the report was not left standing"


def test_the_containment_stands_on_the_shipped_globs(tmp_path):
    """The prefixes the containment stands for are the rows ``deferred``,
    ``research`` and ``research-inputs`` of the shipped ``classes.toml``,
    matched with the tool's one glob semantics: the globs hold the probes
    the containment admits, the inputs row holds the probe the research
    containment denies, and a path outside the three rows matches nothing
    and is admitted by neither (fix-retire-physical-C1-3)."""
    from vsdd.globs import glob_regex
    from vsdd.policy import load

    classes = load("classes")
    deferred_sample = ".factory/deferred/2026-11-30-d.md"
    research_sample = ".factory/research/2026-11-30-r.md"
    inputs_sample = ".factory/research/inputs/2026-11-30-i.txt"
    stranger = ".factory/other/2026-11-30-x.md"
    assert any(glob_regex(g).fullmatch(deferred_sample) for g in classes["deferred"]["globs"])
    assert any(glob_regex(g).fullmatch(research_sample) for g in classes["research"]["globs"])
    assert any(
        glob_regex(g).fullmatch(inputs_sample) for g in classes["research-inputs"]["globs"]
    )
    for name in ("deferred", "research", "research-inputs"):
        assert not any(glob_regex(g).fullmatch(stranger) for g in classes[name]["globs"]), name

    (tmp_path / ".factory" / "deferred").mkdir(parents=True)
    inputs = tmp_path / ".factory" / "research" / "inputs"
    inputs.mkdir(parents=True)
    (tmp_path / ".factory" / "other").mkdir(parents=True)
    deferred_probe = tmp_path / ".factory" / "deferred" / "2026-11-30-d.md"
    deferred_probe.write_text("d\n", encoding="utf-8")
    research_probe = tmp_path / ".factory" / "research" / "2026-11-30-r.md"
    research_probe.write_text("r\n", encoding="utf-8")
    inputs_probe = inputs / "2026-11-30-i.txt"
    inputs_probe.write_text("i\n", encoding="utf-8")
    stranger_probe = tmp_path / ".factory" / "other" / "2026-11-30-x.md"
    stranger_probe.write_text("x\n", encoding="utf-8")

    assert registers._class_contains(tmp_path, research_probe, "research")
    assert not registers._class_contains(tmp_path, inputs_probe, "research")
    assert registers._class_contains(tmp_path, deferred_probe, "deferred")
    assert not registers._class_contains(tmp_path, stranger_probe, "research")
    assert not registers._class_contains(tmp_path, stranger_probe, "deferred")


def test_a_case_variant_of_the_class_directory_still_retires(tmp_path):
    """Where the disk folds case, the class directory typed with another
    case is judged research by ``classes_of`` (which respells every form on
    disk) and stands in the class by identity, so the report retires
    (fix-retire-physical-C1-3). Skipped where nothing folds, as
    tests/hooks/test_classes.py does."""
    from vsdd.hooks import paths as hook_paths

    root = project(tmp_path)
    if not hook_paths._folds(root):
        pytest.skip("this filesystem does not fold case")
    report = root / ".factory" / "research" / "2026-11-30-c.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("content\n", encoding="utf-8")
    result = registers.retire(
        root, root / ".factory" / "Research" / report.name, config=_config(root)
    )
    assert result["ok"] and result["class"] == "research", result
    assert not report.exists()


def test_the_page_carries_the_refusal_words():
    """commands/retire.md says what the code answers for a path that leaves
    its class by a link, read through the design resolver, never by path
    arithmetic (ORCH-251; fix-retire-physical-C1-4)."""
    from tests.design import design_path

    page = " ".join(design_path("commands/retire.md").read_text(encoding="utf-8").split())
    assert "resolves through a link to" in page
    assert "not the <class> file it was judged as" in page
    assert "directory handles that follow no link" in page


def test_a_report_inside_the_class_still_retires(tmp_path):
    """The control: a plain report, and a report reached through a directory
    link that stays inside the class, are retired as before."""
    root = project(tmp_path)
    config = _config(root)
    plain = root / ".factory" / "research" / "2026-11-01-plain.md"
    plain.parent.mkdir(parents=True, exist_ok=True)
    plain.write_text("content\n", encoding="utf-8")
    inner = root / ".factory" / "research" / "inner" / "2026-11-02-inner.md"
    inner.parent.mkdir(parents=True, exist_ok=True)
    inner.write_text("content\n", encoding="utf-8")
    _linked(root, "research", "to-inner", root / ".factory" / "research" / "inner")
    for path in (plain, root / ".factory" / "research" / "to-inner" / inner.name):
        result = registers.retire(root, path, config=config)
        assert result["ok"] and result["class"] == "research", result
    assert not plain.exists() and not inner.exists()


def test_the_root_spelled_through_a_link_still_retires(tmp_path):
    """The project root itself spelled through a link: the file is judged and
    unlinked on its resolved place inside the project."""
    root = project(tmp_path)
    alias = Path(tmp_path) / "alias"
    os.symlink(root, alias)
    report = root / ".factory" / "research" / "2026-11-03-report.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("content\n", encoding="utf-8")
    result = registers.retire(root, alias / ".factory" / "research" / report.name, config=_config(root))
    assert result["ok"] and result["class"] == "research", result
    assert not report.exists()


def test_a_directory_swapped_for_a_link_after_the_judgement_is_refused(tmp_path):
    """The swap inside a wrapped ``classes_of``: the directory the judgement
    named stands replaced by a link when the unlink is reached -- the answer
    is refused and neither file is touched through the link."""
    root = project(tmp_path)
    out = Path(tmp_path) / "outdir"
    out.mkdir()
    victim = out / VICTIM
    victim.write_text(TEXT, encoding="utf-8")
    inner = root / ".factory" / "research" / "inner"
    inner.mkdir(parents=True)
    report = inner / "2026-11-30-inner-report.md"
    report.write_text("inside\n", encoding="utf-8")
    real_classes_of = registers.classes_of

    def swapping(path, project_, where=None, plugin_root=""):
        answer = real_classes_of(path, project_, where=where, plugin_root=plugin_root)
        os.rename(inner, inner.with_name("inner-moved"))  # the directory becomes a link
        os.symlink(out, inner)
        return answer

    registers.classes_of = swapping
    try:
        result = registers.retire(
            root, inner / "2026-11-30-inner-report.md", config=_config(root)
        )
    finally:
        registers.classes_of = real_classes_of
    assert result["ok"] is False and result["code"] == "not_deletable", result
    assert victim.read_text(encoding="utf-8") == TEXT, "the file outside the project was deleted"
    moved = inner.with_name("inner-moved") / "2026-11-30-inner-report.md"
    assert moved.read_text(encoding="utf-8") == "inside\n", "the report was taken through the link"


def test_a_swap_at_the_last_reading_leaves_the_outside_file(tmp_path, monkeypatch):
    """The swap at the last reading before the unlink: the deletion lands on
    the file that was judged, through the directory handle, and never
    through a link that took its name meanwhile."""
    root = project(tmp_path)
    out = Path(tmp_path) / "outdir"
    out.mkdir()
    victim = out / VICTIM
    victim.write_text(TEXT, encoding="utf-8")
    twin = out / "2026-11-30-inner-report.md"
    twin.write_text("twin\n", encoding="utf-8")
    inner = root / ".factory" / "research" / "inner"
    inner.mkdir(parents=True)
    report = inner / "2026-11-30-inner-report.md"
    report.write_text("inside\n", encoding="utf-8")
    fired = []
    real_unlink = os.unlink

    def swapping_unlink(target, *args, **kwargs):
        if not fired and str(target).endswith(report.name):
            fired.append(True)
            os.rename(inner, inner.with_name("inner-moved"))
            os.symlink(out, inner)
        return real_unlink(target, *args, **kwargs)

    monkeypatch.setattr(os, "unlink", swapping_unlink)
    result = registers.retire(root, inner / report.name, config=_config(root))
    assert result["ok"] is True, result
    assert victim.read_text(encoding="utf-8") == TEXT, "the deletion rode the link outside"
    assert twin.read_text(encoding="utf-8") == "twin\n", "the twin outside the project was deleted"
    moved = inner.with_name("inner-moved") / report.name
    assert not moved.exists(), "the judged file was not the one unlinked"


def test_a_swap_before_the_walk_refuses_and_the_twin_stands(tmp_path, monkeypatch):
    """A link standing where the judged chain holds a directory by the time
    the walk of handles reaches it: the walk follows no link, the answer is
    refused and the twin of the report outside the project stands."""
    root = project(tmp_path)
    out = Path(tmp_path) / "outdir"
    out.mkdir()
    victim = out / VICTIM
    victim.write_text(TEXT, encoding="utf-8")
    twin = out / "2026-11-30-inner-report.md"
    twin.write_text("twin\n", encoding="utf-8")
    inner = root / ".factory" / "research" / "inner"
    inner.mkdir(parents=True)
    report = inner / "2026-11-30-inner-report.md"
    report.write_text("inside\n", encoding="utf-8")
    original_lexists = os.path.lexists

    def swapping_lexists(target):
        if str(target).endswith(report.name):
            os.rename(inner, inner.with_name("inner-moved"))
            os.symlink(out, inner)
        return original_lexists(target)

    monkeypatch.setattr(os.path, "lexists", swapping_lexists)
    result = registers.retire(root, inner / report.name, config=_config(root))
    assert result["ok"] is False and result["code"] == "not_deletable", result
    assert victim.read_text(encoding="utf-8") == TEXT, "the file outside the project was touched"
    assert twin.read_text(encoding="utf-8") == "twin\n", "the twin outside the project was deleted"
    moved = inner.with_name("inner-moved") / report.name
    assert moved.read_text(encoding="utf-8") == "inside\n", "the report was taken through the link"


def test_the_checkpoint_refuses_it_and_the_close_stands(tmp_path, monkeypatch):
    """The real checkpoint, typed with ``-C`` from another directory, on a
    done retro record that names the path relatively; the link is committed
    in the state tree (the flush stops an uncommitted one)."""
    from tests.unit.test_fix_release_seam_checkpoint_retire import (
        CYCLE,
        _checkpoint_elsewhere,
        _published,
        _retro_record,
        _survey,
    )
    from vsdd.state.cycles import closure_read, cycle_read

    root = _published(tmp_path)
    code, data, err = _survey(root)
    assert code == 0, err
    run_id = data["run_id"]
    victim = _outside(tmp_path)
    _linked(root, "research", "sub", victim.parent / "deep")
    state = root / ".factory"
    subprocess.run(["git", "-C", str(state), "add", "research/sub"], check=True, capture_output=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(state),
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "-m",
            "a directory link",
        ],
        check=True,
        capture_output=True,
    )
    _retro_record(root, run_id, [f".factory/research/sub/../{VICTIM}"])

    elsewhere = tmp_path / "away"
    elsewhere.mkdir(parents=True, exist_ok=True)
    code, data, err = _checkpoint_elsewhere(root, run_id, elsewhere, monkeypatch)
    assert victim.read_text(encoding="utf-8") == TEXT, (data, err)
    assert data["status"] == "done", data
    assert "could not be retired" in str(data.get("error", "")), data
    assert "resolves through a link to" in str(data.get("error", "")), data
    assert (cycle_read(root, CYCLE) or {}).get("closed"), data
    assert (closure_read(root, CYCLE, "release", "") or {}).get("state") == "closed"


def test_the_writers_refuse_a_class_directory_linked_out(tmp_path):
    """The write path judged in both forms (ruling 8's measurement, tied):
    ``.factory/deferred`` itself a link to a directory outside the project --
    ``defer add`` answers ``not_owned`` and writes nothing outside."""
    root = project(tmp_path)
    landing = Path(tmp_path) / "landing"
    landing.mkdir()
    os.makedirs(root / ".factory", exist_ok=True)
    os.symlink(landing, root / ".factory" / "deferred")
    result = registers.defer_add(root, title="A linked deferred register", config=_config(root))
    assert result["ok"] is False and result["code"] == "not_owned", result
    assert not any(landing.iterdir()), "the write rode the link outside the project"
