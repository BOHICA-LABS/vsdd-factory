"""The round co-final-product-387's own tests (the rider of ORCH-1886's
class: the home that starts the take's deadline anew, and the second take
that must not renew it).

The home (``tests/conftest.py::fresh_take_budget``) is held by ONE test
behind a module-scope autouse fixture: the fixture lays the take's
process-wide deadline spent once, before any test of the module runs --
as an earlier test's deadline would stand by the time a later test of the
same pytest process runs -- and the test's real take through
``claims.take`` is admitted only where the home starts the budget anew.
The holder rests on no test order: whichever test of the module is
picked, alone or in a bunch (one node id, ``-k``, ``--lf``, a worker's
part), the spent deadline is laid at the module's setup, before the
function-scope home of that test, and the take is refused exactly when
the home's line is out. The round's table
``co_final_product_387_breaks.json`` carries the row that takes the home
out and expects the test red.

At its teardown the fixture also pins the home's form (ORCH-1915's part
(2)): the home goes through monkeypatch, never by a direct write, so the
deadline the fixture laid is back once the last test's own fixtures have
unwound; a home that writes the deadline directly would leave ``0.0`` or
the test's own started deadline standing there.

Three tests hold the home's place among the suite's own fixtures (the
join's red of 2026-12-09): pytest takes a conftest's autouse fixtures by
their names, so an autouse fixture of ``tests/conftest.py`` whose name
sorts before a guard's (``gate_registry_standing``,
``policy_tables_standing``) and that asks for the ``monkeypatch``
fixture is set up before that guard and pulls ``monkeypatch`` up with
it; the guard then judges while a stand-in a test installed through
``monkeypatch`` still stands. The home, whose name sorts before both,
therefore patches through a ``MonkeyPatch`` of its own; a stand-in gate
and a stand-in in the walls' tables, each installed through
``monkeypatch``, end with no charge at teardown, and no autouse fixture
of the root conftest spelled ``pytest.fixture(... autouse=True ...)``
names ``monkeypatch`` among its arguments.

The last test is ORCH-1916's: two takes in one process, the second a
second run (run ``r-2``) that pushes and takes in after the first has
spent part of the budget; the deadline read after the second take is the
first one's, which the table's renewal row turns red.
"""

from __future__ import annotations

import ast
import time
from pathlib import Path

import pytest

from tests.unit._team_claims import pair
from vsdd.state import claims


@pytest.fixture(scope="module", autouse=True)
def spent_take_deadline():
    """The deadline an earlier test of the same pytest process would have
    left, laid once for the whole module through monkeypatch (ORCH-1886);
    at the module's end the laid value must stand again, put back by the
    home's monkeypatch after every test (the form's pin, ORCH-1915's
    part (2))."""
    spent = time.monotonic() - 1.0
    with pytest.MonkeyPatch.context() as scoped:
        scoped.setattr(claims, "_budget_until", spent)
        yield
        # Still inside the context: the function-scope home of the last
        # test has unwound, so a monkeypatch home has put the laid value
        # back, while a direct-write home leaves the last test's own
        # deadline (or 0.0) standing.
        assert claims._budget_until == spent, (
            "the take budget home does not restore the deadline it found "
            "through monkeypatch (a direct write leaves the test's own "
            "deadline standing)")


def test_the_take_budget_home_admits_a_take_behind_a_spent_deadline(tmp_path):
    """The home's holder (ORCH-1886): the module fixture has laid the
    deadline spent, so this take is admitted only where the home starts
    the take's budget anew; with the home's line out, the take meets the
    spent deadline and is refused."""
    ns = pair(tmp_path)
    taken = claims.take(ns.origin, [("spec", claims.STANDING)],
                        run="r-1", workflow="spec")
    assert taken["ok"] is True, taken["error"]


def test_a_stand_in_gate_through_monkeypatch_ends_with_no_charge(monkeypatch):
    """A test that installs a stand-in gate the way the registry guard's
    own sentence says, ``monkeypatch.setitem(gate_evidence._REGISTERED,
    name, fn)``, ends with no error at teardown: ``monkeypatch`` is set up
    behind ``gate_registry_standing`` and has put the real gate back
    before the guard judges. With an autouse fixture of the root conftest
    whose name sorts before ``gate_registry_standing`` asking for
    ``monkeypatch`` the guard judges first and charges this test with
    ``replaced 'spec'`` at its teardown."""
    from vsdd.state import gate_evidence

    real = gate_evidence._REGISTERED["spec"]

    def stand_in(*args, **kwargs):
        return None

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", stand_in)
    assert gate_evidence._REGISTERED["spec"] is stand_in
    assert real is not stand_in


def test_a_stand_in_in_the_walls_tables_through_monkeypatch_ends_with_no_charge(
        monkeypatch):
    """A test that puts a stand-in in the walls' own binding of the policy
    tables through ``monkeypatch.setattr`` ends with no error at teardown:
    ``monkeypatch`` has put the real function back before
    ``policy_tables_standing`` reads the loaded modules. With an autouse
    fixture of the root conftest whose name sorts before
    ``policy_tables_standing`` asking for ``monkeypatch`` the guard reads
    first and charges this test with a stale copy in
    ``vsdd.rules.read_walls`` at its teardown."""
    from vsdd.hooks import policy
    from vsdd.rules import read_walls

    assert read_walls.tables is policy.tables

    def stand_in():
        return None

    monkeypatch.setattr(read_walls, "tables", stand_in)
    assert read_walls.tables is stand_in


def _autouse_fixtures_of_the_root_conftest():
    """``{name: argument names}`` of every function of ``tests/conftest.py``
    that a ``pytest.fixture(...)`` call with ``autouse=True`` decorates,
    read from the file's own text."""
    conftest = Path(__file__).resolve().parents[1] / "conftest.py"
    tree = ast.parse(conftest.read_text(encoding="utf-8"))
    found = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            if ast.unparse(decorator.func) != "pytest.fixture":
                continue
            if any(keyword.arg == "autouse"
                   and isinstance(keyword.value, ast.Constant)
                   and keyword.value.value is True
                   for keyword in decorator.keywords):
                arguments = node.args
                found[node.name] = [
                    one.arg for one in (arguments.posonlyargs + arguments.args
                                        + arguments.kwonlyargs)]
    return found


def test_no_autouse_fixture_of_the_root_conftest_asks_for_monkeypatch():
    """No autouse fixture of ``tests/conftest.py`` names the
    ``monkeypatch`` fixture among its arguments, the home among them and
    a fixture added there next: asked for by one of them, ``monkeypatch``
    is set up with it, before the guards wherever its name sorts before
    theirs, and undoes a test's stand-in only after they have judged.
    None of the five that stood before the home asks for it, so the rule
    knows no exception. What is read is the file's text: a function
    decorated ``@pytest.fixture(... autouse=True ...)`` and its own
    argument names. A fixture that pulls ``monkeypatch`` another way --
    through a fixture it asks for, by ``request.getfixturevalue``, or
    under another spelling of the decorator -- is not read here; where
    such a pull puts ``monkeypatch`` before a guard, the two stand-in
    tests above are charged at their teardown."""
    found = _autouse_fixtures_of_the_root_conftest()
    for name in ("fresh_take_budget", "gate_registry_standing",
                 "policy_tables_standing"):
        assert name in found, (name, sorted(found))
    asking = sorted(name for name, arguments in found.items()
                    if "monkeypatch" in arguments)
    assert asking == [], (
        "an autouse fixture of tests/conftest.py asks for monkeypatch: "
        + ", ".join(asking) + ": patch through pytest.MonkeyPatch.context() "
        "inside the fixture (the form of the take budget's home)")


def test_a_second_take_renews_no_deadline(tmp_path):
    """Two takes in one process, the second a second run begun after the
    first has spent part of the budget: it pushes and takes in (the
    claim's run reads r-2 afterwards), and the deadline read after the
    second take is the first one's (ORCH-1916; D6, T-FRESH). The round's
    table row ``orch-1916-the-take-renews-the-budget`` lays the renewal
    it guards."""
    ns = pair(tmp_path)
    first = claims.take(ns.origin, [("spec", claims.STANDING)],
                        run="r-1", workflow="spec")
    assert first["ok"] is True, first["error"]
    deadline_after_first = claims._budget_until
    assert deadline_after_first > time.monotonic()
    second = claims.take(ns.origin, [("spec", claims.STANDING)],
                         run="r-2", workflow="spec")
    assert second["ok"] is True, second["error"]
    assert claims.read(ns.origin, claims.STANDING, "spec")["run"] == "r-2"
    # the take never moves the deadline: spent is spent, and a take begun
    # later runs on what the first take's start left
    assert claims._budget_until == deadline_after_first
