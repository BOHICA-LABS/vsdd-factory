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


def _threaded_last(tmp_path, command: str) -> list[str]:
    """The write targets of one command's last segment, the command threaded
    as the hook threads it, so the overlay its earlier segments make is
    attached."""
    from vsdd.hooks import writes

    where = _project(tmp_path)
    threaded = writes.thread_names(parse(command, where))
    return list(write_targets(threaded.segments[-1]))


def test_a_fused_or_clustered_xargs_word_is_one_word(tmp_path):
    """A short option word of more than two characters is one word of its
    own: a word whose every letter is a plain flag's is a plain flag, and a
    cluster that ends in a value-taking letter with its value written fused
    is that option with the rest of its word for the fused value — the word
    after either is the program, whose writes the reader reads, and the
    remover stands beside it as the plain one (the ruling (Q4),
    co-final-product-357-r2-C1-1)."""
    base = _project(tmp_path)
    for command in (
        "xargs -n1 echo unlink gone.txt",
        "xargs -P4 echo unlink gone.txt",
        "xargs -I{} echo unlink gone.txt",
        "xargs -d, echo unlink gone.txt",
        "xargs -s100 echo unlink gone.txt",
        "xargs -EEOF echo unlink gone.txt",
        "xargs -a/dev/null echo unlink gone.txt",
        "xargs -i{} echo unlink gone.txt",
        "xargs -l1 echo unlink gone.txt",
        "xargs -e_ echo unlink gone.txt",
        "xargs -0r echo unlink gone.txt",
        "xargs -rt echo unlink gone.txt",
        "xargs -r0t echo unlink gone.txt",
        "xargs -0n1 echo unlink gone.txt",
        "xargs -tn1 echo unlink gone.txt",
    ):
        assert run(tmp_path, command) == [], command
    for command in (
        "xargs -n1 unlink gone.txt",
        "xargs -0r unlink gone.txt",
        "xargs -rt unlink gone.txt",
        "xargs -0n1 unlink gone.txt",
        "xargs -tn1 unlink gone.txt",
    ):
        assert run(tmp_path, command) == [os.path.join(base, "gone.txt")], command
    for command in ("xargs -Z echo unlink gone.txt",
                    "xargs -9 echo unlink gone.txt"):
        word = os.path.join(base, "gone.txt")
        assert run(tmp_path, command) == [word], command


def test_a_remover_s_closing_separator_resolves_through_the_overlay(tmp_path):
    """A remover's operand that names a made link by its closing separator
    is read beneath the link's target: the entries the target holds are
    targets beside the folder itself, and a glob beneath a made link is
    expanded at the link's target (ORCH-2092's (A))."""
    base = _project(tmp_path)
    (tmp_path / "proj" / "tally").mkdir()
    (tmp_path / "proj" / "tally" / "units.py").write_text("", encoding="utf-8")
    made = "ln -s ../tally tools/t30"
    targets = _threaded_last(tmp_path, f"{made} && rm -r tools/t30/")
    assert targets == [os.path.join(base, "tools", "t30", ""),
                       os.path.join(base, "tally"),
                       os.path.join(base, "tally", "units.py")], targets
    globbed = _threaded_last(tmp_path, f"{made} && rm -rf tools/t30/*")
    assert globbed == [os.path.join(base, "tally", "units.py")], globbed


def test_a_relative_text_a_made_link_carries_is_read_again_where_it_lands(
        tmp_path):
    """A link the command makes with a relative source word and the same
    command then moves into the tree: the carried pair names what the text
    says where the link lands, not what it said where the link was made
    (ORCH-2204)."""
    base = _project(tmp_path)
    (tmp_path / "proj" / "tally").mkdir()
    (tmp_path / "proj" / "tally" / "units.py").write_text("", encoding="utf-8")
    targets = _threaded_last(
        tmp_path, "ln -s ../tally/units.py /tmp/l6 && "
                  "mv /tmp/l6 tools/m6.py && echo x > tools/m6.py")
    assert targets == [os.path.join(base, "tools", "m6.py"),
                       os.path.join(base, "tally", "units.py")], targets


def test_an_absolute_text_a_made_link_carries_stays_put(tmp_path):
    """The absolute twin of the carried link keeps the pair it always
    carried: the text names its file wherever the link stands
    (ORCH-2204's control)."""
    base = _project(tmp_path)
    (tmp_path / "proj" / "tally").mkdir()
    (tmp_path / "proj" / "tally" / "units.py").write_text("", encoding="utf-8")
    targets = _threaded_last(
        tmp_path, f"ln -s {base}/tally/units.py /tmp/l6 && "
                  "mv /tmp/l6 tools/m6.py && echo x > tools/m6.py")
    assert targets == [os.path.join(base, "tools", "m6.py"),
                       os.path.join(base, "tally", "units.py")], targets


def test_a_made_link_no_mover_carries_adds_no_target(tmp_path):
    """The readable twin that names a new file, no carrier in the command
    (the page set's P0): the single target the base gave it stands
    (ORCH-2204's control)."""
    base = _project(tmp_path)
    (tmp_path / "proj" / "tally").mkdir()
    (tmp_path / "proj" / "tally" / "units.py").write_text("", encoding="utf-8")
    targets = _threaded_last(
        tmp_path, "ln -s ../tally/units.py /tmp/l6 && echo x > tools/new.py")
    assert targets == [os.path.join(base, "tools", "new.py")], targets


def test_find_s_delete_reads_its_start_points(tmp_path):
    """``find`` removes what it names when ``-delete`` stands: the start
    points are removal targets, read as ``rm``'s operands are (ORCH-2092's
    (A))."""
    base = _project(tmp_path)
    (tmp_path / "proj" / "tally").mkdir()
    (tmp_path / "proj" / "tally" / "units.py").write_text("", encoding="utf-8")
    targets = _threaded_last(
        tmp_path, "ln -s ../tally tools/t30 && find tools/t30/ -delete")
    assert targets == [os.path.join(base, "tools", "t30", ""),
                       os.path.join(base, "tally"),
                       os.path.join(base, "tally", "units.py")], targets
    assert run(tmp_path, "find src -name '*.o'") == []


def test_a_split_xargs_cluster_reads_its_value_word(tmp_path):
    """A cluster that ends in a required-value letter with nothing written
    after it takes that option's value from the word after it, and the word
    beside is the program, whose writes the reader reads
    (co-final-product-425-C1-1)."""
    base = _project(tmp_path)
    gone = os.path.join(base, "gone.txt")
    for command in ("xargs -0n 1 unlink gone.txt",
                    "xargs -rn 1 unlink gone.txt",
                    "xargs -tn 1 unlink gone.txt",
                    "xargs -r0n 1 unlink gone.txt",
                    "xargs -0d , unlink gone.txt",
                    "xargs -0a /dev/null unlink gone.txt"):
        assert run(tmp_path, command) == [gone], command
    for command in ("xargs -0n 1 echo unlink gone.txt",
                    "xargs -0d , echo unlink gone.txt"):
        assert run(tmp_path, command) == [], command


def test_find_s_leading_options_stand_before_its_start_points(tmp_path):
    """``find`` reads its leading options before its start points: with
    ``-P`` a start point that names a made link by its closing separator is
    read still, as the plain spelling's is, and with ``-L`` a start point
    that is a made link is followed into its target, whose entries the
    deletion empties (co-final-product-425-C1-5)."""
    base = _project(tmp_path)
    (tmp_path / "proj" / "tally").mkdir()
    (tmp_path / "proj" / "tally" / "units.py").write_text("", encoding="utf-8")
    plain = _threaded_last(
        tmp_path, "ln -s ../tally tools/t30 && find tools/t30/ -delete")
    assert _threaded_last(
        tmp_path,
        "ln -s ../tally tools/t30 && find -P tools/t30/ -delete") == plain
    assert plain == [os.path.join(base, "tools", "t30", ""),
                     os.path.join(base, "tally"),
                     os.path.join(base, "tally", "units.py")], plain
    followed = _threaded_last(
        tmp_path, "ln -s ../tally tools/t30 && find -L tools/t30 -delete")
    assert followed == [os.path.join(base, "tools", "t30"),
                        os.path.join(base, "tally"),
                        os.path.join(base, "tally", "units.py")], followed
    assert run(tmp_path, "find . -name '*.pyc' -delete") == run(
        tmp_path, "find -P . -name '*.pyc' -delete")


def test_find_s_leading_option_words_follow_and_hold_their_start_points(
        tmp_path):
    """At reader level ``-H`` reads a made link's target and its entries as
    ``-L`` does, and the attached ``-O3``/``-D tree`` words leave the start
    points standing, while ``-P`` keeps the plain answer
    (co-final-product-425-C1-5)."""
    base = _project(tmp_path)
    (tmp_path / "proj" / "tally").mkdir()
    (tmp_path / "proj" / "tally" / "units.py").write_text("", encoding="utf-8")
    plain = _threaded_last(
        tmp_path, "ln -s ../tally tools/t30 && find tools/t30/ -delete")
    followed = _threaded_last(
        tmp_path, "ln -s ../tally tools/t30 && find -L tools/t30 -delete")
    assert _threaded_last(
        tmp_path,
        "ln -s ../tally tools/t30 && find -H tools/t30 -delete") == followed
    for word in ("-O3", "-D tree"):
        assert _threaded_last(
            tmp_path,
            f"ln -s ../tally tools/t30 && find {word} tools/t30/ -delete"
        ) == plain, word
    assert plain == [os.path.join(base, "tools", "t30", ""),
                     os.path.join(base, "tally"),
                     os.path.join(base, "tally", "units.py")], plain
    assert followed == [os.path.join(base, "tools", "t30"),
                        os.path.join(base, "tally"),
                        os.path.join(base, "tally", "units.py")], followed
    assert run(tmp_path, "find . -name '*.pyc' -delete") == run(
        tmp_path, "find -P . -name '*.pyc' -delete")


# --- the walk's record of an unread move, and the relative marking the
# --- clause of user row 126 reads (ORCH-2030) ----------------------------


def _threaded(command: str, where: str = "/proj"):
    from vsdd.hooks.writes import thread_names

    return thread_names(parse(command, where))


def test_the_walk_records_the_unread_move():
    """The record rides the threaded segments: raised behind the unread
    move, absent before it, ended at a literal absolute move, standing
    again behind ``cd -``, and left standing at a move that fails."""
    threaded = _threaded('cd "$(printf .factory)" && echo hi > out.txt')
    assert [seg.unread_move for seg in threaded.segments] == [False, True]

    threaded = _threaded('cd "$(printf .factory)" && cd /tmp && echo hi > out.txt')
    assert [seg.unread_move for seg in threaded.segments] == [False, True, False]

    threaded = _threaded('cd "$(printf .factory)" && cd - && echo hi > out.txt')
    assert [seg.unread_move for seg in threaded.segments] == [False, True, True]

    threaded = _threaded("cd /tmp && echo hi > out.txt")
    assert [seg.unread_move for seg in threaded.segments] == [False, False]

    threaded = _threaded(
        'cd "$(printf .factory)"; cd /nonexistent-cfp424; echo hi > out.txt')
    # beside them, the second readings (ORCH-1096, co-final-product-541):
    # the second cd and the echo join the moves by no double ampersand, and
    # are read once more at the folder before each move
    assert [seg.unread_move for seg in threaded.segments] == [
        False, True, True, True, True, True]


def test_the_record_ends_with_its_subshell():
    """A record raised inside what a segment runs inside itself does not
    stand behind the segments that follow it."""
    threaded = _threaded(
        '(cd "$NOWHERE" && echo hi > out.txt) && echo hi > other.txt')
    top, after = threaded.segments
    assert after.unread_move is False
    assert top.inner[1].unread_move is True


def test_relative_write_targets_mark_the_relative_ones():
    """The reader's own reading, asked once more at a place that cannot
    exist: the targets beneath the sentinel are the relative ones."""
    from vsdd.hooks.writes import relative_write_targets

    threaded = _threaded(
        'echo hi > out.txt && echo hi > /tmp/x', where="/proj")
    assert relative_write_targets(threaded.segments[0]) == ("out.txt",)
    threaded = _threaded("echo hi > /tmp/y", where="/proj")
    assert relative_write_targets(threaded.segments[0]) == ()
