"""ORCH-131 and the rider ORCH-200: ``vsdd path`` for a name that is no
identifier refuses in words that end a guess at once, and the refusal of a
closed-set frontmatter value names the words allowed.

The names are the architect's of the measured run (the greenfield spec run
rehearse-g-r2-h, step architecture, attempt 1, 2026-12-03): thirty-nine
``path`` probes, every one the name of a kind without an identifier, each
answered by the old four words. SS-01 and a contract's identifier stand for
the answers that keep their own words; the closed-set refusal is held on
the measured case, a verification property whose ``method`` carries a
sentence."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

from tests.unit._repo import make_project
from vsdd.cli import dispatch
from vsdd.config import loads
from vsdd.state import artifacts

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
BIN_VSDD = PLUGIN / "bin" / "vsdd"

#: A selection of the names the architect tried that are no identifier of
#: any artifact kind or item (the run's full probe list is in the finding).
GUESSED = (
    "architecture-overview", "OV-001", "MM-001", "TOOLCHAIN",
    "modules.toml", "toolchain.toml",
)

#: The new words of the refusal, one sentence a person can read in a
#: terminal: what the name is not, which kinds have identifiers, and where
#: a file of a kind without one goes instead.
NO_IDENTIFIER_WORDS = "is no identifier of an artifact kind or of an item"
PLACEMENT_WORDS = "under the directory the task gives"

VP_REL = ".factory/specs/architecture/properties/VP-001.md"


def _path_json(root, ident):
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "path", ident, "--json"],
                         stdout=out, stderr=err, stdin_tty=True)
    return code, json.loads(out.getvalue())


def test_a_name_that_is_no_identifier_says_so_and_names_the_kinds(tmp_path):
    root = make_project(tmp_path / "p1")
    for name in GUESSED:
        code, payload = _path_json(root, name)
        assert (code, payload["ok"]) == (1, False), name
        # the shape keeps its keys, key for key, with the one key added
        assert payload["id"] == name
        assert (payload["kind"], payload["path"], payload["exists"]) == ("", "", False)
        detail = payload["detail"]
        assert NO_IDENTIFIER_WORDS in detail, detail
        assert PLACEMENT_WORDS in detail, detail
        assert "vsdd path is not asked for it" in detail, detail
        # the answer names the kinds whose identifier answers, read from the
        # registry (the walk holds by name that it is not empty, and holds
        # two kinds the run's probes concerned; the walk's own emptiness is
        # the placement lint's to catch)
        assert "subsystem" in detail and "contract" in detail, detail


def test_through_the_trees_own_vsdd_as_an_agents_bash_call(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    root = make_project(tmp_path / "p2")
    path_parts = ["/usr/local/bin", "/usr/bin", "/bin"]
    for tool in (shutil.which("uv"), sys.executable):
        if tool and str(Path(tool).parent) not in path_parts:
            path_parts.insert(0, str(Path(tool).parent))
    env = {"PATH": ":".join(path_parts), "HOME": str(home),
           "XDG_CACHE_HOME": str(home)}
    for name in GUESSED:
        proc = subprocess.run(
            [str(BIN_VSDD), "-C", str(root), "path", name, "--json"],
            capture_output=True, text=True, env=dict(env),
            stdin=subprocess.DEVNULL,
        )
        assert proc.returncode == 1, proc.stderr
        payload = json.loads(proc.stdout)
        assert (payload["kind"], payload["path"], payload["exists"]) == ("", "", False)
        assert NO_IDENTIFIER_WORDS in payload["detail"], payload["detail"]
        assert PLACEMENT_WORDS in payload["detail"], payload["detail"]
    # without --json the sentence is the plain answer's text
    proc = subprocess.run(
        [str(BIN_VSDD), "-C", str(root), "path", "architecture-overview"],
        capture_output=True, text=True, env=dict(env), stdin=subprocess.DEVNULL,
    )
    assert proc.returncode == 1, proc.stderr
    assert NO_IDENTIFIER_WORDS in proc.stdout, proc.stdout


def test_an_identifiers_own_answer_stands(tmp_path):
    home = tmp_path / "home3"
    home.mkdir()
    root = make_project(tmp_path / "p3")
    path_parts = ["/usr/local/bin", "/usr/bin", "/bin"]
    for tool in (shutil.which("uv"), sys.executable):
        if tool and str(Path(tool).parent) not in path_parts:
            path_parts.insert(0, str(Path(tool).parent))
    env = {"PATH": ":".join(path_parts), "HOME": str(home),
           "XDG_CACHE_HOME": str(home)}

    def run(*args):
        return subprocess.run(
            [str(BIN_VSDD), "-C", str(root), *args],
            capture_output=True, text=True, env=dict(env),
            stdin=subprocess.DEVNULL,
        )

    # absent on purpose: the identifier's own refusal keeps its words
    (root / ".factory/specs/architecture/SS-01.md").unlink(missing_ok=True)
    code, payload = _path_json(root, "SS-01")
    assert (code, payload["ok"]) == (1, False)
    assert payload["kind"] == "subsystem"
    assert payload["path"] == ".factory/specs/architecture/SS-01.md"
    assert "detail" not in payload  # the earlier answers keep their data
    plain = run("path", "SS-01")
    assert plain.returncode == 1, plain.stderr
    assert "no subsystem artifact SS-01 exists" in plain.stdout
    assert NO_IDENTIFIER_WORDS not in plain.stdout
    (root / ".factory/specs/product/contracts/1.01/BC-1.01.001.md").unlink(missing_ok=True)
    code, payload = _path_json(root, "BC-1.01.001")
    assert (code, payload["ok"]) == (1, False)
    assert payload["kind"] == "contract"
    assert payload["path"] == ".factory/specs/product/contracts/1.01/BC-1.01.001.md"
    assert "detail" not in payload
    plain = run("path", "BC-1.01.001")
    assert plain.returncode == 1, plain.stderr
    assert "no contract artifact BC-1.01.001 exists" in plain.stdout
    assert NO_IDENTIFIER_WORDS not in plain.stdout
    # and the item answer keeps its own words too (fix-method-paths-C1-4):
    # a capability whose defining file the project does not carry is answered
    # by the item's heading sentence, not by the no-identifier refusal
    code, payload = _path_json(root, "CAP-001")
    assert (code, payload["ok"]) == (1, False)
    assert payload["kind"] == "capability"
    assert payload["file_kind"] == "domain-spec"
    assert "detail" not in payload
    plain = run("path", "CAP-001")
    assert plain.returncode == 1, plain.stderr
    assert "no capability CAP-001 is a heading of a domain-spec file" in plain.stdout
    assert NO_IDENTIFIER_WORDS not in plain.stdout


def test_the_closed_set_refusal_names_the_words(tmp_path):
    """ORCH-200, the measured case: the sixth write of VP-001 failed twice
    over because ``method`` wanted one of six words the refusal names."""
    root = make_project(tmp_path / "p4")
    del root
    text = (
        "---\nid: VP-001\ntitle: probe\nstatus: draft\ncontracts: []\n"
        "method: property-based test over the contract's test vectors\n"
        "module: \"\"\nharness: \"\"\n---\n## Property\np\n"
    )
    problems = artifacts.check_text(VP_REL, text, config=loads("schema = 1\n"))
    message = " ".join(p.message for p in problems)
    assert "method must be one of unit|property|fuzz|model-check|proof|manual, got" in message
