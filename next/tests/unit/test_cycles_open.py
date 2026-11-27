"""T1 to T3: ``cycle_open``'s table, D4's classes by hand, CL-R2's one
predicate (the widen plan's section 7). A refusal test first shows the same
input accepted. ``state_fixtures.make_project`` starts with product-1 open,
so every open here that is not the product's own rides the hotfix class."""

from __future__ import annotations

import pytest

from .state_fixtures import CYCLE, make_project
from .test_cycles_support import run_in_second_process
from vsdd.state import cycles, decisions, requests
from vsdd.state.store import StoreRefused, write_record


def test_t1_cycle_open_table(tmp_path, monkeypatch):
    root = make_project(tmp_path)

    # 5.1's ids refuse bad_cycle_id. A well-formed id is accepted first: the
    # same open without the bad characters happens at the end of this test.
    assert cycles.CYCLE_ID_RE.fullmatch("a" * 40)
    request = requests.request_new(root, title="A fix", body="Fix it.")
    for bad in ("../x", "_standing", "A1", "a", "a" * 41, "a b", "éclair", "*star", "a..b"):
        with pytest.raises(StoreRefused) as exc:
            cycles.cycle_open(root, kind="hotfix", title="F", request=request["id"], id=bad)
        assert exc.value.code == "bad_cycle_id"

    # cycle_next_id: one above the highest directory so named.
    assert cycles.cycle_next_id(root, "hotfix") == "hotfix-1"
    assert cycles.cycle_next_id(root, "feature") == "feature-1"

    # The opened record: all seven fields, the request active with the cycle.
    record = cycles.cycle_open(root, kind="hotfix", title="Hotfix", request=request["id"])
    assert record["id"] == "hotfix-1"
    assert record["route"] == ""
    assert set(record) == {
        "id", "kind", "title", "route", "opened", "baseline", "request",
    }
    attached = requests.request_read(root, request["id"])
    assert attached["status"] == "active"
    assert attached["cycle"] == "hotfix-1"
    assert cycles.cycle_next_id(root, "hotfix") == "hotfix-2"

    # 5.2 row 1 finished both ways: a kill after write 1 leaves an open
    # cycle and a queued request; opening again with the same arguments
    # returns the stored record and activates the request.
    second = requests.request_new(root, title="Second", body="Again.")
    cycles.cycle_write(
        root,
        {
            "id": "hotfix-2", "kind": "hotfix", "title": "Hotfix", "route": "",
            "opened": "2026-11-26T00:00:01Z", "baseline": "", "request": second["id"],
        },
    )
    repaired = cycles.cycle_open(
        root, kind="hotfix", title="Hotfix", request=second["id"], id="hotfix-2"
    )
    assert repaired["id"] == "hotfix-2"
    assert requests.request_read(root, second["id"])["status"] == "active"

    # A second process re-opening the open cycle returns the stored record;
    # no second cycle appears.
    code = (
        f"record = cycles.cycle_read(root, 'hotfix-2')\n"
        "assert record['id'] == 'hotfix-2'\n"
        "opened = cycles.cycle_open(root, kind='hotfix', title='Hotfix',\n"
        f"                           request={second['id']!r}, id='hotfix-2')\n"
        "print(opened['id'])\n"
        "print(len(list((root / '.factory' / 'cycles').iterdir())))\n"
    )
    # The second process opened no second cycle: the cycle count it prints
    # is compared with the count taken before it ran (WR-cycles-10).
    expected_count = len([entry for entry in (root / ".factory" / "cycles").iterdir()])
    returncode, output = run_in_second_process(root, code)
    assert returncode == 0, output
    assert "hotfix-2" in output
    assert output.strip().splitlines()[-1] == str(expected_count), output


def test_t2_d4_classes(tmp_path):
    root = make_project(tmp_path)
    # The fixture's product-1 is closed, so the class test starts from none.
    cycles.cycle_close(root, CYCLE, version="0.1.0")
    request = requests.request_new(root, title="A change", body="Change.")

    # None open of a class: product opens with a brief; a product with a CR
    # and a feature with a brief are refused bad_request.
    product = cycles.cycle_open(root, kind="product", title="P", request="brief")
    assert product["id"] == "product-2"  # product-1 exists, closed
    assert product["request"] == "brief"
    assert product["route"] == "standard"
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_open(root, kind="feature", title="F", request="brief")
    assert exc.value.code == "bad_request"
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_open(root, kind="product", title="P", request=request["id"])
    assert exc.value.code == "bad_request"

    # Product open: feature refused (same class), hotfix opens.
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_open(root, kind="feature", title="F", request=request["id"])
    assert exc.value.code == "cycle_already_open"
    hotfix = cycles.cycle_open(root, kind="hotfix", title="H", request=request["id"])
    assert hotfix["kind"] == "hotfix"

    # Both open: both refused.
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_open(
            root, kind="feature", title="F",
            request=requests.request_new(root, title="f", body="f")["id"],
        )
    assert exc.value.code == "cycle_already_open"
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_open(
            root, kind="hotfix", title="H2",
            request=requests.request_new(root, title="h2", body="h2")["id"],
        )
    assert exc.value.code == "cycle_already_open"

    # Product closed, hotfix open: product opens, hotfix refused.
    cycles.cycle_close(root, product["id"], version="0.1.0")
    again = cycles.cycle_open(root, kind="product", title="P2", request="brief")
    assert again["id"] == "product-3"
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_open(
            root, kind="hotfix", title="H3",
            request=requests.request_new(root, title="h3", body="h3")["id"],
        )
    assert exc.value.code == "cycle_already_open"

    # D4's request rule across cycles: a request active in one cycle is
    # refused for another; the cycle's own named request re-opens it.
    theirs = requests.request_new(root, title="attached", body="attached")
    requests.request_set(root, theirs["id"], status="active", cycle=hotfix["id"])
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_open(root, kind="product", title="PX", request=theirs["id"], id="prod-x")
    assert exc.value.code == "bad_request"
    # The cycle half of D4's request rule, beside the product brief rule: a
    # feature whose CR is active in another cycle is refused bad_request too
    # — the class clash would refuse later, but the request rule fires first
    # (WR-cycles-10). The accepted same shape is the re-open below.
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_open(root, kind="feature", title="FX", request=theirs["id"], id="feat-x")
    assert exc.value.code == "bad_request"
    repaired = cycles.cycle_open(
        root, kind="hotfix", title="H", request=request["id"], id=hotfix["id"]
    )
    assert repaired["id"] == hotfix["id"]

    # A closed cycle's id is never reused; the accepted same shape opens.
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_open(root, kind="product", title="P", request="brief", id="product-1")
    assert exc.value.code == "cycle_exists"
    cycles.cycle_close(root, again["id"], version="0.1.1")
    third = cycles.cycle_open(root, kind="product", title="P3", request="brief", id="prod-three")
    assert third["id"] == "prod-three"


def test_t3_own_spec_status_cl_r2(tmp_path):
    from .state_fixtures import spec_file
    from vsdd.state import digests

    root = make_project(tmp_path)
    assert cycles.own_spec_status(root, CYCLE) == ""

    # The same input accepted: an own spec decision, opened with the digest
    # of the specification set as it stands.
    decisions.decision_open(
        root, cycle=CYCLE, kind="spec", packet="The spec.",
        digest=digests.spec_digest(root)[0], files=digests.spec_digest(root)[1],
    )
    assert cycles.own_spec_status(root, CYCLE) == "open"
    spec = root / ".factory" / "cycles" / CYCLE / "decisions" / "spec.json"
    _force_status(root, spec, "approved")
    assert cycles.own_spec_status(root, CYCLE) == "approved"
    # After a contract is edited the digest no longer matches: stale.
    spec_file(root, "specs/product/contract.md", "# Changed\n")
    assert cycles.own_spec_status(root, CYCLE) == "stale"

    decisions.decision_open(
        root, cycle=CYCLE, kind="spec", packet="Again.", digest=digests.spec_digest(root)[0]
    )
    _force_status(root, spec, "revise")
    assert cycles.own_spec_status(root, CYCLE) == "revise"

    # An approval in a closed cycle, and one in _standing, is nobody else's:
    # a cycle with no own spec decision reads "".
    spec_file(root, "specs/product/other.md", "# Other\n")
    decisions.decision_open(
        root, cycle="_standing", kind="spec", packet="Standing.",
        digest=digests.spec_digest(root)[0], files=digests.spec_digest(root)[1],
    )
    fresh = "fresh-cycle"
    fresh_record = {
        "id": fresh, "kind": "product", "title": "Fresh", "route": "standard",
        "opened": "2026-11-26T00:00:00Z", "baseline": "", "request": "brief",
    }
    cycles.cycle_write(root, dict(fresh_record))
    assert cycles.own_spec_status(root, fresh) == ""

    # The closed-cycle case: a cycle of the product class closed with its own
    # spec decision aboard is nobody else's either. CYCLE closes as a record;
    # its own status still reads, and the fresh cycle still reads "".
    closed = cycles.cycle_read(root, CYCLE)
    cycles.cycle_write(root, {**closed, "closed": "2026-11-26T13:00:00Z",
                              "version": "0.1.0", "archive_commit": "0" * 40})
    assert cycles.own_spec_status(root, CYCLE) == "revise"
    assert cycles.own_spec_status(root, fresh) == ""


def _force_status(root, path, status: str) -> None:
    import json

    record = json.loads(path.read_text(encoding="utf-8"))
    record["status"] = status
    write_record(path, record, cap=4_000, schema="decision-record")
    import subprocess

    subprocess.run(["git", "-C", str(root / ".factory"), "add", "-A"], check=True)
    subprocess.run(
        [
            "git", "-C", str(root / ".factory"),
            "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
            "commit", "-qm", "factory: spec status",
        ],
        check=True,
    )
