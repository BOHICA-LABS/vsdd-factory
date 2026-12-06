"""T-MINT at the five minting sites (plan widen/wave-5/team-mint.md 7,
the ``s`` row): the kinds tie, ``MS.through``'s table, the one id a
request is answered by, the race on a pair of clones, and the refusals.

Shared builders of the unit's tests: the fixture ``mint_pair`` is the
unit's support module, registered below, so no test module binds the name
an import would shadow (WR-team-mint-10); the dispatch helper ``run_vsdd``
and ``git`` are this module's, imported by the unit's other files."""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

from tests.unit._repo import make_project, set_keys

pytest_plugins = ["tests.unit.team_mint_fixtures"]

__all__ = ["git", "run_vsdd"]


def git(root: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], check=check,
                          capture_output=True, text=True)
    return done.stdout.strip()


def run_vsdd(root, *args: str, environ: dict | None = None):
    """One ``vsdd`` call through the dispatcher, in process; (code, json)."""
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *args], stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": str(Path(root).parent), **(environ or {})},
    )
    printed = out.getvalue()
    return code, (json.loads(printed) if printed.strip() else {})


def load_check():
    """``tools/check.py``, the one home of ``design_path``."""
    path = Path(__file__).resolve().parents[2] / "tools" / "check.py"
    spec = importlib.util.spec_from_file_location("_vsdd_check_tools", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _today() -> str:
    from vsdd.state.store import now as now_stamp

    return now_stamp()[:10]


def _prepare_step(root, question="Does the fold hold?"):
    from tests.unit import test_registers_spikes_support as sup

    return sup.prepare(root, question)


# ---------------------------------------------------------------- the tests --


def test_s_kinds_tie():
    """KINDS holds the six kinds T-MINT's ``runs`` cell names and no other
    (plan 1.3), read through ``design_path`` — never a path built from
    ``rewrite/spec``."""
    import tomllib

    check = load_check()
    table = tomllib.loads(
        check.design_path("tables/work-claim-checks.toml").read_text(encoding="utf-8")
    )
    runs = table["T-MINT"]["runs"]
    from vsdd.state import mint_sites

    assert set(mint_sites.KINDS) == {
        "epic", "change-request", "idea", "spike-ledger-entry",
        "review-report", "story",
    }
    for word, kind in (("epic", "epic"), ("change request", "change-request"),
                       ("idea", "idea"), ("spike", "spike-ledger-entry"),
                       ("review report", "review-report"),
                       ("a story", "story")):
        assert word in runs, word
        assert kind in mint_sites.KINDS, kind
    assert "E-0" in runs, "the standing epic's stories are the only stories"
    assert mint_sites.minted("story", "0")
    assert not mint_sites.minted("story", "1")
    assert not mint_sites.minted("epic", "0")
    assert mint_sites.minted("review-report", "2026-12-03-code")
    assert not mint_sites.minted("contract", "")


def test_s_through_each_path_of_the_table(monkeypatch):
    """3.1's table with a stand-in ``mint``: every path's keys and types;
    ``found`` is asked only after the mint failed."""
    from vsdd.state import mint_sites, minting

    render = lambda ident: (".factory/x.md", b"x")  # noqa: E731

    def result_ok(state="minted", ident="E-1", path=".factory/stories/E-1/epic.md"):
        return {"ok": True, "state": state, "id": ident, "path": path,
                "commit": "c", "error": "", "remedy": ""}

    def result_not(state, error="", remedy=""):
        return {"ok": False, "state": state, "id": "", "path": "",
                "commit": "", "error": error, "remedy": remedy}

    order = []

    def mint_ok(root, kind, group, values, given_render, *, run=""):
        assert kind == "epic" and group == ""
        assert dict(values) == {"title": "t"} and run == "r-1"
        return result_ok()

    monkeypatch.setattr(minting, "mint", mint_ok)
    result = mint_sites.through("root", "epic", "", {"title": "t"}, render, run="r-1")
    assert result["ok"] is True and result["state"] == "minted"
    assert result["id"] == "E-1" and result["path"] == ".factory/stories/E-1/epic.md"
    assert result["error"] == "" and result["remedy"] == ""
    assert set(result) == {"ok", "state", "id", "path", "error", "remedy"}
    assert all(isinstance(result[k], str)
               for k in ("state", "id", "path", "error", "remedy"))

    def mint_recovered(root, kind, group, values, given_render, *, run=""):
        return result_ok(state="recovered", ident="CR-001",
                         path=".factory/requests/CR-001.md")

    monkeypatch.setattr(minting, "mint", mint_recovered)
    result = mint_sites.through("root", "change-request", "", {}, render)
    assert result["ok"] is True and result["state"] == "recovered"

    def mint_refused(root, kind, group, values, given_render, *, run=""):
        order.append("mint")
        return result_not("refused", error="the remote is away", remedy="vsdd sync")

    def found():
        order.append("found")
        return "CR-001", ".factory/requests/CR-001.md"

    monkeypatch.setattr(minting, "mint", mint_refused)
    result = mint_sites.through("root", "change-request", "", {}, render, found=found)
    assert result["ok"] is True and result["state"] == "found"
    assert result["id"] == "CR-001" and result["path"] == ".factory/requests/CR-001.md"
    assert order == ["mint", "found"], "found is asked after the mint failed"

    result = mint_sites.through("root", "idea", "", {}, render, found=lambda: None)
    assert result["ok"] is False and result["state"] == "refused"
    assert result["error"] == "the remote is away" and result["remedy"] == "vsdd sync"

    def mint_render_refused(root, kind, group, values, given_render, *, run=""):
        return result_not("refused", error="the specification set is locked")

    monkeypatch.setattr(minting, "mint", mint_render_refused)
    result = mint_sites.through("root", "epic", "", {}, render)
    assert result["ok"] is False and result["state"] == "refused"
    # a render refusal keeps the site's own answer: no invented remedy
    # hangs off a state only a person settles (WR-team-mint-8)
    assert result["error"] == "the specification set is locked"
    assert result["remedy"] == "", result

    def mint_unpushed(root, kind, group, values, given_render, *, run=""):
        return result_not("unpushed", error="the push got no answer",
                          remedy="vsdd sync")

    monkeypatch.setattr(minting, "mint", mint_unpushed)
    result = mint_sites.through("root", "idea", "", {}, render)
    assert result["ok"] is False and result["state"] == "unpushed"
    assert result["remedy"] == "run the same command again", result

    monkeypatch.setattr(minting, "mint",
                        lambda *a, **k: result_not("busy", error="five rounds"))
    result = mint_sites.through("root", "idea", "", {}, render)
    assert result["ok"] is False and result["state"] == "busy"
    # a remedy on every not-ok path (WR-team-mint-8): the mint that names
    # none carries the one remedy that settles any state — the same command
    assert result["remedy"] == "run the same command again", result

    def mint_boom(root, kind, group, values, given_render, *, run=""):
        raise RuntimeError("the sync blew up")

    monkeypatch.setattr(minting, "mint", mint_boom)
    result = mint_sites.through("root", "idea", "", {}, render)
    assert result["ok"] is False and result["state"] == "failed"
    assert "the sync blew up" in result["error"]
    assert result["remedy"] == "run the same command again", result

    def found_boom():
        raise RuntimeError("the finder blew up")

    monkeypatch.setattr(minting, "mint",
                        lambda *a, **k: result_not("refused"))
    result = mint_sites.through("root", "idea", "", {}, render, found=found_boom)
    assert result["ok"] is False and result["state"] == "failed"
    assert "the finder blew up" in result["error"]
    assert result["remedy"] == "run the same command again", result


def test_s_line_names_state_fault_and_remedy():
    from vsdd.state import mint_sites

    text = mint_sites.line({"state": "refused", "error": "the remote is away",
                            "remedy": "vsdd sync"})
    assert text == "no id was taken (refused): the remote is away; vsdd sync"
    bare = mint_sites.line({"state": "busy", "error": "", "remedy": ""})
    assert bare == "no id was taken (busy):"


def test_s_same_id(mint_pair, tmp_path):
    """Section 7's table: each site's own allocator and
    ``artifacts.next_id`` over one tree, team use off and on; a gap is
    never filled."""
    from vsdd.config import load as load_config
    from vsdd.state import catalogue, registers, requests as requests_store, spikes
    from vsdd.state.artifacts import next_id

    ns = mint_pair
    root = ns.origin
    solo = make_project(tmp_path / "solo")
    set_keys(solo, "team", enabled=False)
    for tree in (root, solo):
        config = load_config(tree / ".factory" / "factory.toml")
        epic = catalogue.stamp(tree, "epic", name="",
                               values={"title": "One", "cycle": "c-1"},
                               config=config)
        assert epic["id"] == "E-1", epic
        story = catalogue.stamp(tree, "story", name="0",
                                values={"title": "S", "cycle": "c-1", "kind": "fix",
                                        "priority": "P1", "criticality": "medium",
                                        "contracts": ""},
                                config=config)
        assert story["id"] == "S-0.01", story
        got = requests_store.request_new(tree, title="CR", body="b\n")
        assert got["id"] == "CR-001", got
        run_id, key = _prepare_step(tree)
        opened = spikes.spike_open(
            tree, run_id=run_id, step=key, question_file=None, name="", ref="",
            asker_type="", config=config,
            marker={"agent_id": "a-one", "session_id": "s", "cwd": str(tree)},
        )
        assert opened["ledger_id"] == "SP-001", opened
        if tree is root:
            continue
        # a gap is never filled: ID-001 and ID-003 stand, the next is ID-004
        ideas_dir = tree / ".factory" / "ideas"
        ideas_dir.mkdir(parents=True, exist_ok=True)
        (ideas_dir / "ID-003.md").write_text(
            "---\nid: ID-003\ntitle: Gap\nstatus: proposed\nscore: \"1.00\""
            "\ndecided: 2026-12-01\n---\n", encoding="utf-8")
        assert registers._next_idea_number(tree / ".factory" / "ideas") == 4
        # SP-002 in the ledger, SP-005 walled: the next is SP-006
        for place, ident in (("spikes", "SP-002"),
                             ("holdout/evaluations/_spikes", "SP-005")):
            path = tree / ".factory" / place / f"{ident}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                "---\n"
                f"id: {ident}\nquestion: q\nasker: dispatch\nasker_type: main\n"
                "read_deny: []\nagent: a\nrun: r\nref: \n"
                "opened: 2026-12-01T00:00:00Z\n"
                "minutes: 10\nworktree: \nbranch: \nname: \nquestion_hash: abc\n"
                "sessions: []\n---\n", encoding="utf-8")
        assert spikes._next_id(tree) == "SP-006"
        # the two allocators agree with the artifacts table's own counter
        # (s:same_id, plan 7): idea and spike counters are next_id's answers
        assert next_id(tree, "idea", "") == "ID-004"
        assert next_id(tree, "spike-ledger-entry", "") == "SP-006"
        assert registers._next_idea_number(tree / ".factory" / "ideas") == \
            int(next_id(tree, "idea", "").rsplit("-", 1)[1])
        assert spikes._next_id(tree) == next_id(tree, "spike-ledger-entry", "")
        # a report 2026-12-01-security-4 and today's -1: the next is -2
        today = _today()
        reviews_dir = tree / ".factory" / "reviews"
        reviews_dir.mkdir(parents=True, exist_ok=True)
        for ident in ("2026-12-01-security-4", f"{today}-security-1"):
            (reviews_dir / f"{ident}.md").write_text(
                "---\ncommit: \n---\n", encoding="utf-8")
        assert next_id(tree, "review-report", f"{today}-security") == \
            f"{today}-security-2"


def test_s_stamp_race(mint_pair):
    """Ordinary use 1: ``vsdd new epic`` on A and B; two ids, both files on
    the remote, no path added twice."""
    from vsdd.state.sync import sync as run_sync

    ns = mint_pair
    code_a, reply_a = run_vsdd(ns.origin, "new", "epic", "title=Race epic",
                               "cycle=c-1", "--json")
    assert code_a == 0, reply_a
    code_b, reply_b = run_vsdd(ns.clone, "new", "epic", "title=Race epic",
                               "cycle=c-1", "--json")
    assert code_b == 0, reply_b
    assert reply_a["id"] != reply_b["id"], (reply_a, reply_b)
    assert reply_a["created"] is True and reply_b["created"] is True
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    for path in (reply_a["path"], reply_b["path"]):
        assert (ns.origin / path).exists(), path
        assert (ns.clone / path).exists(), path


def test_s_ideas(mint_pair):
    """Ordinary use 2: three candidates on A while B registers one of the
    same titles; B's is a duplicate on A, the others get ids no clone
    holds."""
    from vsdd.config import load as load_config
    from vsdd.state import registers

    ns = mint_pair
    root = ns.origin
    config = load_config(root / ".factory" / "factory.toml")
    shared = "Same idea the clones share"
    # `idea register` is a run command: its call carries the key of a caller
    # of this clone, as a run command's calls do (the join's entry ORCH-386)
    from tests.unit.survey_plan_project import caller_key

    code_b, reply_b = run_vsdd(ns.clone, "idea", "register",
                               "--idea-uri",
                               json.dumps({"title": shared, "summary": "b",
                                           "score": 2}),
                               "--json",
                               environ={"VSDD_CALLER": caller_key(ns.clone)})
    assert code_b == 0, reply_b
    candidates = [
        {"title": shared, "summary": "from A", "score": 1},
        {"title": "First of A", "summary": "one", "score": 1.5},
        {"title": "Second of A", "summary": "two", "score": 2},
    ]
    answer = registers.register_ideas(root, candidates, config=config)
    assert answer["ok"] is True, answer
    by_title = {row["title"]: row for row in answer["ideas"]}
    assert by_title[shared]["outcome"] == "duplicate", by_title
    assert by_title[shared]["id"] == reply_b["ideas"][0]["id"], by_title
    assert by_title["First of A"]["outcome"] == "registered"
    assert by_title["Second of A"]["outcome"] == "registered"
    assert by_title["First of A"]["id"] == "ID-002", by_title


def test_s_review(mint_pair):
    """Ordinary use 6: ``vsdd review prepare security`` on A and B on one
    day: two report paths, each holding the shipped skeleton."""
    from vsdd.state import catalogue
    from vsdd.state.artifacts import registry

    ns = mint_pair
    code_a, reply_a = run_vsdd(ns.origin, "review", "prepare", "security",
                               "--json")
    assert code_a == 0, reply_a
    code_b, reply_b = run_vsdd(ns.clone, "review", "prepare", "security",
                               "--json")
    assert code_b == 0, reply_b
    assert reply_a["report"] != reply_b["report"], (reply_a, reply_b)
    skeleton = catalogue.skeleton(None, registry().kinds["review-report"])
    for clone, reply in ((ns.origin, reply_a), (ns.clone, reply_b)):
        text = (clone / reply["report"]).read_text(encoding="utf-8")
        assert text == skeleton, reply
    _ = code_a, code_b


_REVIEW_METHODS = (
    "review-diff", "review-extraction", "review-specs", "review-stories",
    "review-story-diff", "review-system", "security-review", "ui-review")


def test_s_review_methods_say_the_skeleton():
    """Every review method's report step — the step that begins ``Only
    when the task gives a report path`` — holds, word for word, the
    sentence that tells the reviewer the path already holds the report's
    skeleton: the unit's half of the join (ORCH-582), unpinned before
    (widen-team-mint-r3-C1-1)."""
    methods = (Path(__file__).resolve().parents[2] / "plugins"
               / "vsdd-factory" / "methods")
    sentence = ("With team use on, the path already holds the report's "
                "skeleton: read it, then write the report over it.")
    step_start = "Only when the task gives a report path"
    for name in _REVIEW_METHODS:
        lines = (methods / f"{name}.md").read_text(encoding="utf-8").splitlines()
        steps = [one for one in lines
                 if one.lstrip("0123456789. ").startswith(step_start)]
        assert len(steps) == 1, (name, steps)
        assert sentence in steps[0], (name, steps[0])


def _rival_inside_push(monkeypatch, fire):
    """Fire the rival in the window between the mint's sync and its push —
    the commit is built there — so the rival's landing is only measured by
    ``push_commit``'s first listing, whatever it names (the window the
    verdict was judged against the listing, not against the head the push
    was built on; WR-team-mint-4)."""
    from vsdd.state import minting

    real_commit = minting._file_commit
    armed = []

    def committing(*args, **kwargs):
        if not armed:
            armed.append(True)
            fire()
        return real_commit(*args, **kwargs)

    monkeypatch.setattr(minting, "_file_commit", committing)
    return armed


def test_s_stamp_rival_inside_push(mint_pair, monkeypatch):
    """Row 1 raced (WR-team-mint-3, WR-team-mint-4): B's epic lands while
    A's mint is between its sync and its push; the lost race repeats from
    the sync and A takes the next number — never a refusal on the stale
    lease."""
    from vsdd.config import load as load_config
    from vsdd.state import catalogue

    ns = mint_pair

    def rival():
        config_b = load_config(ns.clone / ".factory" / "factory.toml")
        stamped = catalogue.stamp(ns.clone, "epic", name="",
                                  values={"title": "Rival of B", "cycle": "c-1"},
                                  config=config_b)
        assert stamped["id"] == "E-1", stamped

    _rival_inside_push(monkeypatch, rival)
    code, reply = run_vsdd(ns.origin, "new", "epic", "title=Late of A",
                           "cycle=c-1", "--json")
    assert code == 0, reply
    assert reply["id"] == "E-2", reply
    assert reply["created"] is True, reply


def test_s_ideas_rival_first(mint_pair):
    """The refused gap (WR-team-mint-1): A registers, then B registers a
    different title from a mount that does not hold A's idea yet — the
    mint's sync brings A's file in and B's render derives its own path from
    the id the mint took, so B answers the next number, never the planned
    path that exists already."""
    from vsdd.config import load as load_config
    from vsdd.state import registers

    ns = mint_pair
    # the run command's caller key, as in test_s_ideas (ORCH-386)
    from tests.unit.survey_plan_project import caller_key

    code_a, reply_a = run_vsdd(ns.origin, "idea", "register", "--idea-uri",
                               json.dumps({"title": "Alpha by A", "summary": "a",
                                           "score": 1}), "--json",
                               environ={"VSDD_CALLER": caller_key(ns.origin)})
    assert code_a == 0, reply_a
    config = load_config(ns.clone / ".factory" / "factory.toml")
    answer = registers.register_ideas(
        ns.clone, [{"title": "Beta by B", "summary": "b", "score": 1}],
        config=config)
    assert answer["ok"] is True, answer
    assert answer["ideas"][0]["id"] == "ID-002", answer
    assert answer["ideas"][0]["outcome"] == "registered", answer


def test_s_ideas_rival_inside_push(mint_pair, monkeypatch):
    """Row 2 raced: B registers a different title while A's mint is between
    its sync and its push; A repeats from the sync with the number taken
    again (the id minted from the fetched tree, the path derived from it),
    and B's idea is no second file of one path."""
    from vsdd.config import load as load_config
    from vsdd.state import registers

    ns = mint_pair

    def rival():
        config_b = load_config(ns.clone / ".factory" / "factory.toml")
        answer = registers.register_ideas(
            ns.clone, [{"title": "Alpha inside the push", "summary": "b",
                        "score": 2}], config=config_b)
        assert answer["ok"] is True, answer

    _rival_inside_push(monkeypatch, rival)
    config = load_config(ns.origin / ".factory" / "factory.toml")
    answer = registers.register_ideas(
        ns.origin, [{"title": "Beta against the rival", "summary": "a",
                     "score": 1}], config=config)
    assert answer["ok"] is True, answer
    row = answer["ideas"][0]
    assert row["outcome"] == "registered", answer
    assert row["id"] == "ID-002", answer
    assert row["path"] == ".factory/ideas/ID-002.md", answer


def test_s_ideas_duplicate_needs_no_mint(mint_pair, monkeypatch):
    """Row 2, one clone: a title the register already holds is answered
    from the planning alone — the mint is never called for it
    (WR-team-mint-3; the break ``tm-reg-hit-none``)."""
    from vsdd.config import load as load_config
    from vsdd.state import minting, registers

    ns = mint_pair
    root = ns.origin
    config = load_config(root / ".factory" / "factory.toml")
    candidate = [{"title": "Held twice on one clone", "summary": "s",
                  "score": 1}]
    first = registers.register_ideas(root, candidate, config=config)
    assert first["ok"] is True and first["registered"] == 1, first

    def no_mint(*a, **k):
        raise AssertionError("the mint ran for a title the clone holds")

    monkeypatch.setattr(minting, "mint", no_mint)
    again = registers.register_ideas(root, candidate, config=config)
    assert again["ok"] is True, again
    row = again["ideas"][0]
    assert row["outcome"] == "duplicate", row
    assert row["id"] == "ID-001", row


def test_s_requests_rival_inside_push(mint_pair, monkeypatch):
    """Row 3 raced: B's request lands while A's mint is between its sync
    and its push; A repeats and takes CR-002."""
    from vsdd.state import requests as requests_store

    ns = mint_pair

    def rival():
        record = requests_store.request_new(ns.clone, title="Rival request",
                                            body="b\n")
        assert record["id"] == "CR-001", record

    _rival_inside_push(monkeypatch, rival)
    record = requests_store.request_new(ns.origin, title="Later request",
                                        body="a\n")
    assert record["id"] == "CR-002", record


def test_s_review_rival_inside_push(mint_pair, monkeypatch):
    """Row 6 raced: B's report path is minted while A's mint is between its
    sync and its push; A repeats and takes the date's second report."""
    from vsdd.state.cmd_review import _report_path

    ns = mint_pair

    def rival():
        path = _report_path(ns.clone, "security")
        assert path == ".factory/reviews/2026-12-02-security-1.md" \
            or path.endswith("security-1.md"), path

    _rival_inside_push(monkeypatch, rival)
    path = _report_path(ns.origin, "security")
    assert path.endswith("security-2.md"), path


def test_s_site_busy(mint_pair):
    """A busy ``flush.lock`` at the minted register's planning answers code
    ``busy``, exit 1, as with team use off — never an internal error
    (WR-team-mint-5). The lock is held by another thread: the generator is
    re-entrant in one process per thread."""
    import threading

    from vsdd.config import load as load_config
    from vsdd.state import registers, store

    ns = mint_pair
    config = load_config(ns.origin / ".factory" / "factory.toml")
    held = threading.Event()
    release = threading.Event()

    def holder():
        with store.locked(ns.origin, "flush.lock"):
            held.set()
            release.wait(10)

    worker = threading.Thread(target=holder)
    worker.start()
    try:
        assert held.wait(10), "the holding thread took the lock"
        answer = registers.register_ideas(
            ns.origin, [{"title": "Busy idea", "summary": "s", "score": 1}],
            config=config, wait=0.1)
    finally:
        release.set()
        worker.join(10)
    assert answer["ok"] is False and answer["code"] == "busy", answer


def _spawn_epic(plugin_bin, clone, title, environment):
    import subprocess as _subprocess

    return _subprocess.Popen(
        ["sh", str(plugin_bin), "-C", str(clone), "new", "epic", title,
         "cycle=c-1", "--json"],
        stdout=_subprocess.PIPE, stderr=_subprocess.PIPE, text=True,
        env=environment,
    )


def test_s_stamp_two_processes(mint_pair, tmp_path):
    """Row 1 through ``bin/vsdd`` as two real processes started at once,
    one on each clone, single shot: two distinct ids, both files on the
    remote, no path added twice (WR-team-mint-3). Single shot the race
    meets the record-write race of WR-team-mint-F1-1, which team-records'
    second round repaired (ORCH-359, state/sync.py): the loser's sync no
    longer stays stuck, and this test holds that repair."""
    import os as _os

    ns = mint_pair
    plugin_bin = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"
    environment = dict(_os.environ, HOME=str(tmp_path))
    jobs = [(ns.origin, "title=Raced process A"),
            (ns.clone, "title=Raced process B")]
    # both processes are spawned before either is waited for: they run at
    # once, single shot, and the test asserts the race's answer as it lands
    running = [_spawn_epic(plugin_bin, clone, title, environment)
               for clone, title in jobs]
    answers = []
    for job in running:
        out, err = job.communicate(timeout=120)
        assert job.returncode == 0, (out, err)
        answers.append(json.loads(out))
    assert answers[0]["id"] != answers[1]["id"], answers
    from vsdd.state.sync import sync as run_sync

    assert run_sync(ns.origin, "sync")["state"] == "synced"
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    paths = [one["path"] for one in answers]
    assert len(set(paths)) == len(paths), paths
    for path in paths:
        assert (ns.origin / path).exists(), path
        assert (ns.clone / path).exists(), path


def test_s_lost(mint_pair, monkeypatch):
    """Ordinary use 7: the push's answer is lost at the stamp and the
    register sites; the command again returns the same id."""
    from vsdd.config import load as load_config
    from vsdd.state import catalogue, registers
    from vsdd.state.sync_push import push_commit
    from vsdd.state import sync_push

    ns = mint_pair
    root = ns.origin
    real_push = push_commit

    def pushing_then_unknown(inner_root, commit, *, built_on, remote, timeout):
        done = real_push(inner_root, commit, built_on=built_on, remote=remote,
                         timeout=timeout)
        if done["verdict"] == "accepted":
            return {"verdict": "unknown", "remote_head": done["remote_head"],
                    "error": "the answer was lost"}
        return done

    config = load_config(root / ".factory" / "factory.toml")
    monkeypatch.setattr(sync_push, "push_commit", pushing_then_unknown)
    with pytest.raises(catalogue.ArtifactError) as raised:
        catalogue.stamp(root, "epic", name="",
                        values={"title": "Lost epic", "cycle": "c-1"},
                        config=config)
    assert "no id was taken (unpushed)" in str(raised.value), raised.value
    answer = registers.register_ideas(
        root, [{"title": "Lost idea", "summary": "s", "score": 1}],
        config=config)
    assert answer["ok"] is False and answer["code"] == "not_minted", answer
    assert "no id was taken (unpushed)" in answer["error"], answer
    monkeypatch.undo()
    # the command again: the opening sync settles the entry, the same id
    again = catalogue.stamp(root, "epic", name="",
                            values={"title": "Lost epic", "cycle": "c-1"},
                            config=config)
    assert again["id"] == "E-1" and again["created"] is True, again
    # a second lost answer, its keys reordered, is recovered by the first
    # ordering: the digest is taken in the kind's own field order
    # (WR-team-mint-9)
    monkeypatch.setattr(sync_push, "push_commit", pushing_then_unknown)
    with pytest.raises(catalogue.ArtifactError) as raised:
        catalogue.stamp(root, "epic", name="",
                        values={"cycle": "c-1", "title": "Lost epic"},
                        config=config)
    assert "no id was taken (unpushed)" in str(raised.value), raised.value
    monkeypatch.undo()
    back = catalogue.stamp(root, "epic", name="",
                           values={"title": "Lost epic", "cycle": "c-1"},
                           config=config)
    assert back["id"] == "E-2" and back["created"] is True, back
    assert not (root / ".factory" / "stories" / "E-3").exists(), back
    answer = registers.register_ideas(
        root, [{"title": "Lost idea", "summary": "s", "score": 1}], config=config)
    assert answer["ok"] is True, answer
    assert answer["ideas"][0]["id"] == "ID-001", answer


def test_s_refused(mint_pair):
    """Ordinary use R: offline, each site's own refusal form with M-MINT,
    nothing in the mount; then the remedy and the command again."""
    from vsdd.config import load as load_config
    from vsdd.state import catalogue, registers, requests as requests_store
    from vsdd.state.cmd_review import _report_path

    ns = mint_pair
    root = ns.origin
    gone = ns.origin.parent / "away.git"
    # the clone record names the host address; unmap it and the remote named
    # there is unreachable, which is what being offline is
    instead_of = f"url.{ns.bare}.insteadOf"
    held = git(root / ".factory", "config", "--get", instead_of)
    git(root / ".factory", "remote", "set-url", "shared", str(gone))
    git(root / ".factory", "config", "--unset", instead_of)
    try:
        config = load_config(root / ".factory" / "factory.toml")
        head = git(root / ".factory", "rev-parse", "HEAD")
        with pytest.raises(catalogue.ArtifactError) as raised:
            catalogue.stamp(root, "epic", name="",
                            values={"title": "Gone", "cycle": "c-1"},
                            config=config)
        assert "no id was taken" in str(raised.value), raised.value
        assert "vsdd sync" in str(raised.value), raised.value
        answer = registers.register_ideas(
            root, [{"title": "Gone idea", "summary": "s", "score": 1}],
            config=config)
        assert answer["ok"] is False and answer["code"] == "not_minted", answer
        assert "no id was taken" in answer["error"], answer
        with pytest.raises(registers.StoreRefused) as raised:
            requests_store.request_new(root, title="Gone request",
                                       body="b\n")
        assert raised.value.code == "not_minted", raised.value
        with pytest.raises(registers.StoreRefused) as raised:
            _report_path(root, "security")
        assert raised.value.code == "not_minted", raised.value
        # the command itself, through the dispatcher: the refusal is the
        # command's answer, ok false at exit 1 with M-MINT in the error —
        # never an internal error (WR-team-mint-5)
        code, reply = run_vsdd(root, "review", "prepare", "security", "--json")
        assert code == 1, reply
        assert reply["ok"] is False, reply
        assert "no id was taken" in reply["error"], reply
        # the two other lenses' refusals through the dispatcher, the guard
        # the two other return sites of _report_refusal owe (WR-team-mint-5):
        # `diff` with the pair's develop as its base, `code` on a story with
        # a worktree and a closure base — each exit 1, ok false, 'no id was
        # taken', never the exit 2 of a StoreRefused raised through
        code, reply = run_vsdd(root, "review", "prepare", "diff", "--json")
        assert code == 1, reply
        assert reply["ok"] is False, reply
        assert "no id was taken" in reply["error"], reply
        from vsdd.state import cycles as cycles_store

        story_base = git(root, "rev-parse", "develop")
        story_tree = root / ".worktrees" / "S-9.01"
        git(root, "worktree", "add", "-q", "-b", "story/S-9.01",
            str(story_tree), story_base)
        # the pair's project holds no open cycle: the closure stands under
        # the standing cycle, which closure_find reads beside the open ones
        cycles_store.closure_update(
            root, "_standing", "story", "S-9.01",
            lambda record: record.setdefault("delivery", {}).update(
                {"base": story_base,
                 "head": git(story_tree, "rev-parse", "HEAD")}))
        code, reply = run_vsdd(root, "review", "prepare", "code", "S-9.01",
                               "--json")
        assert code == 1, reply
        assert reply["ok"] is False, reply
        assert "no id was taken" in reply["error"], reply
        assert git(root / ".factory", "rev-parse", "HEAD") == head
        assert not (root / ".factory" / "reviews").is_dir()
        assert not (root / ".factory" / "ideas" / "ID-001.md").exists()
    finally:
        git(root / ".factory", "remote", "set-url", "shared", held)
        git(root / ".factory", "config", instead_of, held)
    # the remedy, run as a person runs it; then the command passes
    code, _synced = run_vsdd(root, "sync", "--json")
    assert code == 0, _synced
    code, reply = run_vsdd(root, "review", "prepare", "security", "--json")
    assert code == 0 and reply["ok"] is True, reply
    assert reply["report"].endswith("security-1.md"), reply
    stamped = catalogue.stamp(root, "epic", name="",
                              values={"title": "Gone", "cycle": "c-1"},
                              config=load_config(root / ".factory" / "factory.toml"))
    assert stamped["id"] == "E-1" and stamped["created"] is True, stamped


def test_s_paths(mint_pair, monkeypatch):
    """5.1 at the stamp site: a render the lock rule refuses answers
    ``refused`` with the site's own text and nothing pushed; an unknown
    kind is refused as today."""
    from vsdd.config import load as load_config
    from vsdd.state import catalogue, artifact_lock

    ns = mint_pair
    root = ns.origin
    config = load_config(root / ".factory" / "factory.toml")

    def locked_rule(root, rel):
        raise catalogue.ArtifactError("the specification set is locked")

    monkeypatch.setattr(artifact_lock, "write_lock", locked_rule)
    with pytest.raises(catalogue.ArtifactError) as raised:
        catalogue.stamp(root, "epic", name="",
                        values={"title": "Clash", "cycle": "c-1"}, config=config)
    # the whole line, ending in the stamp's own text with nothing after it:
    # a render refusal carries no remedy (WR-team-mint-10)
    assert str(raised.value) == \
        "no id was taken (refused): the specification set is locked", raised.value
    assert not (root / ".factory" / "stories" / "E-1" / "epic.md").exists(), \
        "the site added no file"
    monkeypatch.undo()
    with pytest.raises(catalogue.ArtifactError) as raised:
        catalogue.stamp(root, "no-such-kind", name="", values={}, config=config)
    assert "no artifact kind" in str(raised.value)


def test_s_odd(mint_pair, monkeypatch):
    """Input the sites answer as today, before any mint: an idea title
    with an accent, a tab, 500 characters."""
    from vsdd.config import load as load_config
    from vsdd.state import registers

    ns = mint_pair
    config = load_config(ns.origin / ".factory" / "factory.toml")
    answer = registers.register_ideas(
        ns.origin, [{"title": "Café idea", "summary": "s", "score": 1}],
        config=config)
    assert answer["ok"] is True, answer

    def no_mint(*a, **k):
        raise AssertionError("the mint must not be called for refused input")

    monkeypatch.setattr(registers, "_register_minted", no_mint)
    for title in ("Tab\tidea", "X" * 500):
        with pytest.raises(registers.StoreRefused) as raised:
            registers.register_ideas(
                ns.origin, [{"title": title, "summary": "s", "score": 1}],
                config=config)
        assert raised.value.code == "bad_candidate", (title, raised.value)
    assert (ns.origin / ".factory" / "ideas" / "ID-001.md").exists()
    assert not (ns.origin / ".factory" / "ideas" / "ID-002.md").exists()


def test_s_off(tmp_path, monkeypatch):
    """Ordinary use 8: team use off, every site as built, ``MT.mint`` is
    never called; the landed tests of each site unedited."""
    from vsdd.config import load as load_config
    from vsdd.state import catalogue, minting, registers
    from vsdd.state import requests as requests_store
    from vsdd.state.cmd_review import _report_path

    root = make_project(tmp_path / "solo")
    set_keys(root, "team", enabled=False)
    config = load_config(root / ".factory" / "factory.toml")

    def no_mint(*a, **k):
        raise AssertionError("mint is not called with team use off")

    monkeypatch.setattr(minting, "mint", no_mint)
    assert minting.on(root) is False
    answer = registers.register_ideas(
        root, [{"title": "Solo idea", "summary": "s", "score": 1}], config=config)
    assert answer["ok"] is True and answer["registered"] == 1, answer
    stamped = catalogue.stamp(root, "epic", name="",
                              values={"title": "Solo", "cycle": "c-1"},
                              config=config)
    assert stamped["created"] is True and stamped["id"] == "E-1"
    record = requests_store.request_new(root, title="Solo request", body="b\n")
    assert record["id"] == "CR-001"
    report = _report_path(root, "security")
    assert report.startswith(".factory/reviews/")
    assert not (root / report).exists(), "the path is returned, not written"


def test_s_lock_order(mint_pair, monkeypatch):
    """At every site ``store.holds`` is false when ``mint`` is called; with
    the real mint no site is refused ``under flush.lock``."""
    from vsdd.config import load as load_config
    from vsdd.state import catalogue, minting, registers, store

    ns = mint_pair
    seen = []
    real_mint = minting.mint

    def spying_mint(root, kind, group, values, render, *, run=""):
        seen.append(store.holds(root, "flush.lock"))
        return real_mint(root, kind, group, values, render, run=run)

    monkeypatch.setattr(minting, "mint", spying_mint)
    config = load_config(ns.origin / ".factory" / "factory.toml")
    catalogue.stamp(ns.origin, "epic", name="",
                    values={"title": "Locked", "cycle": "c-1"}, config=config)
    answer = registers.register_ideas(
        ns.origin, [{"title": "Lock idea", "summary": "s", "score": 1}],
        config=config)
    assert answer["ok"] is True, answer
    assert seen == [False, False], seen
    assert all("flush.lock" not in (row.get("error") or "")
               for row in answer["ideas"])


def test_s_stamp_render_locked(mint_pair, monkeypatch):
    """The stamp render's reads take the ``flush.lock`` (WR-team-mint-2):
    on a team clone, a minted stamp's lock write is asked while this thread
    holds the flush lock — the mint's sync.lock outside it, the order the
    lock rule states."""
    from vsdd.config import load as load_config
    from vsdd.state import artifact_lock, catalogue, store

    ns = mint_pair
    root = ns.origin
    config = load_config(root / ".factory" / "factory.toml")
    real_write_lock = artifact_lock.write_lock

    def spying(root_, rel):
        assert store.holds(root_, "flush.lock"), \
            "the render's lock write is asked outside the flush lock"
        return real_write_lock(root_, rel)

    monkeypatch.setattr(artifact_lock, "write_lock", spying)
    stamped = catalogue.stamp(root, "epic", name="",
                              values={"title": "Render lock", "cycle": "c-1"},
                              config=config)
    assert stamped["id"] == "E-1" and stamped["created"] is True, stamped
