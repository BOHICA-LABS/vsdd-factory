"""``vsdd export pdf`` on the command line, through ``bin/vsdd``: the W and R
rows of the plan's 1.4, the page of D4 and the refusals of 5.1.

The engines are doubles (``test_export_support``); the environment is the
launcher's, with the doubles and the ``uv``/Python wrappers on ``PATH``. No
test here starts Node or the network: the opt-in tier is ``real``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from .test_export_support import launcher_env, run_vsdd

REPORT = """---
title: The Report
---

# Report

Hello *world*, with [a link](https://example.test/) and `code`.

<script>alert(1)</script>
<iframe src="secret.txt"></iframe>
<meta http-equiv="refresh" content="1">
"""

HOUSE_CSS = "@page { margin: 9mm; }\nbody { color: #311; }\n"

RESULT_KEYS = {
    "ok",
    "rendered",
    "source",
    "output",
    "deliverable",
    "format",
    "engine",
    "reason",
    "detail",
    "warnings",
    "bytes",
    "stopped",
}


@pytest.fixture()
def project(tmp_path):
    from ._repo import make_project

    root = make_project(tmp_path)
    docs = root / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "report.md").write_text(REPORT, encoding="utf-8")
    (docs / "house.css").write_text(HOUSE_CSS, encoding="utf-8")
    return root


def _run(root, argv, env, **kwargs):
    return run_vsdd(root, argv, env, **kwargs)


def _json(proc):
    return json.loads(proc.stdout)


# ---------------------------------------------------------------- W rows -----


def test_w1(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    proc = _run(project, ["export", "pdf", "docs/report.md", "--json"], env)
    assert proc.returncode == 0, proc.stderr
    result = _json(proc)
    assert result["ok"] is True and result["rendered"] is True
    assert result["output"] == str(project / "docs" / "report.pdf")
    assert (project / "docs" / "report.pdf").is_file()
    # Every engine call went through `npx --no`: the doubles' log shows it.
    log = Path(env["DOUBLE_LOG"]).read_text(encoding="utf-8")
    assert "--no" in log


def test_w2_css(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "savepage"
    proc = _run(project, ["export", "pdf", "docs/report.md", "--css", "docs/house.css"], env)
    assert proc.returncode == 0, proc.stderr
    page = (Path(env["DOUBLE_STATE"]) / "page.html").read_text(encoding="utf-8")
    assert "color: #311" in page  # the house stylesheet, not the neutral one
    assert "font-family: Helvetica" not in page


def test_w3_relative_unicode_glob(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    source = project / "my docs" / "rapport é [v1]*.md"
    source.parent.mkdir(exist_ok=True)
    source.write_text("# Rapport É\n", encoding="utf-8")
    proc = _run(project, ["export", "pdf", "my docs/rapport é [v1]*.md"], env)
    assert proc.returncode == 0, proc.stderr
    assert (project / "my docs" / "rapport é [v1]*.pdf").is_file()
    # And the same from another start directory, with -C: every relative
    # path, the source and the stylesheet alike, is taken from the
    # invocation's start directory (3.1), not from the process's.
    outside = tmp_path / "outside"
    outside.mkdir()
    proc = _run(
        project,
        ["-C", str(project), "export", "pdf", "my docs/rapport é [v1]*.md", "--replace",
         "--json"],
        env,
        cwd=outside,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (project / "my docs" / "rapport é [v1]*.pdf").is_file()
    env["DOUBLE_MODE"] = "savepage"
    proc = _run(
        project,
        ["-C", str(project), "export", "pdf", "docs/report.md", "--css", "docs/house.css",
         "--json"],
        env,
        cwd=outside,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    page = (Path(env["DOUBLE_STATE"]) / "page.html").read_text(encoding="utf-8")
    assert "color: #311" in page  # the house stylesheet was read and carried


def test_w4_out_and_replace(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    argv = ["export", "pdf", "docs/report.md", "--out", "build/r.pdf"]
    (project / "build").mkdir(exist_ok=True)
    assert _run(project, argv, env).returncode == 0
    first = (project / "build" / "r.pdf").read_bytes()
    # Again without --replace: refused, bytes unchanged.
    proc = _run(project, argv, env)
    assert proc.returncode == 2
    assert "--replace" in proc.stderr
    assert (project / "build" / "r.pdf").read_bytes() == first
    # With --replace: replaced.
    proc = _run(project, [*argv, "--replace"], env)
    assert proc.returncode == 0, proc.stderr
    assert (project / "build" / "r.pdf").read_bytes().startswith(b"%PDF-")


def test_w5_setup_then_same_call(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "not_setup"
    argv = ["export", "pdf", "docs/report.md", "--json"]
    proc = _run(project, argv, env)
    assert proc.returncode == 2
    result = _json(proc)
    assert result["ok"] is False
    message = result["error"]
    assert message.startswith(
        "the PDF engine is not set up on this machine; nothing was written."
    )
    assert "about 220 MB" in message
    assert "npx -y playwright@1.65.1 install --no-remove --only-shell chromium" in message
    assert not (project / "docs" / "report.pdf").exists()
    # The same call, the engines present: it works.
    env["DOUBLE_MODE"] = "ok"
    proc = _run(project, argv, env)
    assert proc.returncode == 0, proc.stderr
    assert _json(proc)["rendered"] is True


def test_w9_json_and_help(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    proc = _run(project, ["export", "pdf", "docs/report.md", "--json"], env)
    result = _json(proc)
    assert set(result) == RESULT_KEYS
    assert isinstance(result["warnings"], list) and isinstance(result["bytes"], int)
    # --help lists both commands.
    proc = _run(project, ["--help"], env)
    assert proc.returncode == 0
    assert "export pdf" in proc.stdout and "render diagram" in proc.stdout


# ---------------------------------------------------------------- R rows -----


def test_r1_outside_a_project(tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    bare = tmp_path / "bare"
    bare.mkdir()
    proc = _run(bare, ["export", "pdf", "x.md", "--json"], env)
    assert proc.returncode == 2
    result = _json(proc)
    assert result == {"ok": False, "error": result["error"]}
    assert "not an initialised" in result["error"]


def test_r3_exists_symlink_directory(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    target = project / "docs" / "report.pdf"
    target.write_bytes(b"the old file")
    # Without --replace: refused, bytes unchanged.
    proc = _run(project, ["export", "pdf", "docs/report.md", "--json"], env)
    assert proc.returncode == 2
    assert "exists" in _json(proc)["error"]
    assert target.read_bytes() == b"the old file"
    # With --replace on a symlink: the same refusal.
    link = project / "docs" / "linked.pdf"
    os.symlink(target, link)
    proc = _run(project, ["export", "pdf", "docs/report.md", "--out", "docs/linked.pdf",
                          "--replace", "--json"], env)
    assert proc.returncode == 2
    assert os.path.islink(link)
    # With --replace on a directory: the same refusal.
    adir = project / "docs" / "adir.pdf"
    adir.mkdir()
    proc = _run(project, ["export", "pdf", "docs/report.md", "--out", "docs/adir.pdf",
                          "--replace", "--json"], env)
    assert proc.returncode == 2
    assert adir.is_dir()


def test_r4_node_below_the_floor(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    env["DOUBLE_NODE_VERSION"] = "v21.9.0"
    proc = _run(project, ["export", "pdf", "docs/report.md", "--json"], env)
    assert proc.returncode == 2
    message = _json(proc)["error"]
    assert message.startswith("needs Node.js 22.13.0 or later with npx on PATH")
    assert "(below_floor)" in message
    assert not (project / "docs" / "report.pdf").exists()


def test_r5_hostile_markdown_is_text(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "savepage"
    proc = _run(project, ["export", "pdf", "docs/report.md"], env)
    assert proc.returncode == 0, proc.stderr
    page = (Path(env["DOUBLE_STATE"]) / "page.html").read_text(encoding="utf-8")
    # No script, iframe or refresh reaches the page; the tags are text.
    assert "<script>" not in page.replace('<meta http-equiv="Content-Security-Policy"', "")
    assert "<iframe" not in page
    assert "&lt;script&gt;" in page
    assert "&lt;iframe" in page
    # The content-security-policy is on the page (the second defence of D4).
    assert 'http-equiv="Content-Security-Policy"' in page
    # The base points at the source's directory.
    assert "<base href=" in page


def test_r6_engine_failure(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    assert _run(project, ["export", "pdf", "docs/report.md", "--replace", "--json"], env).returncode == 0
    older = (project / "docs" / "report.pdf").read_bytes()
    # The engine now fails: exit 1, no new file, the older output unchanged.
    env["DOUBLE_MODE"] = "exit_fail"
    proc = _run(project, ["export", "pdf", "docs/report.md", "--replace", "--json"], env)
    assert proc.returncode == 1
    result = _json(proc)
    assert result["ok"] is False and result["reason"] == "engine_failed"
    assert result["output"] == "" and result["deliverable"] == ""
    assert (project / "docs" / "report.pdf").read_bytes() == older


# -------------------------------------------------------- the page and 5.1 ---


def test_page_shape():
    from vsdd.cli.cmd_export import CSP, NEUTRAL_CSS, page

    html = page("<p>x</p>", title="T", css=NEUTRAL_CSS, base="file:///a/")
    parts = [
        html.index('<meta charset="utf-8">'),
        html.index('http-equiv="Content-Security-Policy"'),
        html.index("<base "),
        html.index("<title>T</title>"),
        html.index("<style>"),
        html.index("<p>x</p>"),
    ]
    assert parts == sorted(parts), "the page is written in D4's order"
    assert CSP in html
    # D4's CSP, exactly: any relaxation (script-src *, default-src * ...) is
    # a break.
    assert CSP == (
        '<meta http-equiv="Content-Security-Policy" '
        'content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data: file:">'
    )
    # The neutral stylesheet: a page margin, no url( and no @import.
    assert "@page" in NEUTRAL_CSS and "url(" not in NEUTRAL_CSS and "@import" not in NEUTRAL_CSS


def test_paths(project, tmp_path):
    """3.2's result on every path that returns a Reply; exit 2 is ok+error."""
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    result = _json(_run(project, ["export", "pdf", "docs/report.md", "--replace", "--json"], env))
    assert set(result) == RESULT_KEYS
    assert result["format"] == "pdf" and result["rendered"] is True
    env["DOUBLE_MODE"] = "exit_fail"
    result = _json(_run(project, ["export", "pdf", "docs/report.md", "--replace", "--json"], env))
    assert set(result) == RESULT_KEYS and result["reason"] == "engine_failed"
    # An exit-2 path answers exactly ok and error.
    env["DOUBLE_MODE"] = "ok"
    proc = _run(project, ["export", "pdf", "docs/missing.md", "--json"], env)
    assert proc.returncode == 2
    assert set(_json(proc)) == {"ok", "error"}


def test_sources_refused(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    # Absent.
    proc = _run(project, ["export", "pdf", "docs/nope.md", "--json"], env)
    assert proc.returncode == 2 and "does not exist" in _json(proc)["error"]
    # A directory.
    (project / "docs" / "adir.md").mkdir()
    proc = _run(project, ["export", "pdf", "docs/adir.md", "--json"], env)
    assert proc.returncode == 2 and "is a directory" in _json(proc)["error"]
    # Empty.
    (project / "docs" / "empty.md").write_bytes(b"")
    proc = _run(project, ["export", "pdf", "docs/empty.md", "--json"], env)
    assert proc.returncode == 2 and "empty" in _json(proc)["error"]
    # Not UTF-8.
    (project / "docs" / "bad.md").write_bytes(b"\xff\xfe")
    proc = _run(project, ["export", "pdf", "docs/bad.md", "--json"], env)
    assert proc.returncode == 2 and "UTF-8" in _json(proc)["error"]
    # The boundary: 5,000,000 accepted, 5,000,001 refused.
    big = project / "docs" / "big.md"
    big.write_bytes(b"x" * 5_000_000)
    assert _run(project, ["export", "pdf", "docs/big.md", "--json"], env).returncode == 0
    bigger = project / "docs" / "bigger.md"
    bigger.write_bytes(b"x" * 5_000_001)
    proc = _run(project, ["export", "pdf", "docs/bigger.md", "--json"], env)
    assert proc.returncode == 2 and "bytes" in _json(proc)["error"]
    # A wrong suffix.
    (project / "docs" / "w.rst").write_text("x", encoding="utf-8")
    proc = _run(project, ["export", "pdf", "docs/w.rst", "--json"], env)
    assert proc.returncode == 2 and "does not end in" in _json(proc)["error"]


def test_css_refused(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    argv = ["export", "pdf", "docs/report.md", "--json", "--css"]
    # Absent.
    proc = _run(project, [*argv, "docs/nope.css"], env)
    assert proc.returncode == 2 and "does not exist" in _json(proc)["error"]
    # Not UTF-8.
    (project / "docs" / "bad.css").write_bytes(b"\xff\xfe{}")
    proc = _run(project, [*argv, "docs/bad.css"], env)
    assert proc.returncode == 2 and "UTF-8" in _json(proc)["error"]
    # Over the design-system cap of the artifact registry.
    from vsdd.policy import load as load_policy

    cap = int(load_policy("artifacts")["design-system"]["max_bytes"])
    (project / "docs" / "fat.css").write_bytes(b"body{}\n" * (cap // 7 + 2))
    proc = _run(project, [*argv, "docs/fat.css"], env)
    assert proc.returncode == 2, proc.stdout
    # Holding </style, in every case HTML ends a style element at.
    (project / "docs" / "closer.css").write_text("a { content: '</style' }", encoding="utf-8")
    proc = _run(project, [*argv, "docs/closer.css"], env)
    assert proc.returncode == 2 and "</style" in _json(proc)["error"]
    (project / "docs" / "upper.css").write_text("</STYLE>", encoding="utf-8")
    proc = _run(project, [*argv, "docs/upper.css"], env)
    assert proc.returncode == 2 and "</style" in _json(proc)["error"]
    (project / "docs" / "mixed.css").write_text("</Style>", encoding="utf-8")
    proc = _run(project, [*argv, "docs/mixed.css"], env)
    assert proc.returncode == 2 and "</style" in _json(proc)["error"]
    # At the cap it is accepted.
    (project / "docs" / "edge.css").write_bytes(b"b{}\n" * (cap // 4))
    proc = _run(project, [*argv, "docs/edge.css"], env)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_css_cap_is_the_registrys(monkeypatch):
    """The cap has no fallback: it is the design-system row of the artifact
    registry, whatever it says."""
    import vsdd.policy as policy_module

    from vsdd.cli import cmd_export

    def fake_load(name):
        assert name == "artifacts"
        return {"design-system": {"max_bytes": 1234}}

    monkeypatch.setattr(policy_module, "load", fake_load)
    assert cmd_export._css_cap() == 1234


def test_leading_dash_source(project, tmp_path):
    """A source whose NAME begins with '-' is named after `--` (5.1). The
    token itself must begin with '-': docs/-r.md is an ordinary positional,
    which holds nothing about the bare spelling (WR-export-5)."""
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    (project / "-r.md").write_text("# dash\n", encoding="utf-8")
    proc = _run(project, ["export", "pdf", "--json", "--", "-r.md"], env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (project / "-r.pdf").is_file()
    # Without the `--` the bare name reads as options: a usage error naming
    # the missing argument, not a rendered PDF beside the source.
    proc = _run(project, ["export", "pdf", "-r.md"], env)
    assert proc.returncode == 2
    assert "arguments are required" in proc.stderr, proc.stderr


def test_default_target_beside_the_link(project, tmp_path):
    """A symlinked source: the output stands beside the link (3.1), while the
    page's resources resolve beside the file the link names."""
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "savepage"
    link = project / "link.md"
    os.symlink("docs/report.md", link)
    proc = _run(project, ["export", "pdf", "link.md", "--json"], env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = _json(proc)
    assert result["output"] == str(project / "link.pdf")
    assert (project / "link.pdf").is_file()
    # The base still points at the real file's directory.
    page = (Path(env["DOUBLE_STATE"]) / "page.html").read_text(encoding="utf-8")
    assert "<base href=" in page
