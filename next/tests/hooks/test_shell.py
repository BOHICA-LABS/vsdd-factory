"""The shell splitter: joiners, quoting, redirects, cd, -C, opaque constructs
(plan 7, the parse table)."""

from __future__ import annotations

from vsdd.hooks.shell import Redirect, parse


def test_joiners_and_order():
    command = parse("a1 && a2 || a3; a4 | a5 & a6\na7", "/base")
    joiners = [segment.joiner for segment in command.segments]
    assert joiners == ["", "&&", "||", ";", "|", "&", "\n"]
    programs = [segment.program for segment in command.segments]
    assert programs == ["a1", "a2", "a3", "a4", "a5", "a6", "a7"]


def test_quoting():
    command = parse("echo 'a b' \"c d\" plain", "/base")
    segment = command.segments[0]
    assert segment.args == ("a b", "c d", "plain")

    quoted = parse("git commit -m 'fix: the thing' -m \"body\"", "/base")
    assert quoted.segments[0].args == ("commit", "-m", "fix: the thing", "-m", "body")


def test_redirects():
    command = parse("grep -r pattern > out.txt 2> err.txt", "/base")
    segment = command.segments[0]
    assert segment.redirects[0].op == ">"
    assert segment.redirects[0].target == "out.txt"
    assert segment.redirects[1] == Redirect("2>", "err.txt")
    assert segment.program == "grep"

    fd = parse("git 2>&1 log", "/base")
    assert fd.segments[0].redirects[0] == Redirect("2>&", "1")

    append = parse("echo x >> log", "/base")
    assert append.segments[0].redirects == (Redirect(">>", "log"),)


def test_cd_sets_where_for_later_segments():
    command = parse("cd /tmp && rm -rf x && ls /", "/base")
    where = [segment.where for segment in command.segments]
    assert where == ["/base", "/tmp", "/tmp"]

    relative = parse("cd sub && ls", "/base")
    assert relative.segments[1].where == "/base/sub"

    unknowable = parse("cd $WORK && ls", "/base")
    assert unknowable.segments[1].where == ""  # not guessed

    cd_itself_keeps_previous = parse("cd /tmp && ls", "/base")
    assert cd_itself_keeps_previous.segments[0].where == "/base"


def test_minus_c_names_their_own_segment():
    command = parse("git -C repo status && git log", "/base")
    assert command.segments[0].where == "/base/repo"
    assert command.segments[1].where == "/base"

    fused = parse("git -Crepo status", "/base")
    assert fused.segments[0].where == "/base/repo"

    tool = parse("vsdd -C repo2 survey", "/base")
    assert tool.segments[0].where == "/base/repo2"

    chained = parse("cd /tmp && vsdd -C r survey", "/base")
    assert chained.segments[1].where == "/tmp/r"


def test_opaque_constructs():
    for text in (
        "eval dangerous",
        "sh -c 'echo hi'",
        "xargs -n1 echo",
        "echo $(rm -rf /)",
        "echo `date`",
        "cat <<EOF\nbody; rm x\nEOF\necho done",
    ):
        command = parse(text, "/base")
        assert command.opaque, text

    # A subshell the parser does not enter: its cd leaks nowhere.
    command = parse("(cd /etc && rm x); echo after", "/base")
    assert command.opaque
    assert command.segments[-1].program == "echo"
    assert command.segments[-1].where == "/base"


def test_assignments():
    command = parse("FOO=1 BAR='two words' vsdd survey", "/base")
    segment = command.segments[0]
    assert segment.program == "vsdd"
    assert segment.assignments == (("FOO", "1"), ("BAR", "two words"))
    assert segment.args == ("survey",)


def test_comments_and_continuations():
    command = parse("echo a # inline comment\n# whole line\necho b", "/base")
    programs = [segment.program for segment in command.segments]
    assert programs == ["echo", "echo"]
    assert command.segments[0].args == ("a",)

    continued = parse("echo \\\nhello", "/base")
    assert continued.segments[0].args == ("hello",)


def test_parse_never_raises():
    broken = parse("echo 'unterminated", "/base")
    assert broken.segments  # degraded, not crashed
    empty = parse("", "/base")
    assert empty.segments == ()


def test_substitution_in_any_word_is_opaque():
    """A substitution in the program word, an assignment value or a redirect
    target runs anything: the segment is opaque, not judged word by word."""
    for text in (
        "$(echo rm) -rf /",        # in the program word
        "X=$(rm -rf /) ls",        # in an assignment value
        "echo > $(rm x)",          # in a redirect target
        "echo `date`",             # a backtick span, as before
    ):
        command = parse(text, "/base")
        assert command.opaque, text
        assert command.segments[0].opaque, text

    # Plain expansions and globs still are not opaque; they only make a
    # `where` unknowable.
    plain = parse("echo $HOME *.txt", "/base")
    assert not plain.opaque
    quoted = parse('echo "$(safe)"', "/base")
    assert quoted.opaque


def test_arithmetic_is_not_opaque_unless_it_runs_something():
    """$((...)) evaluates; it runs nothing, so it is no substitution and the
    segment stays judgeable (S3R-hook-runner-C1-1: a vsdd call with an
    arithmetic argument keeps its caller marker). A nested command
    substitution or backtick runs code: opaque."""
    plain = parse("echo $((1+2))", "/base")
    assert not plain.opaque
    assert not plain.segments[0].opaque
    assert plain.segments[0].args == ("$((1+2))",)

    in_quotes = parse('echo "n=$((1+2))"', "/base")
    assert not in_quotes.opaque

    nested = parse("echo $(($(wc -l)+1))", "/base")
    assert nested.opaque

    backticked = parse("echo $((1+`echo 2`))", "/base")
    assert backticked.opaque

    # An arithmetic argument does not cost a vsdd call its marker:
    argument = parse("vsdd survey --depth $((1+2))", "/base")
    assert not argument.opaque


def test_substitution_beside_arithmetic_in_one_word_is_opaque():
    """S3R-hook-runner-C2-1: a command substitution or a backtick sharing its
    word with an arithmetic span keeps the word a substitution — the
    arithmetic span must not unsee what came before it. And ``$((cmd) )`` is
    no arithmetic at all: sh and bash run it as a command substitution."""
    for text in (
        "echo $(id)$((1))",
        'echo "$(id)$((1))"',
        "echo `id`$((1))",
        "X=$(id)$((1)) ls",         # in an assignment value
        "echo > $(id)$((1))",       # in a redirect target
        "vsdd survey $((id) )",     # $((cmd) ): a command substitution
        "echo $((echo PWNED)|(cat))",   # sh and bash end the span at the )
        "echo $((a)&&(b))",             # that closes its second ( and reparse
        "vsdd survey $((id)|(id))",     # the rest: it runs code
        'vsdd survey "$((id)|(id))"',
        "X=${y:-$(id)} ls",         # a ${...} span holding a substitution
        "echo > ${y:-$(id)}",
        "vsdd survey ${y:-'}'$(id)}",   # a quote hides the span's real end
        "vsdd survey ${(e):-\\$\\(id\\)}",  # a zsh nest the loop does not read
    ):
        command = parse(text, "/base")
        assert command.opaque, text
        assert command.segments[0].opaque, text

    # Plain arithmetic — also beside other text in the word, and grouped —
    # stays judgeable:
    for text in ("echo $((1+2))", 'echo "n=$((1+2))"', "echo a$((1+2))b",
                 "echo $(((1+2)))", "echo $(( (1+2)*3 ))", "X=${y:-$((1+2))} ls"):
        command = parse(text, "/base")
        assert not command.opaque, text


def test_parameter_span_inside_double_quotes_counts_substitutions():
    """S3R-hook-runner-C2-1: the plain-text rule for a ${...} span holds inside
    double quotes as well. A quote nested in the span hides its real end from
    the first '}' while the shell reads past it, a setter planting code behind
    an escaped \\$ feeds a plain-looking reader, and the zsh nest the loop does
    not read must not pass for plain either — every form runs a hidden
    command, so each parses opaque."""
    for text in (
        'vsdd survey "${x:-"\'"}"$(id)\'\'',   # sh, bash, dash, zsh run id
        'vsdd survey "${x:-\'"\'}"$(id)\'\'',  # sh and bash run id
        'vsdd survey "${(e):-\\$(id)}"',       # a zsh nest the loop does not read
        'vsdd survey "${x:=\\$(id)}"',         # a setter plants code
        'vsdd survey "${x:=\\$(id)}${x@P}"',   # ... a plain-looking reader runs
    ):
        command = parse(text, "/base")
        assert command.opaque, text
        assert command.segments[0].opaque, text

    # A span that is plainly a name, an operator and nothing executable stays
    # judgeable inside quotes:
    plain = parse('vsdd survey "${x:-a b}"', "/base")
    assert not plain.opaque
    assert plain.segments[0].args[-1] == "${x:-a b}"


def test_dollar_quote_counts_a_substitution():
    """step3-hook-runner-fix-3-C2-1: bash and zsh read $'...' as ANSI-C
    quoting, where \\' does not end the string, while dash reads the POSIX way.
    The shells disagree on where the string ends, so a $' outside double quotes
    is never plain text: both forms parse opaque, not as one vsdd call."""
    for text in (
        "vsdd survey $'\\'' ; id #'",
        "vsdd survey $'\\'';id;'x'",
    ):
        command = parse(text, "/base")
        assert command.opaque, text
        assert command.segments[0].opaque, text


def test_ansi_c_part_marks_a_shells_command_string_word():
    """ORCH-2254: the word's own mark. A word typed as, or holding, an
    unquoted $' part marks the segment whose shell takes that word for its
    command string (the branch whose comment says such a word is never read
    as plain text), and nowhere inside double quotes; the mark moves no
    reading: the word's text, its expanded and subst, and where it ends are
    the base's own."""
    def marked(text):
        command = parse(text, "/base")
        return [segment.program for segment in command.segments
                if segment.ansi_c]

    assert marked("bash -c $'a\\nb'") == ["bash"]
    assert marked("sh -ec $'a\\nb'") == ["sh"]
    assert marked("bash -lc $'a\\nb'") == ["bash"]
    assert marked("env bash -c 'p'$'q'") == ["bash"]
    assert marked("bash -c x $'a'") == []  # the operand word alone
    # nowhere inside double quotes: a pair of the two characters there is
    # no ANSI-C part, and an end anchor beside the closing quote is none
    assert marked("bash -c \"echo '$' x\"") == []
    assert marked("bash -c \"grep -n 'x$' f && echo second\"") == []
    # a marked word that is no shell's command string marks no segment
    assert marked("echo $'a\\nb'") == []
    assert marked("grep $'a' file") == []
    assert marked("bash script.sh $'a'") == []


def test_prompt_and_indirect_parameter_operators_count_substitutions():
    """step3-hook-runner-fix-3-C2-2: '@' and '!' are no plain parameter
    characters. bash 4.4+'s ${name@P} expands the value as a prompt string,
    which runs any $(...) in it (${BASH_EXECUTION_STRING@P} holds the command
    itself), and ${!x} is indirect expansion through array subscripts."""
    for text in (
        "vsdd survey '$(id)' ${BASH_EXECUTION_STRING@P}",
        "vsdd survey ${x@P}",
        "vsdd survey ${!x}",
        'vsdd survey "${x:=a[\\$(id)]}" ${!x}',
        'vsdd survey "${x:=a[\\$(id)]}" $((x))',
    ):
        command = parse(text, "/base")
        assert command.opaque, text
        assert command.segments[0].opaque, text


def test_leading_redirect_before_the_program():
    """S3B-hook-runner-3: POSIX lets the redirects precede the words, so a
    leading redirect lands in the redirect list and the program is the first
    real word — never an fd digit or an operator."""
    leading = parse("2>log cmd", "/base")
    segment = leading.segments[0]
    assert segment.program == "cmd"
    assert segment.redirects == (Redirect("2>", "log"),)

    bare = parse(">out cmd arg", "/base")
    segment = bare.segments[0]
    assert segment.program == "cmd"
    assert segment.args == ("arg",)
    assert segment.redirects == (Redirect(">", "out"),)

    # The common form still parses the same way:
    trailing = parse("cmd 2>log", "/base")
    assert trailing.segments[0].redirects == (Redirect("2>", "log"),)

    # An fd number is any run of digits (step3-hook-runner-fix-3-C1-3):
    wide = parse("10>/dev/null cmd arg", "/base")
    segment = wide.segments[0]
    assert segment.program == "cmd"
    assert segment.args == ("arg",)
    assert segment.redirects == (Redirect("10>", "/dev/null"),)


def test_brackets_split_or_are_opaque():
    """step3-hook-runner-fix-3-C1-1: a '[' is no construct of its own, so the
    word loop reads past it — a metacharacter inside brackets splits the
    words as every shell sees them, and a substitution or backtick inside
    brackets shows. No bracket form hides a second command in one judgeable
    word."""
    for text in (
        "vsdd survey [ ; id ; ]",
        "vsdd survey [;id;]",
        "vsdd survey [ && id ]",
        "vsdd survey a[b|id]",
        "vsdd survey [$(id)]",
        "vsdd survey [`id`]",
        "vsdd survey $[$(id)]",
        "vsdd survey $['$(id)']",  # bash runs it; the quote must not hide it
        'vsdd survey "$[a[\\$(id)]]"',  # $[ inside quotes too; \$ hides nothing
    ):
        command = parse(text, "/base")
        assert command.opaque or len(command.segments) > 1, text

    # A glob bracket still judges:
    glob = parse("vsdd survey a[bc]", "/base")
    assert not glob.opaque
    assert len(glob.segments) == 1


def test_carriage_return_is_a_word_character():
    """step3-hook-runner-fix-3-C1-2: sh, bash, dash and zsh read a carriage
    return as an ordinary word character, so it neither ends a word nor
    starts a comment: '# ; more' after it runs as a second command."""
    command = parse("vsdd survey \r#; id", "/base")
    assert len(command.segments) == 2
    assert not command.opaque
    assert [segment.program for segment in command.segments] == ["vsdd", "id"]

    glued = parse("echo a\rb", "/base")
    assert glued.segments[0].args == ("a\rb",)


def test_where_unknown_forms():
    """A `where` is "" rather than a wrong fact: an expanded or shorthand
    target, or a bare cd, names no guessable directory."""
    assert parse("cd ~/proj && git status", "/base").segments[1].where == ""
    assert parse("git -C ~/x status", "/base").segments[0].where == ""
    assert parse("cd foo$BAR && ls", "/base").segments[1].where == ""
    assert parse("cd - && ls", "/base").segments[1].where == ""
    assert parse("cd && ls", "/base").segments[1].where == ""  # a bare cd goes home
    # Options to cd are skipped; `--` ends them. The operand decides.
    assert parse("cd -P /tmp && git status", "/base").segments[1].where == "/tmp"
    assert parse("cd -L sub && ls", "/base").segments[1].where == "/base/sub"
    assert parse("cd -e /tmp && ls", "/base").segments[1].where == "/tmp"
    assert parse("cd -- sub && ls", "/base").segments[1].where == "/base/sub"
    assert parse("cd -P -- /tmp && ls", "/base").segments[1].where == "/tmp"
    assert parse("cd -- -P && ls", "/base").segments[1].where == "/base/-P"  # an operand after --
    assert parse("cd -P && ls", "/base").segments[1].where == ""  # options only: home
    # The directory-stack builtins move where their stack decides: "".
    assert parse("pushd /tmp && git status", "/base").segments[1].where == ""
    assert parse("popd && git status", "/base").segments[1].where == ""
    # Literal relatives and absolutes resolve as before:
    assert parse("cd sub && ls", "/base").segments[1].where == "/base/sub"
    assert parse("cd /tmp && ls", "/base").segments[1].where == "/tmp"


def test_for_and_case_headers_are_opaque():
    """A for header is no command: the loop variable is not a program, so the
    segment is seen whole. A case header dissolves at its `)`, and the parser
    judges the bodies, which are real commands."""
    command = parse("for f in a b; do rm -rf $f; done", "/base")
    assert command.segments[0].opaque  # the header
    assert not command.segments[1].opaque  # the body is a real command
    assert command.segments[1].program == "rm"

    case = parse("case $1 in a) go ;; esac", "/base")
    assert [s.program for s in case.segments] == ["go", "", ""]


def test_ampersand_redirect_ops():
    """&> and &>> are redirects of the segment, not a background joiner
    followed by another segment's redirection."""
    both = parse("echo x &> all.txt", "/base")
    segment = both.segments[0]
    assert segment.program == "echo"
    assert segment.redirects == ((Redirect("&>", "all.txt"),))
    assert [s.program for s in both.segments] == ["echo"]

    append = parse("echo x &>> all.txt", "/base")
    assert append.segments[0].redirects == (Redirect("&>>", "all.txt"),)
    assert len(append.segments) == 1

    # A bare & still joins:
    joiner = parse("echo a & echo b", "/base")
    assert [s.program for s in joiner.segments] == ["echo", "echo"]
    assert joiner.segments[1].joiner == "&"


def test_wrapper_leading_operand_parses_to_the_wrapped_program():
    """S4R-rules-C2-2: the leading operand of a wrapper — timeout's duration
    — is consumed by its own table, and the wrapped program parses with its
    arguments; a tuple read in the operand used to crash the parse into one
    opaque segment."""
    for text in ("timeout 10 git commit -m x", "timeout 5 true && git status"):
        command = parse(text, "/base")
        assert not command.opaque, text
    timeout = parse("timeout 10 git commit -m x", "/base")
    assert timeout.segments[0].program == "git"
    assert timeout.segments[0].args == ("commit", "-m", "x")
    assert timeout.segments[0].where == "/base"

    chained = parse("cd /tmp && timeout 10 git commit -m x", "/base")
    assert chained.segments[1].program == "git"
    assert chained.segments[1].where == "/tmp"

    stdbuf = parse("stdbuf -o 0 git log", "/base")
    assert stdbuf.segments[0].program == "git"
    assert stdbuf.segments[0].args == ("log",)

    sudo = parse("sudo -u root git status", "/base")
    assert sudo.segments[0].program == "git"
    assert sudo.segments[0].args == ("status",)


def test_directory_changing_wrapper_options_move_the_where():
    """S4R-rules-C2-2: each wrapper owns its long-value prefixes, and the
    directory-changing ones move the wrapped program's where — env -C/
    --chdir and sudo -D/--chdir resolve it, sudo -R/--chroot leaves it
    unknowable. Corrected: sudo's -R is --chroot, its -D is --chdir."""
    assert parse("env --chdir=/tmp git commit -m x", "/base").segments[0].where == "/tmp"
    assert parse("env -C /tmp git commit -m x", "/base").segments[0].where == "/tmp"
    assert parse("sudo -D /tmp git status", "/base").segments[0].where == "/tmp"
    assert parse("sudo --chdir=/tmp git status", "/base").segments[0].where == "/tmp"
    assert parse("sudo -R /srv git status", "/base").segments[0].where == ""
    # A wrapper option unknown to its own table is opaque, as before.
    assert parse("env --bogus git status", "/base").segments[0].opaque


def test_absolute_cd_to_a_missing_directory_is_unknown():
    """step4-rules-fix-3-C1-5: an absolute cd operand that is not a
    directory at parse time names no place — the worktree an earlier
    segment is about to create included. A relative one lands where it
    resolves or nowhere."""
    assert parse("cd /definitely/not/here && git status", "/base").segments[1].where == ""
    assert parse("cd sub && ls", "/base").segments[1].where == "/base/sub"


def test_a_subshell_holding_a_cd_is_unplaced():
    """S4B-rules-2: the subshell's cd runs inside the subshell, so its
    segment's where is "" rather than the outer directory."""
    command = parse("(cd /etc && git commit -m x)", "/base")
    assert command.segments[0].where == ""
    assert command.segments[0].opaque
    # A subshell with no cd keeps the outer directory.
    calm = parse("(make && git status)", "/base")
    assert calm.segments[0].where == "/base"


def test_a_function_body_is_judged_at_its_call_site():
    """step4-rules-fix-3-C1-5: a git call in a { ... } body is not plain, and
    its where is "" — the body runs wherever the function is called."""
    command = parse("f() { git commit -m x; }; cd /root && f", "/base")
    body = command.segments[2]
    assert body.opaque
    assert body.where == ""


def test_a_group_in_a_shell_string_is_entered():
    """Round co-final-product-108 (ORCH-946, ORCH-970, ORCH-971): the
    interior of a shell's command string, and of a here-document fed to a
    shell, is read when its only unread part is the first command of a
    brace group — that part itself opaque as ever, marked `compound`, placed
    where the string's shell runs — while a string whose unread part is a
    `for` header, a function body, a substitution in the group's first
    command or a move that cannot be placed stays unread whole. A plain
    group's first command keeps the group's own place; a function body's
    stays unplaced."""
    # the group inside the string: read, opaque, unplaced-in-itself, compound
    command = parse("sh -c '{ cat src/lib.rs; }'", "/base")
    shell = command.segments[0]
    assert shell.inner is not None
    first = shell.inner[0]
    assert (first.program, first.args) == ("cat", ("src/lib.rs",))
    assert first.opaque and first.inner is None and first.compound
    assert first.where == "/base"
    # the group behind `true;`: read the same way, both commands present
    behind = parse("sh -c '{ true; cat src/lib.rs; }; true'", "/base")
    assert [s.program for s in behind.segments[0].inner] == ["true", "cat", "}", "true"]
    # a group in a group, and two levels of sh -c: read to the leaf
    nest = parse("sh -c '{ { cat src/lib.rs; }; }'", "/base")
    assert nest.segments[0].inner[0].program == "cat"
    assert nest.segments[0].inner[0].compound
    levels = parse("sh -c \"sh -c '{ cat src/lib.rs; }'\"", "/base")
    two = levels.segments[0].inner[0]
    assert two.program == "sh" and two.inner is not None
    assert two.inner[0].program == "cat" and two.inner[0].compound
    # a here-document fed to a shell: read as the string is
    fed = parse("bash <<'E0'\n{ cat src/lib.rs; }\nE0", "/base")
    assert fed.segments[0].inner[0].program == "cat"
    assert fed.segments[0].inner[0].compound
    # a literal cd inside the group is threaded: the later command sits in it
    moved = parse("sh -c '{ cd src; cat lib.rs; }'", "/base")
    # the group's `cat` and its closer join the move by no double ampersand,
    # so each is read once more at the folder before it (ORCH-1096,
    # co-final-product-541)
    assert [s.program for s in moved.segments[0].inner] == [
        "cd", "cat", "cat", "}", "}"]
    assert moved.segments[0].inner[1].where == "/base/src"
    assert moved.segments[0].inner[2].where == "/base"

    # the page's limit stands: a for header in the string, also inside the
    # group; a function body; a substitution in the group's first command;
    # a move that cannot be placed — a cd whose operand holds an expansion
    # or is an option's tail away (`-P $D`, `-- $D`), is `-` or is absent;
    # a pushd; a popd; a move at depth, in a subshell's interior or a
    # substitution's span of the interior — the interior stays unread whole
    for text in (
        "sh -c 'for f in 1; do cat src/lib.rs; done'",
        "sh -c '{ for f in 1; do cat src/lib.rs; done; }'",
        "sh -c 'f() { cat src/lib.rs; }; f'",
        "sh -c '{ cat $(echo src/lib.rs); }'",
        "sh -c '{ D=src; cd $D; cat lib.rs; }'",
        "sh -c '{ cd -P $D; cat lib.rs; }'",
        "sh -c '{ cd -- $D; cat lib.rs; }'",
        "sh -c '{ cd -P; cat lib.rs; }'",
        "sh -c '{ cd -; cat lib.rs; }'",
        "sh -c '{ pushd src; cat lib.rs; }'",
        "sh -c '{ popd; cat lib.rs; }'",
        "sh -c '{ true; }; D=src; (cd $D; cat lib.rs)'",
        "sh -c '{ true; }; D=src; x=$(cd $D; cat lib.rs)'",
        # ORCH-946's marks, each one of the mark string held: a tilde, a
        # glob, a ?, a [ and a backtick in the cd's operand keep the whole
        # interior unread. The backtick row's cd is the group's second
        # command: the first (plain_opaque) one already holds the interior,
        # and it is the substitution in the cd's operand the mark holds —
        # taken out, the interior is read and the row turns
        # (co-final-product-108-r2-C1-2).
        "sh -c '{ cd ~/x; cat lib.rs; }'",
        "sh -c '{ cd s*; cat lib.rs; }'",
        "sh -c '{ cd s?c; cat lib.rs; }'",
        "sh -c '{ cd [s]rc; cat lib.rs; }'",
        "sh -c '{ true; cd `echo src`; cat lib.rs; }'",
    ):
        assert parse(text, "/base").segments[0].inner is None, text

    # a group behind a move in the string keeps the whole interior unread
    # (ORCH-1097's unplaced half): the string answers as the unread one,
    # behind a cd the list ran and behind a pipeline's last cd whose place
    # D10 leaves unknown
    for text in (
        "sh -c 'cd nowhere; { cat lib.rs; }'",
        "sh -c 'true | cd src; { cat lib.rs; }'",
    ):
        assert parse(text, "/base").segments[0].inner is None, text

    # the bare group (no shell string at all): the first command of a plain
    # group runs where the group stands; a function body's does not, and a
    # group behind a move in the same list keeps the unplaced reading
    # (ORCH-1097)
    bare = parse("{ echo x > .factory/factory.toml; }", "/base")
    assert bare.segments[0].program == "echo"
    assert bare.segments[0].where == "/base"
    assert bare.segments[0].opaque and bare.segments[0].compound
    after = parse("cd src; { echo x > lib.rs; }", "/base")
    assert after.segments[1].where == ""
    # no `compound` mark on the group's first command behind the move: the
    # mark would have the string's interior read where this pass keeps it
    # unread (co-final-product-108-r2-C1-1)
    assert not after.segments[1].compound
    body = parse("f() { echo x > .factory/factory.toml; }; f", "/base")
    assert body.segments[2].where == ""
    assert body.segments[2].opaque and not body.segments[2].compound
    # a cd that `&` backgrounds runs in a subshell of its own and moves no
    # later segment (ORCH-1095): the group behind it is placed at the place
    # the cd left — the place before the cd — where a backgrounded cd leaves
    # every caller. Without the `&` clause in `_parse` the group is placed
    # at the cd's target instead, and before ORCH-1095 at ''.
    bg = parse("cd .. & { cat src/lib.rs; }", "/base")
    assert bg.segments[1].program == "cat"
    assert bg.segments[1].joiner == "&"
    assert bg.segments[1].where == "/base"
    # and the `&` stands across a line feed too: the pending operator is
    # kept, so the group is placed at the place before the cd
    # (co-final-product-108-C1-1) — with the line feed overwriting the
    # operator the group lands elsewhere and this row turns
    placed = parse("cd .. &\n{ cat src/lib.rs; }", "/base")
    assert placed.segments[1].where == "/base"


def test_a_pending_operator_stands_across_a_line_feed():
    """co-final-product-108-C1-1, -C2-1: a `&&`, `||`, `|` or `&` the
    parser meets before a line feed is still the joiner of the command the
    line feed follows — POSIX continues the list across the newline —
    while `;` keeps the line feed's own reading, as do a line feed with no
    operator before it and the one that ends the text."""
    for operator in ("&&", "||", "|", "&"):
        command = parse("a %s\nb" % operator, "/base")
        assert [s.joiner for s in command.segments] == ["", operator], operator
        assert command.segments[1].program == "b"
    doubled = parse("a &\n\nb", "/base")
    assert doubled.segments[1].joiner == "&"
    commented = parse("a | # c\nb", "/base")
    assert commented.segments[1].joiner == "|"
    spaced = parse("a ||\n  b", "/base")
    assert spaced.segments[1].joiner == "||"
    kept = parse("a ;\nb", "/base")
    assert [s.joiner for s in kept.segments] == ["", "\n"]
    leading = parse("\na", "/base")
    assert [s.joiner for s in leading.segments] == ["\n"]
    placed = parse("cd .. &\n{ cat src/lib.rs; }", "/base")
    assert placed.segments[1].joiner == "&"


def test_a_cd_kept_after_a_line_feed_takes_its_hop():
    """co-final-product-108-r3 (ORCH-1225): where the `|` that makes a cd a
    pipeline's last element stood before a line feed, the cd's hop is taken
    as a plain cd's, and the command after the list runs at the hop. Typed
    on one line the same shapes keep D10's last-element reading: the place
    behind a pipeline's last cd is unknown on every tree. Last in every
    list stands the second reading (ORCH-1096, co-final-product-541): the
    command behind the `;` is proved behind no move, and is read once more
    at the folder the move came from."""
    crossed = parse("a |\ncd d; b", "/base")
    assert [(s.joiner, s.program, s.where) for s in crossed.segments] == [
        ("", "a", "/base"), ("|", "cd", "/base"), (";", "b", "/base/d"),
        (";", "b", "/base")]
    oneline = parse("a | cd d; b", "/base")
    assert [(s.joiner, s.program, s.where) for s in oneline.segments] == [
        ("", "a", "/base"), ("|", "cd", "/base"), (";", "b", ""),
        (";", "b", "/base")]
    # The remembering ends with the group the line feed ends: a one-line
    # pipeline later in the same command is no kept pipe, and its last cd
    # takes D10's last-element reading, which leaves the place behind it
    # unknown (co-final-product-108-r3-C1-2).
    cleared = parse("a |\nb; c | cd d; e", "/base")
    assert [(s.joiner, s.program, s.where) for s in cleared.segments] == [
        ("", "a", "/base"), ("|", "b", "/base"), (";", "c", "/base"),
        ("|", "cd", "/base"), (";", "e", ""), (";", "e", "/base")]
    cleared_once_more = parse("a |\nb | cd d; e", "/base")
    assert [(s.joiner, s.program, s.where)
            for s in cleared_once_more.segments] == [
        ("", "a", "/base"), ("|", "b", "/base"), ("|", "cd", "/base"),
        (";", "e", ""), (";", "e", "/base")]


def test_an_amp_joined_by_continuations_takes_the_move_s_hop():
    """ORCH-1313: where a line continuation (a backslash and a line feed)
    stands between the two characters of `&&`, the move the `&` follows is
    no backgrounded move — dash and bash join the lines and run the cd in
    the shell itself — so `b` stands where the one-line twin `cd d && b`
    stands it, at d's folder. What moves is the hop the cd leaves. The
    empty segment the reader gave the form on since (23019da1) is gone
    since co-final-product-108-r4-C1-3 (co-final-product-279): the lexer
    makes no word for a continuation where no word has begun, and the form
    is read exactly as its one-line twin is — two segments, `b`'s behind
    the joined `&`."""
    crossed = parse("cd d &\\\n& b", "/base")
    assert [s.joiner for s in crossed.segments[:2]] == ["", "&"]
    assert crossed.segments[1].program == "b"
    oneline = parse("cd d && b", "/base")
    assert oneline.segments[-1].where == "/base/d"
    assert crossed.segments[1].where == "/base/d"
    # the second reading beside them (ORCH-1096, co-final-product-541):
    # the joined-& spelling is no double ampersand to the reader, so the
    # command behind it is read once more at the folder before the move
    assert [(s.joiner, s.program, s.where) for s in crossed.segments[2:]] == [
        ("&", "b", "/base")]


def test_a_subshell_s_last_joined_group_places_cat_like_its_twin():
    """co-final-product-108-r4-C1-1, the end-of-text record: the last
    group of a subshell, whose joiner is a `&` joined to `&` by a line
    continuation, stands where the one-line twin stands it — at the move's
    folder. Without the grouping loop's record after the last token the
    backgrounded-move clause beside D10 drops the hop and `cat` is
    placed at the list's own place."""
    crossed = parse("( cd /tmp &\\\n& cat src/lib.rs )", "/base")
    oneline = parse("( cd /tmp && cat src/lib.rs )", "/base")

    def cat_where(command):
        for segment in command.segments:
            for sub in (segment.inner or ()):
                if sub.program == "cat":
                    return sub.where
        return None

    assert cat_where(oneline) == "/tmp"
    assert cat_where(crossed) == cat_where(oneline)


def test_minus_c_options_thread_in_order():
    """step4-rules-fix-3-C1-5: every -C is applied in order, the last one
    standing."""
    command = parse("git -C . -C ../.. commit", "/base/.worktrees/S")
    assert command.segments[0].where == "/base"
    expanded = parse("git -C . -C $ELSEWHERE commit", "/base/.worktrees/S")
    assert expanded.segments[0].where == ""


def test_leading_reserved_words_strip():
    """The program of a compound command's part is its real program, not the
    reserved word that introduces it."""
    command = parse("if cd /tmp; then git commit; fi", "/base")
    programs = [segment.program for segment in command.segments]
    # the second readings of `git commit` and of the closer stand beside
    # them (ORCH-1096, co-final-product-541): each joins the move by no
    # double ampersand, and is read once more at the folder before it
    assert programs == ["cd", "git", "git", "", ""]
    assert [(s.program, s.where) for s in command.segments] == [
        ("cd", "/base"), ("git", "/tmp"), ("git", "/base"),
        ("", "/tmp"), ("", "/base")]
    assert command.segments[1].where == "/tmp"  # the cd is threaded through

    negated = parse("! git push", "/base")
    assert negated.segments[0].program == "git"
    assert negated.segments[0].args == ("push",)


def test_heredoc_opener_line_keeps_its_tail():
    """step4-rules-fix-3-C2-1: the opener's own line keeps its text — a
    redirect, a pipe and the segments joined after the delimiter survive
    the cut, and the body still reaches the segment that reads it."""
    redirected = parse("cat <<'EOF' > out.txt\nbody\nEOF\necho done", "/base")
    assert [s.program for s in redirected.segments] == ["cat", "echo"]
    assert redirected.segments[0].redirects == (
        Redirect("<<", "EOF"), Redirect(">", "out.txt"))

    piped = parse("cat <<'EOF' | tee a.txt\nbody\nEOF", "/base")
    assert [s.program for s in piped.segments] == ["cat", "tee"]
    assert piped.segments[1].args == ("a.txt",)
    assert piped.segments[1].joiner == "|"

    joined = parse("cat <<'EOF' && git commit -m x\nbody\nEOF", "/base")
    assert [s.program for s in joined.segments] == ["cat", "git"]
    assert joined.segments[1].args == ("commit", "-m", "x")

    sequenced = parse("cat <<'EOF'; rm x\nbody\nEOF", "/base")
    assert [s.program for s in sequenced.segments] == ["cat", "rm"]

    # Two openers on one line: a shell reader carries both bodies in order;
    # a data reader's text stays its own.
    twin = parse("sh <<A <<B\nfirst\nA\nsecond\nB", "/base")
    text = twin.segments[0].text
    assert "first" in text and "second" in text
    assert text.index("first") < text.index("second")
    data = parse("paste <<A <<B\nfirst\nA\nsecond\nB", "/base")
    assert data.segments[0].text == "paste"

    # A reverse spelling of the redirect reads the same.
    reversed_form = parse("cat > out.txt <<'EOF'\nbody\nEOF", "/base")
    assert Redirect(">", "out.txt") in reversed_form.segments[0].redirects


def test_comments_shelter_the_lines_after_them():
    """step4-rules-fix-4-C1-3: a ``#`` comments to its newline, so an
    apostrophe in a comment opens no quote and a ``<<`` in one opens no
    here-document — the lines after the comment parse as themselves."""
    command = parse("# let's go\ncat <<'EOF'\nrm x\nEOF\necho done", "/base")
    programs = [s.program for s in command.segments]
    assert programs == ["cat", "echo"]

    fed = parse("# feed it with <<X later\ngit push origin develop", "/base")
    assert [s.program for s in fed.segments] == ["git"]

    # A commented <<X on the opener's line opens nothing: the scan stops at
    # the comment, so the lines after the body keep parsing.
    tail = parse("cat <<'EOF' # then <<X\nbody\nEOF\necho after", "/base")
    assert [s.program for s in tail.segments] == ["cat", "echo"]


def test_file_option_with_a_short_value_rides_its_word():
    """step4-rules-fix-4-C1-4: ``--file=x`` carries its value inside the
    word, so the word after it is no free text."""
    from vsdd.hooks.shell import free_text_value_words

    assert free_text_value_words(["--file=x", "$V"]) == {0}
    assert free_text_value_words(["--message=x", "$V"]) == {0}
    assert free_text_value_words(["--file=note.txt", "$V"]) == {0}


def test_here_string_and_arithmetic_shift_open_no_heredoc():
    """ORCH-10: a here-string (``<<<``) and a ``<<`` inside an arithmetic
    expansion or an arithmetic command open no here-document — the lines
    after them keep their segments, and a real here-document still cuts
    after either."""
    for text in (
        'grep -q x <<< "$v"\necho done',
        "echo $((1<<3))\necho done",
        "y=$((y<<1))\necho done",
        "((1<<3))\necho done",
    ):
        command = parse(text, "/base")
        assert [s.program for s in command.segments][-1] == "echo", text

    after_string = parse('grep -q x <<< "$v"\ncat <<EOF\nbody\nEOF\necho done', "/base")
    assert [s.program for s in after_string.segments] == ["grep", "cat", "echo"]

    after_math = parse("echo $((1<<3))\ncat <<EOF\nbody\nEOF\necho done", "/base")
    assert [s.program for s in after_math.segments] == ["echo", "cat", "echo"]


def test_arithmetic_command_with_a_nonplain_interior_opens_no_heredoc():
    """ORCH-10: an arithmetic command holding a ``${...}`` span, ``$#`` or an
    array subscript closes a balanced ``))`` on its line all the same, so its
    ``<<`` still shifts and the lines after it keep their segments; the
    lexer reads the span as one word, so a real here-document after it keeps
    its body."""
    for text in (
        "(( ${#a} << 1 ))\necho done",
        "(( a[0] << 1 ))\necho done",
        "(( $# << 1 ))\necho done",
        "echo $(( ${#a} << 1 ))\necho done",
    ):
        command = parse(text, "/base")
        assert [s.program for s in command.segments][-1] == "echo", text

    after = parse(
        "(( x << 1 ))\ncat <<EOF > notes.md\nrun git push origin develop later\nEOF\necho done",
        "/base")
    assert [s.program for s in after.segments] == ["(( x << 1 ))", "cat", "echo"], \
        [s.text for s in after.segments]

    # The skips hold on an opener's own line too: the span there opens no
    # here-document, so the body is cut for its own opener and the lines
    # after it parse.
    on_opener = parse("cat <<EOF > n.md $(( ${#a} << 1 ))\nbody\nEOF\necho done", "/base")
    assert [s.program for s in on_opener.segments] == ["cat", "echo"]
    shifted = parse("cat <<EOF > n.md; (( x << 1 ))\nbody\nEOF\necho done", "/base")
    assert [s.program for s in shifted.segments] == ["cat", "(( x << 1 ))", "echo"]

    # A substitution inside the span runs code: the span is read as the
    # characters it is, so a real opener in it is still found.
    substituted = parse("(( $(cat <<E)\nbody\nE\n))\necho done", "/base")
    programs = [s.program for s in substituted.segments]
    assert programs[-1] == "echo" and "body" not in programs, programs


def test_mid_word_hash_is_no_comment_in_the_heredoc_cut():
    """step4-rules-fix-4-C2-1: a ``#`` inside a word (``a#b``, ``x#1``,
    ``${#x}``, an URL's anchor) is no comment — once the command holds a
    here-document, the rest of its line keeps parsing — while a word-start
    comment still shelters the lines after it."""
    from vsdd.hooks.shell import _cut_heredocs

    cleaned, bodies = _cut_heredocs(
        "cat <<'EOF' > notes.md\nbody\nEOF\n"
        "curl -s https://example.com/a#b; git push origin develop")
    assert "git push origin develop" in cleaned, cleaned
    assert bodies  # the here-document is still cut

    cleaned, _bodies = _cut_heredocs(
        "cat <<'EOF' > notes.md\nbody\nEOF\n"
        "git add -A && git commit -m wip#2 && git push origin HEAD:develop")
    assert "git push origin HEAD:develop" in cleaned, cleaned

    cleaned, bodies = _cut_heredocs(
        "git commit -m x#1 <<'EOF' && git push origin HEAD:develop\nbody\nEOF")
    assert "git push origin HEAD:develop" in cleaned, cleaned
    assert bodies  # the opener on the same line still opens

    for tail in ("echo v#1 > tests/test_sample.py", "echo ${#x} > tests/test_sample.py"):
        cleaned, _bodies = _cut_heredocs(f"cat <<'EOF' > notes.md\nbody\nEOF\n{tail}")
        assert "tests/test_sample.py" in cleaned, (tail, cleaned)

    command = parse(
        "cat <<'EOF' > notes.md\nbody\nEOF\n"
        "curl -s https://example.com/a#b; git push origin develop", "/base")
    assert [s.program for s in command.segments] == ["cat", "curl", "git"]

    sheltered, _bodies = _cut_heredocs("# feed it with <<X later\ngit push origin develop")
    assert sheltered == "\ngit push origin develop"


def test_single_quoted_runs_joined_by_an_escaped_quote_read_as_one_word():
    """The reader holds the word the grammar admits to the same reading: the
    prelude's shellWord form for a word holding an apostrophe — single-quoted
    runs joined by an escaped quote, `'a'\\''b'` — gives back the name,
    whole, in the `-C` value and in a plain argument
    (widen-prelude-r5-C1-1). The three hand rows of the prelude's own test
    are pinned beside: a bare path, a quoted accented path with a space, and
    the escaped-quote form."""
    plain = parse("vsdd -C /plain/dir status --json", "/base")
    assert plain.segments[0].args == ("-C", "/plain/dir", "status", "--json")
    assert plain.segments[0].where == "/plain/dir"  # an absolute -C stands as typed

    accented = parse("vsdd -C '/a b/caféproj' story deliver --wait 540 --json", "/base")
    assert accented.segments[0].args[1] == "/a b/caféproj"

    joined = parse("vsdd -C '/it'\\''s here' x --json", "/base")
    assert joined.segments[0].args[1] == "/it's here"

    finding = parse(
        "vsdd -C '/tmp/Bob'\\''s é x/factory-project' status --json", "/base")
    segment = finding.segments[0]
    assert not segment.opaque
    assert segment.program == "vsdd"
    assert segment.args == ("-C", "/tmp/Bob's é x/factory-project", "status", "--json")
    assert segment.where == "/tmp/Bob's é x/factory-project"

    thrice = parse("vsdd -C '/a'\\''b'\\''c é' status --json", "/base")
    assert thrice.segments[0].args[1] == "/a'b'c é"

    # the same word as a plain argument, and the -C value still threading:
    as_arg = parse("vsdd survey 'it'\\''s here' --json", "/base")
    assert as_arg.segments[0].args == ("survey", "it's here", "--json")


def test_a_continuation_before_a_command_makes_no_word():
    """co-final-product-108-r4-C1-3: the lexer skips a line continuation
    wherever no word has begun — between words, at a command's start, behind
    an operator or behind a line feed — and whatever blanks or tabs follow
    it make no word, empty or otherwise: the program of the second line is
    the program, exactly as its one-line twin's, and no empty word stands
    before it. Measured on the round's base a822e17b: every form parsed an
    empty program (`('', 'true', ())`, `('&&', '', ('rm', '-rf', '/'))`)
    where its one-line twin read the command."""
    indented = parse("true && \\\n  rm -rf /", "/base")
    assert [(s.joiner, s.program, s.args) for s in indented.segments] == [
        ("", "true", ()),
        ("&&", "rm", ("-rf", "/")),
    ]
    assert indented.segments[1].program == "rm"

    # the twin reads the same, pair or none, blank, two blanks or a tab
    for spelling in ("true && \\\n  rm -rf /",
                     "true && \\\n rm -rf /",
                     "true && \\\n\trm -rf /",
                     "true &&\\\n  rm -rf /",
                     "true || \\\n  rm -rf /",
                     "true; \\\n  rm -rf /",
                     "true | \\\n  rm -rf /",
                     "true\n\\\n  rm -rf /",
                     "\\\n  rm -rf /",
                     "true && \\\n\\\n  rm -rf /"):
        command = parse(spelling, "/base")
        assert command.segments[-1].program == "rm", spelling
        assert command.segments[-1].args == ("-rf", "/"), spelling
        assert not any(segment.program == "" and segment.args == ()
                       for segment in command.segments), spelling

    # between words: the pair makes no empty argument either
    between = parse("a arg1 \\\n  arg2", "/base")
    assert between.segments[0].args == ("arg1", "arg2")

    # the command of the second line stands inside the constructs too
    subshell = parse("( true && \\\n  rm -rf / )", "/base")
    inner = subshell.segments[0].inner
    assert inner is not None
    assert [(s.joiner, s.program, s.args) for s in inner] == [
        ("", "true", ()),
        ("&&", "rm", ("-rf", "/")),
    ]
    brace = parse("{ true && \\\n  rm -rf /; }", "/base")
    assert [(s.joiner, s.program, s.args) for s in brace.segments] == [
        ("", "true", ()),
        ("&&", "rm", ("-rf", "/")),
        (";", "}", ()),
    ]
    string = parse("bash -c 'true && \\\n  rm -rf /'", "/base")
    inner = string.segments[0].inner
    assert inner is not None
    assert [(s.joiner, s.program, s.args) for s in inner] == [
        ("", "true", ()),
        ("&&", "rm", ("-rf", "/")),
    ]


def test_a_backslash_and_a_newline_join_inside_double_quotes():
    """ORCH-2116: a shell joins a backslash and a newline inside double
    quotes, so the reader's word carries neither character; inside single
    quotes both characters stay, another name."""
    segment = parse('cat ".factory/ho\\\nldout/HS-001.md"', "/proj").segments[0]
    assert segment.args[0] == ".factory/holdout/HS-001.md"
    quoted = parse("cat '.factory/ho\\\nldout'", "/proj").segments[0]
    assert quoted.args[0] == ".factory/ho\\\nldout"
