"""`vsdd gate ingest` end to end (the widen plan's 1.4 O1, O2, R3; 3.4; D9,
D11). A refused call is ``ok: false``; a measured one answers the share and
leaves the relay record the step-results rule checks."""

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from tests.unit import baseline_project
from tests.unit import story_ready
from tests.unit._repo import set_keys
from vsdd.gates import gate_ingest as GI
from vsdd.gates import baseline as BL
from vsdd.gates.gate_ingest import measure
from vsdd.state.gate_evidence import evidence_read
from vsdd.state.runs import run_open

CITE = "the files the analyses cite: "
NEXT = Path(__file__).resolve().parents[2]


def _ready(tmp_path, *, name="proj", sources=None):
    root = baseline_project.make(tmp_path, name=name)
    if sources is not None:
        deficit = sources - len(GI._source_files(root, baseline_project.head_of(root)))
        for index in range(max(deficit, 0)):
            (root / "src" / f"mod{index}.py").write_text(f"value{index} = {index}\n",
                                                         encoding="utf-8")
        if deficit > 0:
            _git(root, "add", "-A")
            _git(root, "commit", "-qm", "more sources")
    run = baseline_project.make_ingest_run(root)
    return root, run


def _git(tree, *args):
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout


def _cite(root, *paths: str) -> None:
    directory = root / ".factory" / "analysis" / "codebase"
    directory.mkdir(parents=True, exist_ok=True)
    text = " ".join(f"`{one}`" for one in paths)
    (directory / "coverage.md").write_text(f"# analysis\n\n{CITE}{text}\n", encoding="utf-8")


def test_share_examples(tmp_path):
    """D9's arithmetic: 0 of 0 fails; 1 of 1, 4 of 5, 80 of 100 pass; 79 of
    100 and 0 of 5 fail."""
    root, _run = _ready(tmp_path, sources=1)
    cov = GI.coverage(root, baseline_project.head_of(root))
    assert cov["total"] >= 1 and cov["cited"] == 0  # no analysis: share 0
    files = sorted(GI._source_files(root, baseline_project.head_of(root)))
    _cite(root, *files)
    cov = GI.coverage(root, baseline_project.head_of(root))
    assert (cov["cited"], cov["total"]) == (len(files), len(files))
    assert cov["share"] >= GI.COVERAGE_MIN
    for total, cited in ((5, 4), (100, 79), (100, 80)):
        root2, _r = _ready(tmp_path / f"w{total}{cited}", name=f"p{total}{cited}",
                           sources=total)
        heads = sorted(GI._source_files(root2, baseline_project.head_of(root2)))[:cited]
        _cite(root2, *heads)
        cov = GI.coverage(root2, baseline_project.head_of(root2))
        passed = cov["share"] >= GI.COVERAGE_MIN
        assert passed == (cited / total >= GI.COVERAGE_MIN), (total, cited)


def test_share_met_and_relayed(tmp_path):
    """A passing measure: the metrics, the schema-valid result and the relay
    record the step-results rule accepts (D11, RG WG2-gates-7)."""
    root, run = _ready(tmp_path)
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    head = baseline_project.head_of(root)
    result = measure(root, "whatever", run, wait=180)
    assert result["ok"] is True and result["passed"] is True, result["failures"]
    assert result["gate"] == "ingest" and result["subject"] == "ingest"
    assert result["metrics"]["share"] == 1.0
    assert result["metrics"]["threshold"] == GI.COVERAGE_MIN
    assert result["metrics"]["baseline"]["parts"]["tests"]["mode"] == "ids"
    assert result["metrics"]["uncited_total"] == 0
    record = evidence_read(root, "ingest", "ingest", head)
    assert record is not None and record["passed"] is True
    # the real step-results rule: a relayed pass must match the store
    from vsdd.rules.step_results import _gate_blocks

    relayed = {"gates": [{"gate": "ingest", "subject": "ingest",
                          "sha": head, "passed": True}]}
    assert _gate_blocks(root, relayed) == []
    missing = {"gates": [{"gate": "ingest", "subject": "ingest",
                          "sha": "f" * 40, "passed": True}]}
    assert len(_gate_blocks(root, missing)) == 1


def test_below_share_and_no_source(tmp_path):
    """Under the share the gate fails naming which; no source file and no
    analysis file fail out loud (R3, 5.1)."""
    root, run = _ready(tmp_path, sources=2)
    _cite(root, "src/mod.py")  # 1 of 2
    result = measure(root, "", run, wait=180)
    assert result["ok"] is True and result["passed"] is False
    assert result["metrics"]["share"] == 0.5
    assert any("the cited share is 0.5" in one for one in result["failures"])
    relay = evidence_read(root, "ingest", "ingest", result["sha"])
    assert relay["passed"] is False  # a measured failure is relayed too

    empty = _ready(tmp_path / "e", name="empty")[0]
    set_keys(empty, "paths", source=[], tests=[])
    run2 = run_open(empty, workflow="ingest", cycle="_standing", session="s")
    result = measure(empty, "", run2["id"], wait=60)
    assert result["passed"] is False
    assert "no source file" in result["failures"][0]


def test_citation_forms(tmp_path):
    """A citation is the exact listed path between backticks, one line, one
    `:<digits>` or `:<digits>-<digits>` suffix less; glob characters, `./x`,
    absolute paths and directories cite nothing (5.4 (1), N2)."""
    root, _run = _ready(tmp_path)
    head = baseline_project.head_of(root)
    directory = root / ".factory" / "analysis" / "codebase"
    directory.mkdir(parents=True, exist_ok=True)
    text = (
        "cites: `src/mod.py` and `src/mod.py:3` and `src/mod.py:3-7`\n"
        "not: `src/mod.py:3:4` (two suffixes), `./src/mod.py`, "
        "`/abs/src/mod.py`, `src/*.py`, `src[0].py`, `src`\n"
        "nor a span `broken\n"
        "across lines and none in `code spans` of other files: `tools/x.py`\n"
    )
    (directory / "cites.md").write_text(text, encoding="utf-8")
    cited = GI.citations(root, {"src/mod.py", "tools/x.py"})
    assert cited == {"src/mod.py", "tools/x.py"}
    # a path with spaces and non-ASCII, exactly as git ls-files -z prints it
    (root / "src" / "s p").mkdir(exist_ok=True)
    (root / "src" / "s p" / "mó.py").write_text("a = 1\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "a spaced source file")
    listed = set(GI._source_files(root, baseline_project.head_of(root)))
    assert "src/s p/mó.py" in listed
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "spaced.md").write_text("`src/s p/mó.py` and `src/s p/mó.py:1`\n",
                                         encoding="utf-8")
    assert GI.citations(root, listed) == {"src/mod.py", "src/s p/mó.py"}
    assert GI.coverage(root, head)["total"] >= 1


def test_citations_differential(tmp_path):
    """A second reader of the 5.4 (1) sentence agrees over 2,000 generated
    texts (`ing::citations_differential`). The generator plants the form and
    line separators ``splitlines`` would break a line at, and the second
    reader splits on ``\\n`` like the gate's: a reader that breaks at a form
    separator disagrees (the review's finding 17 part 1)."""
    listed = {f"src/file{index}.py" for index in range(9)}
    for seed in range(2000):
        text = _generated_text(seed, listed)
        mine = GI.citations(_text_root(tmp_path, text), listed)
        theirs = _second_citations(text, listed)
        assert mine == theirs, (seed, text, mine, theirs)


#: The characters ``str.splitlines`` treats as line boundaries beside ``\n``.
SEPARATORS = ("\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029")


def _text_root(tmp_path, text: str):
    root = tmp_path / "texts"
    directory = root / ".factory" / "analysis" / "codebase"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "a.md").write_text(text, encoding="utf-8")
    return root


def _generated_text(seed: int, listed: set) -> str:
    forms = [
        "`{path}`", "pre `{path}:12` post", "`{path}:3-7`",
        "``{path}``", "` {path} `", "`{path}:{second}`",
        "./{path}", "/abs/{path}", "`{path}*`", "`{path}:{second}-`",
        "line one `src/file0.py:2` and `src/file{second}.py`\nanother",
        "`x{separator}`{path}`",
    ]
    chosen = forms[seed % len(forms)]
    separator = SEPARATORS[(seed // len(forms)) % len(SEPARATORS)]
    path = sorted(listed)[seed % len(listed)]
    return chosen.format(path=path, second=(seed + 1) % len(listed),
                         separator=separator) + "\n"


def _second_citations(text: str, listed: set) -> set:
    """The second reader of 5.4 (1): a left-to-right scanner, no shared code.
    Lines are split on ``\\n`` only (5.4 (1))."""
    cited = set()
    for line in text.split("\n"):
        line = line.rstrip("\r")
        index = 0
        while index < len(line):
            start = line.find("`", index)
            if start < 0:
                break
            end = line.find("`", start + 1)
            if end < 0:
                break
            span = line[start + 1 : end]
            if not span:
                index = start + 1
                continue
            index = end + 1
            match = re.fullmatch(r"(.+?):\d+(?:-\d+)?", span)
            if match:
                span = match.group(1)
            if span in listed:
                cited.add(span)
    return cited



def test_refusals(tmp_path, monkeypatch):
    """A run that is unknown, ended or not `ingest`; a hub; no local
    integration branch; an approved specification (R3)."""
    root, run = _ready(tmp_path)
    result = measure(root, "", "r-nope", wait=10)
    assert result["ok"] is False and "no run" in result["error"]

    other = run_open(root, workflow="verify", cycle="_standing", session="s")
    result = measure(root, "", other["id"], wait=10)
    assert result["ok"] is False and "not an ingest run" in result["error"]

    set_keys(root, "project", layout="hub")
    result = measure(root, "", run, wait=10)
    assert result["ok"] is False and "hub" in result["error"]
    set_keys(root, "project", layout="single")

    import vsdd.state.decisions as decisions

    monkeypatch.setattr(decisions, "spec_approved", lambda project: (True, "approved"))
    result = measure(root, "", run, wait=10)
    assert result["ok"] is False and "approved" in result["error"]
    monkeypatch.setattr(decisions, "spec_approved", lambda project: (False, ""))

    set_keys(root, "branches", integration="no-such-branch")
    result = measure(root, "", run, wait=10)
    assert result["ok"] is False and "no local integration branch" in result["error"]

    from vsdd.state.runs import run_end

    run_end(root, run)
    result = measure(root, "", run, wait=10)
    assert result["ok"] is False and "ended" in result["error"]  # R3's row


def test_store_corrupt(tmp_path):
    """A `factory.toml` that does not load: not attempted (5.1)."""
    root, run = _ready(tmp_path)
    (root / ".factory" / "factory.toml").write_text("not [ valid", encoding="utf-8")
    result = measure(root, "", run, wait=10)
    assert result["ok"] is False and "invalid" in result["error"]


def test_unset_commands(tmp_path):
    """Commands unset: every part `none`, the record says so (O2, D2)."""
    root, run = _ready(tmp_path)
    set_keys(root, "commands", test="", test_report="", lint="", lint_report="")
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    result = measure(root, "", run, wait=180)
    assert result["ok"] is True and result["passed"] is True
    taken = result["metrics"]["baseline"]
    assert taken["parts"]["tests"]["mode"] == "none"
    assert taken["parts"]["lint"]["mode"] == "none"
    assert sorted(taken["unmeasured"]) == ["format", "lint", "mutation", "scan", "tests"]
    from vsdd.gates.baseline import read

    record = read(root, "ingest")
    assert record.parts["tests"].mode == "none"


def test_debt_recorded(tmp_path):
    """A failing suite and failing lint are recorded; the gate passes by
    coverage alone (O2)."""
    root, run = _ready(tmp_path, sources=1)
    baseline_project.commit_suite(root, {"cases": [
        {"classname": "tests.mod", "name": "test_one", "outcome": "pass"},
        {"classname": "tests.mod", "name": "test_broken", "outcome": "fail"},
    ], "exit": 1}, "a failing suite")
    baseline_project.commit_findings(root, {
        "linty": [{"rule": "R1", "path": "src/mod.py", "line": 1}], "exit": 1},
        "a failing lint")
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    result = measure(root, "", run, wait=180)
    assert result["passed"] is True and result["ok"] is True
    taken = result["metrics"]["baseline"]["parts"]
    assert taken["tests"]["mode"] == "ids" and taken["tests"]["count"] == 1
    assert taken["lint"]["mode"] == "ids" and taken["lint"]["count"] == 1


def _break_record(summary_path, root, row):
    """One corruption of a record whose parts were measured, by row."""
    stored = json.loads(summary_path.read_text())
    baseline = stored["baseline"]
    if row == "kind":
        baseline["kind"] = "page"
    elif row == "digest":
        baseline["parts"]["tests"]["digest"] = "0" * 64
    elif row == "count":
        baseline["parts"]["tests"]["count"] = "x"
    elif row == "page":
        page = root / ".factory" / "cycles" / "_standing" / "units" / \
            "baseline-page.ingest-tests-001.json"
        page.unlink()
        baseline["parts"]["tests"]["pages"] = 1  # the summary still counts it
    summary_path.write_text(json.dumps(stored))


@pytest.mark.parametrize("row", ["kind", "digest", "count", "page"])
def test_corrupt_replaced(tmp_path, row):
    """A corrupt record: the ingest gate measures again over it, at the same
    head too (D11, 5.1; the review's finding 4)."""
    root, run = _ready(tmp_path)
    # a failing suite: the tests part is `ids` with a page its summary counts
    baseline_project.commit_suite(root, baseline_project.FAILED_A, "a failing suite")
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    first = measure(root, "", run, wait=180)
    assert first["passed"] is True
    summary = root / ".factory" / "cycles" / "_standing" / "units" / "ingest.json"
    _break_record(summary, root, row)
    from vsdd.gates.baseline import read
    from vsdd.state.store import root_of

    with pytest.raises(BL.BaselineError):
        read(root_of(root), "ingest")
    second = measure(root, "", run, wait=180)
    assert second["passed"] is True, second.get("error")
    assert read(root_of(root), "ingest").parts["tests"].mode == "ids"


def test_head_move_replaces(tmp_path):
    """At a new integration head the record is replaced there (D11)."""
    root, run = _ready(tmp_path)
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    first = measure(root, "", run, wait=180)
    old_head = first["sha"]
    (root / "src" / "new.py").write_text("new = 1\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the head moves")
    new_head = baseline_project.head_of(root)
    _cite(root, "src/mod.py", "src/new.py")
    second = measure(root, "", run, wait=180)
    assert second["sha"] == new_head and second["sha"] != old_head
    from vsdd.gates.baseline import read
    from vsdd.state.store import root_of

    record = read(root_of(root), "ingest")
    assert record.head == new_head
    # the record was replaced at the new head: its tests part was measured there
    assert record.parts["tests"].at == new_head


def test_launcher_round(tmp_path):
    """O1 through `py/launch.sh cli` by the clerk: the first call, with no
    wait, answers the pending object alone at exit 0, and the second answers
    the result (the review's finding 9, row 8: the pending branch)."""
    root, run = _ready(tmp_path)
    launch = NEXT / "plugins" / "vsdd-factory" / "py" / "launch.sh"
    environ = dict(os.environ)
    environ.update({"HOME": str(tmp_path), "CLAUDE_PROJECT_DIR": str(root)})

    def launch_json(*args: str, wait: str = "180"):
        # A run command carries a fresh marker per call (the fence's F2):
        # each launcher round is its own subprocess.
        environ["VSDD_CALLER"] = story_ready.write_caller(root)
        done = subprocess.run(
            ["sh", str(launch), "cli", "-C", str(root), *args, "--json", "--wait", wait],
            cwd=root, capture_output=True, text=True, env=environ, timeout=300,
        )
        return done.returncode, (json.loads(done.stdout) if done.stdout.strip() else {})

    code, pending = launch_json("gate", "ingest", "--run", run, wait="0")
    assert code == 0 and pending.get("ok") is True, pending
    assert pending.get("state") == "pending"  # the first round: exit 0, pending alone
    code, answer = launch_json("gate", "ingest", "--run", run)
    assert code == 1 and answer["passed"] is False  # no analysis yet
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    code, answer = launch_json("gate", "ingest", "--run", run)
    assert code == 0 and answer["passed"] is True, answer
    assert answer["metrics"]["baseline"]["parts"]["tests"]["mode"] == "ids"


def test_second_round_recounts_coverage_only(tmp_path):
    """After more analysis the coverage is counted again, the baseline not
    (O1): the job keyed by the head answers from its record."""
    root, run = _ready(tmp_path, sources=2)
    first = measure(root, "", run, wait=180)
    assert first["passed"] is False and first["metrics"]["cited"] == 0
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    second = measure(root, "", run, wait=180)
    assert second["passed"] is True
    assert second["metrics"]["cited"] == 2
    first_baseline, second_baseline = first["metrics"]["baseline"], second["metrics"]["baseline"]
    for key in ("parts", "unmeasured", "facts", "head"):
        assert second_baseline[key] == first_baseline[key], key
    assert second_baseline["changed"] is False  # every part in ids: nothing written again


def test_share_boundary(tmp_path):
    """The threshold passes: 80 of 100 sources is a pass, 79 a fail (D9's
    `>=` through `measure`; the review's finding 9, break 1)."""
    for cited_n, want in ((80, True), (79, False)):
        root, run = _ready(tmp_path / f"b{cited_n}", name=f"b{cited_n}", sources=100)
        files = sorted(GI._source_files(root, baseline_project.head_of(root)))
        _cite(root, *files[:cited_n])
        result = measure(root, "", run, wait=180)
        assert result["passed"] is want, (cited_n, result["failures"])


def test_unreadable_analysis(tmp_path):
    """An analysis file that cannot be read fails the gate naming it (3.4's
    row; the review's finding 6)."""
    root, run = _ready(tmp_path)
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    directory = root / ".factory" / "analysis" / "codebase"
    (directory / "secret.md").write_text("opaque\n", encoding="utf-8")
    (directory / "secret.md").chmod(0)
    try:
        result = measure(root, "", run, wait=180)
    finally:
        (directory / "secret.md").chmod(0o644)
    assert result["ok"] is True and result["passed"] is False, result
    assert result["failures"]
    assert "an analysis file cannot be read" in result["failures"][0]
    assert "secret.md" in result["failures"][0]


def test_relay_refused(tmp_path, monkeypatch):
    """A refused relay record is no pass: not attempted, naming the refusal
    (the review's finding 15 part 4)."""
    root, run = _ready(tmp_path)
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    import vsdd.state.gate_evidence as ge
    from vsdd.state.store import StoreRefused

    def refusing(*a, **k):
        raise StoreRefused("refused_code", "the relay is refused")

    monkeypatch.setattr(ge, "evidence_write", refusing)
    result = measure(root, "", run, wait=180)
    assert result["ok"] is False, result
    assert "the relay record was refused" in result["error"]


def test_citation_separator_forms(tmp_path):
    """Lines split on ``\\n`` only (5.4 (1); the review's finding 17 part 1):
    a form or line separator is part of the line, so a path that carries one
    cites nothing and the plain path in the same line still cites."""
    root, _run = _ready(tmp_path)
    directory = root / ".factory" / "analysis" / "codebase"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "seps.md").write_text(
        "glued: `src/mod.py\x0cx` and `src/mod.py\x85x`\n"
        "whole: `src/mod.py` and `tools/x.py\x1d`\n",
        encoding="utf-8")
    cited = GI.citations(root, {"src/mod.py", "tools/x.py"})
    assert cited == {"src/mod.py"}
    (directory / "plain.md").write_text("again: `tools/x.py`\n", encoding="utf-8")
    assert GI.citations(root, {"src/mod.py", "tools/x.py"}) == {"src/mod.py", "tools/x.py"}


def test_citation_form_feed_is_within_line(tmp_path):
    """Lines split on ``\\n`` only (5.4 (1); the review's finding 17 part 1):
    a form separator inside a spent span leaves the rest of the line without
    an opener, so the path after it cites nothing — a reader that breaks the
    line at the separator would cite it."""
    root, _run = _ready(tmp_path)
    directory = root / ".factory" / "analysis" / "codebase"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "lone.md").write_text("odd: `x\x0c`src/mod.py`\n", encoding="utf-8")
    assert GI.citations(root, {"src/mod.py"}) == set()


def test_pending_then_result(tmp_path):
    """O1's first round with no wait answers the pending object alone; the
    second round answers the result (the review's finding 9, row 7)."""
    root, run = _ready(tmp_path)
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    pending = measure(root, "", run, wait=0)
    assert pending["ok"] is True and pending.get("state") == "pending", pending
    assert "metrics" not in pending  # the pending object alone
    result = measure(root, "", run, wait=180)
    assert result["ok"] is True and result["passed"] is True, result["failures"]


def test_paths_rows(tmp_path):
    """3.4's rows' shapes: the share-met metrics, the pending object, the
    not-attempted refusal (the review's finding 20 part 1)."""
    root, run = _ready(tmp_path)
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    result = measure(root, "", run, wait=180)
    assert result["ok"] is True and result["passed"] is True
    assert set(result["metrics"]) == {"share", "cited", "total", "threshold",
                                      "uncited", "uncited_total", "baseline"}
    pending = measure(root, "", baseline_project.make_ingest_run(root), wait=0)
    assert pending.get("state") == "pending" and "metrics" not in pending, pending
    refused = measure(root, "", "r-none", wait=10)
    assert refused["ok"] is False and refused["failures"]
    assert set(refused) >= {"ok", "gate", "subject", "passed", "sha", "evidence",
                            "failures", "error", "metrics"}


def test_job_failed_row(tmp_path):
    """3.4's row 'the job failed, or the record was refused': the answer is
    not attempted, naming it (the review's finding 9, row 9)."""
    root, run = _ready(tmp_path)
    error = GI._baseline_answer(baseline_project.head_of(root),
                                {"ok": False,
                                 "error": "the record was refused: unsafe_id: no"})
    assert error[0] == {} and "the record was refused" in error[1]
    result = measure(root, "", "r-none", wait=10)
    assert result["ok"] is False and result["failures"] == [result["error"]]


def test_job_refused_record_row(tmp_path):
    """3.4's row through a real job: a foreign record at the tests page's
    path refuses the take, and the gate answers not attempted, not a pass
    that measured nothing (the review's finding 9, row 3 of the second
    round)."""
    root, run = _ready(tmp_path)
    baseline_project.commit_suite(root, baseline_project.FAILED_A, "a failing suite")
    _cite(root, *sorted(GI._source_files(root, baseline_project.head_of(root))))
    from vsdd.state.cycles import closure_update

    def mutate(record):
        record["baseline"] = {"note": "someone else's record"}

    closure_update(root, "_standing", "baseline-page", "ingest-tests-001", mutate)
    result = measure(root, "", run, wait=180)
    assert result["ok"] is False and result["passed"] is False, result
    # the take's answer names the page that could not serve
    assert "ingest-tests-001" in result["error"], result["error"]


def test_analysis_not_utf8(tmp_path):
    """The analysis texts are decoded strictly: a file that is not UTF-8
    fails the gate naming it, though its bytes would cite under a lossy
    decoding (3.4's row; the review's finding 6)."""
    root, run = _ready(tmp_path, sources=5)
    files = sorted(GI._source_files(root, baseline_project.head_of(root)))
    _cite(root, *files)
    directory = root / ".factory" / "analysis" / "codebase"
    (directory / "broken.md").write_bytes(b"\xff\xfe`src/mod.py`\n")
    result = measure(root, "", run, wait=180)
    assert result["ok"] is True and result["passed"] is False, result
    assert "an analysis file cannot be read" in result["failures"][0]
    assert "broken.md" in result["failures"][0]
