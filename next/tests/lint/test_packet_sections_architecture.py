"""The architect's sentence on what a toolchain file may hold is generated
from the loader's keys (ORCH-199): the method, the task and the template
cannot drift from ``vsdd.config``."""

from __future__ import annotations

import re
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
METHOD = PLUGIN / "methods" / "architecture.md"
TASK = PLUGIN / "workflows" / "ingest.js"
TEMPLATE = PLUGIN / "templates" / "toolchain.toml"

_TASK_SENTENCE = (
    "The toolchain file holds [commands] with the loader's keys, [paths] "
    "with the loader's classes as lists, and [flags], the flag settings and "
    "the proposal the apply leaves to the flags' own application, and "
    "nothing else; after an ingest it always carries [flags] with "
    "detected = true or detected = false, from the per-module analyses "
    "(with detected = true, enabled beside it), and the spec gate's "
    "F-CHOICE refuses an ingested project without it; methods/"
    "architecture.md names them, and the apply refuses another key whole."
)


def _keys(section: str) -> list[str]:
    from vsdd.config import SPECS

    return list(SPECS[section])


def test_the_architecture_method_names_the_loaders_keys():
    """The method's sentence enumerates the loader's keys, as the loader
    has them today — a key added to the loader is named in the method."""
    text = METHOD.read_text(encoding="utf-8")
    commands = re.search(r"loader's keys \(([^();]+);", text)
    paths = re.search(r"loader's classes \(([^()]+)\) as lists", text)
    assert commands, "the method's toolchain sentence is gone"
    assert paths, "the method's toolchain sentence is gone"
    assert commands.group(1).split(", ") == _keys("commands")
    assert paths.group(1).split(", ") == _keys("paths")


def test_the_ingest_task_carries_the_generated_sentence():
    """The ingest architecture task tells the architect what the file may
    hold, in the sentence the lint holds against the method's."""
    assert _TASK_SENTENCE in TASK.read_text(encoding="utf-8")


def test_the_template_names_the_loaders_keys():
    """The skeleton names every key of both tables, the loader's own."""
    text = TEMPLATE.read_text(encoding="utf-8")
    for key in _keys("commands") + _keys("paths"):
        assert re.search(rf"^# {re.escape(key)}$", text, re.M), key


def test_the_method_names_flags_and_the_check_admits_them():
    """ORCH-369: the method's toolchain item names the ``[flags]`` table and
    the after-ingest duty, and the apply's own check admits the table — the
    words and the check cannot part again."""
    text = METHOD.read_text(encoding="utf-8")
    item = text.split("\n6. `toolchain.toml`", 1)[1].split("\n7.", 1)[0]
    assert "[flags]" in item, item
    assert "after an ingest" in item, item
    assert "detected = true` or `detected = false" in item, item
    from vsdd.state.toolchain import file_refusal

    assert file_refusal(
        '[commands]\ntest = "p"\ntest_report = "junit:j.xml"\n'
        "[flags]\ndetected = false\n"
    ) == ""
    assert file_refusal(
        '[commands]\ntest = "p"\ntest_report = "junit:j.xml"\n'
        "[flags]\ndetected = true\nenabled = false\n"
    ) == ""


def test_the_template_carries_the_flags_line():
    """ORCH-369: the skeleton carries the [flags] line with the after-ingest
    duty, in the words the method's item spells."""
    text = TEMPLATE.read_text(encoding="utf-8")
    assert re.search(r"^# \[flags\] — the flag settings", text, re.M), text
    assert "after an ingest" in text, text


def test_the_template_holds_the_catalogues_cap():
    """ORCH-485: the skeleton says what it says in at most 40 lines — the
    catalogue's rule for a kind's skeleton
    (catalogue.skeleton_problems), so this unit's lint sees the file the
    way that test does."""
    lines = TEMPLATE.read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 40, len(lines)
