"""ORCH-2307 (co-final-product-463): at a fast route's own gap the way out
is said in the order that works — words alone.

Behind the frame's own spec-gap descope (and behind the landed
blocked.feature twin), a request filed again before the next bare survey is
queued behind the open cycle, and the queue's sentence named
``/vsdd-factory:feature CR-<n>``, which typed as printed answered the same
sentence again (measured on the base 551197c3 through the kept plays of the
co-final-product-441 report, 2026-12-10: four worlds, four repetitions). The
cure is words alone: in the window ``state.cycles.feature_survey_pending``
names, the queue's sentence names the bare command first — typed as printed
it closes the cycle with no release and names the request — and the
request's command behind it; the refusal of amend and the packet's descope
line say the same order and no line says ``at once`` of a request filed
before the cycle is closed; the decide page says the order where it names
the way out. No exit status, queued state, record, gate or survey answer
moves: outside the window every answer of the queue is the base's byte for
byte, and with a story of the cycle merged the sentence is the base's.

Standard library only, plus the shipped package.
"""

import pytest

from .survey_plan_project import encode
from .test_fix_feature_dead_end import (
    _block,
    _cli,
    _person_cli,
    _survey,
    _world,
)
from .test_co_final_product_441_round import _gap
from .test_fix_frame_descope_pr import _pr_world

QUEUE_OLD = ("queued: CR-002 starts when cycle feature-1 closes: "
             "/vsdd-factory:feature CR-002")
QUEUE_NEW = ("queued: CR-002 starts when cycle feature-1 closes: "
             "/vsdd-factory:feature; then /vsdd-factory:feature CR-002")


def _descoped(tmp_path, which, route, *, name=""):
    """The descoped world of the landed builders: the frame's own decision
    opened the way the frame machine opens it (``spec-gap.feature``) or the
    landed twin (``blocked.feature``), settled ``descope`` by the person's
    ``vsdd decide`` — exit 0, the decision stored ``rejected``."""
    root, cid = _world(tmp_path, route, name=name or f"{which}-{route}")
    if which == "spec-gap":
        _gap(root, cid)
    else:
        _block(root, cid)
    code, data, err = _person_cli(root, "decide", f"{which}.feature@{cid}",
                                  "descope")
    assert code == 0, (which, route, data, err)
    return root, cid


@pytest.mark.parametrize("which", ["spec-gap", "blocked"])
@pytest.mark.parametrize("route", ["trivial", "bugfix"])
def test_the_queued_sentence_names_the_bare_command_first(tmp_path, which,
                                                          route):
    """In the window, the queue's sentence names the bare command FIRST and
    the request's command behind it, in one sentence: each command typed as
    printed, in the order printed, does what the sentence says. Red on the
    base: the sentence named the request's command alone, and typed as
    printed it answered the same sentence again (measured, 2026-12-10)."""
    root, cid = _descoped(tmp_path, which, route)
    code, data, err = _survey(root, "--request-uri",
                              encode("The change, with the request corrected"))
    assert code == 1, (which, route, data, err)
    assert data.get("error") == QUEUE_NEW, (which, route, data)
    assert QUEUE_OLD not in data.get("error", ""), data


@pytest.mark.parametrize("which", ["spec-gap", "blocked"])
def test_each_named_command_does_what_the_sentence_says(tmp_path, which):
    """The sentence's two commands, typed as printed, in the order printed:
    the bare command closes the cycle with no release and names the request;
    the request's command then starts it — the queued request active on the
    new cycle, the cycle's own request dropped."""
    from vsdd.state.cycles import cycle_read
    from vsdd.state.requests import request_read

    root, cid = _descoped(tmp_path, which, "trivial")
    _code, queued, q_err = _survey(root, "--request-uri", encode(
        "The change, with the request corrected"))
    assert queued.get("error") == QUEUE_NEW, (queued, q_err)

    code, bare, err = _survey(root)
    error = str(bare.get("error", ""))
    record = cycle_read(root, cid) or {}
    assert record.get("closed"), (code, bare, err)
    assert record.get("version", None) == "", record
    assert "no release" in error, (code, bare, err)
    assert "CR-002" in error, error

    code, again, a_err = _survey(root, "--request-uri", encode("CR-002"))
    assert again.get("ok") is True, (again, a_err)
    new_cycle = str(again.get("cycle", ""))
    assert new_cycle and new_cycle != cid, again
    assert request_read(root, "CR-002")["status"] == "active"
    assert request_read(root, "CR-001")["status"] == "dropped"


@pytest.mark.parametrize("route", ["trivial", "bugfix"])
def test_the_order_starts_the_request_with_no_queue(tmp_path, route):
    """The order the refusal of amend names — descope, the bare command, the
    request filed again — starts the request with no queue, and no line the
    product prints names a step that answers the same sentence again."""
    from vsdd.state.requests import request_read

    root, cid = _world(tmp_path, route, name=f"order-{route}")
    _gap(root, cid)
    code, data, err = _person_cli(root, "decide", f"spec-gap.feature@{cid}",
                                  "amend")
    assert code != 0, (data, err)
    spoken = " ".join(str(data.get(key, "")) for key in ("error", "message"))
    assert "fast_route_amend" in spoken, (data, err)
    assert ("descope this change, then /vsdd-factory:feature closes the "
            "cycle with no release, then file it again with the request "
            "corrected and the request starts") in spoken, spoken

    code, data, err = _person_cli(root, "decide", f"spec-gap.feature@{cid}",
                                  "descope")
    assert code == 0, (data, err)
    code, bare, err = _survey(root)
    assert "no release" in str(bare.get("error", "")), (bare, err)
    code, again, a_err = _survey(root, "--request-uri", encode(
        "The change, with the request corrected"))
    assert again.get("ok") is True, (again, a_err)
    assert request_read(root, "CR-002")["status"] == "active"


def test_with_a_merged_story_the_queued_sentence_is_the_bases(tmp_path):
    """The bound: with a story of the cycle merged, the request stays queued
    and the sentence is the base's byte for byte — the window does not hold
    (a closure's delivery holds a merged sha), so the sentence is not
    changed there. Red where the sentence is made unconditional."""
    root, cid = _world(tmp_path, "trivial", name="merged-base-sentence",
                       merged=True)
    _gap(root, cid, choice="descope")
    code, data, err = _survey(root, "--request-uri",
                              encode("The change, with the request corrected"))
    assert code == 1, (data, err)
    assert data.get("error") == QUEUE_OLD, data


def _assert_the_queued_base_answer(root):
    """The queue's base answer, field by field: exit 1, the base's
    sentence, the ``config.frame`` naming the queued request, the request
    itself queued behind the active one."""
    from vsdd.state.requests import request_read

    code, data, err = _survey(root, "--request-uri", encode(
        "The change, with the request corrected"))
    assert code == 1, (data, err)
    assert data.get("error") == QUEUE_OLD, data
    assert data.get("config", {}).get("frame") == {"queued": "CR-002"}, data
    assert request_read(root, "CR-002")["status"] == "queued", data
    assert request_read(root, "CR-001")["status"] == "active", data


def test_the_queued_answer_survives_a_blocked_file_that_does_not_parse(
        tmp_path):
    """The bound by construction, first record: an open cycle whose open
    ``blocked.feature`` decision file does not parse. The window's read
    cannot be made, and the queue answers the base's sentence byte for
    byte — no word of the read's fault reaches the person. Red on the
    round's mark, whose read raised."""
    root, cid = _world(tmp_path, "trivial", name="r1-blocked-corrupt")
    _block(root, cid)
    (root / ".factory" / "cycles" / "feature-1" / "decisions" /
     "blocked.feature.json").write_text("{not json", encoding="utf-8")
    _assert_the_queued_base_answer(root)


def test_the_queued_answer_survives_a_units_file_that_does_not_parse(
        tmp_path):
    """The bound by construction, second record: behind a settled
    spec-gap descope, the story's units file does not parse. The queue
    answers the base's sentence byte for byte, and the request stands
    queued (written before the window's read). Red on the mark."""
    root, cid = _world(tmp_path, "trivial", name="r2-units-corrupt")
    _gap(root, cid)
    code, data, err = _person_cli(root, "decide", f"spec-gap.feature@{cid}",
                                  "descope")
    assert code == 0, (data, err)
    (root / ".factory" / "cycles" / "feature-1" / "units" /
     "story.S-9.01.json").write_text("{not json", encoding="utf-8")
    _assert_the_queued_base_answer(root)


@pytest.mark.parametrize("frame", ["blocked", "spec-gap"])
def test_the_pr_modes_queued_sentence_names_the_bare_command_first(
        tmp_path, monkeypatch, frame):
    """Pull-request mode behind both frames, on the landed builders: behind
    the landed ``blocked.feature`` descope, and behind ``spec-gap.feature``
    (the frame opened with no decision of its own, the person decided the
    descope) — the queue's sentence names the bare command first and the
    request's command behind it, and the order typed as printed closes the
    cycle with no release and starts the request. Red on the base."""
    if frame == "blocked":
        root, cid, _state = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                      name="pr-queued-order",
                                      with_frame="descope")
    else:
        root, cid, _state = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                      name="pr-queued-order-gap",
                                      with_frame="none")
        _gap(root, cid)
        code, decided, d_err = _person_cli(
            root, "decide", f"spec-gap.feature@{cid}", "descope")
        assert code == 0, (decided, d_err)
    code, data, err = _survey(root, "--request-uri",
                              encode("The change, with the request corrected"))
    assert code == 1, (data, err)
    assert data.get("error") == QUEUE_NEW, data

    code, bare, err = _survey(root)
    assert "no release" in str(bare.get("error", "")), (bare, err)
    code, again, a_err = _survey(root, "--request-uri", encode("CR-002"))
    assert again.get("ok") is True, (again, a_err)
    assert str(again.get("cycle", "")) != cid, again


def test_the_packet_line_says_the_order(tmp_path):
    """The packet's descope line says both routes — the standard route's
    half first, then the fast route's order that works: the cycle closes
    with no release at the bare command, then file again — and no longer
    says ``at once`` of a request filed before the cycle is closed. The
    line renders in the packet and holds the 110 characters the round
    allows. Red on the base."""
    from vsdd.state.packets import _SPEC_GAP_LINES, render

    line = _SPEC_GAP_LINES["descope"]
    assert "at once" not in line, line
    assert "at /vsdd-factory:feature" in line, line
    assert line.startswith("takes the unit out; "), line
    assert ", then file again" in line, line
    assert len(line) <= 110, len(line)

    from .test_fix_persons_word import _packet_world

    _summary, packet = render(
        "spec-gap", "S-9.01",
        {"kind": "spec-gap", "id": "spec-gap.S-9.01", "reason": "",
         "summary": "the review found a specification gap",
         "detail": "a step reported the gap", "open": True},
        root=_packet_world(tmp_path))
    needle = f"vsdd decide spec-gap.S-9.01 descope [-- note]\n  - {line}\n"
    assert needle in packet, packet


def test_the_decide_page_says_the_order():
    """The decide page says the order where it names the way out, and keeps
    the standard-route clause and the refusal's code. Red on the base."""
    from tests.design import design_path

    flat = " ".join(
        design_path("commands/decide.md").read_text(encoding="utf-8").split())
    assert "fast_route_amend" in flat, flat
    assert ("descope this change, then /vsdd-factory:feature closes the "
            "cycle with no release") in flat, flat
    assert ("file it again with the request corrected and the request "
            "starts") in flat, flat
    assert "on a standard route and in a plan run the `amend`" in flat, flat


def test_the_status_next_is_the_bare_command_inside_the_window(tmp_path):
    """The queued answer's own ``next`` keeps naming the bare feature
    survey — the first command the sentence now names — read through the
    real status beside the queue's answer."""
    root, cid = _descoped(tmp_path, "spec-gap", "trivial", name="next-bare")
    _code, queued, q_err = _survey(root, "--request-uri", encode(
        "The change, with the request corrected"))
    assert queued.get("error") == QUEUE_NEW, (queued, q_err)
    code, status, err = _cli(root, "status", "--json")
    assert code == 0, (status, err)
    assert status.get("next") == {"args": {}, "command": "feature",
                                  "kind": "workflow"}, status
