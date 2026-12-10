"""Round co-final-product-443: the walls' fold made wider — every class a
caller's row denies, in ``vsdd validate`` and in ``vsdd status`` (ORCH-2247,
ORCH-2236; way (b), the orchestrating session's word of 00:00 on 2026-12-10).

The fold of ORCH-1291 answered a count and the wall's word for the holdout
class alone; on the base 55557b00 the measure (the kept probe of the
co-final-product-436 report, played on an export of the base through the
real ``bin/vsdd`` with a caller marker of each row, 2026-12-10) finds a file
or a value of a class the caller's row denies in 44 caller-and-kind cells of
``vsdd validate`` (the code-reviewer in 23 kinds, the scenario-reviewer in
15, the review report to eight callers) and in 6 cells of ``vsdd status``
(the code-reviewer: analysis, spikes, ideas, deferred, requests; the
scenario-reviewer: analysis), while the holdout's own cell is folded. The
cure asks the walls' own reader — ``hooks.reads.denied`` over the file's
classes as ``hooks.paths.classes_of`` gives them, with the caller's row —
never a list typed in the tool: a caller whose row denies none of the
failing files' classes, and every call with no row at hand, answer byte for
byte as the base does, and nobody is refused a command.

The worlds are the landed helpers of the round co-final-product-78 (its
``real``, unedited); every call carries a fresh caller marker of its own.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from .caller_markers import write as write_marker
from .test_co_final_product_78_round import _answer, real
from . import test_registers_spikes_support as rs_sup

#: The rows the measure weighed (the two reviewers the grids name, and the
#: product-owner, whose row denies none of the failing files' classes), and
#: the spike runner, whose row's judgment joins the asker's read_deny.
_CR = "vsdd-factory:code-reviewer"
_PO = "vsdd-factory:product-owner"
_SPIKE = "vsdd-factory:spike-runner"

ANALYSIS = ".factory/analysis/codebase/auth.md"
CONVENTIONS = ".factory/specs/architecture/conventions.md"
SCENARIO = ".factory/holdout/HS-443.md"

#: The walls' word for one folded file of the analysis class, and the
#: holdout's own word for one (landed, byte for byte).
_ANALYSIS_WORD = ("1 file(s) or folder(s) of the analysis class fail "
                  "their checks; a caller whose row admits the class runs: "
                  "vsdd validate")
_HOLDOUT_WORD = ("1 file(s) or folder(s) inside the holdout wall fail "
                 "their checks; the product-owner runs: vsdd validate")
_BASE_FIX = "vsdd validate names each one; fix or waive the files, then flush"
_FOLDED_FIX = ("a caller whose row admits the class runs vsdd validate, "
               "which names each one; fix or waive the files, then flush")


def _mounted(tmp_path, name="proj"):
    """The minimal mounted project, the landed helper of
    tests/unit/test_status_checks.py laid in the round's own file."""
    from _fresh_repo import repo
    from _repo import run_init

    root = repo(tmp_path, name)
    run_init(root, "init")
    return root


def _broken(root, rel, marker):
    """One failing file of the kind ``rel`` holds: its frontmatter's second
    line is no ``key: value`` pair, so its check fails and the marker text
    rides in the problem's message — the value a walled answer must not
    carry."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\nzz443 = [ZZ443V-{marker}\n---\nZZ443B-{marker}\n",
        encoding="utf-8")
    return path


def _home(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    return home


def test_validate_folds_a_denied_class_to_the_walls_word(tmp_path):
    """ORCH-2247 through the real ``bin/vsdd``: a failing file of the
    analysis class, which the code-reviewer's row denies, is validated to
    that caller as a count and the walls' word — no name, no word of a
    problem's text, no value, no absolute place — and the answer still
    fails. RED with the widened fold out (the base names the file and its
    value, measured on the base 55557b00)."""
    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    key = write_marker(root, session_id="sess-443-cr",
                       agent_type=_CR)
    code, out, err = real(root, _home(tmp_path), "validate", "--json", key=key)
    assert code == 1, (out, err)
    assert "auth.md" not in out, out  # no name of the denied file
    assert "ZZ443" not in out, out  # no value of the denied class
    assert str(root) not in out, out  # no absolute place
    data = _answer(out)
    assert data["ok"] is False, data
    word = next(p["message"] for p in data["problems"]
                if p["code"] == "class_walled")
    assert word == _ANALYSIS_WORD, (word, data)
    path = next(p["path"] for p in data["problems"]
                if p["code"] == "class_walled")
    assert path == "analysis", (path, data)  # the class, never a file


def test_status_folds_a_denied_class_and_names_its_reader(tmp_path):
    """ORCH-2236 through the real ``bin/vsdd``: the status's
    ``validate_failed`` line folds the failing file of a class the
    caller's row denies to a count and the walls' word, and its fix names
    who runs the command. RED with the widened fold out (the base names
    the file, its code and its value in the line)."""
    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    key = write_marker(root, session_id="sess-443-st",
                       agent_type=_CR)
    code, out, err = real(root, _home(tmp_path), "status", "--json", key=key)
    assert code == 0, (out, err)
    data = _answer(out)
    line = next(p for p in data["problems"]
                if p["code"] == "validate_failed")
    assert ".factory/analysis" not in line["text"], line
    assert "ZZ443" not in line["text"], line
    assert line["text"] == _ANALYSIS_WORD, line
    assert line["fix"] == _FOLDED_FIX, line


def test_an_admitted_caller_and_a_call_with_no_key_read_the_base(tmp_path):
    """The bound of the cure: the product-owner's row denies none of the
    failing files' classes, so its answer — and a call with no caller key
    at all — is the base's, byte for byte, the file named and no folded
    word beside it; the status's fix stays the base line."""
    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    home = _home(tmp_path)
    key = write_marker(root, session_id="sess-443-po", agent_type=_PO)
    code_po, out_po, err_po = real(root, home, "validate", "--json", key=key)
    code_term, out_term, err_term = real(root, home, "validate", "--json")
    assert code_po == code_term == 1, (out_po, err_po, out_term, err_term)
    assert out_po == out_term, (out_po, out_term)  # byte for byte
    data = _answer(out_po)
    named = [p for p in data["problems"] if p["path"] == ANALYSIS]
    assert named, data
    assert any("ZZ443" in p["message"] for p in named), data
    assert all(p["code"] != "class_walled" for p in data["problems"]), data
    key2 = write_marker(root, session_id="sess-443-po2", agent_type=_PO)
    _code, s_out, _err = real(root, home, "status", "--json", key=key2)
    line = next(p for p in _answer(s_out)["problems"]
                if p["code"] == "validate_failed")
    assert ".factory/analysis" in line["text"], line
    assert line["fix"] == _BASE_FIX, line


def test_the_lift_of_a_read_allow_keeps_the_file_shown(tmp_path):
    """The judgment is the walls' own, asked, not typed: the conventions
    file's classes are guidance inside spec-arch, and the code-reviewer's
    row denies spec-arch but allows guidance — so the file is named to
    that caller, where a fold that matched denied classes without the
    walls' own lift would hide it (held by
    next/tests/unit/co_final_product_443_breaks.json's judgment row)."""
    root = _mounted(tmp_path)
    _broken(root, CONVENTIONS, "conventions")
    key = write_marker(root, session_id="sess-443-guid",
                       agent_type=_CR)
    code, out, err = real(root, _home(tmp_path), "validate", "--json", key=key)
    assert code == 1, (out, err)
    data = _answer(out)
    assert any(p["path"] == CONVENTIONS for p in data["problems"]), data
    assert all(p["code"] != "class_walled" for p in data["problems"]), data


def test_the_holdout_and_a_denied_class_keep_each_their_own_word(tmp_path):
    """The holdout's own fold answers as it landed, byte for byte, beside
    the widened fold's word: a world with a failing file of the analysis
    class and a failing scenario behind the holdout wall answers the
    code-reviewer with the two walls' words and no name of any file."""
    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    _broken(root, SCENARIO, "scenario")
    key = write_marker(root, session_id="sess-443-both",
                       agent_type=_CR)
    code, out, err = real(root, _home(tmp_path), "validate", "--json", key=key)
    assert code == 1, (out, err)
    assert "auth.md" not in out, out
    assert "HS-443" not in out, out
    assert "ZZ443" not in out, out
    assert str(root) not in out, out
    data = _answer(out)
    words = {p["code"]: p["message"] for p in data["problems"]}
    assert words.get("holdout_walled") == _HOLDOUT_WORD, data
    assert words.get("class_walled") == _ANALYSIS_WORD, data
    # the widened fold buckets no holdout class beside the holdout's own
    # fold: a holdout file of a holdout-denied caller is folded before the
    # widened fold reads, so the holdout's word answers once and no bucket
    # answers for the holdout class a second time (the reason the fold's
    # answerer words every bucket with the class's word alone).
    held = [p for p in data["problems"] if p["code"] == "holdout_walled"]
    assert len(held) == 1, data
    assert all(p["path"] != "holdout" for p in data["problems"]
               if p["code"] == "class_walled"), data


def test_status_keeps_the_holdouts_word_beside_the_class_word(tmp_path):
    """co-final-product-443-C1-1 through the real ``bin/vsdd``: in the
    status's ``validate_failed`` line the holdout's own word stands beside
    the widened fold's word where no shown file is left — a failing file of
    the analysis class and a failing scenario behind the holdout wall
    answer the code-reviewer both walls' words, no name and no value, the
    holdout's word not dropped by the word that follows it. RED with the
    first wide fold (its word replaced the holdout's own in the line)."""
    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    _broken(root, SCENARIO, "scenario")
    key = write_marker(root, session_id="sess-443-sh",
                       agent_type=_CR)
    code, out, err = real(root, _home(tmp_path), "status", "--json", key=key)
    assert code == 0, (out, err)
    data = _answer(out)
    line = next(p for p in data["problems"]
                if p["code"] == "validate_failed")
    assert ".factory/analysis" not in line["text"], line
    assert "HS-443" not in line["text"], line
    assert "ZZ443" not in line["text"], line
    assert line["text"] == f"{_HOLDOUT_WORD}. {_ANALYSIS_WORD}", line


def test_the_spike_runner_folds_its_askers_classes(tmp_path):
    """ORCH-2247 and ORCH-2236, the spike row, through the real ``bin/vsdd``:
    the walls' judgment for the spike row joins the asker's ``read_deny``
    from the runner's ledger entry (the read wall's own joining, laid as
    tests/hooks/test_spike_bounds_walls.py::
    test_inherits_reviewer_architecture lays it — a code-reviewer's step
    asked the spike, and the entry's read_deny holds analysis), so a
    failing file of the analysis class is folded for the spike-runner's
    marker: validate answers the class word, status's ``validate_failed``
    line is the class word, each with no name and no value. RED with the
    fold reading the row's own list alone (the confirm round's measure on
    the mark 85f2ed2c: the file named with its value, byte for byte the
    base's answer)."""
    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    run_id, key = rs_sup.prepare(root, "The fold asks the walls' join",
                                 agent_type=_CR)
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    ocode, reply = rs_sup.spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json",
        environ=env)
    assert ocode == 0 and reply["state"] == "opened", reply
    assert "analysis" in reply["entry"]["read_deny"], reply
    home = _home(tmp_path)
    vkey = write_marker(root, session_id="sess-443-srv",
                        agent_id="a-runner", agent_type=_SPIKE)
    code, out, err = real(root, home, "validate", "--json", key=vkey)
    assert code == 1, (out, err)
    assert "auth.md" not in out, out
    assert "ZZ443" not in out, out
    assert str(root) not in out, out
    data = _answer(out)
    word = next(p["message"] for p in data["problems"]
                if p["code"] == "class_walled")
    assert word == _ANALYSIS_WORD, (word, data)
    skey = write_marker(root, session_id="sess-443-sst",
                        agent_id="a-runner", agent_type=_SPIKE)
    _code, sout, _err = real(root, home, "status", "--json", key=skey)
    sdata = _answer(sout)
    line = next(p for p in sdata["problems"]
                if p["code"] == "validate_failed")
    assert ".factory/analysis" not in line["text"], line
    assert "ZZ443" not in line["text"], line
    assert line["text"] == _ANALYSIS_WORD, line
    assert line["fix"] == _FOLDED_FIX, line
