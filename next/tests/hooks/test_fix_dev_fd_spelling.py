"""A process-relative name is judged by its spelling (finding ORCH-145, the round fix-dev-fd).

``/dev/fd/<n>``, ``/dev/stdin``, ``/dev/stdout``, ``/dev/stderr`` and what they are links to on Linux
(``/proc/self/fd/<n>``, ``/proc/<pid>/fd/<n>``) name a descriptor of the process that opens them. The process
that judges a call is not the process that will run it, so the classifier never resolves such a name: it has
one form, its literal spelling, of region ``outside``, on every platform. These tests hold that on any machine:
``os.path.realpath`` is made to answer as Linux answers for a judging process whose descriptor 1 is a file.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from tests.hooks.test_classes import edit, make_ctx
from tests.hooks.test_walls_read_rule import HOLDOUT_EVALUATOR, fire, make, tool_payload
from vsdd.hooks import paths

NAMES = (
    "/dev/fd/0", "/dev/fd/1", "/dev/fd/2", "/dev/fd/17",
    "/dev/stdin", "/dev/stdout", "/dev/stderr",
    "/proc/self/fd/0", "/proc/self/fd/1", "/proc/self/fd/255",
    "/proc/1/fd/1", "/proc/4242/fd/3",
)

NOT_NAMES = (
    "/dev/null", "/dev/fd", "/dev/fd/", "/dev/fd/x", "/dev/fd/1/x", "/dev/fdx/1", "/dev/stdin2",
    "/proc/self/fd", "/proc/self/fd/x", "/proc/self/maps", "/proc/x/fd/1", "/proc/self/fd/1/x",
    "dev/fd/1", "/tmp/dev/fd/1", "/x/dev/stdout", "",
)


def _linux_realpath(monkeypatch, target):
    """``os.path.realpath`` answers as Linux answers in a process whose descriptors are files: every
    process-relative spelling resolves to ``target``; any other path resolves as it does here."""
    real = os.path.realpath

    def fake(path, *args, **kwargs):
        text = os.path.normpath(os.fspath(path)) if path else ""
        if text.startswith(("/dev/fd/", "/proc/")) or text in ("/dev/stdin", "/dev/stdout", "/dev/stderr"):
            if paths.is_process_device(text):
                return str(target)
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os.path, "realpath", fake)


@pytest.mark.parametrize("name", NAMES)
def test_the_spellings_of_a_process_relative_name(name):
    assert paths.is_process_device(name) is True
    assert paths.is_process_device(Path(name)) is True


@pytest.mark.parametrize("name", NOT_NAMES)
def test_the_spellings_that_are_none(name):
    assert paths.is_process_device(name) is False


@pytest.mark.parametrize("where_it_lands", ["under the temporary directory", "inside the project"])
def test_the_classifier_never_resolves_one(tmp_path, monkeypatch, where_it_lands):
    """The finding's own measurement, on any machine: with descriptor 1 of the judging process a file under
    the temporary directory (pytest's capture), and then a source file inside the project, ``/dev/fd/1`` is of
    the one class ``outside`` and has one form, its literal spelling, of region ``outside``."""
    project = make(tmp_path)
    governing = make_ctx(project, edit(project, "src/lib.rs")).project
    if where_it_lands == "inside the project":
        target = project / "src" / "lib.rs"
    else:
        target = tmp_path / "capture.out"
        target.write_text("held\n", encoding="utf-8")
    _linux_realpath(monkeypatch, target)
    for name in NAMES:
        assert paths.classes_of(name, governing, where=str(project)) == ("outside",), name
        forms = paths.forms_of(name, governing, where=str(project), raw=name)
        assert [(str(form.path), form.classes, form.region) for form in forms] == [
            (name, ("outside",), "outside")
        ], name
    # a path that is no such name is classed as it always was: the stand-in changes nothing for it
    assert "source" in paths.classes_of(project / "src" / "lib.rs", governing, where=str(project))


@pytest.mark.parametrize("where_it_lands", ["under the temporary directory", "inside the project"])
def test_the_verdict_does_not_follow_the_judging_process(tmp_path, monkeypatch, where_it_lands):
    """Through the hook: a word that folds onto ``/dev/fd/1`` beside a typed device name is refused for the
    holdout-evaluator, whose row denies ``outside``, whatever descriptor 1 of the judging process is. Before
    the repair the word took the class of that descriptor's file: ``tmp`` under pytest's capture, which the
    row does not deny, so the call passed while sh would open the regular file planted at <base>/dev/fd/1."""
    project = make(tmp_path)
    base = Path(str(project)).parent
    (project / ".reference").mkdir(exist_ok=True)
    (project / ".reference" / "doc.md").write_text("x\n", encoding="utf-8")
    climbs = len(Path(str(project)).parts) + 1
    holder = base.joinpath(*(["out"] + [f"d{n}" for n in range(1, climbs)]))
    holder.mkdir(parents=True)
    (base / "dev" / "fd").mkdir(parents=True)
    (base / "dev" / "fd" / "1").write_text("held\n", encoding="utf-8")
    (project / "lnk").symlink_to(holder)
    word = "lnk/" + "../" * climbs + "dev/fd/1"
    if where_it_lands == "inside the project":
        target = project / ".reference" / "doc.md"  # a file the evaluator's row allows
    else:
        target = tmp_path / "capture.out"
        target.write_text("held\n", encoding="utf-8")
    _linux_realpath(monkeypatch, target)
    for command in (f"cat /dev/null {word}", f"cat {word} /dev/null", f"sh -c 'cat /dev/null {word}'"):
        code, _out, err = fire(
            project, tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR, cwd=str(project))
        )
        assert code == 10, (command, err)
        assert "rule_error" not in err, (command, err)
    # the exact device name, alone, passes as before: the exemption is the reader's, per word
    code, _out, err = fire(
        project, tool_payload("Bash", {"command": "cat /dev/fd/1"}, agent=HOLDOUT_EVALUATOR, cwd=str(project))
    )
    assert code == 0, err
