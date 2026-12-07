"""The index and its cache, the computed statuses, the reverse links and
coverage, through ``bin/vsdd`` (tests 19 to 26).

The ``locks`` fixture stands the three promise functions of P2 in on
``vsdd.state.decisions`` (``raising=False``), answering from sets the test
fills; the cross test runs the real ones.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from ._repo import make_project
from .test_catalogue_validate import SAMPLES, plant_samples
from vsdd.policy import load as load_policy

PY_DIR = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"

#: P2 stood in. The command runs in a child process, so the stand-in rides
#: through ``VSDD_TEST_LOCKS`` and a bootstrap that patches
#: ``vsdd.state.decisions`` before the dispatcher starts (never in product
#: code: the cross test runs the real functions).
LOCK_STATE = {"done": [], "accepted": [], "locked": False}

_BOOTSTRAP = """
import json, os, sys
from vsdd.state import decisions
state = json.loads(os.environ["VSDD_TEST_LOCKS"])
done, accepted, locked = set(state["done"]), frozenset(state["accepted"]), state["locked"]
decisions.story_done = lambda project, story: story in done
decisions.accepted_records = lambda project: accepted
decisions.spec_locked = lambda project: locked
from vsdd.cli.dispatch import main
sys.exit(main(sys.argv[1:]))
"""


def vsdd(root, *args: str):
    state = {
        key: (sorted(value) if isinstance(value, (set, frozenset)) else value)
        for key, value in LOCK_STATE.items()
    }
    env = dict(
        os.environ,
        VSDD_TEST_LOCKS=json.dumps(state),
        PYTHONPATH=str(PY_DIR) + os.pathsep + os.environ.get("PYTHONPATH", ""),
    )
    proc = subprocess.run(
        [sys.executable, "-B", "-c", _BOOTSTRAP, "-C", str(root), *args],
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.returncode, proc.stdout, proc.stderr


@pytest.fixture(autouse=True)
def locks():
    """P2 stood in for this test: the state the bootstrap reads."""
    LOCK_STATE.update(done=[], accepted=[], locked=False)
    return LOCK_STATE


KINDS = tuple(
    name
    for name, row in load_policy("artifacts").items()
    if isinstance(row, dict) and name not in ("story-kind", "_unknown", "item")
)


def open_cycle(root, cycle: str) -> None:
    """Register the cycle the records of a test run in: the stores' readers
    (``decisions_list``, ``story_done``, ``cycles_open``) enumerate
    registered cycles, so a record written into a bare cycle directory is
    invisible to them (finding STACK-catalogue-3)."""
    from vsdd.state.cycles import cycle_write
    from vsdd.state.store import now

    cycle_write(
        root,
        {
            "id": cycle,
            "kind": "product",
            "title": "Sample cycle",
            "route": "standard",
            "opened": now(),
            "baseline": "",
            "request": "brief",
        },
    )


def approve_spec(root, cycle: str = "c1") -> None:
    """A brief and a spec decision, approved over the set as it stands."""
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import spec_digest

    open_cycle(root, cycle)  # the cycle the decisions run in
    decision_open(root, cycle=cycle, kind="brief", packet="# Brief approved")
    settle_decision(root, f"brief@{cycle}", "approve", [], "", "sess")
    digest, _files = spec_digest(root)
    decision_open(root, cycle=cycle, kind="spec", packet="# Specification approval", digest=digest)
    settle_decision(root, f"spec@{cycle}", "approve", [], "", "sess")


def plant_plan_closure(root, cycle: str, waves: dict, closed: bool = False) -> None:
    from vsdd.state.cycles import closure_update

    def close(record: dict) -> None:
        record["state"] = "closed" if closed else "open"
        record["waves"] = waves

    closure_update(root, cycle, "plan", "", close)
    if closed:
        for name in waves:

            def shut(record: dict) -> None:
                record["state"] = "closed"

            closure_update(root, cycle, "wave", name, shut)


def list_json(root, kind: str):
    code, out, err = vsdd(root, "list", kind, "--json")
    return code, (json.loads(out) if out else None), err


def test_n19_the_index_cache(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"contract", "brief"})
    from vsdd.state import catalogue

    first = catalogue.index(root)
    second = catalogue.index(root)
    assert sorted(first) == sorted(second)  # equal keys cached and not
    record = json.loads((root / ".factory/local/index.json").read_text())
    assert record["schema"].startswith("vsdd/index/")
    assert len(record["registry"]) == 64
    # a different size or mtime re-reads; within the grace window re-reads
    brief = root / ".factory/specs/product/brief.md"
    brief.write_text("---\ntitle: Changed\n---\n\nNew text of one line.\n", encoding="utf-8")
    third = catalogue.index(root)
    assert third[".factory/specs/product/brief.md"].title == "Changed"
    # a same-size, same-mtime change re-reads: size alone does not prove it
    record = json.loads((root / ".factory/local/index.json").read_text())
    hit = record["entries"][".factory/specs/product/brief.md"]
    prefix = "---\ntitle: Mod\n---\n\n"
    new_text = prefix + "y" * (hit["size"] - len(prefix) - 1) + "\n"
    assert len(new_text.encode()) == hit["size"]
    brief.write_text(new_text, encoding="utf-8")
    os.utime(brief, ns=(hit["mtime_ns"], hit["mtime_ns"]))
    resized = catalogue.index(root)
    assert resized[".factory/specs/product/brief.md"].title == "Mod", (
        "a same-size change was served from the cache"
    )
    # a cache of another schema is ignored, the files are read, it is rewritten
    (root / ".factory/local/index.json").write_text("{ not json", encoding="utf-8")
    fourth = catalogue.index(root)
    assert sorted(fourth) == sorted(first)
    record = json.loads((root / ".factory/local/index.json").read_text())
    assert record["schema"].startswith("vsdd/index/")
    # 5.3: a directory planted at the cache path is left alone
    cache = root / ".factory/local/index.json"
    cache.unlink()
    cache.mkdir()
    fifth = catalogue.index(root)
    assert sorted(fifth) == sorted(first)
    assert cache.is_dir()  # never replaced, never removed
    # the answer comes back when the cache cannot be written (the one handler)
    cache.rmdir()
    (root / ".factory/local").chmod(0o500)
    try:
        sixth = catalogue.index(root)
        assert sorted(sixth) == sorted(first)
    finally:
        (root / ".factory/local").chmod(0o755)
    seventh = catalogue.index(root)  # writable again: the cache is rewritten
    assert sorted(seventh) == sorted(first)
    record = json.loads(cache.read_text())
    # a changed registry digest re-reads
    old = json.loads(cache.read_text())
    old["registry"] = "0" * 64
    cache.write_text(json.dumps(old), encoding="utf-8")
    stale_hit = catalogue._load_cache(root, "0" * 64)
    assert stale_hit  # the same digest reads the cache
    assert catalogue._load_cache(root, "1" * 64) == {}


def test_n20_list_every_kind(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root)
    for kind in KINDS:
        code, payload, err = list_json(root, kind)
        assert code == 0, (kind, err, payload)
        assert payload["count"] >= 1, kind
        assert payload["kind"] == kind
    row = next(
        r for r in list_json(root, "contract")[1]["rows"]
    )
    assert set(row) == {"id", "path", "title", "status", "written", "readable", "problem"}
    # an unreadable file lists its row and exits 1
    (root / ".factory/specs/product/contracts/2.03/BC-2.03.001.md").write_bytes(
        b"\xff\xfe binary \x00 junk"
    )
    code, payload, err = list_json(root, "contract")
    assert code == 1 and payload["ok"] is False
    assert payload["unreadable"] == [".factory/specs/product/contracts/2.03/BC-2.03.001.md"]
    assert payload["rows"][0]["readable"] is False
    # an unknown kind exits 2 and names the kinds (a widening finding)
    code, out, err = vsdd(root, "list", "nope")
    assert code == 2 and "nope" in err and "contract" in err, err
    # a file whose body does not parse is an unreadable row, not a row of
    # empty values (a widening finding: a broken toolchain.toml listed
    # readable)
    (root / ".factory/specs/architecture/toolchain.toml").write_text(
        "[commands\nbroken =", encoding="utf-8"
    )
    code, payload, err = list_json(root, "toolchain")
    assert code == 1 and payload["rows"][0]["readable"] is False, payload
    (root / ".factory/specs/architecture/toolchain.toml").write_text(
        SAMPLES["toolchain"][1], encoding="utf-8"
    )
    # bad frontmatter is unreadable too, and the row's id is the file's stem,
    # never the directory's name (a widening finding)
    (root / ".factory/specs/product/brief.md").write_bytes(b"\xff\xfe binary junk")
    code, payload, err = list_json(root, "brief")
    row = payload["rows"][0]
    assert code == 1 and row["readable"] is False and row["id"] == "brief", row
    # a DECODABLE file whose frontmatter block does not parse is unreadable
    # as well (a widening finding: only undecodable bytes were guarded, so
    # _entry's FrontmatterError branch answered readable True)
    (root / ".factory/specs/product/brief.md").write_text(
        "---\ntitle: [a, b\n---\n\nBody.\n", encoding="utf-8"
    )
    code, payload, err = list_json(root, "brief")
    row = payload["rows"][0]
    assert code == 1 and row["readable"] is False and row["id"] == "brief", row
    (root / ".factory/specs/product/brief.md").write_text(SAMPLES["brief"][1], encoding="utf-8")
    # one reader of an id from a path: the row's id and load_artifact's agree
    # — the stem for a kind with no id cell, never the frontmatter's id (a
    # widening finding: `id: UX-MAIN` listed as UX-MAIN and loaded as overview)
    (root / ".factory/specs/ux/overview.md").write_text(
        "---\nid: \"UX-MAIN\"\ntitle: Overview\nstatus: active\n---\n\nThe interface.\n",
        encoding="utf-8",
    )
    code, payload, err = list_json(root, "ux-overview")
    assert code == 0, err
    row = payload["rows"][0]
    from vsdd.state import artifacts

    loaded = artifacts.load_artifact(root, row["path"])
    assert loaded.id == "overview", loaded
    assert row["id"] == loaded.id, (row, loaded.id)
    assert artifacts.load_artifact(root, "E-7").id == "E-7"  # the epic's directory
    # a status computation leans on the stories: an undecodable story is
    # named in `list contract`'s unreadable, with exit 1 (a widening finding:
    # only the listed kind's own rows were guarded)
    (root / ".factory/stories/E-7/S-7.01.md").write_bytes(b"\xff\x00\xff junk")
    code, payload, err = list_json(root, "contract")
    assert code == 1 and payload["ok"] is False, payload
    assert ".factory/stories/E-7/S-7.01.md" in payload["unreadable"], payload
    # the dependency case is the contract's and the epic's alone: kinds
    # whose statuses read no story list at exit 0 with unreadable [] while
    # the story is undecodable (a widening finding: the shared context
    # noted every unreadable story, so `list brief` exited 1 too, though
    # no brief status reads a story)
    for kind in ("brief", "subsystem", "adr"):
        code, payload, err = list_json(root, kind)
        assert code == 0, (kind, err, payload)
        assert payload["ok"] is True and payload["unreadable"] == [], (kind, payload)
    # an epic's own directory leaning on the story is the kept dependency:
    # exit 1, the story named
    code, payload, err = list_json(root, "epic")
    assert code == 1 and ".factory/stories/E-7/S-7.01.md" in payload["unreadable"], payload
    # that dependency is per directory: an undecodable story of another
    # epic's directory is no epic's debt here — E-8 is not listed (no
    # epic.md of its own) and E-7's done reads only its own stories, so
    # `list epic` stays exit 0 with unreadable [] (a widening finding: the
    # rule had no witness of its own — a regression of _epic_done noting
    # every unreadable story before the directory filter passed the file)
    e8 = root / ".factory/stories/E-8"
    e8.mkdir(parents=True, exist_ok=True)
    (e8 / "S-8.01.md").write_bytes(b"\xff\x00\xff junk")
    (root / ".factory/stories/E-7/S-7.01.md").unlink()
    code, payload, err = list_json(root, "epic")
    assert code == 0, (err, payload)
    assert payload["ok"] is True and payload["unreadable"] == [], payload
    (e8 / "S-8.01.md").rename(root / ".factory/stories/E-7/S-7.01.md")  # put it back
    e8.rmdir()


def test_n21_story_statuses(tmp_path, locks):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"story", "contract", "brief"})
    plant_plan_closure(root, "c1", {"w1": ["S-7.01"]})
    _, payload, _ = list_json(root, "story")
    assert payload["rows"][0]["status"] == "in-progress"  # admitted: the open wave
    _, payload, _ = list_json(root, "contract")
    assert payload["rows"][0]["status"] == "draft"  # no done story yet

    locks["done"] = {"S-7.01"}
    _, payload, _ = list_json(root, "story")
    assert payload["rows"][0]["status"] == "done"
    _, payload, _ = list_json(root, "contract")
    assert payload["rows"][0]["status"] == "implemented"  # only by a done story

    locks["done"] = set()
    plant_plan_closure(root, "c1", {"w1": ["S-7.01"]}, closed=True)
    _, payload, _ = list_json(root, "story")
    assert payload["rows"][0]["status"] == "ready"  # a later wave: listed, not admitted

    dropped = SAMPLES["story"][1].replace("status: draft", "status: dropped")
    story_path = root / ".factory/stories/E-7/S-7.01.md"
    story_path.write_text(dropped, encoding="utf-8")
    locks["done"] = {"S-7.01"}
    _, payload, _ = list_json(root, "story")
    assert payload["rows"][0]["status"] == "dropped"  # a written dropped is shown

    with_wheels = dropped.replace("cycle: c1", "cycle: ../x")  # no safe segment: written
    story_path.write_text(with_wheels, encoding="utf-8")
    _, payload, _ = list_json(root, "story")
    assert payload["rows"][0]["status"] == "dropped"

    # a live story with an unsafe cycle: no record is read, the written
    # status stands, and the command does not fail (a widening finding: the
    # case only rode on a dropped story, whose written status hides it)
    locks["done"] = set()
    story_path.write_text(SAMPLES["story"][1].replace("cycle: c1", "cycle: ../x"), encoding="utf-8")
    code, out, err = vsdd(root, "list", "story", "--json")
    assert code == 0, err
    payload = json.loads(out)
    assert payload["rows"][0]["status"] == "draft", payload


def test_n22_epic_adr_and_spec_statuses(tmp_path, locks):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"epic", "adr", "story", "subsystem", "brief", "contract"})
    plant_plan_closure(root, "c1", {"w1": ["S-7.01"]})
    # a second epic whose directory holds no story: it stays open (a widening
    # finding: with S-7.01 planted, a bare `return True` slipped through)
    empty = SAMPLES["epic"][1].replace("E-7", "E-9")
    (root / ".factory/stories/E-9").mkdir(parents=True, exist_ok=True)
    (root / ".factory/stories/E-9/epic.md").write_text(empty, encoding="utf-8")

    _, payload, _ = list_json(root, "epic")
    statuses = {row["id"]: row["status"] for row in payload["rows"]}
    assert statuses["E-9"] == "open", statuses  # no story in its directory
    _, payload, _ = list_json(root, "adr")
    assert payload["rows"][0]["status"] == "proposed"

    locks["done"] = {"S-7.01"}
    _, payload, _ = list_json(root, "epic")
    statuses = {row["id"]: row["status"] for row in payload["rows"]}
    assert statuses["E-7"] == "done", statuses  # its one story is done
    assert statuses["E-9"] == "open", statuses

    locks["done"] = set()
    dropped = SAMPLES["story"][1].replace("status: draft", "status: dropped")
    (root / ".factory/stories/E-7/S-7.01.md").write_text(dropped, encoding="utf-8")
    _, payload, _ = list_json(root, "epic")
    statuses = {row["id"]: row["status"] for row in payload["rows"]}
    assert statuses["E-7"] == "done", statuses  # done and dropped is done

    locks["accepted"] = {"ADR-001"}
    _, payload, _ = list_json(root, "adr")
    assert payload["rows"][0]["status"] == "accepted"
    # the registry's scalar supersedes: one whole value, never a substring
    # (a widening finding: `supersedes: ADR-0010` marked ADR-001 superseded)
    superseding = (
        "---\nid: \"ADR-002\"\ntitle: Two\nstatus: proposed\nsubsystems: [SS-01]\n"
        "supersedes: ADR-001\n---\n\nThe decision.\n"
    )
    (root / ".factory/specs/architecture/decisions/ADR-002.md").write_text(
        superseding, encoding="utf-8"
    )
    locks["accepted"] = {"ADR-002"}
    _, payload, _ = list_json(root, "adr")
    statuses = {row["id"]: row["status"] for row in payload["rows"]}
    assert statuses["ADR-002"] == "accepted"
    assert statuses["ADR-001"] == "superseded"
    # a whole-value comparison: ADR-0010 superseding nothing of ADR-001's
    ten = (
        "---\nid: \"ADR-003\"\ntitle: Three\nstatus: proposed\nsubsystems: [SS-01]\n"
        "supersedes: ADR-0010\n---\n\nThe decision.\n"
    )
    (root / ".factory/specs/architecture/decisions/ADR-003.md").write_text(
        ten, encoding="utf-8"
    )
    locks["accepted"] = {"ADR-003"}
    _, payload, _ = list_json(root, "adr")
    statuses = {row["id"]: row["status"] for row in payload["rows"]}
    assert statuses["ADR-003"] == "accepted"
    assert statuses["ADR-001"] == "proposed", statuses  # not its substring

    # an approved specification set approves its files; a changed set falls
    approve_spec(root)
    _, payload, _ = list_json(root, "subsystem")
    assert payload["rows"][0]["status"] == "approved"
    extra = root / ".factory/specs/architecture/overview.md"
    extra.parent.mkdir(parents=True, exist_ok=True)
    extra.write_text("---\ntitle: Overview\n---\n\nAdded after approval.\n", encoding="utf-8")
    _, payload, _ = list_json(root, "subsystem")
    assert payload["rows"][0]["status"] == "active"  # the approval went stale

    # a corrupt closure while a status is computed: the three doors — `list`,
    # whose story statuses read the cycle's unit plan, `coverage`, whose
    # spec approval reads the decision records, and `refs`, whose target's
    # status is computed — answer the named refusal at exit 1 (ORCH-849;
    # ORCH-1051 turned the refs door, whose exit 2 named a person's damaged
    # record the factory's own fault)
    (root / ".factory/stories/E-7/S-7.01.md").write_text(SAMPLES["story"][1], encoding="utf-8")
    locks["done"] = set()
    units = root / ".factory/cycles/c1/units"
    units.mkdir(parents=True, exist_ok=True)
    (units / "plan.json").write_text("{ broken", encoding="utf-8")
    code, out, err = vsdd(root, "list", "story")
    assert code == 1 and "plan.json" in out and "internal error" not in out + err, (out, err)
    code, out, err = vsdd(root, "refs", "S-7.01", "--json")
    assert code == 1 and "plan.json" in out and "internal error" not in out + err, (out, err)
    # coverage reaches the decision store: the specification approval of the
    # subsystem's spec file set
    decision = root / ".factory/cycles/c1/decisions/spec.json"
    decision.write_text("{ broken", encoding="utf-8")
    code, out, err = vsdd(root, "coverage", "--json")
    assert code == 1 and "spec.json" in out and "internal error" not in out + err, (out, err)


def test_n22b_listing_a_register_is_linear(tmp_path, monkeypatch):
    """The statuses share one per-call context: 400 contracts read their 400
    stories once, not once per contract (a widening finding; at the plan's
    3,000-register the quadratic read took hours)."""
    root = make_project(tmp_path)
    done = set()
    for epic in range(1, 5):
        for number in range(1, 101):
            story_id = f"S-{epic}.{number:02d}"
            contract_id = f"BC-2.{epic:02d}.{number:03d}"
            story = root / f".factory/stories/E-{epic}/{story_id}.md"
            story.parent.mkdir(parents=True, exist_ok=True)
            story.write_text(
                f"---\nid: \"{story_id}\"\ntitle: Story\nstatus: draft\ncycle: c1\n"
                f"kind: feature\npriority: P0\ncriticality: high\n"
                f"contracts: [{contract_id}]\n---\n\n## Acceptance criteria\n\n"
                f"### AC-1 ({contract_id})\n\nIt holds.\n",
                encoding="utf-8",
            )
            contract = root / f".factory/specs/product/contracts/2.{epic:02d}/{contract_id}.md"
            contract.parent.mkdir(parents=True, exist_ok=True)
            contract.write_text(
                f"---\nid: \"{contract_id}\"\ntitle: Contract\nstatus: draft\n"
                f"subsystem: SS-01\ncapability: CAP-001\norigin: new\n---\n\n"
                "## Behavior\n\nIt ingests.\n",
                encoding="utf-8",
            )
            done.add(story_id)
    from vsdd.state import catalogue, decisions

    monkeypatch.setattr(
        decisions, "story_done", lambda project, story: story in done, raising=False
    )
    monkeypatch.setattr(decisions, "spec_locked", lambda project: False, raising=False)
    monkeypatch.setattr(
        decisions, "accepted_records", lambda project: frozenset(), raising=False
    )
    calls = {"n": 0}
    real_entry = catalogue._entry

    def counting(*args, **kwargs):
        calls["n"] += 1
        return real_entry(*args, **kwargs)

    monkeypatch.setattr(catalogue, "_entry", counting)
    begin = time.monotonic()
    ctx = catalogue.context(root)
    contracts = catalogue.entries(root, "contract", ctx)
    assert len(contracts) == 400
    for entry in contracts:
        catalogue.status(root, entry, ctx)
    elapsed = time.monotonic() - begin
    # 800 files read once each, not 400 x 400 story re-reads
    assert calls["n"] < 5000, calls
    assert elapsed < 30, elapsed


def test_n23_worktree_help_and_the_four_commands(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"contract", "story", "brief", "subsystem"})
    worktree = tmp_path / "story-wt"
    # a story worktree: a new branch off develop — which carries no state
    # tree of its own (a widening finding: branching factory-artifacts
    # checked out the state branch itself, exercising no story worktree)
    add = subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "-b", "story/7.01", str(worktree), "develop"],
        capture_output=True,
        text=True,
    )
    assert add.returncode == 0, add.stderr
    code, out, err = vsdd(worktree, "list", "contract")
    assert code == 0 and "BC-2.03.001" in out, err
    code, out, err = vsdd(worktree, "refs", "BC-2.03.001")
    assert code == 0, err
    code, out, err = vsdd(root, "--help")
    assert code == 0
    for word in ("new", "list", "refs", "coverage"):
        assert word in out, word


def test_n24_links_and_their_paths(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"contract", "story", "subsystem", "domain-spec"})
    code, out, err = vsdd(root, "refs", "BC-2.03.001", "--json")
    assert code == 0, err
    payload = json.loads(out)
    story_links = [row for row in payload["links"] if row["kind"] == "story"]
    assert story_links and story_links[0]["via"] == "contracts"  # a frontmatter key
    assert story_links[0]["id"] == "S-7.01"
    criterion = [row for row in payload["links"] if row["via"].endswith("#AC-1")]
    assert criterion and criterion[0]["via"] == "S-7.01#AC-1"  # a criteria item
    target = [row for row in payload["targets"] if row["kind"] == "contract"]
    assert target and target[0]["id"] == "BC-2.03.001"
    # the domain file defines the capability item; the contract links it
    code, out, err = vsdd(root, "refs", "CAP-001", "--json")
    payload = json.loads(out)
    vias = {(row["kind"], row["via"]) for row in payload["links"]}
    assert ("contract", "capability") in vias
    targets = [row for row in payload["targets"] if row["kind"] == "domain-spec"]
    assert targets and targets[0]["path"].endswith("capabilities.md")
    # a title is no link: the contract title holds no identifiers to find
    code, out, err = vsdd(root, "refs", "Ingest one")
    assert code == 1
    # a link is a whole value, not a substring (the plan's "match
    # substrings" break): a file naming BC-2.03.0010 links no BC-2.03.001
    wide = root / ".factory/specs/architecture/properties/VP-002.md"
    wide.parent.mkdir(parents=True, exist_ok=True)
    wide.write_text(
        "---\nid: \"VP-002\"\ntitle: Wide\nstatus: draft\n"
        "contracts: [BC-2.03.0010]\nmethod: unit\nmodule: ingest\n---\n\nWide.\n",
        encoding="utf-8",
    )
    code, out, err = vsdd(root, "refs", "BC-2.03.001", "--json")
    payload = json.loads(out)
    assert all(row["id"] != "VP-002" for row in payload["links"]), payload
    # unsafe ids answer as unknown, exit 1, and build no path
    for unsafe in ("../x", "a b", "*", "é"):
        code, out, err = vsdd(root, "refs", unsafe)
        assert code == 1, unsafe


def test_n25_walled_files(tmp_path):
    root = make_project(tmp_path)
    plant_samples(
        root,
        kinds={"holdout-scenario", "contract", "review-report", "holdout-evaluation"},
    )
    # holdout is in both reveal entries; reviews only in the refs one; the
    # evaluation is left out with them, by its membership in the holdout
    # class (a widening finding: classes come from classes_of, not a second
    # first-match list)
    code, out, err = vsdd(root, "refs", "BC-2.03.001", "--json")
    payload = json.loads(out)
    assert code == 0
    assert all("holdout" not in row["path"] for row in payload["links"] + payload["targets"])
    assert all("reviews/" not in row["path"] for row in payload["links"] + payload["targets"])
    # three walled files: the scenario, the evaluation, the review — each
    # counted once per call, not once per test of visibility (a widening
    # finding: the counters counted calls of visible, not files)
    assert payload["walled"]["omitted"] == 3, payload["walled"]
    code, out, err = vsdd(root, "refs", "BC-2.03.001", "--include-walled", "--json")
    payload = json.loads(out)
    assert any("HS-001" in row["id"] for row in payload["links"]) or any(
        "HS-001" in row["id"] for row in payload["targets"]
    )
    assert payload["walled"]["included"] == 3, payload["walled"]
    # an id with no file of its own counts the same, whatever the loop shape
    code, out, err = vsdd(root, "refs", "OLD-7", "--json")
    payload = json.loads(out)
    assert payload["walled"]["omitted"] == 3, payload["walled"]
    code, out, err = vsdd(root, "refs", "OLD-7", "--include-walled", "--json")
    payload = json.loads(out)
    assert payload["walled"]["included"] == 3, payload["walled"]
    # coverage's reveal entry names holdout alone: the review is visible there
    code, out, err = vsdd(root, "coverage", "--json")
    payload = json.loads(out)
    assert payload["contracts"][0]["scenarios"] == []  # holdout left out
    assert payload["walled"]["omitted"] == 2, payload["walled"]
    code, out, err = vsdd(root, "coverage", "--include-walled", "--json")
    payload = json.loads(out)
    assert payload["contracts"][0]["scenarios"] == ["HS-001"]
    assert payload["walled"]["included"] == 2, payload["walled"]
    # list takes no --include-walled: the wall judges the command, not the view
    code, out, err = vsdd(root, "list", "holdout-scenario", "--include-walled")
    assert code == 2


def test_n26_coverage(tmp_path):
    root = make_project(tmp_path)
    # no contract at all: []
    code, out, err = vsdd(root, "coverage", "--json")
    payload = json.loads(out)
    assert payload["contracts"] == [] and payload["uncovered"] == []
    plant_samples(root, kinds={"contract", "story", "verification-property", "epic", "holdout-scenario"})
    plant_plan_closure(root, "c1", {"w1": ["S-7.01"]})
    code, out, err = vsdd(root, "coverage", "--json")
    assert code == 0, err
    payload = json.loads(out)
    assert payload["uncovered"] == []  # the story carries a criterion naming it
    row = payload["contracts"][0]
    assert row["stories"] == ["S-7.01"]
    assert row["criteria"] == ["S-7.01#AC-1"]
    assert row["properties"] == ["VP-001"]
    assert row["scenarios"] == []  # holdout is left out without the flag
    code, out, err = vsdd(root, "coverage", "--include-walled", "--json")
    payload = json.loads(out)
    assert payload["contracts"][0]["scenarios"] == ["HS-001"]
    capabilities = {cap["id"]: cap for cap in payload["capabilities"]}
    assert capabilities["CAP-001"]["contracts"] == ["BC-2.03.001"]
    assert capabilities["CAP-001"]["epics"] == ["E-7"]
    # a story with the contract but no criterion: uncovered
    no_ac = SAMPLES["story"][1].replace("### AC-1 (BC-2.03.001)", "### Note")
    (root / ".factory/stories/E-7/S-7.01.md").write_text(no_ac, encoding="utf-8")
    _, payload, _ = list_json(root, "contract")
    code, out, err = vsdd(root, "coverage", "--json")
    payload = json.loads(out)
    assert payload["uncovered"] == ["BC-2.03.001"]
    assert payload["contracts"][0]["stories"] == ["S-7.01"]
    assert payload["contracts"][0]["criteria"] == []
    # an unreadable story: exit 1
    (root / ".factory/stories/E-7/S-7.01.md").write_bytes(b"\xff\x00\xff junk")
    code, out, err = vsdd(root, "coverage", "--json")
    assert code == 1 and json.loads(out)["unreadable"]
