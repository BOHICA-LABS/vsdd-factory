"""``vsdd render diagram`` on the command line, through ``bin/vsdd``: the W
and R rows of the plan's 1.4 and the refusals of 5.1, on doubles."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import pytest

from .test_export_support import PLUGIN, doubles, launcher_env, run_vsdd

DIAGRAM = "flowchart TD\n  A-->B\n"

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
    (root / "a.mmd").write_text(DIAGRAM, encoding="utf-8")
    (root / "b.excalidraw").write_text('{"type": "excalidraw"}', encoding="utf-8")
    (root / "c.drawio").write_text("<mxfile/>", encoding="utf-8")
    return root


def test_w6_svg_and_png(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    proc = run_vsdd(project, ["render", "diagram", "a.mmd", "--json"], env)
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout)
    assert result["rendered"] is True and result["format"] == "svg"
    assert (project / "a.svg").is_file()
    log = Path(env["DOUBLE_LOG"]).read_text(encoding="utf-8")
    assert "--no" in log  # every npx call carries --no
    # --format png's default target is the source with png's suffix, beside
    # the source, with no --out named.
    proc = run_vsdd(project, ["render", "diagram", "a.mmd", "--format", "png", "--json"], env)
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout)
    assert result["rendered"] is True and result["format"] == "png"
    assert result["output"] == str(project / "a.png")
    assert (project / "a.png").is_file()
    proc = run_vsdd(project, ["render", "diagram", "a.mmd", "--format", "png",
                              "--out", "a.png", "--replace", "--json"], env)
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout)
    assert result["rendered"] is True and result["format"] == "png"
    assert (project / "a.png").is_file()


def test_w7_programs_on_path(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    for source, output in (("b.excalidraw", "b.svg"), ("c.drawio", "c.svg")):
        proc = run_vsdd(project, ["render", "diagram", source, "--json"], env)
        assert proc.returncode == 0, proc.stderr
        result = json.loads(proc.stdout)
        assert result["rendered"] is True, result
        assert (project / output).is_file()


def test_w8_no_exporter(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    # The program is not on PATH: take the excalidraw and drawio doubles off.
    private = Path(env["PATH"].split(":")[0])
    (private / "excalidraw").unlink()
    (private / "drawio").unlink()
    proc = run_vsdd(project, ["render", "diagram", "b.excalidraw", "--json"], env)
    assert proc.returncode == 0
    result = json.loads(proc.stdout)
    assert result["ok"] is True and result["rendered"] is False
    assert result["reason"] == "no_exporter"
    assert result["deliverable"] == result["source"]
    assert result["output"] == ""
    assert not (project / "b.svg").exists()


def test_w5_setup_message_for_mermaid(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "no_yes"
    proc = run_vsdd(project, ["render", "diagram", "a.mmd", "--json"], env)
    assert proc.returncode == 2
    message = json.loads(proc.stdout)["error"]
    assert message.startswith(
        "the Mermaid engine is not set up on this machine; nothing was written."
    )
    assert "about 1.3 GB" in message
    assert "npx -y @mermaid-js/mermaid-cli@12.2.0 --version" in message


def test_w9_json_keys(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    proc = run_vsdd(project, ["render", "diagram", "a.mmd", "--json"], env)
    assert set(json.loads(proc.stdout)) == RESULT_KEYS


def test_paths(project, tmp_path):
    """3.2's result on every path that returns a Reply; exit 2 is ok+error."""
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    result = json.loads(run_vsdd(project, ["render", "diagram", "a.mmd", "--json"], env).stdout)
    assert set(result) == RESULT_KEYS
    assert result["format"] == "svg" and result["rendered"] is True
    assert isinstance(result["warnings"], list) and isinstance(result["bytes"], int)
    env["DOUBLE_MODE"] = "exit_fail"
    result = json.loads(run_vsdd(project, ["render", "diagram", "a.mmd", "--replace", "--json"], env).stdout)
    assert set(result) == RESULT_KEYS and result["reason"] == "engine_failed"
    assert result["stopped"] is False and result["bytes"] == 0
    # An exit-2 path answers exactly ok and error.
    env["DOUBLE_MODE"] = "ok"
    proc = run_vsdd(project, ["render", "diagram", "nope.mmd", "--json"], env)
    assert proc.returncode == 2
    assert set(json.loads(proc.stdout)) == {"ok", "error"}


def test_r2_outputs_inside_managed_directories(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    # A source among the specification assets: the default target is beside
    # it, inside .factory, so the call is refused; with --out it works.
    arch = project / ".factory" / "specs" / "arch" / "assets"
    arch.mkdir(parents=True)
    (arch / "figure.excalidraw").write_text("{}", encoding="utf-8")
    proc = run_vsdd(project, ["render", "diagram", ".factory/specs/arch/assets/figure.excalidraw",
                              "--json"], env)
    assert proc.returncode == 2, proc.stdout
    message = json.loads(proc.stdout)["error"]
    assert ".factory" in message and "Name a file elsewhere with --out" in message
    assert not (arch / "figure.svg").exists()
    (project / "docs").mkdir(exist_ok=True)
    proc = run_vsdd(project, ["render", "diagram", ".factory/specs/arch/assets/figure.excalidraw",
                              "--out", "docs/a.svg", "--json"], env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (project / "docs" / "a.svg").is_file()
    # .worktrees and .git are refused likewise.
    for managed in (".worktrees", ".git"):
        holder = project / managed
        holder.mkdir(exist_ok=True)
        proc = run_vsdd(project, ["render", "diagram", "b.excalidraw", "--out",
                                  f"{managed}/x.svg", "--json"], env)
        assert proc.returncode == 2, proc.stdout
        assert f"is inside {managed}" in json.loads(proc.stdout)["error"]
        assert not (holder / "x.svg").exists()


def test_r6_engine_failure_leaves_the_old_output(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    assert run_vsdd(project, ["render", "diagram", "a.mmd", "--json"], env).returncode == 0
    older = (project / "a.svg").read_bytes()
    env["DOUBLE_MODE"] = "exit_fail"
    proc = run_vsdd(project, ["render", "diagram", "a.mmd", "--replace", "--json"], env)
    assert proc.returncode == 1
    result = json.loads(proc.stdout)
    assert result["ok"] is False and result["reason"] == "engine_failed"
    assert (project / "a.svg").read_bytes() == older


def test_sources_refused(project, tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    # Absent and empty.
    proc = run_vsdd(project, ["render", "diagram", "nope.mmd", "--json"], env)
    assert proc.returncode == 2 and "does not exist" in json.loads(proc.stdout)["error"]
    (project / "empty.mmd").write_bytes(b"")
    proc = run_vsdd(project, ["render", "diagram", "empty.mmd", "--json"], env)
    assert proc.returncode == 2 and "empty" in json.loads(proc.stdout)["error"]
    # A wrong suffix.
    (project / "d.vsd").write_text("x", encoding="utf-8")
    proc = run_vsdd(project, ["render", "diagram", "d.vsd", "--json"], env)
    assert proc.returncode == 2 and "does not end in" in json.loads(proc.stdout)["error"]
    # Over the size cap.
    (project / "big.mmd").write_bytes(b"x" * 5_000_001)
    proc = run_vsdd(project, ["render", "diagram", "big.mmd", "--json"], env)
    assert proc.returncode == 2 and "bytes" in json.loads(proc.stdout)["error"]


def test_r1_outside_a_project(tmp_path):
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    bare = tmp_path / "bare"
    bare.mkdir()
    (bare / "a.mmd").write_text(DIAGRAM, encoding="utf-8")
    proc = run_vsdd(bare, ["render", "diagram", "a.mmd", "--json"], env)
    assert proc.returncode == 2
    result = json.loads(proc.stdout)
    assert result == {"ok": False, "error": result["error"]}
    assert "not an initialised" in result["error"]


def test_no_exporter_before_the_exists_check(project, tmp_path):
    """No exporter on PATH: the call answers no_exporter even though the
    default target exists — it would write nothing, so the target is no
    obstacle (D6)."""
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    private = Path(env["PATH"].split(":")[0])
    (private / "excalidraw").unlink()
    (private / "drawio").unlink()
    (project / "b.svg").write_bytes(b"the existing render")
    proc = run_vsdd(project, ["render", "diagram", "b.excalidraw", "--json"], env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = json.loads(proc.stdout)
    assert result["ok"] is True and result["rendered"] is False
    assert result["reason"] == "no_exporter"
    assert (project / "b.svg").read_bytes() == b"the existing render"


def test_default_target_beside_the_link(project, tmp_path):
    """ln.mmd links to a.mmd: `render diagram ln.mmd` writes ln.svg beside the
    link (3.1) — the source is never resolved (WR-export-13)."""
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    os.symlink("a.mmd", project / "ln.mmd")
    proc = run_vsdd(project, ["render", "diagram", "ln.mmd", "--json"], env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = json.loads(proc.stdout)
    assert result["output"] == str(project / "ln.svg"), result
    assert (project / "ln.svg").is_file()
    assert not (project / "a.svg").exists()


def test_no_exporter_still_refuses_bad_targets(project, tmp_path):
    """With no exporter on PATH the target's other refusals still answer exit
    2 (plan 5.1, R2; WR-export-C1-2): only the exists check is waived."""
    env = launcher_env(tmp_path)
    env["DOUBLE_MODE"] = "ok"
    private = Path(env["PATH"].split(":")[0])
    (private / "excalidraw").unlink()
    (private / "drawio").unlink()
    (project / ".factory" / "sub").mkdir(parents=True)
    for argv, message in (
        (["--out", ".factory/sub/x.svg"], "is inside .factory"),
        (["--out", "x.pdf"], "does not end in .svg"),
        (["--out", "/opt/vsdd-export-probe/x.svg"], "outside the project"),
    ):
        proc = run_vsdd(project, ["render", "diagram", "b.excalidraw", *argv, "--json"], env)
        assert proc.returncode == 2, proc.stdout
        assert message in json.loads(proc.stdout)["error"], (argv, proc.stdout)
    # And the order settled by WR-export-C1-2 keeps the no_exporter answer for
    # a target that is merely already there: nothing is written.
    (project / "b.svg").write_bytes(b"the old render")
    proc = run_vsdd(project, ["render", "diagram", "b.excalidraw", "--json"], env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["reason"] == "no_exporter"
    assert (project / "b.svg").read_bytes() == b"the old render"


def test_no_exporter_looks_the_program_up_once(project, tmp_path, monkeypatch):
    """The exporter is looked up once, in the invocation's environ: a program
    that appears between two lookups cannot smuggle an engine run past the
    no_exporter answer, and deliver is never handed the source as a target
    (WR-export-C1-2)."""
    from vsdd.cli import cmd_render as cmd_render_module
    from vsdd.cli.dispatch import Invocation
    from vsdd.export import engine

    (project / "b.excalidraw").write_text('{"type": "excalidraw"}', encoding="utf-8")
    empty = tmp_path / "empty-path"
    empty.mkdir()
    inv = Invocation(
        words=("render", "diagram"),
        argv=("render", "diagram", "b.excalidraw"),
        start=project,
        root=project,
        json=True,
        wait=None,
        caller_key=None,
        stdin_tty=False,
        plugin_root=PLUGIN,
        environ={"PATH": str(empty)},
    )
    parser = argparse.ArgumentParser()
    cmd_render_module._configure(parser)
    args = parser.parse_args(["b.excalidraw", "--replace"])

    real_lookup = engine.program_available
    calls: list[tuple[str, dict]] = []

    def counting_lookup(program, environ):
        calls.append((program, dict(environ)))
        return real_lookup(program, environ)

    monkeypatch.setattr(engine, "program_available", counting_lookup)

    def forbidden_run(*args, **kwargs):  # pragma: no cover - the broken order
        raise AssertionError("no engine may run past a no_exporter answer")

    real_run = engine.run_engine
    monkeypatch.setattr(engine, "run_engine", forbidden_run)
    reply = cmd_render_module._run(inv, args)
    assert reply.code == 0 and reply.ok
    assert reply.data["reason"] == "no_exporter"
    assert reply.data["deliverable"] == str(project / "b.excalidraw")
    # One lookup, and in the invocation's own environ — never the process's,
    # whatever the process's PATH holds (WR-export-14).
    assert len(calls) == 1, calls
    assert calls[0][0] == "excalidraw"
    assert calls[0][1].get("PATH") == str(empty), calls
    # The source's own bytes stand: no engine wrote over the .excalidraw file.
    assert (project / "b.excalidraw").read_text(encoding="utf-8") == '{"type": "excalidraw"}'

    # The rendering path answers after the same one lookup: deliver runs no
    # lookup of its own, so the program found once is the program that runs
    # (WR-export-C2-4).
    double_dir = doubles(tmp_path / "doubles")
    calls.clear()
    monkeypatch.setattr(engine, "run_engine", real_run)
    inv = Invocation(
        words=("render", "diagram"),
        argv=("render", "diagram", "b.excalidraw"),
        start=project,
        root=project,
        json=True,
        wait=None,
        caller_key=None,
        stdin_tty=False,
        plugin_root=PLUGIN,
        environ={
            "PATH": f"{double_dir}:/usr/bin:/bin",
            "DOUBLE_LOG": str(tmp_path / "double.log"),
            "DOUBLE_STATE": str(tmp_path / "state"),
            "DOUBLE_MODE": "ok",
        },
    )
    args = parser.parse_args(["b.excalidraw"])
    reply = cmd_render_module._run(inv, args)
    assert reply.code == 0 and reply.ok, reply
    assert reply.data["rendered"] is True
    assert len(calls) == 1, calls
    assert calls[0][0] == "excalidraw"
