"""What a segment runs inside itself (plan wave-2 rules-order 3.2, Ti): the
constructs of decision D2, the depth, the unread cases, the words without
their spans, and the writer table's state-directory forms (WW-6)."""

from __future__ import annotations

from tests.hooks import rule_projects
from vsdd.hooks.shell import INNER_DEPTH, parse, spans, without_spans
from vsdd.hooks.writes import inner_targets


def test_inner_targets_direct():
    """3.3 directly: the targets of what a segment runs inside itself, read
    depth first, ``()`` when it runs nothing inside (the finding
    WR-rules-order-15)."""
    segment = parse("(echo x > /tmp/rules-order-a.txt) && git status",
                    "/tmp/proj").segments[0]
    assert inner_targets(segment) == ("/tmp/rules-order-a.txt",)
    nested = parse("(sh -c 'echo y > /tmp/rules-order-b.txt')", "/tmp/proj").segments[0]
    assert inner_targets(nested) == ("/tmp/rules-order-b.txt",)
    assert inner_targets(parse("git status", "/tmp/proj").segments[0]) == ()


def inner_of(command: str, where: str = "/tmp/wt"):
    segments = parse(command, where).segments
    return segments[0].inner


def test_substitution_inner():
    inner = inner_of("git push $(git merge-base HEAD develop)")
    assert inner is not None
    assert [(s.program, s.args) for s in inner] == [("git", ("merge-base", "HEAD", "develop"))]


def test_backtick_inner():
    inner = inner_of('echo "branch: `git branch --show-current`"')
    assert inner is not None
    assert [s.program for s in inner] == ["git"]


def test_subshell_inner():
    inner = inner_of("(cd /tmp && make)")
    assert inner is not None
    assert [(s.program, s.where) for s in inner] == [("cd", "/tmp/wt"), ("make", "/tmp")]


def test_shell_command_string_inner():
    inner = inner_of("sh -c 'cd /tmp && git status'")
    assert inner is not None
    assert [(s.program, s.where) for s in inner] == [("cd", "/tmp/wt"), ("git", "/tmp")]


def test_heredoc_fed_to_a_shell_is_inner():
    inner = inner_of("sh <<'EOF'\ngit push origin develop\nEOF")
    assert inner is not None
    # the delimiter's line is no segment of the body: the body is cut at the
    # delimiter line's start (the finding WR-rules-bash-5, WB-rules-order-2)
    assert [s.program for s in inner] == ["git"]


def test_data_heredoc_is_none():
    assert inner_of("cat <<'EOF'\ngit push origin develop\nEOF") is None


def test_assignment_and_redirect_spans():
    inner = inner_of("A=$(date) git commit -m x 2>$(mktemp)")
    assert inner is not None
    assert [s.program for s in inner] == ["date", "mktemp"]


def test_depth_three_read_four_not():
    assert INNER_DEPTH == 3
    three = parse("sh -c 'sh -c \"sh -c \\\"echo deep\\\"\"'", "/tmp/wt").segments[0]
    assert three.inner is not None
    level2 = three.inner[0]
    assert level2.inner is not None
    level3 = level2.inner[0]
    assert level3.inner is not None
    level4 = level3.inner[0]
    assert level4.inner is None
    # a fourth sh whose interior would be readable proves the depth: the
    # fourth level is not read, where a fifth shell would carry an inner of
    # its own (the finding WR-rules-order-9: the break must be able to fail)
    four = parse(
        "sh -c 'sh -c \"sh -c \\\"sh -c \\\\\\\"echo deep\\\\\\\"\\\"\"'",
        "/tmp/wt",
    ).segments[0]
    assert four.inner is not None
    l2 = four.inner[0]
    assert l2.inner is not None
    l3 = l2.inner[0]
    assert l3.inner is not None
    l4 = l3.inner[0]
    assert l4.inner is None  # `sh -c "echo deep"`: unread at the depth's end
    assert l4.program == "sh"


def test_unread_eval_and_xargs():
    assert inner_of("eval 'echo x'") is None
    assert inner_of("xargs git push") is None
    # a for/case header is not a command: unread, and the segment is opaque
    assert inner_of("for f in *.py; do wc -l $f; done") is None


def test_builtin_cd_and_arithmetic_command():
    """3.2 (a) and (b): ``builtin cd`` is a wrapper whose program is the cd
    (the later segments move, fix-3-C2-7), and a segment whose program word
    begins ``((`` is an arithmetic command, opaque (fix-5-C2-1) — its ``<<``
    no here-document opener, so a cat after it keeps its own body."""
    segments = parse("builtin cd /tmp && git status", "/tmp/wt").segments
    assert [s.program for s in segments] == ["cd", "git"]
    assert segments[1].where == "/tmp"
    arithmetic = parse("(( x <<= 1 ))", "/tmp/wt").segments
    assert len(arithmetic) == 1 and arithmetic[0].opaque
    heredoc = parse("(( x << 1 )) && cat <<'EOF'\nhello\nEOF", "/tmp/wt").segments
    assert [s.program for s in heredoc] == ["(( x << 1 ))", "cat"]
    assert heredoc[0].opaque and heredoc[1].opaque


def test_pipe_fed_shell_unread():
    inner = inner_of("echo 'git push origin develop' | sh")
    assert inner is None


def test_nothing_inside_is_none():
    assert inner_of("git status") is None


def test_opaque_flag_and_fields_unchanged():
    segment = parse('git commit -m "$(cat x)"', "/tmp/wt").segments[0]
    assert segment.opaque  # as built
    assert segment.args[1] == "-m"  # every other field keeps today's value


def test_cd_threading_stays_inside():
    segments = parse("cd /tmp && git status", "/tmp/wt").segments
    assert segments[1].where == "/tmp"
    # a subshell's cd stays inside: the subshell's own where is "" (it
    # moves), and its interior threads from the directory before it
    sub = parse("(cd /tmp) && git status", "/tmp/wt").segments[0]
    assert sub.where == ""  # the subshell moves: the parse promises nothing
    assert [(s.program, s.where) for s in sub.inner] == [
        ("cd", "/tmp/wt")]  # the cd stays inside the subshell


def test_pipeline_cd_moves_nothing_and_unknown_at_the_end():
    # M5, decision D10
    segments = parse("cd sub | cat; basename \"$PWD\"", "/tmp/wt").segments
    assert segments[1].where == "/tmp/wt"  # another element follows: no move
    segments = parse("true | cd sub; basename \"$PWD\"", "/tmp/wt").segments
    assert segments[2].where == ""  # the pipeline's last: unknown


def test_odd_names():
    inner = inner_of("echo \"$(git -C 'sp ace é' status)\"")
    assert inner is not None
    assert inner[0].program == "git"
    assert inner[0].args[:2] == ("-C", "sp ace é")


def test_rows():
    """Section 6's per-finding rows of the plan, the interior readings the
    widening rests on, one row each (the finding WR-rules-order-9, part 9):
    the D2 constructs, the depth, the unread cases. The breaks live in the
    dedicated tests above."""
    # a substitution's and a subshell's interior read (D2, ORCH-10's texts)
    assert [s.program for s in inner_of("git push $(git merge-base HEAD develop)")] == ["git"]
    assert [s.program for s in inner_of("(cd /tmp && make)")] == ["cd", "make"]
    # a shell interpreter's command string (fix-4-C2-2's reading)
    assert [s.program for s in inner_of("sh -c 'cd /tmp && git status'")] == ["cd", "git"]
    # the depth: three read, the fourth not (fix-5-C2-1's neighbours). The
    # fourth level is itself a readable `sh -c "git status"`, whose inner a
    # deeper reading would carry: with the constant raised the row goes red,
    # as test_depth_three_read_four_not does (the finding WR-rules-order-9)
    three = parse("sh -c 'sh -c \"sh -c \\\"echo deep\\\"\"'", "/tmp/wt").segments[0]
    assert three.inner is not None
    assert three.inner[0].inner is not None
    assert three.inner[0].inner[0].inner is not None
    assert three.inner[0].inner[0].inner[0].inner is None
    four = parse(
        "sh -c 'sh -c \"sh -c \\\"sh -c \\\\\\\"git status\\\\\\\"\\\"\"'",
        "/tmp/wt",
    ).segments[0]
    assert four.inner is not None
    assert four.inner[0].inner is not None
    assert four.inner[0].inner[0].inner is not None
    assert four.inner[0].inner[0].inner[0].inner is None
    # the unread opacities (fix-3-C2-7's eval; WR-rules-order-7's headers)
    assert inner_of("eval 'echo x'") is None
    assert inner_of("xargs git push") is None
    assert inner_of("for f in *.py; do wc -l $f; done") is None
    # a data here-document is no blind spot (ORCH-10)
    assert inner_of("cat <<'EOF'\ngit push origin develop\nEOF") is None
    # names with a space and an accent read whole (fix-3-C1-5's kin)
    assert inner_of("echo \"$(git -C 'sp ace é' status)\"")[0].args[:2] == (
        "-C", "sp ace é")


def test_spans_and_without_spans():
    assert spans("x $(a) y `b`") == ("a", "b")
    assert without_spans("git diff $(git merge-base HEAD develop)") == "git diff "
    assert spans("plain") == ()
    assert without_spans("plain") == "plain"
    # the message's own punctuation is text: the heredoc body is cut first
    word = "$(cat <<'EOF'\n1) run `git push origin develop` later\nEOF\n)"
    assert spans(word) == ("cat <<'EOF'\n",)


def _seg(command: str, where: str = "/tmp/proj"):
    return parse(command, where).segments[0]


def test_state_writers(tmp_path):
    """WW-6 through the write-scopes rule itself, both ways (the finding
    WR-rules-order-6): the writers name a state target and are refused, the
    read-only forms — an ``rsync`` from the state, a ``tar`` listing, an
    ``install`` whose destination is beside it, a ``curl -O`` — pass, and a
    ``git -C`` relocation is read where git would run."""
    import shlex

    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_runner import base_env
    from vsdd.hooks import registry

    p = rule_projects.story_project(tmp_path)
    (p.worktree / "src").mkdir(exist_ok=True)
    (p.worktree / "src" / "lib.rs").write_text("x\n", encoding="utf-8")
    (p.worktree / ".factory" / "demo").mkdir(parents=True, exist_ok=True)
    row = next(entry for entry in registry.RULES if entry.id == "write-scopes")

    def run(command, agent_type="vsdd-factory:implementer"):
        payload = helpers.payload("PreToolUse/bash-main.json")
        payload["cwd"] = str(p.worktree)
        payload["agent_type"] = agent_type
        payload["agent_id"] = "inner-writers"
        payload["tool_input"] = {"command": command}
        return helpers.run_hook(payload, "gate", entries=(row,),
                                env=base_env(p.root))

    state = ".factory/demo/a.txt"
    wt = shlex.quote(str(p.worktree))
    for command in (
        f"install -m 644 x {state}",
        f"rsync -a x {state}",
        "tar -xf x.tar -C .factory",
        "tar -czf .factory/demo/out.tgz -C . src",
        # the long spellings compared without their dashes, an old-style
        # bundled first argument read (the finding WR-rules-order-6, break:
        # the dashes kept; -O taking a value)
        "tar xzf /tmp/rules-order-in-a.tgz -C .factory",
        "tar --extract -f /tmp/rules-order-in-a.tar -C .factory",
        "tar --extract --file=/tmp/rules-order-in-a.tar --directory=.factory",
        "tar --create --file .factory/demo/b.tar src",
        "tar cf .factory/demo/b.tar src",
        # an attached value is one word the reader moves past (the finding
        # WR-rules-order-C2-1, break: the attached branch not advancing)
        f"curl --output={state} https://example.invalid/x",
        "tar -xf a.tar --directory=.factory",
        "tar -C.factory -xf a.tar",
        f"curl -O -o {state} https://example.invalid/x",
        f"wget -O {state} https://example.invalid/x",
        f"patch {state} < x.diff",
        "git -C .factory rm demo/a.txt",
    ):
        code, _out, err = run(command)
        assert code == 10, (command, err)
        # each row's own block code, not only the rule's name (the finding
        # WR-rules-order-6): every writer here strays into the state
        assert "write-scopes/stray_state_path" in err, (command, err)
    # the read-only forms: sources read from the state, destinations beside
    # it, listings, and a status
    for command in (
        "rsync -a .factory/ /tmp/rules-order-rsync-b/",
        "tar -czf /tmp/rules-order-out.tgz -C .factory .",
        "install -m 644 .factory/factory.toml /tmp/rules-order-x",
        "install -m 644 src/lib.rs /tmp/rules-order-x",
        "curl -O https://example.invalid/x",
        "tar -tzf .factory/demo/out.tgz",
        "git -C .factory status",
        f"git -C .factory log --oneline $(git -C {wt} merge-base HEAD develop)",
    ):
        code, _out, err = run(command)
        assert code == 0, (command, err)
