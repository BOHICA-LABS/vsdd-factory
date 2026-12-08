"""The round co-final-product-245 of the close-out (a last round, cut from
the stack's top 366938d6 on 2026-12-07) and its product entry: the remedy
sentence of ``bash-git/family_not_granted`` lists the whole-read verbs of
``vsdd.hooks.families`` in one fixed order, so the sentence a person reads
is the same text in every process (the finding ORCH-858: the sentence was
built by spreading the ``WHOLE_READ_VERBS`` frozenset, whose order follows
the process's hash seed — measured on the base, the sentence of
``git-read`` read ``..., help, diff-tree, for-each-ref, show-ref,
check-ignore, ...`` under ``PYTHONHASHSEED=1`` and ``..., name-rev,
for-each-ref, diff-index, cherry, whatchanged, ...`` under
``PYTHONHASHSEED=2``). No verdict moves: the same verbs are granted, only
their order in the sentence is fixed.

The test renders the sentence in child processes of its own, under two
hash seeds, and holds that one text was rendered."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from vsdd import rules as _rules_pkg
from vsdd.hooks import families as FM


def _render_sentence(hash_seed: int) -> str:
    """The remedy sentence of ``family_not_granted`` for a row that grants
    ``git-read``, rendered in a child process of this test's interpreter
    under the hash seed ``hash_seed``."""
    code = (
        "import vsdd.rules.bash_git as B\n"
        "class Row:\n"
        "    name = 'qa'\n"
        "    commands = ['git-read']\n"
        "    def get(self, k, d=None): return getattr(self, k, d)\n"
        "print(B._family_fix(Row()))\n"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = str(hash_seed)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(Path(_rules_pkg.__file__).resolve().parents[2])
    proc = subprocess.run([sys.executable, "-B", "-c", code],
                          capture_output=True, text=True, env=env)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


def test_the_remedy_sentences_verb_order_is_one_from_process_to_process():
    """The sentence under ``PYTHONHASHSEED=1`` and the sentence under
    ``PYTHONHASHSEED=2`` are one text, and the whole-read verbs stand at
    its tail in the module's own fixed order (the finding ORCH-858; the
    order is read from ``FM.WHOLE_READ_VERBS_ORDER``, never pinned here as
    a count)."""
    one = _render_sentence(1)
    two = _render_sentence(2)
    assert one == two, (one, two)
    words = one.rstrip(".").split(", ")
    assert len(set(words)) == len(words), one
    tail = words[words.index("symbolic-ref") + 1:]
    assert tail == sorted(FM.WHOLE_READ_VERBS_ORDER), one
