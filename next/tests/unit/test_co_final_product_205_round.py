"""ORCH-961 and the close's folded line, the close-out round
co-final-product-205: the spec gate's two leftovers after
co-final-product-78.

ORCH-961, a folder of the scope that is a symbolic link: on the base
5aa55fb9 the gate's walk read such a place as an absent folder — the
holdout moved aside and linked in its place, ``vsdd gate spec`` passed,
``--only scenarios`` answered nothing to check, the reader answered ``[]``
and the close did not hold (played through the real ``bin/vsdd`` on this
round's base; the round's probe kept every answer, and its bound is kept
here: only the worlds whose scope holds a link in a folder's place move).
The ruled fix: the gate's walk names such a place a fault (S-ITEMS), the
gate fails with a remedy a person can carry out — the folder itself in the
link's place — under the wall the holdout's own path alone is named, and
the page says it. A world whose scope holds no link answers as on the base:
the plain world and the worlds whose link sits inside a folder of the scope
answer byte for byte as their plain twins, and no fault of the link's is
named in them.

The close's folded line, minor (b) of co-final-product-78-C1-4: the close
names the holdout folder alone to every caller, and the page says so; the
admitted person reads the scenario file's name from ``vsdd gate spec --only
scenarios``. The pinned test of the landed round file carries the sentence
in its name; the page's two sentences are pinned here.

The tests play the real ``bin/vsdd`` (a subprocess, a scratch ``HOME``,
bytecode off, a fresh caller marker a call) over the report's worlds: the
holdout linked in its place, a link in the place of the product folder, a
link whose target is absent, a link to a file, and a link inside a folder
of the scope — which is not this entry's and answers as on the base.
"""

from __future__ import annotations

import json
import shutil

from . import test_co_final_product_78_round as r78

FOLDER = r78.FOLDER
SCENARIO_ID = r78.SCENARIO_ID
SCENARIO_FILE = r78.SCENARIO_FILE

#: The fault of the ruled fix, and the remedy it names.
LINK_CODE = "S-ITEMS:scope_folder_is_link"
REMEDY = "put the folder itself in the link's place"


def _link_faults(data):
    return [one for one in data.get("findings") or []
            if str(one.get("key", "")).startswith(LINK_CODE)]


def test_a_holdout_that_is_a_symbolic_link_names_the_fault(tmp_path):
    """RED ON THE BASE 5aa55fb9: the holdout moved aside and linked in its
    place, the gate passed, the reader answered ``[]`` and the close did
    not hold. It is a named fault: the gate fails with the holdout FOLDER
    named and the remedy a person carries out, no answer holds the
    scenario's id or file name nor the link target's name, and the close
    holds — no spec decision opens with the scenarios unread."""
    root, home, run_id = r78._world(tmp_path)
    (root / FOLDER).rename(root / "holdout-aside")
    (root / FOLDER).symlink_to("../holdout-aside")
    code, data = r78._gate(root, home)
    assert code == 1, data
    assert data["passed"] is False, data
    assert any(FOLDER in line and "symbolic link" in line and REMEDY in line
               for line in data["failures"]), data
    faults = _link_faults(data)
    assert len(faults) == 1, data
    assert faults[0]["location"]["path"] == FOLDER, data
    from vsdd.gates import gate_spec, planlib

    assert faults[0]["owner"] == planlib.owner_of(
        gate_spec.PARTS["scenarios"]), data
    dumped = json.dumps(data, default=str)
    for secret in (SCENARIO_ID, SCENARIO_FILE, "holdout-aside"):
        assert secret not in dumped, (secret, dumped[:800])
    # the part: --only scenarios answers the fault, and the list cannot be
    # read where the base read the link as an absent folder
    code, out, _err = r78.real(root, home, "gate", "spec", "--only",
                               "scenarios", "--json",
                               key=r78.spp.caller_key(root))
    data = r78._answer(out)
    assert code == 1 and data["passed"] is False, data
    assert any(FOLDER in line and "symbolic link" in line
               for line in data["failures"]), data
    assert gate_spec.items(root, "spec", "scenarios") is None
    assert gate_spec.items(root, "spec", "") is not None
    # the close holds: no spec decision opens with the scenarios unread
    code, data = r78._close(root, home, run_id)
    assert code == 1, data
    assert data["status"] == "failed", data
    assert [row["id"] for row in data["decisions"]] == [], data
    assert "the scenarios items cannot be read" in data["error"], data
    assert "spec.md" not in r78._decision_files(root), data


def test_a_product_folder_that_is_a_symbolic_link_names_its_path(tmp_path):
    """RED ON THE BASE 5aa55fb9, where the empty product folder read as
    absent and the gate carried no fault for it: a link in the place of a
    spec folder is named by its OWN path — the holdout's fold names the
    holdout alone, and no other folder is folded — the part's list cannot
    be read, and the parts the link cannot hide answer as before."""
    root, home, _run_id = r78._world(tmp_path)
    product = root / ".factory" / "specs" / "product"
    product.mkdir(parents=True, exist_ok=True)
    product.rename(root / "product-aside")
    # the link RESOLVES to the folder the test moved: ../product-aside from
    # .factory/specs/ would land at .factory/product-aside, a folder that is
    # not there, and the world would play a dangling link instead
    product.symlink_to("../../product-aside")
    code, data = r78._gate(root, home)
    assert code == 1, data
    assert data["passed"] is False, data
    assert any(".factory/specs/product" in line and "symbolic link" in line
               and REMEDY in line for line in data["failures"]), data
    faults = _link_faults(data)
    assert len(faults) == 1, data
    assert faults[0]["location"]["path"] == ".factory/specs/product", data
    from vsdd.gates import gate_spec

    assert gate_spec.items(root, "spec", "product") is None
    assert gate_spec.items(root, "spec", "architecture") is not None
    # the fault reaches no further than the part the link can hide
    code, out, _err = r78.real(root, home, "gate", "spec", "--only", "ux",
                               "--json", key=r78.spp.caller_key(root))
    data_ux = r78._answer(out)
    assert not _link_faults(data_ux), data_ux


def test_a_dangling_link_in_a_folder_s_place_names_the_fault(tmp_path):
    """A link whose target is absent, in the place of the holdout: the same
    named fault — the place is judged, the link's target is never read and
    nothing of it is named, so a target that is nowhere names nothing."""
    root, home, _run_id = r78._world(tmp_path)
    shutil.rmtree(root / FOLDER)
    (root / FOLDER).symlink_to("../nowhere-at-all")
    code, data = r78._gate(root, home)
    assert code == 1, data
    assert data["passed"] is False, data
    assert any(FOLDER in line and "symbolic link" in line and REMEDY in line
               for line in data["failures"]), data
    assert len(_link_faults(data)) == 1, data
    dumped = json.dumps(data, default=str)
    for secret in (SCENARIO_ID, SCENARIO_FILE, "nowhere-at-all"):
        assert secret not in dumped, (secret, dumped[:800])


def test_a_link_to_a_file_in_a_folder_s_place_names_the_fault(tmp_path):
    """A link to a FILE in the place of the holdout: on the base the walk
    read the link where it pointed and the part answered empty; the place
    is a folder's, and the fault names it with the remedy."""
    root, home, _run_id = r78._world(tmp_path)
    (root / FOLDER).rename(root / "holdout-aside")
    (root / "aside-one.md").write_text("# aside\n", encoding="utf-8")
    (root / FOLDER).symlink_to("../aside-one.md")
    code, data = r78._gate(root, home)
    assert code == 1, data
    assert data["passed"] is False, data
    assert any(FOLDER in line and "symbolic link" in line and REMEDY in line
               for line in data["failures"]), data
    assert len(_link_faults(data)) == 1, data
    dumped = json.dumps(data, default=str)
    for secret in (SCENARIO_ID, SCENARIO_FILE, "aside-one"):
        assert secret not in dumped, (secret, dumped[:800])


def test_a_link_inside_a_folder_of_the_scope_answers_as_the_base(tmp_path):
    """NOT this entry's fault: a link inside a folder of the scope — a
    subfolder's place and a file's place in the holdout — is read as the
    base reads it, judged where it points. Two worlds built alike, one with
    the links: the gate's, the close's and the reader's answers agree field
    for field, and no fault of the link's is named in either."""
    plain_root, plain_home, plain_run = r78._world(tmp_path / "plain")
    inside_root, inside_home, inside_run = r78._world(tmp_path / "inside")
    (inside_root / "sub-target").mkdir(exist_ok=True)
    (inside_root / FOLDER / "sub").symlink_to("../../sub-target")
    (inside_root / FOLDER / "ghost.md").symlink_to(
        "../../no-such-anywhere.md")
    _code, plain_gate = r78._gate(plain_root, plain_home)
    _code, inside_gate = r78._gate(inside_root, inside_home)
    for field in ("passed", "failures", "findings", "metrics", "sha"):
        assert plain_gate[field] == inside_gate[field], (field,)
    assert "symbolic link" not in json.dumps(inside_gate, default=str)
    _code, close_plain = r78._close(plain_root, plain_home, plain_run)
    _code, close_inside = r78._close(inside_root, inside_home, inside_run)
    assert close_plain["status"] == close_inside["status"], (close_plain,
                                                             close_inside)
    assert close_plain["error"] == close_inside["error"], (close_plain,
                                                           close_inside)
    assert [row["id"] for row in close_plain["decisions"]] \
        == [row["id"] for row in close_inside["decisions"]]
    from vsdd.gates import gate_spec

    assert gate_spec.items(inside_root, "spec", "scenarios") \
        == gate_spec.items(plain_root, "spec", "scenarios")


def test_the_remedy_carried_out_measures_the_scenarios(tmp_path):
    """The fault's remedy is a person's one move: the link taken out and
    the folder itself put back in its place, the gate answers the readable
    world's — the walled findings, the reader the scenario file, the close
    the review it owes — and no fault of the link's stands."""
    root, home, run_id = r78._world(tmp_path)
    (root / FOLDER).rename(root / "holdout-aside")
    (root / FOLDER).symlink_to("../holdout-aside")
    code, data = r78._gate(root, home)
    assert code == 1 and data["passed"] is False, data
    (root / FOLDER).unlink()
    (root / "holdout-aside").rename(root / FOLDER)
    code, data = r78._gate(root, home)
    assert code == 1, data
    assert data["passed"] is False, data
    assert any("holdout wall" in line for line in data["failures"]), data
    assert not _link_faults(data), data
    from vsdd.gates import gate_spec

    scenarios = gate_spec.items(root, "spec", "scenarios") or []
    assert len(scenarios) == 1, data
    assert all(one.endswith(SCENARIO_FILE) for one in scenarios
               if isinstance(one, str)), data
    code, data = r78._close(root, home, run_id)
    assert code == 1, data
    assert data["status"] == "failed", data
    assert [row["id"] for row in data["decisions"]] == [], data
    assert "the scenario review has no pass on record" in data["error"], data


def test_the_page_says_the_link_fault_and_the_folded_close():
    """The page says what the gate does (ORCH-961) and what the close reads
    (minor (b) of C1-4): the link fault at the judged places with its
    remedy, ``.factory`` itself followed, the LIMIT a link inside one of
    those folders is read as a link — a link to a file where it points, a
    link to a folder never entered, so the files behind a folder link are
    no part of the specification set and a scenario behind one gets no
    review — and the close that names the holdout folder alone to every
    caller while the admitted person reads the file's name from ``vsdd
    gate spec --only scenarios``."""
    from tests.design import design_path

    # the page is a wrapped text: the sentences are matched unwrapped
    page = " ".join(
        design_path("commands/gate-spec.md").read_text(encoding="utf-8").split())
    assert "symbolic link in the place of `.factory/specs`" in page
    assert "one of the three spec folders or of `.factory/holdout`" in page
    assert "put the folder itself in the link's place" in page
    assert "`.factory` itself is followed" in page
    assert "a link to a file where it points" in page
    assert "a link to a folder never entered" in page
    assert "no part of the specification set" in page
    assert "gets no review (a limit of 1.0)" in page
    assert "A scope that holds no link answers as before" in page
    assert "the close names the holdout folder alone" in page
    assert "`vsdd gate spec --only scenarios`" in page
