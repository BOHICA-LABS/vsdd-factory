"""The status section ``team`` and doctor's rows (plan team-sync 3.7;
``rp`` tests)."""

from __future__ import annotations

import json


from tests.unit._repo import make_project, set_keys
from tests.unit._team_sync import pair
from vsdd.state import status_report
from vsdd.state.clone import clone_new
from vsdd.state.status_team import SYNC_BYTES


def _head_seed() -> str:
    import hashlib

    return hashlib.sha256(b"seed").hexdigest()


def _synced_object(tmp_path):
    ns = pair(tmp_path)
    assert _run_sync(ns.origin) ["state"] == "synced"
    obj = status_report.status(ns.origin)
    return ns, obj


def _run_sync(root):
    from vsdd.state.sync import sync

    return sync(root, "sync")


def test_section_row_is_registered():
    ids = [section.id for section in status_report.SECTIONS]
    assert "team" in ids


def test_collect_key_states(tmp_path):
    """rp:* — the ``sync`` key by field, ``null`` without a record, the
    lists cut to five beside their ``_more`` counts."""
    ns, obj = _synced_object(tmp_path)
    key = obj["sync"]
    for field in ("clone", "label", "how", "state", "at", "ahead", "error", "newer_plugin"):
        assert field in key, field
    assert key["how"] == "switched"
    assert key["state"] == "synced"

    plain = make_project(tmp_path / "plain")
    bare_obj = status_report.status(plain)
    assert bare_obj["sync"] is None


def test_lists_cut_to_five(tmp_path):
    ns, _ = _synced_object(tmp_path)
    from vsdd.state.clone import clone_update

    def flood(record):
        record["aside"] = [
            {
                "path": f"cycles/c/decisions/d{index}.md",
                "kept": f"local/aside/{index}",
                "reason": "record_changed_on_both",
                "theirs_by": "R",
                "at": "2020-11-29T08:00:00Z",
            }
            for index in range(8)
        ]

    clone_update(ns.origin, flood)
    obj = status_report.status(ns.origin)
    key = obj["sync"]
    assert len(key["aside"]) == 5
    assert key["aside_more"] == 3


def test_key_bounded_at_sync_bytes(tmp_path):
    """RP8 / RS P8: the key's compact JSON stays under ``SYNC_BYTES``,
    ``error`` cut at 200 characters first."""
    ns, _ = _synced_object(tmp_path)
    from vsdd.state.clone import clone_update

    def flood(record):
        record["sync"]["error"] = "e" * 5000
        record["settled"] = [
            {"commit": f"{index:040x}", "carried": [], "request": "u" * 200,
             "accepted": True, "at": "2020-11-29T08:00:00Z"}
            for index in range(12)
        ]

    clone_update(ns.origin, flood)
    obj = status_report.status(ns.origin)
    key = dict(obj["sync"])
    size = len(json.dumps(key, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    assert size <= SYNC_BYTES, size


def test_problems_and_brief(tmp_path):
    ns, obj = _synced_object(tmp_path)
    from vsdd.state import status_team

    # a synced record with empty lists has no problems at all (finding
    # WR-team-sync-12: the old disjunction accepted any list of problems)
    problems = status_team.problems(ns.origin, obj)
    assert problems == [], problems
    lines = status_team.brief(obj, "sess")
    assert len(lines) == 1 and lines[0][0] == "problems"
    assert lines[0][1].startswith(
        f"Sync: synced of clone {obj['sync']['label']} at "
    ), lines
    # a non-synced state names its remedy, exactly the sync's own
    obj["sync"]["state"] = "unreachable"
    problems = status_team.problems(ns.origin, obj)
    assert problems == [
        {
            "code": "sync_unreachable",
            "text": "the last sync ended unreachable",
            "fix": "vsdd sync",
        }
    ], problems


def test_report_line(tmp_path):
    ns, obj = _synced_object(tmp_path)
    from vsdd.state import status_team

    lines = status_team.report(obj)
    assert lines and lines[0].startswith("Sync:")


def test_checks_preflight_without_network(tmp_path, monkeypatch):
    """The team checks measure the preflight with no network call — the
    briefing never fetches (T-FRESH; finding WR-team-sync-12, break B8:
    with the call's ``network=True`` this test passed while status
    fetched)."""
    ns, obj = _synced_object(tmp_path)
    from vsdd.state import status_team

    calls: list = []

    def spying(root, cfg, network=False, **kwargs):
        calls.append(network)
        return {"lines": []}

    monkeypatch.setattr("vsdd.state.preflight.run", spying)
    problems = status_team.checks(ns.origin, obj, None)
    assert problems == []
    assert calls == [False], calls


def test_a_refused_preflight_line_is_one_team_problem(tmp_path, monkeypatch):
    """WR-12 — the team checks turn each preflight line that is neither
    ``ok`` nor ``not_asked`` into exactly one ``team_<id>`` problem, with
    the line's own message (finding WR-team-sync-12: the stub of no lines
    left the rule unmeasured)."""
    ns, obj = _synced_object(tmp_path)
    from vsdd.state import status_team

    def stubbed(root, cfg, network=False, **kwargs):
        return {"lines": [
            {"id": "git-floor", "status": "ok", "message": ""},
            {"id": "remote", "status": "not_asked", "message": ""},
            {"id": "shallow", "status": "refused",
             "message": "the shallow line's own message"},
        ]}

    monkeypatch.setattr("vsdd.state.preflight.run", stubbed)
    problems = status_team.checks(ns.origin, obj, None)
    assert problems == [
        {
            "code": "team_shallow",
            "text": "the shallow line's own message",
            "fix": "/vsdd-factory:status --fix",
        }
    ], problems


def test_doctor_rows(tmp_path):
    """rp:doctor — the four rows; skipped with team use off; addresses show
    no password part (12 addresses, none of a password)."""
    from vsdd.doctor.checks_team import _hide

    origin = make_project(tmp_path, remote=True)
    set_keys(origin, "team", enabled=False)
    from vsdd.doctor import checks_team
    from vsdd.doctor.table import environment
    from vsdd.config import load
    from vsdd.project import find_project_root
    from pathlib import Path

    inv = type("Inv", (), {})()
    inv.root = find_project_root(origin, home=str(origin.parent / "home"))
    inv.start = Path(origin)
    inv.condition = "ready"
    inv.config = load(inv.root / ".factory" / "factory.toml")
    inv.caller_key = None
    inv.stdin_tty = True
    inv.plugin_root = origin  # any readable dir with a manifest would do
    inv.environ = {}
    env = environment(inv)
    lines = checks_team.preflight(env)
    assert all(line.status == "skipped" for line in lines)
    assert checks_team.rules(env)[0].status == "skipped"
    # the address hiding: both printed forms lose their user part
    assert _hide("https://ada:pw@example.com/org/repo.git") == "https://example.com/org/repo.git"
    assert _hide("ada@example.com:org/repo.git") == "example.com:org/repo.git"
    assert _hide("/usr/local/weird.sock") == ""
    # team on: the rules row names the tool's own limit
    set_keys(origin, "team", enabled=True)
    inv.config = load(inv.root / ".factory" / "factory.toml")
    env = environment(inv)
    assert "not measured" in checks_team.rules(env)[0].summary


def test_rp_lists_cut_from_where_the_schema_puts_them(tmp_path, monkeypatch):
    """rp:lists — seven entries in each list: cut to five beside the
    ``<name>_more`` counts, read from where the clone schema puts them
    (``unpublished`` and ``unknown`` under ``sync``, ``aside`` and
    ``settled`` at the top level; finding WR-team-sync-4: they were read
    at the top level, so every key list was empty)."""
    from vsdd.state.clone import CLONE_CAP
    from vsdd.state.store import state_dir_of, write_record

    root = tmp_path / "proj"
    root.mkdir()
    (root / ".factory" / "local").mkdir(parents=True)
    record = {
        "schema": 1,
        "id": "0123456789abcdef",
        "label": "lab",
        "created": "2026-11-30T00:00:00Z",
        "how": "joined",
        "sync": {
            "state": "synced",
            "at": "2026-11-30T00:00:00Z",
            "remote_head": "a" * 40,
            "ahead": 0,
            "unpublished": [f"decision-{i}" for i in range(7)],
            "unknown": [{"commit": str(i) * 40, "request": ""} for i in range(7)],
            "error": "",
        },
        "aside": [
            {"path": f"p{i}", "kept": f"local/aside/{i}", "reason": "record_changed_on_both",
             "theirs_by": "t", "at": "2026-11-30T00:00:00Z"}
            for i in range(7)
        ],
        "settled": [
            {"commit": str(i) * 40, "carried": [], "request": "", "accepted": True,
             "at": "2026-11-30T00:00:00Z"}
            for i in range(7)
        ],
    }
    write_record(state_dir_of(root) / "local" / "clone.json", record, cap=CLONE_CAP,
                 schema="clone")
    from vsdd.state import status_team

    key = status_team.collect(root, {})["sync"]
    for name in ("unpublished", "unknown", "aside", "settled"):
        # bounded at five, with the rest of the seven named by the count
        assert 0 < len(key[name]) <= 5, name
        assert key[f"{name}_more"] == 7 - len(key[name]), name
    out = status_team.problems(root, {"sync": key})
    codes = {problem["code"] for problem in out}
    assert {"sync_unpublished", "sync_unknown", "sync_aside", "sync_settled"} <= codes


def test_rp_corrupt_record_is_a_problem_with_the_removal(tmp_path):
    """A record that is there but does not read is `sync_corrupt`, read out
    of the section's one `sync` key, whose remedy removes the quoted path
    (findings WR-team-sync-4 and WR-team-sync-C1-7: the old answer put a
    second, top-level `corrupt` key beside `sync`, unquoted)."""
    root = tmp_path / "proj"
    (root / ".factory" / "local").mkdir(parents=True)
    (root / ".factory" / "local" / "clone.json").write_text("{not json", encoding="utf-8")
    from vsdd.state import status_team

    collected = status_team.collect(root, {})
    key = collected["sync"]
    assert isinstance(key, dict) and key["state"] == "corrupt"
    assert "corrupt" not in collected, "the section answers the sync key alone"
    assert "clone.json" in key["error"] and "'" in key["error"], key["error"]
    problems = status_team.problems(root, collected)
    assert problems and problems[0]["code"] == "sync_corrupt"
    assert "remove" in problems[0]["fix"]
    assert "'" in problems[0]["fix"], problems[0]["fix"]


def test_rp_aside_deletes_by_entry_past_retention(tmp_path, monkeypatch):
    """rp:aside — the repair deletes exactly the files of entries past
    ``state.retain_runs_days``, whose ``kept`` resolves to a regular file
    under ``.factory/local/aside/``, and drops their entries; an entry the
    record still names within retention is never touched (finding
    WR-team-sync-5: a folder-mtime walk deleted a named file)."""

    from vsdd.state import status_team
    from vsdd.state.clone import clone_update
    from vsdd.state.store import state_dir_of

    root = tmp_path / "proj"
    (root / ".factory" / "local" / "aside" / "fold").mkdir(parents=True)
    base = state_dir_of(root) / "local" / "aside"
    old_file = base / "fold" / "old.json"
    kept_file = base / "fold" / "kept.json"
    outsider = root / "outside.json"
    for f in (old_file, kept_file, outsider):
        f.write_text("x", encoding="utf-8")
    old_stamped = "2020-01-01T00:00:00Z"
    fresh_stamped = "2100-01-01T00:00:00Z"


    clone_new(root, how="joined", label="lab", remote_head="a" * 40)
    assert _read(root) is not None

    (base.parent / "aside2").mkdir()  # a sibling OF the aside folder
    aside2 = base.parent / "aside2" / "keep-me.json"
    aside2.write_text("sibling\n", encoding="utf-8")

    def seed(rec):
        rec["aside"] = [
            {"path": "old", "kept": "local/aside/fold/old.json",
             "reason": "record_changed_on_both", "theirs_by": "t", "at": old_stamped},
            {"path": "kept", "kept": "local/aside/fold/kept.json",
             "reason": "record_changed_on_both", "theirs_by": "t", "at": fresh_stamped},
            # a file in the aside folder's sibling: never the prefix's
            # tail (finding WR-team-sync-5)
            {"path": "sibling", "kept": "local/aside2/keep-me.json",
             "reason": "record_changed_on_both", "theirs_by": "t", "at": old_stamped},
            # a file already gone: the entry goes, no deletion
            {"path": "ghost", "kept": "local/aside/fold/ghost.json",
             "reason": "record_changed_on_both", "theirs_by": "t", "at": old_stamped},
        ]

    clone_update(root, seed)
    # an entry pointing outside the aside folder: nothing to delete there
    clone_update(root, lambda rec: rec["aside"].append(
        {"path": "far", "kept": "../../outside.json",
         "reason": "record_changed_on_both", "theirs_by": "t", "at": old_stamped}))
    monkeypatch.setattr(status_team, "_record", lambda base_root: {
        "aside": list(_read(root).get("aside", []))})

    repairs = {repair.id: repair for repair in status_team.REPAIRS}
    answer = repairs["team_aside"].run(root, {})
    assert answer["id"] == "team_aside" and answer["state"] == "done"
    assert not old_file.exists()
    assert kept_file.exists(), "a named entry inside retention keeps its file"
    assert outsider.exists(), "the resolution never leaves the aside folder"
    assert aside2.exists(), "the sibling of the aside folder is never the prefix's tail"
    record = _read(root)
    kept_paths = {entry.get("kept") for entry in record.get("aside", [])}
    assert "local/aside/fold/old.json" not in kept_paths
    assert "local/aside/fold/kept.json" in kept_paths
    assert "local/aside2/keep-me.json" in kept_paths, "the sibling's entry stands"
    assert "local/aside/fold/ghost.json" not in kept_paths, "a gone file's entry goes"


def _read(root):
    from vsdd.state.clone import clone_read

    return clone_read(root)


def test_rp_address_hiding(tmp_path):
    """rp:address — the two printed shapes lose their user part, a
    password that holds ``@`` leaks no tail, and any other form reads
    ``not shown`` (finding WR-team-sync-19)."""
    from vsdd.doctor.checks_team import _hide

    assert _hide("https://user:secret@host.example/repo.git") == "https://host.example/repo.git"
    # a password that holds '@': the cut is at the last @ before the host
    assert _hide("https://alice:pw@ded@host.example/x") == "https://host.example/x"
    assert _hide("ssh://git@server.org:2222/srv/r.git") == "ssh://server.org:2222/srv/r.git"
    assert _hide("ada@lab.example:state/repo") == "lab.example:state/repo"
    assert _hide("/mnt/file/path") == ""


def test_problems_for_missing_name_the_shared_push(tmp_path):
    """WR-3 — the problems entry for a record whose last sync ended
    `missing` names the restoring push to the record's remote, 'push
    shared' here (finding WR-team-sync-3: status passed remote '' and no
    test read the remedy's remote)."""
    ns, obj = _synced_object(tmp_path)
    from vsdd.state import status_team

    obj["sync"]["state"] = "missing"
    obj["sync"]["error"] = "the branch is gone"
    problems = status_team.problems(ns.origin, obj)
    problem = next(p for p in problems if p["code"] == "sync_missing")
    assert "push shared" in problem["fix"], problem["fix"]


def test_rp_aside_drops_a_lone_ghost_entry(tmp_path, monkeypatch):
    """WR-5 — an expired entry whose file is already gone, alone in the
    record, is dropped by the repair: the prune runs even when no file was
    removed (the old early return on ``removed`` alone kept it forever)."""
    from vsdd.state import status_team
    from vsdd.state.clone import clone_new, clone_update
    from vsdd.state.store import state_dir_of

    root = tmp_path / "proj"
    (root / ".factory" / "local" / "aside").mkdir(parents=True)
    clone_new(root, how="joined", label="lab", remote_head="a" * 40)

    def seed(rec):
        rec["aside"] = [
            {"path": "ghost", "kept": "local/aside/fold/ghost.json",
             "reason": "record_changed_on_both", "theirs_by": "t",
             "at": "2020-01-01T00:00:00Z"}
        ]

    clone_update(root, seed)
    assert not (state_dir_of(root) / "local" / "aside" / "fold" / "ghost.json").exists()
    monkeypatch.setattr(status_team, "_record", lambda base_root: {
        "aside": list(_read(root).get("aside", []))})

    repairs = {repair.id: repair for repair in status_team.REPAIRS}
    answer = repairs["team_aside"].run(root, {})
    assert answer["state"] == "nothing" and answer["removed"] == 0, answer
    kept = [entry.get("kept") for entry in _read(root).get("aside", [])]
    assert "local/aside/fold/ghost.json" not in kept, kept


def test_rewritten_fix_names_the_recorded_head(tmp_path):
    """ORCH-2066 — after a rewritten sync the status's problem and its Fix
    carry the head the record keeps (R0), and the remedy prints no push
    whose source is empty: that push deletes the branch on the remote when
    the line is typed. Every printed line here is read, never typed against
    anything but the pair's own bare repository."""
    import subprocess

    from vsdd.state import status_team
    from vsdd.state.clone import clone_read
    from vsdd.state.sync import remedy as sync_remedy

    ns = pair(tmp_path)
    assert _run_sync(ns.origin)["state"] == "synced"
    r0 = clone_read(ns.origin)["sync"]["remote_head"]
    assert r0, "the record holds no remote_head"
    # the remote loses r0: a teammate's forced rewind of the state branch
    new_tip = subprocess.run(
        ["git", "-C", str(ns.bare), "rev-parse", f"{r0}^"],
        capture_output=True, text=True)
    assert new_tip.returncode == 0, new_tip.stderr
    rewound = subprocess.run(
        ["git", "-C", str(ns.bare), "update-ref",
         "refs/heads/factory-artifacts", new_tip.stdout.strip()],
        capture_output=True, text=True)
    assert rewound.returncode == 0, rewound.stderr
    answer = _run_sync(ns.origin)
    assert answer["state"] == "rewritten", answer

    obj = status_report.status(ns.origin)
    problems = [one for one in status_team.problems(ns.origin, obj)
                if one["code"] == "sync_rewritten"]
    assert problems, obj
    fix = problems[0]["fix"]
    # the Fix names R0 where the record holds it, and no push whose source
    # is empty stands in any arm of the remedy
    assert r0 in fix, fix
    assert "push shared :" not in fix, fix

    # a result that holds no commit at all: the remedy says what a person
    # does, and prints no push
    assert sync_remedy({"state": "rewritten", "remote": "shared",
                        "head": "", "built_on": ""}) == "vsdd sync"
    # a rewritten state whose record holds no head at all (the plain
    # project keeps no record): the remedy prints no push
    plain = make_project(tmp_path / "plain-no-record")
    problems = status_team.problems(
        plain, {"sync": {"state": "rewritten", "remote": "shared",
                         "error": "the state branch was rewound"}})
    assert problems[0]["fix"] == "vsdd sync", problems
