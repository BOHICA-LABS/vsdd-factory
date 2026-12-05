"""The typed settle on a team clone, through the real hook runner (plan
widen/wave-5/team-records.md 3.3, 7; findings D33-20 and PR7-5, built as RR
T4 words them and pending the orchestrating session's probe): the decision
settles, the clone record lists it, the publish job's spec carries
``settle=``, and the model's context carries the typed note and the publish
note. The blocked twin first: a settle the store refuses blocks, and no job
starts.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from tests.unit._repo import set_keys
from vsdd.hooks.model import RuleEntry

ROW = RuleEntry(
    id="decisions",
    on=(("UserPromptExpansion", ()),),
    kind="gate",
    fail="closed",
    locked=True,
    summary="fixture row for the typed settle of a team clone",
)

CLOSED_TAG = "decisions/"
CYCLE = "c-1"


def call(root, args: str, *, session_id="sess-team-records"):
    payload = {
        "hook_event_name": "UserPromptExpansion",
        "session_id": session_id,
        "agent_type": "",
        "agent_id": "",
        "cwd": str(root),
        "permission_mode": "default",
        "expansion_type": "slash_command",
        "command_name": "vsdd-factory:decide",
        "command_args": args,
        "prompt": f"/vsdd-factory:decide {args}".strip(),
    }
    code, out, err = run_hook(payload, "gate", entries=(ROW,),
                              env=base_env(Path(root)))
    rendered = json.loads(out) if out.strip() else None
    return code, err, rendered


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(root), check=True, capture_output=True)


def team_project(tmp_path, kind: str = "feature"):
    """The surveyed story project with team use on, a git identity and a
    clone record: the state a typed settle publishes from. The live run's
    ``start`` is backdated a minute: the fixture's survey and ``clone_new``
    share the wall-clock second, and the claim guard's quiet leg is
    ``start < created`` — this clone's pre-team work, which a same-second
    stamp leaves to the race."""
    p = rule_projects.story_project(tmp_path, kind=kind)
    set_keys(p.root, "team", enabled=True)
    _git(p.root, "config", "user.name", "Ada Example")
    _git(p.root, "config", "user.email", "ada@example.test")
    from datetime import datetime, timedelta

    from vsdd.state import runs as runs_store
    from vsdd.state.clone import clone_new
    from vsdd.state.store import read_record, write_record

    clone_new(p.root, how="joined", label="hook-test", remote_head="0" * 40)

    path = runs_store.run_path(p.root, p.run)
    record = read_record(path, "run-record")
    made = datetime.fromisoformat(str(record["start"]))
    record["start"] = (made - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    write_record(path, record, cap=runs_store.RUN_CAP, schema="run-record")
    from vsdd.state import claims as claims_store

    claims_store.bind(p.root, p.run)  # re-read the backdated start into the process's bound
    return p


def _listed(root: Path) -> list[str]:
    from vsdd.state.clone import clone_read

    record = clone_read(root)
    return list(((record or {}).get("sync") or {}).get("unpublished") or [])


def _job_specs(root: Path) -> list[dict]:
    store = Path(root) / ".factory" / "local" / "jobs"
    if not store.is_dir():
        return []
    out = []
    for path in sorted(store.glob("*.json")):
        try:
            out.append(json.loads(path.read_text(encoding="utf-8")))
        except ValueError:
            continue
    return out


def test_typed(tmp_path):
    """A settlement typed on a team clone: settled, listed, the job's spec
    carries ``settle=``, the note and the publish note are told (3.3). In
    this arrangement the job starts and its sync refuses (the clone has no
    remote); the note told is the started job's (spec rules/decisions.md),
    not the fallback's."""
    p = team_project(tmp_path)
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "plan")
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve -- ship it")
    assert code == 0, err
    assert rendered is not None
    text = json.dumps(rendered)
    # The recorded sentence itself; the route's `next` object is not what
    # this test reads (the old word `spec` stood only inside `inspect` of the
    # route's sentence for a held run lock).
    assert "decision plan.S-9.01 is recorded: approve" in text, text
    # The typed note, held after the recorded sentence.
    assert "ship it" in text, text
    # The publish note: the started job's note (rules/decisions.py::_publish),
    # not _fallback_note's.
    assert "It is being published" in text, text
    assert "vsdd sync" in text, text
    # Listed under flush.lock, before the record.
    assert _listed(p.root) == [f"plan.S-9.01@{CYCLE}"], _listed(p.root)
    # The record carries who settled it and on which clone (T-WHO).
    from vsdd.state.decisions import _decision_path
    from vsdd.state.store import read_record

    stored = read_record(_decision_path(p.root, CYCLE, "plan.S-9.01"), "decision-record")
    assert stored["status"] == "approved"
    assert stored["settled_by_person"] == "Ada Example <ada@example.test>"
    assert stored["settled_on"], stored
    # The job's spec carries the settle argument keyed by the decision.
    specs = _job_specs(p.root)
    assert specs, "the publish job is registered"
    settles = [one for one in specs
               if (one.get("args") or {}).get("settle") == f"plan.S-9.01@{CYCLE}"]
    assert settles, specs
    assert settles[0]["command"] == "sync"


def _job_identities(root: Path) -> list[dict]:
    """What a job registration adds, stripped of the fields a running job
    changes under itself — its error shape, finished and state fields are
    the job's own progress (ORCH-566): one row per job, its command,
    subject and args."""
    return [
        {
            "command": str(row.get("command", "")),
            "subject": str(row.get("subject", "")),
            "args": row.get("args", {}),
        }
        for row in _job_specs(root)
    ]


def test_blocked_twin_starts_no_job(tmp_path):
    """The blocked twin: a store refusal answers a block, and no publish job
    is registered. The comparison holds the job's command, subject and args
    alone — the record of a running job moves under itself between the two
    reads, and the test's meaning is that the blocked calls start no job
    (ORCH-566; the former whole-spec comparison was named here, measured
    failing under load once)."""
    p = team_project(tmp_path)
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "plan")
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve -- ship it")
    assert code == 0, err
    first_jobs = _job_identities(p.root)
    # Settling again: the settlement is listed, so the refusal is
    # ``unpublished`` and its remedy runs the sync.
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve -- ship it")
    assert code == 10, err
    assert CLOSED_TAG + "unpublished" in err, err
    assert rendered is None
    assert _job_identities(p.root) == first_jobs
    # The unknown id: refused before anything reads the clone record.
    code, err, rendered = call(str(p.root), "no-such approve")
    assert code == 10, err
    assert CLOSED_TAG + "unknown" in err, err
    assert _job_identities(p.root) == first_jobs


def test_bare_id_with_a_listed_twin_resolves(tmp_path):
    """A bare id this clone has settled and not published, beside an
    approved one in another cycle, resolves to the listed one and refuses
    ``unpublished`` — never ``ambiguous`` (3.3, WR-team-records-2)."""
    p = team_project(tmp_path)
    from tests.unit import story_progress
    from vsdd.state import decisions
    from vsdd.state.clone import clone_update

    # The cycle's own spec decision is stored approved; a second spec
    # decision in _standing is stored approved and listed as unpublished.
    story_progress.decision_open(p.root, "plan")
    from vsdd.state.decisions import _decision_path
    from vsdd.state.store import write_record

    standing = {
        "id": "spec", "kind": "spec", "status": "approved", "choice": "approve",
        "values": {}, "note": "", "digest": "", "opened": "2026-12-01T09:00:00Z",
        "follows": 1, "settled": "2026-12-01T09:30:00Z", "settled_by": "terminal",
        "settled_by_session": "",
    }
    write_record(_decision_path(p.root, "_standing", "spec"), standing,
                 cap=decisions.RECORD_CAP, schema="decision-record")

    def mutate(record):
        record.setdefault("sync", {})["unpublished"] = ["spec@_standing"]

    clone_update(p.root, mutate)
    code, err, rendered = call(str(p.root), "spec approve")
    assert code == 10, err
    assert CLOSED_TAG + "unpublished" in err, err
    assert "ambiguous" not in err, err
    assert "spec@_standing" in err, err


def test_attach_fault_tells_the_fallback(tmp_path, monkeypatch):
    """A job the layer does not start is told by the fallback note; the
    settlement stands (3.3, WR-team-records-7)."""
    p = team_project(tmp_path)
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "plan")

    def raising(*a, **k):
        raise RuntimeError("no worker")

    monkeypatch.setattr("vsdd.gates.jobs.attach", raising)
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve -- ship it")
    assert code == 0, err
    text = json.dumps(rendered)
    assert "could not be started" in text, text
    assert "the next sync publishes the settlement" in text, text
    assert _listed(p.root) == [f"plan.S-9.01@{CYCLE}"], _listed(p.root)


def test_settle_asks_no_network(tmp_path, monkeypatch):
    """D3: the identity the settle reads is the preflight with no network —
    the listing line is never asked (WR-team-records-7)."""
    import vsdd.state.preflight as preflight

    asked: list = []
    real = preflight._listing

    def listing(root, chosen, network):
        asked.append(network)
        return real(root, chosen, network)

    monkeypatch.setattr(preflight, "_listing", listing)
    p = team_project(tmp_path)
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "plan")
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve -- ship it")
    assert code == 0, err
    # every ask reads the preflight with no network (D3); the settle's own
    # flush reads it once more since ORCH-184, still offline
    assert asked and set(asked) == {False}, asked


def _standing_plan(p):
    """An approved twin of the cycle's open ``plan`` decision, stored in
    ``_standing``: the same bare id in a second cycle."""
    from vsdd.state import decisions
    from vsdd.state.decisions import _decision_path
    from vsdd.state.store import write_record

    standing = {
        "id": "plan.S-9.01", "kind": "plan", "status": "approved",
        "choice": "approve", "values": {}, "note": "",
        "digest": "", "opened": "2026-12-01T09:00:00Z", "follows": 1,
        "settled": "2026-12-01T09:30:00Z", "settled_by": "terminal",
        "settled_by_session": "",
    }
    write_record(_decision_path(p.root, "_standing", "plan.S-9.01"), standing,
                 cap=decisions.RECORD_CAP, schema="decision-record")


def test_bare_id_over_two_cycles_solo_tells_no_publish_note(tmp_path):
    """The two-cycle bare id, typed on a solo project: the open holder
    resolves before the settle and settles, and no publish note is told —
    with team use off nothing publishes (3.3, WR-team-records-2)."""
    p = rule_projects.story_project(tmp_path)
    from tests.unit import story_progress
    from vsdd.state.decisions import _decision_path
    from vsdd.state.store import read_record

    story_progress.decision_open(p.root, "plan")
    _standing_plan(p)
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve")
    assert code == 0, err
    text = json.dumps(rendered)
    assert "is recorded" in text, text
    assert "does not resolve" not in text, text
    assert "It is being published" not in text, text
    stored = read_record(_decision_path(p.root, CYCLE, "plan.S-9.01"),
                         "decision-record")
    assert stored["status"] == "approved", stored


def test_bare_id_over_two_cycles_publishes_keyed(tmp_path):
    """The two-cycle bare id, typed on a team clone: the open holder in
    c-1 resolves before the settle, the record settles, and the publish
    job is keyed by the qualified id — never the unresolved fallback
    (3.3, WR-team-records-2)."""
    p = team_project(tmp_path)
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "plan")
    _standing_plan(p)
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve")
    assert code == 0, err
    text = json.dumps(rendered)
    assert "does not resolve" not in text, text
    assert "It is being published" in text, text
    specs = _job_specs(p.root)
    settles = [one for one in specs
               if (one.get("args") or {}).get("settle") == f"plan.S-9.01@{CYCLE}"]
    assert settles, specs
    assert settles[0]["command"] == "sync"


def test_no_identity_refusal_and_remedy(tmp_path):
    """M-WHO, run as the typed caller runs it: the refusal names the two
    ``git config`` lines, and after them the typed command settles
    (3.3, WR-team-records-7)."""
    p = team_project(tmp_path)
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "plan")
    # The local override empties the name whatever the global one is.
    _git(p.root, "config", "user.name", "")
    _git(p.root, "config", "user.email", "")
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve")
    assert code == 10, err
    assert CLOSED_TAG + "no_identity" in err, err
    assert "git config user.name" in err, err
    assert "git config user.email" in err, err
    assert _job_specs(p.root) == [], _job_specs(p.root)
    # The remedy: the two lines, then the command again — settled, listed,
    # the publish job keyed.
    _git(p.root, "config", "user.name", "Ada Example")
    _git(p.root, "config", "user.email", "ada@example.test")
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve")
    assert code == 0, err
    text = json.dumps(rendered)
    assert "It is being published" in text, text
    assert _listed(p.root) == [f"plan.S-9.01@{CYCLE}"], _listed(p.root)


def test_not_open_sentence_is_told_once(tmp_path):
    """M-SETTLED, on the typed path: a decision the remote holds settled is
    refused with the one sentence naming the choice and the time — told
    once, not twice (WR-team-records-13)."""
    p = team_project(tmp_path)
    from tests.unit import story_progress
    from vsdd.state import decisions
    from vsdd.state.decisions import _decision_path
    from vsdd.state.store import read_record, write_record

    story_progress.decision_open(p.root, "plan")
    # The remote holds it settled: stored approved, nothing listed here.
    path = _decision_path(p.root, CYCLE, "plan.S-9.01")
    record = read_record(path, "decision-record")
    record.update({
        "status": "approved", "choice": "approve", "values": {}, "note": "",
        "settled": "2026-12-01T09:30:00Z", "settled_by": "terminal",
        "settled_by_person": "Other Person <other@example.test>",
        "settled_on": "0123456789abcdef",
    })
    write_record(path, record, cap=decisions.RECORD_CAP, schema="decision-record")
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve")
    assert code == 10, err
    assert CLOSED_TAG + "not_open" in err, err
    assert err.count("It was settled approve at ") == 1, err


def test_a_sweep_between_settle_and_resolution_keys_the_publish_job(tmp_path, monkeypatch):
    """The race the resolve-before-settle order guards (WR-team-records-C2-1):
    on a team clone a concurrent sync settles the id's publication and sweeps
    the list between the settle and the resolution — staged as a stand-in on
    ``settle_decision`` that settles and then takes the id out of
    ``sync.unpublished`` — and the job is still keyed ``plan.S-9.01@c-1``,
    the unresolved-id note untold. A bare id held by two cycles resolves to
    nothing once the settle has run, which is why the id is resolved first."""
    p = team_project(tmp_path)
    from tests.unit import story_progress
    import vsdd.state.decisions as decisions_module
    from vsdd.state.clone import clone_update

    story_progress.decision_open(p.root, "plan")
    _standing_plan(p)

    real_settle = decisions_module.settle_decision

    def settle_then_sweep(root, ident, *args, **kwargs):
        answer = real_settle(root, ident, *args, **kwargs)

        def sweep(record):  # the concurrent sync took the settled id out
            record.setdefault("sync", {})["unpublished"] = []

        clone_update(root, sweep)
        return answer

    monkeypatch.setattr(decisions_module, "settle_decision", settle_then_sweep)
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve")
    assert code == 0, err
    text = json.dumps(rendered)
    assert "does not resolve" not in text, text
    settles = [one for one in _job_specs(p.root)
               if (one.get("args") or {}).get("settle") == f"plan.S-9.01@{CYCLE}"]
    assert settles, _job_specs(p.root)


def test_an_unresolved_id_tells_the_note_on_a_team_clone_only(tmp_path, monkeypatch):
    """Reaching `_publish`'s unresolved-id branch (WR-team-records-C2-1): the
    resolution is refused once per project, the settle's own succeeding —
    on a team clone the fallback note is told and no job is registered; on a
    solo project team use is asked first and no note is told."""
    import vsdd.state.decisions as decisions_module

    real_resolve = decisions_module.resolve_decision
    seen: list = []

    def refuse_once_per_project(root, ident):
        if root not in seen:
            seen.append(root)
            raise ValueError("patched: the resolution is refused once")
        return real_resolve(root, ident)

    p = team_project(tmp_path / "team")
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "plan")
    solo = rule_projects.story_project(tmp_path / "solo")
    story_progress.decision_open(solo.root, "plan")

    # The patch is installed after the projects stand: the fixtures' own
    # settles of `brief` resolve too, and their calls are not this leg's.
    monkeypatch.setattr(decisions_module, "resolve_decision", refuse_once_per_project)

    code, err, rendered = call(str(p.root), "plan.S-9.01 approve")
    assert code == 0, err
    text = json.dumps(rendered)
    assert "does not resolve" in text, text
    assert _job_specs(p.root) == [], _job_specs(p.root)

    code, err, rendered = call(str(solo.root), "plan.S-9.01 approve")
    assert code == 0, err
    text = json.dumps(rendered)
    assert "is recorded" in text, text
    assert "does not resolve" not in text, text
