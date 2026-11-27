"""The opt-in tier that runs the real engines (platform item 24).

Runs only with ``EXPORT_TEST_ENGINES=1``; its caches live under
``$EXPORT_TEST_ENGINES_CACHE`` (or the test's ``tmp_path``), never in the
repository and never installed on the machine. Everything goes through the
commands' real entry points: the trial of the plan's section 4, the set-up
remedy, and the inert page of D4.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from shutil import which

import pytest

from .test_export_support import VSDD, launcher_env

pytestmark = [
    pytest.mark.skipif(
        os.environ.get("EXPORT_TEST_ENGINES") != "1",
        reason="the real engines run only with EXPORT_TEST_ENGINES=1",
    ),
]

_REPORT = """# Report

Hello *real world*, with a table.

| a | b |
|:-:|--:|
| 1 | 2 |

```python
x = 1
```
"""


def _caches(tmp_path: Path) -> dict:
    root = os.environ.get("EXPORT_TEST_ENGINES_CACHE") or str(tmp_path / "caches")
    base = Path(root)
    base.mkdir(parents=True, exist_ok=True)
    return {
        "npm_config_cache": str(base / "npm"),
        "PLAYWRIGHT_BROWSERS_PATH": str(base / "pw-browsers"),
        "PUPPETEER_CACHE_DIR": str(base / "pptr"),
    }


def _env(tmp_path: Path) -> dict:
    """The launcher's environment with the real engines: the doubles' `npx`
    and `node` give way to the machine's own, after the launcher's `uv` and
    Python wrappers."""
    from shutil import which

    env = launcher_env(tmp_path)
    env.update(_caches(tmp_path))
    private = env["PATH"].split(":")[0]
    for name in ("npx", "node", "excalidraw", "drawio"):
        double = Path(private) / name
        if double.is_file():
            double.unlink()
    real_npx = which("npx")
    if real_npx is not None:
        env["PATH"] = f"{private}:{Path(real_npx).parent}:/usr/bin:/bin"
    return env


@pytest.fixture()
def project(tmp_path):
    from ._repo import make_project

    root = make_project(tmp_path)
    (root / "docs").mkdir()
    (root / "docs" / "report.md").write_text(_REPORT, encoding="utf-8")
    (root / "a.mmd").write_text("flowchart TD\n  A-->B\n", encoding="utf-8")
    return root


def _vsdd(project: Path, argv: list[str], env: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["sh", str(VSDD), *argv],
        cwd=str(project), env=env, capture_output=True, text=True, timeout=900,
    )


def _run_after_setup(project: Path, argv: list[str], env: dict) -> subprocess.CompletedProcess:
    """One call through ``bin/vsdd``; on the not-set-up refusal, the set-up
    command runs once (the person's step, from the tier's own caches) and the
    same call is made again."""
    proc = _vsdd(project, argv, env)
    if proc.returncode == 2 and "not set up" in proc.stdout:
        setup = json.loads(proc.stdout)["error"].rsplit(": ", 1)[-1]
        done = subprocess.run(
            setup.split(),
            env=env, capture_output=True, text=True, timeout=1800, cwd=str(project),
        )
        assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
        proc = _vsdd(project, argv, env)
    return proc


def test_trial_pdf(project, tmp_path):
    """F2 through the command: the PDF begins %PDF and ends %%EOF."""
    proc = _run_after_setup(
        project, ["export", "pdf", "docs/report.md", "--json"], _env(tmp_path)
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = json.loads(proc.stdout)
    assert result["rendered"] is True and result["engine"] == "playwright@1.65.1"
    data = Path(result["output"]).read_bytes()
    assert data.startswith(b"%PDF-")
    assert b"%%EOF" in data[-1024:]


def test_trial_mermaid(project, tmp_path):
    """F4 through the command: the SVG ends </svg>."""
    proc = _run_after_setup(
        project, ["render", "diagram", "a.mmd", "--json"], _env(tmp_path)
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = json.loads(proc.stdout)
    assert result["rendered"] is True
    assert Path(result["output"]).read_text(encoding="utf-8").rstrip().endswith("</svg>")


def test_setup_remedy(project, tmp_path):
    """F1 through the command: no browser, exit 2 with the set-up command;
    the remedy run, the same call works."""
    env = _env(tmp_path)
    browsers = Path(env["PLAYWRIGHT_BROWSERS_PATH"])
    stowed = browsers.parent / "stowed-browsers"
    import shutil

    if stowed.exists():
        shutil.rmtree(stowed)
    if browsers.is_dir():
        os.rename(browsers, stowed)
    proc = _vsdd(project, ["export", "pdf", "docs/report.md", "--json"], env)
    assert proc.returncode == 2, proc.stdout + proc.stderr
    message = json.loads(proc.stdout)["error"]
    assert message.startswith("the PDF engine is not set up on this machine")
    assert "npx -y playwright@1.65.1 install --no-remove --only-shell chromium" in message
    # The remedy: the set-up command of the message, run once.
    setup = subprocess.run(
        ["npx", "-y", "playwright@1.65.1", "install", "--no-remove", "--only-shell",
         "chromium"],
        env=env, capture_output=True, text=True, timeout=1800, cwd=str(project),
    )
    assert setup.returncode == 0, setup.stdout[-2000:] + setup.stderr[-2000:]
    # The same call again: it works.
    proc = _vsdd(project, ["export", "pdf", "docs/report.md", "--json"], env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["rendered"] is True


def test_page_is_inert(project, tmp_path):
    """F5/F6 through page(): the raw hostile body — no pass through the
    reader — printed with the CSP runs no script, loads no frame and fails
    the remote request; without the CSP (the control) the script's fetch
    lands and the frame's file is fetched. A meta refresh is another story
    the trial measured: it navigates with or without the CSP, which is why
    the reader escapes it before the page ever sees it."""
    from vsdd.cli.cmd_export import CSP, NEUTRAL_CSS, page

    hostile = (
        "the-report-marker\n"
        # An inline script: blocked by default-src 'none', so the image it
        # writes is never requested. (A fetch() of a file:// URL is blocked
        # by Chromium itself, so the script writes an image instead.)
        "<script>document.write('<img src=\"script-ran.png\">')</script>\n"
        "<iframe src=\"neighbour.txt\"></iframe>\n"
        "<img src=\"https://example.invalid/pixel.gif\">\n"
    )
    base = (project / "docs").resolve().as_uri() + "/"
    html = page(hostile, title="t", css=NEUTRAL_CSS, base=base)
    assert CSP in html
    (project / "docs" / "secret.txt").write_text("s3cret-contents\n", encoding="utf-8")
    (project / "docs" / "neighbour.txt").write_text("nb\n", encoding="utf-8")

    def printed_entries(markup: str, har: Path) -> tuple[list[str], list[dict]]:
        private = Path(tempfile.mkdtemp(prefix="vsdd-real-", dir=str(tmp_path)))
        page_path = private / "page.html"
        page_path.write_text(markup, encoding="utf-8")
        proc = subprocess.run(
            [
                "npx", "--no", "--", "playwright@1.65.1", "pdf",
                f"--save-har={har}", page_path.as_uri(), str(private / "out.pdf"),
            ],
            env=_env(tmp_path), capture_output=True, text=True, timeout=900,
            cwd=str(project),
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        entries = json.loads(har.read_text(encoding="utf-8"))["log"]["entries"]
        assert Path(private / "out.pdf").read_bytes().startswith(b"%PDF-")
        urls = [entry["request"]["url"] for entry in entries]
        return urls, entries

    inert_har = tmp_path / "inert.har"
    urls, entries = printed_entries(html, inert_har)
    # With the CSP the frame's file is never fetched, the script's fetch
    # never lands (the script did not run) and the remote image does not
    # succeed.
    assert not any(url.endswith("neighbour.txt") for url in urls), urls
    assert not any(url.endswith("script-ran.png") for url in urls), urls
    assert not any(
        "example.invalid" in entry["request"]["url"] and entry["response"]["status"] == 200
        for entry in entries
    ), urls

    # The control, the same page without the CSP: the script runs and the
    # frame's file is fetched. Removing the CSP from page() breaks the first
    # half of this test.
    without_csp = html.replace(CSP, "")
    assert CSP not in without_csp
    open_har = tmp_path / "open.har"
    urls, _entries = printed_entries(without_csp, open_har)
    assert any(url.endswith("script-ran.png") for url in urls), urls
    assert any(url.endswith("neighbour.txt") for url in urls), urls


_MXFILE = (
    '<mxfile><diagram name="Page-1"><mxGraphModel><root>'
    '<mxCell id="0"/><mxCell id="1" parent="0"/>'
    '<mxCell id="2" value="Hi" style="rounded=0;" vertex="1" parent="1">'
    '<mxGeometry width="120" height="60" as="geometry"/></mxCell>'
    "</root></mxGraphModel></diagram></mxfile>"
)


def test_exporters(project, tmp_path):
    """F7: a program that is there renders through the call, and one that is
    not answers no_exporter with exit 0 (D6). Each program found on the test
    process's PATH is wrapped onto the call's PATH, which the wrapper's
    resolution does not otherwise carry. drawio's first Electron start
    populates its caches and can outrun the engine's 90 s on a loaded
    machine, so its home is warmed until the warm file is whole, and one
    engine timeout is retried (WR-export-7)."""
    import shlex as shlex_module

    from vsdd.export.engine import complete

    env = _env(tmp_path)
    extras = tmp_path / "programs"
    extras.mkdir()
    found = set()
    for name in ("excalidraw", "drawio"):
        real = which(name)
        if real is None:
            continue
        wrapper = extras / name
        wrapper.write_text(f"#! /bin/sh\nexec {shlex_module.quote(real)} \"$@\"\n", encoding="utf-8")
        wrapper.chmod(wrapper.stat().st_mode | 0o111)
        found.add(name)
    if not found:
        pytest.skip("excalidraw and drawio are not installed on this machine")
    env["PATH"] = f"{extras}:{env['PATH']}"
    (project / "b.excalidraw").write_text("{}", encoding="utf-8")
    (project / "c.drawio").write_text(_MXFILE, encoding="utf-8")
    if "drawio" in found:
        # Warm the Electron caches under the call's HOME. Best effort: drawio
        # writes its export and then never exits (F7), so the warm-up ends
        # when the warm file is whole — merely present may still be a file
        # the engine cannot read — and its whole process group is stopped.
        warm_src = tmp_path / "warm.drawio"
        warm_src.write_text(_MXFILE, encoding="utf-8")
        warmer = subprocess.Popen(
            [str(extras / "drawio"), "--export", "--output",
             str(tmp_path / "warm.svg"), str(warm_src)],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            cwd=str(project), start_new_session=True,
        )
        try:
            for _ in range(240):
                if complete(tmp_path / "warm.svg", "svg"):
                    break
                if warmer.poll() is not None:
                    break
                time.sleep(1)
        finally:
            try:
                os.killpg(warmer.pid, signal.SIGTERM)
            except OSError:
                pass
            warmer.wait()
    for source, program in (("b.excalidraw", "excalidraw"), ("c.drawio", "drawio")):
        if program not in found:
            # An absent program is answered, not skipped: exit 0, the source
            # the deliverable, no_exporter (D6, plan 1.4's W8 row).
            proc = _vsdd(project, ["render", "diagram", source, "--json"], env)
            assert proc.returncode == 0, proc.stdout + proc.stderr
            result = json.loads(proc.stdout)
            assert result["ok"] is True and result["rendered"] is False, result
            assert result["reason"] == "no_exporter", result
            continue
        # drawio never exits after writing (F7); the engine stops it at the
        # settle and reads the whole file. One cold run may still time out:
        # the result is read first, the retry runs with --replace, and only
        # the final attempt is held to exit 0 and a rendered file.
        for attempt in range(2):
            argv = ["render", "diagram", source, "--json"]
            if attempt > 0:  # a timed-out call can have left a target
                argv.append("--replace")
            proc = _vsdd(project, argv, env)
            result = json.loads(proc.stdout) if proc.stdout.strip() else {}
            if attempt == 0 and proc.returncode != 0:
                assert result.get("reason") == "engine_timeout", (proc.returncode, result)
                continue
            assert proc.returncode == 0, proc.stdout + proc.stderr
            assert result["rendered"] is True, result
            assert Path(result["output"]).is_file()
            break
        else:  # pragma: no cover - the retry never rendered
            pytest.fail(f"{program}: the retry never rendered: {result}")
