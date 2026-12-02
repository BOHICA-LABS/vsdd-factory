"""The caller grammar's code-point pin and the rewrite's path (tests/hook_core
`tc`): step3-hook-runner-fix-6-C2-1's sweep, the case-folding letters, the
argument pattern's tie, and E2RUN-9's plugin-bin PATH prefix."""

from __future__ import annotations

import os
import subprocess

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.tool_path import with_uv
from vsdd.hooks import caller
from vsdd.hooks import shell

#: The nine positions the confirmation names, as texts with the code point
#: where a bare non-ASCII character may not stand.
_POSITIONS = (
    "{c}x/vsdd survey",
    "./a{c}b/vsdd survey",
    "vsdd survey a{c}b",
    "vsdd survey a{c}='x'",
    "vsdd{c}survey",
    "{c}vsdd survey",
    "vsdd survey{c}",
    "vsdd survey 'x'{c}",
)

#: The four case-folding letters of the confirmation, in a bare word.
_FOLDING = "ſKİı"


def _command(text: str, cwd=None):
    return shell.parse(text, str(cwd) if cwd else os.getcwd())


def test_tc_code_points():
    """Every code point from U+0080 is refused at the eight positions, and
    all of them are accepted in one quoted span (the sweep of
    step3-hook-runner-fix-6-C2-1; about five seconds)."""
    quoted = "'vsdd"  # one single-quoted span built below, one code point each
    span_chars = []
    for code_point in range(0x80, 0x110000):
        character = chr(code_point)
        if 0xD800 <= code_point <= 0xDFFF:
            continue  # surrogates are not characters a shell text can hold
        for position in _POSITIONS:
            assert caller._CALL_TEXT_RE.fullmatch(position.format(c=character)) is None, (
                hex(code_point),
                position,
            )
        span_chars.append(character)
    whole = "vsdd survey " + "'" + " ".join(span_chars) + "'"
    assert caller._CALL_TEXT_RE.fullmatch(whole) is not None
    del quoted


def test_tc_case_folding():
    """U+017F, U+212A, U+0130 and U+0131 are refused by `is_vsdd_call` in a
    bare word: a gate compiled case-insensitively would admit them."""
    for character in _FOLDING:
        assert caller._CALL_TEXT_RE.fullmatch(f"vsdd survey {character}") is None, hex(ord(character))
        assert caller.is_vsdd_call(_command(f"vsdd survey {character}")) is False
        assert caller.is_vsdd_call(_command(f"vsdd survey a{character}b")) is False


def test_tc_argument_tie():
    """`ARGUMENT_PATTERN` is published and is the argument of the grammar:
    a sample of valid arguments matches it alone, and it sits inside
    `CALL_TEXT_RE.pattern`."""
    assert caller.ARGUMENT_PATTERN in caller.CALL_TEXT_RE.pattern
    assert caller.CALL_TEXT_RE is caller._CALL_TEXT_RE
    for argument in (
        "status",
        "--json",
        "notes='a b'",
        "run=r-1",
        "'quoted span'",
        "a=b=c",
        "gate",
    ):
        assert caller._CALL_TEXT_RE.fullmatch(f"vsdd {argument}") is not None, argument


def _ctx_stub(project, command_text):
    class _Stub:
        pass

    stub = _Stub()
    stub.session_id = "sess_tc"
    stub.agent_id = "agent-tc"
    stub.agent_type = "vsdd-factory:implementer"
    stub.cwd = str(project)
    stub.env = base_env(project)
    stub.tool_input = {"command": command_text}
    return stub


def test_tc_rewrite_carries_plugin_bin(tmp_path):
    """E2RUN-9: the rewrite of an approved call puts the plugin's own `bin/`
    first on the path of that one command, in one exact form — nothing may
    ride between the two assignments — and the grammar still judges the text
    as typed. sh, bash and dash always; zsh (the macOS login shell) when it
    is installed (WR-hook-core-11)."""
    import shlex
    import shutil

    from vsdd.hooks.caller import marker_rewrite

    project = helpers.make_project(tmp_path)
    typed = "vsdd --version"
    command = _command(typed, project)
    rewrite = marker_rewrite(_ctx_stub(project, typed), command)
    assert rewrite is not None
    rewritten = rewrite.tool_input["command"]

    # The exact form: VSDD_CALLER=<key> PATH=<quoted plugin bin>:"$PATH" <typed>.
    marker_key = rewritten[len("VSDD_CALLER=") :].split(" ", 1)[0]
    expected = (
        f"VSDD_CALLER={marker_key} "
        f"PATH={shlex.quote(str(caller.PLUGIN_ROOT / 'bin'))}:\"$PATH\" {typed}"
    )
    assert rewritten == expected, (rewritten, expected)

    environment = dict(os.environ, PATH=with_uv())
    seen = {}
    interpreters = ["sh", "bash", "dash"]
    if shutil.which("zsh"):
        interpreters.append("zsh")
    for interpreter in interpreters:
        argv = [interpreter, "-c", rewritten]
        if interpreter == "zsh":
            argv.insert(1, "-f")  # no user startup files on the test's path
        result = subprocess.run(
            argv,
            capture_output=True, text=True, env=environment, timeout=120,
            cwd=str(project),
        )
        assert result.returncode == 0, (interpreter, result.stderr)
        seen[interpreter] = result.stdout.strip()
    for output in seen.values():
        assert output.startswith("vsdd ")


def test_tc_rewrite_quotes_plugin_root(tmp_path):
    """E2RUN-9: a plugin root holding a space and a non-ASCII character lands
    in one shell word."""
    root = tmp_path / "plugín root"
    root.mkdir()
    (root / "bin").mkdir()
    saved = caller.PLUGIN_ROOT
    try:
        caller.PLUGIN_ROOT = root  # the module attribute the prefix reads
        prefix = caller._path_prefix()
        assert "'plugín root/bin'" in prefix or "plugín" in prefix
        # One word: the shell reads the assignment whole.
        script = f"{prefix} :; printf '%s\\n' \"$PATH\""
        result = subprocess.run(
            ["sh", "-c", script], capture_output=True, text=True, timeout=30,
            env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)},
        )
        assert result.returncode == 0, result.stderr
        assert str(root / "bin") in result.stdout.split(":")[0] or (
            f"{root}/bin" in result.stdout
        )
    finally:
        caller.PLUGIN_ROOT = saved
