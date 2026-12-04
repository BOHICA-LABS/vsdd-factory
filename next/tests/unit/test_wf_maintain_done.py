"""The maintain frame's ``done`` (plan widen/wave-4/wf-maintain.md 3.4,
5.2): a run another session killed still lends its done stages to the run
that takes over, ended or not — and a run its own checkpoint closed lends
the next survey nothing (WR-wf-maintain-C2-1: the repair by the run's id,
the closure's ``closed_runs``), the list bounded to the runs since the
previous close's stamp (widen-wf-maintain-r3-C1-1: ``closed_since``, one
predicate at the write and at the read, so the capped record cannot climb
past its cap on the back of old ids)."""

from __future__ import annotations

from tests.unit import wf_maintain_project as wfmp


def _sweep_record(root, run: str, name: str) -> dict:
    """One done sweep-data record of the run, stored like the script's step
    is (the seam's shape): the identity the store requires, sweep data the
    close rule reads."""
    return {
        "step": {"run": run, "workflow": "maintain", "name": name,
                 "attempt": 1, "subject": "", "method": name},
        "status": "done",
        "summary": "",
        "head": wfmp.head_of(root),
        "artifacts": [],
        "gates": [],
        "data": {"sweep": name, "findings": [], "fixable": []},
    }


def test_a_closed_run_does_not_sweep_again(tmp_path):
    """Two runs in the standing cycle: the first closed with a done
    docs-drift record; the second survey's ``done`` is empty. The closing
    checkpoint wrote the run into the closure's ``closed_runs``
    (WR-wf-maintain-C2-1), so ``done.stages`` reads its records no more."""
    root = wfmp.make(tmp_path, product_cycle=False)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    first = data["run_id"]

    from vsdd.state.steps import store_step

    stored = store_step(root, _sweep_record(root, first, "docs-drift"), "clerk",
                        wfmp.head_of(root))
    assert stored.get("status", "done") == "done", stored

    code, data, err = wfmp.checkpoint(root, first)
    assert code == 0, err
    assert data.get("status") == "done", data

    # The second run: the closed run's sweeps are due again.
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert data["done"] == [], data["done"]
    assert data["run_id"] != first


def test_a_killed_run_still_lends_its_done(tmp_path):
    """An earlier run that has not ended — another session's killed run —
    lends its done stages, so the run that takes over skips them (5.2)."""
    root = wfmp.make(tmp_path, product_cycle=False)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    cycle = data["cycle"]

    from vsdd.state.runs import run_open
    from vsdd.state.steps import store_step

    # The killed run of another session: live, with a done sweep record.
    killed = run_open(root, workflow="maintain", cycle=cycle,
                      session="sess-another", subject="", request="")
    store_step(root, _sweep_record(root, killed["id"], "docs-drift"), "clerk",
               wfmp.head_of(root))

    # Our run: the other session's live run is not ended, its work stands.
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert data["run_id"] != killed["id"], data["run_id"]
    assert "docs-drift" in data["done"], data["done"]


def test_a_taken_over_run_still_lends_its_done(tmp_path):
    """A killed run that the takeover ended before the next survey measures
    keeps lending its done stages across a closed predecessor's closure
    (WR-wf-maintain-C1-1): the first run closed its cycle's closure, the
    second was killed with a done docs-drift record and ended by the
    takeover, and the third survey's ``done`` carries docs-drift."""
    root = wfmp.make(tmp_path, product_cycle=False)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    cycle = data["cycle"]
    first = data["run_id"]

    from vsdd.state.runs import run_end, run_open
    from vsdd.state.steps import store_step

    store_step(root, _sweep_record(root, first, "docs-drift"), "clerk",
               wfmp.head_of(root))
    code, data, err = wfmp.checkpoint(root, first)
    assert code == 0, err
    assert data.get("status") == "done", data

    # The killed run of another session: opened after the close, with a
    # done sweep record, ended by the takeover before the next survey.
    killed = run_open(root, workflow="maintain", cycle=cycle,
                      session="sess-another", subject="", request="")
    store_step(root, _sweep_record(root, killed["id"], "docs-drift"), "clerk",
               wfmp.head_of(root))
    ended = run_end(root, killed["id"], reason="stale takeover")
    assert ended and ended.get("ended", ""), ended

    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert data["run_id"] != killed["id"], data["run_id"]
    assert "docs-drift" in data["done"], data["done"]


def test_the_close_writes_each_run_id_once(tmp_path):
    """The closing checkpoint's ``closed_runs``: the ids of the cycle's
    runs, the closing run among them, each once and in the order they were
    added; the row called again — a second checkpoint of one run — adds
    nothing (WR-wf-maintain-C2-1)."""
    root = wfmp.make(tmp_path, product_cycle=False)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    cycle = data["cycle"]
    first = data["run_id"]

    from vsdd.state.cycles import closure_read
    from vsdd.state.steps import store_step

    store_step(root, _sweep_record(root, first, "docs-drift"), "clerk",
               wfmp.head_of(root))
    code, data, err = wfmp.checkpoint(root, first)
    assert code == 0, err
    assert data.get("status") == "done", data

    closure = closure_read(root, cycle, "maintain", "")
    assert closure.get("closed_runs") == [first], closure.get("closed_runs")
    assert closure.get("closed_since") == closure.get("closed"), closure

    # A second checkpoint of the closed run answers from the closures and
    # adds nothing twice: the first close's stamp holds, and the list is
    # rewritten to the runs of the cycle since that stamp — which can only
    # be the closing run's own id (kept when it started in the close's own
    # second) or nothing, the stamp clause covering it either way.
    code, data, err = wfmp.checkpoint(root, first)
    assert code == 0, err
    again = closure_read(root, cycle, "maintain", "")
    assert again.get("closed_runs") in ([first], []), again.get("closed_runs")
    assert again.get("closed_since") == again.get("closed"), again

    # The row run again — the second close the ended run cannot make — adds
    # nothing twice.
    from types import SimpleNamespace

    from vsdd.state.surveys import FRAMES
    from vsdd.state.surveys.row_maintain import close_runs

    close_runs(SimpleNamespace(
        root=root, frame=FRAMES["maintain"], cycle=cycle, subject="",
        run_id=first, closed=True))
    assert closure_read(root, cycle, "maintain", "").get("closed_runs") \
        in ([first], [])

    # The closing run's own read: its id is in closed_runs and the current
    # run is excepted from the membership, so its stages still read as done
    # for itself.
    from vsdd.state.surveys.done import stages as done_stages

    measured = done_stages(root, FRAMES["maintain"], cycle, "", run=first)
    assert "docs-drift" in measured["done"], measured


def test_two_closes_then_a_fresh_survey_sweeps_anew(tmp_path):
    """Three runs in the standing cycle: two closes, and the next survey
    answers ``done`` empty while both closed ids stand in ``closed_runs``
    each once (WR-wf-maintain-C2-1)."""
    root = wfmp.make(tmp_path, product_cycle=False)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    cycle = data["cycle"]
    first = data["run_id"]

    from vsdd.state.cycles import closure_read
    from vsdd.state.steps import store_step

    store_step(root, _sweep_record(root, first, "docs-drift"), "clerk",
               wfmp.head_of(root))
    code, data, err = wfmp.checkpoint(root, first)
    assert code == 0, err
    assert data.get("status") == "done", data
    assert closure_read(root, cycle, "maintain", "")["closed_runs"] == [first]

    # The second run sweeps anew and closes in its turn.
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert data["done"] == [], data["done"]
    second = data["run_id"]
    store_step(root, _sweep_record(root, second, "docs-drift"), "clerk",
               wfmp.head_of(root))
    code, data, err = wfmp.checkpoint(root, second)
    assert code == 0, err
    assert data.get("status") == "done", data
    closure = closure_read(root, cycle, "maintain", "")
    # The second close rewrote the list to the runs since the first close's
    # stamp: the second run always, the first only when it started in the
    # close's own second — else the stamp clause covers it (the bound of
    # widen-wf-maintain-r3-C1-1), so the third survey sweeps anew whichever
    # shape the list took.
    closed_runs = closure["closed_runs"]
    assert second in closed_runs and len(closed_runs) == len(set(closed_runs)), closed_runs
    assert set(closed_runs) <= {first, second}, closed_runs
    assert closure["closed_since"] == closure["closed"], closure

    # The third survey: both closed runs lend nothing.
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert data["done"] == [], data["done"]
    assert data["run_id"] not in closure["closed_runs"]


def test_a_closure_without_closed_runs_lends_as_before(tmp_path):
    """A closed closure that carries no ``closed_runs`` — every record
    written before the key existed — lends its closed runs' done stages as
    before, and so does a closure that reads open again with the key left,
    the reopen a revise makes (WR-wf-maintain-C2-1); the story frame's
    closures are the survey-build lender's, held besides by
    tests/unit/test_survey_plan_done.py::test_t5_records_of_a_dead_earlier_run_count.
    The neither-key case is closed when it is measured
    (widen-wf-maintain-r3-C1-2)."""
    root = wfmp.make(tmp_path, product_cycle=False)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    cycle = data["cycle"]
    first = data["run_id"]

    from vsdd.state.cycles import closure_update
    from vsdd.state.steps import store_step

    store_step(root, _sweep_record(root, first, "docs-drift"), "clerk",
               wfmp.head_of(root))
    code, data, err = wfmp.checkpoint(root, first)
    assert code == 0, err

    # A closure a revise reopens reads open again, the key left as the close
    # wrote it: while it stands open the closed runs lend as before — only a
    # closed closure prunes them.
    def reopen(record: dict) -> None:
        record["state"] = "open"

    closure_update(root, cycle, "maintain", "", reopen)
    assert _read(root, cycle).get("closed_runs") == [first]
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert "docs-drift" in data["done"], data["done"]

    # The closure as a record written before this round stands: closed, the
    # keys absent. The checkpoint closes it again — a revise's reopen ends
    # when the run closes once more — and the mutate drops both keys, so the
    # neither-key shape is what the lender reads (widen-wf-maintain-r3-C1-2:
    # until this half closed the closure again, no test reached it).
    def forget_closed_runs(record: dict) -> None:
        record["state"] = "closed"
        record.pop("closed_runs", None)
        record.pop("closed_since", None)

    closure_update(root, cycle, "maintain", "", forget_closed_runs)
    forgotten = _read(root, cycle)
    assert forgotten.get("state") == "closed", forgotten
    assert "closed_runs" not in forgotten, forgotten
    assert "closed_since" not in forgotten, forgotten

    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert "docs-drift" in data["done"], data["done"]


def test_seeded_closed_runs_stay_under_the_cap(tmp_path):
    """A closure whose ``closed_runs`` stands within one id line of
    CLOSURE_CAP — a project after hundreds of maintain runs
    (widen-wf-maintain-r3-C1-1): the next survey, sweep and close answer
    ``done``, the record comes back out from under the cap, and the survey
    after the close answers ``done`` empty. The close writes the runs listed
    since ``closed_since`` afresh; the unbounded append it replaces pushed
    the capped record past its cap, ``over_cap``."""
    root = wfmp.make(tmp_path, product_cycle=False)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    cycle = data["cycle"]
    first = data["run_id"]

    from vsdd.state.cycles import CLOSURE_CAP, closure_read, closure_update
    from vsdd.state.cycles import closure_path
    from vsdd.state.steps import store_step

    store_step(root, _sweep_record(root, first, "docs-drift"), "clerk",
               wfmp.head_of(root))
    code, data, err = wfmp.checkpoint(root, first)
    assert code == 0, err
    assert data.get("status") == "done", data

    # The seed: the closing run's id and as many ids of the runs that went
    # before as the record admits, then the last id widened so the record
    # sits within one id line of the cap — the state of a project the
    # unbounded list grew to the edge.
    def seed(record: dict) -> None:
        if str(record.get("state", "")) != "closed":
            return
        record["closed_runs"] = [first] + [f"s{n:07d}" for n in range(699)]

    closure_update(root, cycle, "maintain", "", seed)
    path = closure_path(root, cycle, "maintain", "")
    size = path.stat().st_size

    wide = CLOSURE_CAP - 5 - size  # the last id's width: the file at cap - 13
    assert wide > 8, (wide, size)

    def pad(record: dict) -> None:
        record["closed_runs"][-1] = "s" * wide

    closure_update(root, cycle, "maintain", "", pad)
    size = path.stat().st_size
    assert CLOSURE_CAP - 26 < size <= CLOSURE_CAP - 13, size

    # One more survey, sweep and close: the close answers done and the
    # record comes back out from under the cap.
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert data["done"] == [], data["done"]
    second = data["run_id"]

    store_step(root, _sweep_record(root, second, "docs-drift"), "clerk",
               wfmp.head_of(root))
    code, data, err = wfmp.checkpoint(root, second)
    assert code == 0, err
    assert data.get("status") == "done", data

    closure = closure_read(root, cycle, "maintain", "")
    assert path.stat().st_size < CLOSURE_CAP, path.stat().st_size
    closed_runs = closure["closed_runs"]
    assert second in closed_runs, closed_runs
    assert len(closed_runs) == len(set(closed_runs)), closed_runs
    assert set(closed_runs) <= {first, second}, closed_runs

    # The survey after the close: both closed runs lend nothing.
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert data["done"] == [], data["done"]
    assert data["run_id"] not in closed_runs


def test_the_close_writes_only_the_runs_since_the_last_close(tmp_path):
    """The close's bound at the write (widen-wf-maintain-r3-C1-1): a first
    close, then 650 ended maintain runs of the standing cycle opened with
    explicit stamps before that close's stamp — the ids the bound lets go —
    and one more survey, sweep and close. The close keeps the capped record
    under ``CLOSURE_CAP`` and the list within the runs since the last close;
    without the bound the old ids ride the list and the checkpoint refuses
    over the cap, which is the guard this test holds."""
    root = wfmp.make(tmp_path, product_cycle=False)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    cycle = data["cycle"]
    first = data["run_id"]

    from vsdd.state.cycles import CLOSURE_CAP, closure_path, closure_read
    from vsdd.state.runs import run_end, run_open
    from vsdd.state.steps import store_step

    store_step(root, _sweep_record(root, first, "docs-drift"), "clerk",
               wfmp.head_of(root))
    code, data, err = wfmp.checkpoint(root, first)
    assert code == 0, err
    assert data.get("status") == "done", data

    # The old runs: ended, of the standing cycle, opened with explicit
    # stamps one second apart from 2026-01-01 on — every start strictly
    # before the first close's stamp (today's), the runs the write's bound
    # drops from the list. No sleep, no patched clock: the stamps are in
    # the ``now`` arguments.
    for n in range(650):
        stamped = "%02d:%02d:%02dZ" % (n // 3600, n // 60 % 60, n % 60)
        older = run_open(root, workflow="maintain", cycle=cycle,
                         session=f"sess-seeded-{n:04d}", subject="", request="",
                         now="2026-01-01T" + stamped)
        ended = run_end(root, older["id"], now="2026-01-02T" + stamped)
        assert ended and ended.get("ended", ""), ended

    # One more survey, sweep and close.
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert data["done"] == [], data["done"]
    second = data["run_id"]

    store_step(root, _sweep_record(root, second, "docs-drift"), "clerk",
               wfmp.head_of(root))
    code, data, err = wfmp.checkpoint(root, second)
    assert code == 0, (data, err)
    assert data.get("status") == "done", data

    # The list holds the runs since the last close, not every run the store
    # ever listed, and the record stands under the cap.
    path = closure_path(root, cycle, "maintain", "")
    closure = closure_read(root, cycle, "maintain", "")
    assert path.stat().st_size < CLOSURE_CAP, path.stat().st_size
    closed_runs = closure["closed_runs"]
    assert len(closed_runs) == len(set(closed_runs)), closed_runs
    assert set(closed_runs) <= {first, second}, closed_runs

    # The survey after the close: the closed runs lend nothing.
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert data["done"] == [], data["done"]
    assert data["run_id"] not in closed_runs


def test_a_run_older_than_the_close_lends_nothing(tmp_path):
    """The bound at the read (widen-wf-maintain-r3-C1-1): after a close, a
    run opened with an explicit stamp before the close's ``closed_since`` —
    too old for the list the bound writes, so ``closed_runs`` lacks its id —
    and ended with a done docs-drift record. The read's ``closed_since``
    clause is what keeps its record from lending; dropped, the survey
    answers ``['docs-drift']`` again. Explicit stamps: no sleep, no
    patched clock, no race with the second hand."""
    root = wfmp.make(tmp_path, product_cycle=False)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    cycle = data["cycle"]
    first = data["run_id"]

    from vsdd.state.runs import run_end, run_open
    from vsdd.state.steps import store_step

    store_step(root, _sweep_record(root, first, "docs-drift"), "clerk",
               wfmp.head_of(root))
    code, data, err = wfmp.checkpoint(root, first)
    assert code == 0, err
    assert data.get("status") == "done", data

    # The run the write's bound let go: started 2026-01-01, before the
    # close's stamp, so the close's list cannot carry its id — the read
    # must skip it by ``closed_since``.
    older = run_open(root, workflow="maintain", cycle=cycle,
                     session="sess-older", subject="", request="",
                     now="2026-01-01T00:00:00Z")
    store_step(root, _sweep_record(root, older["id"], "docs-drift"), "clerk",
               wfmp.head_of(root))
    ended = run_end(root, older["id"], reason="stale takeover")
    assert ended and ended.get("ended", ""), ended

    closure = _read(root, cycle)
    assert older["id"] not in (closure.get("closed_runs") or []), closure

    # The next survey: the older run lends nothing.
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert data["done"] == [], data["done"]
    assert data["run_id"] != older["id"], data["run_id"]


def _read(root, cycle: str) -> dict:
    from vsdd.state.cycles import closure_read

    return closure_read(root, cycle, "maintain", "") or {}
