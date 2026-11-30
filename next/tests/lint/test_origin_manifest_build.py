"""The workflow manifest as the build's seventh product (plan origin-manifest.md
3.2, tests T9 to T18).

The product is exercised on ``next/``-shaped scratch trees
(:mod:`tests.unit.origin_manifest_tree`); T14 and T15 go through the real
``build()`` and ``main()`` — on the real tree, and in a copy of it — and the
git questions run in repositories the tests commit themselves.
"""

from __future__ import annotations

import errno
import importlib.util
import os
import shutil
import subprocess
import sys
import unittest.mock
from pathlib import Path

from vsdd.hooks import workflow_manifest as wm

from tests.unit.origin_manifest_tree import git, make_tree, repo, unshipped_name

NEXT = Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("vsdd_build_lb", NEXT / "tools" / "build.py")
build_mod = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(build_mod)

PLUGIN = NEXT / "plugins" / "vsdd-factory"
MF_REL = "plugins/vsdd-factory/py/vsdd/hooks/workflow-scripts.toml"
SCRIPTS = {"story": b"export const meta = {\n  name: 'story',\n}\nconst RUN = 1\n",
           "wave": b"export const meta = {\n  name: 'wave',\n}\nconst RUN = 2\n"}


def product(plugin, root, *, check_only=False, environ=None):
    return build_mod.workflow_manifest_product(plugin, root, check_only=check_only,
                                               environ=environ)


def manifest_of(plugin: Path) -> Path:
    return plugin / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"


def tree_rows(plugin: Path) -> dict[str, wm.Entry]:
    """The manifest rows a tree's own shipped scripts ask for.

    An expectation about a tree is rendered from the tree itself: every
    ``*.js`` directly under the plugin's ``workflows/``, read as the build
    reads it — no script named in advance, none left out
    (STACK-origin-manifest-1).
    """
    datas = {name: path.read_bytes() for name, path in wm.script_files(plugin).items()}
    return wm.entries_for(datas)[0]


# ------------------------------------------------------------------ T9 ----


class TestWriteThenCheck:
    def test_write_check_second_write_and_hand_edit(self, tmp_path):
        root, plugin = make_tree(tmp_path, SCRIPTS)
        drifted, problems = product(plugin, root)
        assert problems == []
        assert drifted == [MF_REL]
        entries, _ = wm.entries_for(SCRIPTS)
        assert manifest_of(plugin).read_bytes().decode() == wm.render(entries)

        drifted, problems = product(plugin, root)
        assert (drifted, problems) == ([], [])

        drifted, problems = product(plugin, root, check_only=True)
        assert (drifted, problems) == ([], [])

        manifest_of(plugin).write_text(manifest_of(plugin).read_text() + "\nhand = 1\n")
        drifted, _ = product(plugin, root)
        assert drifted == [MF_REL]
        assert manifest_of(plugin).read_bytes().decode() == wm.render(entries)


# ----------------------------------------------------------------- T10 ----


class TestDriftRows:
    def prepare(self, tmp_path):
        root, plugin = make_tree(tmp_path, SCRIPTS)
        product(plugin, root)
        return root, plugin

    def test_changed_added_removed_and_a_merge(self, tmp_path):
        root, plugin = self.prepare(tmp_path)
        (plugin / "workflows" / "story.js").write_bytes(SCRIPTS["story"] + b"\n")
        drifted, problems = product(plugin, root, check_only=True)
        assert drifted == [MF_REL + " (story: changed)"] and problems == []
        assert manifest_of(plugin).read_bytes() == wm.render(wm.entries_for(SCRIPTS)[0]).encode()

        (plugin / "workflows" / "new.js").write_bytes(b"export const meta = {}\n")
        drifted, _ = product(plugin, root, check_only=True)
        assert drifted == [MF_REL + " (new: added, story: changed)"]

        (plugin / "workflows" / "wave.js").unlink()
        drifted, _ = product(plugin, root, check_only=True)
        assert drifted == [MF_REL + " (new: added, story: changed, wave: removed)"]

        # a merge: the scripts merge while the manifest stays behind
        merged, merged_plugin = make_tree(tmp_path / "m", SCRIPTS)
        product(merged_plugin, merged)
        (merged_plugin / "workflows" / "story.js").write_bytes(SCRIPTS["story"] + b"\n")
        (merged_plugin / "workflows" / "wave.js").write_bytes(SCRIPTS["wave"] + b"\n")
        drifted, _ = product(merged_plugin, merged, check_only=True)
        assert drifted == [MF_REL + " (story: changed, wave: changed)"]
        drifted, _ = product(merged_plugin, merged)
        assert drifted == [MF_REL]  # the build rewrites the manifest

    def test_manifest_absent_garbage_and_no_script(self, tmp_path):
        root, plugin = self.prepare(tmp_path)
        manifest_of(plugin).unlink()
        drifted, problems = product(plugin, root, check_only=True)
        assert drifted == [MF_REL + " (unreadable: missing)"] and problems == []

        root2, plugin2 = self.prepare(tmp_path / "g")
        manifest_of(plugin2).write_bytes(b"\xff\xfe neither toml nor utf8")
        drifted, problems = product(plugin2, root2, check_only=True)
        assert drifted == [MF_REL + " (unreadable: unparseable)"] and problems == []

        root3, plugin3 = make_tree(tmp_path / "e", {})
        drifted, problems = product(plugin3, root3)
        assert problems == [] and drifted == [MF_REL]
        assert manifest_of(plugin3).read_text() == wm.HEADER + "[scripts]\n"
        drifted, problems = product(plugin3, root3, check_only=True)
        assert (drifted, problems) == ([], [])

    def test_check_writes_nothing(self, tmp_path):
        root, plugin = self.prepare(tmp_path)
        (plugin / "workflows" / "story.js").write_bytes(SCRIPTS["story"] + b"\n")
        before = manifest_of(plugin).read_bytes()
        product(plugin, root, check_only=True)
        assert manifest_of(plugin).read_bytes() == before


# ----------------------------------------------------------------- T11 ----


FAULTS = [
    ("not-utf8", {"story": b"\xff"}, "story: not-utf8"),
    ("bom", {"story": b"\xef\xbb\xbfone\n"}, "story: bom"),
    ("carriage-return", {"story": b"one\ntwo\rthree"}, "story: carriage-return (line 2). "),
    ("nul", {"story": b"one\x00two"}, "story: nul"),
    ("directory-script", None, "x: unreadable"),
    ("space", {"my script": b"a\n"}, "bad-name"),
    ("accent", {"caf\xe9": b"a\n"}, "bad-name"),
    ("star", {"a*": b"a\n"}, "bad-name"),
    ("capital", {"Story": b"a\n"}, "bad-name"),
    ("same-bytes", {"story": b"same\n", "wave": b"same\n"}, "story, wave: same-bytes"),
    ("no-workflows-dir", None, "not a directory"),
]


class TestRefusals:
    def test_each_fault_and_its_clean_twin(self, tmp_path):
        for name, scripts, expected in FAULTS:
            work = tmp_path / name
            root, plugin = make_tree(work / "t", {"story": b"ok\n"})
            product(plugin, root)
            before = manifest_of(plugin).read_bytes()
            if name == "directory-script":
                (plugin / "workflows" / "x.js").mkdir()
                # the manifest would be rewritten: an edited story beside the
                # unreadable script must not slip into it (WR-origin-manifest-2)
                (plugin / "workflows" / "story.js").write_bytes(b"edited\n")
            elif name == "no-workflows-dir":
                shutil.rmtree(plugin / "workflows")
            elif name == "same-bytes":
                (plugin / "workflows" / "wave.js").write_bytes(scripts["wave"])
                (plugin / "workflows" / "story.js").write_bytes(scripts["story"])
            else:
                if all(script != "story" for script in scripts):
                    # a case-insensitive file system: Story.js and story.js cannot coexist
                    (plugin / "workflows" / "story.js").unlink()
                for script, data in scripts.items():
                    (plugin / "workflows" / f"{script}.js").write_bytes(data)
            drifted, problems = product(plugin, root)
            assert drifted == [], name
            if expected == "bad-name":
                assert any(one.endswith(": bad-name") for one in problems), (name, problems)
            else:
                assert any(expected in one for one in problems), (name, problems)
            assert manifest_of(plugin).read_bytes() == before, name
            if name == "carriage-return":
                # outside a work tree the remedy keeps the text (WR-origin-manifest-5)
                kept = build_mod.CR_KEEP_FIX.format(path="plugins/vsdd-factory/workflows/story.js")
                assert any(kept in one for one in problems), name
            # without the fault it builds
            twin_root, twin_plugin = make_tree(work / "twin",
                                               {"story": b"ok\n", "wave": b"other\n"})
            twin_drift, twin_problems = product(twin_plugin, twin_root)
            assert twin_problems == [], name
            assert twin_drift == [MF_REL], name

    def test_a_fault_leaves_a_stale_manifest_stale(self, tmp_path):
        root, plugin = make_tree(tmp_path, SCRIPTS)
        product(plugin, root)
        (plugin / "workflows" / "story.js").write_bytes(b"\xff")
        drifted, problems = product(plugin, root)
        assert drifted == []
        assert any("story: not-utf8" in one for one in problems)
        assert manifest_of(plugin).read_bytes() == wm.render(wm.entries_for(SCRIPTS)[0]).encode()


# ----------------------------------------------------------------- T12 ----

STORY_REL = "plugins/vsdd-factory/workflows/story.js"


class TestCrRemedy:
    def test_clone_of_the_checkout_facts(self, tmp_path):
        origin, _origin_plugin = repo(tmp_path / "o", scripts=SCRIPTS, attributes=False)
        clone = tmp_path / "c"
        git(tmp_path, "clone", "-c", "core.autocrlf=true", str(origin), str(clone))
        cloned = clone / "plugins" / "vsdd-factory" / "workflows" / "story.js"
        assert b"\r\n" in cloned.read_bytes()  # converted before the line existed
        (origin / ".gitattributes").write_text("plugins/vsdd-factory/workflows/*.js -text\n")
        git(origin, "add", ".gitattributes")
        git(origin, "commit", "-qm", "attributes")
        git(clone, "pull", "-q")  # the line arrives; the scripts stay converted
        index = clone / ".git" / "index"
        stamp = index.stat().st_mtime - 5  # an index entry two seconds old (4.4 c)
        os.utime(index, (stamp, stamp))
        override = clone / ".git" / "info" / "attributes"
        override.parent.mkdir(parents=True, exist_ok=True)
        override.write_text("*.js text eol=crlf\n")

        clone_plugin = clone / "plugins" / "vsdd-factory"
        drifted, problems = product(clone_plugin, clone, check_only=True)
        assert drifted == []
        refusals = [one for one in problems if "carriage-return" in one]
        assert refusals and "rm " + STORY_REL in refusals[0], refusals
        assert "rm plugins/vsdd-factory/workflows/*.js" not in refusals[0], refusals

        # checkout alone changes nothing while the override stands
        git(clone, "checkout", "--", "plugins/vsdd-factory/workflows/")
        assert b"\r\n" in cloned.read_bytes()
        drifted, problems = product(clone_plugin, clone, check_only=True)
        assert [one for one in problems if "carriage-return" in one]

        # the racily clean state the confirmation measured
        # (WR-origin-manifest-C1-2): the scripts' times ten seconds behind the
        # index's, refreshed while the override stands — checkout alone then
        # keeps leaving the carriage returns in place, and only the rm makes
        # the checkout restore the committed bytes
        old = index.stat().st_mtime - 10
        for script in sorted(clone_plugin.glob("workflows/*.js")):
            os.utime(script, (old, old))
        git(clone, "update-index", "--refresh")

        # the remedies run, one per faulting script: the override goes, each
        # script is deleted and re-checked-out, and the build passes afterwards
        # (WR-origin-manifest-6)
        override.unlink()
        git(clone, "checkout", "--", "plugins/vsdd-factory/workflows/")
        assert b"\r\n" in cloned.read_bytes()
        for refusal in refusals:
            remedy = refusal.split("run: ", 1)[1]
            done = subprocess.run(["sh", "-c", remedy], cwd=clone, capture_output=True,
                                  text=True, timeout=120)
            assert done.returncode == 0, done.stderr
        assert b"\r\n" not in cloned.read_bytes()
        for script in ("story", "wave"):
            bytes_ = (clone / "plugins" / "vsdd-factory" / "workflows" / f"{script}.js")\
                .read_bytes()
            assert b"\r\n" not in bytes_, script
        drifted, problems = product(clone_plugin, clone)
        assert (drifted, problems) == ([MF_REL], [])
        drifted, problems = product(clone_plugin, clone, check_only=True)
        assert (drifted, problems) == ([], [])

    def test_clone_of_the_checkout_facts_when_next_is_a_subdirectory(self, tmp_path):
        # The layout of this repository until cutover: the repository's top
        # level is the parent of next/. The index then speaks of
        # next/plugins/... while the pathspecs are spoken from next/, and the
        # checkout form must survive it (WR-origin-manifest-C2-1).
        origin_next, _ = repo(tmp_path / "o", scripts=SCRIPTS, attributes=False, nested=True)
        top = origin_next.parent
        clone = tmp_path / "c"
        git(tmp_path, "clone", "-c", "core.autocrlf=true", str(top), str(clone))
        next_root = clone / "next"
        clone_plugin = next_root / "plugins" / "vsdd-factory"
        cloned = clone_plugin / "workflows" / "story.js"
        assert b"\r\n" in cloned.read_bytes()  # converted before the line existed
        (origin_next / ".gitattributes").write_text(
            "plugins/vsdd-factory/workflows/*.js -text\n")
        git(top, "add", "-A")
        git(top, "commit", "-qm", "attributes")
        git(clone, "pull", "-q")  # the line arrives; the scripts stay converted
        index = clone / ".git" / "index"
        stamp = index.stat().st_mtime - 5  # an index entry two seconds old (4.4 c)
        os.utime(index, (stamp, stamp))
        override = clone / ".git" / "info" / "attributes"
        override.parent.mkdir(parents=True, exist_ok=True)
        override.write_text("*.js text eol=crlf\n")

        drifted, problems = product(clone_plugin, next_root, check_only=True)
        assert drifted == []
        refusals = [one for one in problems if "carriage-return" in one]
        assert refusals and "rm " + STORY_REL in refusals[0], refusals
        assert "tr -d" not in refusals[0], refusals  # not the remedy that keeps the text
        assert "rm plugins/vsdd-factory/workflows/*.js" not in refusals[0], refusals

        # the remedy is run from next/, as its sentence tells, once the
        # override is gone: the committed bytes are restored
        override.unlink()
        for refusal in refusals:
            remedy = refusal.split("run: ", 1)[1]
            done = subprocess.run(["sh", "-c", remedy], cwd=next_root, capture_output=True,
                                  text=True, timeout=120)
            assert done.returncode == 0, done.stderr
        for script in ("story", "wave"):
            bytes_ = (clone_plugin / "workflows" / f"{script}.js").read_bytes()
            assert b"\r\n" not in bytes_, script
        drifted, problems = product(clone_plugin, next_root)
        assert (drifted, problems) == ([MF_REL], [])
        drifted, problems = product(clone_plugin, next_root, check_only=True)
        assert (drifted, problems) == ([], [])

    def test_a_committed_carriage_return_when_next_is_a_subdirectory(self, tmp_path):
        # The same facts with next/ a subdirectory of the repository: a
        # committed carriage return still names the remedy that keeps the
        # text, whose checkout would restore the fault (WR-origin-manifest-C2-1).
        cr_scripts = {name: data.replace(b"\n", b"\r\n") for name, data in SCRIPTS.items()}
        root, plugin = repo(tmp_path / "c", scripts=cr_scripts, attributes=True, nested=True)
        drifted, problems = product(plugin, root, check_only=True)
        assert drifted == []
        for name in SCRIPTS:
            line = [one for one in problems if one.startswith(f"{name}: carriage-return")]
            assert line, problems
            assert "tr -d" in line[0] and "rm " not in line[0], line

    def test_a_new_or_edited_script_gets_the_remedy_that_keeps_the_text(self, tmp_path):
        root, plugin = repo(tmp_path / "r", scripts=SCRIPTS, attributes=True)
        # tracked but holding an uncommitted edit, and a new untracked script
        # (U3: a workflow unit's own new script) — both converted to CRLF
        (plugin / "workflows" / "story.js").write_bytes(b"edited\r\nstory\n")
        (plugin / "workflows" / "mine.js").write_bytes(b"export const meta = {}\nine\r\n")
        drifted, problems = product(plugin, root)
        assert drifted == []
        for name, kept in (("story", b"edited\nstory\n"),
                           ("mine", b"export const meta = {}\nine\n")):
            line = [one for one in problems if one.startswith(f"{name}: carriage-return")]
            assert line, problems
            assert "rm " not in line[0], line  # never the checkout: it would destroy the text
            remedy = line[0].split("run: ", 1)[1]
            done = subprocess.run(["sh", "-c", remedy], cwd=root, capture_output=True,
                                  text=True, timeout=120)
            assert done.returncode == 0, done.stderr
            assert (plugin / "workflows" / f"{name}.js").read_bytes() == kept, name
        drifted, problems = product(plugin, root)
        assert (drifted, problems) == ([MF_REL], [])

    def test_a_committed_carriage_return_gets_the_remedy_that_keeps_the_text(self, tmp_path):
        # The committed blob itself holds the carriage return: the checkout of
        # the committed bytes would restore them at fault, so the remedy that
        # keeps the text is the one printed, and running it repairs the scripts
        # and the build passes (WR-origin-manifest-C1-1).
        cr_scripts = {name: data.replace(b"\n", b"\r\n") for name, data in SCRIPTS.items()}
        root, plugin = repo(tmp_path / "c", scripts=cr_scripts, attributes=True)
        drifted, problems = product(plugin, root, check_only=True)
        assert drifted == []
        for name in SCRIPTS:
            line = [one for one in problems if one.startswith(f"{name}: carriage-return")]
            assert line, problems
            assert "tr -d" in line[0] and "rm " not in line[0], line
            remedy = line[0].split("run: ", 1)[1]
            done = subprocess.run(["sh", "-c", remedy], cwd=root, capture_output=True,
                                  text=True, timeout=120)
            assert done.returncode == 0, done.stderr
            data = (plugin / "workflows" / f"{name}.js").read_bytes()
            assert b"\r" not in data and data == SCRIPTS[name], name
        drifted, problems = product(plugin, root)
        assert (drifted, problems) == ([MF_REL], [])
        drifted, problems = product(plugin, root, check_only=True)
        assert (drifted, problems) == ([], [])

    def test_a_spaced_names_remedy_quotes_the_path(self, tmp_path):
        # A name with a space rides through the remedy's shell text quoted:
        # unquoted, the redirects split the path and the printed command fails
        # (WR-origin-manifest-C1-1).
        root, plugin = repo(tmp_path / "s", scripts=SCRIPTS, attributes=True)
        spaced = plugin / "workflows" / "my script.js"
        spaced.write_bytes(b"export const meta = {}\ntwo\r\n")
        drifted, problems = product(plugin, root, check_only=True)
        assert drifted == []
        line = [one for one in problems if one.startswith("my script: carriage-return")]
        assert line, problems
        relative = "plugins/vsdd-factory/workflows/my script.js"
        quoted = "'%s'" % relative
        assert quoted in line[0] and relative + " " not in line[0], line
        remedy = line[0].split("run: ", 1)[1]
        done = subprocess.run(["sh", "-c", remedy], cwd=root, capture_output=True,
                              text=True, timeout=120)
        assert done.returncode == 0, done.stderr
        assert spaced.read_bytes() == b"export const meta = {}\ntwo\n"

    def test_check_leaves_the_git_index_alone(self, tmp_path):
        # The remedy's questions about a carriage return run under
        # --no-optional-locks: a --check never takes .git/index.lock nor
        # rewrites the index (WR-origin-manifest-C1-1). The carriage return is
        # committed, so the tree is clean, and the file's mtime is pushed past
        # the index's own: the racily clean entry whose opportunistic refresh
        # rewrites the index under a plain `git status`.
        cr_scripts = {name: data.replace(b"\n", b"\r\n") for name, data in SCRIPTS.items()}
        root, plugin = repo(tmp_path / "i", scripts=cr_scripts, attributes=True)
        story = plugin / "workflows" / "story.js"
        index = root / ".git" / "index"
        stamp = index.stat().st_mtime
        os.utime(story, (stamp + 2, stamp + 2))
        before = index.read_bytes()
        drifted, problems = product(plugin, root, check_only=True)
        assert drifted == []
        assert any("story: carriage-return" in one for one in problems), problems
        assert index.read_bytes() == before


# ----------------------------------------------------------------- T13 ----


class TestAttributeRows:
    def stub_dir(self, tmp_path) -> str:
        holder = tmp_path / "stubs"
        holder.mkdir(exist_ok=True)
        stub = holder / "git"
        stub.write_text("#!/bin/sh\necho 'fatal: some other refusal' >&2\nexit 128\n")
        stub.chmod(0o755)
        return str(holder)

    def committed(self, tmp_path, attributes=True):
        return repo(tmp_path, scripts=SCRIPTS, attributes=attributes)

    def test_unset_in_a_repository(self, tmp_path):
        root, plugin = self.committed(tmp_path / "w")
        drifted, problems = product(plugin, root)
        assert problems == [] and drifted == [MF_REL]
        drifted, problems = product(plugin, root, check_only=True)
        assert (drifted, problems) == ([], [])

    def test_the_line_holds_for_a_directory_with_space_and_accent(self, tmp_path):
        holder = tmp_path / "with space and \xe9"
        holder.mkdir()
        root, plugin = self.committed(holder / "w")
        drifted, problems = product(plugin, root)
        assert problems == [] and drifted == [MF_REL]
        drifted, problems = product(plugin, root, check_only=True)
        assert (drifted, problems) == ([], [])

    def test_no_line_is_unspecified(self, tmp_path):
        root, plugin = self.committed(tmp_path / "w", attributes=False)
        drifted, problems = product(plugin, root)
        assert any("git answers 'unspecified' for the text attribute" in one
                   for one in problems), problems
        assert drifted == [MF_REL]  # the attribute does not stop the writing
        assert manifest_of(plugin).exists()

    def test_set_and_overridden(self, tmp_path):
        root, plugin = self.committed(tmp_path / "w")
        (root / ".gitattributes").write_text("plugins/vsdd-factory/workflows/*.js text\n")
        drifted, problems = product(plugin, root)
        assert any("git answers 'set' for the text attribute" in one for one in problems)
        assert drifted == [MF_REL]

        root2, plugin2 = self.committed(tmp_path / "o")
        info = root2 / ".git" / "info" / "attributes"
        info.parent.mkdir(parents=True, exist_ok=True)
        info.write_text("*.js text eol=crlf\n")
        drifted, problems = product(plugin2, root2)
        assert any("git answers 'set' for the text attribute" in one for one in problems)
        assert drifted == [MF_REL]

    def test_not_a_work_tree_asks_nothing(self, tmp_path):
        root, plugin = make_tree(tmp_path, SCRIPTS)
        drifted, problems = product(plugin, root)
        assert (drifted, problems) == ([MF_REL], [])  # MF absent: drift, no git problem
        drifted, problems = product(plugin, root, check_only=True)
        assert (drifted, problems) == ([], [])

    def test_no_git(self, tmp_path):
        root, plugin = self.committed(tmp_path / "w")
        holder = tmp_path / "empty"
        holder.mkdir()
        drifted, problems = product(plugin, root, check_only=True,
                                    environ={"PATH": str(holder)})
        assert any("git could not answer for the text attribute: there is no git on PATH" in one
                   for one in problems), problems

    def test_another_exit_128_is_not_a_missing_work_tree(self, tmp_path):
        root, plugin = self.committed(tmp_path / "w")
        drifted, problems = product(plugin, root, check_only=True,
                                    environ={"PATH": self.stub_dir(tmp_path)})
        assert any("git could not answer for the text attribute" in one for one in problems)
        assert not any("not a work tree" in one for one in problems)

    # The four branches of the git question the plan's 5.4 (3) names, each
    # stubbed on the test's own PATH (WR-origin-manifest-8).

    def stubbed(self, tmp_path, body: str) -> str:
        holder = tmp_path / "stubs"
        holder.mkdir(exist_ok=True)
        stub = holder / "git"
        stub.write_text("#!/bin/sh\n" + body)
        stub.chmod(0o755)
        return str(holder)

    def prepared(self, tmp_path):
        root, plugin = self.committed(tmp_path / "w")
        drifted, _ = product(plugin, root)  # the manifest is current before the stub runs
        assert drifted == [MF_REL]
        return root, plugin

    def test_an_answer_that_is_not_triples(self, tmp_path):
        root, plugin = self.prepared(tmp_path)
        stubs = self.stubbed(tmp_path, 'case "$*" in *"rev-parse"*) echo true ;; *) '
                                        'printf \'a\\0b\\0c\\0d\\0\' ;; esac\n')
        drifted, problems = product(plugin, root, check_only=True, environ={"PATH": stubs})
        assert drifted == []
        assert any("the answer is not NUL-separated triples" in one for one in problems), problems

    def test_a_false_work_tree_answer_asks_nothing(self, tmp_path):
        root, plugin = self.prepared(tmp_path)
        trace = tmp_path / "trace"
        body = ('echo "$*" >> "$TRACE"\n'
                'case "$*" in *"rev-parse"*) echo false ;; *) echo unexpected >&2; exit 3 ;; esac\n')
        stubs = self.stubbed(tmp_path, body)
        drifted, problems = product(plugin, root, check_only=True,
                                    environ={"PATH": stubs, "TRACE": str(trace)})
        # inside .git or a bare repository nothing is asked and nothing is wrong
        assert (drifted, problems) == ([], []), problems
        asked = trace.read_text()
        assert "rev-parse" in asked
        assert "check-attr" not in asked

    def test_a_partial_answer_names_the_missing_path(self, tmp_path):
        root, plugin = self.prepared(tmp_path)
        stubs = self.stubbed(tmp_path, 'case "$*" in *"rev-parse"*) echo true ;; *) '
                                       'printf \'%s\\0text\\0unset\\0\' '
                                       '\'plugins/vsdd-factory/workflows/story.js\' ;; esac\n')
        drifted, problems = product(plugin, root, check_only=True, environ={"PATH": stubs})
        assert drifted == []
        assert any("no answer for plugins/vsdd-factory/workflows/wave.js" in one
                   for one in problems), problems

    def test_a_timeout_is_a_problem(self, tmp_path, monkeypatch):
        root, plugin = self.prepared(tmp_path)

        def slow(args, **kwargs):
            raise subprocess.TimeoutExpired(cmd=args, timeout=30)

        monkeypatch.setattr(subprocess, "run", slow)
        drifted, problems = product(plugin, root, check_only=True)
        assert drifted == []
        assert any("git did not answer inside 30 s" in one for one in problems), problems


# ----------------------------------------------------------------- T14 ----


class TestRealTree:
    def test_real_tree_builds_clean_and_every_script_is_unset(self):
        drifted, problems = build_mod.build(check_only=True)
        assert drifted == [] and problems == []
        manifest = wm.read(PLUGIN)
        files = wm.script_files(PLUGIN)
        assert set(files) == set(manifest.scripts)
        assert files, "no workflow scripts shipped"
        for name, path in files.items():
            done = subprocess.run(
                ["git", "-C", str(NEXT), "check-attr", "-z", "text", "--",
                 str(path.relative_to(NEXT))],
                capture_output=True, timeout=30, env={**os.environ, "LC_ALL": "C"}, input=b"")
            triple = done.stdout.split(b"\0")
            assert done.returncode == 0, done.stderr
            assert triple[2] == b"unset", (name, triple)


# ----------------------------------------------------------------- T15 ----


def in_sandbox(original: Path, temp: Path) -> Path:
    shutil.copytree(original, temp / "copy",
                    ignore=shutil.ignore_patterns(".venv", "__pycache__", ".pytest_cache",
                                                  ".ruff_cache", "node_modules"))
    return temp / "copy"


class TestPipelineInCopy:
    def test_problem_differs_then_write(self, tmp_path):
        copy_root = in_sandbox(NEXT, tmp_path)
        plugin = copy_root / "plugins" / "vsdd-factory"
        # the script the test edits is a present name read from the copy,
        # never chosen in advance (widen-origin-manifest-r4-C1-1)
        name, path = sorted(wm.script_files(plugin).items())[0]
        original = path.read_bytes()
        path.write_bytes(original + b"\n\xff")  # not UTF-8, at the file's end: the body

        done = subprocess.run([sys.executable, "-B", "tools/build.py", "--check"],
                              cwd=copy_root, capture_output=True, text=True, timeout=300)
        assert done.returncode == 1
        assert f"{name}: not-utf8" in done.stdout
        assert "Traceback" not in done.stderr

        path.write_bytes(original + b"\n// read again, edited in the body\n")
        manifest = copy_root / MF_REL
        before = manifest.read_bytes()
        done = subprocess.run([sys.executable, "-B", "tools/build.py", "--check"],
                              cwd=copy_root, capture_output=True, text=True, timeout=300)
        assert done.returncode == 1
        assert f"{name}: changed" in done.stdout
        assert manifest.read_bytes() == before  # --check writes nothing

        done = subprocess.run([sys.executable, "-B", "tools/build.py"],
                              cwd=copy_root, capture_output=True, text=True, timeout=300)
        assert done.returncode == 0
        # the expectation is the copy's own shipped scripts, the edited script
        # among them, never a dictionary that names one script alone
        # (STACK-origin-manifest-1)
        entries = tree_rows(plugin)
        assert manifest.read_bytes().decode() == wm.render(entries)
        done = subprocess.run([sys.executable, "-B", "tools/build.py", "--check"],
                              cwd=copy_root, capture_output=True, text=True, timeout=300)
        assert done.returncode == 0
        state = wm.script_state(plugin, name, wm.read(plugin))
        assert state == "matches"

    def test_a_second_shipped_script_of_its_own(self, tmp_path):
        # The pipeline also holds a copy that ships a second script of the
        # test's own making: the written manifest holds both rows, its rows
        # are the copy's own scripts, and the checks of the pipeline pass
        # (STACK-origin-manifest-1). Nothing here names what the tree ships;
        # the added script's name is chosen absent from the copy
        # (widen-origin-manifest-r4-C1-1).
        copy_root = in_sandbox(NEXT, tmp_path)
        plugin = copy_root / "plugins" / "vsdd-factory"
        second = unshipped_name(plugin)
        path = plugin / "workflows" / f"{second}.js"
        # the one thing the build asks of a shipped script beside the file
        # itself: a meta object whose closing brace is a line of its own, so
        # the stamped prelude has a place to go
        path.write_bytes(b"export const meta = {\n}\nconst SECOND = 1\n")

        done = subprocess.run([sys.executable, "-B", "tools/build.py"],
                              cwd=copy_root, capture_output=True, text=True, timeout=300)
        assert done.returncode == 0, done.stdout + done.stderr
        names = set(wm.script_files(plugin))
        assert len(names) >= 2  # the copy's own scripts, and the one the test added
        assert second in names
        manifest = wm.read(plugin)
        assert set(manifest.scripts) == names
        assert manifest.scripts[second] == wm.Entry(sha256=wm.digest_of(path.read_bytes()),
                                                    size=path.stat().st_size)

        done = subprocess.run([sys.executable, "-B", "tools/build.py", "--check"],
                              cwd=copy_root, capture_output=True, text=True, timeout=300)
        assert done.returncode == 0, done.stdout + done.stderr
        assert manifest_of(plugin).read_bytes().decode() == wm.render(tree_rows(plugin))


# ----------------------------------------------------------------- T16 ----


class TestInterruptedWrite:
    def test_rename_failing_leaves_both_for_check(self, tmp_path):
        root, plugin = make_tree(tmp_path, SCRIPTS)
        product(plugin, root)
        (plugin / "workflows" / "story.js").write_bytes(SCRIPTS["story"] + b"\n")
        manifest = manifest_of(plugin)
        before = manifest.read_bytes()
        tmp = manifest.parent / build_mod.MANIFEST_TMP
        assert not tmp.exists()

        with unittest.mock.patch.object(os, "replace", side_effect=OSError("interrupted")):
            drifted, problems = product(plugin, root, check_only=False)
        assert problems and "could not be written" in problems[0]
        assert drifted == []
        assert manifest.read_bytes() == before
        assert tmp.exists()

        drifted, problems = product(plugin, root, check_only=True)
        assert drifted == [MF_REL + " (story: changed)"]
        assert any("left by an interrupted build; run tools/build.py" in one
                   for one in problems)

        drifted, problems = product(plugin, root, check_only=False)
        assert (drifted, problems) == ([MF_REL], [])
        assert not tmp.exists()
        drifted, problems = product(plugin, root, check_only=True)
        assert (drifted, problems) == ([], [])

    def test_a_leftover_temporary_file_is_cleared_when_current(self, tmp_path):
        # A build killed before its rename, followed by a revert: --check
        # keeps naming the temporary file, and the write build that repairs
        # nothing else still clears it (WR-origin-manifest-1).
        root, plugin = make_tree(tmp_path, SCRIPTS)
        product(plugin, root)
        tmp = manifest_of(plugin).parent / build_mod.MANIFEST_TMP
        tmp.write_text("left by a killed build\n")
        drifted, problems = product(plugin, root, check_only=True)
        assert drifted == []
        assert any("left by an interrupted build; run tools/build.py" in one for one in problems)
        drifted, problems = product(plugin, root)  # current: the write changes nothing
        assert (drifted, problems) == ([], [])
        assert not tmp.exists()
        drifted, problems = product(plugin, root, check_only=True)
        assert (drifted, problems) == ([], [])


class TestRivalRename:
    def test_a_concurrent_rename_is_accepted(self, tmp_path, monkeypatch):
        root, plugin = make_tree(tmp_path, SCRIPTS)
        product(plugin, root)
        (plugin / "workflows" / "story.js").write_bytes(SCRIPTS["story"] + b"\n")
        entries, _ = wm.entries_for({"story": SCRIPTS["story"] + b"\n",
                                     "wave": SCRIPTS["wave"]})
        wanted = wm.render(entries)
        manifest = manifest_of(plugin)
        real_replace = os.replace

        def rival(src, dst):
            real_replace(src, dst)  # the other build renames the shared temporary file
            raise FileNotFoundError(errno.ENOENT, "no such file")

        monkeypatch.setattr(os, "replace", rival)
        drifted, problems = product(plugin, root)
        assert (drifted, problems) == ([MF_REL], [])
        assert manifest.read_bytes().decode() == wanted
        assert not (manifest.parent / build_mod.MANIFEST_TMP).exists()


# ----------------------------------------------------------------- T17 ----


class TestPolicyApart:
    def test_tables_load_while_read_raises(self, tmp_path):
        # The child loads the plugin's policy tables from its own copy of
        # py/, whose manifest is corrupt: tables() must not read the
        # manifest, in the sound run or in the corrupt one
        # (WR-origin-manifest-7).
        plugin_copy = tmp_path / "plugin"
        plugin_copy.mkdir()
        shutil.copytree(PLUGIN / "py", plugin_copy / "py",
                        ignore=shutil.ignore_patterns("__pycache__"))
        manifest = plugin_copy / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"
        child = (
            "import sys\n"
            "from vsdd.hooks import policy, workflow_manifest as wm\n"
            "policy.tables()\n"
            "try:\n"
            "    wm.read(sys.argv[1])\n"
            "    print('READ-OK')\n"
            "except wm.ManifestUnreadable:\n"
            "    print('READ-RAISED')\n"
        )
        env = dict(os.environ)
        env["PYTHONPATH"] = str(plugin_copy / "py")
        env["PYTHONDONTWRITEBYTECODE"] = "1"

        def run() -> str:
            done = subprocess.run([sys.executable, "-B", "-c", child, str(plugin_copy)],
                                  capture_output=True, text=True, env=env, timeout=120)
            assert done.returncode == 0, done.stderr
            return done.stdout

        entries, _ = wm.entries_for(SCRIPTS)
        manifest.write_bytes(wm.render(entries).encode())
        assert run() == "READ-OK\n"  # the control: the sound copy reads clean
        manifest.write_bytes(b"corrupt [ manifest")
        assert run() == "READ-RAISED\n"


# ----------------------------------------------------------------- T18 ----


class TestAsciiSwitch:
    def test_the_switch_refuses_and_admits(self, tmp_path):
        data = "·—\n".encode()
        root, plugin = make_tree(tmp_path, {"story": data})
        with unittest.mock.patch.object(wm, "ASCII_ONLY", True):
            drifted, problems = product(plugin, root)
            assert drifted == []
            assert any("story: non-ascii" in one for one in problems)
            drifted, problems = product(plugin, root, check_only=True)
            assert any("story: non-ascii" in one for one in problems)
        drifted, problems = product(plugin, root)
        assert problems == [] and drifted == [MF_REL]
        assert manifest_of(plugin).read_bytes() == wm.render(wm.entries_for({"story": data})[0]).encode()


# ------------------------------------------------------- toy and module ----


class TestToys:
    def test_both_toy_faults_are_reported(self, tmp_path):
        # A toy that is no UTF-8 and a toy whose bytes cannot be read (a
        # broken symlink) are both named by the build, neither is stamped
        # (WR-origin-manifest-12).
        copy_root = in_sandbox(NEXT, tmp_path)
        toys = copy_root / "tests" / "workflows" / "toys"
        assert toys.is_dir()
        (toys / "notutf8.js").write_bytes(b"\xff\xfe no text\n")
        os.symlink(toys / "no-such-target.js", toys / "broken.js")
        done = subprocess.run([sys.executable, "-B", "tools/build.py", "--check"],
                              cwd=copy_root, capture_output=True, text=True, timeout=300)
        assert done.returncode == 1
        assert "notutf8.js: not-utf8" in done.stdout, done.stdout
        assert "broken.js: unreadable" in done.stdout, done.stdout
        assert "Traceback" not in done.stderr


class TestModuleNameHome:
    def test_the_product_follows_the_module_names(self, tmp_path, monkeypatch):
        # The product takes the manifest's path from the module's MANIFEST_REL
        # (4.3: one home for each fact, WR-origin-manifest-16).
        root, plugin = make_tree(tmp_path, SCRIPTS)
        monkeypatch.setattr(wm, "MANIFEST_REL", "py/vsdd/hooks/renamed-scripts.toml")
        drifted, problems = product(plugin, root)
        assert (drifted, problems) == (["plugins/vsdd-factory/py/vsdd/hooks/renamed-scripts.toml"],
                                       [])
        entries, _ = wm.entries_for(SCRIPTS)
        renamed = plugin / "py" / "vsdd" / "hooks" / "renamed-scripts.toml"
        assert renamed.read_bytes().decode() == wm.render(entries)
        assert not manifest_of(plugin).exists()
