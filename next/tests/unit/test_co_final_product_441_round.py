"""ORCH-944 (co-final-product-441): the frame's own ``spec-gap`` decision on
a fast route — the way out made true.

Played through the real survey, checkpoint, decide, cycle close and status,
in worlds of the landed builders (``test_fix_feature_dead_end`` locally,
``test_fix_frame_descope_pr`` in pull-request mode), on the routes
``trivial``, ``bugfix`` and ``hotfix``, on a cycle whose route was never
written, and on a cycle of the hotfix kind: the settle of ``amend`` at the
frame's own gap is refused ``fast_route_amend`` with the named limit C1's
sentence and nothing written (the base accepted it and every later run was
refused at the route gate, measured on the base e2816229, 2026-12-10, with
the kept play of co-final-product-75: 39 worlds, every fast-route amend
world accepted and then gate-refused); ``descope`` stored ``rejected`` is
read by the dead-end rule in its three seats — the survey takes the cycle's
stories out, closes the cycle with no release, the request filed again
starts at once, the person's ``cycle close`` in the window names the
survey; in pull-request mode an open pull request of an undelivered story
is closed once and a merged one untouched, as the landed twins hold for
``blocked.feature``. On the standard route the amend settle answers as on
the base; a story's own ``spec-gap`` decision — one that stands from
before — is not refused. The packet's lines say both routes in one
sentence each and no longer say 'runs on' of a fast-route frame.

Standard library only, plus the shipped package.
"""

from pathlib import Path

from . import survey_build_project as sbp
from .test_fix_feature_dead_end import (
    PERSON,
    SECOND_STORY,
    STORY,
    _person_cli,
    _survey,
    _world,
)
from .test_fix_frame_descope_pr import (
    _closes,
    _hotfix_cycle,
    _pr_world,
)


# ------------------------------------------------------------------ worlds ---


def _gap(root, cid: str, *, choice: str = "", unit: str = "feature") -> None:
    """The frame's own ``spec-gap`` decision, opened the way the frame
    machine opens it (its own packet step, the unit ``feature`` for the
    frame's own decision) and — with a choice — settled the way the person's
    ``vsdd decide`` settles it."""
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=cid, kind="spec-gap", unit=unit,
        detail={
            "reason": "spec_gap",
            "summary": "AC-1 reverses the Invariants clause of BC-1.00.001",
            "detail": "the story draft reported the gap",
        },
    )
    if choice:
        from vsdd.state.decisions import settle_decision

        settle_decision(root, f"spec-gap.{unit}@{cid}", choice, [], "", PERSON)


def _hotfix_world(tmp_path, route: str, *, name: str):
    """The local hotfix-kind world: the sample project, a cycle of kind
    ``hotfix`` on ``route`` (the opener the hotfix delivery uses), its story
    admitted."""
    root = _plain_root(tmp_path, name)
    cid = _hotfix_cycle(root, route)
    sbp.admit(root, cid, STORY)
    return root, cid


def _plain_root(tmp_path, name: str):
    from .test_fix_frame_descope_pr import make_story_project

    return make_story_project(tmp_path / (name or "plain-hotfix"))


def _requests(root) -> dict:
    """The request files' front-matter fields, the kept play's reading."""
    found = {}
    for path in sorted((Path(root) / ".factory" / "requests").glob("CR-*.md")):
        head = path.read_text(encoding="utf-8").split("---")[1]
        found[path.name] = {
            line.split(":", 1)[0].strip(): line.split(":", 1)[1].strip().strip('"')
            for line in head.strip().splitlines() if ":" in line
        }
    return found


def _encode(text: str):
    from .survey_plan_project import encode

    return encode(text)


def _spoken(data, err: str = "") -> str:
    """The words a refused ``vsdd decide`` answers with: the code, the
    sentence and the stream, read from the reply's own keys."""
    if isinstance(data, dict):
        return " ".join(str(data.get(key, "")) for key in
                        ("error", "message")) + f" {err}"
    return f"{data} {err}"


# --------------------------------------------------------- the amend refusal ---


def test_amend_is_refused_on_the_fast_routes_and_unrouted(tmp_path):
    """The settle of ``amend`` at the frame's own gap refuses
    ``fast_route_amend`` on the code's three fast routes and where the route
    was never written, with the sentence of the named limit C1 and the way
    out; nothing is written — the decision still open, no amendment request
    beside the cycle's own. Red on the base: the settle was accepted (exit
    0, CR-002 with ``amendment: true``) and every later run was refused at
    the route gate."""
    from vsdd.state.decisions import decision_read

    for route in ("trivial", "bugfix", "hotfix", ""):
        root, cid = _world(tmp_path, route, name=f"amend-{route or 'unrouted'}")
        _gap(root, cid)
        code, data, err = _person_cli(root, "decide", f"spec-gap.feature@{cid}",
                                      "amend")
        assert code != 0, (route, data, err)
        spoken = _spoken(data, err)
        assert "fast_route_amend" in spoken, (route, spoken)
        # ORCH-2307: the way out says the order that works — descope, the bare
        # command closes the cycle with no release, then the request filed
        # again starts (was: "descope this change, then file it again with
        # the request corrected").
        assert ("1.0 keeps amendments out of a fast-route cycle: descope this "
                "change, then /vsdd-factory:feature closes the cycle with no "
                "release, then file it again with the request corrected and "
                "the request starts") in spoken, (route, spoken)
        record = decision_read(root, f"spec-gap.feature@{cid}")
        assert record.get("status", "open") == "open", (route, record)
        requests = _requests(root)
        assert [name for name, meta in requests.items()
                if meta.get("amendment") == "true"] == [], (route, requests)


def test_amend_settles_on_the_standard_route_as_on_the_base(tmp_path):
    """The bound: on the standard route the amend settle answers as the base
    answers — accepted, the amendment request written and active. Red while
    the route condition of the check is dropped (the control)."""
    root, cid = _world(tmp_path, "standard")
    _gap(root, cid, choice="amend")
    mine = [meta for meta in _requests(root).values()
            if meta.get("amendment") == "true"]
    assert mine and mine[0]["status"] == "active", _requests(root)
    assert mine[0]["cycle"] == cid, _requests(root)


def test_a_storys_own_spec_gap_amend_standing_from_before_is_not_refused(tmp_path):
    """Point (iii) of the ruling, measured: a story's own ``spec-gap``
    decision — one that stands from before — settles ``amend`` on a
    fast-route cycle as it always did; the refusal is the frame's own gap
    alone."""
    from vsdd.state.decisions import decision_read

    root, cid = _world(tmp_path, "trivial")
    _gap(root, cid, unit=STORY)
    from vsdd.state.decisions import settle_decision

    settle_decision(root, f"spec-gap.{STORY}@{cid}", "amend", [], "", PERSON)
    record = decision_read(root, f"spec-gap.{STORY}@{cid}")
    assert record.get("status") == "approved", record
    mine = [meta for meta in _requests(root).values()
            if meta.get("amendment") == "true"]
    assert mine, _requests(root)


# ------------------------------------------------------ the descope way out ---


def test_descope_takes_the_change_out_and_the_request_filed_again_starts(tmp_path):
    """The way out made true: ``descope`` stored rejected, one survey takes
    the cycle's undelivered story out by the story rule — the closure names
    ``spec-gap.feature@<cycle>`` — closes the cycle with no release and
    stops with the dead-end sentence; the request filed again then starts at
    once, not queued. Red on the base: the survey listed the story again,
    the same decision opened at every run and a request filed again was
    queued behind the cycle that could not close."""
    from vsdd.state.cycles import closure_read, cycle_read
    from vsdd.state.requests import request_read

    root, cid = _world(tmp_path, "trivial")
    _gap(root, cid, choice="descope")

    code, data, err = _survey(root)
    assert "descoped" in str(data.get("error", "")), (code, data, err)
    assert "no release" in str(data.get("error", "")), data
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("descoped") == f"spec-gap.feature@{cid}", closure
    record = cycle_read(root, cid) or {}
    assert record.get("closed"), record
    assert record.get("version", None) == "", record
    assert request_read(root, str(record.get("request", "")))["status"] == "dropped"

    _code, again, a_err = _survey(root, "--request-uri",
                                  _encode("The change, with the request corrected"))
    assert again.get("ok") is True, (again, a_err)
    new_cycle = str(again.get("cycle", ""))
    assert new_cycle and new_cycle != cid, again
    assert request_read(root, str((cycle_read(root, new_cycle) or {}).get(
        "request", "")))["status"] == "active"


def test_the_dead_end_sentence_names_the_next_queued_request(tmp_path):
    """A request typed before the descope is the one the dead-end sentence
    names, with its command — the reader's answer feeding the same sentence
    the blocked twins use."""
    root, cid = _world(tmp_path, "bugfix")
    _gap(root, cid)  # the decision open: the cycle is stuck already
    _code, queued, q_err = _survey(root, "--request-uri", _encode("please also do X\n"))
    assert "queued" in str(queued.get("error", "")), (queued, q_err)
    _settle_descope(root, cid)

    _code, closed, c_err = _survey(root)
    error = str(closed.get("error", ""))
    assert "no release" in error, (closed, c_err)
    assert "CR-002" in error, error
    assert "/vsdd-factory:feature CR-002" in error, error


def _settle_descope(root, cid: str) -> None:
    from vsdd.state.decisions import settle_decision

    settle_decision(root, f"spec-gap.feature@{cid}", "descope", [], "", PERSON)


def test_the_persons_close_window_names_the_survey(tmp_path):
    """A cycle of kind ``hotfix`` on a fast route: ``vsdd cycle close``
    typed between the person's ``descope`` and the next survey refuses as it
    does for ``blocked.<frame>`` today — the window names the survey with
    the cycle's request, never the version — and the survey after it takes
    the story out and closes the cycle with no release."""
    root, cid = _hotfix_world(tmp_path, "trivial", name="world-hotfix-window")
    _gap(root, cid, choice="descope")

    code, data, err = _person_cli(root, "cycle", "close", "--cycle", cid, "--json")
    assert code != 0, (code, data, err)
    error = str(data.get("error", ""))
    assert "the descope is settled" in error, error
    assert "/vsdd-factory:feature" in error, error
    assert "give the released version" not in error, error

    _code, closed, c_err = _survey(root)
    assert "no release" in str(closed.get("error", "")), (closed, c_err)


def test_a_merged_story_goes_on_to_its_release(tmp_path):
    """One merged and one gap-descoped story: the descope takes the
    undelivered one out, the merged one is released — the cycle goes on and
    its close still wants the version, as the landed twin holds."""
    from .test_fix_feature_dead_end import _second_story
    from vsdd.state.cycles import closure_read, cycle_read

    root, cid = _world(tmp_path, "trivial", merged=True)
    _second_story(root, cid, SECOND_STORY)
    _gap(root, cid, choice="descope")
    code, data, err = _survey(root)
    assert data.get("ok") is True, (code, data, err)
    kept = closure_read(root, cid, "story", SECOND_STORY) or {}
    assert kept.get("descoped") == f"spec-gap.feature@{cid}", kept
    record = cycle_read(root, cid) or {}
    assert not record.get("closed"), record


# ------------------------------------------------------- pull-request mode ---


def test_pr_an_open_pull_request_is_closed_once_and_a_merged_one_untouched(
        tmp_path, monkeypatch):
    """In pull-request mode the frame's own ``descope`` reads in the third
    seat too: one survey closes the open pull request of the undelivered
    story once, takes the story out — the closure naming
    ``spec-gap.feature@<cycle>`` — and leaves the merged story's delivery
    untouched. Red on the base: the story was kept, ``holds no rejected
    decision``."""
    root, cid, state_dir = _pr_world(
        tmp_path, monkeypatch, route="bugfix", stories=(STORY, SECOND_STORY),
        merged=(STORY,), pulled=(SECOND_STORY,), with_frame="none")
    _gap(root, cid, choice="descope")

    code, data, err = _survey(root)
    assert code == 0 and data.get("ok") is True, (code, data, err)
    from vsdd.state.cycles import closure_read
    from vsdd.state.worktrees import story_path

    closure = closure_read(root, cid, "story", SECOND_STORY) or {}
    assert closure.get("descoped") == f"spec-gap.feature@{cid}", closure
    assert not story_path(root, SECOND_STORY).exists(), "the worktree is gone"
    assert _closes(state_dir) == 1, state_dir
    kept = closure_read(root, cid, "story", STORY) or {}
    assert (kept.get("delivery") or {}).get("merged_sha"), kept


def test_pr_amend_is_refused(tmp_path, monkeypatch):
    """The refusal of ``amend`` reaches the person's terminal in
    pull-request mode too, on a hotfix-kind cycle: exit 1, the code and the
    sentence, nothing written."""
    root, cid, _state = _pr_world(
        tmp_path, monkeypatch, route="hotfix", kind="hotfix",
        name="pr-amend-hotfix", with_frame="none")
    _gap(root, cid)
    code, data, err = _person_cli(root, "decide", f"spec-gap.feature@{cid}",
                                  "amend")
    assert code != 0, (code, data, err)
    spoken = _spoken(data, err)
    assert "fast_route_amend" in spoken, spoken
    assert "1.0 keeps amendments out of a fast-route cycle" in spoken, spoken
    assert [meta for meta in _requests(root).values()
            if meta.get("amendment") == "true"] == []


# ----------------------------------------------------------------- packets ---


def test_the_packet_lines_say_both_routes_and_never_runs_on(tmp_path):
    """The packet of a ``spec-gap`` decision says both routes in one
    sentence under ``amend`` and under ``descope`` — what the choice does
    on the standard route and in a plan run, and the fast route's refusal
    with the way out — and no line says 'runs on' of a fast-route frame;
    ``not-a-gap`` keeps its line. Read from the product's own table
    (``vsdd.state.packets._SPEC_GAP_LINES``), and every needle ends at the
    line's newline, so a product line that grows the old promise back as
    its suffix is seen."""
    from vsdd.state.packets import _SPEC_GAP_LINES, render

    assert "runs on" not in _SPEC_GAP_LINES["amend"], _SPEC_GAP_LINES["amend"]
    assert "runs on" not in _SPEC_GAP_LINES["descope"], _SPEC_GAP_LINES["descope"]
    assert "writes an amendment request" in _SPEC_GAP_LINES["amend"]
    assert "refused on a fast route" in _SPEC_GAP_LINES["amend"]
    assert "on a fast route the cycle closes with no release" in \
        _SPEC_GAP_LINES["descope"]
    # ORCH-2307: the descope line says the order that works, and no longer
    # says `at once` of a request filed before the cycle is closed (was:
    # assert "starts at once" in _SPEC_GAP_LINES["descope"]).
    assert "at once" not in _SPEC_GAP_LINES["descope"]
    assert "at /vsdd-factory:feature" in _SPEC_GAP_LINES["descope"]
    assert ", then file again" in _SPEC_GAP_LINES["descope"]

    root = _packet_root(tmp_path)
    _summary, packet = render(
        "spec-gap", "S-9.01",
        {"kind": "spec-gap", "id": "spec-gap.S-9.01", "reason": "",
         "summary": "the review found a specification gap",
         "detail": "a step reported the gap", "open": True},
        root=root)
    commands = {"amend": "amend [-- note]",
                "not-a-gap": "not-a-gap -- <note>",
                "descope": "descope [-- note]"}
    for verb, line in _SPEC_GAP_LINES.items():
        needle = f"vsdd decide spec-gap.S-9.01 {commands[verb]}\n  - {line}\n"
        assert needle in packet, (verb, packet)
        assert len(line) <= 110, verb


def _packet_root(tmp_path):
    from .test_fix_persons_word import _packet_world

    return _packet_world(tmp_path)


# -------------------------------------------------------------------- pages ---


def test_the_pages_say_the_way_out():
    """The human-stops page's spec-gap paragraph names the fast route's
    refusal and the way out; the decide page names the new refusal's code
    beside the settle's refusals."""
    from tests.design import design_path

    page = design_path("topics/human-stops.md").read_text(encoding="utf-8")
    section = page.split("- `spec-gap`", 1)[1].split("- `blocked`", 1)[0]
    flat = " ".join(section.split())
    assert "spec-gap.feature" in flat, flat
    assert "amend` is refused" in flat, flat
    assert "1.0 keeps amendments out of a fast-route cycle" in flat, flat
    assert "file the change again" in flat, flat

    decide = design_path("commands/decide.md").read_text(encoding="utf-8")
    flat = " ".join(decide.split())
    assert "fast_route_amend" in flat, flat
    assert "file it again with the request corrected" in flat, flat
    assert "on a standard route and in a plan run the `amend`" in flat, flat
