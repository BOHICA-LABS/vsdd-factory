"""The cross test of `config-set` and `origin-verdict` (wave 3, ORDER section
6.1, need 14's loader half; the plan's X): ``vsdd config set
hooks.rules.script-origin.strength advise`` is refused, the file unchanged —
the loader's D7 branch, through the real command on a person's terminal."""

from __future__ import annotations

import json
import os
import pty
import subprocess
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"


def _write_project(root: Path) -> None:
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")


def _vsdd(root: Path, *args: str) -> subprocess.CompletedProcess:
    """One real ``vsdd`` call through the launcher, on a person's terminal:
    ``config set`` is person-only (the tool's decision 2), so the call's
    stdin is a pseudo-terminal."""
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["VSDD_EVENTS_DIR"] = str(root / ".factory" / "local" / "events")
    master, slave = pty.openpty()
    try:
        return subprocess.run(
            ["sh", str(PLUGIN / "py" / "launch.sh"), "cli", *args],
            capture_output=True, text=True, cwd=str(root), env=environment,
            stdin=slave, timeout=120,
        )
    finally:
        os.close(master)
        os.close(slave)


def test_config_set_refuses_the_locked_rule(tmp_path, monkeypatch):
    """The set of a ``script-origin`` key is refused with the loader's D7
    message, and the file keeps its bytes."""
    _write_project(tmp_path)
    before = (tmp_path / ".factory" / "factory.toml").read_text(encoding="utf-8")

    result = _vsdd(
        tmp_path, "config", "set", "hooks.rules.script-origin.strength", "advise", "--json"
    )
    body = json.loads(result.stdout) if result.stdout.strip() else {}
    assert body.get("ok") is False, (result.stdout, result.stderr)
    detail = json.dumps(body)
    assert "script-origin" in detail, detail
    assert "takes no key" in detail and "remove the table" in detail, detail
    assert (tmp_path / ".factory" / "factory.toml").read_text(encoding="utf-8") == before

    # The loader's answer, straight: the same refusal the command relayed.
    monkeypatch.syspath_prepend(str(PLUGIN / "py"))
    from vsdd import config

    loaded = config.loads(before, tmp_path / ".factory" / "factory.toml")
    loaded_apply = config.loads(
        before + '[hooks.rules.script-origin]\nstrength = "advise"\n',
        tmp_path / ".factory" / "factory.toml",
    )
    assert "script-origin" in loaded_apply.hook_problems
    assert "script-origin" not in loaded.hook_problems
