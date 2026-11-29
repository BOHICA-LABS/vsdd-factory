"""The frozen states the artifacts-rule tests build on (plan artifacts-rule
2, "Test support"): the real stores, driven the way
``tests/unit/test_records_locks_pred.py`` drives them, on
``tests.unit.state_fixtures`` projects. ``amending``, ``accept``, ``prove``,
``deliver`` and ``close_cycle`` each make one lock fact true; the frozen
spec files themselves are planted with ``fx.spec_file``, which commits, so
``validate``'s git reads have a base."""

from __future__ import annotations

from pathlib import Path

import tests.unit.state_fixtures as fx

SESSION = "sess-artifacts"


def amending(root, *, session: str = SESSION) -> dict:
    """A live amendment run: the specification set is unlocked while its
    entry is fresh (the predicate reads the run's lock entry)."""
    from vsdd.state import locks

    return locks.run_begin(
        root,
        scope=locks.lock_scope(root),
        workflow="feature",
        subject="R-1",
        session=session,
        cycle=fx.CYCLE,
        amendment=True,
    )


def accept(root, ident: str = "ADR-001", *, cycle: str = fx.CYCLE) -> None:
    """Re-approve the specification with ``ident`` among the accepted
    records, freezing the decision record."""
    previous = _accepted(root)
    fx.approve_spec(root, cycle, accepted=sorted(previous | {ident}))


def _accepted(root) -> set[str]:
    from vsdd.state import decisions

    return set(decisions.accepted_records(root))


def prove(root, ident: str = "VP-001", *, cycle: str = fx.CYCLE) -> None:
    """Add ``ident`` to the cycle's verify closure ``proven`` list."""
    from vsdd.state import cycles
    from vsdd.state.decisions import PROVEN_KEY

    def mutate(record):
        proven = list(record.get(PROVEN_KEY, []))
        if ident not in proven:
            proven.append(ident)
        record[PROVEN_KEY] = proven

    cycles.closure_update(root, cycle, "verify", "", mutate)


def deliver(root, story: str = "S-7.01", *, cycle: str = fx.CYCLE) -> None:
    """Give the story closure its ``delivery.merged_sha``: the story is
    done."""
    from vsdd.state import cycles

    def mutate(record):
        record["delivery"] = {"state": "merged", "merged_sha": "0123456789abcdef"}

    cycles.closure_update(root, cycle, "story", story, mutate)


def close_cycle(root, cycle: str = fx.CYCLE) -> None:
    """Mark the cycle closed, so no cycle is open."""
    from vsdd.state import cycles

    record = cycles.cycle_read(root, cycle)
    record["closed"] = "2026-11-25T00:00:00Z"
    cycles.cycle_write(root, record)


def frozen_states(root) -> None:
    """Every frozen fixture of the lock tests, planted and committed, all
    registry-clean under `vsdd validate`'s whole-tree check: the accepted
    ADR (yet to be accepted), the proven property (yet to be proven), the
    done story (yet to be delivered) and their plain twins, with the
    reference chain (subsystem, capability, contract) and the two guidance
    files the specification classes hold."""
    from tests.unit.test_catalogue_validate import SAMPLES

    planted = {
        rel: body
        for kind, (rel, body) in SAMPLES.items()
        if kind in (
            "domain-spec",
            "subsystem",
            "contract",
            "story",
            "adr",
            "verification-property",
            "prd",
            "project-conventions",
            "review-rules",
        )
        and isinstance(body, str)
    }
    adr_rel, adr_body = SAMPLES["adr"]
    adr_two = adr_body.replace("id: \"ADR-001\"", "id: \"ADR-002\"").replace(
        "title: One service", "title: Two services"
    )
    planted[".factory/specs/architecture/decisions/ADR-002.md"] = adr_two
    story_rel, story_body = SAMPLES["story"]
    planted[".factory/stories/E-9/S-9.02.md"] = story_body.replace(
        'id: "S-7.01"', 'id: "S-9.02"'
    ).replace("title: Ingest one", "title: Open one")
    for rel, body in planted.items():
        fx.spec_file(root, rel, body)


def project_with_spec(tmp_path) -> Path:
    """A project whose specification is approved over the planted files, with
    the cycle still open."""
    root = fx.make_project(tmp_path)
    frozen_states(root)
    fx.approve_spec(root, accepted=())
    deliver(root)
    prove(root)
    accept(root)
    return root
