"""ORCH-1716, round co-final-product-343-1: where an attempt's platform
folder holds a transcript that cannot be read, a subagents folder that
cannot be listed, or a linked subagents or workflows folder, the probe read
nothing there and the judges passed a run that holds a refusal.

The four worlds of the report of co-final-product-306, played through both
judges. Measured on the base 8955f93cb (2026-12-08) before the cure, word
for word -- the reference (the same world without the fault) and the base:

- ref `refused`: ``prompts_wave`` not ok, "1 prompt(s) above the ceiling of
  0 given (the aim is 0); by class: a read program 1";
- ref `ghost`: ``prompts_wave`` not ok, "not measurable: agent a-ghost
  holds no transcript";
- base refused7 with the transcript of mode 000: ok, "0 prompts in the
  wave session";
- base refused7 with the subagents folder of mode 000: ok, "0 prompts in
  the wave session";
- base refused7 with the subagents folder a link: ok, "0 prompts in the
  wave session";
- base ghost7 with the workflows folder a link: ok, "0 prompts in the
  wave session";
- the brownfield judge on its own world with the same faults laid in an
  attempt's platform folder: ok, "the record is a brownfield run's", for
  every one of the four.

After the cure the two unreadable worlds answer ``the run's attempts do
not read`` by the judges' one guard (called, never changed) and the two
linked worlds answer as the reference does: the view enters a linked
folder as the copy's ``shutil.copytree(..., dirs_exist_ok=True)`` does.

Nothing here starts a session: the worlds are the landed builders', played
in the process. A fault of mode 000 is laid on a folder the test made
itself, under the test's own temporary directory, and is undone before the
test ends.

The second pass (co-final-product-343-2, finding C1-1) adds the
confirmation's three link plays and, with the two plays above, the rule
that every link play's view equals the copy's own listing: red on the
first pass's mark, whose one ``seen`` shared over the whole walk and over
every top folder let a link to a sibling -- or into another top folder --
steal a folder's own place, where the copy writes the files at both
paths."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from tests.e2e.proofs import brown_checks as BC
from tests.e2e.proofs import green_checks as GC
from tests.unit import test_proof_brown_checks as PB
from tests.unit import test_proof_green_checks as PG

#: The rows of the green report the four worlds are read from.
PROMPTS_WAVE = "prompts_wave"

#: The guard's one sentence over the whole read, on the greenfield judge.
GUARD = "the run's attempts do not read"


def _link_to(link: Path, target: Path) -> None:
    """The folder behind ``link`` moved to ``target``, a folder beside it,
    and a link left in its place."""
    shutil.move(str(link), str(target))
    link.symlink_to(target, target_is_directory=True)


def _green_world(tmp: Path, kind: str) -> tuple[Path, Path]:
    """The landed greenfield world with its fault in attempt 7, and the
    attempt 7 platform folder the injections are laid in."""
    faults = {"refused": {"attempts": [7]}} if kind == "refused" \
        else {"no_transcript": 7}
    run = PG.world(tmp, **faults)
    return run, run / "attempt-7" / "platform"


def _green_tmp(tmp_path: Path, name: str) -> Path:
    tmp = tmp_path / name
    if tmp.exists():  # a world of an earlier attempt of this test
        shutil.rmtree(tmp)
    return tmp


def _inject(platform: Path, fault: str) -> list[tuple[Path, int]]:
    """One fault inside the attempt 7 platform folder; the paths to give
    their mode back before the test ends."""
    if fault == "transcript000":
        path = platform / "subagents" / "agent-a-story.jsonl"
        path.chmod(0o000)
        return [(path, 0o644)]
    if fault == "subagents000":
        path = platform / "subagents"
        path.chmod(0o000)
        return [(path, 0o755)]
    if fault == "subagentslink":
        _link_to(platform / "subagents", platform.parent / "subagents-beside")
        return []
    if fault == "workflowslink":
        _link_to(platform / "workflows", platform.parent / "workflows-beside")
        return []
    raise ValueError(fault)


def _row(report: dict, name: str) -> dict:
    found = [one for one in report["checks"] if one["name"] == name]
    assert found, f"no row {name}: {report['checks']}"
    return found[0]


def _view_equals_the_copy(platform: Path, dst: Path) -> None:
    """The one merged view of ``platform`` holds exactly the file listing
    the copy holds (the confirmer's rule for every link play): the copy's
    ``shutil.copytree(..., dirs_exist_ok=True)`` writes a linked folder's
    files at the link's path AND at their own path."""
    from tests.e2e.probe import _platform_view

    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(platform, dst, dirs_exist_ok=True)
    copy = sorted(one.relative_to(dst).as_posix()
                  for one in dst.rglob("*") if one.is_file())
    assert sorted(_platform_view([platform])) == copy


# -- the two unreadable worlds: the guard answers, red on the base --------


@pytest.mark.parametrize("fault", ["transcript000", "subagents000"])
def test_green_judge_names_a_collection_fault(tmp_path, fault):
    """refused7 with an unreadable transcript or an unlistable subagents
    folder: the one guard answers, never ok."""
    run, platform = _green_world(_green_tmp(tmp_path, "w"), "refused")
    undo = _inject(platform, fault)
    try:
        report = GC.judge(run)
    finally:
        for path, mode in undo:
            path.chmod(mode)
    assert not report["ok"]
    assert report["failed"] == ["record"]
    reason = _row(report, "record")["text"]
    assert reason.startswith(f"{GUARD}: "), reason
    assert "PermissionError" in reason, reason


# -- the two linked worlds: the judge reads through, as the reference -----


def test_green_judge_follows_the_linked_subagents_folder(tmp_path):
    """refused7 with the subagents folder a link to a folder beside it: the
    refusal is read, the answer is the reference's own."""
    run, platform = _green_world(_green_tmp(tmp_path, "w"), "refused")
    _inject(platform, "subagentslink")
    _view_equals_the_copy(platform, tmp_path / "copy")
    report = GC.judge(run)
    assert not report["ok"], report["checks"]
    assert _row(report, PROMPTS_WAVE)["text"] == (
        "1 prompt(s) above the ceiling of 0 given (the aim is 0); "
        "by class: a read program 1")


def test_green_judge_follows_the_linked_workflows_folder(tmp_path):
    """ghost7 with the workflows folder a link: the record is read, the
    answer is the reference's own not-measurable row."""
    run, platform = _green_world(_green_tmp(tmp_path, "w"), "ghost")
    _inject(platform, "workflowslink")
    _view_equals_the_copy(platform, tmp_path / "copy")
    report = GC.judge(run)
    assert not report["ok"], report["checks"]
    assert _row(report, PROMPTS_WAVE)["text"] == (
        "not measurable: agent a-ghost holds no transcript")


# -- the second pass (C1-1): a link to a folder of the same walk does not --
# -- steal that folder's own place -----------------------------------------


def test_green_judge_reads_a_link_and_its_target_both(tmp_path):
    """ghost7 with ``a-link -> workflows``, a sibling sorting behind the
    link: the record stands at the link's path AND at its own path, as the
    copy writes it, and the answer is the reference's own not-measurable
    row. Red on the first pass's mark, whose one ``seen`` over the whole
    walk let the link's walk steal the real folder's place and answered
    ok, "0 prompts in the wave session"."""
    run, platform = _green_world(_green_tmp(tmp_path, "w"), "ghost")
    (platform / "a-link").symlink_to(platform / "workflows",
                                     target_is_directory=True)
    _view_equals_the_copy(platform, tmp_path / "copy")
    report = GC.judge(run)
    assert not report["ok"], report["checks"]
    assert _row(report, PROMPTS_WAVE)["text"] == (
        "not measurable: agent a-ghost holds no transcript")


def test_green_judge_reads_a_nested_link_to_its_aunt(tmp_path):
    """ghost7 with ``subagents/workflows -> <platform>/workflows``: the
    record is read at its own path too, and the answer is the reference's
    own not-measurable row. Red on the first pass's mark, which answered
    ok: the aunt was walked through the link first and then skipped."""
    run, platform = _green_world(_green_tmp(tmp_path, "w"), "ghost")
    (platform / "subagents").mkdir(parents=True, exist_ok=True)
    (platform / "subagents" / "workflows").symlink_to(
        platform / "workflows", target_is_directory=True)
    _view_equals_the_copy(platform, tmp_path / "copy")
    report = GC.judge(run)
    assert not report["ok"], report["checks"]
    assert _row(report, PROMPTS_WAVE)["text"] == (
        "not measurable: agent a-ghost holds no transcript")


def test_green_judge_reads_the_real_folder_behind_a_sibling_link(tmp_path):
    """refused7 with ``a-link -> subagents``, a sibling sorting behind the
    link: the refusal is read from the real folder, at its own path, and
    the answer is the reference's own row. Red on the first pass's mark,
    which answered ok, "0 prompts in the wave session"."""
    run, platform = _green_world(_green_tmp(tmp_path, "w"), "refused")
    (platform / "a-link").symlink_to(platform / "subagents",
                                     target_is_directory=True)
    _view_equals_the_copy(platform, tmp_path / "copy")
    report = GC.judge(run)
    assert not report["ok"], report["checks"]
    assert _row(report, PROMPTS_WAVE)["text"] == (
        "1 prompt(s) above the ceiling of 0 given (the aim is 0); "
        "by class: a read program 1")


# -- the brownfield judge: the same guard over the same collection --------


def _brown_world(tmp: Path) -> tuple[Path, Path]:
    """The landed brownfield world, and attempt 1's platform folder with one
    record of each kind laid in it (the judge's collection reads it
    read-only)."""
    if tmp.exists():
        shutil.rmtree(tmp)
    world, _mark = PB.world1(tmp)
    platform = world.run_dir / "attempt-1" / "platform"
    platform.joinpath("workflows").mkdir(parents=True, exist_ok=True)
    platform.joinpath("subagents").mkdir(parents=True, exist_ok=True)
    transcript = platform / "subagents" / "agent-a-story.jsonl"
    transcript.write_text("{\"type\":\"assistant\"}\n", encoding="utf-8")
    return world.run_dir, platform


def test_brown_judge_names_a_collection_fault(tmp_path):
    """An unreadable record file in an attempt's platform folder: the
    brownfield judge's one guard answers, never ok."""
    run, platform = _brown_world(tmp_path / "b-file")
    (platform / "subagents" / "agent-a-story.jsonl").chmod(0o000)
    try:
        report = BC.judge(run)
    finally:
        (platform / "subagents" / "agent-a-story.jsonl").chmod(0o644)
    assert not report["ok"], report["checks"]
    text = _row(report, "record")["text"]
    assert "cannot be read" in text, text
    assert "[Errno 13] Permission denied" in text, text


def test_brown_judge_names_an_unlistable_folder(tmp_path):
    """An unlistable folder of the platform: the same guard."""
    run, platform = _brown_world(tmp_path / "b-dir")
    (platform / "subagents").chmod(0o000)
    try:
        report = BC.judge(run)
    finally:
        (platform / "subagents").chmod(0o755)
    assert not report["ok"], report["checks"]
    text = _row(report, "record")["text"]
    assert "cannot be read" in text, text
    assert "[Errno 13] Permission denied" in text, text


def test_brown_judge_keeps_its_answer_behind_links(tmp_path):
    """The linked folders are read where they lie: the brownfield judge's
    collection follows them as the copy does and its answer stands."""
    run, platform = _brown_world(tmp_path / "b-links")
    _link_to(platform / "subagents", platform.parent / "subagents-beside")
    _link_to(platform / "workflows", platform.parent / "workflows-beside")
    report = BC.judge(run)
    assert report["ok"], report["checks"]
    assert _row(report, "record")["text"] == "the record is a brownfield run's"
