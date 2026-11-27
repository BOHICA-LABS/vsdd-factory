"""``vsdd new`` and ``catalogue.stamp``: the minted and named paths, the
refusals, the lock and the collisions (tests 27 to 37; 5.2, 5.3, 5.4.1).

The ``locks`` fixture stands the promise functions in for the child process
(see test_catalogue_views); nothing of the stand-in lives in product code.
"""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path

import pytest

from ._repo import make_project
from .test_catalogue_validate import SAMPLES, plant_samples
from vsdd.policy import load as load_policy

PY_DIR = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"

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
    LOCK_STATE.update(done=[], accepted=[], locked=False)
    return LOCK_STATE


def _count(root: Path) -> int:
    return sum(
        1
        for p in (root / ".factory").rglob("*")
        if p.is_file() and "local" not in p.parts
    )


def test_n27_a_full_group_is_refused(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"contract", "subsystem", "domain-spec"})
    code, out, err = vsdd(root, "new", "contract", "2.03", "title=Full", "subsystem=SS-01",
                          "capability=CAP-001", "origin=new")
    assert code == 0, err  # BC-2.03.001 stamps
    # plant the last number the capped sequence can hold: the next is full
    last = root / ".factory/specs/product/contracts/2.03/BC-2.03.999.md"
    last.write_text(SAMPLES["contract"][1].replace("BC-2.03.001", "BC-2.03.999"), encoding="utf-8")
    before = _count(root)
    code, out, err = vsdd(root, "new", "contract", "2.03", "title=Later", "subsystem=SS-01",
                          "capability=CAP-001", "origin=new")
    assert code == 2, (out, err)
    assert "full" in err, err  # the group is named full, not wrapped
    assert _count(root) == before  # nothing was written


def test_n28_new_stamps_working_files(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"subsystem", "domain-spec"})
    code, out, err = vsdd(root, "new", "contract", "2.03", "title=Ingest one",
                          "subsystem=SS-01", "capability=CAP-001", "origin=new")
    assert code == 0, err
    contract_rel = out.strip()
    assert contract_rel == ".factory/specs/product/contracts/2.03/BC-2.03.001.md"
    code, out, err = vsdd(root, "new", "story", "7", "title=Ingest", "cycle=c1",
                          "kind=feature", "priority=P0", "criticality=high",
                          f"contracts={contract_rel.rsplit('/', 1)[-1][:-3]}")
    assert code == 0, err
    story_rel = out.strip()
    assert story_rel == ".factory/stories/E-7/S-7.01.md"
    code, out, err = vsdd(root, "new", "adr", "title=A decision", "subsystems=SS-01")
    assert code == 0 and out.strip().endswith("ADR-001.md"), err
    code, out, err = vsdd(root, "new", "brief", "title=The brief")
    assert code == 0 and out.strip() == ".factory/specs/product/brief.md", err
    code, out, err = vsdd(root, "new", "analysis", "codebase/auth", "title=Auth")
    assert code == 0 and out.strip() == ".factory/analysis/codebase/auth.md", err
    code, out, err = vsdd(root, "new", "toolchain", "--json")
    payload = json.loads(out)
    assert code == 0 and payload["path"] == ".factory/specs/architecture/toolchain.toml", err
    # the reply's id is the file's stem, never the directory's name (a
    # widening finding: one reader of an id from a path, Kind.id_of)
    assert payload["id"] == "toolchain", payload
    # every stamped file passes validate
    code, out, err = vsdd(root, "validate", "--json")
    payload = json.loads(out)
    assert code == 0 and payload["ok"] is True, payload
    # a composition that would not validate is refused: nothing is written
    before = _count(root)
    code, out, err = vsdd(root, "new", "story", "8", "title=Dangling", "cycle=c1",
                          "kind=chore", "priority=P2", "criticality=low",
                          "contracts=BC-9.99.999")
    assert code == 2 and "BC-9.99.999" in err, err
    assert _count(root) == before
    # the paths of new: id, path, created
    code, out, err = vsdd(root, "new", "subsystem", "title=Second", "--json")
    payload = json.loads(out)
    assert payload["kind"] == "subsystem" and payload["id"] == "SS-02"
    assert payload["path"] == ".factory/specs/architecture/SS-02.md"
    assert payload["created"] is True


def test_n29_usage_refused_then_the_remedy_works(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"subsystem", "domain-spec"})
    before = _count(root)
    # required keys missing: one refusal names them all (a widening finding:
    # four refusals for four keys is no remedy)
    code, out, err = vsdd(root, "new", "contract", "2.03")
    assert code == 2, err
    assert "give" in err and "for:" in err, err
    for key in ("title", "subsystem", "capability", "origin"):
        assert key in err, (key, err)
    assert err.count("give") == 1, err
    # a minted kind with no group: the remedy names the group shape, in the
    # plan's wording
    code, out, err = vsdd(root, "new", "contract", "title=No group")
    assert code == 2 and "group" in err and "second word" in err, err
    # an unknown key
    code, out, err = vsdd(root, "new", "subsystem", "title=S", "unknown=1")
    assert code == 2 and "unknown" in err, err
    # id and status come from the mint and the skeleton; the input gives neither
    code, out, err = vsdd(root, "new", "subsystem", "title=S", "id=SS-09")
    assert code == 2 and "id" in err, err
    code, out, err = vsdd(root, "new", "contract", "2.03", "title=T", "subsystem=SS-01",
                          "capability=CAP-001", "origin=new", "status=retired")
    assert code == 2 and "status" in err, err
    # a kind with no frontmatter table takes no keys at all
    code, out, err = vsdd(root, "new", "toolchain", "any=1")
    assert code == 2 and "any" in err, err
    assert _count(root) == before
    # the remedy then works: the same input with the keys given stamps
    code, out, err = vsdd(root, "new", "contract", "2.03", "title=Ingest",
                          "subsystem=SS-01", "capability=CAP-001", "origin=new")
    assert code == 0, err
    assert _count(root) == before + 1


def test_n30_no_skeleton_and_deferred_item(tmp_path):
    root = make_project(tmp_path)
    before = _count(root)
    for kind, row in load_policy("artifacts").items():
        if not isinstance(row, dict) or kind in ("story-kind", "_unknown", "item"):
            continue
        if not row.get("template"):
            code, out, err = vsdd(root, "new", kind)
            assert code == 2, (kind, out, err)
            assert "skeleton" in err, (kind, err)
    # deferred-item names the command that writes one
    code, out, err = vsdd(root, "new", "deferred-item", "title=Later")
    assert code == 2 and "vsdd defer add" in err, err
    # a review report is stamped by the verdicts unit with next_id and its
    # group, not here: refused with or without a group, naming the command,
    # never crashing on a kind with a mint and no id row (a widening finding)
    code, out, err = vsdd(root, "new", "review-report")
    assert code == 2 and "review prepare" in err, err
    code, out, err = vsdd(root, "new", "review-report", "2026-11-25-adversarial")
    assert code == 2 and "review prepare" in err, err
    assert _count(root) == before
    # an unknown kind is refused and names the kinds
    code, out, err = vsdd(root, "new", "nope")
    assert code == 2 and "nope" in err and "contract" in err, err
    assert _count(root) == before


def test_n31_the_specification_lock(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"subsystem", "domain-spec", "contract"})
    # the three specification classes' globs start .factory/specs/
    classes = load_policy("classes")
    for name in ("spec-product", "spec-arch", "spec-ux"):
        globs = classes[name]["globs"]
        assert all(glob.startswith(".factory/specs/") for glob in globs), name
    # unlocked: a contract stamps
    code, out, err = vsdd(root, "new", "contract", "2.03", "title=Ingest",
                          "subsystem=SS-01", "capability=CAP-001", "origin=new")
    assert code == 0, err
    # locked: a contract is refused, the brief is not
    LOCK_STATE["locked"] = True
    before = _count(root)
    code, out, err = vsdd(root, "new", "contract", "2.03", "title=Second",
                          "subsystem=SS-01", "capability=CAP-001", "origin=new")
    assert code == 2, (out, err)
    assert "locked" in err and "amendment" in err, err
    assert _count(root) == before
    code, out, err = vsdd(root, "new", "brief", "title=The brief")
    assert code == 0, err  # the brief apart
    assert _count(root) == before + 1
    # a story is not under .factory/specs/: it stamps
    code, out, err = vsdd(root, "new", "story", "7", "title=S", "cycle=c1",
                          "kind=chore", "priority=P2", "criticality=low",
                          "contracts=BC-2.03.001")
    assert code == 0, err


def test_n32_generated_names_seed_the_second_checker(tmp_path):
    rng = random.Random(20261125)
    alphabet = "abcXYZ0123-_ .*/é Philippe"
    root = make_project(tmp_path)
    plant_samples(root, kinds={"subsystem", "domain-spec"})
    from vsdd.state import artifacts

    checked = 0
    while checked < 300:
        checked += 1
        name_chars = [rng.choice(alphabet) for _ in range(rng.randint(1, 12))]
        name = "".join(name_chars).strip()
        kind = rng.choice(("analysis", "subsystem", "assessment", "toolchain"))
        args = [kind]
        if rng.random() < 0.6:
            args.append(name)
        if rng.random() < 0.7:
            args.append("title=Value")
        if kind == "assessment" and rng.random() < 0.8:
            args.append(f"kind={rng.choice(('verification', 'port', 'impact'))}")
        before = _count(root)
        code, out, err = vsdd(root, "new", *args)
        after = _count(root)
        if code == 0:
            assert after == before + 1, (args, out)
            rel = out.strip()
            assert artifacts.kind_of(rel) == kind, (args, rel)
            path = root / rel
            assert path.is_file()
            # 5.4.1: the resolved path lies under the kind's directory inside
            # the state directory (a widening finding: only .factory was
            # checked, with check_text, and the values were never read back)
            assert path.resolve().is_relative_to((root / ".factory").resolve()), (args, rel)
            kind_row = artifacts.registry().kinds[kind]
            # the kind's directory: the segments of the row's glob before the
            # first wildcard — .factory/specs/architecture/assessments for an
            # assessment, not .factory/specs (a widening finding: the first
            # two segments hid too little)
            base = artifacts._WORD_PLACEHOLDER_RE.sub(
                "*", kind_row.raw_glob.split(",", 1)[0].strip()
            )
            segments = base.split("/")
            directory = []
            for segment in segments:
                if "*" in segment:
                    break
                directory.append(segment)
            if len(directory) == len(segments):
                directory = segments[:-1]  # no wildcard: the last is the file name
            kind_directory = root / "/".join(directory)
            assert path.resolve().is_relative_to(kind_directory.resolve()), (args, rel)
            config = type("C", (), {"data": {}})()
            problems = artifacts.check_paths(root, [rel], config=config, references=root)
            assert problems == [], (args, [(p.code, p.message) for p in problems])
            from vsdd.frontmatter import split as split_frontmatter

            text = path.read_text(encoding="utf-8")
            if text.startswith("---"):  # a toml skeleton is comments
                front, _body = split_frontmatter(text)
                if "title=Value" in args:
                    assert front.get("title") == "Value", (args, front)
                given_kind = next((a[5:] for a in args if a.startswith("kind=")), None)
                if given_kind is not None:
                    assert front.get("kind") == given_kind, (args, front)
        elif code == 1:
            # the unminted file exists: it was not replaced
            assert (root / out.strip()).is_file(), args
        else:
            assert code == 2, (args, out, err)
            assert after == before, args  # refused: nothing written
    # the traversal shapes the grammar refuses, explicitly
    for evil in ("..", ".", "a/../b", "/abs", "a*"):
        code, out, err = vsdd(root, "new", "analysis", evil, "title=T")
        assert code == 2, (evil, out, err)
        assert (root / "auth.md").exists() is False or evil != "..", evil
    # a dotted segment is refused at the base: a dot is not a segment letter
    code, out, err = vsdd(root, "new", "assessment", "port.1", "title=T", "kind=port")
    assert code == 2, (out, err)
    anchored = _count(root)
    # a symlinked directory below .factory that resolves outside the state
    # directory is refused; nothing is written through it (5.4.1)
    outside = tmp_path / "new-outside"
    outside.mkdir()
    scopes = root / ".factory/analysis"
    scopes.mkdir(parents=True, exist_ok=True)
    scope = "escape"
    while (scopes / scope).exists():
        scope += "x"  # a seeded input of the loop above may hold the name
    os.symlink(outside, scopes / scope)
    code, out, err = vsdd(root, "new", "analysis", f"{scope}/auth", "title=T")
    assert code == 2, (out, err)
    assert not (outside / "auth.md").exists()
    # nothing was created through the link at all: the outside directory
    # stays empty (a widening finding: the refusal ran after mkdir, which
    # had already made directories on the far side)
    assert list(outside.iterdir()) == [], list(outside.iterdir())
    # and the same name without the symlink stamps (the refusal is the
    # symlink's, not the name's)
    (scopes / scope).unlink()
    code, out, err = vsdd(root, "new", "analysis", f"{scope}/auth", "title=T")
    assert code == 0, err
    anchored += 1
    # a dangling symlink as a scope segment is refused before anything is
    # created: a clean exit 2, never an internal mkdir error (a widening
    # finding)
    dangle = scopes / "dangle"
    dangle.symlink_to(tmp_path / "nowhere-stamp")
    code, out, err = vsdd(root, "new", "analysis", "dangle/auth", "title=T")
    assert code == 2, (out, err)
    assert "symlink" in err, err
    assert "internal error" not in err, err
    assert not (tmp_path / "nowhere-stamp").exists()  # still nothing outside
    dangle.unlink()
    # the kind's own directory is the symlink: a stamp through it is
    # refused, and the far side stays empty (a widening finding: the escape
    # case above cannot show the leak, because there the symlink is the
    # final parent and mkdir creates nothing beyond it — with mkdir ahead of
    # the checks, this stamp pushed `codebase` through the link before the
    # refusal, leaving it on the far side)
    above = tmp_path / "new-outside-above"
    above.mkdir()
    held = tmp_path / "new-held"
    scopes.rename(held)  # the stamped files of the loop above step aside
    os.symlink(above, scopes)
    code, out, err = vsdd(root, "new", "analysis", "codebase/auth", "title=T")
    assert code == 2, (out, err)
    assert list(above.iterdir()) == [], list(above.iterdir())
    scopes.unlink()  # the symlink goes, the directory comes back
    held.rename(scopes)
    # \d is ASCII: a fullwidth or Arabic-Indic digit is no identifier digit,
    # so a non-ASCII numeral is refused, never stamped into a path (a
    # widening finding)
    for group in ("۷", "۳"):
        code, out, err = vsdd(root, "new", "story", group, "title=T", "cycle=c1",
                              "kind=chore", "priority=P2", "criticality=low")
        assert code == 2, (group, out, err)
    code, out, err = vsdd(root, "new", "contract", "۲.۰3", "title=T", "subsystem=SS-01",
                          "capability=CAP-001", "origin=new")
    assert code == 2, (out, err)
    assert _count(root) == anchored


def test_n33_new_never_replaces(tmp_path):
    root = make_project(tmp_path)
    brief = root / ".factory/specs/product/brief.md"
    brief.parent.mkdir(parents=True, exist_ok=True)
    original = SAMPLES["brief"][1]
    brief.write_text(original, encoding="utf-8")
    before = brief.read_bytes()
    code, out, err = vsdd(root, "new", "brief", "title=The brief")
    assert code == 1, (out, err)
    assert brief.read_bytes() == before  # bytes equal: never replaced


def test_n34_a_busy_lock_is_named(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"subsystem", "domain-spec"})
    (root / ".factory/local").mkdir(parents=True, exist_ok=True)
    holder = subprocess.Popen(
        [
            sys.executable,
            "-B",
            "-c",
            "import fcntl, sys, time\n"
            "path = sys.argv[1]\n"
            "handle = open(path, 'a')\n"
            "fcntl.flock(handle, fcntl.LOCK_EX)\n"
            "print('held', flush=True)\n"
            "time.sleep(30)\n",
            str(root / ".factory/local/flush.lock"),
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert holder.stdout.readline().strip() == "held"
        code, out, err = vsdd(root, "new", "subsystem", "title=While busy")
        assert code == 2, (out, err)
        assert "busy" in err, err
    finally:
        holder.terminate()
        holder.wait(timeout=10)
    code, out, err = vsdd(root, "new", "subsystem", "title=After busy")
    assert code == 0, err  # then stamped


def test_n35_collisions_and_kill_points(tmp_path, monkeypatch):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"domain-spec"})
    from vsdd.state import catalogue

    # a file planted at the minted path: the next number
    planted = root / ".factory/specs/architecture/SS-01.md"
    planted.parent.mkdir(parents=True, exist_ok=True)
    planted.write_text(SAMPLES["subsystem"][1], encoding="utf-8")
    from vsdd.state import decisions

    # the stand-in goes to records-locks (P2): a sentinel `real` takes its
    # place first, and the answering stand-in is set inside a context, so
    # after the context the module holds the sentinel again. A bare
    # assignment and a trailing del would leave the attribute gone, and the
    # closing assertions here would fail (a widening finding).
    real = lambda project: False  # noqa: E731  records-locks' answer here: not locked
    monkeypatch.setattr(decisions, "spec_locked", real, raising=False)
    with monkeypatch.context() as patch:
        patch.setattr(decisions, "spec_locked", lambda project: False, raising=False)
        result = catalogue.stamp(root, "subsystem", values={"title": "Two"}, config=type("C", (), {"data": {}})())
        assert result["id"] == "SS-02" and result["created"] is True
    # the context restored the sentinel: the module's own state is intact
    # for later callers in this process (records-locks' test_state_decisions
    # runs after this file)
    assert decisions.spec_locked is real
    assert decisions.spec_locked(root) is False

    # a raise after 3 (the temporary file): the final path is untouched
    real_link = os.link

    def link_after_3(src, dst, *args, **kwargs):
        raise OSError("killed after 3")

    with monkeypatch.context() as patch:
        patch.setattr(catalogue.os, "link", link_after_3)
        with pytest.raises(OSError):
            catalogue.stamp(root, "subsystem", values={"title": "Three"}, config=type("C", (), {"data": {}})())
    assert not (root / ".factory/specs/architecture/SS-03.md").exists()
    leftovers = list((root / ".factory/local/tmp").glob("*"))
    assert leftovers == []  # step 5 unlinked it
    result = catalogue.stamp(root, "subsystem", values={"title": "Three"}, config=type("C", (), {"data": {}})())
    assert result["id"] == "SS-03"  # then a run stamps

    # a raise after 4 (linked, then the crash): the artifact is whole
    def link_after_4(src, dst, *args, **kwargs):
        real_link(src, dst, *args, **kwargs)
        raise OSError("killed after 4")

    with monkeypatch.context() as patch:
        patch.setattr(catalogue.os, "link", link_after_4)
        with pytest.raises(OSError):
            catalogue.stamp(root, "subsystem", values={"title": "Four"}, config=type("C", (), {"data": {}})())
    assert (root / ".factory/specs/architecture/SS-04.md").exists()
    result = catalogue.stamp(root, "subsystem", values={"title": "Five"}, config=type("C", (), {"data": {}})())
    assert result["id"] == "SS-05"  # the planted link took the number

    # a FileExistsError at the link: a minted kind repeats from 1 and stamps
    calls = {"n": 0}

    def flaky(src, dst, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise FileExistsError(17, "link onto existing")
        return real_link(src, dst, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(catalogue.os, "link", flaky)
        result = catalogue.stamp(root, "subsystem", values={"title": "Six"}, config=type("C", (), {"data": {}})())
    assert result["created"] is True, result  # the retry, not a shrug
    assert result["id"] == "SS-06"


def test_n36_titles_read_back(tmp_path):
    root = make_project(tmp_path)
    plant_samples(root, kinds={"domain-spec"})
    titles = ["Ingest: the whole", "Ingest #1", 'Say "please"', "Café – ACommerce"]
    from vsdd.state import artifacts

    for index, title in enumerate(titles, start=1):
        code, out, err = vsdd(root, "new", "subsystem", f"title={title}", "--json")
        assert code == 0, (title, err)  # every title reads back; none is refused
        rel = json.loads(out)["path"]
        artifact = artifacts.load_artifact(root, rel)
        assert artifact.frontmatter["title"] == title, (title, artifact.frontmatter)
    # a percent-encoded value (the prelude's enc, how a workflow hands a
    # title over) reads back decoded (D7; a widening finding: nothing
    # decoded the values before)
    anchored = _count(root)
    code, out, err = vsdd(root, "new", "subsystem", "title=Ingest%20one%3A%20two", "--json")
    assert code == 0, err
    artifact = artifacts.load_artifact(root, json.loads(out)["path"])
    assert artifact.frontmatter["title"] == "Ingest one: two", artifact.frontmatter
    # a malformed escape is a refusal, and nothing is written
    code, out, err = vsdd(root, "new", "subsystem", "title=%zz")
    assert code == 2 and "%zz" in err, (out, err)
    assert _count(root) == anchored + 1


def test_n37_unmounted_refused(tmp_path):
    root = make_project(tmp_path)
    # initialised but no longer mounted: the mount pointer is gone
    (root / ".factory/.git").rename(root / ".factory/git.unmounted")
    code, out, err = vsdd(root, "new", "subsystem", "title=Nope")
    assert code == 2, err
    assert "mounted" in err, err
    assert not (root / ".factory/specs").exists(), "nothing stamps while unmounted"
