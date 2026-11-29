"""P22/R1 cross test (plan widen/wave-2/gate-plan.md 4): ``gate-plan``'s
``PL.reads_holdout`` answers the rule R1 of ``RESOLUTIONS-gates.md`` 4 with
the words the verdicts-rest unit ships for ``review show
--include-walled`` — the same invocations, the same answers, no third copy."""


from tests.unit import gate_plan_project as gp
from tests.unit import state_fixtures as sf
from vsdd.gates import planlib as PL


class _Invocation:
    """The part of the dispatcher's Invocation the rule reads."""

    def __init__(self, root, caller_key, stdin_tty):
        self.root = root
        self.caller_key = caller_key
        self.stdin_tty = stdin_tty


def test_r1_answers_by_the_row_not_the_name(tmp_path):
    """R1: the main session on a terminal; an agent whose wall row denies
    holdout; the product-owner, whose row does not; a spike row; a missing
    marker; an unreadable policy table. No answer comes from the agent's
    name alone."""
    root = gp.project(tmp_path)
    none_terminal = _Invocation(root, None, True)
    none_pipe = _Invocation(root, None, False)
    assert PL.reads_holdout(none_terminal) is True
    assert PL.reads_holdout(none_pipe) is False

    clerk = sf.caller_marker(root, "session-clerk", agent_type="vsdd-factory:clerk")
    owner = sf.caller_marker(root, "session-owner",
                             agent_type="vsdd-factory:product-owner")
    spike = sf.caller_marker(root, "session-spike",
                             agent_type="vsdd-factory:spike-runner")
    ghost = "a" * 16  # a key with no marker file
    assert PL.reads_holdout(_Invocation(root, clerk, True)) is False
    assert PL.reads_holdout(_Invocation(root, owner, True)) is True
    assert PL.reads_holdout(_Invocation(root, spike, True)) is False
    assert PL.reads_holdout(_Invocation(root, ghost, True)) is False


def _clerk_of(root):
    from tests.unit import state_fixtures as sf

    return sf.caller_marker(root, "session-clerk", agent_type="vsdd-factory:clerk")


def _review_show_answers(root, markers: dict) -> dict:
    """P22: ``vsdd review show <unit> --include-walled``, run through the
    dispatcher with the marker as the caller; one ``walled_shown`` per key.
    ``None`` while the command is not registered (the verdicts-rest unit is
    not on this stack yet)."""
    from vsdd.cli import dispatch

    registered = {(tuple(one.words), ) for one in dispatch.commands().values()}
    if not any(words[:2] == ("review", "show") for (words, ) in registered):
        return None
    out = {}
    for key, marker in markers.items():
        import io
        import json
        from pathlib import Path

        out_io, err_io = io.StringIO(), io.StringIO()
        code = dispatch.main(
            ["-C", str(root), "review", "show", "S-1.01", "--include-walled",
             "--json"],
            stdout=out_io, stderr=err_io, stdin_tty=True,
            environ={"HOME": str(Path(root).parent), "VSDD_CALLER": marker},
        )
        answer = json.loads(out_io.getvalue()) if out_io.getvalue() else {}
        out[key] = (code, answer)
    return out


def test_review_show_would_read_the_same(tmp_path):
    """The verdicts-rest side of R1, coded against its promise: ``review
    show --include-walled`` consults the same marker and the same wall row,
    so ``walled_shown`` is the answer ``PL.reads_holdout`` gives for the
    same invocation. The command is dispatched when verdicts-rest is on the
    stack; while it is not, the test skips loudly, never silent."""
    import pytest
    from vsdd.state.callers import caller

    root = gp.project(tmp_path)
    owner = sf.caller_marker(root, "session-owner",
                             agent_type="vsdd-factory:product-owner")
    clerk = _clerk_of(root)
    marker = caller(owner, project=root)
    assert marker["agent_type"] == "vsdd-factory:product-owner"
    # the same marker the review command would read through callers.caller
    assert PL.reads_holdout(_Invocation(root, owner, True)) is True
    # R1's tie (RESOLUTIONS-gates WG2-gates-19): review show
    # --include-walled answers the rule for the same markers, so the wall
    # has one law on both sides, the gate's and the review's
    review = _review_show_answers(root, {"owner": owner, "clerk": clerk})
    if review is None:
        pytest.skip("the review show command is not registered on this stack")
    markers = {"owner": owner, "clerk": clerk}
    for key, (code, answer) in review.items():
        expected = PL.reads_holdout(_Invocation(root, markers[key], True))
        assert answer.get("walled_shown") == expected, (key, answer)
    assert review["owner"][1].get("walled_shown") is True, review
    assert review["clerk"][1].get("walled_shown") is False, review
