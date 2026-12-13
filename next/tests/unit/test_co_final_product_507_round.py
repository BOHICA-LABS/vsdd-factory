"""The close-out round co-final-product-507's own tests.

One entry, co-final-product-154-r2-C1-3 (ruling Y1 of
co-final-product-154-r2): the survey's own list of the files its opening
flush refused named a path behind the holdout wall to every caller — the
base's own leak, the cell ruling E1 left to the base. Measured on the
base b2928800 on 2026-12-13: as the main session, as
``vsdd-factory:implementer`` (whose row denies the holdout,
``policy/walls.toml``) and as ``vsdd-factory:product-owner`` (whose row
admits it) alike, the answer carried ``the files refused:
.factory/holdout/HS-001.md``.

After the round ``state/surveys/steps.py::survey_flush`` asks the one
home the two cured printers ask — ``state/artifacts.py::
fold_behind_holdout`` with the survey's own caller (the context's
``inv``) and root — lists the paths the home shows as the base listed
them, and where it folds any, their count and the wall's word, by
``holdout_wall_word`` and never retyped, stand in the list for them. A
caller the wall admits, and every world where no refused file stands
behind the wall, reads the base's list byte for byte; no answer to a
caller the wall does not admit holds a name, a word of a problem's text
or a place of a file under the holdout; the outside file keeps its name;
the count is true. The worlds are the landed builders' own
(``test_co_final_product_154_round``), called and not copied.
"""

import json

from . import test_co_final_product_154_round as t154
from tests.unit import caller_markers
from tests.unit import story_ready

#: The one home's wall word for a count of one, byte for byte: the list's
#: whole entry where the flush's one refused file is folded.
_WALL_WORD_1 = ("1 file(s) or folder(s) inside the holdout wall fail "
                "their checks; the product-owner runs: vsdd validate")

#: The wall word for a count of two: the link world, where the link and
#: the walled file behind it are both refused rows.
_WALL_WORD_2 = ("2 file(s) or folder(s) inside the holdout wall fail "
                "their checks; the product-owner runs: vsdd validate")

#: The base's own list for the walled-alone world, byte for byte: what a
#: caller the wall admits reads after the round (the sweep's kept cell).
_BASE_LIST = "; the files refused: .factory/holdout/HS-001.md"


def _survey(root, agent_type: str | None = None):
    """The survey typed through the dispatcher as the landed test types it;
    with ``agent_type``, one caller marker of that agent's row, else the
    main session's."""
    if agent_type is None:
        key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    else:
        key = caller_markers.write(
            root, session_id=story_ready.SESSION, agent_type=agent_type)
    return t154._type_the_survey(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )


def test_the_main_sessions_list_folds_the_walled_file(tmp_path):
    """A hidden scenario refused alone, the main session — a caller the
    wall does not admit: the list is the count and the wall's word, and no
    name, no word of the problem's text and no place under the holdout is
    in the answer (co-final-product-154-r2-C1-3)."""
    root = t154._walled_story_project(tmp_path)
    t154._stale_story_lock(root)
    code, out, err = _survey(root)
    assert code == 1, out or err
    answer = out + err
    assert (t154._NOTHING_REFUSED + "; the files refused: "
            + _WALL_WORD_1) in answer, answer
    for secret in ("HS-001", ".factory/holdout", "frontmatter_invalid",
                   "status is required"):
        assert secret not in answer, (secret, answer)


def test_an_agent_row_that_denies_the_wall_folds_too(tmp_path):
    """The same world as ``vsdd-factory:implementer``, whose row denies the
    holdout (``policy/walls.toml``): the folded answer the main session
    reads, the home asked with this caller's own row."""
    root = t154._walled_story_project(tmp_path)
    t154._stale_story_lock(root)
    code, out, err = _survey(root, agent_type="vsdd-factory:implementer")
    assert code == 1, out or err
    answer = out + err
    assert (t154._NOTHING_REFUSED + "; the files refused: "
            + _WALL_WORD_1) in answer, answer
    for secret in ("HS-001", ".factory/holdout", "frontmatter_invalid"):
        assert secret not in answer, (secret, answer)


def test_the_admitted_caller_reads_the_base_list(tmp_path):
    """``vsdd-factory:product-owner``, whose row denies the holdout
    nothing: the list is the base's, byte for byte — the path named as the
    base named it (ruling Y1's bound on the admitted cell)."""
    root = t154._walled_story_project(tmp_path)
    t154._stale_story_lock(root)
    code, out, err = _survey(root, agent_type="vsdd-factory:product-owner")
    assert code == 1, out or err
    assert json.loads(out)["error"] == (
        t154._NOTHING_REFUSED + _BASE_LIST), out + err


def test_the_outside_file_keeps_its_name_beside_the_wall(tmp_path):
    """A refused file outside the wall beside the walled one: its name
    stands in the list and its reason rides the sentence, and the walled
    file folds — the list is its name, then the count and the wall's word
    (co-final-product-154-r2-C1-3)."""
    root = t154._walled_story_project(tmp_path, notes_too=True)
    t154._stale_story_lock(root)
    code, out, err = _survey(root)
    assert code == 1, out or err
    answer = out + err
    assert ".factory/notes.json: corrupt:" in answer, answer
    assert ("; the files refused: .factory/notes.json, "
            + _WALL_WORD_1) in answer, answer
    for secret in ("HS-001", ".factory/holdout", "frontmatter_invalid"):
        assert secret not in answer, (secret, answer)


def test_the_records_and_other_names_of_the_wall_fold(tmp_path):
    """A refused evaluation record of a cycle and a refused file of
    another name under the holdout, each alone, as the main session: each
    folds — the count and the wall's word, no place under the wall, no
    ``unknown_artifact_path`` word of its problem in the answer."""
    for rel in ("c-1/x.json", "_spikes/s.json"):
        root = t154._walled_record_project(
            tmp_path / ("rec-" + rel.replace("/", "-")), rel)
        t154._stale_story_lock(root)
        code, out, err = _survey(root)
        assert code == 1, (rel, out or err)
        answer = out + err
        assert (t154._NOTHING_REFUSED + "; the files refused: "
                + _WALL_WORD_1) in answer, (rel, answer)
        for secret in (".factory/holdout", "evaluations", rel,
                       "unknown_artifact_path"):
            assert secret not in answer, (rel, secret, answer)


def test_the_link_worlds_list_folds(tmp_path):
    """The landed link world with a refused scenario behind it: the link
    and the walled file behind it are two refused rows and both fold — the
    count says two, and neither the link's name nor a word of the walled
    file's problem is in the answer (the link world of
    test_co_final_product_154_round, co-final-product-154-r2-C1-3)."""
    root = t154._link_world(tmp_path / "link",
                            content=t154._HOLDOUT_SCENARIO,
                            link_target="../../holdout/HS-001.md")
    t154._stale_story_lock(root)
    code, out, err = _survey(root)
    assert code == 1, out or err
    answer = out + err
    assert (t154._NOTHING_REFUSED + "; the files refused: "
            + _WALL_WORD_2) in answer, answer
    for secret in ("S-9.77.md", "HS-001", ".factory/holdout",
                   "frontmatter_invalid"):
        assert secret not in answer, (secret, answer)
