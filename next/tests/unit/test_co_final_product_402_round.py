"""The close-out's round co-final-product-402: the last entries the record
left in ``gates/baseline.py`` — the SARIF report reader's closed surface
(co-final-product-314-C2-3) and the baseline record's page names from page
1,000 on (ORCH-1419).

Measured on the base 468cf6f2 on 2026-12-09:

- A SARIF whose ``ruleId`` holds a lone surrogate (valid JSON, accepted by
  ``read_sarif``) returned the identity ``linty|R\\udc80|src/mod.py|`` and
  the green gate's job died later, where the identity is encoded:
  ``UnicodeEncodeError: 'utf-8' codec can't encode character '\\udc80' in
  position 7: surrogates not allowed``, through the real launcher on
  ``test_baseline_green``'s world with the head's ``findings.json`` naming
  that rule beside the base's R1 — code 1, ok false, evidence empty and no
  record kept. The cure refuses such a name at the read, with
  :class:`ReportError`, so the gate answers its ``no readable lint report
  now`` line over a kept record.

- 400,401 contract ids through the real writer (``create``) left 1,002 page
  files on disk, the last three named ``-1000``, ``-1001`` and ``-1002``
  (the writer pads to three digits, ``{number:03d}``), while the reader's
  pattern took exactly three digits: ``BL.read`` answered corrupt,
  ``the contracts count or digest does not match its pages`` (items 399,600
  of 400,401), at every read. The cure takes the writer's names — three
  ASCII digits, or four and more that do not begin with 0, matched whole —
  so the 400,401-item record reads whole (the play: 16.9 s to write, 2.9 s
  to read, well under the 4 GiB bound, on 2026-12-09).

- The round's check (co-final-product-402-C1-1) held the cure's surface
  open at the identity's third name: the location's uri, relative or
  ``file:``, with a lone surrogate or with percent escapes that are no
  UTF-8, crashed the job out of the percent-decoder (measured on the mark
  c795cb82: ``src/\\udc80.py``, ``src/%80.py``, ``file://.../src/%ff.py``,
  ``file://.../src/\\udc80.py`` — UnicodeEncodeError and UnicodeDecodeError
  at ``_percent_decode``). The boundary rule now stands in ``_uri_path``:
  a :class:`UnicodeError` there is :class:`ReportError`, ``a location's
  uri is not UTF-8``; the composed identity is asked of
  :func:`_encodable` once in ``_sarif_finding``; and the reader's
  five-digit pages are held by the page-names test (the check's
  co-final-product-402-C1-2).
"""

import json
from pathlib import Path

import pytest

from tests.unit import gate_project
from tests.unit.test_baseline_green import (
    FLAKE_CLASS,
    _head,
    case,
    green,
    make,
    name_baseline,
    red_passes,
    suite,
)

#: The world's base finding (landed ``test_baseline_green``'s), and the
#: story's passing cases: the head keeps the base's R1 and adds a rule whose
#: name holds a lone surrogate — the finding's own measure.
CLEAN_BASE = {"linty": [{"rule": "R1", "path": "src/mod.py", "line": 1}]}
PASS_CASES = [case(FLAKE_CLASS, "test_mean_single_value"),
              case("tests.mod", "Suite::test_story_own")]

#: ``R`` followed by a lone surrogate — ``R\udc80`` — as JSON escapes it.
SURROGATE_RULE = "R\udc80"


def _sarif(results, driver="linty"):
    return {"runs": [{"tool": {"driver": {"name": driver}},
                      "results": results}]}


def _result(rule, uri="src/mod.py"):
    return {"ruleId": rule, "locations": [{"physicalLocation": {
        "artifactLocation": {"uri": uri},
        "region": {"startLine": 1}}}]}


def _baseline_world(d):
    """The world of landed ``test_baseline_green``: the sample product, its
    red passed with the finding R1 kept, a baseline named and taken at the
    story's base — so the take's lint part holds R1 and the head's new rule
    is the surrogate's identity alone."""
    root, run, env = make(d, lint={})
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")),
        findings=CLEAN_BASE)
    name_baseline(root, head=_head(root))
    return root, run, env


def test_sarif_refuses_a_rule_id_with_a_lone_surrogate(tmp_path):
    """A report whose ``ruleId`` cannot be encoded as UTF-8 is refused with
    a :class:`ReportError` — never read, so the identity's own digest
    cannot crash later (co-final-product-314-C2-3); the same report whose
    every byte encodes reads as before."""
    from vsdd.gates import baseline as BL

    report = tmp_path / "lint.sarif"
    report.write_text(json.dumps(_sarif([
        _result(SURROGATE_RULE), _result("R1")])), encoding="utf-8")
    try:
        BL.read_sarif(report, tmp_path)
    except BL.ReportError as exc:
        assert "a result's ruleId is not UTF-8" in str(exc), exc
    else:
        raise AssertionError("read_sarif read a surrogate ruleId")
    report.write_text(json.dumps(_sarif([_result("R1")])), encoding="utf-8")
    assert [one.rule for one in BL.read_sarif(report, tmp_path)] == ["R1"]


def test_sarif_refuses_a_driver_name_with_a_lone_surrogate(tmp_path):
    """The same refusal for a run's driver name (co-final-product-314-C2-3,
    both halves of the finding)."""
    from vsdd.gates import baseline as BL

    report = tmp_path / "lint.sarif"
    report.write_text(json.dumps(
        _sarif([_result("R1")], driver="lint\udc80y")), encoding="utf-8")
    try:
        BL.read_sarif(report, tmp_path)
    except BL.ReportError as exc:
        assert "a run's driver name is not UTF-8" in str(exc), exc
    else:
        raise AssertionError("read_sarif read a surrogate driver name")


#: The differential's cells: one per string field of the grammar, each
#: shaped to hold text the reader cannot decode as UTF-8 — a lone surrogate
#: or a percent escape that is no UTF-8 — with the sentence that must
#: answer (the check's measure, co-final-product-402-C1-1). The cells take
#: the tree's own path for the ``file:`` spellings.
DIFFERENTIAL = (
    ("driver", "a run's driver name is not UTF-8",
     lambda stem: _sarif([_result("R1")], driver="lint\udc80y")),
    ("rule", "a result's ruleId is not UTF-8",
     lambda stem: _sarif([_result("R\udc80")])),
    ("relative-uri-surrogate", "a location's uri is not UTF-8",
     lambda stem: _sarif([_result("R1", uri="src/\udc80.py")])),
    ("relative-uri-percent", "a location's uri is not UTF-8",
     lambda stem: _sarif([_result("R1", uri="src/%80.py")])),
    ("file-uri-percent", "a location's uri is not UTF-8",
     lambda stem: _sarif([_result(
         "R1", uri="file://" + stem + "/src/%ff.py")])),
    ("file-uri-surrogate", "a location's uri is not UTF-8",
     lambda stem: _sarif([_result(
         "R1", uri="file://" + stem + "/src/\udc80.py")])),
)


@pytest.mark.parametrize("kind,sentence,shape", DIFFERENTIAL)
def test_every_string_field_that_decodes_as_no_utf8_answers_report_error(
        tmp_path, kind, sentence, shape):
    """The check's differential (co-final-product-402-C1-1): every string
    field of the grammar — the driver name, the ``ruleId``, and the
    location's uri in its relative and its ``file:`` spellings, with a lone
    surrogate or with percent escapes that are no UTF-8 — answers
    :class:`ReportError` from the reader's boundary, and the sane report
    still reads as today."""
    from vsdd.gates import baseline as BL

    stem = str((tmp_path / "src").resolve())
    report = tmp_path / "lint.sarif"
    report.write_text(json.dumps(shape(stem)), encoding="utf-8")
    try:
        BL.read_sarif(report, tmp_path)
    except BL.ReportError as exc:
        assert sentence in str(exc), exc
    else:
        raise AssertionError(f"read_sarif read the {kind} field")
    report.write_text(json.dumps(_sarif([_result("R1")])), encoding="utf-8")
    assert [one.rule for one in BL.read_sarif(report, tmp_path)] == ["R1"]


def test_the_green_gate_answers_the_unreadable_report_and_keeps_its_record(
        tmp_path):
    """Through the real launcher, the finding's own measure: the head's
    ``findings.json`` names the surrogate rule beside the base's R1, and the
    green gate answers ok true with passed false — the ``no readable lint
    report`` line, no ``job crashed`` line, and a kept record (on the base:
    ok false with the crash, evidence empty)."""
    d = tmp_path / "gate"
    root, run, env = _baseline_world(d)
    files = {
        "tally/blade.py": gate_project.BLADE_FIXED,
        "findings.json": json.dumps(
            {"linty": [{"rule": "R1", "path": "src/mod.py", "line": 1},
                       {"rule": SURROGATE_RULE, "path": "src/mod.py",
                        "line": 2}]}),
        "suite.json": json.dumps(suite(*PASS_CASES)),
    }
    gate_project.commit_story(root, files, "the surrogate rule at the head")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["ok"] is True, result
    assert result["passed"] is False, result
    assert not any("job crashed" in one for one in result["failures"]), \
        result["failures"]
    assert any("no readable lint report" in one
               for one in result["failures"]), result["failures"]
    record = json.loads(Path(result["evidence"]).read_text(encoding="utf-8"))
    assert record["checks"]["lint"]["passed"] is False, record["checks"]


def test_the_green_gate_answers_an_undecodable_uri_report(
        tmp_path):
    """The check's launcher play (co-final-product-402-C1-1): the head's
    ``findings.json`` names R2 at ``src/%80.py``, a uri whose percent
    escapes decode to no UTF-8; the green gate answers code 1, ok true,
    passed false — the ``no readable lint report at build/lint.sarif`` line,
    no ``job crashed`` line, and a kept record (the uri's catch out: the
    UnicodeDecodeError crosses the reader and the job dies with evidence
    empty)."""
    d = tmp_path / "gate"
    root, run, env = _baseline_world(d)
    files = {
        "tally/blade.py": gate_project.BLADE_FIXED,
        "findings.json": json.dumps(
            {"linty": [{"rule": "R1", "path": "src/mod.py", "line": 1},
                       {"rule": "R2", "path": "src/%80.py", "line": 2}]}),
        "suite.json": json.dumps(suite(*PASS_CASES)),
    }
    gate_project.commit_story(root, files, "the percent uri at the head")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["ok"] is True, result
    assert result["passed"] is False, result
    assert not any("job crashed" in one for one in result["failures"]), \
        result["failures"]
    assert any("no readable lint report at build/lint.sarif" in one
               for one in result["failures"]), result["failures"]
    record = json.loads(Path(result["evidence"]).read_text(encoding="utf-8"))
    assert record["checks"]["lint"]["passed"] is False, record["checks"]


def test_a_part_of_a_thousand_and_one_pages_reads_whole(tmp_path):
    """ORCH-1419, the rider's red-first play at full size: a part of 400,401
    identities is 1,002 pages through the real writer, the last three named
    ``-1000``, ``-1001`` and ``-1002``, and the real reader reads the part
    whole (on the base the pages from 1,000 on were no pages of the record
    and every read answered corrupt)."""
    from vsdd.gates import baseline as BL

    root = tmp_path / "project"
    units = root / ".factory" / "cycles" / "_standing" / "units"
    (root / ".factory").mkdir(parents=True)
    ids = [f"BC-9.{1 + n // 30:02d}.{1 + n % 30:03d}" for n in range(400401)]
    BL.create(root, "release", head="a" * 40, contracts=ids)
    assert BL._paged_count(len(ids)) == 1002
    for number in (1000, 1001, 1002):
        assert (units / f"baseline-page.release-contracts-{number}.json"
                ).is_file(), number
    assert len(BL.read(root, "release").contracts) == 400401


def test_the_reader_takes_the_writers_page_names_alone(tmp_path):
    """The cure's own cells on hand-made pages (the rider's bounded play),
    the record's own envelope byte for byte: pages 1 to 10,001 of the
    writer's names — page 999 three digits, pages 1,000 to 9,999 four, and
    pages 10,000 and 10,001 five digits — are pages of the record. The
    five-digit cell is the round check's (co-final-product-402-C1-2): a
    pattern capped at four digits would lose every page from 10,000 on and
    leave the two tests at 1,001 pages green. A four-digit name with a
    leading zero, a name in another script's digits and an editor's backup
    are still no page, and the match is whole."""
    from vsdd.gates import baseline as BL

    root = tmp_path / "project"
    units = root / ".factory" / "cycles" / "_standing" / "units"
    units.mkdir(parents=True)
    for number in range(1, 10002):
        subject = f"ingest-contracts-{number:03d}"
        record = {"schema": 1, "workflow": "baseline-page", "subject": subject,
                  "cycle": "_standing", "state": "baseline-page",
                  "stages": {},
                  "baseline": {"kind": "page", "v": 1, "part": "contracts",
                               "page": number,
                               "items": [f"BC-1.01.{number:03d}"]}}
        (units / f"baseline-page.{subject}.json").write_text(
            json.dumps(record), encoding="utf-8")
    pages = BL._pages_of(root, "ingest", "contracts")
    assert [one["page"] for one in pages] == list(range(1, 10002))

    # no page: every other spelling of a page's number (written raw, as a
    # stray file a person or an editor left beside the record)
    strays = ["0001", "0010",  # leading zeros: the writer writes 010, not 0010
              chr(0x660) + chr(0x660) + chr(0x662),  # Arabic-Indic 002
              chr(0xFF10) + chr(0xFF10) + chr(0xFF12)]  # fullwidth 002
    for digits in strays:
        (units / f"baseline-page.ingest-contracts-{digits}.json").write_text(
            "{ not json", encoding="utf-8")
    (units / "baseline-page.ingest-contracts-001.json~").write_text(
        "{ not json", encoding="utf-8")
    assert len(BL._pages_of(root, "ingest", "contracts")) == 10001
