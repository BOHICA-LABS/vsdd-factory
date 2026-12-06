"""The rows, the evidence and the clauses of the whole-tree flags check
(plan widen/wave-4/flags-jobs.md 3.2, 3.3, 5.1; tests r::*). A refusal test
first runs the same tree accepted. The flags-plan stand-in module is the
one fixture of the unit's support file."""

from tests.unit import flags_jobs_project as F
from vsdd.flags import tree_checks as TC
from vsdd.gates import treejob

# the unit's one fixture module, registered as a plugin, never imported by hand
# (WR-flags-jobs-15)
pytest_plugins = ["tests.unit.flags_jobs_project"]

KEY = "checkout_v2"
LEGACY = F.LEGACY_KEY


def _evidence(measured) -> dict:
    return measured.evidence


def test_paths(tmp_path, pc_standin):
    """r::paths — 3.2 on the three scopes: 3.4's keys and types on every
    path; the `unknown` evidence carries the inherited records of unknown
    type or lifetime in every gate (WR-flags-jobs-9): an inherited permanent
    string record and an inherited string record of temporary lifetime are
    out of it in all three gates, one of unknown type and temporary
    lifetime and one of unknown lifetime in it; the findings are valid
    against the finding schema; `measure` answers the promised
    `Measured(failures, findings, fixable, evidence)` (WR-flags-jobs-11) and
    `_outcome` builds the judge's from it."""
    for gate in ("wave", "release", "sweep"):
        t = F.tree(tmp_path / gate, gate=gate,
                   files={"src/ukread.py": 'value = enabled("uk_flag")\n',
                          "src/stread.py": 'value = enabled("str_tmp")\n',
                          "src/psread.py": 'value = enabled("perm_str")\n',
                          "src/otread.py": 'value = enabled("unknown_type")\n'},
                   records={KEY: {"story": "S-9.01"}, LEGACY: {"story": "S-9.01"},
                            "uk_flag": {"story": "S-8.99", "origin": "inherited",
                                        "lifetime": "unknown"},
                            "perm_str": {"story": "S-8.99", "origin": "inherited",
                                         "type": "string", "lifetime": "permanent"},
                            "unknown_type": {"story": "S-8.99",
                                             "origin": "inherited",
                                             "type": "unknown",
                                             "lifetime": "temporary"},
                            "str_tmp": {"story": "S-9.01", "origin": "inherited",
                                        "type": "string",
                                        "lifetime": "temporary"}})
        measured = TC.measure(t.scope)
        assert isinstance(measured, TC.Measured), type(measured)
        assert measured.failures == [], (gate, measured.failures)
        assert isinstance(measured.findings, list)
        if gate == "sweep":
            assert isinstance(measured.fixable, list)
            # the tree's unmarked bypass outside the interface is the one
            # sweep finding, and it is fixable (3.3's last column, D8)
            assert len(measured.fixable) == 1, measured.fixable
            assert "F-INTERFACE" in measured.fixable[0], measured.fixable
        else:
            assert measured.fixable is None
        ev = _evidence(measured)
        for name in ("rows", "files", "reads", "unkeyed_at", "bypasses",
                     "defaults", "unknown", "refused", "remove", "unmeasured",
                     "unmeasured_n"):
            assert name in ev, (gate, name)
        for name in ("unkeyed_at_n", "bypasses_n", "defaults_n"):
            assert isinstance(ev[name], int), (gate, name)
        assert ev["rows"] == [name for name, gates, _f in TC.FORMS if gate in gates]
        assert ev["reads"]["keyed"] == 6 and ev["reads"]["unkeyed"] == 0
        # 3.4's `unknown`, the one rule (WR-flags-jobs-9): the inherited
        # records of unknown type or lifetime, in every gate — a permanent
        # string record and a temporary one of known type are out of it
        assert ev["unknown"] == ["uk_flag", "unknown_type"], (gate, ev["unknown"])
        assert "perm_str" not in ev["unknown"], (gate, ev["unknown"])
        assert "str_tmp" not in ev["unknown"], (gate, ev["unknown"])
        if gate == "sweep":
            # F-REMOVE still rows the live string record as unknown-lifetime;
            # the evidence's `unknown` does not list it for that
            assert "str_tmp" in ev["remove"]["unknown"], ev["remove"]
        assert ev["refused"] == {"registered": 0, "used": 0, "definition": 0,
                                 "runbook": 0}
        assert isinstance(ev["unmeasured_n"], int)
        made = treejob.finding(t.scope, "flags", title="t", observed="o",
                               repro="r")
        assert made["key"]
        # the judge's Outcome builds from the Measured, with the evidence
        outcome = TC._outcome(t.scope)
        assert outcome.failures == []
        assert outcome.metrics["evidence"]["rows"] == ev["rows"]


def test_clauses(tmp_path, pc_standin):
    """r::clauses, ::examples — 3.3 with M3's remedy. F-USED by hand:
    live, read keyed: held; new, read only by a bypass: refused; inherited,
    so read: held; `planned`, `dropped`: not expected. F-REGISTERED: the
    dropped case. F-DEFINITION: an entry with no record. D11 by hand."""
    # live, read keyed: held (no failure)
    t = F.tree(tmp_path / "live",
               records={KEY: {"story": "S-9.01"}, LEGACY: {"story": "S-9.01"}},
               stories=["S-9.01"])
    outcome = TC.measure(t.scope)
    assert outcome.failures == [], outcome.failures
    # a read of a dropped record: refused (the dropped case)
    t = F.tree(tmp_path / "dropped",
               files={"src/drop.py": 'value = enabled("gone_flag")\n'},
               records={KEY: {"story": "S-9.01"}, LEGACY: {"story": "S-9.01"},
                        "gone_flag": {"status": "dropped"}})
    outcome = TC.measure(t.scope)
    made = [f for f in outcome.findings
            if f["spec_ref"] == "F-REGISTERED:gone_flag"]
    assert made and "dropped" in made[0]["observed"], outcome.findings
    # inherited, read only by a bypass: held
    t = F.tree(tmp_path / "inh_bp",
               files={"lib/plain_bypass.py": F.BYPASS_BODY.replace(
                   "legacy_fallback", KEY), "lib/bypass.py": "# none\n"},
               records={KEY: {"origin": "inherited"}, LEGACY: {"story": "S-9.01"}},
               stories=[])
    outcome = TC.measure(t.scope)
    assert outcome.failures == [], outcome.failures
    # inherited, unread: refused (the record's path)
    t = F.tree(tmp_path / "inh",
               files={"src/plain.py": "# no reads here\n"},
               records={KEY: {"origin": "inherited"}, LEGACY: {"story": "S-9.01"}},
               stories=[])
    outcome = TC.measure(t.scope)
    refusals = [f for f in outcome.failures if f.startswith("flags: F-USED")]
    assert refusals, outcome.failures
    made = [f for f in outcome.findings if f["spec_ref"] == f"F-USED:{KEY}"]
    assert made and made[0]["severity"] == "high"
    # the remedy: a keyed read, and the clause passes
    t.commit({"src/plain.py": F.WIRE_BODY})
    outcome = TC.measure(t.scope)
    assert not [f for f in outcome.failures if f.startswith("flags: F-USED")]
    # planned and dropped records: not expected by F-USED
    t = F.tree(tmp_path / "planned",
               records={KEY: {"story": "S-8.01"}, LEGACY: {"story": "S-8.01"},
                        "dropped_flag": {"status": "dropped"}})
    outcome = TC.measure(t.scope)
    assert not [f for f in outcome.findings
                if f["spec_ref"].startswith("F-USED")], outcome.findings
    # an entry whose key has no record: refused, the owner story-writer
    t = F.tree(tmp_path / "orphan",
               files={"defs/flags.toml": F.DEFS_BODY + "orphan_key = \"true\"\n"},
               records={KEY: {"story": "S-9.01"}, LEGACY: {"story": "S-9.01"}},
               stories=["S-9.01"])
    outcome = TC.measure(t.scope)
    made = [f for f in outcome.findings
            if f["spec_ref"] == "F-DEFINITION:orphan_key"]
    assert made, outcome.findings
    assert made[0]["owner"] == "story-writer"
    assert "orphan_key" in made[0]["repro"] and "record" in made[0]["repro"]


def _d11_tree(tmp_path, name, reads, *, default="false", extra_flags=None):
    """One sweep world whose read pattern captures a `default` group: the
    D11 cases. All reads sit in `src/plain.py`."""
    pattern = [r'enabled\("(?P<key>[^"]+)"(?:, *(?P<default>[^)]*))?\)']
    body = "".join(reads)
    return F.tree(tmp_path / name, gate="sweep",
                  files={"src/plain.py": body},
                  extra_flags={"read_patterns": pattern, **(extra_flags or {})},
                  records={KEY: {"story": "S-9.01", "default": default},
                           LEGACY: {"story": "S-9.01"}},
                  stories=["S-9.01"])


def test_d11_examples(tmp_path, pc_standin):
    """r::clauses, the D11 examples: compared through `SCK.normal`, never
    raw (WR-flags-jobs-12); a key whose reads captured none is
    `unmeasured`, never a finding."""
    # "False" against the default "false": one value, no finding
    t = _d11_tree(tmp_path, "one_value",
                  ['value = enabled("checkout_v2", False)\n'])
    outcome = TC.measure(t.scope)
    made = [f for f in outcome.findings
            if f["spec_ref"].startswith("F-DEFAULT")]
    assert made == [], [(f["spec_ref"], f["observed"]) for f in made]
    # true and false: two values, counted
    t = _d11_tree(tmp_path, "two_values",
                  ['a = enabled("checkout_v2", True)\n',
                   'b = enabled("checkout_v2", False)\n'])
    outcome = TC.measure(t.scope)
    made = [f for f in outcome.findings
            if f["spec_ref"].startswith("F-DEFAULT")]
    assert made and made[0]["spec_ref"] == f"F-DEFAULT:{KEY}", \
        [(f["spec_ref"],) for f in made]
    # another default: counted
    t = _d11_tree(tmp_path, "other_default",
                  ['value = enabled("checkout_v2", False)\n'], default="true")
    outcome = TC.measure(t.scope)
    made = [f for f in outcome.findings
            if f["spec_ref"].startswith("F-DEFAULT")]
    assert made, outcome.findings
    # no default on the record: counted (the read pattern is the one with
    # the `default` group, or nothing is captured and the read is
    # unmeasured, never a finding)
    t = _d11_tree(tmp_path, "no_default",
                  ['value = enabled("checkout_v2", False)\n'])
    from vsdd.state.artifacts import percent_stem

    record = (t.root / ".factory" / "stories" / "flags"
              / f"{percent_stem(KEY)}.md")
    record.write_text(record.read_text().replace('default: "false"\n', ""),
                      encoding="utf-8")
    outcome = TC.measure(t.scope)
    made = [f for f in outcome.findings
            if f["spec_ref"].startswith("F-DEFAULT")]
    assert made, outcome.findings
    # none captured: unmeasured, no finding
    t = _d11_tree(tmp_path, "none_captured",
                  ['value = enabled("checkout_v2")\n'])
    outcome = TC.measure(t.scope)
    made = [f for f in outcome.findings
            if f["spec_ref"].startswith("F-DEFAULT")]
    assert made == [], [(f["spec_ref"], f["observed"]) for f in made]
    assert any("fallback not measured" in one
               for one in outcome.evidence["unmeasured"]), outcome.evidence


def test_marked(tmp_path, pc_standin):
    """r::marked — D3 by hand: the marker on the line; on the line before;
    two before: counted; no reason: counted."""
    t = F.tree(tmp_path, gate="sweep", files={
        "lib/marked_same.py": 'OVERRIDES["m1"] = True  # VSDD-' + "NOT-A-FLAG: the launcher",
        "lib/marked_before.py": '# VSDD-' + "NOT-A-FLAG: the launcher\nOVERRIDES[\"m2\"] = True\n",
        "lib/marked_far.py": '# a note\n# VSDD-' + "NOT-A-FLAG: x\n# another\nOVERRIDES[\"m3\"] = True\n",
        "lib/unmarked.py": 'OVERRIDES["m4"] = True\n',
    })
    outcome = TC.measure(t.scope)
    ev = _evidence(outcome)
    places = ev["bypasses"]
    assert any("unmarked.py" in one for one in places), places
    assert not any("marked_same.py" in one for one in places), places
    assert not any("marked_before.py:2" in one for one in places), places
    # two lines before the marker: counted
    assert any("marked_far.py:4" in one for one in places), places


def test_marked_tie(tmp_path, pc_standin):
    """r::marked_tie — 5.4: over 200 generated files, each added whole by
    one commit, TC excuses exactly the places D3 marks, and every excused
    match's marker line is one `SCK.marked_lines` gives."""
    from vsdd.config import load
    from vsdd.flags import story_checks as SCK
    from vsdd.state.store import root_of

    files = {}
    for index in range(200):
        form = index % 4
        if form == 0:  # the marker on the line before the match
            files[f"lib/tie{index}.py"] = ('# VSDD-' + 'NOT-A-FLAG: reason\n'
                                           + 'OVERRIDES["k%d"] = True\n' % index)
        elif form == 1:  # no marker: counted
            files[f"lib/tie{index}.py"] = 'OVERRIDES["k%d"] = True\n' % index
        elif form == 2:  # the marker two lines before: counted
            files[f"lib/tie{index}.py"] = ('# a note\n# VSDD-' + 'NOT-A-FLAG: r\n'
                                           + '# another\nOVERRIDES["k%d"] = True\n' % index)
        else:  # the marker on the match's own line
            files[f"lib/tie{index}.py"] = ('OVERRIDES["k%d"] = True  # VSDD-'
                                           'NOT-A-FLAG: r\n' % index)
    base = F.tree(tmp_path / "tie", gate="sweep", files={"lib/base.py": "# none\n"},
                  records={KEY: {"story": "S-9.01"}, LEGACY: {"story": "S-9.01"}})
    base.scope.base = base.head  # before the commit: commit() moves the head
    head = base.commit(files)
    base.scope.head = head
    config = load(base.root / ".factory" / "factory.toml")
    marked = set(SCK.marked_lines(root_of(base.root), base.scope.base, head, config))
    assert marked, "the added files carry no marked line"

    outcome = TC.measure(base.scope)
    places = set(_evidence(outcome)["bypasses"])
    scan = SCK.bypasses(base.scope.tree, config)

    def excused(path: str, number: int) -> bool:
        lines = (base.scope.tree / path).read_text(
            encoding="utf-8", errors="replace").splitlines()
        for want in (number, number - 1):
            if 1 <= want <= len(lines):
                text = lines[want - 1]
                if SCK.MARKER in text and text.split(SCK.MARKER, 1)[1].strip():
                    return True
        return False

    all_places = {f"{item.path}:{item.line}" for item in scan.items}

    def place_excused(place: str) -> bool:
        path, number = place.rsplit(":", 1)
        return excused(path, int(number))

    # the evidence's `bypasses` keeps places the list compaction chose (3.4,
    # WR-flags-jobs-9): everything kept is an unmarked place, and
    # `bypasses_n` counts every unmarked place
    unmarked_all = [place for place in sorted(all_places)
                    if not place_excused(place)]
    assert set(places) <= set(unmarked_all), (
        sorted(places)[:4], unmarked_all[:4])
    assert _evidence(outcome)["bypasses_n"] == len(unmarked_all)
    assert len(places) <= TC.PLACES_MAX
    # each excused match's marker line is one marked_lines gives: the files
    # were added whole by one commit
    for place in all_places:
        path, number = place.rsplit(":", 1)
        number = int(number)
        if excused(path, number):
            assert f"{path}:{number}" in marked or f"{path}:{number - 1}" in marked, \
                (place, sorted(marked)[:4])


def test_caps(tmp_path, pc_standin):
    """r::caps — 25 bypasses: 20 findings, `bypasses_n` 25; 9 unrecorded
    keys: 8 findings, one line, `refused.registered` 9; 60 unkeyed: at most
    50 places; long paths: every list is cut under the byte cap
    (WR-flags-jobs-9)."""
    files = {"lib/bypass.py": "# none\n"}
    files.update({f"lib/b{i}.py": f'OVERRIDES["b{i}"] = True\n' for i in range(25)})
    reads = {f"src/r{i}.py": f'value = enabled("unknown{i}")\n' for i in range(9)}
    files.update(reads)
    unkeyed = {f"src/u{i}.py": "total = enabled_int(9)\n" for i in range(60)}
    files.update(unkeyed)
    t = F.tree(tmp_path, gate="sweep",
               records={KEY: {"story": "S-9.01"}, LEGACY: {"story": "S-9.01"}},
               files=files)
    outcome = TC.measure(t.scope)
    ev = _evidence(outcome)
    bypass = [f for f in outcome.findings if f["spec_ref"].startswith("F-INTERFACE")]
    assert len(bypass) == 20 and ev["bypasses_n"] == 25
    registered = [f for f in outcome.findings
                  if f["spec_ref"].startswith("F-REGISTERED")]
    assert len(registered) == 8
    assert ev["refused"]["registered"] == 9
    lines = [f for f in outcome.failures if f.startswith("flags: F-REGISTERED")]
    assert len(lines) == 1 and "9 finding(s)" in lines[0]
    assert ev["unkeyed_at_n"] == 60
    assert len(ev["unkeyed_at"]) <= 50
    import json as _json

    assert len(_json.dumps(ev, ensure_ascii=False).encode()) <= 1200
    # long paths: the compaction rule reaches every list, the counts stay
    long_stem = "p" * 90
    long_files = {"lib/bypass.py": "# none\n"}
    long_files.update({f"lib/{long_stem}{i}.py": f'OVERRIDES["L{i}"] = True\n'
                       for i in range(25)})
    t = F.tree(tmp_path / "long", gate="sweep",
               records={KEY: {"story": "S-9.01"}, LEGACY: {"story": "S-9.01"}},
               files=long_files)
    outcome = TC.measure(t.scope)
    ev = _evidence(outcome)
    assert len(_json.dumps(ev, ensure_ascii=False).encode()) <= 1200, ev["bypasses"][:2]
    assert ev["bypasses_n"] == 25 and ev["unkeyed_at_n"] == 0
    # 23 unknown-lifetime records, each keyed-read: 20 findings, the rest
    # counted in `remove.rest` (3.3's last column, WR-flags-jobs-9)
    rested = F.tree(tmp_path / "rest", gate="sweep",
                    files={f"src/ukr{i}.py": f'value = enabled("uk{i}")\n'
                           for i in range(23)},
                    records=dict({KEY: {"story": "S-9.01"},
                                  LEGACY: {"story": "S-9.01"}},
                                 **{f"uk{i}": {"story": "S-9.01",
                                               "lifetime": "unknown"}
                                    for i in range(23)}))
    outcome = TC.measure(rested.scope)
    rows = [f for f in outcome.findings
            if f["spec_ref"].startswith("remove-")
            or f["spec_ref"] == "lifetime-unknown"]
    unknown_rows = [f for f in outcome.findings
                    if f["spec_ref"] == "lifetime-unknown"]
    # the sweep keeps twenty of the remove family; the rest is the count
    # of the findings over the cap (3.3's last column)
    assert len(unknown_rows) == 20, len(unknown_rows)
    assert len(rows) == 20, len(rows)
    assert _evidence(outcome)["remove"]["rest"] == 3, \
        _evidence(outcome)["remove"]


def test_cap_names_asks_the_helper():
    """r::cap_names_asks_the_helper (ORCH-233) — `_cap_names` is the one
    call of flags-story's `_cap` (WR-flags-jobs-14): more names than the
    limit and a name longer than the limit answer the helper's own answer,
    compared here, no limit typed twice."""
    from vsdd.flags import story_checks as SCK

    names = [f"flag_{n:03d}" for n in range(2 * SCK.LIST_MAX)]
    names.append("l" * (2 * SCK.NAME_MAX))
    assert TC._cap_names(names) == SCK._cap(list(names))
    assert TC._cap_names([]) == []


def test_odd_names(tmp_path, pc_standin):
    """r::odd_names — a key `Legacy Flag é`, a file `sp ace/é.py`; the real
    fixstories serves the key whole."""
    t = F.tree(tmp_path, records={LEGACY: {"story": "S-9.01"},
                                  KEY: {"story": "S-9.01"}},
               stories=["S-9.01"])
    outcome = TC.measure(t.scope)
    assert outcome.failures == [], outcome.failures
    assert _evidence(outcome)["reads"]["keyed"] == 2
    # and, refused, the key rides the finding whole
    t2 = F.tree(tmp_path / "refused")
    outcome = TC.measure(t2.scope)
    made = [f for f in outcome.findings
            if f["spec_ref"] == f"F-REGISTERED:{LEGACY}"]
    assert made, [f["spec_ref"] for f in outcome.findings]
    assert made[0]["location"]["path"] == "src/sp ace/é.py"


def test_unmeasured(tmp_path, pc_standin):
    """r::unmeasured — 5.1's first row, per key (WR-flags-jobs-7): an empty
    `read_patterns`, `bypass_patterns`, `interface`, `definitions` or
    `runbook` refuses with M1's text; the remedy written, the row passes;
    a tree with no tracked source file names it."""
    keys = ("read_patterns", "bypass_patterns", "interface", "definitions",
            "runbook")
    for index, empty in enumerate(keys):
        t = F.tree(tmp_path / f"empty{index}", gate="sweep",
                   extra_flags={empty: ""},
                   records={KEY: {"story": "S-9.01"}, LEGACY: {"story": "S-9.01"}},
                   stories=["S-9.01"])
        outcome = TC.measure(t.scope)
        line = next((f for f in outcome.failures
                     if f"flags.{empty} is empty" in f), "")
        assert line, (empty, outcome.failures)
        assert "cannot measure" in line
        assert "an approved proposal sets it" in line
        # the remedy: a person writes the key
        from tests.unit._repo import set_keys

        set_keys(t.root, "flags", **{empty: _remedy(empty)})
        t.reload()
        outcome = TC.measure(t.scope)
        assert not [f for f in outcome.failures if f"{empty} is empty" in f], \
            (empty, outcome.failures)
    # no tracked source file: said, per form that scans one. The sample
    # ships tracked sources of its own, so the tree removes them (the
    # sample's own classes live under src/**, tally/** and tools/**)
    t = F.tree(tmp_path / "sources", gate="sweep", no_sources=True,
               files={"docs/readme.md": "the readme\n"},
               records={KEY: {"story": "S-9.01"}, LEGACY: {"story": "S-9.01"}},
               stories=["S-9.01"])
    import subprocess

    subprocess.run(["git", "rm", "-qr", "src", "tally", "tools"], cwd=t.root,
                   check=True, capture_output=True)
    subprocess.run(["git", "-c", "user.email=t@x", "-c", "user.name=t",
                    "commit", "-qm", "sources gone"], cwd=t.root,
                   check=True, capture_output=True)
    outcome = TC.measure(t.scope)
    assert any("no file of class source in the tree" in f
               for f in outcome.failures), outcome.failures
    # the remedy: a source file committed
    t.commit({"src/plain.py": F.WIRE_BODY})
    outcome = TC.measure(t.scope)
    assert not [f for f in outcome.failures
                if "no file of class source" in f], outcome.failures


def _remedy(key: str):
    return {"read_patterns": [r'enabled(?:\("(?P<key>[^"]+)"|_int\(\d+\))'],
            "bypass_patterns": [r'OVERRIDES\[(?P<key>[^]]+)\]'],
            "interface": ["src/**"],
            "definitions": ["defs/flags.toml"],
            "runbook": "docs/runbook.md"}[key]


def test_store_faults(tmp_path, monkeypatch, pc_standin):
    """r::store_faults — a record that does not parse is a cannot-measure
    naming the file, never a silent pass; a fault raised inside a form is
    the row's own `unmeasured` finding with the evidence keys kept
    (WR-flags-jobs-8)."""
    t = F.tree(tmp_path, records={KEY: {}})
    from vsdd.flags.records import rel_of

    rel = rel_of(KEY)
    path = t.root / rel
    path.write_text("---\nbroken: [\n---\nbody\n", encoding="utf-8")
    outcome = TC.measure(t.scope)
    assert outcome.failures, "a corrupt record must fail the check"
    assert "cannot measure" in outcome.failures[0]
    # a store reader raising inside a form: the row's finding stands, the
    # evidence keeps every key, and the failure line is loud
    from vsdd.flags import story_checks as SCK
    from vsdd.state.store import StoreCorrupt

    def boom(project):
        raise StoreCorrupt("corrupt", "the records are boom")

    t2 = F.tree(tmp_path / "raised", records={KEY: {"story": "S-9.01"},
                                              LEGACY: {"story": "S-9.01"}})
    monkeypatch.setattr(SCK, "records", boom)
    outcome = TC.measure(t2.scope)
    assert any("F-REGISTERED: cannot measure" in f for f in outcome.failures), \
        outcome.failures
    made = [f for f in outcome.findings
            if f["spec_ref"] == "F-REGISTERED:unmeasured"]
    assert made, outcome.findings
    assert set(_evidence(outcome)) == set(TC._blank())
    # a row-three class raised inside a form is the row's own `unmeasured`
    # finding too: the per-form handler takes exactly 5.1's row three
    # (WR-flags-jobs-8). OSError out of RC.state under F-USED:
    from vsdd.flags import records as RC

    t3 = F.tree(tmp_path / "raised_state", records={KEY: {"story": "S-9.01"},
                                                    LEGACY: {"story": "S-9.01"}})

    def boomed(project, record):
        raise OSError("the state is unreachable")

    monkeypatch.setattr(RC, "state", boomed)
    outcome = TC.measure(t3.scope)
    assert any("F-USED: cannot measure" in f for f in outcome.failures), \
        outcome.failures
    made = [f for f in outcome.findings
            if f["spec_ref"] == "F-USED:unmeasured"]
    assert made, [f["spec_ref"] for f in outcome.findings]
    # GitError out of the tracked-source listing under _required:
    from vsdd.state.gitrun import GitError
    from vsdd.gates import gatelib

    t4 = F.tree(tmp_path / "raised_sources", records={KEY: {"story": "S-9.01"},
                                                      LEGACY: {"story": "S-9.01"}})

    def boomed_list(tree, config, wanted):
        raise GitError("the listing is unreachable", 128, "fatal: boom")

    monkeypatch.setattr(gatelib, "tracked_of_class", boomed_list)
    outcome = TC.measure(t4.scope)
    assert any("F-REGISTERED: cannot measure" in f for f in outcome.failures), \
        outcome.failures
    assert any("F-USED: cannot measure" in f for f in outcome.failures), \
        outcome.failures
    assert set(_evidence(outcome)) == set(TC._blank())


def test_hub(tmp_path, pc_standin):
    """r::hub — the forms of N1: the root's layout `hub`; a scope whose
    `repo` is set beside a single layout; a scope whose `config` view says
    hub while the root's own file says single — the root's file decides
    (WR-flags-jobs-12)."""
    t = F.tree(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(t.root, "project", layout="hub")
    t.reload()
    outcome = TC.measure(t.scope)
    line = next((f for f in outcome.failures if "in a hub" in f), "")
    assert line, outcome.failures
    # the second form: repo set, the member is measured (FJ-7, built here):
    # the findings are the tree's own, never the hub refusal
    t2 = F.tree(tmp_path / "repo")
    setattr(t2.scope, "repo", "api")
    outcome = TC.measure(t2.scope)
    assert not any("in a hub" in f for f in outcome.failures), outcome.failures
    assert outcome.failures, outcome.failures
    # the third form: a hub-saying `config` view, a single root file
    t3 = F.tree(tmp_path / "view")

    class _View:
        data = {"project": {"layout": "hub"}}

    t3.scope.config = _View()
    outcome = TC.measure(t3.scope)
    assert not [f for f in outcome.failures if "in a hub" in f], outcome.failures


def test_unknown_gate(tmp_path, pc_standin):
    """r::unknown_gate — a gate with no row of FORMS cannot measure, with
    the row's line and finding (5.1, WR-flags-jobs-8)."""
    t = F.tree(tmp_path)
    t.scope.gate = "story"
    outcome = TC.measure(t.scope)
    line = next((f for f in outcome.failures if "no form for gate story" in f), "")
    assert line, outcome.failures
    made = [f for f in outcome.findings if "cannot measure" in f["observed"]]
    assert made, outcome.findings
    assert _evidence(outcome)["rows"] == []
