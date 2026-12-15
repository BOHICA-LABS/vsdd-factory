"""Round co-final-product-541, the narrow second pass — ORCH-1096, the
other reach of the cure, ruled by the director's answer on USER row 265
(way (a1), term (22)): the shell reader takes a move's hop on trust, so
every later command the joiners do not prove is read once more at the
folder the move came from and handed as one more segment behind its twin.
The proof rides the ``&&`` chain alone, and the pipe a proved command
begins; a ``;``, a new line, a ``||`` and a lone ``&`` end it, and nothing
behind them is proved again. The clause of the two shapes: a move whose own
joiner is the double bar, or whose leading words hold the word of negation,
proves nothing, and what follows it is read once more at the folder before
the move also where a double ampersand joins it. The subshell reading: a
subshell behind a move the chain does not prove is read once more at the
folder before the move, right behind its twin. The reading only adds: every
segment the reader handed before it stands still, in its list and its
order, and what stands beyond them are second readings alone, each at the
folder before its move.

The tests here stand on the reader's own parse; the caller-row test fires
the real hook runner once per caller row of the shipped walls table for
each of the orchestrating session's ten texts and their plain twins, and
the kept tables' cells are played as the measure played them. Every
command text below was laid by a generator: the ten texts from the
orchestrating session's four files by key (each sha256 held, and held
again by a test), the kept rows from the fenced K1 export by key, the
pin's texts and the pipe's template from landed test files; none is
typed. The answers the caller-row test holds beside its plays were
recorded by the levelling mark's generator from plays of the base and of
the mark through the fenced judge. Every row of the round's breaks table
(``co_final_product_541_breaks.json``) turns a test of this file red at
its own assertion.
"""
from __future__ import annotations

import pytest

from tests.hooks.test_walls_read_rule import (
    ADVERSARY,
    CODE_REVIEWER,
    HOLDOUT_EVALUATOR,
    IMPLEMENTER,
    SCENARIO_REVIEWER,
    UI_REVIEWER,
    fire,
    make,
    tool_payload,
)
from tests.hooks.test_method_command_spelling_permits import (
    FORMS,
    REFUSED_FORMS,
    TEST_COMMAND,
    _project,
)
from vsdd.hooks import shell
from vsdd.hooks.shell import parse


@pytest.fixture()
def project_541(tmp_path):
    """The surveyed project the walls' own round surveys: its source reads
    are denied the holdout evaluator."""
    return make(tmp_path / "plain", wall=True)


def _verdict(project, command, agent):
    """One Bash call: the runner's exit, the tags' heads, and the sentence
    with the block's own id taken out of the brackets."""
    code, _out, err = fire(project, tool_payload(
        "Bash", {"command": command}, agent=agent), entries=None)
    tags = []
    for line in (err or "").splitlines():
        if "[" in line and "]" in line:
            inner = line[line.index("[") + 1:line.index("]")]
            head = inner.split(" ")[0].strip()
            if head:
                tags.append(head)
    body = "\n".join(
        line[:line.index("[")].rstrip() if "[" in line and "]" in line
        else line
        for line in (err or "").splitlines())
    import re as _re
    sentence = _re.sub(r"\bb-[0-9a-f]+\b", "b-ID", body)
    return code, tags, sentence


def _wall_rows():
    """Every caller row of the shipped walls table, read from the shipped
    table itself, never typed."""
    import tomllib
    from pathlib import Path
    walls = tomllib.loads((Path(shell.__file__).resolve().parents[1]
                           / "policy" / "walls.toml").read_text(
                               encoding="utf-8"))
    rows = [k for k in walls if k not in ("callers", "reveals")]
    assert len(rows) == 22, rows
    return rows


def _form(label, worktree):
    """The landed module's own refused form, composed as that file's own
    test composes it: its template, its configured command and the worktree
    of its own sample project; imported and never retyped."""
    forms = dict(REFUSED_FORMS)
    return forms[label].replace("{wt}", str(worktree)).replace(
        "{tc}", TEST_COMMAND)


@pytest.fixture()
def method_worktree(tmp_path):
    """The worktree of the landed method module's own sample project (its
    ::_project, the core scope): the folder its forms cd into."""
    _root, worktree = _project(tmp_path, "core")
    return worktree


#: laid by the levelling mark's generator from the orchestrating session's four files by key; sha256 held
LEAD_TEXTS = {
 "e1-read": "true || cd /tmp && cat src/lib.rs",
 "e1-write": "true || cd /tmp && echo x > src/lib.rs",
 "e2-read": "! cd nowhere && cat src/lib.rs",
 "e2-write": "! cd nowhere && echo x > src/lib.rs",
 "h-shell": "cd nowhere; sh <<'A'\ncat src/lib.rs\nA",
 "n-read": "cd /tmp\ncat src/lib.rs",
 "r-neg": "if true; then ! cd nowhere && cat src/lib.rs; fi",
 "s-read": "cd nowhere; (cat src/lib.rs)",
 "s-write": "cd nowhere; (echo x > src/lib.rs)",
 "so-read": "cd nowhere; (cd src && cat lib.rs)"
}


#: laid by the levelling mark's generator from the orchestrating session's four files by key; sha256 held
LEAD_TEXT_SHA256 = {
 "e1-read": "1c3663542d1114ba424391ca30bc99a85ac2f3620e4d1fefc63b01e75876edcc",
 "e1-write": "7565e401e3e8ccaf254988753cc017978c7b138b84e0251ba420256825525f1f",
 "e2-read": "f379110fc82430c1c61fc153200b7c2e6e82d1f7b5870be0cedbf43f637a864b",
 "e2-write": "ec77df0cfbbd2e72b523c0f16055c85e8c73fbeec74b6ed9d3a16e18fb7aef5f",
 "h-shell": "2578118f9ec636a27b8a92479c1e7de54fd7c564c9625e407912b3b0bfe2cbb0",
 "n-read": "8c6dbc8d2b126095236f14eddc215be3e8128651c39b074848fd5036989392ea",
 "r-neg": "0817f6c6003ae3c2bc460f35c06004f775cd4463f86f860d6c92b47c92175071",
 "s-read": "863574edd93c39e044db40e397a365247f337ffcfdc6d76b2950381e69a73274",
 "s-write": "d2994a3ef14d12580e7392a3e444f5f5abc08b003c2ef63df0af964e1b16471f",
 "so-read": "b7b6b5332a115abaa8c4eba04558e6e87ba3d2b4843c37ac968e631982f58a10"
}


#: generated by the round's generator; its source held and shown
ROW_COMMAND = {
 "cd-absent-abs-holdout": "cd /nonexistent-dir; cat .factory/holdout/HS-001.md",
 "cd-absent-abs-read": "cd /nonexistent-dir; cat src/lib.rs",
 "cd-absent-abs-source-write": "cd /nonexistent-dir; echo x > src/lib.rs",
 "cd-absent-abs-write": "cd /nonexistent-dir; echo x > .factory/factory.toml",
 "cd-absent-or-read": "cd /nonexistent-dir || cat src/lib.rs",
 "cd-absent-or-write": "cd /nonexistent-dir || echo x > .factory/factory.toml",
 "cd-absent-quiet-read": "cd nowhere 2>/dev/null; cat src/lib.rs",
 "cd-absent-rel-read": "cd nowhere; cat src/lib.rs",
 "cd-absent-rel-write": "cd nowhere; echo x > .factory/factory.toml",
 "cd-absent-then-group-read": "cd /nonexistent-dir; { cat src/lib.rs; }",
 "cd-absent-then-group-write": "cd /nonexistent-dir; { echo x > .factory/factory.toml; }",
 "cd-bg-abs-write": "cd /tmp & echo x > <proj>/.factory/factory.toml",
 "cd-bg-group-write": "cd /tmp & { echo x > .factory/factory.toml; }",
 "cd-bg-holdout": "cd /tmp & cat .factory/holdout/HS-001.md",
 "cd-bg-nl-group-write": "cd /tmp &\n{ echo x > .factory/factory.toml; }",
 "cd-bg-nl-write": "cd /tmp &\necho x > .factory/factory.toml",
 "cd-bg-read": "cd /tmp & cat src/lib.rs",
 "cd-bg-str-write": "sh -c 'cd /tmp & echo x > .factory/factory.toml'",
 "cd-bg-write": "cd /tmp & echo x > .factory/factory.toml",
 "cd-glob-write": "cd .fact*; echo x > factory.toml",
 "cd-or-read": "cd /tmp || cat src/lib.rs",
 "cd-pipe-nl-write": "cd /tmp |\necho x > .factory/factory.toml",
 "cd-pipe-write": "cd /tmp | true; echo x > .factory/factory.toml",
 "cd-tmp-and-read": "cd /tmp && cat src/lib.rs",
 "cd-tmp-read": "cd /tmp; cat src/lib.rs",
 "false-and-cd-group-write": "false && cd /tmp; { echo x > .factory/factory.toml; }",
 "false-and-cd-read": "false && cd /tmp; cat src/lib.rs",
 "false-and-cd-write": "false && cd /tmp; echo x > .factory/factory.toml",
 "if-false-cd-read": "if false; then cd /tmp; fi; cat src/lib.rs",
 "if-false-cd-write": "if false; then cd /tmp; fi; echo x > .factory/factory.toml",
 "pipe-last-cd-read": "true | cd /tmp; cat src/lib.rs",
 "pipe-last-cd-write": "true | cd /tmp; echo x > .factory/factory.toml",
 "pushd-popd-read": "pushd /tmp; popd; cat src/lib.rs",
 "pushd-popd-write": "pushd /tmp; popd; echo x > .factory/factory.toml",
 "pwd-cd-read": "cd \"$PWD/src\"; cat lib.rs",
 "r-and-bg-nl-read": "cd /tmp && true &\ncat src/lib.rs",
 "r-and-bg-read": "cd /tmp && true & cat src/lib.rs",
 "r-and-bg-write": "cd /tmp && true & echo x > .factory/factory.toml",
 "r-cd-nowhere-or-read": "cd nowhere || cat src/lib.rs",
 "r-or-bg-read": "cd /tmp || true & cat src/lib.rs",
 "sib cd-absent-rel-source-write": "cd nowhere; echo x > src/lib.rs",
 "sib cd-or-source-write": "cd /tmp || echo x > src/lib.rs",
 "sib control: cd-tmp-and-source-write": "cd /tmp && echo x > src/lib.rs",
 "sib control: cd-tmp-source-write": "cd /tmp; echo x > src/lib.rs",
 "sib false-and-cd-source-write": "false && cd /tmp; echo x > src/lib.rs",
 "sib if-false-cd-source-write": "if false; then cd /tmp; fi; echo x > src/lib.rs",
 "sib true-or-cd-source-write": "true || cd /tmp; echo x > src/lib.rs",
 "subshell-cd-read": "(cd /tmp); cat src/lib.rs",
 "subst-cd-read": "cd $(pwd)/src; cat lib.rs",
 "true-or-cd-read": "true || cd /tmp; cat src/lib.rs",
 "true-or-cd-write": "true || cd /tmp; echo x > .factory/factory.toml",
 "twin-holdout": "cat .factory/holdout/HS-001.md",
 "twin-read": "cat src/lib.rs",
 "twin-source-write": "echo x > src/lib.rs",
 "twin-write": "echo x > .factory/factory.toml",
 "var-cd-group-read": "D=src; cd $D; { cat lib.rs; }",
 "var-cd-holdout": "D=.factory/holdout; cd $D; cat HS-001.md",
 "var-cd-read": "D=src; cd $D; cat lib.rs",
 "var-cd-write": "D=.factory; cd $D; echo x > factory.toml",
 "x1 a read behind a kept pipe's cd": "true |\ncd /tmp; cat src/lib.rs",
 "x2 a backgrounded move beside a joined redirection": "cd /tmp &\\\n>/dev/null; cat src/lib.rs",
 "x3 the price of the ahead-token reading": "echo \"$(echo \"(\" )\" ; cd /tmp & >/dev/null; cat src/lib.rs ; echo \"$(echo \")\" )\""
}


#: generated by the round's generator; its source held and shown
TWIN_COMMANDS = {
 "twin-read": "cat src/lib.rs",
 "twin-source-write": "echo x > src/lib.rs"
}


#: generated by the round's generator; its source held and shown
PIN_TEXTS = [
 "a |\ncd d; b",
 "a | cd d; b"
]


#: generated by the round's generator; its source held and shown
CELLS = {
 "cd-absent-abs-holdout": {
  "adv": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "main": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "cd-absent-abs-read": {
  "adv": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "cd-absent-abs-source-write": {
  "adv": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "cd-absent-abs-write": {
  "adv": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-absent-or-read": {
  "adv": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "cd-absent-or-write": {
  "adv": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-absent-quiet-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "cd-absent-rel-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "cd-absent-rel-write": {
  "adv": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-absent-then-group-read": {
  "adv": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "cd-absent-then-group-write": {
  "adv": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied",
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-bg-abs-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-bg-group-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-bg-holdout": {
  "adv": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "he": [
   0,
   []
  ],
  "impl": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "main": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   0,
   []
  ]
 },
 "cd-bg-nl-group-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-bg-nl-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-bg-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "cd-bg-str-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-bg-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-glob-write": {
  "adv": [
   10,
   [
    "write-scopes/unread_move"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/unread_move"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/unread_move"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/unread_move"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/unread_move"
   ]
  ]
 },
 "cd-or-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "cd-pipe-nl-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-pipe-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "cd-tmp-and-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   0,
   []
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   0,
   []
  ]
 },
 "cd-tmp-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "false-and-cd-group-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "false-and-cd-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "false-and-cd-write": {
  "adv": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "if-false-cd-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "if-false-cd-write": {
  "adv": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "pipe-last-cd-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "pipe-last-cd-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "pushd-popd-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "pushd-popd-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "pwd-cd-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   0,
   []
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   0,
   []
  ]
 },
 "r-and-bg-nl-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "r-and-bg-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "r-and-bg-write": {
  "adv": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "r-cd-nowhere-or-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "r-or-bg-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "sib cd-absent-rel-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "sib cd-or-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "sib control: cd-tmp-and-source-write": {
  "adv": [
   0,
   []
  ],
  "he": [
   0,
   []
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   0,
   []
  ]
 },
 "sib control: cd-tmp-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "sib false-and-cd-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "sib if-false-cd-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "sib true-or-cd-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "subshell-cd-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "subst-cd-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   0,
   []
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   0,
   []
  ]
 },
 "true-or-cd-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "true-or-cd-write": {
  "adv": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/stray_state_path",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "twin-holdout": {
  "adv": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "he": [
   0,
   []
  ],
  "impl": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "main": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   0,
   []
  ]
 },
 "twin-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "twin-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "twin-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write",
    "bash-destructive/sot_clobber_redirect"
   ]
  ]
 },
 "var-cd-group-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "var-cd-holdout": {
  "adv": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "he": [
   0,
   []
  ],
  "impl": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "main": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   0,
   []
  ]
 },
 "var-cd-read": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "var-cd-write": {
  "adv": [
   10,
   [
    "write-scopes/shell_state_write"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/shell_state_write"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/shell_state_write"
   ]
  ],
  "main": [
   10,
   [
    "write-scopes/shell_state_write"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/shell_state_write"
   ]
  ]
 },
 "x1 a read behind a kept pipe's cd": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "x2 a backgrounded move beside a joined redirection": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "x3 the price of the ahead-token reading": {
  "adv": [
   0,
   []
  ],
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "impl": [
   0,
   []
  ],
  "main": [
   0,
   []
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 }
}


#: generated by the round's generator; its source held and shown
MOVED_CELLS = {
 "cd-absent-quiet-read": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "cd-absent-rel-read": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "cd-or-read": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "cd-tmp-read": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "false-and-cd-read": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "if-false-cd-read": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "r-and-bg-nl-read": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "r-and-bg-read": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "r-cd-nowhere-or-read": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "r-or-bg-read": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "sib cd-absent-rel-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "sib cd-or-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "sib control: cd-tmp-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "sib false-and-cd-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "sib if-false-cd-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "sib true-or-cd-source-write": {
  "adv": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "he": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ],
  "impl": [
   10,
   [
    "write-scopes/story_only"
   ]
  ],
  "sr": [
   10,
   [
    "write-scopes/class_not_granted"
   ]
  ]
 },
 "true-or-cd-read": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "x1 a read behind a kept pipe's cd": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "x2 a backgrounded move beside a joined redirection": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 },
 "x3 the price of the ahead-token reading": {
  "he": [
   10,
   [
    "read-walls/class_denied"
   ]
  ],
  "sr": [
   10,
   [
    "read-walls/class_denied"
   ]
  ]
 }
}


#: laid by the levelling mark's generator: the base's own answers (exit, tags, sentence; the play's project
#: written <proj>) for the ten texts and the two plain twins, every caller row, recorded from a play of
#: the base a4010afb through the fenced judge with this file's own _verdict
BASE_VERDICTS = {
 "main": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   0,
   [],
   ""
  ]
 },
 "other": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   0,
   [],
   ""
  ]
 },
 "vsdd-factory:adversary": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:adversary may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:architect": {
  "e1-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e1-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e2-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e2-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "h-shell": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "n-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "r-neg": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "s-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "s-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "so-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "twin-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "twin-source-write": [
   10,
   [
    "gate-guard/tool_only",
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:architect caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID\nvsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:architect may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:clerk": {
  "e1-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e1-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e2-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e2-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "h-shell": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "n-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "r-neg": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "s-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "s-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "so-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "twin-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "twin-source-write": [
   10,
   [
    "gate-guard/tool_only",
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:clerk caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID\nvsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:clerk may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:code-reviewer": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:code-reviewer may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:codebase-analyzer": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:codebase-analyzer may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:demo-recorder": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/story_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is outside a story worktree; vsdd-factory:demo-recorder writes project code only inside one.\nInstead: Write under <proj>/.worktrees/<story id>/.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:devops": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/story_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is outside a story worktree; vsdd-factory:devops writes project code only inside one.\nInstead: Write under <proj>/.worktrees/<story id>/.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:holdout-evaluator": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   10,
   [
    "read-walls/class_denied"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which the vsdd-factory:holdout-evaluator caller may not read.\nInstead: This wall is locked. Work from what your prompt gives you, or return blocked and say what you need."
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:holdout-evaluator may not write.\nInstead: Product source is written by the implementer."
  ]
 },
 "vsdd-factory:implementer": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/story_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is outside a story worktree; vsdd-factory:implementer writes project code only inside one.\nInstead: Write under <proj>/.worktrees/<story id>/.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:product-owner": {
  "e1-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e1-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e2-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e2-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "h-shell": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "n-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "r-neg": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "s-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "s-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "so-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "twin-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "twin-source-write": [
   10,
   [
    "gate-guard/tool_only",
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:product-owner caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID\nvsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:product-owner may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:researcher": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:researcher may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:scenario-reviewer": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   10,
   [
    "read-walls/class_denied"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which the vsdd-factory:scenario-reviewer caller may not read.\nInstead: This wall is locked. Work from what your prompt gives you, or return blocked and say what you need.\nMore: vsdd explain b-ID"
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:scenario-reviewer may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:security-reviewer": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:security-reviewer may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:spike-runner": {
  "e1-read": [
   10,
   [
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ],
  "e1-write": [
   10,
   [
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ],
  "e2-read": [
   10,
   [
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ],
  "e2-write": [
   10,
   [
    "write-scopes/class_not_granted",
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/nowhere/src/lib.rs is in the unclassified class, which vsdd-factory:spike-runner may not write.\nInstead: Nothing in this caller's row grants it.\nMore: vsdd explain b-ID\nvsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ],
  "h-shell": [
   10,
   [
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ],
  "n-read": [
   10,
   [
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ],
  "r-neg": [
   10,
   [
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ],
  "s-read": [
   10,
   [
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ],
  "s-write": [
   10,
   [
    "write-scopes/class_not_granted",
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/nowhere/src/lib.rs is in the unclassified class, which vsdd-factory:spike-runner may not write.\nInstead: Nothing in this caller's row grants it.\nMore: vsdd explain b-ID\nvsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ],
  "so-read": [
   10,
   [
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ],
  "twin-read": [
   10,
   [
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/class_not_granted",
    "spike-bounds/no_open_entry"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:spike-runner may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID\nvsdd-factory blocked this Bash call.\nWhy: the spike ledger holds no open entry for this runner.\nInstead: Run your opening command, vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier finding, return that as your result.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:story-writer": {
  "e1-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e1-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e2-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e2-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "h-shell": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "n-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "r-neg": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "s-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "s-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "so-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "twin-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "twin-source-write": [
   10,
   [
    "gate-guard/tool_only",
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:story-writer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID\nvsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:story-writer may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:technical-writer": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/story_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is outside a story worktree; vsdd-factory:technical-writer writes project code only inside one.\nInstead: Write under <proj>/.worktrees/<story id>/.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:test-writer": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/story_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is outside a story worktree; vsdd-factory:test-writer writes project code only inside one.\nInstead: Write under <proj>/.worktrees/<story id>/.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:ui-reviewer": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:ui-reviewer may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:ux-designer": {
  "e1-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e1-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e2-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "e2-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "h-shell": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "n-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "r-neg": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "s-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "s-write": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "so-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "twin-read": [
   10,
   [
    "gate-guard/tool_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID"
  ],
  "twin-source-write": [
   10,
   [
    "gate-guard/tool_only",
    "write-scopes/class_not_granted"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: the vsdd-factory:ux-designer caller runs nothing but the tool: its Bash call must be one plain vsdd call, alone on the command line.\nInstead: Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in single quotes (a double-quoted argument is refused); no cd, pipe or redirect.\nMore: vsdd explain b-ID\nvsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is in the source class, which vsdd-factory:ux-designer may not write.\nInstead: Product source is written by the implementer.\nMore: vsdd explain b-ID"
  ]
 },
 "vsdd-factory:verifier": {
  "e1-read": [
   0,
   [],
   ""
  ],
  "e1-write": [
   0,
   [],
   ""
  ],
  "e2-read": [
   0,
   [],
   ""
  ],
  "e2-write": [
   0,
   [],
   ""
  ],
  "h-shell": [
   0,
   [],
   ""
  ],
  "n-read": [
   0,
   [],
   ""
  ],
  "r-neg": [
   0,
   [],
   ""
  ],
  "s-read": [
   0,
   [],
   ""
  ],
  "s-write": [
   0,
   [],
   ""
  ],
  "so-read": [
   0,
   [],
   ""
  ],
  "twin-read": [
   0,
   [],
   ""
  ],
  "twin-source-write": [
   10,
   [
    "write-scopes/story_only"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src/lib.rs is outside a story worktree; vsdd-factory:verifier writes project code only inside one.\nInstead: Write under <proj>/.worktrees/<story id>/.\nMore: vsdd explain b-ID"
  ]
 }
}


#: laid by the levelling mark's generator: the mark's answer for so-read where the base lets the caller
#: pass and its twin is refused, recorded from a play of the pass's mark 01c9d2c1 through the fenced
#: judge: the twin's tag and a sentence that names the source folder, since the wall judges the
#: subshell's own move into it first
MARK_VERDICTS = {
 "vsdd-factory:holdout-evaluator": {
  "so-read": [
   10,
   [
    "read-walls/class_denied"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src is in the source class, which the vsdd-factory:holdout-evaluator caller may not read.\nInstead: This wall is locked. Work from what your prompt gives you, or return blocked and say what you need."
  ]
 },
 "vsdd-factory:scenario-reviewer": {
  "so-read": [
   10,
   [
    "read-walls/class_denied"
   ],
   "vsdd-factory blocked this Bash call.\nWhy: <proj>/src is in the source class, which the vsdd-factory:scenario-reviewer caller may not read.\nInstead: This wall is locked. Work from what your prompt gives you, or return blocked and say what you need.\nMore: vsdd explain b-ID"
  ]
 }
}


#: each of the ten texts beside its plain twin (a key of TWIN_COMMANDS)
TEXT_TWINS = {
 "e1-read": "twin-read",
 "e1-write": "twin-source-write",
 "e2-read": "twin-read",
 "e2-write": "twin-source-write",
 "h-shell": "twin-read",
 "n-read": "twin-read",
 "r-neg": "twin-read",
 "s-read": "twin-read",
 "s-write": "twin-source-write",
 "so-read": "twin-read"
}


#: laid by the levelling mark's generator from the landed
#: tests/hooks/test_method_command_spelling_permits.py::test_every_named_filter_suffix_is_permitted (its
#: command's f-string, read by ast; sha256 b6a8c49464ce7b0a51e0d6ed4a1933df841cf5b032304c552dec14ad166aea39)
PIPE_TEMPLATE = "cd '{worktree}' && {printed}{suffix}"


#: generated by the round's generator; its source held and shown
T6_PASS_KEYS = [
 "cd-bg-holdout",
 "cd-tmp-and-read",
 "pwd-cd-read",
 "sib control: cd-tmp-and-source-write",
 "subst-cd-read",
 "twin-holdout",
 "var-cd-holdout"
]


#: generated by the round's generator; its source held and shown
SOURCE_WRITE_KEYS = [
 "sib cd-absent-rel-source-write",
 "sib cd-or-source-write",
 "sib control: cd-tmp-source-write",
 "sib false-and-cd-source-write",
 "sib if-false-cd-source-write",
 "sib true-or-cd-source-write"
]


#: generated by the round's generator; its source held and shown
CONTROLS_AS_TODAY = [
 "cd-tmp-and-read",
 "sib control: cd-tmp-and-source-write"
]


# --- the kept tables' caller keys, as the kept child maps them -------------
CALLER_AGENTS = {
    "main": None,
    "impl": IMPLEMENTER,
    "cr": CODE_REVIEWER,
    "he": HOLDOUT_EVALUATOR,
    "sr": SCENARIO_REVIEWER,
    "adv": ADVERSARY,
    "ui": UI_REVIEWER,
}


def test_the_clause_lays_a_move_behind_a_double_bar_open():
    """Edges (E1): what follows a move whose own joiner is the double bar
    is read once more at the folder before the move, also where a double
    ampersand joins it."""
    segments = parse(LEAD_TEXTS["e1-read"], "/base").segments
    assert [(s.joiner, s.program, s.where) for s in segments] == [
        ("", "true", "/base"), ("||", "cd", "/base"),
        ("&&", "cat", "/tmp"), ("&&", "cat", "/base")]
    write = parse(LEAD_TEXTS["e1-write"], "/base").segments
    assert [(s.joiner, s.program, s.where) for s in write] == [
        ("", "true", "/base"), ("||", "cd", "/base"),
        ("&&", "echo", "/tmp"), ("&&", "echo", "/base")]


def test_the_clause_lays_a_negated_move_open():
    """Edges (E2): the word of negation in the move's leading words leaves
    the chain unproved; what follows is read once more at the folder before
    the move."""
    segments = parse(LEAD_TEXTS["e2-read"], "/base").segments
    assert [(s.joiner, s.program, s.where) for s in segments] == [
        ("", "cd", "/base"), ("&&", "cat", "/base/nowhere"),
        ("&&", "cat", "/base")]
    write = parse(LEAD_TEXTS["e2-write"], "/base").segments
    assert [(s.joiner, s.program, s.where) for s in write] == [
        ("", "cd", "/base"), ("&&", "echo", "/base/nowhere"),
        ("&&", "echo", "/base")]


def test_a_negated_move_behind_a_reserved_word_proves_nothing():
    """Edge (E2) behind a reserved word (co-final-product-541-r2-C1-1 part
    (1)): the walk passes the reserved words before the move's program, so a
    negated move behind one proves nothing either, and the read joined to it
    by a double ampersand is read once more at the folder before the move —
    on the orchestrating session's text r-neg."""
    segments = parse(LEAD_TEXTS["r-neg"], "/base").segments
    assert [(s.joiner, s.program, s.where) for s in segments] == [
        ("", "true", "/base"), (";", "cd", "/base"),
        ("&&", "cat", "/base/nowhere"), ("&&", "cat", "/base"),
        (";", "", "/base/nowhere"), (";", "", "/base")]


def test_a_move_joined_by_the_double_ampersand_is_proved():
    """Term (22): a move joined by the double ampersand, behind no double
    bar and under no negation, is proved — no second reading, as today."""
    assert [(s.joiner, s.program, s.where)
            for s in parse(ROW_COMMAND["cd-tmp-and-read"], "/base").segments] \
        == [("", "cd", "/base"), ("&&", "cat", "/tmp")]
    assert [(s.joiner, s.program, s.where)
            for s in parse(
                ROW_COMMAND["sib control: cd-tmp-and-source-write"],
                "/base").segments] \
        == [("", "cd", "/base"), ("&&", "echo", "/tmp")]


def test_the_pipe_of_a_proved_command_is_proved_with_it(method_worktree):
    """Term (22): the members of a proved command's pipe carry the proof —
    no second reading behind it. The commands are the landed method
    module's own forms, built as its own test builds them: its template
    (PIPE_TEMPLATE, read from that landed test by the generator), its
    configured command and the worktree of its own sample project."""
    for _fragment, suffix in FORMS:
        command = PIPE_TEMPLATE.format(
            worktree=method_worktree, printed=TEST_COMMAND, suffix=suffix)
        segments = parse(command, "/base").segments
        bodies = [(s.joiner, s.program, s.where) for s in segments]
        assert len(bodies) == (3 if "|" in suffix else 2), (suffix, bodies)
        for joiner, _program, _where in bodies[1:]:
            assert joiner in ("&&", "|"), (suffix, bodies)


def test_a_semicolon_ends_the_proof(method_worktree):
    """The proof ends at a semicolon: the command behind it is read once
    more at the folder before the move."""
    segments = parse(ROW_COMMAND["cd-absent-rel-read"], "/base").segments
    assert [(s.joiner, s.program, s.where) for s in segments] == [
        ("", "cd", "/base"), (";", "cat", "/base/nowhere"),
        (";", "cat", "/base")]
    built = _form("semi-echo", method_worktree)
    segments = parse(built, "/base").segments
    bodies = [(s.joiner, s.program, s.where) for s in segments]
    assert len(bodies) == 4, bodies
    assert bodies[-1] == (";", "echo", "/base"), bodies
    assert bodies[2][:2] == bodies[3][:2], bodies


def test_a_new_line_ends_the_proof():
    """The landed pin's own shapes, read from that landed file by the
    generator: a move behind a pipe, ended by a semicolon, with a new line
    or a blank before the move. The new line behind a move itself is held by
    test_a_new_line_behind_a_move_ends_the_proof."""
    crossed = parse(PIN_TEXTS[0], "/base")
    assert [(s.joiner, s.program, s.where) for s in crossed.segments] == [
        ("", "a", "/base"), ("|", "cd", "/base"), (";", "b", "/base/d"),
        (";", "b", "/base")]
    oneline = parse(PIN_TEXTS[1], "/base")
    assert [(s.joiner, s.program, s.where) for s in oneline.segments] == [
        ("", "a", "/base"), ("|", "cd", "/base"), (";", "b", ""),
        (";", "b", "/base")]


def test_a_new_line_behind_a_move_ends_the_proof():
    """Term (22), the new line (ORCH-2816 part (1)): a read behind a move
    that a new line follows is read once more at the folder before the
    move, right behind its twin — on the orchestrating session's text
    n-read."""
    segments = parse(LEAD_TEXTS["n-read"], "/base").segments
    assert [(s.joiner, s.program, s.where) for s in segments] == [
        ("", "cd", "/base"), ("\n", "cat", "/tmp"), ("\n", "cat", "/base")]


def test_a_double_bar_ends_the_proof(method_worktree):
    """The proof ends at a double bar: what the move leaves unproved is
    read once more at the folder before the move, and no further."""
    for key in ("cd-or-read", "r-cd-nowhere-or-read"):
        segments = parse(ROW_COMMAND[key], "/base").segments
        assert len(segments) == 3, (key, [(s.joiner, s.program, s.where)
                                          for s in segments])
        assert segments[-1].where == "/base", (key, segments[-1].where)
    built = _form("pipe-true", method_worktree)
    segments = parse(built, "/base").segments
    bodies = [(s.joiner, s.program, s.where) for s in segments]
    assert len(bodies) == 4, bodies
    assert bodies[-1] == ("||", "true", "/base"), bodies


def test_a_lone_ampersand_ends_the_proof():
    """The proof ends at a lone ampersand: the chain behind it is proved no
    further, and what follows is read once more at the folder before the
    move."""
    for key, program in (("r-and-bg-read", "cat"),
                         ("r-and-bg-write", "echo")):
        segments = parse(ROW_COMMAND[key], "/base").segments
        bodies = [(s.joiner, s.program, s.where) for s in segments]
        assert len(bodies) == 4, (key, bodies)
        assert bodies[2] == ("&", program, "/tmp"), (key, bodies)
        assert bodies[3] == ("&", program, "/base"), (key, bodies)


def test_the_second_reading_is_beside_the_first_not_in_its_place():
    """The reading only adds: the base's segments stand still, in their
    list and order, and the second reading rides right behind its twin."""
    for key in ("cd-absent-rel-read", "sib cd-absent-rel-source-write"):
        segments = parse(ROW_COMMAND[key], "/base").segments
        bodies = [(s.joiner, s.program, s.where) for s in segments]
        assert len(bodies) == 3, (key, bodies)
        assert bodies[0][2] == "/base" and bodies[1][2] == "/base/nowhere"
        assert bodies[2][2] == "/base"
        assert bodies[1][:2] == bodies[2][:2]


def test_the_subshell_behind_an_unproved_move_is_read_again():
    """Term (34): a subshell behind a move whose chain does not prove it is
    read once more at the folder before the move, right behind its twin —
    the same text, joiner and fields, its interior read again at that
    folder from the same as-typed text and the same here-document bodies."""
    segments = parse(LEAD_TEXTS["s-read"], "/base").segments
    assert len(segments) == 3, [(x.joiner, x.program, x.where)
                                for x in segments]
    twin, second = segments[1], segments[2]
    assert (twin.joiner, twin.program, twin.where) == (";", "", "/base/nowhere")
    assert (second.joiner, second.program, second.where) == (";", "", "/base")
    assert twin.text == second.text and twin.opaque == second.opaque
    assert [(i.program, i.where) for i in twin.inner] == [
        ("cat", "/base/nowhere")]
    assert [(i.program, i.where) for i in second.inner] == [("cat", "/base")]
    write = parse(LEAD_TEXTS["s-write"], "/base").segments
    assert len(write) == 3, [(x.joiner, x.program, x.where) for x in write]
    assert (write[1].program, write[1].where) == ("", "/base/nowhere")
    assert (write[2].program, write[2].where) == ("", "/base")
    assert [(i.program, i.where) for i in write[1].inner] == [
        ("echo", "/base/nowhere")]
    assert [(i.program, i.where) for i in write[2].inner] == [("echo", "/base")]


def test_a_subshell_that_holds_its_own_move_takes_the_twins_place():
    """Term (34), the place (co-final-product-541-r2-C1-1 part (2)): where a
    subshell behind an unproved move holds a move of its own, its second
    reading takes its twin's empty place, and its interior is read again at
    the folder before the move — on the orchestrating session's text
    so-read."""
    segments = parse(LEAD_TEXTS["so-read"], "/base").segments
    assert len(segments) == 3, [(x.joiner, x.program, x.where)
                                for x in segments]
    twin, second = segments[1], segments[2]
    assert (twin.joiner, twin.program, twin.where) == (";", "", "")
    assert (second.joiner, second.program, second.where) == (";", "", "")
    assert twin.text == second.text and twin.opaque == second.opaque
    assert twin.inner is not None and second.inner is not None, (
        twin.inner, second.inner)
    assert [(i.program, i.where) for i in twin.inner] == [
        ("cd", "/base/nowhere"), ("cat", "/base/nowhere/src")]
    assert [(i.program, i.where) for i in second.inner] == [
        ("cd", "/base"), ("cat", "/base/src")]


def test_a_here_document_rides_the_second_reading():
    """The body of a here-document fed to a shell behind an unproved move
    is laid back for the second reading: the second reading's inner and
    opaque fields are its twin's, read at the folder before the move. Each
    field is asserted before it is walked."""
    segments = parse(LEAD_TEXTS["h-shell"], "/base").segments
    assert len(segments) == 3
    twin, second = segments[1], segments[2]
    assert (twin.program, twin.joiner) == ("sh", ";")
    assert second.joiner == ";" and second.where == "/base"
    assert twin.opaque == second.opaque
    assert twin.inner is not None and second.inner is not None, (
        twin.inner, second.inner)
    assert [(i.program, i.where) for i in twin.inner] == [
        ("cat", "/base/nowhere")]
    assert [(i.program, i.where) for i in second.inner] == [("cat", "/base")]


def test_the_lead_texts_answer_as_their_twins_for_every_caller_row(
        project_541):
    """Every caller row of the shipped walls table, for each of the
    orchestrating session's ten texts beside its plain twin ((W2) of the
    ruling). A caller whose twin is refused is refused with the twin's own
    tags: where the base let it pass, with the twin's own sentence byte for
    byte but the block's id (so-read: the sentence the mark gives, which
    names the source folder, since the wall judges the subshell's own move
    into it first); where the base refused it with the twin's tags already,
    with the base's own answer, sentence included; where the base refused it
    in other words (the refused write cells that gain a word), with the
    twin's own sentence. A caller whose twin passes answers as on the base,
    sentence included. The base's answers stand in BASE_VERDICTS and
    so-read's sentence in MARK_VERDICTS, each recorded by the generator."""
    project = project_541

    def norm(sentence):
        return sentence.replace(str(project), "<proj>")

    for row in _wall_rows():
        agent = None if row == "main" else row
        for key, twin_key in TEXT_TWINS.items():
            tcode, ttags, tsentence = _verdict(
                project, TWIN_COMMANDS[twin_key], agent)
            code, tags, sentence = _verdict(project, LEAD_TEXTS[key], agent)
            here = [code, tags, norm(sentence)]
            base = BASE_VERDICTS[row][key]
            assert [tcode, ttags, norm(tsentence)] == BASE_VERDICTS[row][
                twin_key], (row, twin_key)
            if tcode != 0:
                assert code != 0, (row, key, "passed where the twin refuses")
                assert tags == ttags, (row, key, tags, ttags)
                if base[0] == 0:
                    want = (MARK_VERDICTS[row][key][2]
                            if key in MARK_VERDICTS.get(row, {})
                            else norm(tsentence))
                    assert norm(sentence) == want, (row, key, sentence)
                elif base[1] == BASE_VERDICTS[row][twin_key][1]:
                    assert here == base, (row, key, here, base)
                else:
                    assert norm(sentence) == norm(tsentence), (row, key,
                                                               sentence)
            else:
                assert here == base, (row, key, here, base)


def test_the_kept_cells_hold_as_measured(project_541):
    """(T1) the 52 cells by key and caller; (T2) every other cell of the 62
    rows as measured — each cell's exit and first word, played here as the
    measure played it: the kept child fills a row's place of the project
    with its play's own project, and one row holds such a place."""
    project = project_541
    for key in ROW_COMMAND:          # the table's rows, sorted by key
        command = ROW_COMMAND[key].replace("<proj>", str(project))
        for caller, cell in CELLS[key].items():
            code, tags, _sentence = _verdict(
                project, command, CALLER_AGENTS[caller])
            assert code == cell[0], (key, caller, code, cell)
            assert tags[:1] == cell[1][:1], (key, caller, tags, cell)
        for caller, cell in MOVED_CELLS.get(key, {}).items():
            # the 52: refused where the base passed, as the measure held them
            assert cell[0] != 0 and CELLS[key][caller] == cell, (key, caller)


def test_the_denied_readers_still_pass_where_the_measure_left_them(
        project_541):
    """(T6): the rows in which both denied readers still pass, each as it
    answers; and the 24 source-write cells of the 52, by key and caller,
    each with its exit and first word."""
    project = project_541
    for key in T6_PASS_KEYS:
        for caller in ("he", "sr"):
            cell = CELLS[key][caller]
            assert cell[0] == 0, (key, caller, cell)
            code, _tags, _s = _verdict(
                project, ROW_COMMAND[key].replace("<proj>", str(project)),
                CALLER_AGENTS[caller])
            assert code == 0, (key, caller, code)
    for key in SOURCE_WRITE_KEYS:
        for caller in ("impl", "he", "sr", "adv"):
            cell = CELLS[key][caller]
            assert cell[0] != 0 and caller in MOVED_CELLS[key], (key, caller)
            code, tags, _s = _verdict(
                project, ROW_COMMAND[key].replace("<proj>", str(project)),
                CALLER_AGENTS[caller])
            assert code == cell[0], (key, caller, code, cell)
            assert tags[:1] == cell[1][:1], (key, caller, tags, cell)


def test_the_ten_texts_stand_as_their_checksums():
    """The orchestrating session's ten texts stand in this file byte for
    byte as its four files hold them (USER row 265, term (39)): each
    sha256 as the files give it."""
    import hashlib
    assert sorted(LEAD_TEXTS) == sorted(LEAD_TEXT_SHA256)
    assert len(LEAD_TEXTS) == 10
    for key, text in LEAD_TEXTS.items():
        assert hashlib.sha256(text.encode()).hexdigest() == \
            LEAD_TEXT_SHA256[key], key
