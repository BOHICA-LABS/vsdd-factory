"""The artifact rule and the flag records against each other (promise P13,
wave-2/ORDER.md): the rule places a kind with a ``stem`` cell by the
registry's own id reader, never by ``safe_segment``; ``catalogue.stamp``'s
lock line is ``artifact_lock.write_lock``, and the flag's branch in
``artifact_locked`` stands above it.

First runs on a stack that holds ``artifacts-rule`` and ``flags-core``: the
lock module is the rule's, the flag kind and the states are flags-core's.
Through the real entry points: ``vsdd.state.artifact_lock.write_lock``,
``vsdd.state.decisions.artifact_locked``, ``vsdd.state.catalogue.stamp`` and
``vsdd new`` as the tool ships it.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from ..unit.flags_project import (
    deliver,
    make_project,
    vsdd,
    write_record,
    write_story,
)
from ..hooks.artifacts_rule_support import accept
from vsdd.state import artifact_lock as AL
from vsdd.state import catalogue
from vsdd.state import decisions
from vsdd.state import gitrun  # noqa: F401 - the tool's git errors surface here

TIDY = ".factory/stories/flags/checkout-v2.md"
ENCODED = ".factory/stories/flags/a%2Fb.md"


def _project(tmp_path):
    root = make_project(tmp_path)
    write_story(root, "S-7.03", flag="checkout-v2", flag_change="remove")
    write_story(root, "S-7.04", flag="a/b", flag_change="withdraw")
    write_record(root, "checkout-v2", story="S-7.03")
    write_record(root, "a/b", story="S-7.04")
    return root


class TestP13Placement:
    def test_p13_the_lock_places_a_stem_kind_by_its_id_reader(self, tmp_path):
        """A kind with a ``stem`` cell is placed by ``Kind.id_of``, never by
        ``safe_segment``: an encoded flag stem (``%`` of the key's percent
        form, which no record stem may carry) is placed, and the lock
        answers rather than ``LockUnmeasured``."""
        root = _project(tmp_path)
        assert AL.write_lock(root, ENCODED) is None  # placed, not locked
        assert AL.write_lock(root, TIDY) is None
        # a stem that is not canonical is no path of the kind: the lock says
        # so loudly, naming the file
        import pytest

        from vsdd.state.artifact_lock import LockUnmeasured

        with pytest.raises(LockUnmeasured):
            AL.write_lock(root, ".factory/stories/flags/x%2f.md")

    def test_p13_the_lock_verdict_arrives_through_the_rules_module(
        self, tmp_path
    ):
        root = _project(tmp_path)
        deliver(root, "S-7.04")
        lock = AL.write_lock(root, ENCODED)
        assert lock is not None and lock.kind == "frozen" and lock.artifact == "flag"
        # the same verdict through the rule's read of a frozen path
        assert decisions.artifact_locked(root, ENCODED) is True
        assert decisions.artifact_locked(root, TIDY) is False


class TestP13StampAboveTheLock:
    def test_p13_new_stamps_while_unlocked(self, tmp_path):
        root = _project(tmp_path)
        code, out, err = vsdd(root, "new", "flag", "another-key",
                              "title=x", "type=boolean", "origin=new",
                              "lifetime=temporary")
        assert code == 0, out + err
        assert (root / ".factory/stories/flags/another-key.md").is_file()

    def test_p13_new_stamps_while_the_specification_is_locked(self, tmp_path):
        """The flag record is placed in the stories class: the specification
        lock does not govern it, so the stamp goes through
        ``artifact_lock.write_lock`` and answers no lock. A flag record's
        own lock is its computed ``removed`` state, which
        ``decisions.artifact_locked`` answers."""
        root = _project(tmp_path)
        accept(root)  # the specification set is approved and locked
        code, out, err = vsdd(root, "new", "flag", "another-key",
                              "title=x", "type=boolean", "origin=new",
                              "lifetime=temporary")
        assert code == 0, out + err
        # and the stamp's branch for a frozen flag stands above the lock
        # line: a removed flag record is frozen to every write
        deliver(root, "S-7.03")
        assert decisions.artifact_locked(root, TIDY) is True
        assert AL.write_lock(root, TIDY) is not None


class TestP13CatalogueStamp:
    def test_p13_stamp_reports_the_kind_and_path_of_the_stem(self, tmp_path):
        root = make_project(tmp_path)
        stamped = catalogue.stamp(
            root, "flag", name="checkout-v2",
            values={"title": "x", "type": "boolean", "origin": "new",
                    "lifetime": "temporary"},
            config=type("C", (), {"data": {}})(),
        )
        assert stamped["kind"] == "flag"
        assert stamped["id"] == "checkout-v2"
        assert stamped["path"] == TIDY
        # the stamped record's id reads back through the registry's stem
        from vsdd.state import artifacts as A

        artifact = A.load_artifact(root, TIDY)
        assert artifact.id == "checkout-v2"
        assert A.registry().kinds["flag"].id_of(ENCODED) == "a/b"


class TestP13RealRunner:
    def test_p13_validate_names_the_frozen_flag(self, tmp_path):
        """The rule's row and the lock reach ``vsdd validate``: after the
        removing story is delivered, a change to the frozen record is named
        by ``artifact_frozen``, exit 1."""
        import subprocess as sp

        root = _project(tmp_path)
        deliver(root, "S-7.03")
        (root / TIDY).write_text(
            (root / TIDY).read_text(encoding="utf-8").replace("status: active", "status: dropped"),
            encoding="utf-8",
        )
        py_dir = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"
        env = dict(os.environ, PYTHONPATH=str(py_dir))
        proc = sp.run(
            [sys.executable, "-B", "-c",
             "from vsdd.cli.dispatch import main; import sys; sys.exit(main(sys.argv[1:]))",
             "-C", str(root), "validate", "--json"],
            capture_output=True, text=True, env=env,
        )
        assert proc.returncode == 1, proc.stdout + proc.stderr
        payload = json.loads(proc.stdout)
        codes = {problem["code"] for problem in payload["problems"]}
        assert "artifact_frozen" in codes, payload["problems"]
