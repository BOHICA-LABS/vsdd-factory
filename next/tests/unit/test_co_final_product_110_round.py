"""The round's own proofs (ORCH-953): a doctor test's children are handed a
folder that holds a link to the real uv alone, never the directory the
person's own tools live in, and no play here starts the person's real
``claude`` — not even for its version (D3, fact 4; the machine row's
``claude --version`` through :func:`tests.unit._doctor_support.base_environ`).

The first test shapes its own machine: a folder with a link to the real uv
beside a *refusing* stand-in named ``claude`` that logs every call with
``PYTEST_CURRENT_TEST``, and the doctor run through ``base_environ`` reaches
no claude at all. The stand-in is never the program.
"""

from __future__ import annotations

import json
import os
import shutil
import stat
from pathlib import Path

from tests.unit import _doctor_support as sup

FIXED_VERSION = "2.1.332"


def _refusing_claude(log: Path) -> str:
    """The body of a ``claude`` stand-in that refuses and logs each call."""
    return "\n".join([
        "#!/bin/sh",
        "printf '%s\\n' \"${PYTEST_CURRENT_TEST:-<no current test>}\" >> "
        + repr(str(log)),
        "echo 'refusing stand-in: no real claude in tests' >&2",
        "exit 1",
        "",
    ])


def test_base_environ_hands_children_a_link_to_uv_alone(tmp_path, monkeypatch):
    """On a machine whose installer put the person's claude beside uv, a
    whole doctor run through ``base_environ`` reaches no claude at all
    (ORCH-953's check, and the ask of co-final-product-16's first confirmer
    that is closed with it: a sentinel BEHIND the stand-ins that never
    runs): the test stands in no claude of its own, the helper's folder
    answers a link to uv alone, so the machine row reads ``claude is not on
    PATH`` — whatever answer the doctor found, it found no program — and the
    refusing stand-in beside that link is never run."""
    real_uv = shutil.which("uv")
    assert real_uv, "the real uv must be on the ambient PATH to shape the machine"
    tools = tmp_path / "tools"
    tools.mkdir()
    os.symlink(real_uv, tools / "uv")
    log = tmp_path / "claude-calls.log"
    standin = tools / "claude"
    standin.write_text(_refusing_claude(log), encoding="utf-8")
    standin.chmod(standin.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP
                  | stat.S_IXOTH)

    # the machine's shape: `uv` is found in the folder that also holds
    # claude, and the system's directories follow, as on a real login PATH
    monkeypatch.setenv("PATH",
                       os.pathsep.join([str(tools), "/usr/bin", "/bin"]))
    sup.uv_bin_dir.cache_clear()
    try:
        home = sup.make_home(tmp_path)
        # the absent form (ORCH-1083): the helper's make_home writes a
        # refusing stand-in named claude so no landed doctor test reaches a
        # claude installed in the system's program folders; this test wants
        # claude ABSENT — no program at all — so it removes the stand-in
        (home / "standins" / "claude").unlink()
        # no claude of the test's own: gh alone, the shape of
        # test_doctor_project.py's home fixture — a test that stands in no
        # claude, so the PATH base_environ builds decides what the doctor
        # finds
        sup.standins(home, gh="#!/bin/sh\nexit 1\n")
        current = os.environ.get("PYTEST_CURRENT_TEST", "")
        code, out, err = sup.doctor(None, "doctor", "--json", home=home,
                                    environ={"PYTEST_CURRENT_TEST": current})
        assert code == 0, err + out
        built = json.loads(out)
        row = sup.find_line(built, "machine.claude")
        # no claude sits on the PATH base_environ builds (stand-ins beside
        # gh, the link folder, /usr/bin, /bin): the row says so instead of
        # quoting any program's answer
        assert "claude is not on PATH" in row["summary"], row
        # the helper's folder holds a link to uv and no claude at all
        answered = Path(sup.uv_bin_dir())
        assert sorted(one.name for one in answered.iterdir()) == ["uv"], answered
        # the refusing stand-in beside the uv link: zero calls
        calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        assert calls == [], calls
    finally:
        sup.uv_bin_dir.cache_clear()


def test_the_version_row_prints_the_stand_ins_version(tmp_path):
    """A doctor test that wants the version row stands a claude of its own
    printing a fixed version, and the row prints that version — not the
    machine's, whatever is installed beside uv on the host (ORCH-953)."""
    home = sup.make_home(tmp_path)
    sup.standins(home, claude=f"#!/bin/sh\necho '{FIXED_VERSION} "
                              f"(Claude Code)'\n")
    code, out, err = sup.doctor(None, "doctor", "--json", home=home)
    assert code == 0, err
    row = sup.find_line(json.loads(out), "machine.claude")
    assert FIXED_VERSION in row["summary"], row
    assert "claude is not on PATH" not in row["summary"], row
