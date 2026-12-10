"""The unlistable paths of the spelling helper (finding ORCH-25).

``paths._on_disk`` respells a path below the project root by listing each
directory on the way. A fault of that listing which says only "this path
cannot exist as typed" — a word continuing below a file
(:class:`NotADirectoryError`), the listing of an existing directory chain
whose absolute path is past the system's path limit (:class:`OSError`
``ENAMETOOLONG``; a component past the file-name limit is caught by the
absent rule before any listing), and a word crossing a symlink loop
(``ELOOP``, finding fix-paths-long-C1-3) — is read as absence, the typed
spelling kept, and nothing below it is listed; a guard rule must not
crash on a word. Every other fault — a directory that exists and cannot
be listed (finding WR-walls-write-3) — still surfaces as the runner's
``rule_error``.

Three layers, as the launch entry orders them: the 24 measurements through
the hook runner with the whole registry, as the main session and as
``vsdd-factory:implementer``; the function's own answers, with
``os.listdir`` counted through a patch; and the classes of ten ordinary
paths, carried from the base commit's module as literals so the fix cannot
move a verdict.
"""

from __future__ import annotations

import base64
import errno
import io
import json
import os
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.hooks.test_walls_read_rule import SCENARIO
from vsdd.hooks import main as hook_main
from vsdd.hooks import paths
from vsdd.hooks import webcalls
from vsdd.hooks.model import Ctx
from vsdd.hooks.shell import parse as shell_parse

AGENT = "vsdd-factory:implementer"

#: One component at the file-name limit's neighbourhood: a name of 300
#: characters is over every filesystem's file-name limit.
LONG_COMPONENT = "n" * 300

HEREDOC_LINES = "\n".join(
    "line %02d of the message with detail %s" % (i, "x" * 84) for i in range(14)
)

#: 1.4 kB of prose that names paths, typed as one quoted word.
WORD_WITH_PATHS = ("fix-details-src/lib.rs-and-tests/test_lib.rs-and-docs/design.md-" * 30)[:1400]

#: The same shape with no slash at all.
WORD_PLAIN = ("plain-words-about-the-detail-of-the-message-%s" % ("d" * 8) * 26)[:1400]


def _b64(size: int) -> str:
    return base64.b64encode(bytes(range(256)) * ((size // 256) + 1))[:size].decode()


def _slash_word(total: int) -> str:
    parts = total // 11
    return "/".join(["abcdefghijk"] * parts)[:total]


_MEASUREMENTS = {
    1: ["curl -sS -d '%s' https://example.com/api" % _b64(8192)],
    2: ["curl -sS -d '%s' https://example.com/api" % _b64(1024)],
    3: ["curl -sS -d '%s' https://example.com/api" % "/".join(["abcdefghijklmno"] * 500)],
    4: ["echo '%s'" % _b64(2048)],
    5: [
        "curl -sS -H 'Content-Type: application/json' -d '%s' https://example.com/api"
        % json.dumps({"u": "https://example.com/" + "seg/" * 750})
    ],
    6: [
        "git commit -m '%s'" % WORD_WITH_PATHS,
        "git commit -m '%s'"
        % "\n".join(WORD_WITH_PATHS[i : i + 100] for i in range(0, 1400, 100)),
    ],
    7: ["gh pr create --title t --body '%s'" % WORD_WITH_PATHS],
    8: ["printf '%%s' '%s' > notes.txt" % WORD_WITH_PATHS],
    9: ["git commit -m '%s'" % _slash_word(1100)],
    10: ["echo src/%s/x" % LONG_COMPONENT],
    11: ["echo %s/x" % LONG_COMPONENT],
    12: ["echo src/lib.rs/x"],
    13: ["cat src/lib.rs/x"],
    14: ["git commit -m '%s'" % WORD_WITH_PATHS[:600]],
    15: ["git commit -m '%s'" % _slash_word(900)],
    16: ["git commit -m '%s'" % WORD_PLAIN],
    17: ['git commit -m "$(cat <<\'EOF\'\n%s\nEOF)"' % HEREDOC_LINES],
    18: ['gh pr create --title t --body "$(cat <<\'EOF\'\n%s\nEOF)"' % HEREDOC_LINES],
    19: ["cat > notes.md <<'EOF'\n%s\nEOF" % HEREDOC_LINES],
    20: ['python3 -c "print(\'%s\')"' % WORD_PLAIN],
    21: ["curl -sS -d '%s' https://example.com/api" % ("q" * 300)],
    22: ["curl -sS -d 'x/%s' https://example.com/api" % ("q" * 300)],
    23: ["ls src/lib.rs/"],
    24: ["grep -n foo src/lib.rs/.."],
}


# --- the fixture ----------------------------------------------------------------


def build_project(tmp: Path) -> Path:
    """One factory project of the read-wall tests' shape (the ``make`` of
    tests/hooks/test_walls_read_rule.py), with a test file and a state brief
    beside the source, and a file outside the project."""
    project = helpers.make_project(tmp)
    holdout = project / ".factory" / "holdout"
    holdout.mkdir(parents=True, exist_ok=True)
    (holdout / "HS-001.md").write_text(SCENARIO + "\n", encoding="utf-8")
    (project / "spécs dir").mkdir(exist_ok=True)
    (project / "spécs dir" / "HS 1 é.md").write_text("éarly\n", encoding="utf-8")
    (project / "src").mkdir(exist_ok=True)
    (project / "src" / "lib.rs").write_text("x\n", encoding="utf-8")
    (project / "tests").mkdir(exist_ok=True)
    (project / "tests" / "test_lib.rs").write_text("x\n", encoding="utf-8")
    brief = project / ".factory" / "specs" / "product"
    brief.mkdir(parents=True, exist_ok=True)
    (brief / "brief.md").write_text("b\n", encoding="utf-8")
    (tmp / "outside.txt").write_text("o\n", encoding="utf-8")
    config = 'schema = 1\n[paths]\nsource = ["src/**"]\ntests = ["tests/**"]\n'
    config += "\n[hooks]\nmain_session_wall = true\n"
    (project / ".factory" / "factory.toml").write_text(config, encoding="utf-8")
    git_info = project / ".git" / "info"
    git_info.mkdir(parents=True, exist_ok=True)
    (git_info / "exclude").write_text(".factory/\n", encoding="utf-8")
    return project


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    return build_project(tmp_path_factory.mktemp("orch25"))


def _governing(project):
    """The governing project, the way test_classes.py builds it."""
    payload = helpers.payload("PreToolUse/edit-main.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {"file_path": str(project / "src" / "lib.rs")}
    env = base_env(project)
    return Ctx(payload, env, "gate", str(project)).project


def _fire(project, command, agent):
    """One Bash PreToolUse payload through the hook runner with the whole
    registry, in process: the main session, or the implementer agent."""
    payload = helpers.payload(
        "PreToolUse/bash-main.json" if agent == "main" else "PreToolUse/bash-agent.json"
    )
    payload["cwd"] = str(project)
    payload["session_id"] = "sess_orch25"
    payload["tool_input"] = {"command": command}
    if agent == "main":
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    else:
        payload["agent_type"] = AGENT
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.update(base_env(project))
    env["CLAUDE_PLUGIN_ROOT"] = str(helpers.PLUGIN)
    out, err = io.StringIO(), io.StringIO()
    code = hook_main.run("gate", json.dumps(payload), env, stdout=out, stderr=err)
    return code, out.getvalue(), err.getvalue()


# --- the 24 measurements through the runner -------------------------------------


def _agent_upload(command: str) -> bool:
    """Whether the command is an upload by the rule secrets' own reading —
    the program and the option that make it an upload, read through the
    rule's public reader :func:`vsdd.hooks.webcalls.upload_flag`, the
    reader of the upload verdict ``secrets.py::_upload_block`` (the
    rule's upload rows, X): a ``curl`` or ``wget`` segment whose words
    carry the rule's upload flag. The rule refuses such a call from an
    agent that does not go to the product this run started; the six rows
    it answers true for here are the curl uploads to the outside host
    ``https://example.com/api`` (rows 1, 2, 3, 5, 21 and 22)."""
    for segment in shell_parse(command, "/").segments:
        if not segment.program:
            continue
        name = os.path.basename(segment.program)
        if (
            name in ("curl", "wget")
            and webcalls.upload_flag(name, segment.args) is not None
        ):
            return True
    return False


def _host_call(command: str) -> bool:
    """Whether the command calls the host tool by its own name: rows 7 and
    18 here, the two ``gh pr create`` calls (the ruling on the finding
    WR-rules-bash-14)."""
    return command.startswith("gh pr create")


def _heredoc_message(command: str) -> bool:
    """Whether the command types its text through a here-document inside a
    substitution: rows 17 and 18 here. The rule of the typed text alone
    refuses that spelling whole, whatever caller and configuration stand
    (levelled, tests alone, r3 (T6)); row 19's here-document, an opener of
    the command's own inside the grammar, passes and is the allowed
    spelling beside them."""
    return "\"$(cat <<'EOF'" in command


def _heredoc_message_twin(command: str) -> str:
    """The allowed spelling beside a here-document substitution row: the
    same message typed inside one pair of quotes behind the option that
    carries it (r3 (T6); co-final-product-375-r2-C1-1 (2))."""
    body = command.split("<<'EOF'\n", 1)[1].rsplit("\nEOF)", 1)[0]
    if command.startswith("git commit"):
        return "git commit -m '%s'" % body
    return "gh pr create --title t --body '%s'" % body


@pytest.mark.parametrize("number", sorted(_MEASUREMENTS))
@pytest.mark.parametrize("agent", ["main", AGENT])
def test_measurement_passes(project, number, agent):
    """Every measurement passes the whole registry without a crash of the
    helper — the thirteen that crashed with ``rule_error`` before the fix
    (rows 1 to 13), and the eleven that passed before it and must pass
    after (rows 14 to 24) (finding ORCH-25). The main session's rows answer
    exit 0. Three cells of the two here-document substitution rows — rows
    17 and 18 for both callers but the implementer's row 18 — answer
    the here-document's own refusal, exit 10 with the code
    ``merge-guard/opaque_heredoc`` (levelled, tests alone, r3 (T6)); the
    implementer's row 18 keeps its landed answer beside the here-document's
    own: the host-tool call it is is refused with
    ``bash-git/family_not_granted`` too, and both codes print. Each
    here-document cell's allowed twin — the same message typed inside one
    pair of quotes behind the option that carries it — is asserted beside
    it, the rule's own answer for the allowed spelling
    (co-final-product-375-r2-C1-1 (1), (2)). The
    implementer's upload rows — the six curl uploads to the
    outside host, rows 1, 2, 3, 5, 21 and 22, told apart by
    :func:`_agent_upload` — answer the rule secrets' own refusal, exit 10
    with the code ``secrets/upload_blocked`` and nothing else: the rule's
    design for an agent, not a crash of the helper (finding
    STACK-rules-secrets-2). The implementer's two host-tool rows — rows 7
    and 18, the ``gh pr create`` calls — answer the rule bash-git's own
    refusal, exit 10 with the code ``bash-git/family_not_granted`` and
    nothing else: an agent is not granted the family of a host-tool call,
    the rule's design for an agent, not a crash of the helper (the ruling
    on the finding WR-rules-bash-14, by the precedent of this test's upload
    rows). Every other implementer row answers exit 0. Of every row a
    ``rule_error``, a ``runner_timeout`` or a traceback is refused."""
    for command in _MEASUREMENTS[number]:
        code, _out, err = _fire(project, command, agent)
        if _heredoc_message(command):
            assert code == 10, "%s\n%s" % (command, err)
            assert "merge-guard/opaque_heredoc" in err, \
                "%s\n%s" % (command, err)
            if agent == AGENT and _host_call(command):
                assert "bash-git/family_not_granted" in err, \
                    "%s\n%s" % (command, err)
            twin = _heredoc_message_twin(command)
            twin_code, _out, twin_err = _fire(project, twin, agent)
            if agent == AGENT and _host_call(twin):
                assert twin_code == 10, "%s\n%s" % (twin, twin_err)
                assert "bash-git/family_not_granted" in twin_err, \
                    "%s\n%s" % (twin, twin_err)
            else:
                assert twin_code == 0, "%s\n%s" % (twin, twin_err)
        elif agent == AGENT and _agent_upload(command):
            assert code == 10, "%s\n%s" % (command, err)
            assert "secrets/upload_blocked" in err, "%s\n%s" % (command, err)
        elif agent == AGENT and _host_call(command):
            assert code == 10, "%s\n%s" % (command, err)
            assert "bash-git/family_not_granted" in err, "%s\n%s" % (command, err)
        else:
            assert code == 0, "%s\n%s" % (command, err)
        assert "rule_error" not in err, err
        assert "runner_timeout" not in err, err
        assert "Traceback" not in err, err


@pytest.mark.parametrize("agent", ["main", AGENT])
def test_symlink_loop_through_the_runner(project, agent):
    """A word below a symlink loop (``loop -> loop``) is not a crash:
    ``cat loop/x`` exits 0 through the whole registry with no
    ``rule_error``, as the classes of the path give (finding
    fix-paths-long-C1-3; its break, ``ELOOP`` raised again, fails this
    test and the direct one)."""
    loop = project / "loop"
    if not loop.is_symlink():
        loop.symlink_to("loop")
    code, _out, err = _fire(project, "cat loop/x", agent)
    assert code == 0, err
    assert "rule_error" not in err, err


# --- the function's own answers --------------------------------------------------


def test_missing_directory_keeps_typed_and_stops_listing(monkeypatch, tmp_path):
    """A path below a missing directory keeps its typed spelling, and
    ``listdir`` is called for no directory below the missing one — not for
    the missing one either: a path that does not exist is never handed to
    ``os.listdir`` (finding ORCH-25, fix (a))."""
    root = tmp_path / "factory-project"
    (root / "src").mkdir(parents=True)

    calls = []
    real = os.listdir

    def spy(path):
        calls.append(Path(path))
        return real(path)

    monkeypatch.setattr(paths.os, "listdir", spy)
    listing: dict = {}
    out = paths._on_disk(root / "missing" / "a" / "b.md", root, listing)
    assert out == root / "missing" / "a" / "b.md"
    assert calls == [root], calls


def test_below_a_file_keeps_typed(monkeypatch, tmp_path):
    """A word that continues below a file (``src/lib.rs/x``) is not a crash:
    the file's listing fault reads as absence and the tail keeps its typed
    spelling (finding ORCH-25, fix (b); measurement 12)."""
    root = tmp_path / "factory-project"
    (root / "src").mkdir(parents=True)
    (root / "src" / "lib.rs").write_text("x\n", encoding="utf-8")

    calls = []
    real = os.listdir

    def spy(path):
        calls.append(Path(path))
        return real(path)

    monkeypatch.setattr(paths.os, "listdir", spy)
    listing: dict = {}
    out = paths._on_disk(root / "src" / "lib.rs" / "x", root, listing)
    assert out == root / "src" / "lib.rs" / "x"
    assert calls == [root, root / "src", root / "src" / "lib.rs"], calls


def test_long_words_return_without_fault(tmp_path):
    """A word of 8 kB — one component, and 500 components — returns the
    typed spelling without a fault, though the joined path is past every
    system limit (finding ORCH-25, fix (b); measurements 1 and 3)."""
    root = tmp_path / "factory-project"
    root.mkdir()
    listing: dict = {}
    single = paths._on_disk(root / ("w" * 8192), root, listing)
    assert single == root / ("w" * 8192)
    parts = root.joinpath(*["abcdefghijklmno"] * 500)
    multi = paths._on_disk(parts, root, listing)
    assert multi == parts


def test_case_variant_respelling_unchanged(tmp_path):
    """The respelling of an existing path through a case variant is what it
    was: one form, spelled as the disk spells it (finding ORCH-25; the rows
    of test_classes.py::test_case_variant)."""
    project = build_project(tmp_path)
    if not paths._folds(project):
        pytest.skip("this filesystem does not fold case")
    governing = _governing(project)
    forms = paths.forms_of(project / "SRC" / "LIB.RS", governing)
    assert [form.path for form in forms] == [project / "src" / "lib.rs"], [
        (str(form.path), form.classes) for form in forms
    ]
    assert forms[0].classes == ("source", "project")
    state = paths.forms_of(project / ".FACTORY" / "factory.toml", governing)
    assert [form.path for form in state] == [project / ".factory" / "factory.toml"]
    assert state[0].classes == ("config",)


def test_calls_stop_after_a_file_listing(monkeypatch, tmp_path):
    """``src/lib.rs/x/y``: the listing faults at the file and the tail past
    it keeps its typed spelling — and ``listdir`` is called for exactly the
    three directories of the existing prefix, for nothing below the file
    (finding ORCH-25; the confirm's call-count row, whose break, the stop
    of ``if names:`` deleted, lists below the file once more)."""
    root = tmp_path / "factory-project"
    (root / "src").mkdir(parents=True)
    (root / "src" / "lib.rs").write_text("x\n", encoding="utf-8")

    calls = []
    real = os.listdir

    def spy(path):
        calls.append(Path(path))
        return real(path)

    monkeypatch.setattr(paths.os, "listdir", spy)
    listing: dict = {}
    out = paths._on_disk(root / "src" / "lib.rs" / "x" / "y", root, listing)
    assert out == root / "src" / "lib.rs" / "x" / "y"
    assert calls == [root, root / "src", root / "src" / "lib.rs"], calls


def test_calls_stop_after_an_empty_listing(monkeypatch, tmp_path):
    """``empty/a/b`` below an existing empty directory: the empty listing
    stops the walk, the tail keeps its typed spelling, and ``listdir`` is
    called for no directory below the empty one (finding ORCH-25, fix (a);
    the confirm's call-count row)."""
    root = tmp_path / "factory-project"
    (root / "empty").mkdir(parents=True)

    calls = []
    real = os.listdir

    def spy(path):
        calls.append(Path(path))
        return real(path)

    monkeypatch.setattr(paths.os, "listdir", spy)
    listing: dict = {}
    out = paths._on_disk(root / "empty" / "a" / "b", root, listing)
    assert out == root / "empty" / "a" / "b"
    assert calls == [root, root / "empty"], calls


def test_existing_chain_past_the_path_limit(tmp_path):
    """A directory chain that exists on disk but whose absolute path is past
    the system's own path limit — built component by component with
    ``os.mkdir(name, dir_fd=...)``, which no limit holds — is respelled as
    typed: the ``ENAMETOOLONG`` of listing it reads as absence, not a
    crash (finding ORCH-25, fix (b)). Such a chain is the only thing that
    reaches the arm now: a component past the file-name limit is caught by
    the absent rule before any listing."""
    root = tmp_path / "factory-project"
    root.mkdir()
    limit = os.pathconf(str(root), "PC_PATH_MAX")
    chain = root
    fd = os.open(root, os.O_RDONLY)
    try:
        for _ in range(100):
            if len(str(chain)) > limit:
                break
            os.mkdir("d" * 200, dir_fd=fd)
            chain = chain / ("d" * 200)
            deeper = os.open("d" * 200, os.O_RDONLY, dir_fd=fd)
            os.close(fd)
            fd = deeper
    finally:
        os.close(fd)
    assert len(str(chain)) > limit, "the chain built here is under the limit"
    listing: dict = {}
    out = paths._on_disk(chain / "X", root, listing)
    assert out == chain / "X"


def test_enametoolong_listing_reads_as_absence(monkeypatch, tmp_path):
    """The same arm where the fault is certain, wherever the test runs: a
    listing that answers ``ENAMETOOLONG`` past a marked length reads as
    absence, and the tail keeps its typed spelling (finding ORCH-25,
    fix (b))."""
    root = tmp_path / "factory-project"
    (root / "src").mkdir(parents=True)
    (root / "src" / "deep").mkdir()
    threshold = len(str(root / "src"))
    real = os.listdir

    def limited(path):
        if len(str(path)) > threshold:
            raise OSError(errno.ENAMETOOLONG, os.strerror(errno.ENAMETOOLONG))
        return real(path)

    monkeypatch.setattr(paths.os, "listdir", limited)
    listing: dict = {}
    out = paths._on_disk(root / "src" / "deep" / "leaf.txt", root, listing)
    assert out == root / "src" / "deep" / "leaf.txt"


def test_symlink_loop_direct(tmp_path):
    """The direct call: ``loop -> loop`` lists with ``ELOOP``, which reads
    as absence — the typed spelling stands (finding fix-paths-long-C1-3;
    its break, ``ELOOP`` raised again, fails this test and the runner
    one)."""
    root = tmp_path / "factory-project"
    root.mkdir()
    (root / "loop").symlink_to("loop")
    listing: dict = {}
    out = paths._on_disk(root / "loop" / "x", root, listing)
    assert out == root / "loop" / "x"


# --- the classes do not move ------------------------------------------------------


def test_classes_do_not_move(project, monkeypatch):
    """Ten ordinary paths of the scratch project, as typed and — where the
    filesystem folds case — through a case variant, keep the classes the
    base commit's module gave: computed against c9a2e8c7 in a scratch clone
    and written here as literals (finding ORCH-25, test (3)). The
    case-variant rows stand under ``paths._folds`` as
    test_classes.py::test_case_variant guards them (finding
    fix-paths-long-C1-1): on a case-sensitive volume a variant spelling
    names nothing, and its rows hold only where the filesystem folds."""
    governing = _governing(project)
    scratch = project.parent
    rows = [
        (project / "src" / "lib.rs", ("source", "project")),
        (project / "tests" / "test_lib.rs", ("tests", "project")),
        (
            project / ".factory" / "specs" / "product" / "brief.md",
            ("brief", "spec-product"),
        ),
        (scratch / "outside.txt", ("unclassified", "tmp")),
        (scratch / "OUTSIDE.TXT", ("unclassified", "tmp")),
        (project / "brand new dir" / "note.md", ("unclassified", "project")),
    ]
    if paths._folds(project):
        rows += [
            (project / "SRC" / "LIB.RS", ("source", "project")),
            (project / "TESTS" / "TEST_LIB.RS", ("tests", "project")),
            (
                project / ".FACTORY" / "SPECS" / "PRODUCT" / "BRIEF.MD",
                ("brief", "spec-product"),
            ),
            (project / "BRAND NEW DIR" / "NOTE.MD", ("unclassified", "project")),
        ]
    for path, expected in rows:
        assert paths.classes_of(path, governing) == expected, path

    # The twin, where nothing folds: the case variants keep the typed
    # spelling and are unclassified product paths.
    monkeypatch.setattr(paths, "_folds", lambda root: False)
    twin = [
        (project / "SRC" / "LIB.RS", ("unclassified", "project")),
        (project / "TESTS" / "TEST_LIB.RS", ("unclassified", "project")),
        (
            project / ".FACTORY" / "SPECS" / "PRODUCT" / "BRIEF.MD",
            ("unclassified", "project"),
        ),
        (scratch / "OUTSIDE.TXT", ("unclassified", "tmp")),
        (project / "BRAND NEW DIR" / "NOTE.MD", ("unclassified", "project")),
    ]
    for path, expected in twin:
        assert paths.classes_of(path, governing) == expected, path
