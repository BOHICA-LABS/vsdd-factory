"""ORCH-723 part (2) and ORCH-724 part (1), the close-out's last product
pass over two method texts: what an implementer builds beside a stub of
another story, and what the first source file of a scaffold may hold.

Two sentences, one a method, each read by an agent at every step of its
kind:

* ``methods/tdd.md`` step 2: a stub the tests step left for behaviour that
  another story of the plan delivers is not the implementing story's, and
  it is left so, under its marker (ORCH-723: in the real greenfield leg the
  first rule story's implementer built ``median`` and ``spread`` whole out
  of such a stub, and the two function stories were delivered before they
  began; the ruling of co-final-product-175 r2 fixed the sentence's words:
  the implement step stops blocked, kind conflict).
* ``methods/repo-setup.md`` step 2: the first source file holds no
  behaviour (ORCH-724: the scaffold chore wrote a working ``mean`` and a
  public ``total`` that no contract and no interface gives, and ``total``
  stood on main at the leg's end).

The repo-setup sentence carries the shared phrase the fifth round of
fix-story-kind-words landed in ``methods/story.md`` step 1 and
``methods/decompose.md`` step 2 (``no module, function or behaviour that a
contract states``); the tie test reads it out of those lines, never
retyped.

Nothing is read from the product at import (ORCH-69): a module-level
failure is a collection error for the whole session, inside a test it is
one test's red. Both sentences are held by the table of breaks beside this
file, one break a sentence.
"""

from __future__ import annotations

import re
import subprocess
from functools import lru_cache
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"

TDD_MD = METHODS / "tdd.md"
REPO_SETUP_MD = METHODS / "repo-setup.md"
STORY_MD = METHODS / "story.md"
DECOMPOSE_MD = METHODS / "decompose.md"
FAILING_TESTS_MD = METHODS / "failing-tests.md"
UI_IMPLEMENTATION_MD = METHODS / "ui-implementation.md"
DATA_MIGRATION_MD = METHODS / "data-migration.md"
PORT_TRANSLATION_MD = METHODS / "port-translation.md"

#: The lines the two sentences stand on, and the two holder lines of the
#: shared phrase, each named by its step's first words.
TDD_STEP2 = "2. Take one failing test"
REPO_STEP2 = "2. Build it"
STORY_STEP1 = "1. Per story"
DECOMP_STEP2 = "2. An epic a capability"
#: The steps of the three other implement methods that hold the marker
#: sentence (ui-implementation.md step 3, data-migration.md step 4,
#: port-translation.md step 2), each named by its step's first words.
UI_STEP3 = "3. Take one failing test"
DATA_MIGRATION_STEP4 = "4. Take one failing test"
PORT_TRANSLATION_STEP2 = "2. Translate the reference"
#: The Do-not bullet of failing-tests.md that names where the interfaces
#: supplement stands -- the registry's own path from the project directory,
#: read out of that line, never retyped (co-final-product-175-C1-1;
#: ORCH-1151 moved the landed assertion's `under the product directory`
#: form here, the red-asserts bullet beside it staying byte for byte as the
#: rows of lint/fix_method_riders_breaks.json anchor it).
FAILING_TESTS_SUPPLEMENT_BULLET = "- The interfaces supplement stands at"

#: The interfaces supplement's path from the project directory, as the
#: supplements row of the registry gives it (measured on
#: py/vsdd/policy/artifacts.toml on 2026-12-07: the row's glob is
#: `.factory/specs/product/supplements/nfr.md, errors.md, interfaces.md`).
REGISTRY_INTERFACES_PATH = ".factory/specs/product/supplements/interfaces.md"

#: ORCH-723 part (2)'s sentence, byte for byte as tdd.md step 2 carries it
#: in the ruled form (co-final-product-175 r2, ORCH-1149: the stub is not
#: made real and its `VSDD-STUB` marker is not taken out -- a passed green
#: gate never stands for less than it does on the base; the implement step
#: stops blocked, kind conflict).
STUB_SENTENCE = (
    "A stub the tests step left for behaviour that another story of the "
    "plan delivers is not this story's: do not make it real and do not "
    "take out its `VSDD-STUB` marker (the green gate does not pass while "
    "the marker remains); stop: `blocked`, kind `conflict`, naming the "
    "function, its file and the story that delivers it where the story's "
    "own files name one."
)

#: The marker sentence the ruled sentence stands behind, on each of the
#: four implement steps that carry it.
MARKER_SENTENCE = "Drop the `VSDD-STUB` marker as a stub becomes real."

#: ORCH-724 part (1)'s sentence, byte for byte as repo-setup.md step 2
#: carries it (the supplement's path added in the close-out's follow-up
#: round co-final-product-175-2 in failing-tests.md's own form, named from
#: the project directory as the registry's supplements row does since
#: ORCH-1151: `.factory/specs/product/supplements/interfaces.md`).
FIRST_SOURCE_SENTENCE = (
    "The first source file holds no behaviour: the package's own file with "
    "its docstring, or exactly the file the story's criterion names, with "
    "no module, function or behaviour that a contract states and no public "
    "name the interfaces supplement (`.factory/specs/product/supplements/"
    "interfaces.md`) does not give; the first test imports the package "
    "and asserts nothing of its behaviour."
)

#: The shared phrase as the two holder lines carry it -- led in by ``it
#: names``, closed by ``that a contract states`` -- pulled out of the
#: lines, never retyped.
HOLDER_KERNEL = re.compile(r"it names (no module.+?that a contract states)")


def _folded_line(path: Path, marker: str) -> str:
    """The one line of the method file that begins with ``marker``,
    folded: a method's step is one physical line."""
    lines = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith(marker)
    ]
    assert len(lines) == 1, (path.name, marker, len(lines))
    return " ".join(lines[0].split())


@lru_cache(maxsize=1)
def holder_kernel() -> str:
    """The shared phrase read out of the two holder lines the rider names
    (story.md step 1, decompose.md step 2): the same words from both, or
    the tie is broken."""
    kernels = []
    for path, marker in ((STORY_MD, STORY_STEP1), (DECOMPOSE_MD, DECOMP_STEP2)):
        line = _folded_line(path, marker)
        found = HOLDER_KERNEL.search(line)
        assert found, (path.name, marker)
        kernels.append(found.group(1))
    assert kernels[0] == kernels[1], kernels
    return kernels[0]


def test_tdd_says_another_storys_stub_stays_a_stub():
    """tdd.md step 2 holds ORCH-723's sentence whole, exactly once on its
    step's line, exactly once in the file, and directly behind the marker
    sentence, where the ruling placed it: the implementer's bounds where a
    stub of the tests step stands for behaviour another story of the plan
    is to deliver."""
    folded = _folded_line(TDD_MD, TDD_STEP2)
    assert folded.count(STUB_SENTENCE) == 1, folded
    assert folded.count(f"{MARKER_SENTENCE} {STUB_SENTENCE}") == 1, folded
    text = TDD_MD.read_text(encoding="utf-8")
    assert text.count(STUB_SENTENCE) == 1, text.count(STUB_SENTENCE)


def test_repo_setup_bounds_the_first_source_file():
    """repo-setup.md step 2 holds ORCH-724's sentence whole, exactly once
    on its step's line and exactly once in the file: the first source file
    holds no behaviour, and the first test asserts nothing of it."""
    folded = _folded_line(REPO_SETUP_MD, REPO_STEP2)
    assert folded.count(FIRST_SOURCE_SENTENCE) == 1, folded
    text = REPO_SETUP_MD.read_text(encoding="utf-8")
    assert text.count(FIRST_SOURCE_SENTENCE) == 1, text.count(FIRST_SOURCE_SENTENCE)


def test_first_source_sentence_carries_the_holders_phrase():
    """The sentence's shared phrase is the holders' own words: read out of
    story.md step 1 and decompose.md step 2 (never retyped here), the same
    from both, and carried once by repo-setup.md's step-2 line."""
    kernel = holder_kernel()
    folded = _folded_line(REPO_SETUP_MD, REPO_STEP2)
    assert folded.count(kernel) == 1, (kernel, folded)


def test_tdds_stub_sentence_says_the_marker_is_not_taken_out():
    """The ruled stub sentence keeps the tests step's stub whole: the
    implementer does not make it real and does not take out its
    `VSDD-STUB` marker, so a head that holds another story's
    not-implemented body cannot pass the green gate while the marker
    stands (the gate reads the marker alone), and the implement step
    stops `blocked`, kind `conflict` (co-final-product-175 r2,
    ORCH-1149). The second pass's reading -- the marker taken out, the
    body kept, green passed -- is nowhere in the method."""
    folded = _folded_line(TDD_MD, TDD_STEP2)
    assert "do not make it real" in folded, folded
    assert "do not take out" in folded, folded
    assert "(the green gate does not pass while the marker remains)" in folded, folded
    assert "`blocked`, kind `conflict`" in folded, folded
    assert "marker taken out" not in TDD_MD.read_text(encoding="utf-8")


def test_three_other_implement_methods_hold_the_ruled_sentence():
    """The three other implement methods that hold the marker sentence
    hold the ruled stub sentence too, once each, directly behind the
    marker sentence with one blank between them. The three are held to
    the STUB_SENTENCE constant, which test_tdd_says_another_storys_
    stub_stays_a_stub asserts tdd.md's step-2 line carries; tdd.md's own
    line is that test's to hold, not this one's. Each of the three holds
    no `marker taken out` either: the second pass's reading is nowhere in
    any of the four methods (co-final-product-175 r2, ORCH-1149 and its
    check C1-1: the four methods agree on what an implementer does at
    another story's stub)."""
    tdd_folded = _folded_line(TDD_MD, TDD_STEP2)
    assert tdd_folded.count(STUB_SENTENCE) == 1, tdd_folded
    ruled = f"{MARKER_SENTENCE} {STUB_SENTENCE}"
    for path, step_marker in (
        (UI_IMPLEMENTATION_MD, UI_STEP3),
        (DATA_MIGRATION_MD, DATA_MIGRATION_STEP4),
        (PORT_TRANSLATION_MD, PORT_TRANSLATION_STEP2),
    ):
        folded = _folded_line(path, step_marker)
        assert folded.count(ruled) == 1, (path.name, folded)
        text = path.read_text(encoding="utf-8")
        assert text.count(STUB_SENTENCE) == 1, (path.name, text.count(STUB_SENTENCE))
        assert "marker taken out" not in " ".join(text.split()), path.name


def test_repo_setup_names_where_the_interfaces_supplement_stands():
    """The clause that bounds the public names gives the path of the
    interfaces supplement from the project directory, as the registry's
    supplements row does: read out of failing-tests.md's Do-not bullet
    (never retyped here) and carried by repo-setup.md's step-2 line
    (co-final-product-175-C1-1; ORCH-1151 moved the landed assertion's
    former reading -- a pattern ending in 'under the product directory' --
    to this project-directory form, the anchored red-asserts bullet beside
    the new bullet staying byte for byte)."""
    bullet = _folded_line(FAILING_TESTS_MD, FAILING_TESTS_SUPPLEMENT_BULLET)
    found = re.search(r"stands at `([^`]+)`, from the project directory", bullet)
    assert found, bullet
    assert found.group(1) == REGISTRY_INTERFACES_PATH, bullet
    folded = _folded_line(REPO_SETUP_MD, REPO_STEP2)
    assert f"(`{found.group(1)}`)" in folded, folded


#: The Do-not bullet of the four implement methods after ORCH-1248: the
#: base's bullet says its own bound and names the step that holds the ruled
#: sentence (the step's number is the method's own: 2, 3, 4, 2).
STUB_BULLET = (
    "- Leave a `VSDD-STUB` marker behind, but for a stub of another "
    "story's behaviour: step {n} stops there."
)


def test_the_marker_do_not_bullet_names_the_ruled_step():
    """Each implement method's `Do not` bullet on the `VSDD-STUB` marker
    says its own bound: for a stub of another story's behaviour, the step
    that holds the ruled sentence stops there (ORCH-1248), so the bullet no
    longer says both 'do not take out its marker' (the step's ruled
    sentence) and an unbounded 'leave a marker behind'. The number the
    bullet names is the number of the very step line that carries the ruled
    sentence, read from the file, never assumed."""
    for path, step_marker, ruled_step in (
        (TDD_MD, TDD_STEP2, 2),
        (UI_IMPLEMENTATION_MD, UI_STEP3, 3),
        (DATA_MIGRATION_MD, DATA_MIGRATION_STEP4, 4),
        (PORT_TRANSLATION_MD, PORT_TRANSLATION_STEP2, 2),
    ):
        step_line = _folded_line(path, step_marker)
        assert STUB_SENTENCE in step_line, (path.name, ruled_step)
        bullets = [
            line
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith("- Leave a `VSDD-STUB` marker behind")
        ]
        assert bullets == [STUB_BULLET.format(n=ruled_step)], (path.name, bullets)


#: The red commit the play starts from -- the tests step's own stub, this
#: story's `sharpen` still returning its argument and ANOTHER story's
#: `hone` raising under the marker (co-final-product-175-C2-1): the case
#: the ruled sentence decides.
RED_SHARPEN_AND_HONE = '''"""The story's source: this story's behaviour, and another story's stub."""

# VSDD-STUB: hone is behaviour another story of the plan delivers


def sharpen(teeth: int) -> int:
    return teeth


def hone(blade: int) -> int:
    raise NotImplementedError
'''


#: The implementer's green commit as the ruled sentence leaves the head:
#: this story's function written, the other story's stub and its marker
#: kept.
SHARPEN_AND_HONE_WITH_MARKER = '''"""The story's source: this story's behaviour, and another story's stub."""

# VSDD-STUB: hone is behaviour another story of the plan delivers


def sharpen(teeth: int) -> int:
    return teeth + 1


def hone(blade: int) -> int:
    raise NotImplementedError
'''

SHARPEN_AND_HONE_MARKER_OUT = SHARPEN_AND_HONE_WITH_MARKER.replace(
    "# VSDD-STUB: hone is behaviour another story of the plan delivers\n\n\n",
    "",
)


def test_another_storys_stub_on_the_real_gate(tmp_path):
    """The sentence's play, on the real green gate (the confirm record's
    repro, kept as a test): the tests step's own red commit stubs this
    story's `sharpen` and another story's `hone` in one file under the
    marker, and the red gate passes. The implementer writes `sharpen` and,
    as the ruled sentence has it, leaves the other story's stub and its
    marker: green exits 1 naming the marker in tally/blade.py -- what the
    method now says of the gate. The last step is the gate's own fact, no
    method's way: the gate reads the marker alone, so with the marker out
    and the body kept it passes."""
    from tests.unit import gate_project

    root, run = gate_project.make_project(Path(tmp_path) / "p")
    sha = gate_project.red_commit(root, source=RED_SHARPEN_AND_HONE)
    shown = subprocess.run(
        ["git", "show", f"{sha}:tally/blade.py"],
        cwd=gate_project.worktree_of(root),
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "# VSDD-STUB" in shown and "def hone" in shown, shown
    env = gate_project.env_with(root, gate_project.IMPLEMENTER)
    code, red, _err = gate_project.run_gate(
        root, "gate", "red", "--story", gate_project.STORY, "--run", run, env=env
    )
    assert code == 0 and red["passed"] is True, red["failures"]
    gate_project.commit_story(
        root,
        {"tally/blade.py": SHARPEN_AND_HONE_WITH_MARKER},
        "sharpen written; hone stays another story's stub, marker kept",
    )
    code, green, _err = gate_project.run_gate(
        root, "gate", "green", "--story", gate_project.STORY, "--run", run, env=env
    )
    assert code == 1 and green["passed"] is False, green["failures"]
    assert "the stub marker remains in tally/blade.py" in green["failures"]
    # The gate's own fact, no method's way: the gate reads the marker
    # alone, so the marker taken out passes with the body kept.
    gate_project.commit_story(
        root,
        {"tally/blade.py": SHARPEN_AND_HONE_MARKER_OUT},
        "the marker taken out; hone still another story's stub",
    )
    code, green, _err = gate_project.run_gate(
        root, "gate", "green", "--story", gate_project.STORY, "--run", run, env=env
    )
    assert code == 0 and green["passed"] is True, green["failures"]
