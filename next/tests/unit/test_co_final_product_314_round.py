"""ORCH-1620 (the close-out's round co-final-product-314): a failed gate's
kept evidence names its failed checks and, for lint, the findings that are
new against the baseline, in the form the passing record already uses for its
checks (ruling (E2)(b) of the orchestrating session, with its bound: no
verdict, exit status or answer of any gate moves; no passing record changes).

The form is the wave record's ``checks`` map: one row per check, ``passed``
beside ``exit`` and the judge's own counts (``treejob._judge_all`` writes
it; landed ``test_gate_wave_job.py::test_pass_records_everything`` pins it).

Measured on the base b0e328d2 on 2026-12-08, through the real launcher on
the landed builders, the kept record of a failed green gate held exactly the
keys ``at, diff_patch, flaky, gate, passed, patch_id, schema, seq, sha,
subject`` — no check named — while the failed wave record carried
``checks`` with a row per judged check. Hence the green gate's half is made
here, and the wave gate's half is pinned as the base has it (its rows stand;
the identities of its new lint findings are taken inside
``gate_wave._lint_baseline``, a line another round holds).

Every world here is measured through the real launcher (``dispatch``) on the
landed builders: ``gate_project``/``baseline_project`` products, the wave's
own worker. The evidence store keeps a record under an 8,000-byte cap
(``write_record`` raises ``over_cap`` past it), so a row's new-finding list
holds nineteen named findings and one final ``and <n> more`` line, twenty in
all, each cut to 200 UTF-8 bytes, and the whole ``checks`` map is bounded to
2,000 encoded bytes — the failed record keeps its place under the cap
however many findings a row began with (measured on this base 2026-12-08:
two rows of 30 findings of 199 characters each answer a map of about
7,800 bytes, over the cap without the budget).

The map's own budget is a constant and no more (ORCH-1730, ruling (T1)):
where the record is whole, the green job bounds ``checks`` once more
against the store's own measure — the named entries of the longest list
leave, then every ``new`` list, then the map — so a failed gate keeps its
record wherever the base kept one, and a record that is over the cap
without ``checks`` is refused in the base's words.

The bound's two edges are held by the walk itself (ORCH-1900, rows C19 and
C20): where the store's own cap binds, the kept map keeps the most the cap
allows — one shedding step fewer would not have been kept — and the walk's
bare rows hold a part's ``exit`` by its value, not the key's presence.
"""

import json
import re
import sys
import time
from pathlib import Path

from tests.unit import gate_project
from tests.unit.gate_project import STORY, run_gate
from tests.unit.test_baseline_green import (
    FLAKE_CLASS,
    _head,
    case,
    green,
    make,
    name_baseline,
    red_passes,
    story_base,
    suite,
)
from tests.unit.test_gate_green import IMPL, green_ready
from tests.unit.test_gate_wave_job import FAILING_TEST, _work, delivered

#: The keys the green record held on the base, measured (see above); a
#: failed record adds ``checks`` and nothing else.
GREEN_KEYS = {"at", "diff_patch", "flaky", "gate", "passed", "patch_id",
              "schema", "seq", "sha", "subject"}


def _baseline_world(d):
    """The sample product, its red passed, a baseline named and taken at the
    story's base: the world of landed ``test_baseline_green``, whose base
    carries the one lint finding R1 (``CLEAN_BASE``) and whose head passes
    what the base failed."""
    root, run, env = make(d, lint={})
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")),
        findings=CLEAN_BASE)
    name_baseline(root, head=_head(root))
    return root, run, env


def _commit(root, findings, cases):
    """The story's fix commit: ``cases`` are the head suite's case dicts."""
    gate_project.commit_story(
        root, {"tally/blade.py": gate_project.BLADE_FIXED,
               "findings.json": json.dumps(findings),
               "suite.json": json.dumps(suite(*cases))},
        "the story's fix, measured at green")


PASS_BASE = [case(FLAKE_CLASS, "test_mean_single_value")]
CLEAN_BASE = {"linty": [{"rule": "R1", "path": "src/mod.py", "line": 1}]}

#: Thirty findings whose spoken form is exactly 199 ASCII characters —
#: ``linty R01`` plus the path and the line — just under the 200-byte entry
#: cut, so the size of the row comes from the count of the entries alone.
FAR_FINDINGS = [{"rule": f"R{index:02d}", "path": "x" * (188 - len(str(index))),
                 "line": index}
                for index in range(1, 31)]


def _record_of(result) -> dict:
    return json.loads(Path(result["evidence"]).read_text())


def test_passing_green_record_gains_no_checks(tmp_path):
    """The bound: no passing record changes. The keys are exactly the ten
    the base wrote (measured 2026-12-08, see the module docstring)."""
    d = tmp_path / "pass"
    root, run, env, _red = green_ready(d)
    code, result, _err = run_gate(root, "gate", "green", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 0 and result["passed"] is True, result["failures"]
    record = _record_of(result)
    assert set(record) == GREEN_KEYS


def test_failed_green_record_names_the_new_lint_findings(tmp_path):
    """(E2)(b)'s own world: the story's green gate fails on a lint finding
    that is new against the baseline, and the kept record names the lint
    check that failed with the findings, the way the failure lines name
    them. The world is landed ``test_lint_new_and_was_clean``'s: the head
    keeps the base's R1 and adds R2, and the baseline's take read the
    sample's empty findings, so both read as new."""
    d = tmp_path / "lint"
    root, run, env = _baseline_world(d)
    newer = {"linty": [
        {"rule": "R1", "path": "src/mod.py", "line": 1},
        {"rule": "R2", "path": "src/mod.py", "line": 2}]}
    _commit(root, newer, PASS_BASE + [case("tests.mod", "Suite::test_story_own")])
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result
    assert "new lint finding: linty R2 src/mod.py:2" in result["failures"]
    record = _record_of(result)
    assert record["checks"] == {
        "lint": {"passed": False, "exit": 0,
                 "new": ["linty R1 src/mod.py:1", "linty R2 src/mod.py:2"]},
    }


def test_failed_green_record_names_a_failing_test(tmp_path):
    d = tmp_path / "test"
    root, run, env = _baseline_world(d)
    # the head takes the base's finding out, so the lint part passes and the
    # one failure is the test the baseline does not list
    _commit(root, {}, PASS_BASE + [
        case("tests.mod", "Suite::test_stranger", "fail")])
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result
    record = _record_of(result)
    assert record["checks"] == {"test": {"passed": False, "exit": 1}}


def test_failed_green_record_names_the_static_block(tmp_path):
    """A static failure runs no command: the one row is the static block's."""
    d = tmp_path / "static"
    root, run = gate_project.make_project(d)
    gate_project.red_commit(root)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED},
                              "the fix")
    env = gate_project.env_with(root, IMPL)
    code, result, _err = run_gate(root, "gate", "green", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 1 and result["passed"] is False
    assert any("no red record" in one for one in result["failures"])
    record = _record_of(result)
    assert record["checks"] == {"static": {"passed": False}}


def test_failed_green_record_names_commands_without_a_baseline(tmp_path):
    """Without a baseline record every command's own failure stands, and the
    row names the command with its exit (the suite's failed case rode the
    report as well as its exit)."""
    d = tmp_path / "commands"
    failing = f"{sys.executable} -c 'import sys; sys.exit(3)'"
    root, run, env, _red = green_ready(
        d, lint=f"{sys.executable} -c 'import sys; sys.exit(1)'",
        format_check=failing)
    writer = (
        "import pathlib, sys\n"
        "pathlib.Path('build').mkdir(exist_ok=True)\n"
        "pathlib.Path('build/junit.xml').write_text(\n"
        "    \"<?xml version='1.0'?><testsuites><testsuite name='s'>\"\n"
        "    \"<testcase classname='t.one' name='two'><failure message='m'>x</failure>\"\n"
        "    \"</testcase></testsuite></testsuites>\")\n"
        "sys.exit(1)\n"
    )
    gate_project.commit_story(root, {"tools/write_report.py": writer}, "the writer")
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test=f"{sys.executable} tools/write_report.py")
    code, result, _err = run_gate(root, "gate", "green", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 1 and result["passed"] is False
    record = _record_of(result)
    assert record["checks"] == {
        "lint": {"passed": False, "exit": 1},
        "format_check": {"passed": False, "exit": 3},
        "test": {"passed": False, "exit": 1},
    }


def test_many_new_findings_are_bounded(tmp_path):
    """A record stays under its cap: at most nineteen named findings and one
    ``and <n> more`` line, twenty in all, each cut to 200 UTF-8 bytes — 25
    new findings read 19 names and the count."""
    d = tmp_path / "many"
    rules = [{"rule": f"R{index}", "path": "src/mod.py", "line": index}
             for index in range(1, 26)]
    root, run, env = _baseline_world(d)
    _commit(root, {"linty": rules}, PASS_BASE + [case("tests.mod", "Suite::test_story_own")])
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result
    row = _record_of(result)["checks"]["lint"]
    new = row["new"]
    assert len(new) <= 20
    assert all(len(one) <= 200 for one in new)
    assert new[-1] == "and 6 more" and new[-2] == "linty R19 src/mod.py:19"


def test_failed_green_record_declares_its_keys(tmp_path):
    """The record stays a declared shape: every key the failed green record
    carries, ``checks`` among them, is a property of the shipped
    evidence-record schema."""
    from tests.design import design_path

    d = tmp_path / "declared"
    root, run, env = _baseline_world(d)
    _commit(root, CLEAN_BASE, PASS_BASE + [
        case("tests.mod", "Suite::test_stranger", "fail")])
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result
    record = _record_of(result)
    assert set(record) - GREEN_KEYS == {"checks"}
    schema = json.loads(
        design_path("schemas/evidence-record.schema.json").read_text())
    assert set(record) <= set(schema["properties"])


def test_the_tests_refusal_line_names_the_tests_row():
    """The tests part's refusal line — ``_with_baseline`` writes it when a
    mode-`exit` part's suite exits 0 over failing cases (ORCH-683's way (A))
    — names the tests row, not the static block."""
    from vsdd.gates.gatelib import _failed_check_rows

    rows = _failed_check_rows(
        ["commands.test exited 0 and its report names failing cases: 1 failed"],
        {"test": 0}, {})
    assert rows == {"test": {"passed": False, "exit": 0}}


def test_the_flags_suite_line_names_the_tests_row():
    """The flags' ``F-ON:`` lines (``story_checks``' suite run with the
    override) are the story's own tests failing: they name the tests row."""
    from vsdd.gates.gatelib import _failed_check_rows

    rows = _failed_check_rows(
        ["F-ON: tests.mod::Suite::test_x fails with the flag on"], {}, {})
    assert rows == {"test": {"passed": False}}


def _two_report_world(d):
    """The baseline world with the format part taught the same fake lint,
    its keys set before the take so the baseline measures both parts at the
    story's base."""
    from tests.unit._repo import set_keys

    root, run, env = make(d, lint={})
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")),
        findings=CLEAN_BASE)
    set_keys(root, "commands",
             format_check=f"{sys.executable} tools/fake_lint.py build/format.sarif",
             format_report="sarif:build/format.sarif")
    name_baseline(root, head=_head(root))
    return root, run, env


def test_the_budget_holds_two_report_parts_under_the_cap(tmp_path):
    """The rider's bound: lint and format_check each with 30 new findings of
    199 characters, the world the base refuses with ``over_cap`` (a map of
    about 7,800 bytes, a record of 8,139). The record stays under the cap,
    the failure lines are the findings as on the base, and each row ends
    with its count line — the row named after the part's command, as
    ``baseline.PARTS`` spells it."""
    d = tmp_path / "budget"
    root, run, env = _two_report_world(d)
    _commit(root, {"linty": FAR_FINDINGS},
            PASS_BASE + [case("tests.mod", "Suite::test_story_own")])
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result
    failures = result["failures"]
    # the answer's own list stays under its long-standing cap of 20 lines
    # (`capped_failures`): the sixty additions read nineteen lint findings
    # and the count of the rest
    assert sum(one.startswith("new lint finding: ") for one in failures) == 19
    assert failures[-1] == "and 41 more", failures
    assert not any("over_cap" in one for one in failures), failures
    assert result["evidence"], result
    checks = _record_of(result)["checks"]
    assert set(checks) == {"lint", "format_check"}
    for name in ("lint", "format_check"):
        row = checks[name]
        assert row["passed"] is False and "exit" in row
        new = row["new"]
        assert new[-1].startswith("and ") and new[-1].endswith(" more")
        assert len(new) - 1 + int(new[-1].split()[1]) == 30
        assert all(len(one.encode("utf-8")) <= 200 for one in new)
    from vsdd.gates.gatelib import _checks_bytes

    assert _checks_bytes(checks) <= 2_000  # the map's own budget
    size = Path(result["evidence"]).stat().st_size
    assert size < 8_000, size


def test_cjk_paths_are_cut_by_bytes(tmp_path):
    """One lint row of 30 new findings whose CJK paths make each spoken
    finding about three bytes a character (573 bytes, 199 characters): the
    row's entries are cut to 200 UTF-8 bytes, not to 200 characters, and the
    record stays under its cap where the base's refusal stood."""
    d = tmp_path / "cjk"
    root, run, env = _baseline_world(d)
    findings = [{"rule": f"R{index:02d}", "path": "目" * 187, "line": index}
                for index in range(1, 31)]
    _commit(root, {"linty": findings},
            PASS_BASE + [case("tests.mod", "Suite::test_story_own")])
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result
    failures = result["failures"]
    assert sum(one.startswith("new lint finding: ") for one in failures) == 19
    assert failures[-1] == "and 11 more", failures
    assert not any("over_cap" in one for one in failures), failures
    assert result["evidence"], result
    record = _record_of(result)
    row = record["checks"]["lint"]
    new = row["new"]
    assert new[-1].startswith("and ") and new[-1].endswith(" more")
    assert len(new) - 1 + int(new[-1].split()[1]) == 30
    assert all(len(one.encode("utf-8")) <= 200 for one in new)
    from vsdd.gates.gatelib import _checks_bytes

    assert _checks_bytes(record["checks"]) <= 2_000  # the map's own budget
    size = Path(result["evidence"]).stat().st_size
    assert size < 8_000, size


#: One flaky identity is twenty-three bytes of the record (``tests.f.C000``
#: with its case name, its quotes and its comma), and a pad byte moves the
#: record byte for byte; the record also carries the project's own path,
#: whose length is this machine's, so the pad that lands a world at a
#: measured size is solved by a probe of the world and never typed (ruling
#: (T1) of ORCH-1730). The short class name keeps a world of hundreds of
#: identities small enough that the pad has room to land it wherever the
#: temp root's length puts it (co-final-product-314-r2-C1-1).
_FLAKY_IDENTITY_BYTES = 23

#: The keys of a failed record before this round, measured on the base
#: (see the module docstring): what the record without ``checks`` holds.
_FAILED_KEYS = GREEN_KEYS


def _flaky_world_measured(base, target, count, findings=None, two=False,
                          stranger=True):
    """A flaky world (``tests.f.C<nnn>`` identities, one case name, the first
    padded) whose record without ``checks`` measures ``target`` bytes. The
    size is the store's own encoding of the record without ``checks``
    (co-final-product-314-r2-C1-2: the ``, "checks":`` separator counts in).
    The pad is solved from a probe of the world on this machine — the probe
    keeps a record wherever the base kept one, by landing the first measure
    at or under the smallest step — and each build answers
    ``{'code', 'result', 'record', 'kept', 'size', 'names', 'root',
    'head'}``: the last two are the world's project and the story's head,
    which ``_holds_the_worlds_facts`` reads."""

    slots = iter(range(1_000))

    def build(n, pad):
        d = base / f"w{next(slots):04d}"  # equal-length names: the project
        names = [f"tests.f.C{i:03d}" + ("z" * pad if i == 0 else "")
                 for i in range(n)]
        known = ([case(FLAKE_CLASS, "test_mean_single_value")]
                 + [case(name, "test_f") for name in names])
        root, run, env = make(d, base_suite=suite(*known),
                              lint={} if findings is not None else None)
        red_passes(root, run, env, suite(
            case(FLAKE_CLASS, "test_mean_single_value"),
            *[case(name, "test_f", "fail") for name in names],
            case("tests.mod", "Suite::test_story_own", "fail")),
            findings=CLEAN_BASE if findings is not None else None)
        if two:
            from tests.unit._repo import set_keys

            set_keys(root, "commands",
                     format_check=(
                         f"{sys.executable} tools/fake_lint.py build/format.sarif"),
                     format_report="sarif:build/format.sarif")
        name_baseline(root, head=_head(root))
        cases = ([case(FLAKE_CLASS, "test_mean_single_value"),
                  case("tests.mod", "Suite::test_story_own")]
                 + [case(name, "test_f") for name in names])
        if stranger:
            cases.append(case("tests.mod", "Suite::test_stranger", "fail"))
        files = {"tally/blade.py": gate_project.BLADE_FIXED,
                 "suite.json": json.dumps(dict(suite(*cases), flake="test_f"))}
        if findings is not None:
            files["findings.json"] = json.dumps(findings)
        head = gate_project.commit_story(root, files, "the walk's fix")
        code, result, _err = green(root, run, env)
        kept = bool(result["evidence"]) and Path(result["evidence"]).is_file()
        record = _record_of(result) if kept else None
        size = None
        if kept:
            # the record without ``checks`` measured the way the store
            # encodes it (compact, ensure_ascii=False): a kept record of the
            # map, the separator ``, "checks":`` and the map's bytes — the
            # helper of co-final-product-314-r2-C1-2.
            without = {key: value for key, value in record.items()
                       if key != "checks"}
            size = len(json.dumps(without, separators=(",", ":"),
                                  ensure_ascii=False).encode(
                                      "utf-8", "backslashreplace"))
        return {"code": code, "result": result, "record": record,
                "kept": kept, "size": size, "names": names,
                "root": root, "head": head}

    # the probe: a first measure of the world on this machine. A world the
    # gate refuses (its size is in the answer's over_cap line) lands the
    # next probe below the cap by the identities it sheds.
    n, pad, size = count, 0, None
    for _probe in range(8):
        out = build(n, pad)
        if out["kept"]:
            size = out["size"]
            break
        over = int(re.search(r"is (\d+) bytes; the cap",
                             next(one for one in out["result"]["failures"]
                                  if "over_cap" in one)).group(1))
        assert over > 8_000, over
        n -= -(-(over - 6_000) // _FLAKY_IDENTITY_BYTES)
        assert n > 0
    assert size is not None, out["result"]

    def run(target_now):
        """One measured world whose record without ``checks`` measures
        ``target_now`` bytes: identities shed the coarse distance, the pad
        the fine, each measure feeding the next (the pad moves the record
        byte for byte). A step over the cap answers refused, with no size."""
        nonlocal n, pad
        out = build(n, pad)
        for _try in range(6):
            if out["size"] is None:
                if target_now > 8_000:
                    break  # the step over the cap is meant to be refused
                n -= 1  # the record rides over the cap: shed an identity
                assert n > 0, (n, target_now)
                pad = 0
                out = build(n, pad)
                continue
            if out["size"] == target_now:
                break
            delta = target_now - out["size"]
            if delta < 0:
                drop = min(n - 1, -(-(-delta) // _FLAKY_IDENTITY_BYTES))
                n -= drop
                assert n > 0, (n, target_now)
                pad = 0
            else:
                pad += delta
            out = build(n, pad)
        return out

    return run, target


def _holds_the_worlds_facts(out):
    """ORCH-1730, the ruling's sentence on a test's record: a kept record
    without ``checks`` holds exactly the keys a failed record held before
    the round and, for each key the world has a value of its own for, that
    value — the gate and the story, the failed verdict, the story's head,
    the patch id the gate's own home answers for the story's diff from its
    base to that head, the patch the gate wrote beside the record, the flaky
    identities in their order — so nothing else of the record moves to make
    room for the map (break rows C17 and C18). ``schema``, ``seq`` and
    ``at``, which the store stamps, are held to their form alone: 1, an
    integer, a stamp that is not empty."""
    from vsdd.gates import gatelib

    record, result = out["record"], out["result"]
    root, head = out["root"], out["head"]
    assert set(record) - {"checks"} == _FAILED_KEYS, record
    assert record["gate"] == "green" and record["subject"] == STORY, record
    assert record["passed"] is False
    assert record["sha"] == result["sha"] == head, (record["sha"], head)
    assert record["patch_id"] == gatelib.patch_id(
        gate_project.worktree_of(root), story_base(root), head), record
    patch = Path(result["evidence"]).with_name(f"diff.{head[:12]}.patch")
    assert record["diff_patch"] == result["diff_patch"] == str(patch), record
    assert patch.is_file() and patch.stat().st_size > 0, patch
    assert record["schema"] == 1 and isinstance(record["seq"], int), record
    assert record["at"], record
    assert record["flaky"] == [f"{name}::test_f" for name in out["names"]]


def test_the_record_survives_where_the_base_kept_it(tmp_path):
    """ORCH-1730's world g13 (ruling (T1) (1), red first): a failed gate
    with 253 flaky identities and one failing stranger test, its record
    without ``checks`` eleven bytes under the cap — where the round's own
    mark answered the store's refusal, the gate answers the stranger's
    failure over a kept record whose ``flaky`` holds the 253."""
    run, _target = _flaky_world_measured(tmp_path / "g13", 8_000 - 11, 253)
    out = run(8_000 - 11)
    assert out["kept"], out["result"]
    assert out["size"] == 8_000 - 11, out["size"]
    code, result, record = out["code"], out["result"], out["record"]
    assert code == 1 and result["passed"] is False, result
    assert result["failures"] == ["failed: tests.mod::Suite::test_stranger"], \
        result["failures"]
    assert "over_cap" not in " ".join(result["failures"])
    assert Path(result["evidence"]).is_file()
    assert len(record["flaky"]) == 253, len(record["flaky"])
    assert record["flaky"] == [f"{name}::test_f" for name in out["names"]]
    _holds_the_worlds_facts(out)


def test_the_walk_of_the_band_keeps_every_record(tmp_path):
    """ORCH-1730's walk (ruling (T1) (3), red first): with the size of the
    record without ``checks`` set, by the pad, to the cap less 2,100, 1,000,
    100, 45, 10, 1 and 0 bytes, a record is kept at every step, its size is
    at most the cap, and the record without ``checks`` holds exactly the
    world's own facts; one byte over the cap the gate answers the base's
    refusal word for word. Walked in the one-row world (g13's) and in the
    two-part world (g14's)."""
    from vsdd.gates.gatelib import CHECKS_BYTES, _checks_bytes

    refusal = re.compile(
        r"^the evidence record was refused: over_cap: "
        r"green\.[0-9a-f]{12}\.json is (\d+) bytes; the cap is 8000$")
    one_row_steps = [
        (100, {"test": {"passed": False, "exit": 1}}),
        (45, {"test": {"passed": False, "exit": 1}}),
        (10, None), (1, None), (0, None), (-1, "refused"),
        (1_000, {"test": {"passed": False, "exit": 1}}),
        (2_100, {"test": {"passed": False, "exit": 1}}),
    ]
    two_part_steps = [
        (100, "bare rows"),
        (45, None), (10, None), (1, None), (0, None), (-1, "refused"),
        (1_000, "rows"), (2_100, "rows"),
    ]
    maximality_ran = []  # (label, step) where the store's cap bound the map
    for label, count, findings, two, stranger, steps in (
        ("one", 253, None, False, True, one_row_steps),
        ("two", 204, {"linty": [{"rule": f"R{i:02d}",
                                 "path": "x" * (188 - len(str(i))), "line": i}
                                for i in range(1, 31)]},
         True, False, two_part_steps),
    ):
        base = tmp_path / label
        run, _target = _flaky_world_measured(base, 8_000 - steps[0][0],
                                             count, findings=findings,
                                             two=two, stranger=stranger)
        for step, shape in steps:
            target = 8_000 - step
            out = run(target)
            if step == -1:
                assert not out["kept"], out["result"]
                (line,) = out["result"]["failures"]
                match = refusal.match(line)
                assert match, line
                assert int(match.group(1)) == 8_001, line
                continue
            assert out["kept"], out["result"]
            assert out["size"] == target, (step, out["size"])
            record = out["record"]
            assert set(record) - {"checks"} == _FAILED_KEYS, record
            assert record["passed"] is False
            assert record["flaky"] == [f"{name}::test_f"
                                       for name in out["names"]]
            assert record["diff_patch"], record
            _holds_the_worlds_facts(out)
            if shape is None:
                assert "checks" not in record, (step, record.get("checks"))
            elif shape == "rows":
                assert set(record["checks"]) == {"lint", "format_check"}, record
                assert _checks_bytes(record["checks"]) <= step, step
                for row in record["checks"].values():
                    assert "new" in row, (step, record["checks"])
                    new = row["new"]
                    assert new[-1].startswith("and ")
                    assert len(new) - 1 + int(new[-1].split()[1]) == 30
                # ORCH-1900: where the store's own cap binds — the room the
                # record leaves under the cap is smaller than the map's own
                # budget of CHECKS_BYTES would leave — the kept map holds the
                # most the cap allows: one shedding step fewer would not have
                # been kept. No guard of the kept rows' contents stands
                # beside it (a world that sheds every named entry is held
                # too): the entry that left is read from the world's own
                # findings, in their spoken form (`linty R<nn> <path>:<line>`),
                # never off the kept record alone, and the map one shedding
                # step before — that entry put back on each row that can
                # take it, its `and <n> more` line rewritten — is measured
                # whole against the room the record leaves (the walk's step
                # at 1,000 bytes).
                encoded = _checks_bytes(record["checks"])
                room = step - len(b',"checks":') - encoded
                spare = CHECKS_BYTES - encoded
                if room < spare:
                    maximality_ran.append((label, step))
                    tool = next(iter(findings))
                    spoken = [f"{tool} {one['rule']} {one['path']}:{one['line']}"
                              for one in findings[tool]]
                    for name, row in record["checks"].items():
                        held = len(row["new"]) - 1  # the count line stands last
                        assert row["new"][:-1] == spoken[:held], (step, name)
                        count = int(row["new"][-1].split()[1])
                        one_back = {one: dict(item)
                                    for one, item in record["checks"].items()}
                        one_back[name]["new"] = (
                            row["new"][:-1]
                            + [spoken[held], f"and {count - 1} more"])
                        left = step - len(b',"checks":') \
                            - _checks_bytes(one_back)
                        assert left < 0, (step, name, encoded,
                                          _checks_bytes(one_back))
            elif shape == "bare rows":
                assert set(record["checks"]) == {"lint", "format_check"}, record
                assert _checks_bytes(record["checks"]) <= step, step
                for row in record["checks"].values():
                    assert "new" not in row, row
                    assert row["passed"] is False and "exit" in row
                    # ORCH-1900: the exit is held by its value, the fake
                    # lint's own status over its findings (0) — not the
                    # key's mere presence (break row C20).
                    assert row["exit"] == 0, (step, row)
            else:
                assert record["checks"] == shape, (step, record["checks"])
        if label == "two":
            # ORCH-1900: the maximality check stood where the store's cap
            # binds — it ran at the step of 1,000 bytes, and no guard of
            # the kept rows' contents could have skipped it there.
            assert ("two", 1_000) in maximality_ran, maximality_ran


def test_a_mixed_map_sheds_whole_rows_without_a_key_error(tmp_path):
    """ORCH-1730's mixed world: a failing stranger test beside new lint
    findings, so the shed map holds a row with ``new`` (``lint``) beside a
    row without it (``test``). Walked at the cap less 100, 45, 10 and 0
    bytes, a record is kept at every step, the answer's first failure is the
    stranger's, and the record without ``checks`` holds the world's own
    facts; one byte over the cap the gate answers the base's refusal word
    for word. Break row C16 puts ``del row["new"]`` back: the shed dies of
    ``KeyError: 'new'`` where the map mixes the rows, the gate answers the
    crash in the place of the failure, and no record is kept."""
    far = [{"rule": f"R{i:02d}", "path": "x" * (188 - len(str(i))), "line": i}
           for i in range(1, 31)]
    refusal = re.compile(
        r"^the evidence record was refused: over_cap: "
        r"green\.[0-9a-f]{12}\.json is (\d+) bytes; the cap is 8000$")
    run, _target = _flaky_world_measured(tmp_path / "mixed", 8_000 - 100, 170,
                                         findings={"linty": far},
                                         stranger=True)
    for step, with_map in ((100, True), (45, False), (10, False),
                           (0, False), (-1, "refused")):
        target = 8_000 - step
        out = run(target)
        if step == -1:
            assert not out["kept"], out["result"]
            (line,) = out["result"]["failures"]
            match = refusal.match(line)
            assert match, line
            assert int(match.group(1)) == 8_001, line
            continue
        assert out["kept"], out["result"]
        assert out["size"] == target, (step, out["size"])
        code, result, record = out["code"], out["result"], out["record"]
        assert code == 1 and result["passed"] is False, result
        assert result["failures"][0] == "failed: tests.mod::Suite::test_stranger", \
            result["failures"]
        assert not any("over_cap" in one or "job crashed" in one
                       for one in result["failures"]), result["failures"]
        assert set(record) - {"checks"} == _FAILED_KEYS, record
        assert record["passed"] is False
        assert record["flaky"] == [f"{name}::test_f" for name in out["names"]]
        assert record["diff_patch"], record
        _holds_the_worlds_facts(out)
        checks = record.get("checks")
        if with_map:
            # the rows stand whoever keeps the room: each with `passed` and
            # its `exit`, and a `new` list whose count covers its entries
            assert set(checks) == {"test", "lint"}, (step, checks)
            for name, exit_code in (("test", 1), ("lint", 0)):
                row = checks[name]
                assert row["passed"] is False and row["exit"] == exit_code, \
                    (step, row)
            if "new" in checks["lint"]:
                new = checks["lint"]["new"]
                assert new[-1].startswith("and "), (step, new)
                assert len(new) - 1 + int(new[-1].split()[1]) == 30, new
        else:
            assert "checks" not in record, (step, record.get("checks"))


def test_a_row_of_twenty_or_fewer_gains_its_count_line():
    """(T2): a row of twenty or fewer findings starts with no count line —
    ``_bounded_row_items`` adds none at that size — so the branch that
    appends the first ``and 1 more`` is reached only when the map's own
    budget drops the row's first named entry. Ten spoken findings of 199
    characters on two rows, the strings the job hands the helper: entries
    leave, every row ends ``and <n> more``, the count covers every entry
    that left, and the map stays within ``CHECKS_BYTES``."""
    from vsdd.gates.gatelib import CHECKS_BYTES, _checks_bytes, _failed_check_rows

    findings = [f"linty R{index:02d} {'x' * (188 - len(str(index)))}:{index}"
                for index in range(1, 11)]
    assert all(len(one) == 199 for one in findings)
    rows = _failed_check_rows(
        ["commands.lint failed (exit 1)", "commands.format_check failed (exit 2)"],
        {"lint": 1, "format_check": 2},
        {"lint": findings, "format_check": findings})
    assert set(rows) == {"lint", "format_check"}, rows
    for name, code in (("lint", 1), ("format_check", 2)):
        row = rows[name]
        assert row["passed"] is False and row["exit"] == code, row
        new = row["new"]
        assert new[-1].startswith("and ") and new[-1].endswith(" more"), new
        assert len(new) - 1 + int(new[-1].split()[1]) == 10, new
        assert new[0] == findings[0], new
    assert _checks_bytes(rows) <= CHECKS_BYTES


def test_shed_checks_takes_one_step_on_a_mixed_map():
    """(co-final-product-314-r2-C1-3): ``_shed_checks`` takes one step of the
    ruled order at a call, on a map that mixes a row with ``new`` and a row
    without it, and answers False only when nothing is left. The row without
    ``new`` stands untouched while the lists leave, and the shed answers
    True again with the map gone."""
    from vsdd.gates.gatelib import _shed_checks

    record = {"checks": {"test": {"passed": False, "exit": 1},
                         "lint": {"passed": False, "exit": 0,
                                  "new": ["one", "two"]}}}
    assert _shed_checks(record) is True
    assert record["checks"]["lint"]["new"] == ["one", "and 1 more"]
    assert _shed_checks(record) is True
    assert record["checks"]["lint"]["new"] == ["and 2 more"]
    assert _shed_checks(record) is True
    assert record["checks"] == {"test": {"passed": False, "exit": 1},
                                "lint": {"passed": False, "exit": 0}}
    assert _shed_checks(record) is True
    assert "checks" not in record
    assert _shed_checks({"passed": False}) is False
    assert _shed_checks({"checks": {}}) is False


def test_a_refusal_other_than_over_cap_sheds_nothing(tmp_path, monkeypatch):
    """(co-final-product-314-r2-C1-3): a refusal whose code is not
    ``over_cap`` is answered at once: the shedding order never starts, so
    exactly one write is attempted and the record reaches the writer whole,
    its ``checks`` untouched."""
    from vsdd.gates import gatelib
    from vsdd.gates.jobs import JobContext
    from vsdd.state.store import StoreRefused

    d = tmp_path / "schema"
    root, run, env = _baseline_world(d)
    # the head takes the base's finding out, so the one failure is the
    # stranger the baseline does not list (the world of landed
    # ``test_failed_green_record_names_a_failing_test``)
    _commit(root, {}, PASS_BASE + [
        case("tests.mod", "Suite::test_stranger", "fail")])
    calls = []

    def refused(a_root, record, *, log, report):
        calls.append(json.loads(json.dumps(record)))
        raise StoreRefused("schema_invalid", "green.aaaabbbbcccc.json: fails")

    monkeypatch.setattr(gatelib, "evidence_write", refused)
    from vsdd.config import load

    config = load(Path(root) / ".factory" / "factory.toml")
    ctx = JobContext(Path(root), key="x",
                     args={"gate": "green", "story": STORY, "run": run,
                           "since": ""},
                     config=config,
                     log=Path(root) / ".factory" / "local" / "tmp" / "x.log",
                     deadline=time.monotonic() + 600, guard={})
    output = gatelib.work_context(ctx)
    assert len(calls) == 1, len(calls)
    assert output["passed"] is False, output
    assert output["failures"] == [
        "the evidence record was refused: schema_invalid: "
        "green.aaaabbbbcccc.json: fails"], output["failures"]
    assert calls[0]["checks"] == {"test": {"passed": False, "exit": 1}}


def test_failed_wave_record_names_its_checks(tmp_path):
    """The wave gate's half, as the base has it (built: ``_measured`` writes
    ``measured.metrics['checks']`` into the record): its failed record names
    every judged check, the failed ones with ``passed: false`` — the form
    the failed green record now holds too."""
    ns = delivered(tmp_path / "wave", failing=FAILING_TEST)
    output, _ctx = _work(ns)
    assert output["ok"] is True and output["passed"] is False, output
    record = _record_of(output)
    checks = record["checks"]
    assert checks["suite"]["passed"] is False
    assert checks["build"]["passed"] is True
    assert checks["lint"]["passed"] is True
    assert record["failed"]


def test_the_breaks_table_stands_in_its_file():
    """The table keeps itself honest: every row's ``old`` stands exactly once
    in the file it names, and every test it names is collected here."""
    from tests.tree import tree_path

    here = Path(__file__).resolve().parent
    table = json.loads((here / "co_final_product_314_breaks.json").read_text(
        encoding="utf-8"))
    assert isinstance(table, list) and table
    for entry in table:
        assert set(entry) == {"id", "file", "old", "new", "tests", "why"}, entry
        assert entry["id"] and entry["why"], entry
        assert entry["old"] != entry["new"], entry["id"]
        text = tree_path(entry["file"]).read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, (
            f"{entry['id']}: the old text stands {text.count(entry['old'])} times")
        for node in entry["tests"]:
            parts = node.split("::")
            path = tree_path("next/" + parts[0])
            assert path.is_file(), node
            assert f"def {parts[-1]}(" in path.read_text(encoding="utf-8"), node
