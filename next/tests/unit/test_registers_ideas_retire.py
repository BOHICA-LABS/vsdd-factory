"""The ``retire`` tests: one deletion command, judged by its classes and by
the second checker (plan 7, tests ``r``)."""

from __future__ import annotations

import fcntl
import os
from pathlib import Path

from vsdd.state import registers

from .test_registers_ideas_support import held_flush_lock, launch, project, vsdd


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _put(root: Path, rel: str, text: str = "content\n") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _link(root: Path, rel: str, target: Path) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(target, path)
    return path


def _second_checker(root: Path, path: Path) -> bool:
    """The second checker of section 5.4 (1): the given leaf is a regular
    file and no link, and the resolved path lies under
    ``.factory/deferred/`` or under ``.factory/research/`` but not its
    ``inputs/``."""
    if os.path.islink(path) or not path.is_file():
        return False
    resolved = Path(os.path.realpath(path))
    try:
        rel = resolved.relative_to(root).as_posix()
    except ValueError:
        return False
    return rel.startswith(".factory/deferred/") or (
        rel.startswith(".factory/research/")
        and not rel.startswith(".factory/research/inputs/")
    )


def test_class_examples(tmp_path):
    """Deleted: the deferred entries and a report. Refused, nothing changed:
    everything else (r::class_examples)."""
    root = project(tmp_path)
    config = _config(root)
    a = _put(root, ".factory/deferred/a.md")
    sub = _put(root, ".factory/deferred/sub/b.md")
    spaced = _put(root, ".factory/deferred/a b é [ab]*.md")
    report = _put(root, ".factory/research/2026-11-01-café.md")

    for path, klass in (
        (a, "deferred"),
        (sub, "deferred"),
        (spaced, "deferred"),
        (report, "research"),
    ):
        result = registers.retire(root, path, config=config)
        assert result["ok"] and result["code"] == "", result
        assert result["class"] == klass
        assert not path.exists()

    inputs = _put(root, ".factory/research/inputs/jira/x.txt")
    idea = _put(root, ".factory/ideas/ID-001.md", "---\nid: \"ID-001\"\ntitle: \"An idea\"\nstatus: \"proposed\"\nscore: \"1.00\"\ndecided: 2026-11-26\n---\n")
    contract = _put(root, ".factory/specs/product/contracts/7.02/BC-7.02.001.md")
    product = _put(root, "src/m.py")
    outside = _put(tmp_path, "elsewhere.md")
    _put(root, ".factory/specs/product/prd.md")
    spec_link = _link(root, ".factory/deferred/to-spec.md", root / ".factory/specs/product/prd.md")
    linked_dir_target = _put(tmp_path, "linked-target/note.md").parent
    _link(root, ".factory/deferred/dir-link", linked_dir_target)
    under_link = root / ".factory/deferred/dir-link/note.md"  # exists through the link

    for path in (
        inputs,
        idea,
        contract,
        root / ".factory/factory.toml",
        product,
        outside,
        spec_link,
        under_link,
        root / ".factory/deferred",
        root / ".factory/deferred/ghost.md",
    ):
        result = registers.retire(root, path, config=config)
        assert not result["ok"] and result["code"], f"{path} was deleted"
    assert inputs.exists() and idea.exists() and contract.exists()
    assert product.exists() and outside.exists() and spec_link.exists()
    assert under_link.exists()


def test_differential(tmp_path):
    """400 seeded paths: ``retire`` and the second checker agree
    (r::differential)."""
    import random

    root = project(tmp_path)
    config = _config(root)
    _put(root, ".factory/deferred/live.md")
    _put(root, ".factory/research/report.md")
    _put(root, ".factory/specs/product/prd.md")
    external = _put(tmp_path, "external.bin")

    rng = random.Random(7)
    tokens = ["a", "b é", "x-y", "2026-11-01", "deep", "n.txt", "note.md"]
    areas = [
        ".factory/deferred/",
        ".factory/research/",
        ".factory/research/inputs/feed/",
        ".factory/ideas/",
        ".factory/specs/product/",
        "src/",
        ".factory/local/",
    ]

    def seeded_path(index: int) -> Path:
        area = areas[rng.randrange(len(areas))]
        name = "-".join(rng.sample(tokens, 3)) + f"-{index}"
        return root / area / name

    expectations = []
    for index in range(400):
        kind = index % 5
        path = seeded_path(index)
        if kind == 0:
            _put(root, path.relative_to(root).as_posix())
        elif kind == 3:
            path = root / f".factory/deferred/link-{index}.md"
            os.symlink(external if index % 2 else root / ".factory/research/report.md", path)
        elif kind == 4:
            pass  # a path that never comes to exist
        expectations.append(path)
    # A few special shapes the seeds do not spell.
    expectations.append(root / ".factory/deferred/link-onto-live.md")
    os.symlink(root / ".factory/deferred/live.md", root / ".factory/deferred/link-onto-live.md")
    expectations.append(root / ".factory")
    expectations.append(root / ".factory/deferred")
    expectations.append(root / ".factory/deferred/live.md")

    disagreements = []
    deleted = 0
    for path in expectations:
        expected = _second_checker(root, path)
        result = registers.retire(root, path, config=config)
        observed = result["code"] == ""
        if expected != observed:
            disagreements.append((path, expected, result["code"], result["error"]))
        if observed:
            deleted += 1
    assert not disagreements, disagreements[:5]
    assert deleted >= 20


def test_linked_root(tmp_path):
    """A project reached through a symlinked spelling of its root: the add
    hint aside, ``vsdd -C <link> retire .factory/deferred/a.md`` deletes,
    because ``classes_of`` answers the class over both forms and the leaf
    proof needs no root-relative comparison (r::linked_root)."""
    root = project(tmp_path)
    target = _put(root, ".factory/deferred/a.md")
    link = tmp_path / "linked"
    link.symlink_to(root)

    code, payload, err = launch(link, "retire", ".factory/deferred/a.md")
    assert code == 0 and payload["ok"], (payload, err)
    assert payload["class"] == "deferred"
    assert not target.exists()


def test_class_proof(tmp_path, monkeypatch):
    """``classes_of`` answering a second class for a regular file: refused
    ``not_deletable`` with the file kept, so judging by the first class alone
    fails this (r::class_proof)."""
    root = project(tmp_path)
    target = _put(root, ".factory/deferred/regular.md")

    def second_class(path, project, where=None, plugin_root=""):
        return ("deferred", "spec-product")

    monkeypatch.setattr(registers, "classes_of", second_class)
    result = registers.retire(root, target, config=_config(root))
    assert result["code"] == "not_deletable" and not result["ok"]
    assert "spec-product" in result["error"]
    assert target.exists()


def test_reads_under_lock(tmp_path, monkeypatch):
    """The read and the decision run under ``flush.lock`` with the unlink;
    the probe is held from a wrapped ``classes_of`` (r::reads_under_lock)."""
    root = project(tmp_path)
    _put(root, ".factory/deferred/under-lock.md")
    observations = []
    real_classes = registers.classes_of

    def probing(path, project, where=None, plugin_root=""):
        lock_file = root / ".factory/local/flush.lock"
        fd = os.open(lock_file, os.O_RDWR | os.O_CREAT)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            observations.append(False)
            fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            observations.append(True)
        finally:
            os.close(fd)
        return real_classes(path, project, where=where, plugin_root=plugin_root)

    monkeypatch.setattr(registers, "classes_of", probing)
    result = registers.retire(root, root / ".factory/deferred/under-lock.md", config=_config(root))
    assert result["ok"] and result["class"] == "deferred"
    assert observations == [True]


def test_paths(tmp_path):
    """3.3 on every path: keys, types; the busy remedy; the exits
    (r::paths)."""
    root = project(tmp_path)
    config = _config(root)
    target = _put(root, ".factory/deferred/gone.md")

    result = registers.retire(root, target, config=config)
    assert set(result) == {"ok", "code", "path", "class", "error"}
    assert result["ok"] and result["code"] == "" and result["error"] == ""
    assert result["class"] == "deferred" and not target.exists()

    research = _put(root, ".factory/research/2026-11-01-café.md")
    result = registers.retire(root, research, config=config)
    assert result["class"] == "research"

    _put(root, ".factory/specs/product/prd.md")
    contract = _put(root, ".factory/specs/product/contracts/7.02/BC-7.02.001.md")
    result = registers.retire(root, contract, config=config)
    assert result["code"] == "not_deletable" and contract.exists()
    assert "deletes only in deferred and research" in result["error"]

    ghost = root / ".factory/deferred/ghost.md"
    result = registers.retire(root, ghost, config=config)
    assert result["code"] == "not_found"

    live = _put(root, ".factory/deferred/live.md")
    _link(root, ".factory/deferred/link.md", live)
    result = registers.retire(root, root / ".factory/deferred/link.md", config=config)
    assert result["code"] == "not_a_file" and live.exists()

    with held_flush_lock(root):
        busy = registers.retire(root, _put(root, ".factory/deferred/busy.md"), config=config, wait=0.2)
        assert busy["code"] == "busy" and not busy["ok"]
    remedy = registers.retire(root, root / ".factory/deferred/busy.md", config=config)
    assert remedy["ok"]


def test_exit_codes_through_dispatcher(tmp_path):
    root = project(tmp_path)
    _put(root, ".factory/deferred/doomed.md")
    code, payload, _err = vsdd(root, "retire", ".factory/deferred/doomed.md")
    assert (code, payload["ok"], payload["class"]) == (0, True, "deferred")

    code, payload, _err = vsdd(root, "retire", ".factory/deferred/doomed.md")
    assert (code, payload["code"]) == (1, "not_found")

    code, payload, _err = vsdd(root, "retire", "src/m.py")
    assert (code, payload["code"]) == (1, "not_deletable")

    code, payload, err = vsdd(root, "retire")
    assert code == 2
    assert set(payload) == {"ok", "error"} and payload["ok"] is False

    (root / ".factory/factory.toml").write_text("not [ toml", encoding="utf-8")
    code, payload, err = vsdd(root, "retire", ".factory/deferred/anything.md")
    assert code == 2
    assert set(payload) == {"ok", "error"} and payload["ok"] is False
