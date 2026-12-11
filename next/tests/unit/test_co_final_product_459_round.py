"""Round co-final-product-459: the last close-out round — the three status
lines outside the fold made to fold (ORCH-2288), the widened fold made to
answer closed where it holds a caller's key and cannot judge (ORCH-2289),
and the walled-findings page's sentence on a call with no caller key made
true of what the product does (ORCH-2292).

The measure on the base 160da15cd (the kept worlds of the co-final-product-443
report, through the real ``bin/vsdd`` with a fresh caller marker a call,
2026-12-10): the code-reviewer read ``the state directory holds uncommitted
changes: M analysis/codebase/auth.md`` for a tracked file changed
(co-final-product-443-C1-4), two ``unreadable`` lines and the spikes check's
``check_failed`` line with the offending frontmatter line's text (the kept
world of every sample broken), the spike-runner read the failing analysis
file named with its value while its ledger's entry did not parse, and a call
with no caller key off a terminal still had the holdout folded.

The worlds are the landed helpers of the round co-final-product-78 (its
``real``, unedited) and the round co-final-product-443's own helpers; every
call carries a fresh caller marker of its own, and the spike world is laid
as tests/hooks/test_spike_bounds_walls.py lays it.
"""

from __future__ import annotations

import secrets
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

from .caller_markers import write as write_marker
from .test_co_final_product_443_round import (
    ANALYSIS,
    _CR,
    _PO,
    _broken,
    _home,
    _mounted,
)
from .test_co_final_product_78_round import _answer, real
from . import test_registers_spikes_support as rs_sup

#: The walls' word for one folded file of the analysis class (landed, byte
#: for byte: artifacts.class_wall_word).
_AW = ("1 file(s) or folder(s) of the analysis class fail "
       "their checks; a caller whose row admits the class runs: "
       "vsdd validate")
#: The walls' word for the uncommitted listing's one entry of a denied
#: class, the holdout's own word for that line as its shape.
_UW = ("1 path(s) of the analysis class hold uncommitted changes; "
       "a caller whose row admits the class runs: vsdd status")
#: The walls' word where the fold cannot name a class (the file's classes
#: cannot be read: artifacts.class_wall_word's classless answer). The reader
#: named is the call with no caller key — the person at a terminal, the only
#: call whose answer keeps the full form; the product-owner's own row denies
#: a class, so the product-owner's call folds the same file (C1-1).
_CW = ("1 file(s) or folder(s) fail their checks; the walls cannot read "
       "their classes; a call with no caller key runs: vsdd validate")
#: The walls' word where no class can be named, the uncommitted listing's
#: own shape (artifacts.uncommitted_class_word's classless answer, C1-1).
_UCW = ("1 path(s) hold uncommitted changes; a call with no "
        "caller key runs: vsdd status")
#: The walls' word for the spikes record a broken catalogue poisons (the
#: record is of the spikes class; the folder the reader could not read
#: names no class of its own, measured).
_SW = ("1 file(s) or folder(s) of the spikes class fail "
       "their checks; a caller whose row admits the class runs: "
       "vsdd validate")
_RW = ("1 file(s) or folder(s) of the requests class fail "
       "their checks; a caller whose row admits the class runs: "
       "vsdd validate")


def _broken_state_records(root):
    """The records reader's world: a spikes record and a requests record
    whose frontmatter does not parse, the store's own error carrying the
    offending line's text."""
    for rel in (".factory/spikes/SP-001.md", ".factory/requests/CR-001.md"):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("---\nzz459 = [ZZ459V-record\n---\nZZ459B-record\n",
                        encoding="utf-8")


def test_the_uncommitted_line_folds_a_denied_class(tmp_path):
    """ORCH-2288, line (1), the first confirmer's world
    (co-final-product-443-C1-4) through the real ``bin/vsdd``: a file of the
    analysis class committed in the state worktree and then changed is
    folded in the ``uncommitted_state`` line to a count and the walls' word —
    no name, no flag, no value. RED on the base 160da15cd (the line named
    ``M analysis/codebase/auth.md``)."""
    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    from .state_fixtures import git as state_git

    state_git(root / ".factory", "add", "-A", "--", "analysis")
    state_git(root / ".factory", "-c", "user.name=Factory Test",
              "-c", "user.email=factory@example.test",
              "commit", "-qm", "factory: the analysis note")
    (root / ANALYSIS).write_text(
        "---\nzz459 = [ZZ459V-tracked\n---\nZZ459B-tracked\n", encoding="utf-8")
    key = write_marker(root, session_id="sess-459-u1", agent_type=_CR)
    code, out, err = real(root, _home(tmp_path), "status", "--json", key=key)
    assert code == 0, (out, err)
    assert "auth.md" not in out, out
    assert "ZZ459" not in out, out
    assert str(root) not in out, out
    line = next(p for p in _answer(out)["problems"]
                if p["code"] == "uncommitted_state")
    assert line["text"] == _UW, line


def test_the_records_unreadable_lines_fold_a_denied_class(tmp_path):
    """ORCH-2288, line (2), the records reader's ``unreadable`` lines through
    the real ``bin/vsdd``: a spikes record and a requests record that do not
    parse are folded for the code-reviewer — a count and the walls' word, no
    place, no offending line's text. RED on the base (the lines carried
    ``<root>/.factory/spikes/SP-001.md: does not parse: frontmatter line 2``).
    The route's own Next reason is the route's place, not one of the three
    lines this finding names; the answer's problem lines carry no name."""
    root = _mounted(tmp_path)
    _broken_state_records(root)
    key = write_marker(root, session_id="sess-459-u2", agent_type=_CR)
    code, out, err = real(root, _home(tmp_path), "status", "--json", key=key)
    assert code == 0, (out, err)
    problems = _answer(out)["problems"]
    assert {p["text"] for p in problems
            if p["code"] == "unreadable"} == {_SW, _RW}, (problems, out)
    for problem in problems:
        assert "SP-001" not in problem["text"], problem
        assert "CR-001" not in problem["text"], problem
        assert "does not parse" not in problem["text"], problem
        assert str(root) not in problem["text"], problem
        assert "ZZ459" not in problem["text"], problem


def test_the_check_failed_line_folds_a_denied_class(tmp_path):
    """ORCH-2288, line (3), the spikes check's ``check_failed`` line through
    the real ``bin/vsdd``: the check that cannot run because a record does
    not parse answers the walls' word for the record's class — the check
    named, no path, no offending line's text. RED on the base (the line
    carried ``.factory/spikes/SP-001.md: does not parse: ...``)."""
    root = _mounted(tmp_path)
    _broken_state_records(root)
    key = write_marker(root, session_id="sess-459-u3", agent_type=_CR)
    code, out, err = real(root, _home(tmp_path), "status", "--json", key=key)
    assert code == 0, (out, err)
    line = next(p for p in _answer(out)["problems"]
                if p["code"] == "check_failed")
    assert "SP-001" not in line["text"], line
    assert "does not parse" not in line["text"], line
    assert str(root) not in line["text"], line
    assert line["text"] == f"the spikes check could not run: {_SW}", line


def test_an_admitted_caller_and_a_keyless_call_read_the_base(tmp_path):
    """The bound of the cure (the base's answer, byte for byte, S3): the
    product-owner's row denies none of the failing records' classes, and a
    call with no caller key at all is the terminal's own — both read the
    ``unreadable`` and ``check_failed`` lines with the place and the
    offending line's text, as the base printed them."""
    root = _mounted(tmp_path)
    _broken_state_records(root)
    home = _home(tmp_path)
    key = write_marker(root, session_id="sess-459-u4", agent_type=_PO)
    _code, out_po, _err = real(root, home, "status", "--json", key=key)
    _code, out_none, _err = real(root, home, "status", "--json")
    assert "SP-001.md: does not parse" in out_po, out_po
    assert "SP-001.md: does not parse" in out_none, out_none
    po = {(p["code"], p["text"]) for p in _answer(out_po)["problems"]
          if p["code"] in ("unreadable", "check_failed")}
    none = {(p["code"], p["text"]) for p in _answer(out_none)["problems"]
            if p["code"] in ("unreadable", "check_failed")}
    assert po == none, (po, none)


def test_the_spike_ledgers_unparsed_entry_folds(tmp_path):
    """ORCH-2289, place (1), the rider's world through the real ``bin/vsdd``:
    the opened spike's record does not parse, a failing file of the analysis
    class beside it, a spike-runner's marker — the fold closes on the
    asker's walls (every class stands in the place of the row's own list),
    so the analysis file folds to the walls' word in validate and in the
    status's ``validate_failed`` line. RED on the base (both named the file
    with its value)."""
    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    run_id, key = rs_sup.prepare(root, "The ledger's entry does not parse",
                                 agent_type=_CR)
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    ocode, reply = rs_sup.spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json",
        environ=env)
    assert ocode == 0 and reply["state"] == "opened", reply
    records = sorted((root / ".factory" / "spikes").glob("*.md"))
    assert records, "no spike record under .factory/spikes"
    records[0].write_text("---\nzz459 = [ZZ459V-ledger\n---\nZZ459B-ledger\n",
                          encoding="utf-8")
    home = _home(tmp_path)
    vkey = write_marker(root, session_id="sess-459-u5v",
                        agent_id="a-runner",
                        agent_type="vsdd-factory:spike-runner")
    code, out, err = real(root, home, "validate", "--json", key=vkey)
    assert code == 1, (out, err)
    assert "auth.md" not in out, out
    assert "ZZ443" not in out, out
    assert str(root) not in out, out
    word = next(p["message"] for p in _answer(out)["problems"]
                if p["code"] == "class_walled")
    assert word == _AW, (word, out)
    skey = write_marker(root, session_id="sess-459-u5s",
                        agent_id="a-runner",
                        agent_type="vsdd-factory:spike-runner")
    _code, sout, _err = real(root, home, "status", "--json", key=skey)
    line = next(p for p in _answer(sout)["problems"]
                if p["code"] == "validate_failed")
    assert ".factory/analysis" not in line["text"], line
    assert "ZZ443" not in line["text"], line
    # the damaged spike record is a failing file of the spikes class too:
    # its word stands beside the analysis class's word
    assert line["text"] == f"{_AW}. {_SW}", line


def test_a_key_that_names_no_marker_folds_closed(tmp_path):
    """ORCH-2289, place (2), through the real ``bin/vsdd``: a caller key that
    names no marker is denied as the holdout's own judgment denies it — the
    failing file of the analysis class folds to the walls' word. RED on the
    base (the fold answered as the base did, every file named)."""
    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    key = secrets.token_hex(16)  # a key in the runner's form, no marker file
    code, out, err = real(root, _home(tmp_path), "validate", "--json", key=key)
    assert code == 1, (out, err)
    assert "auth.md" not in out, out
    assert "ZZ443" not in out, out
    assert str(root) not in out, out
    word = next(p["message"] for p in _answer(out)["problems"]
                if p["code"] == "class_walled")
    assert word == _AW, (word, out)


def test_a_marker_that_cannot_be_read_folds_closed(tmp_path, monkeypatch):
    """ORCH-2289, place (2), the StoreCorrupt sub-case in process: a marker
    that cannot be read folds the failing file as a caller that is denied
    every class, and a call with no caller key at hand answers with nothing
    folded — byte for byte the base's answer."""
    from vsdd.state import callers as state_callers
    from vsdd.state.artifacts import fold_denied
    from vsdd.state.store import StoreCorrupt

    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    key = write_marker(root, session_id="sess-459-u6", agent_type=_CR)
    problems = [SimpleNamespace(rel=ANALYSIS, code="frontmatter_invalid")]

    def corrupt(key, *, project):
        raise StoreCorrupt("corrupt", f"{key}: a caller marker carries no session_id")

    monkeypatch.setattr(state_callers, "caller", corrupt)
    kept, buckets = fold_denied(root, list(problems),
                                SimpleNamespace(caller_key=key, root=root))
    assert kept == [], (kept, buckets)
    assert [(cls, list(items)) for cls, items in buckets] == [
        ("analysis", [problems[0]])], (kept, buckets)
    # the call with no caller key at hand: the base's answer, byte for byte
    kept, buckets = fold_denied(root, list(problems), None)
    assert kept == list(problems) and buckets == [], (kept, buckets)
    kept, buckets = fold_denied(root, list(problems),
                                SimpleNamespace(caller_key="", root=root))
    assert kept == list(problems) and buckets == [], (kept, buckets)


def test_a_file_whose_classes_cannot_be_read_folds(tmp_path, monkeypatch):
    """ORCH-2289, place (3), in process: where the fold holds a caller's key
    and a file's classes cannot be read, the file folds to the walls' word
    that names no class; where the caller's row denies no class at all, the
    base's answer stands."""
    from vsdd.hooks import paths as hooks_paths
    from vsdd.hooks.policy import PolicyRow
    from vsdd.state import artifacts
    from vsdd.state.artifacts import class_wall_word, fold_denied

    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    denied_key = write_marker(root, session_id="sess-459-u7d", agent_type=_CR)
    problems = [SimpleNamespace(rel=ANALYSIS, code="frontmatter_invalid")]

    def unreadable(*args, **kwargs):
        raise OSError("the classes cannot be read")

    monkeypatch.setattr(hooks_paths, "classes_of", unreadable)
    kept, buckets = fold_denied(root, list(problems),
                                SimpleNamespace(caller_key=denied_key,
                                                root=root))
    assert kept == [], (kept, buckets)
    assert [(cls, list(items)) for cls, items in buckets] == [
        ("", [problems[0]])], (kept, buckets)
    assert class_wall_word("", 1) == _CW
    # a caller whose row denies no class: nothing can be denied of the file,
    # the base's answer stands
    nothing = PolicyRow("uncommitted", {"read_deny": [], "read_allow": []},
                        False)
    monkeypatch.setattr(artifacts, "_walled_row",
                        lambda root, inv: (nothing, {"agent_id": "a"}))
    kept, buckets = fold_denied(root, list(problems),
                                SimpleNamespace(caller_key="k", root=root))
    assert kept == list(problems) and buckets == [], (kept, buckets)


def _tracked_then_changed(root):
    """The first confirmer's world (co-final-product-443-C1-4): the analysis
    file committed in the state worktree and then changed."""
    from .state_fixtures import git as state_git

    state_git(root / ".factory", "add", "-A", "--", "analysis")
    state_git(root / ".factory", "-c", "user.name=Factory Test",
              "-c", "user.email=factory@example.test",
              "commit", "-qm", "factory: the analysis note")
    (root / ANALYSIS).write_text(
        "---\nzz459 = [ZZ459V-tracked\n---\nZZ459B-tracked\n", encoding="utf-8")


def test_the_uncommitted_line_folds_for_a_row_the_holdout_admits(tmp_path):
    """ORCH-2288, line (1), the rows the holdout's own fold does not reach:
    the scenario-reviewer's row admits the holdout and denies the analysis
    class, and its ``uncommitted_state`` line named the changed analysis
    file with its porcelain flag. RED on the mark 0c0ff7d (the fold's
    candidates were built only under `if fold and aligned:`, so a caller the
    holdout admits was never judged); the cure reads the porcelain records
    for every call that carries a caller key and judges every aligned entry
    the holdout's own fold has not walled."""
    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    _tracked_then_changed(root)
    key = write_marker(root, session_id="sess-459-u8",
                       agent_type="vsdd-factory:scenario-reviewer")
    code, out, err = real(root, _home(tmp_path), "status", "--json", key=key)
    assert code == 0, (out, err)
    assert "auth.md" not in out, out
    assert "ZZ459" not in out, out
    assert str(root) not in out, out
    line = next(p for p in _answer(out)["problems"]
                if p["code"] == "uncommitted_state")
    assert line["text"] == _UW, line


def test_an_unparseable_policy_table_folds_closed(tmp_path, monkeypatch):
    """ORCH-2289, place (2), the policy sub-case: where the walls' own tables
    do not parse, the fold that holds a caller's key answers closed — every
    failing file folds to the walls' word that names no class, as the
    holdout's own judgment answers — and a call with no caller key (and none
    at all) keeps every problem, the base's answer. The code answers so on
    the mark 0c0ff7d already; this test and its two rows of breaks (B10, the
    branch back to ``(None, None)``; B11, the closed branch ``if False:``)
    hold it."""
    from vsdd.hooks import policy as hooks_policy
    from vsdd.state.artifacts import fold_denied

    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    key = write_marker(root, session_id="sess-459-u9", agent_type=_CR)
    problems = [SimpleNamespace(rel=ANALYSIS, code="frontmatter_invalid")]

    def unparsed():
        raise hooks_policy.PolicyInvalid("a policy table does not parse")

    monkeypatch.setattr(hooks_policy, "_policy", None)
    monkeypatch.setattr(hooks_policy, "tables", unparsed)
    kept, buckets = fold_denied(root, list(problems),
                                SimpleNamespace(caller_key=key, root=root))
    assert kept == [], (kept, buckets)
    assert [(cls, list(items)) for cls, items in buckets] == [
        ("", [problems[0]])], (kept, buckets)
    # a call with no caller key at hand is the terminal's own: the base's
    # answer, byte for byte
    kept, buckets = fold_denied(root, list(problems), None)
    assert kept == list(problems) and buckets == [], (kept, buckets)
    kept, buckets = fold_denied(root, list(problems),
                                SimpleNamespace(caller_key="", root=root))
    assert kept == list(problems) and buckets == [], (kept, buckets)


def test_the_classless_uncommitted_line_names_the_keyless_reader(
        tmp_path, monkeypatch):
    """C1-1, part 1: where the walls cannot read the failing file's classes,
    the uncommitted line's word names no class and no double space, and its
    reader is the call with no caller key — the person at a terminal, the
    only call whose answer keeps the full form. RED on the mark 0c0ff7d: the
    word read `of the  class`, an empty class and a double space."""
    from vsdd.hooks import paths as hooks_paths
    from vsdd.state import status_checks

    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    _tracked_then_changed(root)
    key = write_marker(root, session_id="sess-459-c1", agent_type=_CR)

    def unreadable(*args, **kwargs):
        raise OSError("the classes cannot be read")

    monkeypatch.setattr(hooks_paths, "classes_of", unreadable)
    problems = status_checks._check_uncommitted(
        root, {}, SimpleNamespace(caller_key=key, root=root))
    line = next(p for p in problems if p["code"] == "uncommitted_state")
    assert line["text"] == _UCW, line
    assert "auth.md" not in line["text"], line
    assert "the  class" not in line["text"], line


def test_the_classless_word_names_the_keyless_reader(tmp_path, monkeypatch):
    """C1-1, part 2: the classless walls' word names the reader that does
    read the full form, a call with no caller key — not the product-owner,
    whose row denies runs, cache and outside, so the product-owner's own
    call folds the same file (measured on the mark). RED on the mark
    0c0ff7d: the word named the product-owner."""
    from vsdd.hooks import paths as hooks_paths
    from vsdd.state.artifacts import class_wall_word, fold_denied

    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    key = write_marker(root, session_id="sess-459-c2", agent_type=_PO)
    problems = [SimpleNamespace(rel=ANALYSIS, code="frontmatter_invalid")]

    def unreadable(*args, **kwargs):
        raise OSError("the classes cannot be read")

    monkeypatch.setattr(hooks_paths, "classes_of", unreadable)
    kept, buckets = fold_denied(root, list(problems),
                                SimpleNamespace(caller_key=key, root=root))
    assert kept == [], (kept, buckets)
    assert [(cls, list(items)) for cls, items in buckets] == [
        ("", [problems[0]])], (kept, buckets)
    assert class_wall_word("", 1) == _CW
    assert "product-owner" not in class_wall_word("", 1)


def test_the_classless_fix_names_the_keyless_reader(tmp_path, monkeypatch):
    """C1-1, part 3: the fix of a folded line words the classless reading
    the same way — the reader named is the call with no caller key, in the
    fold of one printed line and in the validate_failed line's fix. RED on
    the mark 0c0ff7d: both named a caller whose row admits the class, no
    class standing."""
    from vsdd.hooks import paths as hooks_paths
    from vsdd.state import status_checks

    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    _tracked_then_changed(root)
    key = write_marker(root, session_id="sess-459-c3", agent_type=_CR)

    def unreadable(*args, **kwargs):
        raise OSError("the classes cannot be read")

    monkeypatch.setattr(hooks_paths, "classes_of", unreadable)
    inv = SimpleNamespace(caller_key=key, root=root)
    problem = {"code": "check_failed",
               "text": "the spikes check could not run: the store refused: "
                       ".factory/spikes/SP-001.md: does not parse: zz",
               "fix": "fix what it names, then run vsdd status again"}
    status_checks._fold_problem_text(root, problem, None, inv)
    assert problem["text"] == _CW, problem
    assert problem["fix"] == ("a call with no caller key runs vsdd "
                              "validate, which names each one"), problem
    answer = status_checks._check_validate(root, {}, inv)
    line = next(p for p in answer if p["code"] == "validate_failed")
    assert line["text"] == _CW, line
    assert line["fix"] == ("a call with no caller key runs vsdd validate, "
                           "which names each one; fix or waive the files, "
                           "then flush"), line


def test_the_tools_own_store_stays_loud_for_every_row(tmp_path):
    """ORCH-2353, the pass's (P1), through the real ``bin/vsdd`` in the
    landed world of the co-final-product-96 round (its helper imported, no
    path, no run id and no class of its own typed): a damaged run record is
    of the tool's own store — of a class every row of the shipped policy
    denies, read from the table at the call — so the records reader's
    ``unreadable`` line keeps the base's text and fix for the main session,
    equal byte for byte to the call with no caller key's, and the
    code-reviewer, whose row denies a further class of the record that some
    row admits, reads a count under that class, no place and no word of the
    record's error. RED on ``since`` dde6c544 (the main session read a
    count under the runs class)."""
    import json

    from .test_co_final_product_96_round import _world_with_runs
    from vsdd.state import runs as runs_store
    from vsdd.state.artifacts import class_wall_word

    def _parses(path):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            return False
        return True

    root = _world_with_runs(tmp_path)
    home = _home(tmp_path)
    _code, none_out, _err = real(root, home, "status", "--json")
    none_line = next(p for p in _answer(none_out)["problems"]
                     if p["code"] == "unreadable")
    damaged = next(d.name for d in sorted(runs_store.runs_dir(root).iterdir())
                   if d.is_dir() and not _parses(d / "run.json"))
    assert damaged in none_line["text"], none_line
    assert "does not parse" in none_line["text"], none_line
    # the main session's row denies of the record only classes every row
    # denies: its line is the keyless call's, text and fix
    main_key = write_marker(root, session_id="sess-459-w96m")
    _code, main_out, _err = real(root, home, "status", "--json", key=main_key)
    main_line = next(p for p in _answer(main_out)["problems"]
                     if p["code"] == "unreadable")
    assert main_line["text"] == none_line["text"], (main_line, none_line)
    assert main_line["fix"] == none_line["fix"], (main_line, none_line)
    # the code-reviewer's row denies a further class of the record that
    # some row admits: a count under that class, no place, no error's word
    key = write_marker(root, session_id="sess-459-w96c", agent_type=_CR)
    _code, cr_out, _err = real(root, home, "status", "--json", key=key)
    cr_line = next(p for p in _answer(cr_out)["problems"]
                   if p["code"] == "unreadable")
    assert cr_line["text"] == class_wall_word("local", 1), cr_line
    assert damaged not in cr_line["text"], cr_line
    assert "does not parse" not in cr_line["text"], cr_line


def test_the_page_says_the_keylesss_exception():
    """ORCH-2292: the walled-findings page's sentence on a call with no
    caller key says the holdout's exception — a keyless call that is not on
    a terminal reads the full forms of every class but the holdout's — and
    the limit sentence on the three status lines is gone with what this
    round cured."""
    from tests.design import design_path

    page = " ".join(
        design_path("topics/walled-findings.md").read_text(
            encoding="utf-8").split())
    assert ("a call with no caller key reads the full forms of every class "
            "but the holdout's, which stays folded for a keyless call that "
            "is not on a terminal, as before the unit") in page, page
    assert ("A limit of 1.0: status lines outside the fold still "
            "name a file of a class the caller's row denies") not in page, page


def test_the_three_lines_ask_the_fold_with_the_store_kept(tmp_path,
                                                          monkeypatch):
    """co-final-product-459-r2-C1-1, part (1), in process: which asker
    gives the fold the parameter. The two askers of the status's three
    lines — ``_check_uncommitted`` and ``_denied_words``, asked through
    ``_fold_problem_text`` — ask with ``keep_own_store=True``, and
    ``_check_validate`` asks without it. The world and the three calls are
    those of ::test_the_classless_uncommitted_line_names_the_keyless_reader
    and ::test_the_classless_fix_names_the_keyless_reader, the classes
    left readable; the fold itself answers behind the listening
    stand-in."""
    from vsdd.state import artifacts, status_checks

    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    _tracked_then_changed(root)
    key = write_marker(root, session_id="sess-459-l1", agent_type=_CR)
    inv = SimpleNamespace(caller_key=key, root=root)
    asked = []
    fold = artifacts.fold_denied

    def listening(*args, **kwargs):
        asked.append(dict(kwargs))
        return fold(*args, **kwargs)

    monkeypatch.setattr(artifacts, "fold_denied", listening)
    status_checks._check_uncommitted(root, {}, inv)
    assert asked == [{"keep_own_store": True}], asked
    del asked[:]
    problem = {"code": "check_failed",
               "text": "the spikes check could not run: the store refused: "
                       ".factory/spikes/SP-001.md: does not parse: zz",
               "fix": "fix what it names, then run vsdd status again"}
    status_checks._fold_problem_text(root, problem, None, inv)
    assert asked == [{"keep_own_store": True}], asked
    del asked[:]
    status_checks._check_validate(root, {}, inv)
    assert asked == [{}], asked


def test_an_unparseable_policy_table_sets_no_store_aside(tmp_path,
                                                         monkeypatch):
    """co-final-product-459-r2-C1-1, part (2), the world and the stand-in
    of ::test_an_unparseable_policy_table_folds_closed: where the walls'
    own tables do not parse, no class is the tool's own store — the reading
    of the classes every row denies answers empty, the fault never leaving
    it — and the fold asked with the parameter answers the closed answer
    that test holds without it."""
    from vsdd.hooks import policy as hooks_policy
    from vsdd.state.artifacts import _every_row_denies, fold_denied

    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    key = write_marker(root, session_id="sess-459-l2", agent_type=_CR)
    problems = [SimpleNamespace(rel=ANALYSIS, code="frontmatter_invalid")]

    def unparsed():
        raise hooks_policy.PolicyInvalid("a policy table does not parse")

    monkeypatch.setattr(hooks_policy, "_policy", None)
    monkeypatch.setattr(hooks_policy, "tables", unparsed)
    try:
        set_aside = _every_row_denies()
    except hooks_policy.PolicyInvalid as fault:
        set_aside = fault
    assert set_aside == frozenset(), set_aside
    kept, buckets = fold_denied(root, list(problems),
                                SimpleNamespace(caller_key=key, root=root),
                                keep_own_store=True)
    assert kept == [], (kept, buckets)
    assert [(cls, list(items)) for cls, items in buckets] == [
        ("", [problems[0]])], (kept, buckets)


def test_a_wall_table_with_no_row_sets_no_store_aside(monkeypatch):
    """co-final-product-459-r2-C1-1, part (3): where no row is read from
    the walls table, no class is the tool's own store — the reading of the
    classes every row denies answers empty, as for a table that cannot be
    read. The table handed is the shipped one with its rows taken out by
    the read wall's own test of a row (a table that holds a ``read_deny``
    key); no table name is typed."""
    from vsdd.hooks import policy as hooks_policy
    from vsdd.state.artifacts import _every_row_denies

    shipped = hooks_policy.tables()
    no_rows = {name: table for name, table in shipped.walls.items()
               if not (isinstance(table, dict) and "read_deny" in table)}
    assert len(no_rows) < len(shipped.walls), sorted(shipped.walls)
    rowless = hooks_policy.Policy(walls=no_rows, classes=shipped.classes)
    monkeypatch.setattr(hooks_policy, "tables", lambda: rowless)
    try:
        set_aside = _every_row_denies()
    except TypeError as fault:
        set_aside = fault
    assert set_aside == frozenset(), set_aside


def _damaged_run_record(root):
    """The damaged run record of the landed world of the
    co-final-product-96 round, project-relative: the entry of the runs'
    folder whose record — at the store's own path for a run's record
    (``runs.run_path``) — does not parse. No path and no run id is typed
    here."""
    import json

    from vsdd.state import runs as runs_store

    for entry in sorted(runs_store.runs_dir(root).iterdir()):
        if not entry.is_dir():
            continue
        record = runs_store.run_path(root, entry.name)
        try:
            json.loads(record.read_text(encoding="utf-8"))
        except ValueError:
            return str(record.relative_to(root))
    raise AssertionError("the landed world holds no damaged run record")


def test_the_fold_of_validate_sets_no_store_aside(tmp_path):
    """co-final-product-459-r2-C1-1, part (4), in process, in the landed
    world of the co-final-product-96 round (its helper imported; the
    problem in the form of ::test_an_unparseable_policy_table_folds_closed):
    without the parameter — as ``vsdd validate`` and the status's
    ``validate_failed`` line ask the fold — the damaged run record folds
    for the main session under a class that every row denies, the answer
    of ``since``; with it — as the status's three lines ask — the record
    is kept for the main session and folds for the code-reviewer under a
    class that not every row denies. No path, no run id and no class is
    typed: the classes are read from the shipped table."""
    from .test_co_final_product_96_round import _world_with_runs
    from vsdd.state.artifacts import _every_row_denies, fold_denied

    root = _world_with_runs(tmp_path)
    problems = [SimpleNamespace(rel=_damaged_run_record(root),
                                code="frontmatter_invalid")]
    own_store = _every_row_denies()
    assert own_store, own_store
    main = SimpleNamespace(
        caller_key=write_marker(root, session_id="sess-459-l4m"), root=root)
    kept, buckets = fold_denied(root, list(problems), main)
    assert kept == [], (kept, buckets)
    assert [list(items) for _cls, items in buckets] == [[problems[0]]], (
        kept, buckets)
    assert buckets[0][0] in own_store, (buckets, own_store)
    kept, buckets = fold_denied(root, list(problems), main,
                                keep_own_store=True)
    assert kept == list(problems) and buckets == [], (kept, buckets)
    reviewer = SimpleNamespace(
        caller_key=write_marker(root, session_id="sess-459-l4c",
                                agent_type=_CR), root=root)
    kept, buckets = fold_denied(root, list(problems), reviewer,
                                keep_own_store=True)
    assert kept == [], (kept, buckets)
    assert [list(items) for _cls, items in buckets] == [[problems[0]]], (
        kept, buckets)
    assert buckets[0][0] not in own_store, (buckets, own_store)
