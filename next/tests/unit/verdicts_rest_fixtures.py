"""The test support of the verdicts-rest unit (plan widen wave-2
verdicts-rest.md 2): a caller marker that carries an agent type, a review
pass stored through the real ``store_step``, and the two stand-ins for the
source tables other units of the wave provide (N1, N2) — monkeypatched onto
the tables, never copied into product code. No record is written by hand.
"""

from __future__ import annotations

import importlib
import secrets
import sys

from . import state_fixtures

STUB_SOURCE = "tests.unit.verdicts_rest_fixtures"

#: The backing lists the stub sources read; ``use_rounds`` and ``use_items``
#: fill them for the run of one test.
STUBBED_ROUNDS: list = []
STUBBED_ITEMS: list = []


def agent_caller(root, agent_type: str) -> str:
    """One caller marker for ``agent_type``; returns the key a
    ``VSDD_CALLER`` carries (through ``hooks.caller.write_marker``)."""
    from vsdd.hooks.caller import write_marker

    class _Context:
        pass

    context = _Context()
    context.session_id = f"sess-{secrets.token_hex(4)}"
    context.agent_id = ""
    context.agent_type = agent_type
    context.cwd = str(root)
    key = secrets.token_hex(16)
    write_marker(context, key, root)
    return key


def store_pass(
    root,
    run_id: str,
    head: str,
    subject: str,
    *,
    workflow: str = "story",
    loop_: int = 1,
    pass_: int = 1,
    name: str | None = None,
    method: str = "review-story-diff",
    agent_type: str = "vsdd-factory:adversary",
    findings=None,
    checks=None,
    coverage=None,
    resolutions=None,
    gates=None,
    data=None,
):
    """One passing review (or fix) step, stored through the real
    ``store_step``. The data is the method's: review data for a review
    method, fix data — with the gate the gated fix kind needs — for a fix
    method; ``data`` overrides both."""
    from vsdd.state import steps as steps_store

    if data is None:
        if method.startswith("fix"):
            data = {"resolutions": list(resolutions or [])}
        else:
            data = {
                "reviewed_sha": head,
                "findings": findings or [],
                "claim_checks": checks or [],
                "coverage": coverage
                if coverage is not None
                else [{"item": "AC-1", "state": "checked", "note": ""}],
            }
    result = {
        "step": {
            "run": run_id,
            "workflow": workflow,
            "name": name or f"review-a-l{loop_}-p{pass_}",
            "subject": subject,
            "attempt": 1,
            "method": method,
            "loop": loop_,
            "pass": pass_,
        },
        "status": "done",
        "summary": "ok",
        "head": head,
        "data": data,
    }
    if gates is not None:
        result["gates"] = [
            dict(gate, ok=True, subject=subject, evidence="e", failures=[])
            for gate in gates
        ]
    return steps_store.store_step(root, result, agent_type, head)


def use_rounds(monkeypatch, rounds, workflow: str = "wave") -> None:
    """Stand the measured rounds in for ``workflow``'s source (N1): the
    :data:`vsdd.state.verdicts.ROUND_SOURCES` row reads the stub below.
    ``workflow`` may name the perimeter or one of its workflows — the table
    is keyed by the row's name."""
    import vsdd.state.verdicts as verdicts_module

    row = verdicts_module.WORKFLOW_PERIMETER.get(workflow, workflow)
    table = dict(verdicts_module.ROUND_SOURCES)
    table[row] = (STUB_SOURCE, "stub_review_rounds")
    monkeypatch.setattr(verdicts_module, "ROUND_SOURCES", table)
    STUBBED_ROUNDS[:] = list(rounds)


def use_items(monkeypatch, items, perimeter: str = "spec") -> None:
    """Stand the loop-1 items in for one perimeter's source (N2): the
    :data:`vsdd.state.verdicts.ITEM_SOURCES` row reads the stub below."""
    import vsdd.state.verdicts as verdicts_module

    rows = [row for row in verdicts_module.ITEM_SOURCES if row[0] != perimeter]
    rows.append((perimeter, STUB_SOURCE, "stub_items"))
    monkeypatch.setattr(verdicts_module, "ITEM_SOURCES", rows)
    STUBBED_ITEMS[:] = list(items)


def stub_review_rounds(project, subject):
    """The N1 stand-in: the rounds ``use_rounds`` last staged."""
    return list(STUBBED_ROUNDS)


def stub_items(project, workflow, subject):
    """The N2 stand-in: the items ``use_items`` last staged."""
    return list(STUBBED_ITEMS)


# --------------------------------------------------------------------------
# The counterpart pair: a promise's provider measured present or absent, on
# any tree (STACK-verdicts-rest-1). Modelled on the pair the gate-plan tests
# carry (tests/unit/gate_plan_project.py) and never imported from it.


def provider(name: str) -> bool:
    """Whether a promise's provider is on the tree (STACK-verdicts-rest-1):
    ``importlib.util.find_spec`` for a module name, the parent module's
    attribute for an attribute name like ``vsdd.gates.gate_spec.items``. The
    name is the full dotted path. A test that measures a promise the tree may
    or may not hold branches on this and asserts the row in full when it is;
    read it outside any :func:`make_absent` span."""
    parent, _, leaf = name.rpartition(".")
    try:
        if importlib.util.find_spec(name) is not None:
            return True
    except ImportError:
        # a parent that is a plain module, no ``__path__``, lands here: the
        # name can only be that module's attribute, checked below
        pass
    except ValueError:
        return False
    if not parent:
        return False
    try:
        holder = importlib.import_module(parent)
    except ImportError:
        return False
    return hasattr(holder, leaf)


def make_absent(monkeypatch, name: str) -> None:
    """A promise's provider made absent for an in-process measurement, on any
    tree (STACK-verdicts-rest-1): a real module name is hidden behind a
    ``None`` sentinel in ``sys.modules`` and dropped from its parent package
    (a from-import reads the parent's attribute before it looks in
    ``sys.modules``), so every import of it raises ``ImportError``, the
    absent path — and a real attribute is dropped from its module, the failed
    read the code answers as an absent source. The name is the full dotted
    path, module or attribute. Only that one name is patched, and
    ``monkeypatch`` puts back exactly what was there. A provider that is
    already absent patches nothing, so the same call stands below and above
    its landing."""
    parent, _, leaf = name.rpartition(".")
    if name in sys.modules:
        is_module = True  # a cached entry: the module, ours to mask
    else:
        try:
            is_module = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError):
            is_module = False
    if is_module:
        # the leaf is masked whether or not an earlier import put it in
        # ``sys.modules`` — and with it every cached name under it, so no
        # import path reaches the provider
        keys = {name} | {key for key in sys.modules
                         if key.startswith(name + ".")}
        for key in keys:
            monkeypatch.setitem(sys.modules, key, None)
        # a from-import reads the parent's attribute before it looks in
        # ``sys.modules``, and any earlier import set that attribute: it goes
        # too, or ``from <parent> import <leaf>`` would still return the real
        # module. ``raising=False``: the parent may not be imported at all.
        if parent:
            holder = sys.modules.get(parent)
            if holder is not None:
                monkeypatch.delattr(holder, leaf, raising=False)
        return
    if not parent:
        return
    try:
        holder = importlib.import_module(parent)
    except ImportError:
        return  # no provider anywhere: the absent path is the tree's state
    if hasattr(holder, leaf):
        monkeypatch.delattr(holder, leaf)


__all__ = [
    "agent_caller",
    "store_pass",
    "use_rounds",
    "use_items",
    "stub_review_rounds",
    "stub_items",
    "provider",
    "make_absent",
    "state_fixtures",
]
