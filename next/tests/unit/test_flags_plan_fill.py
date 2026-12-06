"""F-FILL (plan widen/widen/flags-plan 7, f1 to f7 -> tests
test_f1_fill_table, test_f2_enabled_decisions, test_f3_destructive_proof,
test_f4_inherited_records, test_f5_refused_and_kill_points,
test_f7_memory): the table of 3.2, the proof of 5.3, the inherited records
and the memory."""

from __future__ import annotations

from pathlib import Path

import tomllib

from tests.unit import flags_plan_project as fp
from vsdd.flags import fill as FL


def test_f1_table_and_second_run(tmp_path):
    """3.2's table, 1.4 row 5: the table equal to the proposal; the second
    run writes nothing (scanned false, state current)."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    first = FL.fill(root)
    assert first["state"] == "filled" and first["approved"], first
    second = FL.fill(root)
    assert second["state"] == "current" and second["scanned"] is False
    assert second["approved"] == [] and second["recorded"] == []


def test_f1_no_approval_writes_nothing(tmp_path):
    """3.2's first row: no approved spec, the answer is none and no file
    changes (finding WR-flags-plan-6); the eight keys stand on the none
    path too, ``skipped`` empty among them (finding WR-flags-plan-13, the
    break that drops skipped on none)."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    before = (root / ".factory" / "factory.toml").read_bytes()
    out = FL.fill(root)
    assert out["state"] == "none" and out["approved"] == [], out
    assert out["skipped"] == [], out
    assert (root / ".factory" / "factory.toml").read_bytes() == before


def test_f2_enabled_decisions(tmp_path):
    """D11 by hand: the proposal's false stands; the last settling decision
    decides; ``decline`` makes it false; with no deciding decision the key
    is left out and a person's ``enabled`` turns the flags on."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    # no decision carries flags: [flags.approved] gets no enabled
    FL.fill(root)
    table = fp.factory_table(root).get("approved", {})
    assert "enabled" not in table
    # the person's enabled = true turns the flags on (1.3's f2, l1): the
    # loader's state, not the approved table's key
    from tests.unit._repo import set_keys

    set_keys(root, "flags", enabled=True)
    FL.fill(root)
    from vsdd.config import load

    loaded = load(root / ".factory" / "factory.toml")
    assert loaded.data["flags"]["values"]["enabled"] is True
    # the decline decides: the proposal's true stands undone by the
    # decline typed on the existing source with its words (D11's first
    # sentence), and a proposal that says false needs no confirmation —
    # its false stands
    root2 = fp.project(tmp_path / "two")
    fp.proposal(root2, declined="no flags here", source="existing")
    fp.approve(root2, flags="decline")
    FL.fill(root2)
    table = fp.factory_table(root2).get("approved", {})
    assert table.get("enabled") is False
    fp.proposal(root2, enabled=False, declined="no flags here",
                source="existing")
    fp.approve(root2)
    FL.fill(root2)
    table = fp.factory_table(root2).get("approved", {})
    assert table.get("enabled") is False, table
    # the last settling decision decides (finding WR-flags-plan-13, the
    # break that takes the first): decline, then named — the named
    # approval names a revised proposal's own decision record, the one
    # confirmation the row honours a second value for
    root3 = fp.project(tmp_path / "three")
    fp.proposal(root3, source="existing")
    fp.decision_record(root3)
    fp.approve(root3, flags="decline")
    FL.fill(root3)
    table = fp.factory_table(root3).get("approved", {})
    assert table.get("enabled") is False, table
    fp.proposal(root3, decision="ADR-011")
    fp.approve(root3, flags="named", decision="ADR-011")
    FL.fill(root3)
    table = fp.factory_table(root3).get("approved", {})
    assert table.get("enabled") is True, table
    # and the reverse order: named, then decline
    root4 = fp.project(tmp_path / "four")
    fp.proposal(root4)
    fp.decision_record(root4)
    fp.approve(root4, flags="named")
    FL.fill(root4)
    fp.proposal(root4, source="existing", decision="ADR-011")
    fp.approve(root4, flags="decline", decision="ADR-011")
    FL.fill(root4)
    table = fp.factory_table(root4).get("approved", {})
    assert table.get("enabled") is False, table


def test_f2_state_follows_the_loader(tmp_path):
    """The fill's on state is the loader's ``ST.state``, never the approved
    table's key (finding WR-flags-plan-4): a person's ``enabled = true``
    has the fill scan and record; a person's ``enabled = false`` has it
    stand down."""
    root = fp.project(tmp_path / "three", product_files=True)
    fp.proposal(root)
    fp.decision_record(root)
    # the approval with no deciding value through the door: its accepted
    # list names a record that is not the proposal's decision, so nothing
    # is confirmed and the plain approval settles — the loader's key
    # governs the state
    fp.approve(root, flags="", decision="ADR-099")
    from tests.unit._repo import set_keys

    # a person's enabled = true turns the flags on: the fill scans
    set_keys(root, "flags", enabled=True)
    out = FL.fill(root)
    # the arrangement, pinned: the approved table holds no enabled key
    assert "enabled" not in fp.factory_table(root).get("approved", {})
    assert out["scanned"] is True and out["state"] == "filled", out
    assert out["recorded"], out
    # a person's enabled = false stands down: no scan, no record
    set_keys(root, "flags", enabled=False)
    out = FL.fill(root)
    assert out["scanned"] is False, out


def test_f2_last_settling_decision_decides(tmp_path, monkeypatch):
    """D11: among two deciding decisions the one settled LAST decides
    (finding WR-flags-plan-13, the break that takes the first)."""
    from vsdd.state import decisions as decisions_mod

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")  # the store gate: an approved spec set
    # the real stored decision, read whole, twice: an earlier settling that
    # declines and a later one that names, in the list's order
    real = decisions_mod.decisions_list(root, kind="spec")
    earlier, later = [], []
    for qualified, record in real:
        earlier.append((qualified, dict(record, settled="2026-12-01T00:00:00Z",
                                        values={"flags": "decline"})))
        # a shared newest place is D4's order problem, a state the product
        # never writes since team-records: the later copy takes the next place
        later.append((qualified, dict(record, settled="2026-12-02T00:00:00Z",
                                      follows=int(record["follows"]) + 1,
                                      values={"flags": "named"})))
    monkeypatch.setattr(decisions_mod, "decisions_list",
                        lambda *a, **k: earlier + later)
    FL.fill(root)
    table = fp.factory_table(root).get("approved", {})
    assert table.get("enabled") is True, table


def test_f3_destructive_proof(tmp_path):
    """5.3, 5.4.4: the rewrite leaves every old line outside the region; a
    failing proof leaves ``factory.toml`` byte for byte the same. (The
    proposal pattern with U+007F has its own test:
    ``test_f3_u007f_pattern_refused``.)"""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    before = (root / ".factory" / "factory.toml").read_bytes()
    # an approved table that is not a table of its own: the parse of the
    # old file with [flags.approved] nested under another table is the
    # proof's refusal, M5
    bad = FL._edited_text(
        "[flags]\napproved = 'not a table'\n", {"enabled": True})
    # the inline approved line is replaced by the block (an assertion that
    # can fail: finding WR-flags-plan-13)
    assert bad is not None and "not a table" not in bad \
        and "[flags.approved]" in bad, bad
    proof = FL._proof("[flags]\nother = 1\n", "[flags]\nother = 2\n")
    assert proof is not None and "more than" in proof
    FL.fill(root)
    after = (root / ".factory" / "factory.toml").read_bytes()
    assert before != after  # the fill wrote
    data = tomllib.loads(after.decode("utf-8"))
    assert "schema" in data and data["schema"] == 1


def test_f3_byte_identical_after_a_failed_proof(tmp_path, monkeypatch):
    """5.3: an edit that fails the proof writes nothing: ``factory.toml``
    is byte for byte the same (finding WR-flags-plan-15). The proof is
    refused in the middle of the real write path; a ``[flags.approved_extra]``
    table beside it is refused outright by the loader, nothing written."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    ft = root / ".factory" / "factory.toml"
    clean = ft.read_bytes()
    # the loader refuses the region eater outright: refused, no write
    ft.write_text(clean.decode("utf-8")
                  + "\n[flags.approved_extra]\nnote = 'keep me'\n",
                  encoding="utf-8")
    out = FL.fill(root)
    assert out["state"] == "refused" and "approved_extra" in out["error"], out
    assert ft.read_bytes() != clean  # the eater file stands as written
    # the proof's own refusal, on the write path: nothing is written
    ft.write_bytes(clean)
    monkeypatch.setattr(FL, "_proof", lambda *a, **k: "the edit lost a line")
    out = FL.fill(root)
    assert out["state"] == "refused" and "lost" in out["error"], out
    assert ft.read_bytes() == clean


def test_f3_generated_differential(tmp_path):
    """5.4.4: the edit holds over generated files — comments, the region
    first, last and twice — and the proof's target equals the parse."""
    import random

    rng = random.Random(20261202)
    target = {"enabled": True, "decision": "ADR-010",
              "contracts": {"fallback": "BC-1.01.001"}}
    for case in range(40):
        lines = []
        if rng.random() < 0.5:
            lines.append("# a comment the edit must keep\n")
        where = rng.choice(["first", "last", "twice"])
        region = '[flags.approved]\nold = "stale"\n'
        # a second region is a sub-table of the approved block — a second
        # bare [flags.approved] header would be no TOML at all
        second = '[flags.approved.stale]\nleft = "keep me"\n'

        if where in ("first", "twice"):
            lines.append(region)
        lines.append("[flags]\nenabled = true\n")
        lines.append("# middle comment\n")
        if where in ("last", "twice"):
            lines.append(second if where == "twice" else region)
        old = "".join(lines)
        new = FL._edited_text(old, target)
        assert new is not None
        assert FL._proof(old, new, target) is None, (case, old, new)


def test_f4_inherited_records(tmp_path):
    """D15: a key with a newline or over the name limit is ``skipped``; a
    found key with agreeing fallbacks is recorded, its default the
    captured text as one quoted string (finding WR-flags-plan-5)."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    out = FL.fill(root)
    # the proposal's patterns find wizard with the fallback False
    assert out["state"] == "filled"
    assert "wizard" in out["recorded"], out
    from vsdd.state.catalogue import entries

    entry = next(one for one in entries(root, "flag")
                 if str(one.frontmatter.get("id", "")) == "wizard")
    assert entry.frontmatter.get("default") == "False", entry.frontmatter
    # disagreeing fallbacks put the key in disagree, no default written
    fp.product(root, {"src/flags/dup.py": 'x = flag("wizard", True)\n'})
    out2 = FL.fill(root)
    assert out2["disagree"] == ["wizard"], out2
    # a key with no captured fallback is recorded without a default
    fp.product(root, {"src/flags/bare.py": 'y = flag("bare")\n'})
    out3 = FL.fill(root)
    assert "bare" in out3["recorded"], out3
    entry3 = next(one for one in entries(root, "flag")
                  if str(one.frontmatter.get("id", "")) == "bare")
    assert "default" not in entry3.frontmatter
    # a numeric fallback reads back as the captured text: the round trip
    # quotes what the reader would take as a number (finding WR-flags-plan-5)
    fp.product(root, {"src/flags/num.py": 'n = flag("num7", 7)\n'})
    out_num = FL.fill(root)
    assert "num7" in out_num["recorded"], out_num
    entry_num = next(one for one in entries(root, "flag")
                     if str(one.frontmatter.get("id", "")) == "num7")
    assert entry_num.frontmatter.get("default") == "7", entry_num.frontmatter
    # a second fill records nothing new
    out4 = FL.fill(root)
    assert out4["recorded"] == []


def _rebind_spec_digest(root):
    """The cycle's ``spec`` decision carries the spec set's digest as it
    now stands, through the store's own writer."""
    from vsdd.state import digests
    from vsdd.state.cycles import cycle_dir
    from vsdd.state.store import read_record, write_record

    path = cycle_dir(root, "c-1") / "decisions" / "spec.json"
    record = read_record(path, "decision-record")
    digest, files = digests.spec_digest(root)
    record["digest"] = digest
    record["files"] = list(files)
    write_record(path, record, cap=None, schema="decision-record")


def test_f5_refused_memory_announces(tmp_path):
    """5.1's fill row and the memory: an unreadable proposal is refused with
    its error; the memory carries ``refused`` and the next successful fill
    clears it (RESOLUTIONS-state P12). The proposal is approved as it stands
    (the approval's digest), so the refusal the fill answers is the
    proposal's own invalidity, not a digest missed."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    # require is a person's key written after the approval: no fill. The
    # deciding decision stands current over the invalid table, its digest
    # re-bound through the store's own writer, as the landed cross test
    # binds a rewritten proposal
    fp.proposal(root, require="all")
    _rebind_spec_digest(root)
    out = FL.fill(root)
    assert out["state"] == "refused" and "not valid" in out["error"]
    mem = FL.memory(root)
    assert mem["refused"]["error"]
    fp.proposal(root)
    _rebind_spec_digest(root)
    ok = FL.fill(root)
    assert ok["state"] == "filled"
    assert FL.memory(root)["refused"] is None


def test_f7_memory_skips_the_scan(tmp_path):
    """D14: the same head and patterns skip the scan; a new commit or a new
    pattern scans."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    first = FL.fill(root)
    assert first["scanned"] is True
    second = FL.fill(root)
    assert second["scanned"] is False and second["state"] == "current"
    fp.product(root, {"src/flags/extra.py": 'x = flag("second", 1)\n'})
    third = FL.fill(root)
    assert third["scanned"] is True
    keys = third["recorded"] + [one["key"] for one in third["skipped"]]
    assert "second" in keys, third
    # a new pattern at the same head scans too (D14: the patterns, not the
    # head alone, key the memory): the memory's digest is made stale while
    # the head and the approved table stand, and the scan runs
    import json

    mem_path = root / ".factory" / "local" / "flags.json"
    stored = json.loads(mem_path.read_text(encoding="utf-8"))
    assert stored.get("head") == third["head"]
    stored["patterns"] = "0" * 16
    mem_path.write_text(json.dumps(stored), encoding="utf-8")
    fourth = FL.fill(root)
    assert fourth["scanned"] is True and fourth["state"] == "filled", fourth


def test_f6_two_processes_leave_one_valid_table(tmp_path):
    """5.2: two fills at once leave one valid table (finding
    WR-flags-plan-15) and the comparison and the write share the lock."""
    import subprocess
    import sys

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    plugin_py = Path(__file__).resolve().parents[2] / "plugins/vsdd-factory/py"
    code = ("import sys; sys.path.insert(0, %r); "
            "from vsdd.flags.fill import fill; "
            "print(fill(%r)['state'])" % (str(plugin_py), str(root)))
    procs = [
        subprocess.Popen([sys.executable, "-B", "-c", code],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, env={"HOME": str(tmp_path),
                                         "PATH": "/usr/bin:/bin"})
        for _ in range(2)
    ]
    answers = []
    for proc in procs:
        out, err = proc.communicate(timeout=120)
        assert proc.returncode == 0, (out, err)
        answers.append(out.strip())
    # both answers are fill states and the file parses to one table
    assert all(one in ("filled", "current") for one in answers), answers
    table = fp.factory_table(root)
    approved = table.get("approved", {})
    assert approved.get("decision") == "ADR-010"
    assert approved.get("enabled") is True


def test_f3_lost_line_refused_on_the_real_write_path(tmp_path):
    """5.3 on the real write path, no monkeypatch (finding WR-flags-plan-15):
    a ``factory.toml`` whose approved region holds a multi-line value with a
    header-looking line makes the edit cut the region there, the proof
    refuses, and ``factory.toml`` is byte for byte the same."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    assert FL.fill(root)["state"] == "filled"
    ft = root / ".factory" / "factory.toml"
    import re as _re

    newline = 'definitions_check = """\n[External]\nlost = 1\n"""\n'
    text = ft.read_text(encoding="utf-8")
    tricky, count = _re.subn(r"(?m)^definitions_check = .*\n", newline, text,
                             count=1)
    assert count == 1
    ft.write_text(tricky, encoding="utf-8")
    import tomllib as _tomllib

    _tomllib.loads(tricky)  # the old file itself is valid TOML
    before = ft.read_bytes()
    out = FL.fill(root)
    assert out["state"] == "refused", out
    assert "does not parse" in out["error"] or "lost" in out["error"], out
    assert ft.read_bytes() == before


def test_f3_target_mismatch_refused(tmp_path):
    """5.3: a proof whose new approved table is not the target is refused
    (finding WR-flags-plan-15, the break that skips the target test)."""
    old = '[flags]\nenabled = true\n[flags.approved]\ndecision = "other"\n'
    new = '[flags]\nenabled = true\n[flags.approved]\ndecision = "ADR-010"\n'
    proof = FL._proof(old, new, {"decision": "ADR-010", "enabled": True})
    assert proof is not None and "not the approved proposal" in proof
    assert FL._proof(old, new, {"decision": "ADR-010"}) is None
    # a lost line outside the region is the proof's refusal, too: the
    # reordering parses the same, so only the line test can refuse it
    lost_old = 'top = 1\nmid = 2\n[flags.approved]\ndecision = "other"\n'
    lost_new = 'mid = 2\ntop = 1\n[flags.approved]\ndecision = "ADR-010"\n'
    proof = FL._proof(lost_old, lost_new, {"decision": "ADR-010"})
    assert proof is not None and "lost a line" in proof, proof


def test_f3_repo_member_written_under_the_repo_header(tmp_path):
    """A proposal with a repo member writes it under
    ``[flags.approved.repo.<name>]``, and the second fill answers current
    (finding WR-flags-plan-15, the break that drops the repo header)."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    tc = root / ".factory/specs/architecture/toolchain.toml"
    tc.write_text(tc.read_text(encoding="utf-8")
                  + '\n[flags.repo."my repo"]\nrunbook = "docs/runbook.md"\n',
                  encoding="utf-8")
    # the member repository is declared in the project's factory.toml,
    # which must be a hub for a [[repo]] entry to stand
    from tests.unit._repo import set_keys

    set_keys(root, "project", layout="hub")
    ft = root / ".factory" / "factory.toml"
    ft.write_text(ft.read_text(encoding="utf-8")
                  + '\n[[repo]]\nname = "my repo"\npath = "repo-dir"\n'
                    'url = "u"\n',
                  encoding="utf-8")
    fp.approve(root, flags="named")
    out = FL.fill(root)
    assert out["state"] == "filled", out
    ft = root / ".factory" / "factory.toml"
    assert '[flags.approved.repo."my repo"]' in ft.read_text(encoding="utf-8")
    second = FL.fill(root)
    assert second["state"] == "current" and second["scanned"] is False, second


def test_f3_control_character_in_the_old_text_is_refused(tmp_path):
    """A raw U+007F in the old text: the proof refuses the file it cannot
    parse (5.3; the plan's fact 4), nothing is written."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    assert FL.fill(root)["state"] == "filled"
    ft = root / ".factory" / "factory.toml"
    text = ft.read_text(encoding="utf-8")
    marker = "[flags.approved]\n"
    assert marker in text
    ft.write_text(text.replace(marker,
                               marker + 'note = "a\x7fb"\n', 1),
                  encoding="utf-8")
    before = ft.read_bytes()
    out = FL.fill(root)
    assert out["state"] == "refused", out
    assert ft.read_bytes() == before


def test_f3_differential_expected_parse(tmp_path):
    """5.4.4's differential, the expected parse built from the old parse and
    the target (finding WR-flags-plan-15): the edit proves over CRLF, a
    quoted repository name, a dotted approved line, an inline approved
    table, the region first, last and twice — and refuses a raw U+007F."""
    import copy

    import tomllib as _tomllib

    target = {"enabled": True, "decision": "ADR-010",
              "contracts": {"fallback": "BC-1.01.001", "kill_switch": "BC-k"},
              "repo": {"my repo": {"runbook": "docs/r.md"}}}

    def expected_parse(old: str, target: dict) -> dict:
        # the proof's own promise: the new parse is the old one but for
        # flags.approved, which is the target
        expected = copy.deepcopy(_tomllib.loads(old))
        expected.setdefault("flags", {})["approved"] = target
        return expected

    cases = [
        # CRLF everywhere, the region last
        "[flags]\r\nenabled = true\r\n[flags.approved]\r\nold = \"stale\"\r\n",
        # a quoted repository name beside the region, dotted approved keys
        '[flags.approved.repo."acme corp"]\nrunbook = "r.md"\n[flags]\n'
        "approved.enabled = true\nother = 1\n",
        # an inline approved table inside [flags]
        "[flags]\napproved = { enabled = true, decision = \"stale\" }\n",
        # the region first and a second one later
        '[flags.approved]\na = 1\n[flags.approved.stale]\nb = 2\n[flags]\n'
        'enabled = true\n',
        # a quoted repository name with a dot in it
        '[flags.approved.repo."my.repo"]\nrunbook = "r.md"\n[flags]\n'
        'enabled = true\n',
    ]
    for case, old in enumerate(cases):
        new = FL._edited_text(old, target)
        assert new is not None, (case, old)
        parsed = _tomllib.loads(new)
        expected = expected_parse(old, target)
        assert parsed == expected, (case, old, new)
        assert FL._proof(old, new, target) is None, (case, old, new)
    # and the differential refuses what it must
    assert FL._proof("[flags]\nother = 1\n[flags.approved]\ndecision = \"x\"\n",
                     "[flags.approved]\ndecision = \"ADR-010\"\n",
                     {"decision": "ADR-010"}) is not None
    assert FL._proof("[flags.approved]\nnote = \"a\x7fb\"\n",
                     "[flags.approved]\nnote = \"ok\"\n",
                     {"note": "ok"}) is not None


def test_f5_busy_lock_refuses_and_remembers_nothing(tmp_path):
    """A second process holding ``flush.lock``: the fill answers refused and
    the memory's ``refused`` stays unwritten (finding WR-flags-plan-22)."""
    import subprocess
    import sys
    import time

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    plugin_py = Path(__file__).resolve().parents[2] / "plugins/vsdd-factory/py"
    marker = Path(tmp_path) / "holder.ready"
    code = ("import sys, time\n"
            "sys.path.insert(0, %r)\n"
            "from pathlib import Path\n"
            "from vsdd.state.store import locked\n"
            "with locked(Path(%r), 'flush.lock', wait=10):\n"
            "    marker = Path(%r)\n"
            "    marker.write_text('held')\n"
            "    time.sleep(8)\n"
            % (str(plugin_py), str(root), str(marker)))
    holder = subprocess.Popen([sys.executable, "-B", "-c", code],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, env={"HOME": str(tmp_path),
                                              "PATH": "/usr/bin:/bin"})
    try:
        waited = 0.0
        while not marker.exists() and waited < 10.0:
            time.sleep(0.2)
            waited += 0.2
        assert marker.exists(), "the holder never took the lock"
        out = FL.fill(root)
        assert out["state"] == "refused", out
        assert "busy" in out["error"], out
        assert FL.memory(root).get("refused") is None
    finally:
        holder.terminate()
        holder.wait(timeout=20)
        _out, err = holder.communicate(timeout=5)
        assert "Traceback" not in err, err
def test_f5_injected_busy_lock_never_remembers(tmp_path, monkeypatch):
    """A busy lock is a refusal to remember (finding WR-flags-plan-22): with
    the factory's lock taken, the memory write that follows still works, so
    a fill that remembers its refusal is caught."""
    import vsdd.state.store as store_mod

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    real_locked = store_mod.locked
    calls = {"n": 0}

    def flaky(project, name="flush.lock", wait=3.0):
        calls["n"] += 1
        if calls["n"] == 1:
            raise store_mod.StoreBusy("the store is busy")
        return real_locked(project, name, wait=wait)

    monkeypatch.setattr(store_mod, "locked", flaky)
    out = FL.fill(root)
    assert out["state"] == "refused" and "busy" in out["error"], out
    assert FL.memory(root).get("refused") is None


def test_f5_row_notes_a_store_fault_reading_the_locks(tmp_path, monkeypatch):
    """A store fault reading the lock holders is a note in ``ctx.errors``,
    and the row raises nothing (finding WR-flags-plan-22)."""
    from types import SimpleNamespace

    from vsdd.state import locks
    from vsdd.state.store import StoreError

    import vsdd.state.surveys.row_flags_fill as row_module

    ctx = SimpleNamespace(root=tmp_path, run_id="r-1", errors=[])

    def boom(root):
        raise StoreError("the locks are gone")

    monkeypatch.setattr(locks, "lock_entries", boom)
    row_module.step(ctx)  # raises nothing
    assert ctx.errors and "the flags could not be filled" in ctx.errors[0]


def test_f5_row_fills_only_when_the_run_holds_the_lock(tmp_path, monkeypatch):
    """The row fills only in a run that holds the lock (finding
    WR-flags-plan-13, the break that fills in ``discover``): another run's
    id draws no fill call."""
    from types import SimpleNamespace

    import vsdd.state.locks as locks_mod
    import vsdd.state.surveys.row_flags_fill as row_module
    from vsdd.flags import fill as fill_module

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    called = {"fill": 0}
    real_fill = fill_module.fill

    def recording_fill(a_root, **kw):
        called["fill"] += 1
        return real_fill(a_root, **kw)

    monkeypatch.setattr(locks_mod, "lock_entries",
                        lambda a_root: [{"run": "r-other"}])
    monkeypatch.setattr(fill_module, "fill", recording_fill)
    ctx = SimpleNamespace(root=root, run_id="r-discover", errors=[])
    row_module.step(ctx)
    assert called["fill"] == 0, called
    assert ctx.errors == [], ctx.errors


def test_f5_head_git_fault_refuses_the_fill(tmp_path):
    """A git fault at the head is a refused fill, not an empty head
    (finding WR-flags-plan-19, the break that swallows the GitError in
    ``_head``); the refusal is remembered (finding WR-flags-plan-C2-1), so
    the memory's ``refused`` holds the error and the status's problems name
    ``flags_fill_refused``."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    assert FL.fill(root)["state"] == "filled"
    from vsdd.flags import plan_checks as PC

    (root / ".git" / "HEAD").write_text("garbage\n", encoding="utf-8")
    config = PC.load_config(root)
    from vsdd.state.gitrun import GitError

    try:
        PC.integration_head(root, config)
        raised = False
    except GitError:
        raised = True
    assert raised
    out = FL.fill(root)
    assert out["state"] == "refused", out
    assert "GitError" in out["error"], out
    mem = FL.memory(root)
    assert isinstance(mem.get("refused"), dict), mem
    assert "GitError" in str(mem["refused"].get("error", "")), mem
    from vsdd.state import status_flags

    assert any(one["code"] == "flags_fill_refused"
               and "GitError" in one["text"]
               for one in status_flags.problems(root, {}))


def test_f1_row5_survey_plan_through_bin_vsdd(tmp_path):
    """1.4 row 5 through the tool (finding WR-flags-plan-13): ``vsdd survey
    plan`` after ``spec approve``, twice; the first fills ``[flags.approved]``,
    the second changes no file."""
    import json as _json
    import os
    import subprocess

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    bin_vsdd = Path(__file__).resolve().parents[2] / "plugins/vsdd-factory/bin/vsdd"

    from tests.unit.story_ready import write_caller

    def survey_plan():
        # one marker per call: the run consumes the caller marker that the
        # hook runner writes for it
        caller = write_caller(root)
        return subprocess.run(
            [str(bin_vsdd), "-C", str(root), "survey", "plan", "--json"],
            capture_output=True, text=True, timeout=120,
            env={**os.environ, "HOME": str(tmp_path), "VSDD_CALLER": caller},
            stdin=subprocess.DEVNULL)

    first = survey_plan()
    assert first.returncode == 0, (first.returncode, first.stdout,
                                   first.stderr)
    table = fp.factory_table(root).get("approved", {})
    assert table.get("decision") == "ADR-010", table
    before = (root / ".factory" / "factory.toml").read_bytes()
    second = survey_plan()
    assert second.returncode == 0, (second.returncode, second.stdout,
                                    second.stderr)
    assert (root / ".factory" / "factory.toml").read_bytes() == before
    # the run's output names the fill's state, nothing refused
    for answer in (first, second):
        payload = _json.loads(answer.stdout)
        assert payload.get("error") in (None, "", []), payload


def test_f4_render_differential(tmp_path):
    """The generated differential over captured fallback texts (finding
    WR-flags-plan-5): integers, floats, hex, octal, underscores, exponents,
    ``.inf`` and ``.nan``, the bool and null spellings, quotes, colons,
    ``#``, dates and times, and seeded random texts — each key is recorded
    and its default reads back as the captured text."""
    import random
    import string

    from vsdd.state.catalogue import entries

    fixed = [
        ("7", "7"), ("12", "12"), ("0", "0"),
        ("0.5", "0.5"), ("-1.5", "-1.5"), ("2.75", "2.75"),
        ("0x10", "0x10"), ("0xAB", "0xAB"), ("0o17", "0o17"),
        ("1_000", "1_000"), ("1_2_3", "1_2_3"),
        ("1e3", "1e3"), ("1E-2", "1E-2"), ("3.14e+2", "3.14e+2"),
        (".inf", ".inf"), ("-.inf", "-.inf"), (".nan", ".nan"),
        ("true", "true"), ("false", "false"), ("True", "True"),
        ("FALSE", "FALSE"), ("null", "null"), ("Null", "Null"),
        ("NULL", "NULL"), ("~", "~"),
        ('"q"', '"q"'), ("'q'", "'q'"),
        (":c", ":c"), ("a:b", "a:b"), ("a: b", "a: b"), ("end:", "end:"),
        ('"#h"', '"#h"'), ("x # tail", "x # tail"),
        ("2026-12-05", "2026-12-05"), ("12:30:00", "12:30:00"),
    ]
    rng = random.Random(20261202)
    alphabet = string.ascii_letters + string.digits + " .:_-"
    cases = list(fixed)
    for _ in range(40):
        text = "".join(rng.choice(alphabet)
                       for _ in range(rng.randint(1, 12)))
        # the captured text is the python literal quoted with single quotes
        cases.append(("'" + text + "'", "'" + text + "'"))
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    body = "".join(f'v = flag("k{index}", {expression})\n'
                   for index, (expression, _text) in enumerate(cases))
    fp.product(root, {"src/flags/generated.py": body})
    out = FL.fill(root)
    assert out["state"] == "filled", out
    by_id = {str(one.frontmatter.get("id", "")): one
             for one in entries(root, "flag")}
    for index, (_expression, captured) in enumerate(cases):
        key = f"k{index}"
        assert key in out["recorded"], (key, out)
        assert by_id[key].frontmatter.get("default") == captured, \
            (key, captured, by_id[key].frontmatter.get("default"))


def test_f3_u007f_pattern_refused(tmp_path):
    """5.3: a proposal pattern holding U+007F is refused (finding
    WR-flags-plan-15): the toolchain file may write the escape ``\\u007f``,
    but the factory.toml it would render does not parse, so the fill
    answers refused, ``factory.toml`` is byte-identical and the memory's
    ``refused`` is set."""
    import tomllib as _tomllib

    root = fp.project(tmp_path)
    fp.proposal(root)
    # the extra read pattern is written with TOML's \\u007f escape: the
    # toolchain file parses, and its read pattern holds U+007F
    toolchain_path = root / fp.TOOLCHAIN_REL
    toolchain = toolchain_path.read_text(encoding="utf-8")
    marker = '(, (?P<default>[^)]*))?\\\\)"]'
    assert toolchain.count(marker) == 1
    escaped = '(, (?P<default>[^)]*))?\\\\)", ' \
              '"grab\\u007f(?P<key>[a-z0-9_.-]+)"]'
    toolchain_path.write_text(toolchain.replace(marker, escaped),
                              encoding="utf-8")
    toolchain = toolchain_path.read_text(encoding="utf-8")
    assert "\\u007f" in toolchain  # the escape, not the raw character
    _tomllib.loads(toolchain)  # the toolchain file itself parses
    fp.decision_record(root)
    fp.approve(root, flags="named")
    ft = root / ".factory" / "factory.toml"
    before = ft.read_bytes()
    out = FL.fill(root)
    assert out["state"] == "refused", out
    assert "does not parse" in out["error"], out
    assert ft.read_bytes() == before
    mem = FL.memory(root)
    assert isinstance(mem.get("refused"), dict), mem
    assert "does not parse" in str(mem["refused"].get("error", "")), mem
