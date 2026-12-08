"""This round's own tests (the close-out round co-final-product-243 of
2026-12-07, one entry: co-final-product-63-r4-O1): the hub gates'
``member_prefix`` at a hub whose root reaches the tool as a path through a
symbolic link.

The defect: :func:`vsdd.gates.hubgate.member_prefix` computed the member's
citation prefix against the root as the caller spelled it, while
:func:`vsdd.hub.member_dir` answers the member's real path — at a hub
given through a link (``vsdd -C <link> ...``) every survey and gate that
measures a member failed with the ValueError's words ``'<member>' is not
in the subpath of '<link>'``. The prefix is computed against the resolved
root now: through the link the two commands answer as by the hub's real
path, and by the real path every answer is the base's."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


def _json(out: str) -> dict:
    return json.loads(out)


def _normalized(answer: dict) -> dict:
    """The answer without the fields that differ between two separately
    built hubs or carry the root as the caller spelled it: the same answer
    by the real path and through the link apart from those — the spelled
    root (``retry``, ``project_dir``) and the hub's own head/evidence
    (``sha``, ``head``, ``evidence``), which two constructions of one
    fixture never share."""
    return {key: value for key, value in answer.items()
            if key not in ("retry", "project_dir", "sha", "head", "evidence")}


def _caller(hub: Path, tmp_path: Path, session: str) -> str:
    from tests.unit.hub_project import caller as hub_caller

    return hub_caller(hub, session=session)


def _run(root_spelling: Path, tmp_path: Path, key: str, *args: str) -> tuple:
    from tests.unit.story_ready import run_vsdd

    return run_vsdd(root_spelling, *args,
                    environ={"HOME": str(tmp_path), "VSDD_CALLER": key})


def _member_head(hub: Path) -> str:
    """The member ``api``'s integration head, read as the gate reads it."""
    return subprocess.check_output(
        ["git", "-C", str(hub / "repos" / "api"), "rev-parse", "HEAD"],
        text=True,
    ).strip()


def test_hub_reached_through_a_link_surveys_and_measures_as_by_the_real_path(
        tmp_path: Path, monkeypatch) -> None:
    """Through a link to the hub, ``survey ingest --repo api`` opens the run
    and ``gate ingest --run <id> --repo api`` measures it with the same exit
    and the same answer shape as by the hub's real path; the ValueError's
    words never appear (co-final-product-63-r4-O1; the world is the rider's:
    a hub of ``tests.unit.hub_project.make_hub`` reached through a link).
    Both hubs are built under one pinned commit instant, so every commit
    hash — the member's head among them, which the gate's answer carries at
    ``metrics.baseline.head`` — is the same in both and the comparison does
    not turn on the wall clock (co-final-product-243-C1-1)."""
    from tests.unit.hub_project import make_hub

    monkeypatch.setenv("GIT_AUTHOR_DATE", "2026-01-01T12:00:00+0000")
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-01-01T12:00:00+0000")
    real = make_hub(tmp_path / "hub-real")
    linked = make_hub(tmp_path / "hub-linked")
    link = tmp_path / "hub-link"
    link.symlink_to(linked)
    # the pinned instant bites: the two members' heads are one hash, or the
    # whole-answer comparisons below would decide on the clock
    # (co-final-product-243-C1-1)
    head_real, head_linked = _member_head(real), _member_head(linked)
    assert head_real == head_linked, (head_real, head_linked)
    session_real, session_linked = "co-final-product-243-real", "co-final-product-243-linked"
    key_real = _caller(real, tmp_path, session_real)
    key_linked = _caller(linked, tmp_path, session_linked)

    # the survey through the link opens its run as by the real path
    code_r, out_r, err_r = _run(real, tmp_path, key_real,
                                "survey", "ingest", "--repo", "api",
                                "--wait", "0", "--json")
    assert code_r == 0, (out_r, err_r)
    code_l, out_l, err_l = _run(link, tmp_path, key_linked,
                                "survey", "ingest", "--repo", "api",
                                "--wait", "0", "--json")
    assert code_l == code_r, (out_l, err_l)
    assert "is not in the subpath" not in out_l and "is not in the subpath" not in err_l, (out_l, err_l)
    answer_r, answer_l = _json(out_r), _json(out_l)
    assert answer_r["ok"] is True and answer_r["state"] == "pending", answer_r
    assert _normalized(answer_l) == _normalized(answer_r), (answer_l, answer_r)

    # a run per hub: the survey's own run, reentered under its holder's
    # identity (the same session, workflow and subject); the gate reads it
    # by both spellings
    from vsdd.state import hub as SH
    from vsdd.state import locks

    begun_r = locks.run_begin(
        real, scope=SH.scopes(real, SH.site(real, "api"))[0],
        workflow="ingest", subject="api", session=session_real,
        cycle="c-1", repository="", stories=[],
    )
    begun_l = locks.run_begin(
        linked, scope=SH.scopes(linked, SH.site(linked, "api"))[0],
        workflow="ingest", subject="api", session=session_linked,
        cycle="c-1", repository="", stories=[],
    )
    assert begun_r.get("ok") and begun_l.get("ok"), (begun_r, begun_l)
    run_r, run_l = begun_r["run"]["id"], begun_l["run"]["id"]

    # the gate through the link measures the run as by the real path
    code_gr, out_gr, err_gr = _run(real, tmp_path, key_real,
                                   "gate", "ingest", "--run", run_r,
                                   "--repo", "api", "--json")
    code_gl, out_gl, err_gl = _run(link, tmp_path, key_linked,
                                   "gate", "ingest", "--run", run_l,
                                   "--repo", "api", "--json")
    assert code_gl == code_gr, (out_gr, err_gr, out_gl, err_gl)
    assert "is not in the subpath" not in out_gl and "is not in the subpath" not in err_gl, (out_gl, err_gl)
    gate_r, gate_l = _json(out_gr), _json(out_gl)
    assert gate_r["gate"] == "ingest" and gate_l["gate"] == gate_r["gate"], (gate_l, gate_r)
    # the whole answer agrees, the spelled root aside: through the link the
    # gate measures and cites as by the hub's real path
    assert _normalized(gate_l) == _normalized(gate_r), (gate_l, gate_r)


def test_member_prefix_answers_the_member_relative_path_through_a_link(
        tmp_path: Path) -> None:
    """The prefix itself: at a hub reached through a link, ``member_prefix``
    answers the member's relative path under the root with the slash — the
    same three characters of it the real path answers (the citation form
    3.3) — and the hub level's unknown member keeps the empty answer."""
    from tests.unit.hub_project import make_hub
    from vsdd.gates import hubgate

    hub = make_hub(tmp_path / "hub-prefix")
    link = tmp_path / "hub-prefix-link"
    link.symlink_to(hub)
    assert hubgate.member_prefix(hub, "api") == "repos/api/"
    assert hubgate.member_prefix(link, "api") == "repos/api/"
    assert hubgate.member_prefix(link, "web") == "repos/web é/"
    assert hubgate.member_prefix(link, "no-such-member") == ""
