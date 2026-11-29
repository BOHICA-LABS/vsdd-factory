"""The baseline record: paths, rise, pages, contracts and the killed writes
(plan ``wave-2/baseline.md`` 3.1, 3.2, 5.1, 5.2, 5.3)."""

import json
import sys
import threading

import pytest

from tests.unit import baseline_project
from tests.unit._repo import set_keys
from vsdd.gates import baseline as BL
from vsdd.state.cycles import closure_read
from vsdd.state.store import StoreRefused

HEAD = "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0"
HEAD2 = "0f1e2d3c4b5a69788796a5b4c3d2e1f00f1e2d3c"
CONTRACT = "cf5ac39e6a1f2b3c4d5e6f7a8b9c0d1e"  # 30 characters: over an item


def _created(tmp_path, name="ingest", **kwargs):
    root = tmp_path / "proj"
    (root / ".factory").mkdir(parents=True)
    kwargs.setdefault("head", HEAD)
    BL.create(root, name, **kwargs)
    return root


def test_mutation_part_is_legacy(tmp_path):
    """A record taken before the ``mutation`` part landed reads as ``none``
    for it — not corrupt (the review's finding 12; the release's hunk): the
    next take measures the part, the stored lines of the others stand."""
    root = _created(tmp_path)

    def mutate(record):
        record["baseline"]["parts"].pop("mutation")

    from vsdd.state.cycles import closure_update

    closure_update(root, "_standing", "ingest", "", mutate)
    record = BL.read(root, "ingest")
    assert record is not None
    assert record.parts["mutation"].mode == "none"


def test_paths(tmp_path):
    """Each row of 3.2, keys and types against the schema: the summary and
    its refusal first accepted, then read."""
    root = _created(tmp_path)
    stored = closure_read(root, "_standing", "ingest", "")
    baseline = stored["baseline"]
    assert baseline["kind"] == "summary" and baseline["v"] == 1
    assert baseline["source"] == "ingest" and baseline["head"] == HEAD
    assert baseline["facts"] == {"suite": None, "junit": None, "ci": baseline["facts"]["ci"]}
    assert isinstance(baseline["facts"]["ci"], bool)
    assert baseline["contracts"] == {"count": 0, "pages": 0, "digest": BL.digest_of([])}
    assert set(baseline["parts"]) == {"tests", "lint", "format", "scan",
                                      "mutation"}
    row = baseline["parts"]["tests"]
    assert row["mode"] == "none" and row["exit"] is None and row["count"] == 0
    record = BL.read(root, "ingest")
    assert record is not None and record.head == HEAD
    assert record.parts["tests"].mode == "none"
    assert BL.read(root, "import") is None  # no closure
    with pytest.raises(StoreRefused) as exc:
        BL.create(root, "ingest", head=HEAD2)
    assert exc.value.code == "baseline_exists"
    # as stored when the head is the one recorded
    again = BL.create(root, "ingest", head=HEAD)
    assert again["head"] == HEAD


def test_rise(tmp_path):
    """A part rises none, exit, ids and never falls (D2): the nine pairs."""
    assert BL._rise("none", "exit") and BL._rise("none", "ids") and BL._rise("exit", "ids")
    assert BL._rise("none", "none") and BL._rise("exit", "exit") and BL._rise("ids", "ids")
    assert not BL._rise("exit", "none") and not BL._rise("ids", "none")
    assert not BL._rise("ids", "exit")


def test_page_fits(tmp_path):
    """A full page of 24-character items is written under the closure cap."""
    root = _created(tmp_path)
    ids = [f"c{i:019d}" for i in range(BL.PAGE_ITEMS)]
    BL.create(root, "import", head=HEAD, contracts=ids)
    path = root / ".factory" / "cycles" / "_standing" / "units" / "baseline-page.import-contracts-001.json"
    assert path.is_file() and path.stat().st_size < BL.CLOSURE_CAP


def test_contracts(tmp_path):
    """0, 1, 401 and 2,000 contract ids: 0, 1, 2 and 5 pages, with no
    repository; the ids read back (P6)."""
    for count, pages in ((0, 0), (1, 1), (401, 2), (2000, 5)):
        root = tmp_path / f"p{count}"
        (root / ".factory").mkdir(parents=True)
        ids = [f"id-{i:06d}" for i in range(count)]
        BL.create(root, "import", head=HEAD, contracts=ids)
        stored = closure_read(root, "_standing", "import", "")
        assert stored["baseline"]["contracts"]["pages"] == pages, count
        assert stored["baseline"]["contracts"]["count"] == count
        record = BL.read(root, "import")
        assert record.contracts == frozenset(ids)


def test_paging(tmp_path):
    """0, 1, 400, 401 and 800 items: 0, 1, 1, 2 and 2 pages, on a part."""
    root = tmp_path / "proj"
    (root / ".factory").mkdir(parents=True)
    BL.create(root, "ingest", head=HEAD)
    for count, pages in ((0, 0), (1, 1), (400, 1), (401, 2), (800, 2)):
        items = [BL.ident(f"test-{i}") for i in range(count)]
        BL._write_part(root, "ingest", "tests", {"mode": "ids", "count": len(items),
                                                 "exit": 1, "reason": ""},
                       items, [f"test-{i}" for i in range(count)], HEAD)
        stored = closure_read(root, "_standing", "ingest", "")["baseline"]["parts"]["tests"]
        assert stored["pages"] == pages and stored["count"] == count, count
        assert BL.read(root, "ingest").parts["tests"].count == count


def test_odd_identities(tmp_path):
    """An identity with a newline, a non-ASCII character and 4,000 characters
    is hashed; the sample is cut to 120 characters."""
    root = tmp_path / "proj"
    (root / ".factory").mkdir(parents=True)
    BL.create(root, "ingest", head=HEAD)
    odd = ["line\nbreak", "café-zç", "x" * 4000, "tiny"]
    items = [BL.ident(one) for one in odd]
    BL._write_part(root, "ingest", "tests",
                   {"mode": "ids", "count": len(items), "exit": 1, "reason": ""},
                   items, odd, HEAD)
    record = BL.read(root, "ingest")
    assert record.parts["tests"].ids == BL.Counter(items)
    stored = closure_read(root, "_standing", "ingest", "")["baseline"]["parts"]["tests"]
    assert all(len(one) <= 120 for one in stored["sample"])
    assert sorted(one[:120] for one in odd)[:5] == stored["sample"]


def test_corrupt(tmp_path):
    """A summary or page that fails its shape, a page missing, a digest not
    met: ``BaselineError("corrupt")`` (5.1)."""
    root = tmp_path / "proj"
    (root / ".factory").mkdir(parents=True)
    ids = [f"id-{i:06d}" for i in range(401)]
    BL.create(root, "import", head=HEAD, contracts=ids)
    summary_path = root / ".factory" / "cycles" / "_standing" / "units" / "import.json"
    stored = json.loads(summary_path.read_text())

    broken = json.loads(json.dumps(stored))
    broken["baseline"]["kind"] = "page"
    summary_path.write_text(json.dumps(broken))
    with pytest.raises(BL.BaselineError) as exc:
        BL.read(root, "import")
    assert exc.value.code == "corrupt"

    summary_path.write_text(json.dumps(stored))
    page_two = root / ".factory" / "cycles" / "_standing" / "units" / "baseline-page.import-contracts-002.json"
    page_two.unlink()  # a page missing within the summary's count
    with pytest.raises(BL.BaselineError) as exc:
        BL.read(root, "import")
    assert exc.value.code == "corrupt"

    page_two.write_text(json.dumps({"anything": "misshaped"}))
    page_two.unlink()
    # a corrupt record at the same head is no baseline to stand on: it is
    # measured again, never returned as stored (5.1, the review's finding 4)
    with pytest.raises(StoreRefused) as refused:
        BL.create(root, "import", head=HEAD, contracts=ids)
    assert refused.value.code == "baseline_exists"
    BL.create(root, "import", head=HEAD, contracts=ids, replace=True)
    tampered = json.loads(summary_path.read_text())
    tampered["baseline"]["contracts"]["digest"] = "0" * 64
    summary_path.write_text(json.dumps(tampered))
    with pytest.raises(BL.BaselineError) as exc:
        BL.read(root, "import")
    assert exc.value.code == "corrupt"


@pytest.mark.parametrize("where,mutate", [
    ("parts.tests.count", lambda b: b["parts"]["tests"].update(count="x")),
    ("parts.tests.exit", lambda b: b["parts"]["tests"].update(exit="boom")),
    ("release_tag", lambda b: b.update(release_tag=7)),
    ("source", lambda b: b.update(source=["x"])),
    ("parts.tests.digest", lambda b: b["parts"]["tests"].update(digest="1" * 64)),
    ("head", lambda b: b.update(head="no-a-commit")),
    ("parts.lint", lambda b: b["parts"].pop("lint")),
])
def test_corrupt_rows(tmp_path, where, mutate):
    """Rows of 5.1 through the schema (the review's finding 5): a misshaped
    count, exit, release_tag, source, digest and head read as ``corrupt``,
    never loosely — an empty part's digest too, and a record without a part
    row (the review's finding C1-1: the gate may not drop what it cannot
    measure)."""
    root = tmp_path / "proj"
    (root / ".factory").mkdir(parents=True)
    BL.create(root, "ingest", head=HEAD)
    summary_path = root / ".factory" / "cycles" / "_standing" / "units" / "ingest.json"
    stored = json.loads(summary_path.read_text())
    mutate(stored["baseline"])
    summary_path.write_text(json.dumps(stored))
    with pytest.raises(BL.BaselineError) as exc:
        BL.read(root, "ingest")
    assert exc.value.code == "corrupt", where


@pytest.mark.parametrize("shape", [{"v": 2}, {"page": "x"}])
def test_corrupt_page_shapes(tmp_path, shape):
    """A page payload that fails only the shipped schema reads as ``corrupt``
    (5.1; the review's finding 5): the summary's manual checks accept the
    page, the schema does not."""
    root = tmp_path / "proj"
    (root / ".factory").mkdir(parents=True)
    ids = [f"id-{i:06d}" for i in range(401)]
    BL.create(root, "import", head=HEAD, contracts=ids)
    page_path = (root / ".factory" / "cycles" / "_standing" / "units"
                 / "baseline-page.import-contracts-001.json")
    stored = json.loads(page_path.read_text())
    stored["baseline"].update(shape)
    page_path.write_text(json.dumps(stored))
    with pytest.raises(BL.BaselineError) as exc:
        BL.read(root, "import")
    assert exc.value.code == "corrupt"


def test_empty_list(tmp_path):
    """A suite whose tests all pass: ``ids`` with a count of 0 and no page
    (5.1's row)."""
    root = baseline_project.make(tmp_path)
    BL.create(root, "ingest", head=baseline_project.head_of(root))
    ctx = baseline_project.job_context(root, commit=baseline_project.head_of(root))
    from vsdd.config import load

    answer = BL.take(ctx, "ingest", baseline_project.head_of(root), config=load(ctx.root / ".factory" / "factory.toml"),
                     outputs=[])
    assert answer["parts"]["tests"]["mode"] == "ids"
    assert answer["parts"]["tests"]["count"] == 0
    record = BL.read(root, "ingest")
    assert record.parts["tests"].mode == "ids" and record.parts["tests"].count == 0


def test_no_report_is_exit(tmp_path):
    """A command that writes no report, and one the shell cannot find: mode
    ``exit`` with a reason, never an empty ``ids`` (5.1)."""
    root = baseline_project.make(tmp_path)
    head = baseline_project.head_of(root)
    from vsdd.config import load

    set_keys(root, "commands", test=f"{sys.executable} -c 'pass'")
    BL.create(root, "ingest", head=head)
    ctx = baseline_project.job_context(root, commit=head)
    answer = BL.take(ctx, "ingest", head, config=load(ctx.root / ".factory" / "factory.toml"),
                     outputs=[])
    assert answer["parts"]["tests"]["mode"] == "exit" and answer["parts"]["tests"]["exit"] == 0
    assert answer["parts"]["tests"]["reason"]

    set_keys(root, "commands", test="definitely-not-a-tool-xyz")
    head = baseline_project.head_of(root)
    ctx = baseline_project.job_context(root, key="second", commit=head)
    answer = BL.take(ctx, "ingest", head, config=load(ctx.root / ".factory" / "factory.toml"),
                     outputs=[])
    assert answer["parts"]["tests"]["mode"] == "exit" and answer["parts"]["tests"]["exit"] == 127


def test_facts(tmp_path):
    """``facts``: the test command ran, a report was read, ``ci`` at the
    write (D2, P3REQ-04 part 3's source). Unset commands and a missing tool
    are no suite (the review's finding 7)."""
    root = baseline_project.make(tmp_path)
    head = baseline_project.head_of(root)
    from vsdd.config import load

    BL.create(root, "ingest", head=head)
    ctx = baseline_project.job_context(root, commit=head)
    BL.take(ctx, "ingest", head, config=load(ctx.root / ".factory" / "factory.toml"), outputs=[])
    facts = closure_read(root, "_standing", "ingest", "")["baseline"]["facts"]
    assert facts["suite"] is True and facts["junit"] is True
    assert isinstance(facts["ci"], bool)

    # commands unset: the stored part answers, and the facts stand
    set_keys(root, "commands", test="", test_report="")
    head = baseline_project.head_of(root)
    ctx = baseline_project.job_context(root, key="unset", commit=head)
    answer = BL.take(ctx, "ingest", head, config=load(ctx.root / ".factory" / "factory.toml"),
                     outputs=[])
    assert answer["parts"]["tests"]["mode"] == "ids"  # the stored part, never fallen
    facts = closure_read(root, "_standing", "ingest", "")["baseline"]["facts"]
    assert facts["suite"] is True and facts["junit"] is True  # the stored facts stand

    # a fresh record at a new head over a missing tool: the facts never
    # claim a suite (exit 127 runs nothing that answers)
    baseline_project.commit_suite(root, {"cases": [
        {"classname": "tests.mod", "name": "test_two", "outcome": "pass"}], "exit": 0},
        "the head moves")
    head = baseline_project.head_of(root)
    BL.create(root, "ingest", head=head, replace=True)
    set_keys(root, "commands", test="definitely-not-a-tool-xyz",
             test_report="junit:build/junit.xml")
    head = baseline_project.head_of(root)
    ctx = baseline_project.job_context(root, key="missing", commit=head)
    BL.take(ctx, "ingest", head, config=load(ctx.root / ".factory" / "factory.toml"), outputs=[])
    facts = closure_read(root, "_standing", "ingest", "")["baseline"]["facts"]
    assert facts["suite"] is False  # exit 127: the test command did not run
    assert facts["junit"] is False


def test_release_tag(tmp_path):
    """``release_tag`` is ``git describe`` matching ``release.tag_format``
    with ``{version}`` as ``*`` (3.1, the review's finding 8)."""
    import subprocess

    root = baseline_project.make(tmp_path)
    head = baseline_project.head_of(root)
    subprocess.run(["git", "tag", "rel-1.2.0"], cwd=root, check=True)
    set_keys(root, "release", tag_format="rel-{version}")
    taken = BL.take_job(root, "ingest", head, wait=180)  # the first measure creates
    assert taken.get("ok") is True, taken.get("error")
    summary = closure_read(root, "_standing", "ingest", "")["baseline"]
    assert summary["release_tag"] == "rel-1.2.0"


def test_two_takers_one_name(tmp_path, monkeypatch):
    """Two takes of one name, the parts rising in a fixed order: each part is
    written by the first take alone, and the second rewrites nothing (5.2;
    the review's finding 9, breaks 2 and 3)."""
    root = baseline_project.make(tmp_path)
    head = baseline_project.head_of(root)
    from vsdd.config import load

    BL.create(root, "ingest", head=head)
    config = load(root / ".factory" / "factory.toml")
    written: list[str] = []
    real_update = BL.closure_update

    def spy(*args, **kwargs):
        written.append(args[2])  # the workflow argument: name or baseline-page
        return real_update(*args, **kwargs)

    monkeypatch.setattr(BL, "closure_update", spy)
    first_ctx = baseline_project.job_context(root, key="taker-one", commit=head)
    BL.take(first_ctx, "ingest", head, config=config, outputs=[])
    before = closure_read(root, "_standing", "ingest", "")
    part_writes = len(written)
    written.clear()

    second_ctx = baseline_project.job_context(root, key="taker-two", commit=head)
    BL.take(second_ctx, "ingest", head, config=config, outputs=[])
    after = closure_read(root, "_standing", "ingest", "")
    assert before == after  # every part is in ids: the second take is silent
    assert not written or all(one != "ingest" for one in written), (
        "an ids part is never written again (D2)")
    assert part_writes > 0


def test_pages_before_summary(tmp_path, monkeypatch):
    """The pages are written before the summary they are counted by (5.2 (2);
    the review's finding 9, break 4)."""
    root = tmp_path / "proj"
    (root / ".factory").mkdir(parents=True)
    order: list[str] = []
    real_update = BL.closure_update

    def spy(project, standing, workflow, subject, mutate):
        order.append(f"{workflow}/{subject or 'summary'}")
        return real_update(project, standing, workflow, subject, mutate)

    monkeypatch.setattr(BL, "closure_update", spy)
    ids = [f"id-{i:06d}" for i in range(401)]
    BL.create(root, "import", head=HEAD, contracts=ids)
    pages = [one for one in order if one.startswith("baseline-page/")]
    assert order[-1].endswith("import/summary")
    assert len(pages) == 2 and order[-len(pages) - 1:-1] == pages


def test_analysis_row_tie():
    """ANALYSIS_DIR sits inside the `[analysis]` class's globs: the one tie
    between the ingest reader and the writers' classes (section 7)."""
    import fnmatch
    import tomllib
    from pathlib import Path

    import vsdd
    from vsdd.gates import gate_ingest as GI

    table = tomllib.loads(
        (Path(vsdd.__file__).parent / "policy" / "classes.toml").read_text(encoding="utf-8")
    )
    globs = table["analysis"]["globs"]
    assert globs, "the classes table has an analysis row"
    assert any(fnmatch.fnmatch(f"{GI.ANALYSIS_DIR}/coverage.md", glob) for glob in globs), globs


def test_flush_commits_pages(tmp_path):
    """Flush accepts every written page beside the summary: the tracked state
    commits whole (5.2 (1); the review's finding 20 part 1)."""
    import subprocess

    from vsdd.state.commits import flush

    root = baseline_project.make(tmp_path)
    ids = [f"id-{i:06d}" for i in range(401)]
    BL.create(root, "import", head=baseline_project.head_of(root), contracts=ids)
    result = flush(root, "the test's flush")
    assert result["ok"] is True, result
    # the state store is its own repository at .factory: the pages are
    # tracked there, the whole set committed in one go
    tracked = subprocess.run(["git", "ls-files"], cwd=root / ".factory",
                             capture_output=True, text=True).stdout.split()
    pages = [one for one in tracked if "baseline-page" in one]
    assert len(pages) == 2, pages
    assert any(one.endswith("units/import.json") for one in tracked)


def test_bad_name(tmp_path):
    """A name outside the two, or one that climbs: ``unsafe_id``."""
    root = _created(tmp_path)
    for name in ("../x", "other", "", "ingest/../x"):
        with pytest.raises(StoreRefused) as exc:
            BL.create(root, name, head=HEAD)
        assert exc.value.code == "unsafe_id"


def test_foreign_record_kept(tmp_path):
    """A record that is no baseline page standing at a page's path refuses
    the write (5.3 (b))."""
    root = _created(tmp_path)
    from vsdd.state.cycles import closure_update

    def mutate(record):
        record["workflow"] = "release"
        record["baseline"] = {"kind": "summary"}

    closure_update(root, "_standing", "baseline-page", "ingest-contracts-001", mutate)
    with pytest.raises(StoreRefused) as exc:
        BL.create(root, "ingest", head=HEAD2, replace=True, contracts=["a" * 30] * 401)
    assert exc.value.code == "not_a_page"


def test_approved_never_replaced(tmp_path, monkeypatch):
    """``create(replace=True)`` refuses when the specification is approved,
    read under the lock (5.3 (c), D40's adopted default)."""
    root = _created(tmp_path)
    import vsdd.state.decisions as decisions

    monkeypatch.setattr(decisions, "spec_approved", lambda project: (True, "approved"))
    with pytest.raises(StoreRefused) as exc:
        BL.create(root, "ingest", head=HEAD2, replace=True)
    assert exc.value.code == "baseline_approved"
    monkeypatch.setattr(decisions, "spec_approved", lambda project: (False, "draft"))
    BL.create(root, "ingest", head=HEAD2, replace=True)
    assert BL.read(root, "ingest").head == HEAD2


def test_killed_between_pages(tmp_path):
    """A kill between pages, or pages and summary: the extra pages are not
    counted, and the next measure writes pages 1 to n again (5.2 (2))."""
    root = tmp_path / "proj"
    (root / ".factory").mkdir(parents=True)
    ids = [f"id-{i:06d}" for i in range(401)]
    BL.create(root, "import", head=HEAD, contracts=ids)
    summary_path = root / ".factory" / "cycles" / "_standing" / "units" / "import.json"
    stored = json.loads(summary_path.read_text())
    summary_path.write_text(json.dumps(_drop_last_page_count(stored)))
    record = BL.read(root, "import")  # the 401st id is on the uncounted page
    assert len(record.contracts) == 400
    BL.create(root, "import", head=HEAD2, replace=True, contracts=ids)
    assert len(BL.read(root, "import").contracts) == 401


def _drop_last_page_count(stored: dict) -> dict:
    stored = json.loads(json.dumps(stored))
    ids = sorted(f"id-{i:06d}" for i in range(400))
    contracts = stored["baseline"]["contracts"]
    contracts["pages"] = 1
    contracts["count"] = 400
    contracts["digest"] = BL.digest_of(ids)
    return stored


def test_lock_serialises_two_takers(tmp_path, monkeypatch):
    """The ``baseline.lock`` covers read, decision and write (5.2): two takers
    of one name at one commit measure the suite once — the second reads the
    risen part and writes nothing (the review's finding 9, break 1)."""
    import time

    root = baseline_project.make(tmp_path)
    head = baseline_project.head_of(root)
    from vsdd.config import load

    BL.create(root, "ingest", head=head)
    config = load(root / ".factory" / "factory.toml")
    measured: list[str] = []
    real_measure = BL._measure_part

    def slow_measure(ctx, row, tree, config_, outputs, commit):
        measured.append(row.name)
        time.sleep(0.2)  # both takers read before the first write
        return real_measure(ctx, row, tree, config_, outputs, commit)

    monkeypatch.setattr(BL, "_measure_part", slow_measure)
    answers: list[dict] = []

    def one(key: str) -> None:
        ctx = baseline_project.job_context(root, key=key, commit=head)
        answers.append(BL.take(ctx, "ingest", head, config=config, outputs=[]))

    threads = [threading.Thread(target=one, args=("t-one",)),
               threading.Thread(target=one, args=("t-two",))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(answers) == 2 and all(one["parts"]["tests"] for one in answers)
    assert sorted(measured) == ["lint", "tests"], measured  # each part once
    assert BL.read(root, "ingest").parts["tests"].mode == "ids"


def test_take_pages_before_summary(tmp_path, monkeypatch):
    """The take's writer, too, writes the pages before the summary counts
    them (5.2 (2); the review's finding 9, break 2)."""
    root = baseline_project.make(tmp_path)
    baseline_project.commit_suite(root, baseline_project.FAILED_A, "a failing suite")
    head = baseline_project.head_of(root)
    BL.create(root, "ingest", head=head)
    order: list[str] = []
    real_update = BL.closure_update

    def spy(project, standing, workflow, subject, mutate):
        order.append(f"{workflow}/{subject or 'summary'}")
        return real_update(project, standing, workflow, subject, mutate)

    monkeypatch.setattr(BL, "closure_update", spy)
    from vsdd.config import load

    ctx = baseline_project.job_context(root, commit=head)
    BL.take(ctx, "ingest", head, config=load(ctx.root / ".factory" / "factory.toml"),
            outputs=[])
    assert "baseline-page/ingest-tests-001" in order, order
    summary_at = [index for index, one in enumerate(order) if one == "ingest/summary"]
    page_at = [index for index, one in enumerate(order) if one.startswith("baseline-page/")]
    assert page_at and min(page_at) < min(summary_at), order


def test_two_takers(tmp_path):
    """Two takes of different names run at once; the lock keeps the records
    whole (5.2)."""
    root = baseline_project.make(tmp_path)
    head = baseline_project.head_of(root)
    from vsdd.config import load

    BL.create(root, "ingest", head=head)
    BL.create(root, "import", head=head)
    config = load(root / ".factory" / "factory.toml")
    problems: list[str] = []

    def one(name: str, key: str) -> None:
        ctx = baseline_project.job_context(root, key=key, commit=head)
        try:
            BL.take(ctx, name, head, config=config, outputs=[])
        except Exception as exc:  # noqa: BLE001 - the thread's answer
            problems.append(f"{name}: {exc}")

    threads = [threading.Thread(target=one, args=("ingest", "k1")),
               threading.Thread(target=one, args=("import", "k2"))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not problems, problems
    assert BL.read(root, "ingest").parts["tests"].mode == "ids"
    assert BL.read(root, "import").parts["tests"].mode == "ids"


def test_timeout_leaves_summary(tmp_path):
    """The job's limit: a ``JobTimeout`` to the job layer, the summary
    unchanged (5.1)."""
    import time

    from vsdd.gates.jobs import JobTimeout

    root = baseline_project.make(tmp_path)
    head = baseline_project.head_of(root)
    from vsdd.config import load

    set_keys(root, "commands", test="sleep 30")
    BL.create(root, "ingest", head=head)
    before = closure_read(root, "_standing", "ingest", "")
    config = load(root / ".factory" / "factory.toml")
    ctx = baseline_project.job_context(root, commit=head)
    ctx._deadline = time.monotonic() + 0.5
    with pytest.raises(JobTimeout):
        BL.take(ctx, "ingest", head, config=config, outputs=[])
    assert closure_read(root, "_standing", "ingest", "") == before
