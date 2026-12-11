"""The round's own file: the close-out's last entries on the write side's
added run for a shorter spelling of a name, the threading's functions called
in process, nothing run by a shell, nothing handed to a hook or a rule.

The entries are co-final-product-440-C1-4 (a whole name that has a value of
its own takes the shorter spellings' tables too, as an added run),
co-final-product-440-r3-C1-1 (the tables start from the reading itself and
the glued names come from the words the reader can read a write target of:
the arguments of the programs whose own name ::_read reads arguments of, and
the write redirects' targets),
co-final-product-440-r3-C1-2 (every condition of the helper held by a test
and a row) and co-final-product-440-r3-C1-3 (the read side's unknown name
held again; the first reading bounded where a whole spelling had no value).
The texts are the kept ones of the ruling r3 and the texts the orchestrating
session ruled in on 2026-12-10; the fuller forms of the same cells stand in
tests/hooks/test_fix_shell_variable_targets.py.
"""

from __future__ import annotations

from vsdd.hooks.reads import _variants
from vsdd.hooks.shell import parse
from vsdd.hooks.writes import (
    _held,
    _readings,
    _scan_readings,
    thread_names,
    write_targets,
)


def _threaded(command_text: str, where: str = "/proj"):
    return thread_names(parse(command_text, where))


def _many(name: str, count: int, start: int = 0) -> str:
    """neutral_bound2.py's kept builder: ``count`` literals of one name."""
    return '; '.join(
        ['%s=/nowhere-n/%s%d' % (name, name.lower(), start)]
        + ['true && %s=/nowhere-n/%s%d' % (name, name.lower(), i)
           for i in range(start + 1, start + count)])


def test_a_valued_name_takes_the_shorter_tables_too():
    """co-final-product-440-C1-4, the ruled text Q4: where a command gives
    both the whole name and a shorter one a value, the write side judges the
    target under the short name's value and the letters beside the long
    name's — the typed reading standing, the shorter spelling's added."""
    command = 'D=/nowhere-n/a; Dx=/nowhere-n/b; tee $Dx/f'
    targets = sorted(write_targets(_threaded(command).segments[-1]))
    assert targets == ['/nowhere-n/ax/f', '/nowhere-n/b/f']


def test_the_glued_names_come_from_git_rm():
    """co-final-product-440-r3-C1-1 (1b), the ruled text P1: the glued names
    come from the words the reader can read a write target of — for git's
    own name ::_read reads the operands —, so a removal spelled through a
    shorter spelling is judged."""
    command = 'D=/nowhere-n/a; git rm $Dx/f.txt'
    targets = write_targets(_threaded(command).segments[-1])
    assert '/nowhere-n/ax/f.txt' in targets


def test_an_unknown_name_reads_alone_on_the_read_side():
    """co-final-product-440-r3-C1-3 (3a), the kept word of C4 through
    hooks/reads.py::_variants: a word whose bare name is unknown answers the
    typed text alone, as the row fsvt-unknown-empty-text held it on the tree
    the pass began from."""
    command = _many('A', 16) + '; tee $A/f $Zq'
    seg = _threaded(command).segments[-1]
    assert _variants('$Zq', _readings(seg, _held(seg))) == ['$Zq']


def test_a_shorter_spellings_first_reading_is_bounded():
    """co-final-product-440-r3-C1-3 (3b), the ruled text V2: where a
    reference's whole spelling had no value the first reading is a shorter
    spelling's, and it is bounded like the rest — a word of more than 4,096
    characters read through a shorter spelling answers nothing."""
    word = '$Dx/' + 'a' * 5000
    assert _scan_readings(word, {'D': '/nowhere-n/a'}) == []
