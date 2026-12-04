"""Cross test: `origin-refusals` provides `team-claims` the survey row
`judge` (wave-4/ORDER.md 6.1, row 1; RS P3, P5): a survey whose caller is
not judged shipped stops before `begin`, exit 1, with nothing fetched,
pushed or written — the remote's refs and the claims as they were.

Skips, naming the unit and the promise, until
`vsdd/state/origin_refusal.py` is on the tree."""

from __future__ import annotations

import importlib.util

import pytest

ORIGIN_REFUSAL = "vsdd.state.origin_refusal"


def _origin_refusal_module():
    try:
        return importlib.import_module(ORIGIN_REFUSAL)
    except ImportError:
        return None


def test_an_unjudged_survey_leaves_the_remote_as_it_was(tmp_path, monkeypatch):
    module = _origin_refusal_module()
    if module is None:
        pytest.skip("origin-refusals is not on this tree yet: the row "
                    "`judge` (FR/row_origin.py, wave-4/ORDER.md 6.1 row 1) "
                    "is its promise to team-claims")
    from tests.unit._team_claims import caller, pair
    from tests.unit._team_repo import set_keys
    from vsdd.state import claims
    from vsdd.state.claims_sync import write_flush_row

    ns = pair(tmp_path)
    set_keys(ns.origin, "delivery", mode="pr", ci="required")
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    taken = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert taken["ok"] is True, taken["error"]
    before = _refs(ns.origin)
    before_claims = _claims(ns.origin)
    write_flush_row(ns.origin, lambda record: record.update({"in_flight": ""}))

    # an unjudged survey — the marker written through the one maker names
    # a caller the row does not judge shipped: the row stops the survey
    # before begin, exit 1, with the refusal's three listed preconditions
    # (ORDER.md 6.1, row 1: project_ready, hooks_alive, shipped_script),
    # and nothing moves (finding WR-team-claims-17: the marker rides the
    # environment, and the three preconditions are asserted by name)
    from vsdd.cli import dispatch
    import io

    key = caller(ns.origin)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.origin), "survey", "story", "--subject", "S-9.01"],
        stdout=out, stderr=err, stdin_tty=False,
        environ={"HOME": str(ns.origin), "VSDD_CALLER": key},
    )
    text = out.getvalue() + err.getvalue()
    assert code == 1, (code, text)
    for precondition in ("project_ready", "hooks_alive", "shipped_script"):
        assert precondition in text, (precondition, text)
    assert _refs(ns.origin) == before
    assert _claims(ns.origin) == before_claims


def _refs(root) -> list[str]:
    from vsdd.state.gitrun import git

    raw = git(root / ".factory", "show-ref").splitlines()
    return sorted(line for line in raw if line.strip())


def _claims(root) -> list[str]:
    base = root / ".factory" / "cycles"
    if not base.is_dir():
        return []
    return sorted(str(path) for path in base.glob("*/claims/*.json"))
