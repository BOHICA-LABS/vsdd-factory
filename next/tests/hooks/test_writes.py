"""The shell-write reader (plan rules.md 3.5, test_writes.py): one table over
the programs, redirects, -t, a directory destination, globs, and the words
that are left out."""

from __future__ import annotations

import os

from vsdd.hooks.shell import parse
from vsdd.hooks.writes import write_targets


def _project(tmp_path) -> str:
    project = tmp_path / "proj"
    (project / "dir.d").mkdir(parents=True, exist_ok=True)
    (project / "src").mkdir(parents=True, exist_ok=True)
    (project / "src" / "one.o").write_text("", encoding="utf-8")
    (project / "src" / "two.o").write_text("", encoding="utf-8")
    return str(project)


def run(tmp_path, command: str, where: str | None = None) -> list[str]:
    """The write targets of one command's first segment."""
    parsed = parse(command, where if where is not None else _project(tmp_path))
    return list(write_targets(parsed.segments[0]))


def test_write_targets_table(tmp_path):
    base = _project(tmp_path)
    join = os.path.join
    cases = [
        # redirects
        ("echo hi > out.txt", [join(base, "out.txt")]),
        ("echo hi >> out.txt", [join(base, "out.txt")]),
        ("echo hi >| out.txt", [join(base, "out.txt")]),
        ("cmd 2> err.txt 1> out.txt", [join(base, "err.txt"), join(base, "out.txt")]),
        ("cmd &> both.txt", [join(base, "both.txt")]),
        # non-writing redirects
        ("wc < in.txt", []),
        ("cat <<EOF\nbody\nEOF", []),
        ("cmd 2>&1", []),
        ("cmd > /dev/null", []),
        # tee, rm, touch, truncate
        ("tee a.txt b.txt", [join(base, "a.txt"), join(base, "b.txt")]),
        ("rm -f old.txt other.txt", [join(base, "old.txt"), join(base, "other.txt")]),
        ("touch new.txt", [join(base, "new.txt")]),
        ("touch -r ref.bin new.bin", [join(base, "new.bin")]),        # S4R-rules-23
        ("touch --reference=ref.bin new.bin", [join(base, "new.bin")]),
        ("touch -d yesterday new.bin", [join(base, "new.bin")]),
        ("touch -t 202601010000 new.bin", [join(base, "new.bin")]),   # S4R-rules-23
        ("truncate -s 0 big.txt", [join(base, "big.txt")]),
        # sed and perl in place
        ("sed -i 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        ("sed -i.bak 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        ("sed --in-place 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        ("perl -pi -e 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        # perl's -E is -e's spelling too, bundled and separate (S4R-rules-23)
        ("perl -pi -E 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        ("perl -i -pE 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        # without -e/-E the first operand is the program file (S4R-rules-23)
        ("perl -i script.pl src/a.py", [join(base, "src", "a.py")]),
        ("perl -pi script.pl src/a.py", [join(base, "src", "a.py")]),
        # perl's -f takes no value and scripts nothing (S4R-rules-C2-3)
        ("perl -f -pi script.pl src/a.py", [join(base, "src", "a.py")]),
        ("perl -pi -f -e s/a/b/ src/a.py", [join(base, "src", "a.py")]),
        # sed with its script as an option: the script pairs are no operands
        # (S4R-rules-1)
        ("sed -i -e 's/a/b/' src/a.py", [join(base, "src", "a.py")]),
        ("sed --in-place -e 's/a/b/' src/a.py", [join(base, "src", "a.py")]),
        ("sed -i.bak -e 's/a/b/' src/a.py", [join(base, "src", "a.py")]),
        ("sed -i -f script.sed src/a.py src/b.py",
         [join(base, "src", "a.py"), join(base, "src", "b.py")]),
        ("sed -i -e 's/a/b/' -e 's/c/d/' src/a.py src/b.py",
         [join(base, "src", "a.py"), join(base, "src", "b.py")]),
        ("sed --in-place --expression='s/a/b/' src/a.py", [join(base, "src", "a.py")]),
        # perl whose bundled letters are not in place (S4R-rules-23)
        ("perl -MData::Dumper -e 'print' src/lib.pl", []),
        ("perl -MFile::Find::Inline -ne 'print' src/lib.pl", []),
        ("perl -i.bak -pe 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        ("perl -MInline -pi -e 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        # cp, mv, ln
        ("cp a.txt b.txt", [join(base, "b.txt")]),
        ("cp a.txt b.txt dir.d", [join(base, "dir.d", "a.txt"), join(base, "dir.d", "b.txt")]),
        ("cp a.txt -t dir.d", [join(base, "dir.d", "a.txt")]),
        ("cp a.txt --target-dir=dir.d", [join(base, "dir.d", "a.txt")]),
        ("cp a.txt --target-directory=dir.d", [join(base, "dir.d", "a.txt")]),  # S4R-rules-23
        ("cp a.txt --target-directory dir.d", [join(base, "dir.d", "a.txt")]),
        ("mv old.txt new.txt", [join(base, "old.txt"), join(base, "new.txt")]),
        ("ln -sf a.txt link.txt", [join(base, "link.txt")]),
        # dd
        ("dd if=in.img of=out.img", [join(base, "out.img")]),
        # the program's own name, wherever it is mounted (S4R-rules-7), and
        # the wrapper's own options are skipped, not read as the program
        ("env -i sed -i 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        ("nice -n 5 sed -i 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        ("/usr/bin/env sed -i 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        ("/usr/bin/sed -i 's/a/b/' src/main.rs", [join(base, "src", "main.rs")]),
        ("/usr/bin/touch new.txt", [join(base, "new.txt")]),
    ]
    for command, want in cases:
        got = run(tmp_path, command)
        assert got == want, (command, got)


def test_destination_directory_is_optional(tmp_path):
    base = _project(tmp_path)
    # A destination that exists as a directory takes each source's base name;
    # one that does not exist is the file written.
    got = run(tmp_path, "cp a.txt fresh.txt")
    assert got == [os.path.join(base, "fresh.txt")]


def test_globs_expand(tmp_path):
    _project(tmp_path)  # the fixture's files the globs land on
    got = run(tmp_path, "rm build/*.o src/*.o")
    assert sorted(os.path.basename(path) for path in got) == ["one.o", "two.o"]
    # A glob with no hits contributes nothing and never raises.
    assert run(tmp_path, "rm nothing/*.missing") == []


def test_expansions_and_unknown_where(tmp_path):
    _project(tmp_path)  # the fixture's files the expansions read beside
    # A word holding an expansion is left out.
    assert run(tmp_path, "echo $msg > $out") == []
    assert run(tmp_path, "echo hi > `mktemp`") == []
    # A relative word with an unknown where is left out; an absolute one is not.
    assert run(tmp_path, "echo hi > out.txt", where="") == []
    assert run(tmp_path, "echo hi > /tmp/log", where="") == ["/tmp/log"]


def test_never_raises():
    """Whatever the segment holds, write_targets answers."""
    parsed = parse("cd somewhere && ((unclosed", "/proj")
    for segment in parsed.segments:
        write_targets(segment)


# --- the delete and overwrite words of the reader (ORCH-856) -------------------


def test_unlink_and_shred_are_read_as_rm(tmp_path):
    """``unlink <path>`` is read as ``rm <path>`` is, and ``shred`` — with
    ``-u`` a remove, without it an in-place overwrite — at every place the
    reader reads rm (the finding ORCH-856): the file operand is a write
    target of the call."""
    base = _project(tmp_path)
    join = os.path.join
    for command in (
        "unlink gone.txt",
        "unlink -- gone.txt",
        "shred gone.txt",
        "shred -u gone.txt",
        "shred -uzn3 gone.txt",
    ):
        assert run(tmp_path, command) == [join(base, "gone.txt")], command


def test_unlink_of_many_operands(tmp_path):
    """Like rm, every non-option operand is the call's target."""
    base = _project(tmp_path)
    got = run(tmp_path, "unlink one.o src/two.o")
    assert got == [os.path.join(base, "one.o"), os.path.join(base, "src", "two.o")]


def test_unlink_words_hold_no_options_but_strip_those_they_have(tmp_path):
    """A lone ``-`` and an option word are no file; the operands are."""
    base = _project(tmp_path)
    assert run(tmp_path, "shred - quiet.txt") == [os.path.join(base, "quiet.txt")]
    assert run(tmp_path, "unlink -") == []


def test_shreds_value_options_are_no_paths(tmp_path):
    """``shred``'s value options — ``-n``, ``--iterations``, ``-s``,
    ``--size``, ``--random-source`` — take a value that is no path, so the
    file operand stands alone (the residual C1-2 (2)): ``shred -n 3 x``
    reads ``x``, never ``<cwd>/3``."""
    base = _project(tmp_path)
    join = os.path.join
    for command in (
        "shred -n 3 gone.txt",
        "shred --iterations 3 gone.txt",
        "shred -s 10 gone.txt",
        "shred --size 10 gone.txt",
        "shred --random-source /dev/urandom gone.txt",
    ):
        assert run(tmp_path, command) == [join(base, "gone.txt")], command


# --- a bundled -t (the residual co-final-product-303-C2-3) ---------------------


def test_a_bundled_target_directory_is_read(tmp_path):
    """A ``-t`` bundled behind other letters is read as the directory
    option with the next word for its value, and a bundle that holds ``t``
    before its end takes the rest of its own word — for cp, mv, ln and
    install; ``rsync``'s ``-t`` is ``--times`` and reads as it always did
    (the residual co-final-product-303-C2-3)."""
    base = _project(tmp_path)
    join = os.path.join
    for command in (
        "cp -ft dir.d a.txt",
        "cp -Dt dir.d a.txt",
        "cp -ftdir.d a.txt",
        "ln -st dir.d a.txt",
        "install -Dt dir.d a.txt",
    ):
        assert run(tmp_path, command) == [join(base, "dir.d", "a.txt")], command
    # a move's sources go too: they stop being what they were
    assert run(tmp_path, "mv -ft dir.d a.txt") == [join(base, "a.txt"),
                                                    join(base, "dir.d", "a.txt")]
    # rsync's -t is --times: the plain reading stands
    assert run(tmp_path, "rsync -t a.txt b.txt") == [join(base, "a.txt", "b.txt")]


# --- patch's output word (ORCH-1793) -------------------------------------------


def test_patchs_output_word_is_read_in_its_four_spellings(tmp_path):
    """``patch``'s output option names a write target of the call in each of
    its four spellings — ``-o <file>``, ``-o<file>``, ``--output <file>``,
    ``--output=<file>`` — beside the operands the call keeps (ORCH-1793)."""
    base = _project(tmp_path)
    join = os.path.join
    for command in (
        "patch -o out.rej src/one.o src/two.o",
        "patch -oout.rej src/one.o src/two.o",
        "patch --output out.rej src/one.o src/two.o",
        "patch --output=out.rej src/one.o src/two.o",
    ):
        got = run(tmp_path, command)
        assert got == [join(base, "out.rej"), join(base, "src", "one.o"),
                       join(base, "src", "two.o")], (command, got)


# --- a remover behind a wrapper (ORCH-1700's write-reader half) -----------------


def test_a_remover_behind_a_wrapper_is_read(tmp_path):
    """The call ``xargs`` runs is read as the plain call, its own flags read
    past, and ``busybox`` names the real program its first argument; an
    operand the wrapper takes from its standard input is not read, which is
    the limit the page names and is not pinned here as passing (ORCH-1700's
    write-reader half; co-final-product-357-C1-6)."""
    base = _project(tmp_path)
    join = os.path.join
    for command in (
        "xargs unlink gone.txt",
        "xargs -r unlink gone.txt",
        "busybox unlink gone.txt",
        "xargs shred gone.txt",
        "busybox shred gone.txt",
    ):
        assert run(tmp_path, command) == [join(base, "gone.txt")], command


def test_an_xargs_option_value_is_read_past(tmp_path):
    """The ``xargs`` options that take their value in the word after them —
    ``-n 1``, ``-P 4``, ``-d ,``, ``-a file``, ``-E S``, ``-I X``,
    ``--max-args 1`` and their long kin — hide the remover no more; the
    optional value binds in the fused spelling alone, so ``-e``, ``-i`` and
    ``--replace`` as separate words are flags (ORCH-1700)."""
    base = _project(tmp_path)
    join = os.path.join
    for command in (
        "xargs -n 1 unlink gone.txt",
        "xargs -P 4 unlink gone.txt",
        "xargs -d , unlink gone.txt",
        "xargs -a list.txt unlink gone.txt",
        "xargs -E STR unlink gone.txt",
        "xargs -e unlink gone.txt",
        "xargs -I X unlink gone.txt",
        "xargs -i unlink gone.txt",
        "xargs --max-args 1 unlink gone.txt",
        "xargs --max-lines=2 unlink gone.txt",
        "xargs --max-procs 4 unlink gone.txt",
        "xargs --max-chars 100 unlink gone.txt",
        "xargs --delimiter , unlink gone.txt",
        "xargs --arg-file list.txt unlink gone.txt",
        "xargs --replace unlink gone.txt",
        "xargs --max-args=1 unlink gone.txt",
    ):
        assert run(tmp_path, command) == [join(base, "gone.txt")], command


def test_an_unknown_xargs_option_is_read_both_ways(tmp_path):
    """An ``xargs`` option word no table knows is read both ways — as a
    plain flag and with the word after it for its value — and the targets
    of both readings are judged; the options whose value is optional and
    joined (``--max-lines``, ``--eof``, ``--replace``, ``-e``, ``-i``,
    ``-l``) never take a separate word, and the word after them is the
    program (ORCH-1700's closed rule, ORCH-1981)."""
    base = _project(tmp_path)
    join = os.path.join
    for command in (
        "xargs --process-slot-var V unlink gone.txt",
        "xargs -J % unlink gone.txt",
        "xargs -S 255 unlink gone.txt",
        "xargs -R 2 unlink gone.txt",
        "xargs --max-lines unlink gone.txt",
        "xargs --eof unlink gone.txt",
        "xargs --replace unlink gone.txt",
    ):
        assert run(tmp_path, command) == [join(base, "gone.txt")], command


def test_a_plain_flag_xargs_option_takes_no_separate_word(tmp_path):
    """A word of the plain-flag table — the plain flags and the
    optional-and-joined value options — is read as a flag alone: the word
    after it is the program, whose writes the reader reads, and the wrapped
    remover stands beside it (co-final-product-357-r2-C1-1, the ruling
    (T4))."""
    base = _project(tmp_path)
    for command in (
        "xargs -i echo unlink gone.txt",
        "xargs -e echo unlink gone.txt",
        "xargs -l echo unlink gone.txt",
        "xargs --eof echo unlink gone.txt",
        "xargs --replace echo unlink gone.txt",
        "xargs -0 echo unlink gone.txt",
        "xargs -r echo unlink gone.txt",
    ):
        assert run(tmp_path, command) == [], command
    for command in ("xargs -i unlink gone.txt",
                    "xargs --max-lines unlink gone.txt"):
        assert run(tmp_path, command) == [os.path.join(base, "gone.txt")], command
