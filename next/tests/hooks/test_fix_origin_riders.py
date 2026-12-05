"""The hooks-side tests of the round fix-origin-riders.

ORCH-56: the ask path of ``emit`` resolves the registered name through the
family resolver ``vsdd.cli.dispatch.resolve_prefix``, which imports only the
``cmd_`` modules of the call's first word — the rule ``dispatch._resolve``
finds a command by, quiet where ``_resolve`` is loud — never the dispatcher's
whole table, whose import costs seconds under load for 44 ``cmd_`` modules.
"""

import json
import subprocess
import sys

from tests.hooks.runner_helpers import PLUGIN

from vsdd.cli import dispatch
from vsdd.hooks import emit as emit_module


def _os_path() -> str:
    import os

    return os.environ.get("PATH", "/usr/bin:/bin")


def test_ask_path_imports_only_the_calls_family():
    """After an ask for ``vsdd retire X`` the process holds no ``cmd_`` module
    outside the retire family (ORCH-56). A fresh process: the suite imports
    the whole table elsewhere, so only a new interpreter measures what the
    ask itself imports."""
    code = (
        "import json, sys\n"
        "import vsdd.hooks.emit as emit\n"
        "name = emit._asked_vsdd_name('vsdd retire STORY-7 --json')\n"
        "mods = sorted(m for m in sys.modules if '.cmd_' in m)\n"
        "print(json.dumps({'name': name, 'mods': mods}))\n"
    )
    proc = subprocess.run(
        [sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=60,
        env={"PYTHONPATH": str(PLUGIN / "py"), "PATH": _os_path(),
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert proc.returncode == 0, proc.stderr
    answer = json.loads(proc.stdout)
    assert answer["name"] == "vsdd retire", answer
    strangers = [
        one for one in answer["mods"]
        if not one.rsplit(".", 1)[-1].startswith("cmd_retire")
    ]
    assert not strangers, strangers


def test_the_asked_name_is_the_dispatchers_own_for_every_tuple():
    """The resolver answers the dispatcher's own words for every registered
    word tuple: the longest registered prefix, whatever the table holds
    (ORCH-56). The whole table is imported here on purpose — this test is
    the equivalence's yardstick, not the ask path's measure."""
    table = dispatch.commands()
    assert table
    for words in table:
        for text in (" ".join(["vsdd", *words]), " ".join(["vsdd", *words, "--json"])):
            assert emit_module._asked_vsdd_name(text) == " ".join(["vsdd", *words]), text


def test_the_resolver_never_raises():
    """A word no family holds and an empty tuple give ``()``: the ask path's
    resolver is quiet where ``_resolve`` would refuse (ORCH-56)."""
    assert dispatch.resolve_prefix(("no-such-word-anywhere",)) == ()
    assert dispatch.resolve_prefix(()) == ()


def test_the_resolver_survives_broken_modules_and_packages(tmp_path, monkeypatch):
    """A module that fails to import is no name, and a package that fails to
    import is no package: ``resolve_prefix`` answers ``()`` or skips, never a
    raise (ORCH-56). Both guard branches, which the hook's ask path leans
    on while the person waits."""
    (tmp_path / "fakecmds").mkdir()
    (tmp_path / "fakecmds" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "fakecmds" / "cmd_zap.py").write_text(
        "raise ImportError('the zap probe fails to import')\n", encoding="utf-8")
    (tmp_path / "fakecmds" / "cmd_zip.py").write_text(
        "from vsdd.cli.dispatch import Command\n"
        "\n"
        "\n"
        "def _run(invocation, namespace):\n"
        "    raise AssertionError('never run')\n"
        "\n"
        "\n"
        "COMMANDS = (Command(('zip',), 'the zip probe', _run),)\n",
        encoding="utf-8")
    (tmp_path / "badpkg").mkdir()
    (tmp_path / "badpkg" / "__init__.py").write_text(
        "raise ImportError('the badpkg probe fails to import')\n", encoding="utf-8")
    (tmp_path / "pkg_rt").mkdir()
    (tmp_path / "pkg_rt" / "__init__.py").write_text(
        "raise RuntimeError('rt')\n", encoding="utf-8")
    (tmp_path / "pkg_syn").mkdir()
    (tmp_path / "pkg_syn" / "__init__.py").write_text(
        "def (:", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))

    # the broken module of a healthy package is skipped: the family's healthy
    # registration still answers, the broken one is no name and no fault
    assert dispatch.resolve_prefix(("zap", "x"), packages=("fakecmds",)) == ()
    assert dispatch.resolve_prefix(("zip", "x"), packages=("fakecmds",)) == ("zip",)
    # the package whose own import fails is no package at all
    assert dispatch.resolve_prefix(("zip",), packages=("badpkg",)) == ()
    # a package that fails to import by any fault -- a module-level raise of
    # any kind, a file that does not parse -- is no package either, the same
    # rule the guard around _load_command keeps (fix-origin-riders-C2-1)
    assert dispatch.resolve_prefix(("zip",), packages=("pkg_rt",)) == ()
    assert dispatch.resolve_prefix(("zip",), packages=("pkg_syn",)) == ()
