"""Reading finding reports: the SARIF grammar, the identity of a finding, the
deletion rule (the widen plan's D7, 5.4 (2), `fnd::`)."""

import json
import subprocess

import pytest

from vsdd.gates import baseline as BL
from vsdd.gates.junit import read_report

FIXTURES = __import__("pathlib").Path(__file__).resolve().parent / "fixtures" / "sarif"


def test_sarif_forms(tmp_path):
    """The grammar of 5.4 (2): relative paths, ``file:`` URIs percent-decoded,
    a missing location, startLine from 1."""
    tree = tmp_path / "tree"
    (tree / "src").mkdir(parents=True)
    (tree / "src" / "mod.py").write_text("value = 1\n", encoding="utf-8")
    report = {
        "runs": [
            {
                "tool": {"driver": {"name": "linty"}},
                "results": [
                    {
                        "ruleId": "R1",
                        "locations": [
                            {
                                "physicalLocation": {
                                    "artifactLocation": {"uri": "src/mod.py"},
                                    "region": {"startLine": 1},
                                }
                            }
                        ],
                    },
                    {
                        "ruleId": "R2",
                        "locations": [
                            {
                                "physicalLocation": {
                                    "artifactLocation": {
                                        "uri": "file://" + str(tree / "src" / "mod.py")
                                    },
                                    "region": {"startLine": 1},
                                }
                            }
                        ],
                    },
                    {"ruleId": "R3"},
                ],
            }
        ]
    }
    path = tree / "report.sarif"
    path.write_text(json.dumps(report), encoding="utf-8")
    findings = BL.read_sarif(path, tree)
    assert [(one.tool, one.rule, one.path, one.line) for one in findings] == [
        ("linty", "R1", "src/mod.py", 1),
        ("linty", "R2", "src/mod.py", 1),
        ("linty", "R3", "", 0),
    ]
    # a non-ascii, percent-encoded file uri
    (tree / "src" / "mód.py").write_text("deux = 2\n", encoding="utf-8")
    report["runs"][0]["results"] = [{
        "ruleId": "R",
        "locations": [{"physicalLocation": {
            "artifactLocation": {"uri": "file://" + str(tree / "src" / "m%C3%B3d.py")},
            "region": {"startLine": 1}}}],
    }]
    path.write_text(json.dumps(report), encoding="utf-8")
    found = BL.read_sarif(path, tree)
    assert found[0].path == "src/mód.py"


@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(lambda data: data.pop("runs"), id="no runs"),
        pytest.param(lambda data: data["runs"].append({"tool": {"driver": {}}}),
                     id="no tool"),
        pytest.param(lambda data: data["runs"][0].pop("results"), id="no results"),
        pytest.param(lambda data: data["runs"][0]["results"].append({}), id="no ruleId"),
        pytest.param(lambda data: data["runs"][0]["results"][0].update(
            {"locations": [{"physicalLocation": {"artifactLocation": {"uri": "x.py"},
                                                  "region": {"startLine": 0}}}]}),
            id="startLine 0"),
        pytest.param(lambda data: data["runs"][0]["results"][0].update(
            {"locations": {"physicalLocation": {}}}),
            id="locations not a list"),
        pytest.param(lambda data: data["runs"][0]["results"][0].update(
            {"locations": [{"physicalLocation": {"artifactLocation": {"uri": "../outside.py"},
                                                  "region": {"startLine": 1}}}]}),
            id="uri climbs out of the tree"),
        pytest.param(lambda data: data["runs"][0]["results"][0].update(
            {"locations": [{"physicalLocation": {"artifactLocation": {"uri": "/etc/profile"},
                                                  "region": {"startLine": 1}}}]}),
            id="absolute uri"),
    ],
)
def test_unreadable(tmp_path, mutate):
    """Absent, not JSON, no ``runs``, no ``ruleId``, a bad line:
    :class:`ReportError`, never an empty list (5.1)."""
    tree = tmp_path / "tree"
    tree.mkdir()
    data = {"runs": [{"tool": {"driver": {"name": "t"}}, "results": [{"ruleId": "r"}]}]}
    mutate(data)
    path = tree / "r.sarif"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(BL.ReportError):
        BL.read_sarif(path, tree)
    (tree / "broken.sarif").write_text("{not json", encoding="utf-8")
    with pytest.raises(BL.ReportError):
        BL.read_sarif(tree / "broken.sarif", tree)
    with pytest.raises(BL.ReportError):
        BL.read_sarif(tree / "missing.sarif", tree)


def test_tracked_report_kept(tmp_path):
    """Deleting a report: a tracked one is kept and reads as
    :class:`ReportError` next time; an untracked one goes (5.3 (a))."""
    tree = tmp_path / "tree"
    tree.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=tree, check=True)
    (tree / "tracked.sarif").write_text("{}", encoding="utf-8")
    subprocess.run(["git", "add", "tracked.sarif"], cwd=tree, check=True)
    BL._drop_report(tree, "tracked.sarif")
    assert (tree / "tracked.sarif").is_file()
    (tree / "fresh.sarif").write_text("{}", encoding="utf-8")
    BL._drop_report(tree, "fresh.sarif")
    assert not (tree / "fresh.sarif").exists()


def test_identity(tmp_path):
    """A finding's identity hashes the line's text, whitespace collapsed, in
    the measured tree: 40 lines lower it is the same finding, a changed line
    is another (D7)."""
    tree = tmp_path / "tree"
    (tree / "src").mkdir(parents=True)
    (tree / "src" / "mod.py").write_text("value  =  1\n" + "\n" * 40 + "other = 2\n",
                                         encoding="utf-8")
    path = tree / "r.sarif"
    path.write_text(json.dumps({"runs": [
        {"tool": {"driver": {"name": "t"}}, "results": [
            {"ruleId": "R", "locations": [{"physicalLocation": {
                "artifactLocation": {"uri": "src/mod.py"},
                "region": {"startLine": 1}}}]}]}]}), encoding="utf-8")
    first = BL.read_sarif(path, tree)[0]
    assert first.identity == "t|R|src/mod.py|" + BL.ident("value = 1")

    # the same line, 40 lines lower: one identity
    (tree / "src" / "mod.py").write_text("\n" * 40 + "value  =  1\n", encoding="utf-8")
    path.write_text(json.dumps({"runs": [
        {"tool": {"driver": {"name": "t"}}, "results": [
            {"ruleId": "R", "locations": [{"physicalLocation": {
                "artifactLocation": {"uri": "src/mod.py"},
                "region": {"startLine": 41}}}]}]}]}), encoding="utf-8")
    moved = BL.read_sarif(path, tree)[0]
    assert moved.identity == first.identity

    # a changed line: another identity
    (tree / "src" / "mod.py").write_text("\n" * 40 + "value  =  3\n", encoding="utf-8")
    changed = BL.read_sarif(path, tree)[0]
    assert changed.identity != first.identity


def test_sarif_differential(tmp_path):
    """A second reader of the 5.4 (2) sentence agrees with the first over
    generated reports (`fnd::sarif_differential`)."""
    tree = tmp_path / "tree"
    tree.mkdir(parents=True)
    agreed = 0
    for seed in range(200):
        data = _generated(seed)
        path = tree / f"r{seed}.sarif"
        path.write_text(json.dumps(data), encoding="utf-8")
        try:
            mine = [(one.tool, one.rule, one.path, one.line, one.identity)
                    for one in BL.read_sarif(path, tree)]
        except BL.ReportError:
            mine = None
        try:
            theirs = _second_reader(path, tree)
        except BL.ReportError:
            theirs = None
        assert mine == theirs, seed
        agreed += 1
    assert agreed == 200


def _generated(seed: int) -> dict:
    """A SARIF report from `seed`: the grammar's corners, valid and not."""
    results = []
    for index in range((seed % 3) + 1):
        result = {"ruleId": f"R{index}"}
        if (seed + index) % 3 == 0:
            spot = {"artifactLocation": {"uri": f"src/m{index}.py"}}
            if (seed + index) % 2 == 0:
                spot["region"] = {"startLine": (seed % 5) + 1}
            result["locations"] = [{"physicalLocation": spot}]
        elif (seed + index) % 3 == 1:
            result["locations"] = [{"physicalLocation": {
                "artifactLocation": {"uri": f"file:///outside/{index}"}}}]
        results.append(result)
    runs = [{"tool": {"driver": {"name": f"tool{seed % 2}"}}, "results": results}]
    if seed % 7 == 0:
        del runs[0]["tool"]
    if seed % 11 == 0:
        runs.append({"tool": {"driver": {"name": "x"}}})  # no results
    return {"runs": runs}


def _second_reader(path, tree):
    """The second reader: a hand walk of the 5.4 (2) sentence, no shared code."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise BL.ReportError("no object")
    runs = data.get("runs")
    if not isinstance(runs, list):
        raise BL.ReportError("no runs")
    out = []
    for run in runs:
        try:
            name = run["tool"]["driver"]["name"]
        except (KeyError, TypeError) as exc:
            raise BL.ReportError(f"{path}: a run names no tool") from exc
        results = run.get("results")
        if not isinstance(results, list):
            raise BL.ReportError(f"{path}: a run holds no results")
        for result in results:
            rule = result.get("ruleId")
            if not isinstance(rule, str) or not rule:
                raise BL.ReportError(f"{path}: a result names no ruleId")
            line, where = 0, ""
            locations = result.get("locations")
            if isinstance(locations, list) and locations:
                try:
                    spot = locations[0]["physicalLocation"]
                    uri = spot["artifactLocation"]["uri"]
                    line = spot["region"]["startLine"]
                except (KeyError, TypeError) as exc:
                    raise BL.ReportError(f"{path}: a misshaped location") from exc
                if uri.startswith("file://"):
                    from urllib.parse import unquote

                    resolved = (Path_(tree) / unquote(uri[len("file://"):])).resolve()
                    try:
                        where = resolved.relative_to(Path_(tree).resolve()).as_posix()
                    except ValueError as exc:
                        raise BL.ReportError(f"{path}: the file uri is not under the tree") from exc
                else:
                    where = uri
                if not isinstance(line, int) or isinstance(line, bool) or line < 1:
                    raise BL.ReportError(
                        f"{path}: a location's startLine is not an int from 1"
                    )
            text = ""
            if where and line:
                try:
                    text = (Path_(tree) / where).read_text(
                        encoding="utf-8", errors="replace"
                    ).splitlines()[line - 1]
                    text = " ".join(text.split())
                except (OSError, IndexError):
                    text = ""
            identity = f"{name}|{rule}|{where}|" + (BL.ident(text) if text else "")
            out.append((name, rule, where, line, identity))
    return out


def Path_(tree):
    import pathlib

    return pathlib.Path(tree)


def test_fixtures_read():
    """The shipped fixtures of ``fixtures/sarif`` read: the clean one a list,
    the broken one :class:`ReportError`."""
    findings = BL.read_sarif(FIXTURES / "clean.sarif.json", FIXTURES)
    assert findings and findings[0].tool == "linty"
    with pytest.raises(BL.ReportError):
        BL.read_sarif(FIXTURES / "broken.sarif.json", FIXTURES)


def test_read_report_still_the_base_reader(tmp_path):
    """The JUnit reader stays the base's: a report of one failure reads (the
    comparison's `first` lists read_report's failing identities)."""
    report = tmp_path / "junit.xml"
    report.write_text(
        "<testsuite><testcase classname='c' name='ok'/>"
        "<testcase classname='c' name='bad'><failure message='x'/></testcase>"
        "</testsuite>",
        encoding="utf-8",
    )
    cases = read_report(report)
    assert [one.identity for one in cases.values() if one.failed or one.harness_error] \
        == ["c::bad"]
