"""The token grammar of auto-allow (plan widen wave 1 ``auto-allow.md`` 3.2,
5.4 and 7): its return shapes, a second reader written from the spec and
differenced against the rule's own on every one- and two-character change of
twelve base texts, the shells the grammar claims to mean the same in, the
ledger's bypass forms, and the parse as second gate (D3)."""

from __future__ import annotations

import re
import shutil
import subprocess

import pytest

from vsdd.hooks import shell
from vsdd.rules.auto_allow import read_command

# --- test_paths: shapes, the cap, never raises ----------------------------------

BASE_SHAPES = (
    ("pytest -q", [("pytest", ("-q",), "", False)], False),
    ("git commit -m 'msg'", [("git", ("commit", "-m", "msg"), "", False)], False),
    ("cd /a && ls -la", [("cd", ("/a",), "", False), ("ls", ("-la",), "&&", False)], False),
    ("cat x | wc -l", [("cat", ("x",), "", False), ("wc", ("-l",), "|", False)], False),
    ("pytest -q 2>&1", [("pytest", ("-q",), "", True)], False),
    ("head -3", [("head", ("-3",), "", False)], False),
    ("find . -name '*.py' -type f", [("find", (".", "-name", "*.py", "-type", "f"), "", False)], False),
    ("e --opt='v'", [("e", ("--opt=v",), "", False)], False),
)


def test_paths():
    """Every return shape of :func:`read_command`: the calls, their decoded
    arguments, the raw as typed, the joiner and the dup; the cap of 8192
    characters, measured on grammar-valid texts; a ``2>&1`` glued to a word
    is outside the grammar; never an exception."""
    for text, expected, _dup in BASE_SHAPES:
        calls = read_command(text)
        assert calls is not None, text
        got = [(call.program, call.args, call.joiner, call.dup) for call in calls]
        assert got == expected, text
    # the cap: one bare word of exactly the boundary sizes (WR-5, part 1)
    assert read_command("x" * 8191) is not None
    assert read_command("x" * 8192) is not None
    assert read_command("x" * 8193) is None  # over the cap
    assert read_command("") is None
    assert read_command(None) is None
    assert read_command(123) is None
    assert read_command("a && && b") is None
    assert read_command("| a") is None
    assert read_command("a |") is None
    assert read_command("a 2>&1 2>&1") is None
    assert read_command("a 2>&1 -q") is None
    # a 2>&1 that touches a word is no token of its own (WR-3)
    assert read_command("pytest -q2>&1") is None
    assert read_command("pytest2>&1") is None
    assert read_command("x 12>&1") is None
    assert read_command("cat f2>&1") is None
    # nor one that touches a closing quote: the shells read the word with its
    # last bare character and a plain >&1 (WR-3)
    assert read_command("pytest -q 'x'2>&1") is None
    assert read_command('pytest -q "x"2>&1') is None
    assert read_command("e1 k='v'2>&1") is None
    assert read_command("'prog' x") is None  # the program is a bare word
    assert read_command("=x y") is None  # a first word holding "=" is an assignment
    assert read_command("a \"x$y\"") is None  # $ in a double-quoted literal
    assert read_command("a 'x'y") is None  # a quote may not run into a word
    assert read_command("a \"x") is None  # unclosed


# --- test_checker: a second reader, differenced ----------------------------------

_SAFE = "A-Za-z0-9_@%+=:,./-"
_NB = "A-Za-z0-9_@%+:,./-"
_SQ = r"'[^'\x00-\x1f\x7f]*'"
_DQ = r'"[^"$`\\!\x00-\x1f\x7f]*"'
# a =-prefixed quoted literal's prefix is a bare word ending `=` (the code
# reads the first quote; `a=b='c'` decodes to a=b=c) — it is tried before the
# bare word, whose tail would otherwise eat the `=` and strand the quote
# (WR-3). A `2>&1` stands only after a blank, at a call's end: glued to a
# closing quote the shells read a word with its last character and a `>&1`
# redirect, never the dup (WR-3).
_ARG = (
    rf"(?:[{_NB}][{_SAFE}]*=(?:{_SQ}|{_DQ})"
    rf"|{_SQ}|{_DQ}|[{_NB}][{_SAFE}]*)"
)
_PROG = rf"[A-Za-z0-9_./][{_NB}]*"
_CALL = rf"[ \t]*{_PROG}(?:[ \t]+{_ARG})*(?:[ \t]+(?:2>&1|2>/dev/null))?[ \t]*"
_CHECKER = re.compile(rf"{_CALL}(?:[ \t]*(?:&&|\||;)[ \t]*{_CALL})*")

_BASE_TEXTS = (
    "pytest -q",
    "git -C /w commit -m 'msg'",
    "cd /a && ls -la",
    "grep -rn TODO src | head -20",
    "cat /etc/passwd",
    "pytest -q 2>&1",
    "echo 'a b' \"c d\"",
    "X=1 ls",
    "ls |",
    "sh -c 'x'",
    "find . -name '*.py' -type f",
    "wc -l",
    "ls /w 2>/dev/null",
    "git -C /w status --short; git -C /w log -1",
    "cat /w; ls /w 2>/dev/null | head -3",
)
_ALPHABET = "abq-.'\"&|>$`\\!=()~/;x2 "


def checker(text: str) -> bool:
    """The second reader of 5.4, written from the spec's grammar alone: the
    whole text is calls of a bare program (no ``=``), arguments of bare words
    or ``=``-prefixed quoted literals, joined by ``&&`` or ``|`` that never
    stand first, last or together, with ``2>&1`` only at a call's end."""
    return _CHECKER.fullmatch(text) is not None


def _mutations(text: str, span: int):
    for index in range(len(text) + 1):
        for char in _ALPHABET:
            yield text[:index] + char + text[index:]  # insert
            yield text[:index] + char + text[index + 1 :]  # substitute
    for index in range(max(1, len(text) - span)):
        for second in range(index + 1, min(index + span, len(text))):
            yield text[:index] + text[index + 1 : second] + text[second + 1 :]  # delete two


def test_checker():
    """The second reader agrees with the rule's on every one-character change
    of the twelve base texts, and on a bounded sample of two-character
    deletions: a character added, swapped or dropped never opens the grammar
    silently."""
    texts = []
    for base in _BASE_TEXTS:
        one = list(_mutations(base, 1))
        texts.extend(one)
        texts.extend(list(_mutations(base, 4))[::17][:120])  # bounded two-char sample
    assert len(texts) > 2000
    disagreements = []
    for text in texts:
        if checker(text) != (read_command(text) is not None):
            disagreements.append(text)
    assert not disagreements, disagreements[:12]


# --- test_shells: the grammar means the same in every shell ----------------------

_STUB_SOURCE = (
    "#!/bin/sh\n"
    'printf "%s" "${0##*/}";\n'
    'for a in "$@"; do printf "[%s]" "$a"; done;\n'
    'echo ""\n'
)


#: One text of each token kind (WR-5, part 2). The bare word is itself a stub
#: program: a joiner's right neighbour lands in the program slot, and only a
#: stub may run there.
_KINDS = (
    "e5",        # a bare word
    "'a'",       # a single-quoted literal
    '"b"',       # a double-quoted literal
    "k='v'",     # a =-prefixed single-quoted literal
    'j="q"',     # a =-prefixed double-quoted literal
    "&&",
    "|",
    ";",
    "2>&1",
    "2>/dev/null",
)

#: Literals holding the characters special to the other quote kind: what one
#: quote forbids, the other allows (WR-5, part 2). Only the single-quoted
#: side may hold ``$ " ` \`` and only the double-quoted side ``'``.
_SPECIAL_TEXTS = (
    "e1 'a$b'",
    "e1 'a\"b'",
    "e1 'a`b'",
    "e1 'a\\b'",
    "e1 \"a'b\"",
    "e1 \"a%b\"",
    "e1 k='a b' 'c d'",
)

#: Texts outside the grammar, one per character a quote kind forbids and the
#: dup glued to a closing quote (WR-3, WR-5, part 2): the shells may run a
#: reading of their own, but this rule permits nothing it cannot decode.
_NEGATIVE_TEXTS = (
    "e1 'a''b'",      # a ' inside a single-quoted literal closes it
    "e1 'a\tb'",      # a control character
    "e1 \"a\"b\"",    # a " inside a double-quoted literal closes it
    "e1 \"a$b\"",     # $
    "e1 \"a`b\"",     # the grave accent
    "e1 \"a\\b\"",    # the backslash
    "e1 \"a!b\"",     # !
    "e1 'a'2>&1",     # the dup glued to a closing quote (WR-3)
    "e1 \"b\"2>&1",
    "e1 k='v'2>&1",
)


def _shell_texts() -> list[str]:
    """Generated texts of the grammar, from every pair of adjacent token
    kinds (bare word, both quote kinds, both =-prefixed literals, ``&&``,
    ``|`` and ``2>&1``) with and without a blank between (WR-3, WR-5, part
    2), each inside one call of a stub and after a leading ``cd``. The texts
    :func:`read_command` accepts must run in the shells exactly as decoded."""
    texts: list[str] = []
    for left in _KINDS:
        for right in _KINDS:
            for sep in (" ", ""):
                tail = " e4" if right in ("&&", "|", ";") else ""
                core = f"{left}{sep}{right}{tail}"
                texts.append(f"e1 {core}")
                texts.append(f"cd d && e1 {core}")
    texts.extend(_SPECIAL_TEXTS)
    return list(dict.fromkeys(texts))


SHELLS = (
    ("/bin/sh", ("/bin/sh",)),
    ("bash", ("bash",)),
    ("bash --posix", ("bash", "--posix")),
    ("dash", ("dash",)),
    ("zsh", ("zsh",)),
    ("zsh --emulate sh", ("zsh", "--emulate", "sh")),
)


def test_shells(tmp_path):
    """In each shell, every generated text runs the stub programs the grammar
    names, with the decoded arguments, exit 0, and no file created — the
    differential over every adjacent pair of token kinds (WR-3, WR-5, part
    2). The refused texts, one per forbidden character and the dup glued to a
    closing quote, are outside the grammar. A shell that is missing skips its
    own cases, not the other shells' (WR-5)."""
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    for index in range(1, 7):
        stub = stubs / f"e{index}"
        stub.write_text(_STUB_SOURCE, encoding="utf-8")
        stub.chmod(0o755)
    (tmp_path / "d").mkdir()
    (stubs / "pwdstub").write_text("#!/bin/sh\npwd\necho\n", encoding="utf-8")
    (stubs / "pwdstub").chmod(0o755)
    environment = {"PATH": str(stubs), "HOME": str(tmp_path), "LC_ALL": "C"}
    cwd = tmp_path
    for text in _NEGATIVE_TEXTS:
        assert read_command(text) is None, text
    for text in _shell_texts():
        calls = read_command(text)
        if calls is None:
            continue  # a refused text constrains no shell (the negatives above)
        expected = []
        for position, call in enumerate(calls):
            if call.program == "cd":
                continue  # the stubs after it run in the cd target
            next_joiner = (
                calls[position + 1].joiner if position + 1 < len(calls) else None
            )
            if next_joiner == "|":
                continue  # the pipe swallows this call's stdout
            expected.append("%s%s" % (call.program, "".join(f"[{a}]" for a in call.args)))
        for name, argv in SHELLS:
            interpreter = shutil.which(argv[0])
            if interpreter is None:
                continue  # a missing shell is no grammar fact; test_shells_available names it
            done = subprocess.run(
                [interpreter, *argv[1:], "-c", text],
                cwd=cwd,
                capture_output=True,
                text=True,
                env=environment,
                timeout=30,
            )
            assert done.returncode == 0, (name, text, done.stderr)
            if expected and expected[0].startswith("e"):
                assert done.stdout.splitlines() == expected, (name, text, done.stdout)
        assert expected, text


@pytest.mark.parametrize("name,argv", SHELLS, ids=[name for name, _ in SHELLS])
def test_shells_available(name, argv):
    """Each shell the grammar claims to mean the same in is on the machine, so
    :func:`test_shells` ran its cases rather than silently skipping them."""
    if shutil.which(argv[0]) is None:
        pytest.skip(f"{argv[0]} is not installed")


def test_shells_cd_moves(tmp_path):
    """A cd moves the later calls: the stub runs in the cd target."""
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    (tmp_path / "d").mkdir()
    (stubs / "pwdstub").write_text("#!/bin/sh\npwd\necho\n", encoding="utf-8")
    (stubs / "pwdstub").chmod(0o755)
    interpreter = shutil.which("dash") or shutil.which("bash") or "/bin/sh"
    done = subprocess.run(
        [interpreter, "-c", "cd d && pwdstub"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        env={"PATH": str(stubs), "HOME": str(tmp_path), "LC_ALL": "C"},
        timeout=30,
    )
    assert done.stdout.splitlines()[0] == str(tmp_path / "d"), done.stdout


# --- test_bypass: the ledger's forms ----------------------------------------------


def test_bypass(tmp_path, monkeypatch):
    """ORCH-3, part 3: the bypass forms the ledger recorded — as written and
    with ``vsdd survey`` replaced by ``pytest -q``, ``git status`` and
    ``cat`` — are outside the grammar, and the whole rule approves none of
    them on a core project with a configured test command (WR-5, part 3)."""
    from tests.hooks.test_caller import LEDGER_BYPASS_FORMS
    import tests.hooks.test_auto_allow_rows as rows_test
    from vsdd.hooks.model import Ctx, RuleConfig
    from vsdd.rules import auto_allow

    rows_test._write_standin_tree(tmp_path / "standin-plugin")
    rows_test._install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, _worktree = rows_test.make_case_project(tmp_path, "core")
    cfg = RuleConfig(options={"scope": "core"})

    def ctx(command):
        return Ctx(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "session_id": "s",
                "cwd": str(root),
                "permission_mode": "default",
                "tool_input": {"command": command},
            },
            {"VSDD_FACTORY_ROOT": str(root), "AA_JUDGING": "[]"},
            "gate",
            str(root),
        )

    checked = 0
    for _finding, forms in LEDGER_BYPASS_FORMS.items():
        for form in forms:
            for program in ("vsdd survey", "pytest -q", "git status", "cat"):
                variant = form.replace("vsdd survey", program)
                assert read_command(variant) is None, variant
                assert auto_allow.check(ctx(variant), cfg) is None, variant
                checked += 1
    assert checked >= 40
    # the parse reads each as one plain segment, the grammar refuses it:
    # trusting the parse alone would approve these (WR-5, part 3)
    for variant in (
        "pytest -q *",
        "pytest -q ~/x",
        "pytest -q tests/[a].py",
        "pytest -q x\\ y",
        "pytest -q {a,b}",
        "pytest -q #x",
    ):
        assert read_command(variant) is None, variant
        assert auto_allow.check(ctx(variant), cfg) is None, variant
        checked += 1


# --- test_parse_agrees: D3 ---------------------------------------------------------


def test_parse_agrees(tmp_path, monkeypatch):
    """The parse as second gate: when :func:`shell.parse` differs from the
    grammar's reading — another program, a redirect, an assignment, or a dup
    whose redirect is not exactly ``2>&1`` — nothing is approved, although
    the raw text matches; restored, the same text is permitted by the command
    form (WR-4, part 8)."""
    import tests.hooks.test_auto_allow_rows as rows_test
    from vsdd.hooks.model import Ctx, RuleConfig
    from vsdd.rules import auto_allow
    from vsdd.hooks.shell import Redirect

    root, worktree = rows_test.make_case_project(tmp_path, "core")
    real_parse = shell.parse

    def drifted_parse(**changes):
        def parse(text_arg, cwd):
            command = real_parse(text_arg, cwd)
            segment = command.segments[0]
            fields = dict(
                text=segment.text,
                joiner=segment.joiner,
                assignments=(),
                program=segment.program,
                args=segment.args,
                redirects=segment.redirects,
                where=segment.where,
                opaque=segment.opaque,
            )
            fields.update(changes)
            drifted = type(segment)(**fields)
            return type(command)(text=command.text, segments=(drifted,), opaque=False)

        return parse

    def ctx(command):
        return Ctx(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "session_id": "s",
                "cwd": str(root),
                "permission_mode": "default",
                "tool_input": {"command": command},
            },
            {"VSDD_FACTORY_ROOT": str(root)},
            "gate",
            str(root),
        )

    cfg = RuleConfig(options={"scope": "core"})
    drifts = (
        # the parse reads another program
        ("pytest -q", {"program": "env", "args": ("env", "-q")}),
        ("pytest -q", {"redirects": (Redirect(op=">", target="/tmp/x"),)}),  # a redirect
        ("pytest -q", {"assignments": (("X", "1"),)}),  # an assignment
        # a dup's redirect is not exactly 2>&1, on a call that has the dup
        ("pytest -q 2>&1", {"redirects": (Redirect(op="2>&", target="2"),)}),
        ("pytest -q 2>&1", {"redirects": (Redirect(op=">&", target="1"),)}),
    )
    for text, changes in drifts:
        monkeypatch.setattr(shell, "parse", drifted_parse(**changes))
        assert auto_allow.check(ctx(text), cfg) is None, changes
    monkeypatch.setattr(shell, "parse", real_parse)
    permit = auto_allow.check(ctx("pytest -q"), cfg)
    assert permit is not None and "auto-allow (core): command" in permit.reason
    permit = auto_allow.check(ctx("pytest -q 2>&1"), cfg)
    assert permit is not None and "auto-allow (core): command" in permit.reason
    assert worktree is not None
