"""The rows of ordinary use, through the real launcher (plan 1.4, tests
``l``), plus the environment errors of section 5.1."""

from __future__ import annotations

import json
import os
import subprocess

from vsdd.state.commits import flush

from .test_registers_ideas_support import (
    BIN_VSDD,
    enc_object,
    environ_for,
    launch,
    outside_inputs,
    project,
    vsdd,
)
from ._repo import set_keys


def _status_of_state_tree(root) -> str:
    return subprocess.run(
        ["git", "status", "--porcelain", "-uall"],
        cwd=root / ".factory",
        capture_output=True,
        text=True,
    ).stdout


def _put(root, rel: str, text: str = "content\n"):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_row_1(tmp_path):
    """``vsdd defer add --title "Rate-limit exports" --target S-7.03 --severity
    minor`` writes the entry; ``vsdd validate`` has no error for it; flush
    commits it."""
    root = project(tmp_path)
    code, payload, err = launch(
        root, "defer", "add", "--title", "Rate-limit exports", "--target", "S-7.03", "--severity", "minor"
    )
    assert (code, payload["ok"]) == (0, True), err
    entry = root / ".factory/deferred/rate-limit-exports.md"
    assert entry.exists()

    code, payload, err = launch(root, "validate")
    assert payload["ok"], json.dumps(payload, ensure_ascii=False)
    assert [
        problem for problem in payload["problems"] if "deferred/rate-limit-exports" in problem["path"]
    ] == []

    before = _status_of_state_tree(root)
    flush(root, "row 1")
    after = _status_of_state_tree(root)
    assert before.strip() != "" and after.strip() == ""


def test_row_2(tmp_path):
    """With ``--title 'Caf%C3%A9%20%22quoted%22'`` the title reads back as
    typed."""
    root = project(tmp_path)
    code, payload, err = launch(root, "defer", "add", "--title", "Caf%C3%A9%20%22quoted%22")
    assert (code, payload["ok"]) == (0, True), err
    code, payload, _err = launch(root, "defer", "list")
    assert payload["entries"][0]["title"] == 'Café "quoted"'
    text = next((root / ".factory/deferred").glob("*.md")).read_text(encoding="utf-8")
    assert 'title: "Café \\"quoted\\""' in text


def test_row_3(tmp_path):
    """``vsdd defer list``: the entries; exit 1 on an empty register."""
    root = project(tmp_path)
    code, payload, _err = launch(root, "defer", "list")
    assert (code, payload["ok"]) == (1, False)

    launch(root, "defer", "add", "--title", "First", "--body", "why")
    launch(root, "defer", "add", "--title", "Second")
    code, payload, _err = launch(root, "defer", "list")
    assert (code, payload["ok"], payload["count"]) == (0, True, 2)
    assert [row["title"] for row in payload["entries"]] == ["First", "Second"]


def test_row_4(tmp_path):
    """``vsdd retire .factory/deferred/<slug>.md``; the next flush commits
    the deletion."""
    root = project(tmp_path)
    launch(root, "defer", "add", "--title", "Doomed entry")
    path = ".factory/deferred/doomed-entry.md"
    assert (root / path).exists()
    flush(root, "row 4, the add")  # the entry is committed before its deletion

    code, payload, _err = launch(root, "retire", path)
    assert (code, payload["ok"], payload["class"]) == (0, True, "deferred")
    assert not (root / path).exists()

    before = _status_of_state_tree(root)
    flush(root, "row 4")
    assert before.strip() != "" and _status_of_state_tree(root).strip() == ""


def test_row_5(tmp_path):
    """``vsdd retire <absolute path>`` of the report ``2026-11-01-café.md``."""
    root = project(tmp_path)
    report = _put(root, ".factory/research/2026-11-01-café.md")
    code, payload, _err = launch(root, "retire", str(report))
    assert (code, payload["ok"], payload["class"]) == (0, True, "research")
    assert not report.exists()


def test_row_6(tmp_path):
    """``vsdd -C <root> idea register --idea-uri <e> --idea-uri <e> --json``
    writes ID-001 and ID-002, which flush commits; run again it writes
    nothing and returns the same ids."""
    root = project(tmp_path)
    first = enc_object({"title": "Idea one", "summary": "s", "score": 1})
    second = enc_object({"title": "Idea two", "summary": "s", "score": 2})
    code, payload, err = launch(root, "idea", "register", "--idea-uri", first, "--idea-uri", second)
    assert (code, payload["ok"]) == (0, True), err
    assert [row["id"] for row in payload["ideas"]] == ["ID-001", "ID-002"]
    assert payload["registered"] == 2

    before = _status_of_state_tree(root)
    flush(root, "row 6")
    assert before.strip() != "" and _status_of_state_tree(root).strip() == ""

    code, payload, _err = launch(root, "idea", "register", "--idea-uri", first, "--idea-uri", second)
    assert (code, payload["ok"], payload["registered"], payload["duplicates"]) == (0, True, 0, 2)
    assert [row["id"] for row in payload["ideas"]] == ["ID-001", "ID-002"]
    assert _status_of_state_tree(root).strip() == ""


def test_row_7(tmp_path):
    """``vsdd -C <root> report debt --json``, without and with closures."""
    from .test_registers_ideas_support import closure

    root = project(tmp_path)
    code, payload, _err = launch(root, "report", "debt")
    assert (code, payload["ok"], payload["units_read"]) == (0, True, 0)

    closure(root, "C1", "verify", "", verdict={"outcome": "converged", "waived": 2, "advisory": 1})
    code, payload, _err = launch(root, "report", "debt")
    assert payload["units_read"] == 1
    assert payload["waivers"] == [{"cycle": "C1", "unit": "verify", "count": 2}]
    assert payload["advisories"] == [{"cycle": "C1", "unit": "verify", "count": 1}]


def test_row_8(tmp_path, monkeypatch):
    """``vsdd -C <root> discover collect --json``: no source; one source."""
    root = project(tmp_path)
    code, payload, _err = launch(root, "discover", "collect")
    assert (code, payload["ok"], payload["state"]) == (0, True, "nothing_configured")

    set_keys(
        root,
        "discover",
        source=[{"name": "feed", "command": "printf 'feedback\\n'"}],
    )
    outside_inputs(monkeypatch)
    code, payload, err = vsdd(root, "discover", "collect")
    assert (code, payload["ok"], payload["state"]) == (0, True, "collected"), err
    path = payload["sources"][0]["path"]
    assert path.startswith(".factory/research/inputs/feed/") and path.endswith(".txt")
    stored = root / payload["files"][0]
    assert stored.read_text(encoding="utf-8") == "feedback\n"


def test_row_9(tmp_path):
    """Refused, exit 1, nothing deleted: ``retire`` of a contract, a file
    under ``research/inputs/``, a product file, a link in ``deferred/`` to a
    spec file."""
    root = project(tmp_path)
    contract = _put(root, ".factory/specs/product/contracts/7.02/BC-7.02.001.md")
    inputs = _put(root, ".factory/research/inputs/feed/x.txt")
    product = _put(root, "src/module.py")
    _put(root, ".factory/specs/product/prd.md")
    link = root / ".factory/deferred/to-spec.md"
    link.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(root / ".factory/specs/product/prd.md", link)

    for target in (contract, inputs, product, link):
        code, payload, _err = launch(root, "retire", str(target))
        assert (code, payload["ok"]) == (1, False), target
        assert target.exists(), target


def test_row_10(tmp_path):
    """Refused: ``defer add`` on an existing slug (exit 1, bytes unchanged);
    a malformed candidate (exit 2, nothing written); a source that exits 3
    (exit 1, nothing stored)."""
    root = project(tmp_path)
    launch(root, "defer", "add", "--title", "Existing", "--slug", "taken")
    entry = root / ".factory/deferred/taken.md"
    before = entry.read_bytes()

    code, payload, _err = launch(root, "defer", "add", "--title", "Other", "--slug", "taken")
    assert (code, payload["ok"], payload["code"]) == (1, False, "exists")
    assert entry.read_bytes() == before

    from .test_registers_ideas_support import enc

    bad = enc("not json at all")
    code, payload, _err = launch(root, "idea", "register", "--idea-uri", bad)
    assert code == 2 and set(payload) == {"ok", "error"}
    assert not (root / ".factory/ideas").exists() or not list(
        (root / ".factory/ideas").glob("*.md")
    )

    import pytest

    set_keys(root, "discover", source=[{"name": "feed", "command": "printf p; exit 3"}])
    monkeypatcher = pytest.MonkeyPatch()
    outside_inputs(monkeypatcher)
    try:
        code, payload, _err = vsdd(root, "discover", "collect")
    finally:
        monkeypatcher.undo()
    assert (code, payload["ok"], payload["state"]) == (1, False, "failed")
    assert payload["sources"][0]["code"] == "exit_3"
    assert payload["files"] == []
    assert not (root / ".factory/research/inputs/feed").exists()


def test_row_11(tmp_path):
    """Each of the six outside an initialised project: exit 2."""
    outside = tmp_path / "not a project"
    outside.mkdir(exist_ok=True)
    env = environ_for(outside)
    env["HOME"] = str(tmp_path / "home")
    (tmp_path / "home").mkdir(exist_ok=True)
    calls = [
        ["defer", "add", "--title", "Something"],
        ["defer", "list"],
        ["retire", "whatever.md"],
        ["idea", "register", "--idea-uri", "%7B%7D"],
        ["report", "debt"],
        ["discover", "collect"],
    ]
    for words in calls:
        proc = subprocess.run(
            [str(BIN_VSDD), *words, "--json"],
            capture_output=True,
            text=True,
            cwd=outside,
            env=env,
        )
        assert proc.returncode == 2, (words, proc.stderr)
        payload = json.loads(proc.stdout)
        assert set(payload) == {"ok", "error"} and payload["ok"] is False


def test_environment_errors(tmp_path):
    """A configuration that does not load: exit 2, the loader's message (5.1,
    first row)."""
    root = project(tmp_path)
    (root / ".factory/factory.toml").write_text("not [ toml", encoding="utf-8")
    calls = [
        ["defer", "add", "--title", "Something"],
        ["defer", "list"],
        ["retire", "whatever.md"],
        ["idea", "register", "--idea-uri", "%7B%7D"],
        ["report", "debt"],
        ["discover", "collect"],
    ]
    for words in calls:
        code, payload, err = vsdd(root, *words)
        assert code == 2, (words, err)
        assert payload == {} or payload.get("ok") is False
        combined = err + json.dumps(payload)
        assert "factory.toml" in combined or "toml" in combined, (words, combined)


def test_broken_policy_table(tmp_path, monkeypatch):
    """A policy table that does not load: exit 2, the loader's message (5.1,
    first row; WR-registers-ideas-5). The error is the loader's message as
    ``cmd_retire``'s translation of ``PolicyInvalid`` carries it, not the
    dispatcher's crash text (WR-registers-ideas-C1-2; break: drop
    ``PolicyInvalid`` from ``cmd_retire._LEAVING``)."""
    from vsdd.hooks import policy as policy_module

    root = project(tmp_path)

    def broken(name):
        raise ValueError("stood in")

    monkeypatch.setattr(policy_module, "_policy", None)
    monkeypatch.setattr(policy_module, "_load_table", broken)
    code, payload, err = vsdd(root, "retire", ".factory/deferred/anything.md")
    assert code == 2, (payload, err)
    assert set(payload) == {"ok", "error"} and payload["ok"] is False
    assert payload["error"].startswith("a policy table"), payload
    assert "internal error" not in payload["error"], payload
    assert "policy" in (err + json.dumps(payload)).lower()
