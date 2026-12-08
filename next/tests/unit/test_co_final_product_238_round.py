"""The round co-final-product-238's own tests: a gitlink under a source
glob is no file and is not scanned (co-final-product-73-C1-2); the flag
judge's on-run status and remedy keyword (ORCH-1178, with
fix-baseline-exit-r3-C1-3 whose test stands in ``test_fix_baseline_exit``);
the flags gate's base tree at a hub names the member (ORCH-793). The
statuses and the sentences are measured on the base and on the fix; a
regular file that cannot be read stays the refusal it was.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from tests.unit import flags_story_project as world
from tests.unit.hub_project import SESSION, caller, make_hub, vsdd
from vsdd.flags import story_checks as SCK
from vsdd.gates import baseline as BL
from vsdd.gates.gatelib import _flag_judge_of
from vsdd.gates.junit import Case

#: The green gate's remedy sentence, pinned word for word (ORCH-1178: the
#: F-ON row ends with it, never with the wave gate's sentence).
GREEN_REMEDY = ("this gate measures the part again once it has kept a "
                "readable report of the suite at the story's base, at the "
                "path commands.test_report names (the run that first keeps "
                "it measures the part at the next run)")

#: The wave gate's sentence as it stood on the base (the note's end the
#: finding removes at a story's green gate).
WAVE_REMEDY_END = "once the suite writes a readable report at that story's base"


def _config_of(root):
    from vsdd.config import load

    return load(Path(root) / ".factory" / "factory.toml")


def _head(tree):
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree,
                          capture_output=True, text=True).stdout.strip()


def _git(tree, *args):
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, (args, done.stderr)
    return done.stdout.strip()


def _gate_of(root, tree, base, head, suite=None, judge=False):
    spec = {"story": world.STORY, "head": head, "base": base, "cycle": "c-1",
            "worktree": tree, "config": _config_of(root)}
    gate = SCK.Gate(root, spec, since="", suite=suite, command=None,
                    base_cases=(lambda: {}) if judge else None, base_tree=None)
    if judge:
        gate.judge = _flag_judge_of(gate)
    return gate


def _failing_case():
    return Case(identity="tests.test_other.TestOther.test_stranger",
                classname="t", name="test_stranger", failed=True)


def _recorded(exit_code):
    class _Record:
        parts = {"tests": BL.Part(name="tests", mode="exit", at="a",
                                  exit=exit_code, count=0, ids=(), sample=[],
                                  reason="")}
    return _Record


def _suite_with(code):
    def suite(override):
        return {"tests.test_other.TestOther.test_stranger": _failing_case()}, code
    return suite


def test_gitlink_under_a_source_glob_is_not_scanned(tmp_path):
    """co-final-product-73-C1-2: a gitlink under ``src/**`` committed before
    the range, the range adding an unmarked bypass in ``src/aaa.py`` —
    ``Gate.static`` names the bypass and answers no cannot-measure line, so
    a project whose submodule is not checked out is judged."""
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    (tree / "src").mkdir(parents=True, exist_ok=True)
    _git(tree, "update-index", "--add", "--cacheinfo",
         f"160000,{_head(tree)},src/vendor")
    # the empty folder a checkout of a story worktree leaves at the gitlink
    (tree / "src" / "vendor").mkdir(parents=True, exist_ok=True)
    _git(tree, "commit", "-qm", "the vendor gitlink")
    world.commit_story(
        root,
        {"src/aaa.py": "from flagwire import OVERRIDES\n\ndirect = OVERRIDES[checkout_v2]\n"},
        "the bypass")
    gate = _gate_of(root, tree, _git(tree, "rev-parse", "HEAD~1"),
                    _git(tree, "rev-parse", "HEAD"))
    lines = gate.static()
    assert any("F-INTERFACE: src/aaa.py:3 reaches around the interface" in one
               for one in lines), lines
    assert not any("cannot measure" in one for one in lines), lines


def test_regular_file_unreadable_stays_a_refusal(tmp_path):
    """The border of the gitlink fix ((W2)): a regular file under a source
    glob that cannot be read stays the refusal it was — the scan lists it
    and answers cannot measure by name."""
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    world.commit_story(
        root,
        {"src/seen.py": "from flagwire import OVERRIDES\n\nOVERRIDES[checkout_v2]\n"},
        "the seen file")
    (tree / "src/seen.py").unlink()
    head = _head(tree)
    gate = _gate_of(root, tree, head, head)
    lines = gate.static()
    assert any("F-INTERFACE: cannot measure: src/seen.py cannot be read" in one
               for one in lines), lines
    assert any("F-REGISTERED: cannot measure: src/seen.py cannot be read" in one
               for one in lines), lines


def _inherit(root, key: str) -> None:
    """The record's origin turns inherited, so its computed state is live
    (D7) and the pending token of ``finished`` is what answers at D8."""
    from vsdd.flags.records import encoded_form

    record = Path(root) / ".factory" / "stories" / "flags" / f"{encoded_form(key)}.md"
    text = record.read_text(encoding="utf-8")
    assert "origin: new" in text, text
    record.write_text(text.replace("origin: new", "origin: inherited", 1),
                      encoding="utf-8")


def test_pending_token_in_a_tracked_link_holds_the_flag_back(tmp_path):
    """co-final-product-238-C1-1 (1), world w1: ``finished`` keeps the
    base's listing of the ``tests`` class, a tracked symbolic link among
    it — the pending token the link's file carries holds the inherited
    flag back, played through ``product_env`` (D8)."""
    root, _run = world.make_project(tmp_path, flag="pended")
    _inherit(root, "pended")
    config = _config_of(root)
    tree = world.worktree_of(root)
    (tree / "notes").mkdir(exist_ok=True)
    (tree / "notes" / "pending.txt").write_text(
        "the tail of the work: __flag_pending_pended\n", encoding="utf-8")
    (tree / "tests").mkdir(exist_ok=True)
    os.symlink(os.path.join("..", "notes", "pending.txt"),
               tree / "tests" / "test_link.py")
    _git(tree, "add", "notes", "tests/test_link.py")
    _git(tree, "commit", "-qm", "the pending note behind a link")
    _env, line = SCK.product_env(root, config, "W-01", tree)
    assert line == ("# vsdd flags: on none; "
                    "left pended (pending token in tests/test_link.py)"), line


def test_a_gitlink_under_tests_leaves_the_flag_unmeasured(tmp_path):
    """co-final-product-238-C1-1 (1), world w2: ``finished`` keeps the
    base's listing, a gitlink under ``tests`` among it — reading it is no
    reading of a file, so the inherited flag is left unmeasured, never on
    (D8, played through ``product_env``)."""
    root, _run = world.make_project(tmp_path, flag="standalone")
    _inherit(root, "standalone")
    config = _config_of(root)
    tree = world.worktree_of(root)
    _git(tree, "update-index", "--add", "--cacheinfo",
         f"160000,{_head(tree)},tests/vendor")
    # the empty folder a checkout of a story worktree leaves at the gitlink
    (tree / "tests" / "vendor").mkdir(parents=True, exist_ok=True)
    _git(tree, "commit", "-qm", "the submodule nobody checked out")
    _env, line = SCK.product_env(root, config, "W-01", tree)
    assert line.startswith("# vsdd flags: on none; left standalone "
                           "(unmeasured ([Errno 21] Is a directory"), line
    assert "tests/vendor" in line, line


def test_an_unmerged_path_is_listed_once_by_the_scan(tmp_path):
    """co-final-product-238-C1-1 (3): the checkout's listing is
    de-duplicated and sorted as the base's was — an unmerged path, listed
    once per stage by ``git ls-files -s``, stands once in the scan's
    listing."""
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    (tree / "src").mkdir(exist_ok=True)
    (tree / "src" / "a.py").write_text("plain = 1\n", encoding="utf-8")
    _git(tree, "add", "src/a.py")
    sha = _git(tree, "rev-parse", ":src/a.py")
    info = "".join(f"100644 {sha} {stage}\tsrc/a.py\n" for stage in (1, 2, 3))
    _done = subprocess.run(["git", "update-index", "--index-info"], cwd=tree,
                           input=info, capture_output=True, text=True)
    assert _done.returncode == 0, _done.stderr
    listing = SCK._files_of_class(tree, _config_of(root), "source", "")
    assert listing.count("src/a.py") == 1, listing
    assert listing == sorted(set(listing)), listing


def test_the_checkouts_listing_is_the_commits_on_a_clean_tree_of_regular_files(tmp_path):
    """The gitlink fix's border on its other side ((W2)): on a clean tree
    that tracks regular files alone the checkout's listing is the commit's,
    class for class — a source file of mode ``100755`` and one whose name
    holds a blank and a quote among them — and ``Gate.static`` names an
    unmarked bypass the range adds in the executable file."""
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    (tree / "src" / "sp ace").mkdir(parents=True, exist_ok=True)
    (tree / "src" / "run.py").write_text(
        "from flagwire import OVERRIDES\n\ndirect = OVERRIDES[checkout_v2]\n",
        encoding="utf-8")
    os.chmod(tree / "src" / "run.py", 0o755)
    (tree / "src" / "sp ace" / 'quo"te.py').write_text("plain = 1\n",
                                                        encoding="utf-8")
    _git(tree, "add", "src/run.py", 'src/sp ace/quo"te.py')
    _git(tree, "commit", "-qm", "an executable source file with a bypass")
    assert _git(tree, "ls-files", "-s", "src/run.py").startswith("100755 ")
    head, config = _head(tree), _config_of(root)
    for class_name in ("source", "tests"):
        listed = SCK._files_of_class(tree, config, class_name, "")
        assert listed, class_name
        assert listed == SCK._files_of_class(tree, config, class_name, head), \
            class_name
    source = SCK._files_of_class(tree, config, "source", "")
    assert "src/run.py" in source and 'src/sp ace/quo"te.py' in source, source
    lines = _gate_of(root, tree, _git(tree, "rev-parse", "HEAD~1"), head).static()
    assert any("F-INTERFACE: src/run.py:3 reaches around the interface" in one
               for one in lines), lines


def test_the_checkouts_entry_modes_are_the_scanners_text_modes():
    """co-final-product-238-C2-1: the checkout's listing names its entry
    modes in a table of its own; it agrees with the scanner's mode for mode."""
    from vsdd.flags import scanner as SC

    assert tuple(mode.encode("ascii") for mode in SCK._ENTRY_TEXT_MODES) \
        == SC.TEXT_MODES


def test_a_path_with_no_merged_entry_is_listed_once_by_the_scan(tmp_path):
    """co-final-product-238-C1-1 (3), the conflict as git leaves it: a path
    with the three stages and no merged entry stands once in the listing."""
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    (tree / "src").mkdir(exist_ok=True)
    (tree / "src" / "u.py").write_text("plain = 1\n", encoding="utf-8")
    _git(tree, "add", "src/u.py")
    sha = _git(tree, "rev-parse", ":src/u.py")
    info = "0 " + "0" * 40 + "\tsrc/u.py\n" + "".join(
        f"100644 {sha} {stage}\tsrc/u.py\n" for stage in (1, 2, 3))
    _done = subprocess.run(["git", "update-index", "--index-info"], cwd=tree,
                           input=info, capture_output=True, text=True)
    assert _done.returncode == 0, _done.stderr
    rows = _git(tree, "ls-files", "-s", "src/u.py").splitlines()
    assert [row.split("\t")[0].split(" ")[2] for row in rows] == ["1", "2", "3"]
    listing = SCK._files_of_class(tree, _config_of(root), "source", "")
    assert listing.count("src/u.py") == 1, listing


def test_names_that_hold_white_space_are_listed_whole_by_the_scan(tmp_path):
    """ORCH-1691, the row's split: a row of the listing is its mode, its
    object and its stage, one tab, then the name whole — a name that holds
    a tab and begins with a blank, one that holds a line feed and ends with
    one, one that ends with a blank and one in quotes that holds a
    backslash are listed as the commit's scan lists them, and
    ``Gate.static`` names an unmarked bypass in the file whose name holds
    the tab. A carriage return is white space too and is not among these
    names: the reader of git's output (``state/gitrun.py::git``) hands its
    text with a carriage return turned into a line feed before the listing
    sees it, so a name that holds one is listed under a name that is no
    file's and the gate answers that it cannot measure, on this unit's
    base as here (ORCH-1732, a finding of its own)."""
    from tests.unit._repo import set_keys

    root, _run = world.make_project(tmp_path)
    set_keys(root, "paths", source=["src/**", "?lead/**"])
    world._flush(root)
    tree = world.worktree_of(root)
    names = [" lead/ta\tb.py", "src/new\nline\n", "src/end.py ", 'src/"q\\n"']
    for name in names:
        (tree / name).parent.mkdir(parents=True, exist_ok=True)
        (tree / name).write_text(
            "from flagwire import OVERRIDES\n\ndirect = OVERRIDES[checkout_v2]\n",
            encoding="utf-8")
    _git(tree, "add", "--", *names)
    _git(tree, "commit", "-qm", "four source files with odd names")
    head, config = _head(tree), _config_of(root)
    listed = SCK._files_of_class(tree, config, "source", "")
    assert listed == SCK._files_of_class(tree, config, "source", head)
    for name in names:
        assert listed.count(name) == 1, (name, listed)
    lines = _gate_of(root, tree, _git(tree, "rev-parse", "HEAD~1"), head).static()
    assert any("F-INTERFACE:  lead/ta\tb.py:3 reaches around the interface" in one
               for one in lines), lines


def test_every_set_of_stages_with_no_merged_entry_is_listed_once_by_the_scan(tmp_path):
    """ORCH-1691, the choice among the stages: each of the seven sets of
    the stages 1, 2 and 3 a merge can leave for a path that has no merged
    entry, one path each and a blob of its own at each stage, and two
    paths that are a regular file at one stage and a gitlink at the other,
    in either order — every path stands once in the checkout's listing."""
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    sets = [(1,), (2,), (3,), (1, 2), (1, 3), (2, 3), (1, 2, 3)]

    def blob(stage):
        made = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=tree,
                              input=f"stage = {stage}\n", capture_output=True,
                              text=True)
        return made.stdout.strip()

    info = [f"100644 {blob(stage)} {stage}\tsrc/s{''.join(map(str, stages))}.py\n"
            for stages in sets for stage in stages]
    info += [f"100644 {blob(2)} 2\tsrc/mixed-a.py\n",
             f"160000 {_head(tree)} 3\tsrc/mixed-a.py\n",
             f"160000 {_head(tree)} 2\tsrc/mixed-b.py\n",
             f"100644 {blob(3)} 3\tsrc/mixed-b.py\n"]
    _done = subprocess.run(["git", "update-index", "--index-info"], cwd=tree,
                           input="".join(info), capture_output=True, text=True)
    assert _done.returncode == 0, _done.stderr
    listing = SCK._files_of_class(tree, _config_of(root), "source", "")
    for stages in sets:
        name = f"src/s{''.join(map(str, stages))}.py"
        rows = _git(tree, "ls-files", "-s", name).splitlines()
        assert [int(row.split("\t")[0].split(" ")[2]) for row in rows] \
            == list(stages), name
        assert listing.count(name) == 1, (name, listing)
    for name, modes in (("src/mixed-a.py", ["100644", "160000"]),
                        ("src/mixed-b.py", ["160000", "100644"])):
        rows = _git(tree, "ls-files", "-s", name).splitlines()
        assert [row[:6] for row in rows] == modes, rows
        assert listing.count(name) == 1, (name, listing)


def test_f_on_line_ends_with_the_green_sentence(tmp_path):
    """ORCH-1178: a flag story whose baseline's tests part holds
    ``{mode exit, -9}`` and whose on-run fails — the F-ON note ends with the
    green gate's sentence, the gate the person is at, never the wave
    gate's."""
    root, _run = world.make_project(tmp_path)
    gate = _gate_of(root, world.worktree_of(root), _head(world.worktree_of(root)),
                    _head(world.worktree_of(root)), suite=_suite_with(2), judge=True)
    gate.set_baseline(_recorded(-9))
    lines = gate.suite()
    assert any(one.startswith("F-ON: tests.test_other.TestOther.test_stranger "
                              "fails with checkout_v2 on")
               for one in lines), lines
    assert any(one.endswith(GREEN_REMEDY) for one in lines), lines
    assert not any(one.endswith(WAVE_REMEDY_END) for one in lines), lines


def test_hub_flags_gate_hands_the_member_to_its_base_tree(tmp_path):
    """ORCH-793, played red first: a member's story that adds a flag
    definitions file, flags on, through the real green gate at a hub — the
    flags row is judged (the job answers, its metrics carry the key), where
    the base crashed the job with the hub's refusal inside it."""
    tmp = Path(tmp_path)
    hub = make_hub(tmp)
    code, out, err = vsdd(hub, "config", "set", "branches.integration", "main",
                          tmp=tmp)
    assert code == 0, (out, err)
    _write_flags(hub)

    from tests.unit.hub_project import admitted_story
    from vsdd.gates import baseline as BL
    from vsdd.gates import gate_ingest
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state import runs as runs_mod
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.commits import flush

    site = SH.site(hub, "")
    ingest_run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle="c-1", repository="api", stories=[],
    )["run"]["id"]
    baseline = gate_ingest.measure(hub, "", ingest_run, repo="api", wait=180)
    assert baseline.get("state") != "pending", baseline
    assert BL.read(hub, "ingest", repo="api") is not None, baseline
    runs_mod.run_end(hub, ingest_run)

    run = admitted_story(hub, tmp, story="S-1.01", repo="api")
    cycle_record = cycle_read(hub, "c-1")
    cycle_record["baseline"] = "ingest"
    cycle_write(hub, cycle_record)
    story_file = hub / ".factory" / "stories" / "E-1" / "S-1.01.md"
    text = story_file.read_text(encoding="utf-8")
    story_file.write_text(text.replace("demo: false",
                                       'demo: false\nflag: "checkout_v2"'),
                          encoding="utf-8")
    flush(hub, "the story's flag key")
    _member_commands(hub)

    tree = hub / ".worktrees" / "S-1.01"
    (tree / "src").mkdir(parents=True, exist_ok=True)
    (tree / "src" / "flagdefs.py").write_text("checkout_v2 = False\n",
                                              encoding="utf-8")
    (tree / "src" / "flagwire.py").write_text(
        "def enabled(key, default=False):\n    return default\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tree), "add", "-A"], check=True,
                   capture_output=True)
    subprocess.run(
        ["git", "-C", str(tree), "-c", "user.email=factory@example.test",
         "-c", "user.name=Factory Test", "commit", "-qm", "the definitions file"],
        check=True, capture_output=True)

    # red first, as the finding's test is played
    code, out, _err = vsdd(hub, "gate", "red", "--story", "S-1.01", "--run", run,
                           "--json", key=caller(hub), tmp=tmp)
    red = json.loads(out)
    assert "the job crashed" not in json.dumps(red), red

    code, out, err = vsdd(hub, "gate", "green", "--story", "S-1.01", "--run", run,
                          "--json", key=caller(hub), tmp=tmp)
    green_result = json.loads(out)
    joined = json.dumps(green_result)
    assert "WorktreeError" not in joined, green_result
    assert "delivery at a hub is not built in this release" not in joined, \
        green_result
    flags = (green_result.get("metrics") or {}).get("flags") or {}
    assert flags.get("key") == "checkout_v2", green_result


def _write_flags(hub):
    """[flags] and [flags.approved] on the hub's factory.toml: the sample's
    table, member paths aside."""
    factory = hub / ".factory" / "factory.toml"
    lines = [
        "",
        "[flags]",
        "enabled = true",
        "key_env = [\"TALLY_SOURCE_KEY\"]",
        "key_patterns = [\"TALLY_[A-Z_]+\"]",
        "override_env = \"TALLY_FLAG_VALUES\"",
        "",
        "[flags.approved]",
        "enabled = true",
        "decision = \"ADR-001\"",
        "source = \"named\"",
        "standard = \"none\"",
        "interface = [\"src/flagwire.py\"]",
        "read_patterns = ['enabled\\(\"(?P<key>[a-z0-9_]+)\"']",
        "bypass_patterns = ['OVERRIDES\\[(?P<key>[a-z0-9_]+)\\]']",
        "test_patterns = ['flag_(?:on|off|default)_(?P<key>[a-z0-9_]+)']",
        "definitions = [\"src/flagdefs.py\"]",
        "definition_patterns = ['(?P<key>[a-z0-9_]+)\\s*=\\s*(?P<value>.+)']",
        "runbook = \"README.md\"",
        "removal = \"human\"",
        "",
    ]
    factory.write_text(factory.read_text(encoding="utf-8")
                       + "\n".join(lines) + "\n", encoding="utf-8")
    from tests.unit import flags_story_project as fs

    fs.write_flag_record(hub, fs.KEY)


def _member_commands(hub):
    """api's [repo.commands] stand-ins: the report files the gates read."""
    lint_cmd = ("echo '{\"runs\":[{\"tool\":{\"driver\":{\"name\":\"Lint\"}},"
                "\"results\":[]}]}' > lint.sarif")
    test_cmd = "echo '<testsuite/>' > report.xml"

    def toml(value: str) -> str:
        return value.replace("\\", "\\\\").replace("\"", "\\\"")

    body = "".join(
        f'{key} = "{toml(value)}"\n'
        for key, value in (
            ("test", test_cmd),
            ("test_report", "junit:report.xml"),
            ("lint", lint_cmd),
            ("lint_report", "sarif:lint.sarif"),
        ))
    factory = hub / ".factory" / "factory.toml"
    text = factory.read_text(encoding="utf-8")
    at = text.index('[[repo]]\nname = "web')
    head_part = text[:at]
    marker = "[repo.commands]\n"
    start = head_part.find(marker)
    if start != -1:
        head_part = head_part[:start]
    factory.write_text(head_part + marker + body + "\n" + text[at:],
                       encoding="utf-8")


#: The unmarked bypass every world of the checkout's listing below lays in
#: a file of the project: a read around the interface the F-INTERFACE row
#: names.
BYPASS = "from flagwire import OVERRIDES\n\ndirect = OVERRIDES[checkout_v2]\n"


def test_a_sha256_repository_lists_the_checkout_like_the_commit(tmp_path, monkeypatch):
    """ORCH-1733, the cell of the object id's length: a row of the
    checkout's listing is read as its mode, its object id and its stage
    parted by single blanks, then its one tab — by no column that the
    40-character id of a SHA-1 repository fixes and by no width of the part
    before the tab. In a SHA-256 repository the id is 64 characters long:
    the listing is the commit's and ``Gate.static`` names an unmarked
    bypass in ``src/run.py``. Where the system's git cannot make a SHA-256
    repository the test says so and is skipped with that reason. Left out
    of the cells: the mode's six characters and the one-digit stage — git
    emits exactly six mode characters and a one-digit stage, so no world
    differs — and the one tab, whose cell the rows of ORCH-1691 hold."""
    import pytest

    probe = tmp_path / "sha256-capacity"
    probe.mkdir()
    done = subprocess.run(
        ["git", "init", "-q", "--object-format=sha256", str(probe)],
        capture_output=True, text=True)
    if done.returncode != 0:
        pytest.skip(f"this git cannot make a SHA-256 repository: {done.stderr}")
    monkeypatch.setenv("GIT_DEFAULT_HASH", "sha256")
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    assert _git(tree, "rev-parse", "--show-object-format") == "sha256"
    world.commit_story(root, {"src/run.py": BYPASS}, "a bypass in a SHA-256 world")
    head, config = _head(tree), _config_of(root)
    listed = SCK._files_of_class(tree, config, "source", "")
    assert "src/run.py" in listed, listed
    assert listed == SCK._files_of_class(tree, config, "source", head)
    lines = _gate_of(root, tree, _git(tree, "rev-parse", "HEAD~1"), head).static()
    assert any("F-INTERFACE: src/run.py:3 reaches around the interface" in one
               for one in lines), lines


def test_name_pairs_a_lossy_key_folds_are_listed_one_by_one(tmp_path):
    """ORCH-1733, the cells of the keys a listing can fold: the case of a
    name, its Unicode form (composed beside decomposed), white space at
    either end of it, and a backslash against a slash — five pairs, each
    of whose files holds an unmarked bypass; every name stands once in the
    checkout's listing, the listing is the commit's, and ``Gate.static``
    names the bypass in each file of a pair. On a file system that cannot
    hold both names of a pair the pair is left out by name, never the test
    whole (the pair that begins with a blank asks for the ``?lead/**`` and
    ``lead/**`` globs the world is given beside ``src/**``). Left out of
    the cells: the trailing slash — git's index never ends a name with
    one, so no fold of it changes a listing. And the byte order of the
    sort is measured by the equality with the commit's listing against
    src/B.py beside src/a.py, whose byte order and case-insensitive order
    differ without a tie, so a sort by the folded name answers an order
    the commit does not hold on every hash seed."""
    from tests.unit._repo import set_keys

    root, _run = world.make_project(tmp_path)
    set_keys(root, "paths",
             source=["tally/**", "tools/**", "src/**", "?lead/**", "lead/**"])
    world._flush(root)
    tree = world.worktree_of(root)
    pairs = [("src/Case.py", "src/case.py"),
             ("src/\u00e9.py", "src/e\u0301.py"),
             ("src/end.py", "src/end.py "),
             (" lead/x.py", "lead/x.py"),
             ("src/a\\b.py", "src/a/b.py"),
             ("src/B.py", "src/a.py")]
    held = []
    for first, second in pairs:
        for name in (first, second):
            (tree / name).parent.mkdir(parents=True, exist_ok=True)
            (tree / name).write_text(BYPASS, encoding="utf-8")
        sides = [{one.name for one in (tree / name).parent.iterdir()}
                 for name in (first, second)]
        if Path(first).name in sides[0] and Path(second).name in sides[1]:
            held.append((first, second))
        else:
            for name in (first, second):
                (tree / name).unlink(missing_ok=True)
    assert held, "the file system folds every pair: no world is left to play"
    world.commit_story(root, {name: BYPASS for pair in held for name in pair},
                       "the name pairs")
    head, config = _head(tree), _config_of(root)
    listed = SCK._files_of_class(tree, config, "source", "")
    for name in (name for pair in held for name in pair):
        assert listed.count(name) == 1, (name, listed)
    assert listed == SCK._files_of_class(tree, config, "source", head)
    lines = _gate_of(root, tree, _git(tree, "rev-parse", "HEAD~1"), head).static()
    for name in (name for pair in held for name in pair):
        assert any(f"F-INTERFACE: {name}:3 reaches around the interface" in one
                   for one in lines), (name, lines)


def test_a_gitlink_in_conflict_with_no_text_stage_is_left_out(tmp_path):
    """ORCH-1733, the cell of the choice among the stages: a path in
    conflict whose stages are a gitlink's alone — the stages 1, 2 and 3,
    and the stages 2 and 3 with no ancestor — has no text entry, and the
    checkout's listing keeps no name for it. No ``Gate.static`` leg plays
    this world: in a gate's process alone would such a tree be measured,
    a gate refusing a tree with uncommitted changes before its scan."""
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    (tree / "src").mkdir(parents=True, exist_ok=True)
    head = _head(tree)
    info = "".join(f"160000 {head} {stage}\tsrc/gl-all\n" for stage in (1, 2, 3))
    info += "".join(f"160000 {head} {stage}\tsrc/gl-23\n" for stage in (2, 3))
    _done = subprocess.run(["git", "update-index", "--index-info"], cwd=tree,
                           input=info, capture_output=True, text=True)
    assert _done.returncode == 0, _done.stderr
    for name, stages in (("src/gl-all", ["1", "2", "3"]), ("src/gl-23", ["2", "3"])):
        rows = _git(tree, "ls-files", "-s", name).splitlines()
        assert [row.split("\t")[0].split(" ")[2] for row in rows] == stages, name
        assert {row.split("\t")[0].split(" ")[0] for row in rows} == {"160000"}
    listed = SCK._files_of_class(tree, _config_of(root), "source", "")
    assert [name for name in ("src/gl-all", "src/gl-23") if name in listed] \
        == [], listed
