"""Cross test: `origin-refusals` provides `team-claims` the survey row
`judge` (wave-4/ORDER.md 6.1, row 1; RS P3, P5): a survey whose caller is
not judged shipped stops before `begin`, exit 1, with nothing fetched,
pushed or written — the remote's refs and the claims as they were.

Skips, naming the unit and the promise, until
`vsdd/state/origin_refusal.py` is on the tree."""

from __future__ import annotations

import importlib.util
import json

import pytest

ORIGIN_REFUSAL = "vsdd.state.origin_refusal"


def _origin_refusal_module():
    try:
        return importlib.import_module(ORIGIN_REFUSAL)
    except ImportError:
        return None


@pytest.mark.origin_refused
def test_an_unjudged_survey_leaves_the_remote_as_it_was(tmp_path, monkeypatch):
    module = _origin_refusal_module()
    if module is None:
        pytest.skip("origin-refusals is not on this tree yet: the row "
                    "`judge` (FR/row_origin.py, wave-4/ORDER.md 6.1 row 1) "
                    "is its promise to team-claims")
    from tests.unit import caller_markers
    from tests.unit._team_claims import pair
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

    # an unjudged survey — the marker the one maker writes carries no
    # verdict at all, a call the rule never judged, so `shipped_script` is
    # the precondition that is not met, pinned by its `met` field and not
    # by its name standing in a text (ORDER.md 6.1, row 1). HOME is a
    # directory of its own outside the project, so the invocation has a
    # root and the row, never the needs check, answers.
    from vsdd.cli import dispatch
    import io

    home = tmp_path / "home"
    home.mkdir()
    key = caller_markers.write(ns.origin, session_id="s-1", origin=None)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.origin), "survey", "story", "--subject", "S-9.01", "--json"],
        stdout=out, stderr=err, stdin_tty=False,
        environ={"HOME": str(home), "VSDD_CALLER": key},
    )
    assert code == 1, (code, out.getvalue(), err.getvalue())
    data = json.loads(out.getvalue())
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["shipped_script"]["met"] is False
    assert rows["project_ready"]["met"] is True
    assert rows["hooks_alive"]["met"] is True
    # The row is judged before the opening sync (spec commands/survey.md,
    # "Shipped scripts only": under team use the sync comes after both
    # rows), so the refused survey fetches, commits and pushes nothing —
    # no ref of the clone moves, the local state branch's among them — and
    # the standing claim a run that is not alive holds is not released by
    # it (finding WR-team-claims-17).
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
