"""Round co-final-product-384, the close-out's last round behind
co-final-product-275: the wall's page made true in the two worlds its own
sentence named, and the damaged marker's ordinary answer.

- ORCH-1844: where the walled spikes folder
  (``.factory/holdout/evaluations/_spikes``) stands and cannot be listed,
  the status's own part answers the wall's word — the object's part judges
  the reader's error by the one home
  (:func:`vsdd.state.status_checks._holdout_place_line`, as the route's part
  does) — and the check's own ``spikes_unreadable`` line says the folder
  once: no answer to a caller the wall does not admit holds ``_spikes``,
  ``evaluations``, ``Errno`` or the project's absolute place, and the
  session briefing is not silent either.
- co-final-product-275-C2-4: where ``.factory/holdout`` is itself a link to
  a folder outside ``.factory``, the boundary's own ``unreadable`` line
  folds when its text holds the interpreter's error (this round's ruling:
  the readable boundary worlds' answers do not move), and ``vsdd validate``
  says that the files under the link are not checked, the path named alone
  — never the interpreter's text, never an absolute place.
- ORCH-1845: a caller marker without a ``session_id`` is read as rule R1's
  own description says — denied, the fold and the ordinary exit — never an
  internal error, in ``vsdd validate``, ``vsdd status`` and ``vsdd gate
  spec`` alike; the one home is
  :func:`vsdd.gates.planlib.reads_holdout` at its one ask of the marker's
  reader.

Every command world runs the real ``bin/vsdd`` (the helpers of the round
co-final-product-78, unedited). Modes taken away are put back in a
``finally``; the tests skip where the process is root. No assertion of a
landed test is touched; this round's tests stand in the round's own file.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from .caller_markers import write as write_marker
from . import survey_plan_project as spp
from .test_co_final_product_78_round import _world, BIN as BIN_REAL, _answer


def tmp_neutral(base) -> Path:
    """A neutral cwd of the calling test's own: a folder under the test's
    own temp folder (pytest's ``tmp_path``), outside every repository — no
    folder of a fixed name under TMPDIR or /tmp, nothing shared by two
    runs, nothing left behind but the test's own tree. The measured cause
    of the place: uv takes the interpreter of a virtual environment it
    finds in the working directory or above it (``next/.venv`` from the
    tree), and the machine's own from a folder with none above it; no cache
    is involved."""
    place = Path(base) / "neutral-cwd"
    place.mkdir(parents=True, exist_ok=True)
    return place

#: The wall and the walled spikes place under it (the ledger's own name,
#: state/spikes.py WALLED_DIR).
HOLDOUT = ".factory/holdout"
WALLED_SPIKES = HOLDOUT + "/evaluations/_spikes"

#: The wall's word the check's own line answers for the place it cannot
#: enter (the landed words of _check_spikes, pinned here since the round's
#: red run).
WALL_PLACES_WORD = (
    "1 place inside the holdout wall cannot be read; the product-owner "
    "runs: vsdd status"
)
WALL_REMEDY = (
    "the product-owner gives the folder read and search permission again, "
    "then runs vsdd status again"
)
FOLDER_REMEDY = (
    "give the folder read and search permission again, then run vsdd "
    "status again"
)

_IMPL = "vsdd-factory:implementer"
_OWNER = "vsdd-factory:product-owner"

_ROOT_SKIP = "the process is root: a folder's mode does not hold"


def real(root, home, *args, key="", cwd_base=None):
    """The landed ``real`` of the round co-final-product-78's file, one ask
    changed for this round's C1-1 work: the subprocess runs from a neutral
    cwd — the folder :func:`tmp_neutral` makes under the calling test's own
    temp folder, given as ``cwd_base`` — so the launcher's uv takes the
    interpreter of a virtual environment it finds in the working directory
    or above it (``next/.venv`` from the tree), and the machine's own
    (3.12.3 here) from a folder with none above it; no cache is involved.
    From the test tree the tree-side next/.venv's 3.14 answers ``False``
    where 3.11 to 3.13 raise — the C1-1 world's whole difference.
    Environment, argv and the answer are the landed helper's own."""
    if cwd_base is None:
        raise ValueError("give the calling test's own temp folder (tmp_path)"
                         " as cwd_base")
    env = {"HOME": str(home), "PATH": os.environ["PATH"],
           "PYTHONDONTWRITEBYTECODE": "1"}
    for name in ("UV_CACHE_DIR", "UV_PYTHON", "LANG", "LC_ALL", "TMPDIR"):
        if os.environ.get(name):
            env[name] = os.environ[name]
    if key:
        env["VSDD_CALLER"] = key
    cwd = str(tmp_neutral(cwd_base))
    done = subprocess.run([str(BIN_REAL), "-C", str(root), *args], env=env,
                          cwd=cwd, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=300)
    return done.returncode, done.stdout, done.stderr


def _skip_if_root() -> None:
    if hasattr(os, "getuid") and os.getuid() == 0:
        pytest.skip(_ROOT_SKIP)


def _inv(root, key, tty=False):
    """A stand-in of the dispatcher's invocation (the landed shape)."""
    return SimpleNamespace(root=root, caller_key=key, stdin_tty=tty)


def _walled_spikes_world(tmp_path):
    """The specification world with the walled spikes place standing and
    its listing refused for real (mode 0). Answers ``(root, home, place)``;
    the caller puts the place's mode back."""
    root, home, _run_id = _world(tmp_path)
    place = root / WALLED_SPIKES
    place.mkdir(parents=True)
    os.chmod(place, 0o000)
    return root, home, place


def test_the_walled_spikes_answer_holds_no_place(tmp_path):
    """ORCH-1844 through the real ``bin/vsdd``: with the walled spikes
    folder standing at mode 0, ``vsdd status --json`` and the plain status
    answer the implementer, the main session and a call with no key and no
    terminal the wall's word alone — no answer holds ``_spikes``,
    ``evaluations``, ``Errno`` or the project's absolute place, and the
    reading is loud (its one line stands) but named once. RED on the base:
    the object's ``unreadable`` line carried the place under the holdout
    with the interpreter's error, beside the check's own line."""
    _skip_if_root()
    root, home, place = _walled_spikes_world(tmp_path)
    try:
        calls = (
            ("implementer", write_marker(root, session_id="sess-384-impl",
                                         agent_type=_IMPL)),
            ("main session", spp.caller_key(root)),
            ("no key", ""),
        )
        for who, key in calls:
            code, out, err = real(root, home, "status", "--json", key=key, cwd_base=tmp_path)
            for word in ("_spikes", "evaluations", "Errno"):
                assert word not in out, (who, word, out, err)
            assert str(root) not in out, (who, out, err)
            data = _answer(out)
            said = [p for p in data["problems"]
                    if p["code"] == "spikes_unreadable"]
            assert len(said) == 1, (who, said, data)
            assert said[0]["text"] == WALL_PLACES_WORD, (who, said, data)
            assert said[0]["fix"] == WALL_REMEDY, (who, said, data)
            # the folder is said once: no other problem carries the reading
            others = [p for p in data["problems"]
                      if p["code"] not in ("spikes_unreadable",)
                      and ("spikes" in p.get("text", "")
                           or "Errno" in p.get("text", "")
                           or "a file inside the holdout cannot be read"
                           in p.get("text", ""))]
            assert others == [], (who, others, data)
            code, out, err = real(root, home, "status", key=key, cwd_base=tmp_path)
            for word in ("_spikes", "evaluations", "Errno"):
                assert word not in out, (who, word, out, err)
            assert str(root) not in out, (who, out, err)
            assert "inside the holdout wall" in out, (who, out, err)

        # the product-owner: the folder named once, project-relative, the
        # remedy that works, and no interpreter's text beside it
        owner = write_marker(root, session_id="sess-384-owner",
                             agent_type=_OWNER)
        code, out, err = real(root, home, "status", "--json", key=owner, cwd_base=tmp_path)
        data = _answer(out)
        said = [p for p in data["problems"] if p["code"] == "spikes_unreadable"]
        assert len(said) == 1, (said, data)
        assert ".factory/holdout/evaluations/_spikes" in said[0]["text"], \
            (said, data)
        assert "[Errno" not in said[0]["text"], (said, data)
        assert str(root) not in said[0]["text"], (said, data)
        assert said[0]["fix"] == FOLDER_REMEDY, (said, data)
        others = [p for p in data["problems"]
                  if p["code"] != "spikes_unreadable"
                  and ("spikes" in p.get("text", "")
                       or "Errno" in p.get("text", ""))]
        assert others == [], (others, data)
    finally:
        os.chmod(place, 0o755)


def test_the_briefing_of_a_walled_session_carries_the_walls_word(tmp_path):
    """R3 of the round: the session briefing renders the object without the
    command's checks, and the main session — a caller the wall does not
    admit — reads it. After the cure it carries no ``_spikes``, no
    ``evaluations``, no ``Errno`` and no absolute place, and it is NOT
    silent about a ledger that cannot be read: the wall's word, with the
    wall's own remedy. RED on the base: the object's part carried the
    interpreter's error."""
    _skip_if_root()
    root, home, place = _walled_spikes_world(tmp_path)
    try:
        from vsdd.state.status_report import briefing

        text = briefing(root, "sess-384-brief", "session")
        for word in ("_spikes", "evaluations", "Errno", str(root)):
            assert word not in text, (word, text)
        # not silent: the wall's word, the one home's refusal line
        assert "a file inside the holdout cannot be read" in text, text
        # the remedy the wall's own line carries (co-final-product-384-C1-2):
        # the reading that works, never the base's ledger remedy
        assert f"Fix: {WALL_REMEDY}" in text, text
        assert "restore the record from git" not in text, text
    finally:
        os.chmod(place, 0o755)


def _linked_holdout_world(tmp_path):
    """The specification world with ``.factory/holdout`` itself a symbolic
    link to a folder outside ``.factory``: the scenario file travels with
    it. Answers ``(root, home, target)``."""
    root, home, _run_id = _world(tmp_path)
    hold = root / HOLDOUT
    target = Path(home) / "outside-holdout"
    target.mkdir()
    for one in list(hold.iterdir()):
        os.replace(one, target / one.name)
    hold.rmdir()
    hold.symlink_to(target)
    return root, home, target


def test_the_linked_holdout_folds_in_the_status(tmp_path):
    """co-final-product-275-C2-4, the status's half, through the real
    ``bin/vsdd``: where the holdout's own folder is a link, its boundary's
    unreadable line folds when its text holds the interpreter's error — the
    walled callers read the wall's word, and no answer holds ``Errno``, an
    absolute place or ``Is a directory``. RED on the base: every caller
    read ``.factory/holdout: unreadable: ... [Errno 21] Is a directory:
    '<absolute>'``."""
    root, home, target = _linked_holdout_world(tmp_path)
    calls = (
        ("implementer", write_marker(root, session_id="sess-384-link-impl",
                                     agent_type=_IMPL)),
        ("main session", spp.caller_key(root)),
        ("no key", ""),
    )
    for who, key in calls:
        code, out, err = real(root, home, "status", "--json", key=key, cwd_base=tmp_path)
        assert code == 0, (who, code, out, err)
        for word in ("Errno", "Is a directory", "cannot be read or decoded"):
            assert word not in out, (who, word, out, err)
        assert str(root) not in out, (who, out, err)
        assert str(target) not in out, (who, out, err)
        # the boundary's line names the path alone, in the clear to every
        # caller (the boundary's own name is no leak)
        data = _answer(out)
        failed = [p for p in data["problems"]
                  if p["code"] == "validate_failed"]
        assert len(failed) == 1, (who, failed, data)
        assert (".factory/holdout: unreadable: .factory/holdout is a link "
                "to a folder; the files under it are not checked"
                ) in failed[0]["text"], (who, failed, data)


def test_the_linked_holdout_is_named_by_validate(tmp_path):
    """co-final-product-275-C2-4, the validate's half, through the real
    ``bin/vsdd``: whole-tree validate says that the files under the link
    are not checked — one line naming the path alone, the interpreter's
    text and an absolute place in neither, to the walled caller and the
    admitted one alike. RED on the base: ``vsdd validate`` exited 0 with
    nothing said."""
    root, home, target = _linked_holdout_world(tmp_path)
    for who, key in (
        ("implementer", write_marker(root, session_id="sess-384-link-vi",
                                     agent_type=_IMPL)),
        ("product-owner", write_marker(root, session_id="sess-384-link-vo",
                                       agent_type=_OWNER)),
    ):
        code, out, err = real(root, home, "validate", "--json", key=key, cwd_base=tmp_path)
        assert code == 0, (who, code, out, err)
        assert "is a link to a folder" in out, (who, out, err)
        assert "the files under it are not checked" in out, (who, out, err)
        for word in ("Errno", "Is a directory", "cannot be read or decoded"):
            assert word not in out, (who, word, out, err)
        assert str(root) not in out, (who, out, err)
        assert str(target) not in out, (who, out, err)
        data = _answer(out)
        said = [p for p in data["problems"] if p["code"] == "holdout_link"]
        assert len(said) == 1, (who, said, data)
        assert said[0]["path"] == HOLDOUT, (who, said, data)


def test_the_readable_boundaries_answer_as_before(tmp_path):
    """This round's ruling, the bound: in the worlds where the holdout's
    own folder and its evaluations folder are readable (mode 444, the kept
    play's eval-dir-444 and holdout-dir-444), the answers do not move — the
    boundary's line folds only where its text holds the interpreter's
    error, and a readable world draws no boundary problem at all. The
    codes and exits compared with the base's answers, measured on 25eb6691
    beside this round's mark through the real ``bin/vsdd`` under the
    launcher's Python 3.12.3 (2026-12-09, co-final-product-384-C1-1 (c)):
    ``status --json`` exit 0 whose validate check's one line — the
    validate_failed fold or the handler's check_failed, world for world as
    the base gives it — names the wall's inside and no place behind it, and
    no ``holdout_link`` anywhere; ``validate --json`` exit 1 with the
    boundary's own ``unreadable`` line alone. Skipped where the process is
    root."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    evaluations = root / HOLDOUT / "evaluations"
    if evaluations.is_dir():
        os.chmod(evaluations, 0o444)
    hold = root / HOLDOUT
    try:
        os.chmod(hold, 0o444)
        impl = write_marker(root, session_id="sess-384-444",
                            agent_type=_IMPL)
        code, out, err = real(root, home, "status", "--json", key=impl, cwd_base=tmp_path)
        assert code == 0, (code, out, err)
        assert "holdout_link" not in out, out
        assert "is a link to a folder" not in out, out
        data = _answer(out)
        # the validate check's answer is one of the two landed forms —
        # validate_failed's fold or the handler's check_failed, whichever
        # the interpreter's own behaviours give — and either way no
        # place behind the wall is named (the base's answers, measured
        # beside the mark: the same two forms, world for world)
        failed = [p for p in data["problems"]
                  if p["code"] in ("validate_failed", "check_failed")]
        assert len(failed) == 1, (data.get("problems"), data)
        # not silent, and never a name behind the wall: the fold's wall's
        # word (validate_failed) or the handler's refusal line
        # (check_failed) — each landed form names the wall's inside, no
        # file's name, no interpreter's text
        assert "inside the holdout" in failed[0]["text"], (failed, data)
        assert "HS-77" not in failed[0]["text"], (failed, data)
        assert str(root) not in failed[0]["text"], (failed, data)
        code, out, err = real(root, home, "validate", "--json", key=impl, cwd_base=tmp_path)
        assert "holdout_link" not in out, out
        assert "is a link to a folder" not in out, out
        data = _answer(out)
        said = [(p["path"], p["code"]) for p in data["problems"]]
        assert said == [(".factory/holdout", "unreadable")], (said, data)
    finally:
        os.chmod(hold, 0o755)
        if evaluations.is_dir():
            os.chmod(evaluations, 0o755)


def _plain_project(tmp_path):
    """One initialized project — real ``init``, one open cycle, a plain
    caller marker of each caller — with no holdout contents of its own:
    the C1-1 worlds build on it. Answers ``(root, home, impl, owner)``."""
    from ._repo import make_project as repo_make
    from .state_fixtures import CYCLE, open_cycle

    home = tmp_path
    root = repo_make(home)
    open_cycle(root, CYCLE)
    (root / HOLDOUT).mkdir(parents=True, exist_ok=True)
    impl = write_marker(root, session_id="sess-384-c1-impl",
                        agent_type=_IMPL)
    owner = write_marker(root, session_id="sess-384-c1-owner",
                         agent_type=_OWNER)
    return root, home, impl, owner


def test_changed_files_keep_the_bases_lines_over_walls(tmp_path):
    """co-final-product-384-C1-1, through the real ``bin/vsdd`` under the
    launcher's Python (3.12.3 here): a changed file behind a state folder
    that can be listed and not entered keeps the base's answer, and the
    handler's own asks cannot raise — ``validate --changed`` never ends in
    the internal error (exit 2) that a ``Path.is_dir`` ask in the OSError
    handler met under 3.11 and 3.12. Answers compared with the base's,
    measured on 25eb6691 beside this round's mark through the real
    ``bin/vsdd`` under the launcher's Python 3.12.3 (2026-12-09): in the
    holdout-dir-444 world the walled file's fold alone (no ``HS-77``, no
    absolute place, no interpreter's text) and the status's own validate
    line — the fold or the handler's check_failed, as the base gives it
    world for world — that names the wall's inside and no place behind it;
    for a state folder outside the wall at 444, and for a real folder that
    reaches the handler (an untracked nested repository), the base's
    unreadable line byte for byte. Skipped where the process is root."""
    _skip_if_root()

    # world a: holdout-dir-444, a changed file directly inside the wall
    root, home, impl, owner = _plain_project(tmp_path / "a")
    hold = root / ".factory" / "holdout"
    (hold / "HS-77.md").write_text(
        "---\nid: HS-77\ntitle: t\n---\n# HS-77\n", encoding="utf-8")
    os.chmod(hold, 0o444)
    try:
        for who, key, wanted in (
                ("implementer", impl, [(".factory/holdout", "holdout_walled")]),
                ("product-owner", owner,
                 [(".factory/holdout/HS-77.md", "unreadable")])):

            code, out, err = real(root, home, "validate", "--changed",
                                  "--json", key=key, cwd_base=tmp_path)
            assert code == 1, (who, code, out, err)
            assert "internal error" not in out, (who, out, err)
            assert "internal error" not in err, (who, out, err)
            data = _answer(out)
            said = [(p["path"], p["code"]) for p in data["problems"]]
            assert said == wanted, (who, said, data)
            if who == "implementer":
                # the walled caller: the fold, no name, no place, no text
                for word in ("HS-77", "Errno", "is a link to a folder"):
                    assert word not in out, (who, word, out, err)
                assert str(root) not in out, (who, out, err)
            else:
                # the admitted caller: the base's unreadable line
                assert data["problems"][0]["message"].startswith(
                    ".factory/holdout/HS-77.md cannot be read or decoded: "
                    "[Errno 13] Permission denied:"), (who, said, data)
                assert "is a link to a folder" not in out, (who, out, err)
        code, out, err = real(root, home, "status", "--json", key=impl, cwd_base=tmp_path)
        assert code == 0, (code, out, err)
        data = _answer(out)
        codes = [p["code"] for p in data["problems"]]
        assert "holdout_link" not in codes, (codes, data)
        # the validate check's answer is one of the two landed forms — the
        # fold in the validate_failed line, or the checks' one handler's
        # check_failed — whichever the interpreter's own behaviours give
        # (3.14 swallows the walled is_file, 3.12 raises it into the
        # handler); either way the walled file's own place is not named
        said = [p for p in data["problems"]
                if p["code"] in ("validate_failed", "check_failed")]
        assert len(said) == 1, (codes, data)
        assert "inside the holdout" in said[0]["text"], (said, data)
        for word in ("HS-77", "Errno"):
            assert word not in said[0]["text"], (said, data)
        assert str(root) not in said[0]["text"], (said, data)
    finally:
        os.chmod(hold, 0o755)

    # world b: a non-holdout state folder at 444 holding a changed file —
    # the base's unreadable line byte for byte, and the status's validate
    # check reads validate_failed, never check_failed
    root, home, impl, owner = _plain_project(tmp_path / "b")
    locked = root / ".factory" / "specs" / "locked"
    locked.mkdir(parents=True)
    (locked / "notes.md").write_text("# notes\n", encoding="utf-8")
    os.chmod(locked, 0o444)
    try:
        for who, key in (("implementer", impl), ("product-owner", owner)):
            code, out, err = real(root, home, "validate", "--changed",
                                  "--json", key=key, cwd_base=tmp_path)
            assert code == 1, (who, code, out, err)
            assert "internal error" not in out, (who, out, err)
            data = _answer(out)
            said = [(p["path"], p["code"]) for p in data["problems"]]
            assert said == [(".factory/specs/locked/notes.md", "unreadable")], \
                (who, said, data)
            message = data["problems"][0]["message"]
            assert message.startswith(
                ".factory/specs/locked/notes.md cannot be read or decoded: "
                "[Errno 13] Permission denied:"), (who, message)
            assert str(root) in message, (who, message)
            assert "is a link to a folder" not in out, (who, out, err)
        for who, key in (("implementer", impl), ("product-owner", owner)):
            code, out, err = real(root, home, "status", "--json", key=key, cwd_base=tmp_path)
            assert code == 0, (who, code, out, err)
            data = _answer(out)
            codes = [p["code"] for p in data["problems"]]
            assert "validate_failed" in codes, (who, codes, data)
            assert "check_failed" not in codes, (who, codes, data)
            said = [p for p in data["problems"]
                    if p["code"] == "validate_failed"]
            assert ".factory/specs/locked/notes.md" in said[0]["text"], \
                (who, said, data)
    finally:
        os.chmod(locked, 0o755)

    # world c: a real folder that reaches the handler — an untracked
    # nested repository keeps the base's Is-a-directory line, never the
    # link's word
    root, home, impl, owner = _plain_project(tmp_path / "c")
    nested = root / ".factory" / "specs" / "nested"
    nested.mkdir(parents=True)
    env = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
           "PATH": os.environ["PATH"]}
    subprocess.run(["git", "init", "-q"], cwd=nested, check=True, env=env,
                   capture_output=True)
    for who, key in (("implementer", impl), ("product-owner", owner)):
        code, out, err = real(root, home, "validate", "--changed", "--json",
                              key=key, cwd_base=tmp_path)
        assert code == 1, (who, code, out, err)
        data = _answer(out)
        said = [(p["path"], p["code"]) for p in data["problems"]]
        assert said == [(".factory/specs/nested", "unreadable")], \
            (who, said, data)
        message = data["problems"][0]["message"]
        assert message.startswith(
            ".factory/specs/nested cannot be read or decoded: [Errno 21] "
            "Is a directory:"), (who, message)
        assert "is a link to a folder" not in out, (who, out, err)


@pytest.mark.origin_refused
def test_a_marker_without_a_session_id_is_denied_not_internal(tmp_path):
    """ORCH-1845 through the real ``bin/vsdd``: where the marker a call
    names has lost its ``session_id`` (a damaged store), ``vsdd validate``,
    ``vsdd status`` and ``vsdd gate spec`` answer the ordinary refusal —
    the caller denied reads the wall's word and the ordinary exits, never
    the internal error. RED on the base: validate and status ended with
    exit 2 and ``internal error: StoreCorrupt ...``. The gate spec row
    asserts the script-origin door's own refusal — ``[origin/unjudged]``,
    exit 2: the origin door refuses a damaged marker before rule R1 is
    asked — and the damaged marker trips the door's recorder, the world's
    own ``origin.refused`` event."""
    root, home, _run_id = _world(tmp_path)
    key = write_marker(root, session_id="sess-385-damaged", agent_type=_IMPL)
    from vsdd.state.callers import calls_dir

    marker_path = calls_dir(root) / f"{key}.json"
    marker = json.loads(marker_path.read_text(encoding="utf-8"))
    marker.pop("session_id", None)
    marker_path.write_text(json.dumps(marker), encoding="utf-8")

    from vsdd.gates.planlib import reads_holdout

    assert reads_holdout(_inv(root, key)) is False

    for argv, code_wanted in (
        (("validate", "--json"), 1),
        (("status", "--json"), 0),
        (("gate", "spec", "--json"), 2),
    ):
        code, out, err = real(root, home, *argv, key=key, cwd_base=tmp_path)
        assert "internal error" not in out, (argv, out, err)
        assert "internal error" not in err, (argv, out, err)
        assert "Traceback" not in err, (argv, out, err)
        assert "a caller marker carries no session_id" not in out, \
            (argv, out, err)
        if code_wanted is not None:
            assert code == code_wanted, (argv, code, out, err)
        if argv[0] == "gate":
            # the script-origin door's own refusal: the origin door refuses
            # a damaged marker before rule R1 is asked
            assert "[origin/unjudged]" in out, (argv, out, err)
    # an ordinary walled caller's shape: validate answers the fold
    code, out, err = real(root, home, "validate", "--json", key=key, cwd_base=tmp_path)
    assert "inside the holdout wall fail their checks" in out, (out, err)
    code, out, err = real(root, home, "status", "--json", key=key, cwd_base=tmp_path)
    assert "HS-77" not in out, (out, err)
    assert str(root) not in out, (out, err)


def test_the_two_blocks_ask_no_raising_path_object():
    """co-final-product-384-C2-1, the rule: the syntax tree of the round's
    two blocks — the OSError handler of ``artifacts.check_paths`` and the
    ``holdout_link`` block of ``cmd_validate._run`` — holds no call of a
    path object's ``is_dir``, ``is_file``, ``exists``, ``is_symlink``,
    ``is_mount``, ``stat``, ``lstat``, ``resolve``, ``readlink``,
    ``samefile``, ``iterdir``, ``glob``, ``rglob``, ``owner`` or ``group``:
    both blocks ask the one home
    :func:`vsdd.state.artifacts.link_to_folder` and :mod:`os.path`'s own
    functions, which cannot raise on any Python. RED on the mark 3287f3e0:
    the holdout_link block held ``boundary.is_symlink() and
    boundary.is_dir()`` — pathlib's ``is_dir`` raises PermissionError under
    3.11 to 3.13 where the link's target cannot be stat'ed, and whole-tree
    validate ended in the internal error where the base answers exit 1
    (measured through the real bin/vsdd, launcher's Python 3.12.3 read from
    the script environment's pyvenv.cfg, 2026-12-09)."""
    import ast
    import inspect

    from vsdd.state import artifacts as artifacts_module
    from vsdd.state import cmd_validate

    banned = {
        "is_dir", "is_file", "exists", "is_symlink", "is_mount", "stat",
        "lstat", "resolve", "readlink", "samefile", "iterdir", "glob",
        "rglob", "owner", "group",
    }

    def dotted(node):
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            base = dotted(node.value)
            return None if base is None else f"{base}.{node.attr}"
        return None

    def bad_calls(nodes):
        found = []
        for node in nodes:
            for sub in ast.walk(node):
                if (isinstance(sub, ast.Call)
                        and isinstance(sub.func, ast.Attribute)
                        and sub.func.attr in banned
                        and dotted(sub.func.value) not in ("os", "os.path")):
                    found.append(f"{dotted(sub.func.value)}.{sub.func.attr}")
        return found

    tree_a = ast.parse(inspect.getsource(artifacts_module))
    checks = [f for f in tree_a.body
              if isinstance(f, ast.FunctionDef) and f.name == "check_paths"]
    assert len(checks) == 1
    handlers = [h for node in ast.walk(checks[0])
                if isinstance(node, ast.Try) for h in node.handlers
                if isinstance(h.type, ast.Name) and h.type.id == "OSError"]
    assert len(handlers) == 1, handlers
    tree_b = ast.parse(inspect.getsource(cmd_validate))
    runs = [f for f in tree_b.body
            if isinstance(f, ast.FunctionDef) and f.name == "_run"]
    assert len(runs) == 1
    blocks = [node for node in ast.walk(runs[0])
              if isinstance(node, ast.If)
              and any(isinstance(one, ast.Constant)
                      and one.value == "holdout_link"
                      for one in ast.walk(node))]
    assert len(blocks) >= 1, "the holdout_link block is gone"
    assert bad_calls([handlers[0]]) == [], bad_calls([handlers[0]])
    assert bad_calls(blocks) == [], bad_calls(blocks)


def _link_with_unreachable_target(tmp_path, dangling: bool):
    """The ORCH-1994 worlds on the plain project: ``.factory/holdout`` a
    symbolic link whose target's parent stands at mode 444, or a link that
    points nowhere. Answers ``(root, home, parts_to_chmod_back)``."""
    root, home, _run_id = _world(tmp_path)
    father = tmp_path / "target-father"
    father.mkdir()
    target = father / "outside-holdout"
    target.mkdir()
    hold = root / HOLDOUT
    for one in list(hold.iterdir()):
        os.replace(one, target / one.name)
    hold.rmdir()
    if dangling:
        hold.symlink_to(father / "nowhere")
        return root, home, []
    hold.symlink_to(target)
    os.chmod(father, 0o444)
    return root, home, [father]


def test_the_unreachable_links_are_warned(tmp_path):
    """ORCH-1994, through the real ``bin/vsdd`` (the launcher's Python
    3.12.3, read from the script environment's pyvenv.cfg, from the neutral
    cwd; measured 2026-12-09 on the exports: base 25eb6691 answers
    whole-tree ``validate --json`` exit 1 with ``.factory cannot be listed
    or entered; the files under it are not checked`` in the world of a link
    whose target cannot be reached, and exit 0 with nothing said for a link
    that points nowhere; the mark 3287f3e0 ends the first in the internal
    error of co-final-product-384-C2-1): whole-tree validate says the
    ``holdout_link`` warning in every link world — the link to a folder
    that can be read keeps its line, a link whose target cannot be read
    says ``.factory/holdout is a link whose target cannot be read; the
    files under it are not checked`` — the exit what the base gives under
    the interpreter that plays, never the internal error, no interpreter's
    text, no absolute place, to every caller. A fresh caller marker for
    every call."""
    _skip_if_root()
    # world A: the link's target cannot be reached (its parent at 444)
    root, home, parts = _link_with_unreachable_target(tmp_path / "dead", False)
    try:
        for who, sess, kind in (("implementer", "sess-384-dead-i", _IMPL),
                                ("product-owner", "sess-384-dead-o", _OWNER),
                                ("no key", "sess-384-dead-n", "")):
            key = "" if who == "no key" else write_marker(
                root, session_id=sess, agent_type=kind)
            code, out, err = real(root, home, "validate", "--json", key=key,
                                  cwd_base=tmp_path)
            assert code in (0, 1), (who, code, out, err)
            assert "internal error" not in out, (who, out, err)
            assert "internal error" not in err, (who, out, err)
            for word in ("Errno", "Traceback"):
                assert word not in out, (who, word, out, err)
            assert str(root) not in out, (who, out, err)
            data = _answer(out)
            said = [p for p in data["problems"]
                    if p["code"] == "holdout_link"]
            assert len(said) == 1, (who, said, data)
            assert said[0]["path"] == HOLDOUT, (who, said, data)
            assert said[0]["message"] == (
                f"{HOLDOUT} is a link whose target cannot be read; the "
                "files under it are not checked"), (who, said, data)
            if code == 1:
                # the base's own whole-tree line stands beside the warning
                assert (".factory cannot be listed or entered; the files "
                        "under it are not checked") in out, (who, out, err)
    finally:
        for part in parts:
            os.chmod(part, 0o755)

    # world B: the link points nowhere — the ordinary exit 0, the warning
    root, home, _parts = _link_with_unreachable_target(tmp_path / "gone", True)
    for who, sess, kind in (("implementer", "sess-384-gone-i", _IMPL),
                            ("product-owner", "sess-384-gone-o", _OWNER),
                            ("no key", "sess-384-gone-n", "")):
        key = "" if who == "no key" else write_marker(
            root, session_id=sess, agent_type=kind)
        code, out, err = real(root, home, "validate", "--json", key=key,
                              cwd_base=tmp_path)
        assert code == 0, (who, code, out, err)
        assert "internal error" not in out, (who, out, err)
        for word in ("Errno", "Traceback"):
            assert word not in out, (who, word, out, err)
        assert str(root) not in out, (who, out, err)
        data = _answer(out)
        said = [p for p in data["problems"] if p["code"] == "holdout_link"]
        assert len(said) == 1, (who, said, data)
        assert said[0]["message"] == (
            f"{HOLDOUT} is a link whose target cannot be read; the "
            "files under it are not checked"), (who, said, data)
