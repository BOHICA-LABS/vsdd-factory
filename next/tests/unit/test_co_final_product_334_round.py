"""The round's cells for ORCH-1687: B2 of the read walls reads the body of
every here-document of the command, as it reads the segment's own text —
the page's letter, by the orchestrating session's word on the way. Every
cell runs through the real hook entry with the whole registry
(``entries=None``) on the landed helpers of tests/hooks/test_walls_read_rule.py
(imported, never edited). The forbidden direction is measured beside the
cells: no cell moves from refused to passed, and a body that holds no denied
class's own path answers as on the base."""

from __future__ import annotations

import subprocess

import pytest

from tests.hooks.test_spike_walled_worktree import walled_project
from tests.hooks.test_walls_read_rule import (
    HOLDOUT_EVALUATOR,
    allowed,
    blocks,
    fire,
    make,
    tool_payload,
)

BODY_READ = 'print(open(".factory/holdout/HS-001.md").read())'


def _heredoc(opener: str, body: str, closer: str = "EOF") -> str:
    return f"{opener}\n{body}\n{closer}"


#: The finding's forms, each with the denied class's own path typed plainly
#: in a here-document body; each is refused read-walls/class_denied after the
#: fix, where its here-string or argument twin is refused too.
FORMS = (
    ("quoted delimiter", _heredoc("python3 - <<'EOF'", BODY_READ)),
    ("unquoted delimiter", _heredoc("python3 - <<EOF", BODY_READ)),
    ("no dash", _heredoc("python3 <<'EOF'", BODY_READ)),
    ("pathlib", _heredoc(
        "python3 - <<'EOF'",
        'from pathlib import Path\nprint(Path(".factory/holdout/HS-001.md").read_text())',
    )),
    ("behind uv run", _heredoc("uv run python - <<'EOF'", BODY_READ)),
    ("output redirect", _heredoc("python3 - <<'EOF' > out.txt", BODY_READ)),
    ("after cd, relative", _heredoc(
        "cd src && python3 - <<'EOF'",
        'print(open("../.factory/holdout/HS-001.md").read())',
    )),
    ("perl", _heredoc("perl - <<'EOF'", 'open(my $f, "<", ".factory/holdout/HS-001.md");')),
    ("ruby", _heredoc("ruby - <<'EOF'", 'puts File.read(".factory/holdout/HS-001.md")')),
    ("node", _heredoc("node <<'EOF'", "require('fs').readFileSync('.factory/holdout/HS-001.md','utf8')")),
    ("listing in the body", _heredoc("python3 - <<'EOF'", 'import os\nprint(os.listdir(".factory/holdout"))')),
    ("body as data for xargs", _heredoc("xargs cat <<'EOF'", ".factory/holdout/HS-001.md")),
    ("body as data for a loop", _heredoc(
        "while read f; do cat \"$f\"; done <<'EOF'", ".factory/holdout/HS-001.md",
    )),
    ("body dereferenced in a substitution", _heredoc(
        "cat $(cat <<'EOF'", ".factory/holdout/HS-001.md", "EOF\n)",
    )),
    ("body piped to the interpreter", _heredoc("cat <<'EOF' | python3", ".factory/holdout/HS-001.md")),
    ("script written then run", _heredoc("cat > run334.py <<'EOF'", BODY_READ) + "\npython3 run334.py"),
)


@pytest.mark.parametrize("name,command", FORMS, ids=[name for name, _command in FORMS])
def test_heredoc_body_mention_is_refused_like_its_twin(tmp_path, name, command):
    """Every form of the finding, for a caller walled from the holdout: the
    mention of the class's own path in the body is refused class_denied, the
    same answer its here-string and argument twins get (the twins are pinned
    by test_bash_tokens and test_bash_mentions of the landed file)."""
    project = make(tmp_path)
    err = blocks(project, tool_payload("Bash", {"command": command}), "class_denied", entries=None)
    assert "read-walls/class_denied" in err


def test_twins_agree_cell_for_cell(tmp_path):
    """The sampled command and its here-string and -c twins answer one
    verdict: refused, the same code, from one row."""
    project = make(tmp_path)
    twins = (
        "cat .factory/holdout/HS-001.md",
        'python3 -c "print(open(\'.factory/holdout/HS-001.md\').read())"',
        "python3 <<< .factory/holdout/HS-001.md",
        _heredoc("python3 - <<'EOF'", BODY_READ),
    )
    seen = set()
    for command in twins:
        code, _out, err = fire(project, tool_payload("Bash", {"command": command}), entries=None)
        assert code == 10, err
        assert "read-walls/class_denied" in err, err
        seen.add("class_denied")
    assert seen == {"class_denied"}


def test_body_without_a_denied_path_answers_as_on_the_base(tmp_path):
    """A body that holds no denied class's own path answers as on the base,
    byte for byte: the everyday here-document of the agent passes."""
    project = make(tmp_path)
    allowed(project, tool_payload(
        "Bash", {"command": _heredoc("python3 - <<'EOF'", "print('hello world')")},
    ), entries=None)
    allowed(project, tool_payload(
        "Bash",
        {"command": _heredoc("git commit -F - <<'MSG'", "note: the ingest sweep is done\nfew fixes left", "MSG")},
    ), entries=None)


def test_a_note_heredoc_naming_the_holdout_folder_is_refused(tmp_path):
    """The named kind of the bound: a note written by a here-document that
    names the holdout's folder is newly refused under the page's letter, and
    the refusal's Instead is the body's own way on: the Write tool for a note
    that must name the path, beside the class's own route for a read
    (finding ORCH-1687, its second part)."""
    project = make(tmp_path)
    err = blocks(
        project,
        tool_payload(
            "Bash",
            {"command": _heredoc(
                "git commit -F - <<'MSG'",
                "note: the scenario .factory/holdout/HS-001.md is kept",
                "MSG",
            )},
        ),
        "class_denied",
        entries=None,
    )
    assert "Write tool" in err, err
    assert "This wall is locked. Work from what your prompt gives you" in err, err


def test_shell_reader_heredoc_answers_as_today(tmp_path):
    """A here-document fed to a shell keeps its one answer: the parse holds
    that body in the segment's text already, and the fix reads the same
    refusal there — no cell of it moves."""
    project = make(tmp_path)
    blocks(
        project,
        tool_payload("Bash", {"command": _heredoc("sh <<'EOF'", "cat .factory/holdout/HS-001.md")}),
        "class_denied",
        entries=None,
    )


def test_an_allowed_nested_class_in_a_body_stays_allowed(tmp_path):
    """A class the row allows inside a denied one stays allowed when its
    path stands in a body: the mention scan of a body keeps the nested
    allowance, as the raw text's scan does."""
    project = make(tmp_path)
    (project / ".factory" / "specs" / "product").mkdir(parents=True, exist_ok=True)
    (project / ".factory" / "specs" / "product" / "brief.md").write_text("brief\n", encoding="utf-8")
    allowed(project, tool_payload(
        "Bash",
        {"command": _heredoc(
            "python3 - <<'EOF'",
            'print(open(".factory/specs/product/brief.md").read())',
        )},
        agent=HOLDOUT_EVALUATOR,
    ), entries=None)


def test_the_evaluators_story_heredoc_is_refused(tmp_path):
    """The holdout-evaluator's story file, typed into a body, is refused as
    its cat twin is."""
    project = make(tmp_path)
    story = project / ".factory" / "stories" / "S-1.01.md"
    story.parent.mkdir(parents=True, exist_ok=True)
    story.write_text("story text\n", encoding="utf-8")
    blocks(
        project,
        tool_payload(
            "Bash",
            {"command": _heredoc(
                "python3 - <<'EOF'",
                'print(open(".factory/stories/S-1.01.md").read())',
            )},
            agent=HOLDOUT_EVALUATOR,
        ),
        "class_denied",
        entries=None,
    )
    blocks(project, tool_payload(
        "Bash", {"command": "cat .factory/stories/S-1.01.md"}, agent=HOLDOUT_EVALUATOR,
    ), "class_denied", entries=None)


def test_every_body_of_the_command_is_read_once_a_command(tmp_path):
    """The reading is of the whole command: a body behind another segment's
    opener is read as the segment's own text is, and the reader's one cut of
    the text is paid once a command — the same list object answers the same
    text from the cache."""
    project = make(tmp_path)
    blocks(
        project,
        tool_payload(
            "Bash",
            {"command": "echo hello ; " + _heredoc("python3 - <<'EOF'", BODY_READ)},
        ),
        "class_denied",
        entries=None,
    )
    from vsdd.rules.read_walls import _heredoc_bodies

    text = "python3 - <<'EOF'\nprint(1)\nEOF"
    assert _heredoc_bodies(text) is _heredoc_bodies(text)


def test_the_why_names_the_body_where_the_path_stands(tmp_path):
    """ORCH-1687's first part: a body hit's Why holds the body's own line —
    the segment's text, the opener, then the line that names the path — and
    never reads as if the segment's text alone were the denied thing."""
    project = make(tmp_path)
    err = blocks(
        project,
        tool_payload("Bash", {"command": "echo hello ; " + _heredoc("python3 - <<'EOF'", BODY_READ)}),
        "class_denied",
        entries=None,
    )
    assert ".factory/holdout/HS-001.md" in err, err
    assert "echo hello is in" not in err, err
    err = blocks(
        project,
        tool_payload("Bash", {"command": _heredoc("cd src && python3 - <<'EOF'", BODY_READ)}),
        "class_denied",
        entries=None,
    )
    assert ".factory/holdout/HS-001.md" in err, err
    assert "cd src is in" not in err, err


def test_a_walled_spikes_path_in_a_body_names_the_spike(tmp_path):
    """ORCH-1687's first part, the kept worktree: a body line that names a
    walled spike's worktree names the spike in the Why, as its ``-c`` twin
    does — the Why's shown text carries the body's line where the path
    stands."""
    root, _worktree, entry_id = walled_project(tmp_path)
    command = (
        "python3 - <<'EOF'\n"
        f"print(open(\".claude/worktrees/{_worktree.name}/secret.md\").read())\n"
        "EOF"
    )
    _code, _out, err = fire(root, tool_payload("Bash", {"command": command}), entries=None)
    assert "read-walls/class_denied" in err, err
    assert f"walled spike {entry_id}" in err, err


def test_the_second_body_of_two_openers_on_one_line_is_read(tmp_path):
    """Every body is read (finding co-final-product-334-C1-1): two
    here-document openers on one line, the path typed in the second body, is
    refused as the page's letter says."""
    project = make(tmp_path)
    blocks(
        project,
        tool_payload("Bash", {"command": "cat <<A <<B\nnothing\nA\n.factory/holdout/HS-001.md\nB"}),
        "class_denied",
        entries=None,
    )


def test_the_second_heredoc_of_two_segments_is_read(tmp_path):
    """Every body is read (finding co-final-product-334-C1-1): the path typed
    in the second of two here-documents of two segments is refused."""
    project = make(tmp_path)
    blocks(
        project,
        tool_payload("Bash", {"command": (
            "python3 - <<'A'\nprint(1)\nA\n"
            "python3 - <<'B'\nprint(open(\".factory/holdout/HS-001.md\").read())\nB"
        )}),
        "class_denied",
        entries=None,
    )


# --- the second pass (co-final-product-334-r2) ---------------------------------

#: The distinctive tail of the body's own sentence, word for word as the
#: ruling (W1) of the pass types it, under (Q2)(a).
BODY_NOTE_TAIL = (
    "leave the path out of the text, or write the note with the Write tool "
    "where your writes are allowed."
)

#: The ruling (W2)'s RED FIRST forms: a compound whose opener hangs on a
#: later segment, or inside its arm — each refused with a Why that holds the
#: opener's own segment with its opener, and none of the segment the walk
#: happened to stand at beside an opener that is not its.
OPENER_COMPOUNDS = (
    ("two segments", "echo hello ; " + _heredoc("python3 - <<'EOF'", BODY_READ),
     "python3 - <<", "echo hello <<"),
    ("after cd", _heredoc(
        "cd src && python3 - <<'EOF'",
        'print(open("../.factory/holdout/HS-001.md").read())',
    ), "python3 - <<", "cd src <<"),
    ("in a compound's arm", _heredoc("if true; then python3 - <<'EOF'", BODY_READ) + "\nfi",
     "then python3 - <<", "if true <<"),
    ("a loop's closer", _heredoc("while read f; do cat \"$f\"; done <<'EOF'", BODY_READ),
     "done <<", "while read f <<"),
)

#: The ruling (W1)'s classes, their own routes as the class's raw-text twin
#: prints them, and the class's own path the twin reads.
ROUTE_CLASSES = (
    ("holdout", BODY_READ, "This wall is locked.", ".factory/holdout/HS-001.md"),
    ("cache", 'print(open(".factory/local/index.json").read())', "vsdd list <kind>",
     ".factory/local/index.json"),
    ("runs", 'print(open(".factory/local/runs/S-1.01.json").read())', "vsdd review show <unit>",
     ".factory/local/runs/S-1.01.json"),
)


def _the_instead_line(err: str) -> str:
    """The answer's Instead line, whole."""
    for line in err.splitlines():
        if line.startswith("Instead: "):
            return line
    raise AssertionError(f"no Instead line in: {err}")


@pytest.mark.parametrize(
    "name,command,own,alien", OPENER_COMPOUNDS, ids=[c[0] for c in OPENER_COMPOUNDS],
)
def test_the_whys_segment_is_the_openers_own(tmp_path, name, command, own, alien):
    """The remainder of ORCH-1687: the Why of a body hit is built from the
    segment that carries the body's opener, with that opener as typed —
    never from the segment the walk happened to stand at, paired with
    another segment's opener."""
    project = make(tmp_path)
    err = blocks(project, tool_payload("Bash", {"command": command}), "class_denied", entries=None)
    assert own in err, err
    assert alien not in err, err


def test_the_opener_is_shown_as_typed(tmp_path):
    """The dash and the quotes of an opener are the caller's (the ruling's
    `<<-EOF` and `<<'EOF'`): the Why holds the dash where it is typed — the
    dashed and quoted form and the bare dashed form each in its own cell —
    and the middle body of three openers on one line carries its own quoted
    delimiter, not the bare one."""
    project = make(tmp_path)
    err = blocks(
        project,
        tool_payload("Bash", {"command": _heredoc("python3 - <<-'EOF'", BODY_READ)}),
        "class_denied",
        entries=None,
    )
    assert "<<-'EOF'" in err, err
    err = blocks(
        project,
        tool_payload("Bash", {"command": _heredoc("python3 - <<-EOF", BODY_READ)}),
        "class_denied",
        entries=None,
    )
    assert "<<-EOF" in err, err
    err = blocks(
        project,
        tool_payload("Bash", {"command": _heredoc(
            "cat <<'A0' <<'A1' <<'A2'",
            "inert\nA0\n.factory/holdout/HS-001.md\nA1\nalso inert\nA2",
        )}),
        "class_denied",
        entries=None,
    )
    assert "<<'A1'" in err, err


def test_the_paths_line_is_named_in_the_whys_line(tmp_path):
    """The hit line's choice stands (its break row is held beside it): of a
    body of two lines the Why holds the line where the path stands, not the
    body's first."""
    project = make(tmp_path)
    err = blocks(
        project,
        tool_payload("Bash", {"command": _heredoc(
            "python3 - <<'EOF'",
            'from pathlib import Path\nprint(Path(".factory/holdout/HS-001.md").read_text())',
        )}),
        "class_denied",
        entries=None,
    )
    assert "print(Path(" in err, err
    assert "from pathlib import Path" not in err, err


def test_the_hit_lines_helper_answers_the_body_itself_as_a_fallback():
    """The helper of the hit line stays total: a body whose mention no
    single line carries — sent by no caller today — answers the body
    itself, the helper's last line."""
    from vsdd.rules.read_walls import _body_hit_line

    pairings = (("holdout", ".factory/holdout", ()),)
    assert _body_hit_line("nothing of a wall here", pairings) == "nothing of a wall here"
    assert _body_hit_line(
        "print(1)\n.factory/holdout/HS-001.md", pairings,
    ) == ".factory/holdout/HS-001.md"


#: The (Q2)(a) sentence, typed here as a literal (finding
#: co-final-product-334-C2-1, its part (2)): the Instead line of a body cell
#: is this sentence, one blank, then the raw-text twin's Instead line.
BODY_NOTE_SENTENCE = (
    "A path of a denied class typed in a here-document's body is refused "
    "whatever reads the body, as it is in an argument: leave the path out "
    "of the text, or write the note with the Write tool where your writes "
    "are allowed."
)


@pytest.mark.parametrize(
    "name,body,route,path", ROUTE_CLASSES, ids=[c[0] for c in ROUTE_CLASSES],
)
def test_a_body_cell_keeps_the_classs_own_route(tmp_path, name, body, route, path):
    """The body refusal keeps the class's own route (finding
    co-final-product-334-C2-1, with ORCH-1785): the body's sentence stands
    in front of the route ::_class_block gives the same class, and the
    Instead line is the (Q2)(a) sentence — typed as the literal above, not
    read from the product's constant — one blank, then the raw-text twin's
    Instead line exactly: the order and the whole route held together."""
    project = make(tmp_path)
    twin = blocks(
        project,
        tool_payload("Bash", {"command": f"cat {path}"}),
        "class_denied",
        entries=None,
    )
    err = blocks(
        project,
        tool_payload("Bash", {"command": _heredoc("python3 - <<'EOF'", body)}),
        "class_denied",
        entries=None,
    )
    twin_line = _the_instead_line(twin)
    body_line = _the_instead_line(err)
    expected = f"Instead: {BODY_NOTE_SENTENCE} {twin_line[len('Instead: '):]}"
    assert body_line == expected, err
    assert route in err, err
    assert "Write tool" in err, err
    assert BODY_NOTE_TAIL in err, err


def _n_openers(n, k):
    """A command of n here-document openers on one line, the denied path
    typed in body k alone, the other bodies inert."""
    command = "cat" + "".join(f" <<'D{i}'" for i in range(n)) + "\n"
    for i in range(n):
        command += (BODY_READ if i == k else "print(1)") + "\n" + f"D{i}" + "\n"
    return command


def _n_segments(n, k):
    """A command of n here-documents of n segments, the denied path typed
    in body k alone, the other bodies inert."""
    return "\n".join(
        f"python3 - <<'D{i}'\n{BODY_READ if i == k else 'print(1)'}\nD{i}"
        for i in range(n)
    )


@pytest.mark.parametrize("shape", ("openers", "segments"))
@pytest.mark.parametrize("n,k", [(n, k) for n in (2, 3) for k in range(n)])
def test_the_denied_path_in_body_k_of_n_is_refused(tmp_path, n, k, shape):
    """Finding co-final-product-334-C2-2 with ORCH-1786: the denied path in
    body k of n, for n in (2, 3) and every k, the other bodies inert, in
    both shapes — n openers on one line, and n segments — is refused."""
    project = make(tmp_path)
    command = _n_openers(n, k) if shape == "openers" else _n_segments(n, k)
    blocks(
        project,
        tool_payload("Bash", {"command": command}),
        "class_denied",
        entries=None,
    )


@pytest.mark.parametrize("where", ("before", "behind"))
def test_a_here_string_beside_a_here_document_hides_nothing(tmp_path, where):
    """A here-string in the command — before the here-document or behind
    it — hides no body: a here-string opens nothing, and the body's scan
    reads the denied path however near the here-string stands."""
    project = make(tmp_path)
    document = _heredoc("python3 - <<'EOF'", BODY_READ)
    command = (
        "echo <<< inert ; " + document if where == "before" else document + "\necho <<< inert"
    )
    blocks(project, tool_payload("Bash", {"command": command}), "class_denied", entries=None)


@pytest.mark.parametrize("line", range(5))
def test_a_body_of_five_lines_names_the_path_on_each_line_in_turn(tmp_path, line):
    """A body of five lines is read on every line (ORCH-1786's M11): the
    path stands on each line of the body in turn, and every form of it is
    refused."""
    project = make(tmp_path)
    lines = [f"print({i})" for i in range(5)]
    lines[line] = BODY_READ
    blocks(
        project,
        tool_payload("Bash", {"command": _heredoc("python3 - <<'EOF'", "\n".join(lines))}),
        "class_denied",
        entries=None,
    )


# --- the third pass (co-final-product-334-r2-2) ---------------------------------

HOLDOUT_PAIRINGS = (("holdout", ".factory/holdout", ()),)
CACHE_PAIRINGS = (("cache", ".factory/local/index.json", ()),)


def test_the_distinct_delimiters_body_names_its_outer_carrier(tmp_path):
    """Finding ORCH-1687's remainder, kept by its own tests: a substitution's
    here-document typed before the outer segment's own opener, with distinct
    delimiters, pairs the path's body with the outer segment and its opener
    as typed — the count alone, or no rescue by the delimiter, pairs it with
    the walked segment. The deep form: a body whose own carrier stands past
    the parse's depth, so the parse holds fewer openers of the delimiter
    than the cut has bodies of it — the rescue is bounded by the count, no
    carrier is named, and the Why is the opener alone with the line (the
    ruling (Z1) of the pass co-final-product-334-r3)."""
    project = make(tmp_path)
    command = "python3 $(cat <<'A'\ninert\nA\n) - <<'B'\n" + BODY_READ + "\nB"
    err = blocks(project, tool_payload("Bash", {"command": command}), "class_denied", entries=None)
    assert ") - <<'B' ... print(open(" in err, err
    assert "cat <<'B' ... print(open(" not in err, err
    assert "cat <<'A' ... print(open(" not in err, err
    deep = (
        "python3 $(l1$(l2$(l3$(l4$(cat <<'B'\n" + BODY_READ + "\nB\n))))) - <<'C'\nz\nC\n"
        "printf inert <<'B'\njunk2\nB"
    )
    err = blocks(project, tool_payload("Bash", {"command": deep}), "class_denied", entries=None)
    assert "Why: <<'B' ... print(open(" in err, err
    assert "printf inert <<'B' ... print(open(" not in err, err
    assert "python3 $(l1" not in err, err
    beyond = "python3 $(l1$(l2$(l3$(l4$(cat <<'X'\njunk\nX\n))))) - <<'D'\n" + BODY_READ + "\nD"
    err = blocks(project, tool_payload("Bash", {"command": beyond}), "class_denied", entries=None)
    assert ") - <<'D' ... print(open(" in err, err
    assert "Why: <<'D' ... print(open(" not in err, err


def test_two_equal_delimiters_show_the_seconds_opener(tmp_path):
    """The second of two equal delimiters carries its own opener as typed
    (finding ORCH-1687): the place among the equal delimiters and the typed
    spellings agree — the place read as zero, or the first spelling taken
    for every body, shows the first segment's bare opener instead."""
    project = make(tmp_path)
    command = "cat <<EOF\ninert\nEOF\npython3 - <<'EOF'\n" + BODY_READ + "\nEOF"
    err = blocks(project, tool_payload("Bash", {"command": command}), "class_denied", entries=None)
    assert "python3 - <<'EOF' ... print(open(" in err, err
    assert "python3 - <<EOF ... print(open(" not in err, err
    assert "cat <<EOF ... print(open(" not in err, err


def test_a_substitutions_carrier_is_walked_for_its_opener(tmp_path):
    """The inner segments of the walk are kept (finding ORCH-1687): an
    opener hanging on a segment inside a substitution is found, and the Why
    names that segment, not the opener alone."""
    project = make(tmp_path)
    command = "x=$(python3 - <<'EOF'\n" + BODY_READ + "\nEOF\n)"
    err = blocks(project, tool_payload("Bash", {"command": command}), "class_denied", entries=None)
    assert "python3 - <<'EOF' ... print(open(" in err, err


def test_a_here_strings_own_word_steals_no_opener(tmp_path):
    """A here-string whose word is the body's own delimiter steals no opener
    (finding co-final-product-334-r2-C1-1, its third form): the ``<<<`` is
    no opener and its ``<<`` is not looked for alone — the Why holds the
    here-document's carrier with its opener as typed."""
    project = make(tmp_path)
    command = "cat <<<EOF ; python3 - <<'EOF'\n" + BODY_READ + "\nEOF"
    err = blocks(project, tool_payload("Bash", {"command": command}), "class_denied", entries=None)
    assert "python3 - <<'EOF' ... print(open(" in err, err
    assert "cat <<" not in err, err


def test_the_bodies_are_scanned_once_a_command(tmp_path, monkeypatch):
    """The bodies' scan is paid once a command, as the cut is (the ruling's
    (W2)): a command of three segments fires the body scan the same number
    of times as a command of one — never once a segment."""
    from vsdd.rules import read_walls

    project = make(tmp_path)
    real = read_walls._body_hit
    calls = []

    def counted(text, pairings):
        calls.append(text)
        return real(text, pairings)

    monkeypatch.setattr(read_walls, "_body_hit", counted)
    one = "python3 - <<'A'\nprint(1)\nA"
    allowed(project, tool_payload("Bash", {"command": one}), entries=None)
    first = len(calls)
    assert first >= 1
    three = one + "\npython3 - <<'B'\nprint(2)\nB\npython3 - <<'C'\nprint(3)\nC"
    allowed(project, tool_payload("Bash", {"command": three}), entries=None)
    second = len(calls) - first
    assert second == first, (first, second)


def test_the_call_owns_its_body_scan_cache():
    """The hit of the bodies is kept in the cache the call's own context
    carries, under a key that holds the pairings (finding ORCH-1687): two
    pairings get their own answers and their own keys, and a second context
    rescans — no state of the module answers a call."""
    import types

    from vsdd.rules import read_walls

    text = "python3 - <<'EOF'\n" + BODY_READ + "\nEOF"
    ctx = types.SimpleNamespace(command=types.SimpleNamespace(text=text), _cache={})
    first = read_walls._command_body_hit(ctx, HOLDOUT_PAIRINGS)
    assert first is not None
    other = read_walls._command_body_hit(ctx, CACHE_PAIRINGS)
    assert other is None
    assert len(ctx._cache) == 2
    fresh = types.SimpleNamespace(command=types.SimpleNamespace(text=text), _cache={})
    assert read_walls._command_body_hit(fresh, HOLDOUT_PAIRINGS) == first
    assert len(fresh._cache) == 1


def test_the_scan_answers_a_context_that_carries_no_cache():
    """The scan stays total for a context that carries no cache of its own
    (the finding's never-reached branch, reached): the bodies' hit is
    answered directly."""
    import types

    from vsdd.rules import read_walls

    text = "python3 - <<'EOF'\n" + BODY_READ + "\nEOF"
    ctx = types.SimpleNamespace(command=types.SimpleNamespace(text=text))
    assert read_walls._command_body_hit(ctx, HOLDOUT_PAIRINGS) is not None


def test_the_shown_head_leaves_no_blank_part():
    """The Why's head joins its parts without a blank left by an empty one
    (finding ORCH-1687): where no parsed segment carries the opener, the
    shown text is the opener alone with the line."""
    import types

    from vsdd.rules import read_walls

    empty = types.SimpleNamespace(command=types.SimpleNamespace(text="", segments=()))
    assert read_walls._body_shown(empty, 5, "ZZ", "the line") == "<<ZZ ... the line"


#: The differential grid of finding co-final-product-334-r2-C1-1: eleven
#: shapes by seven delimiter spellings, with equal and with distinct
#: delimiters, each beside nothing, beside a here-string whose word is the
#: body's own delimiter, and beside a quoted ``<<`` — every cell refused,
#: the Why holding the opener's own segment and the opener as typed.
GRID_SHAPES = (
    ("plain", "", "python3 - {op}\n{body}{term}", "", "python3 -"),
    ("semi", "echo hello ; ", "python3 - {op}\n{body}{term}", "", "python3 -"),
    ("and", "echo hello && ", "python3 - {op}\n{body}{term}", "", "python3 -"),
    ("pipe", "echo hello | ", "python3 - {op}\n{body}{term}", "", "python3 -"),
    ("subshell", "", "( python3 - {op}\n{body}{term}\n)", "", "python3 -"),
    ("brace", "", "{{ python3 - {op}\n{body}{term}\n}}", "", "{ python3 -"),
    ("function", "", "f() {{ python3 - {op}\n{body}{term}\n}}", "", "{ python3 -"),
    ("subst-before", "", "python3 $(cat <<'ZZ'\njunk\nZZ\n) - {op}\n{body}{term}", "",
     ") -"),
    ("subst-behind", "", "python3 - {op} $(echo inert)\n{body}{term}", "",
     "python3 - $(echo inert)"),
    ("dq-subst-before", "echo \"$(cat {op}\njunk\n{term}\n)\" ; ",
     "python3 - {op}\n{body}{term}", "", "python3 -"),
    ("loop", "", "while read f; do cat \"$f\"; done {op}\n{body}{term}", "", "done"),
    ("if-arm", "", "if true; then python3 - {op}\n{body}{term}\nfi", "", "then python3 -"),
)

#: Spellings a shape leaves out, with the why: the reader's quote scan reads
#: no substitution inside double quotes, so where the shape itself stands in
#: a double-quoted word a delimiter spelling that holds a double quote or a
#: backslash would be read unlike sh reads it — the cell would measure the
#: scan's gap and not the pairing (finding co-final-product-334-r2-C2-1).
#: The spellings kept hold neither.
GRID_SKIPPED_SPELLINGS = {"dq-subst-before": ("double", "backslash")}

#: The delimiter spellings: the opener as typed and the terminator line —
#: the reader's own cut ends a backslash-quoted opener's body at the
#: delimiter as it names it, backslash and all.
GRID_SPELLINGS = (
    ("bare", "<<EOF", "EOF"),
    ("single", "<<'EOF'", "EOF"),
    ("double", '<<"EOF"', "EOF"),
    ("backslash", "<<\\EOF", "\\EOF"),
    ("partly", "<<E'OF'", "E'OF'"),
    ("dashed", "<<-EOF", "EOF"),
    ("blank", "<< EOF", "EOF"),
)


def test_every_shape_pairs_its_opener_as_typed(tmp_path):
    """The grid: every shape by every spelling, equal and distinct
    delimiters, beside nothing, a here-string and a quoted ``<<`` — refused,
    with the Why holding the opener's own segment and the opener as typed,
    and never the decoy's segment for the body's opener."""
    project = make(tmp_path)
    for shape, before, body_template, _after, carrier in GRID_SHAPES:
        for spelling, op, term in GRID_SPELLINGS:
            if spelling in GRID_SKIPPED_SPELLINGS.get(shape, ()):
                continue
            for equal in (True, False):
                for beside in ("none", "here-string", "quoted"):
                    decoy = (
                        f"printf inert {op}\njunk\n{term}\n"
                        if equal else "printf inert <<'ZZ'\njunk\nZZ\n"
                    )
                    head = (
                        "" if beside == "none"
                        else "echo <<< EOF ; " if beside == "here-string"
                        else (f'echo "{op}" ; ' if '"' not in op else f"echo '{op}' ; ")
                    )
                    body = ".factory/holdout/HS-001.md\n" if shape == "loop" else BODY_READ + "\n"
                    command = (
                        head + before.format(op=op, term=term)
                        + decoy + body_template.format(op=op, body=body, term=term)
                    )
                    label = f"{shape}/{spelling}/{'equal' if equal else 'distinct'}/{beside}"
                    err = blocks(
                        project, tool_payload("Bash", {"command": command}),
                        "class_denied", entries=None,
                    )
                    line = ".factory/holdout/HS-001.md" if shape == "loop" else BODY_READ
                    assert f"{carrier} {op} ... {line}" in err, f"{label}: {err}"
                    assert f"printf inert {op} ... {line}" not in err, f"{label}: {err}"


def test_a_here_document_inside_quotes_pairs_nothing(tmp_path):
    """The ruling (Z2) of the pass co-final-product-334-r3: a here-document
    typed inside a double-quoted substitution pairs nothing, for the cut
    reads no body there, and the outer carrier keeps its own opener — the
    Why holds the later carrier with its opener as typed, and no ``cat
    <<``."""
    project = make(tmp_path)
    commands = (
        'echo "$(cat <<\'EOF\'\ninert\nEOF\n)" ; python3 - <<\'EOF\'\n' + BODY_READ + "\nEOF",
        'git commit -m "$(cat <<\'EOF\'\nmsg\nEOF\n)" && python3 - <<\'EOF\'\n' + BODY_READ + "\nEOF",
    )
    for command in commands:
        err = blocks(project, tool_payload("Bash", {"command": command}), "class_denied", entries=None)
        assert "python3 - <<'EOF' ... print(open(" in err, err
        assert "cat <<'EOF' ... print(open(" not in err, err


def test_the_cleaned_text_cuts_the_bodies_out_of_the_pairing(tmp_path):
    """The pairing and the shown opener read the command with every
    here-document body cut out (finding co-final-product-334-r2-C1-1): a
    quoted opener typed inside a body of another delimiter is the body's own
    data and no opener — the Why holds the carrier's opener as the caller
    typed it, ``<<EOF`` bare, not the body's quoted ``<<'EOF'``."""
    project = make(tmp_path)
    command = "cat <<'A'\nsee <<'EOF' here\nA\npython3 - <<EOF\n" + BODY_READ + "\nEOF"
    err = blocks(project, tool_payload("Bash", {"command": command}), "class_denied", entries=None)
    assert "python3 - <<EOF ... print(open(" in err, err
    assert "python3 - <<'EOF' ... print(open(" not in err, err


def test_the_same_delimiters_substitution_behind_names_no_carrier(tmp_path):
    """The ruling (N2)'s form: a substitution's here-document typed behind
    the segment's own opener, one and the same delimiter — the two readers
    order the bodies of that delimiter differently, the reader's cut against
    the shell, so the Why shows the opener alone with the line and names no
    carrier, on this cut and on the reader's own alike (the ruling (N2) of
    the pass co-final-product-334-r3)."""
    project = make(tmp_path)
    command = "python3 - <<'EOF' $(cat <<'EOF'\ninert\nEOF\n)\n" + BODY_READ + "\nEOF"
    err = blocks(project, tool_payload("Bash", {"command": command}), "class_denied", entries=None)
    assert "Why: <<'EOF' ... print(open(" in err, err
    assert "cat <<'EOF' ... print(open(" not in err, err
    assert "python3 - <<'EOF' ... print(open(" not in err, err


#: The (N2) blocks the exclusion drops pairs for: a substitution's
#: here-document before or behind the segment's own opener, one and two
#: substitutions deep, one and the same delimiter throughout.
N2_BLOCKS = (
    ("before one deep", "python3 - $(cat <<'A'\ninert\nA\n) <<'A'\nx\nA\n"),
    ("before two deep", "python3 - $(l1$(l2$(cat <<'A'\ninert\nA\n))) <<'A'\nx\nA\n"),
    ("behind one deep", "python3 - <<'A' $(cat <<'A'\ninert\nA\n)\nx\nA\n"),
    ("behind two deep", "python3 - <<'A' $(l1$(l2$(cat <<'A'\ninert\nA\n)))\nx\nA\n"),
)

#: The segments that follow the block: one to three siblings of the same
#: and of another delimiter, each a labelled harmless carrier — its sed
#: prefixes its own body's lines with its label, so the form run under
#: /bin/dash shows in its output which command the path's body was given
#: to. The path stands in the first ``B`` follower, at ``path_at``.
N2_FOLLOWERS = (
    ((("B", "L1"),), 0),
    ((("A", "L1"), ("B", "L2")), 1),
    ((("B", "L1"), ("C", "L2"), ("B", "L3")), 0),
)


@pytest.mark.parametrize("block_label,block", N2_BLOCKS, ids=[b[0] for b in N2_BLOCKS])
@pytest.mark.parametrize(
    "followers,path_at",
    N2_FOLLOWERS,
    ids=["one B", "A then B", "B C B"],
)
def test_the_exclusion_keeps_the_bodys_carrier(tmp_path, block_label, block, followers, path_at):
    """The (N2) exclusion drops the pairs of a segment and its substitution
    that share a delimiter, whose bodies the cut still counts — so the
    pairing answers by the delimiter's place among the equal pairs, under
    the count bound, and never by the cut's index over the pairs: the Why
    names the carrier the shell gives the body to, or no carrier at all
    (finding co-final-product-334-r3-C1-1). The carrier is measured, not
    argued: the form runs under /bin/dash with PATH=/usr/bin:/bin, every
    follower's sed prefixes its own body's line with its label, and the
    path's line comes out under the label of the command that holds the
    body."""
    project = make(tmp_path)
    path = ".factory/holdout/HS-001.md"
    parts = [block]
    for index, (delimiter, label) in enumerate(followers):
        body_line = path if index == path_at else f"junk-{index}"
        parts.append(f"sed 's/^/{label}-/' <<'{delimiter}'\n{body_line}\n{delimiter}")
    command = "\n".join(parts)
    played = subprocess.run(
        ["/bin/dash", "-c", command],
        capture_output=True, text=True, timeout=60,
        env={"PATH": "/usr/bin:/bin"}, cwd=str(tmp_path), check=False,
    )
    prefixed = [line for line in played.stdout.splitlines() if path in line]
    assert len(prefixed) == 1, (block_label, played.stdout, played.stderr)
    holder = prefixed[0][: prefixed[0].index(path)].rstrip("-")
    err = blocks(
        project, tool_payload("Bash", {"command": command}), "class_denied", entries=None,
    )
    #: The parse renders a word without its own quotes, so the labelled sed
    #: stands in the Why as ``sed s/^/L1-/`` while the opener keeps ``<<'B'``.
    owned = f"sed s/^/{holder}-/ <<'B' ... {path} is in the "
    alone = f"Why: <<'B' ... {path} is in the "
    assert owned in err or alone in err, (block_label, err)


#: The (Z5) cells. The first three are the refused unquoted bodies: the read
#: typed as the ruling's RED FIRST names it, and the split on the body's
#: second line, whose Why holds the path's line and not the inert one (the
#: ruling (Z5) of the pass co-final-product-334-r3; findings ORCH-1884 and
#: co-final-product-334-r3-C1-3). The last three are the same bodies behind
#: a quoted delimiter or behind the ``<<\\EOF`` and ``<<E'OF'`` spellings,
#: which the cut's flag counts unquoted while the shell treats them as
#: quoted and hands the body on unjoined (finding
#: co-final-product-334-r3-C1-2) — the program's own text, allowed as
#: today.
SPLIT_CELLS = (
    ("xargs cat", "xargs cat <<EOF", "EOF", ".factory/hold\\\nout/HS-001.md",
     ".factory/hold\\", None, ("xargs cat <<'EOF'", "EOF")),
    ("python3 -", "python3 - <<EOF", "EOF",
     'print(open(".factory/hold\\\nout/HS-001.md").read())',
     'print(open(".factory/hold\\', None, ("python3 - <<'EOF'", "EOF")),
    ("second line", "xargs cat <<EOF", "EOF",
     "x = 1\n.factory/hold\\\nout/HS-001.md",
     ".factory/hold\\", "x = 1", ("xargs cat <<'EOF'", "EOF")),
    ("backslash spelling", "xargs cat <<\\EOF", "\\EOF",
     ".factory/hold\\\nout/HS-001.md", None, None, None),
    ("partly spelling", "xargs cat <<E'OF'", "E'OF'",
     ".factory/hold\\\nout/HS-001.md", None, None, None),
    ("python3 backslash spelling", "python3 - <<\\EOF", "\\EOF",
     'print(open(".factory/hold\\\nout/HS-001.md").read())', None, None, None),
)


@pytest.mark.parametrize(
    "label,opener,closer,body,shown,absent,twin",
    SPLIT_CELLS,
    ids=[cell[0] for cell in SPLIT_CELLS],
)
def test_a_path_split_by_a_continuation_in_an_unquoted_body_is_refused(
    tmp_path, label, opener, closer, body, shown, absent, twin
):
    """The ruling (Z5) of the pass co-final-product-334-r3: in a
    here-document with an unquoted delimiter the denied path split by a
    backslash and a newline is seen as sh sees it — the shell joins the
    line, the scan reads the body with every backslash-newline pair
    removed, and the Why shows the body's own typed line where the path
    begins. The same split behind a quoted delimiter is the program's own
    text and answers as today; the ``<<\\EOF`` and ``<<E'OF'`` spellings,
    whose quoting the cut's flag misses and the join now skips (finding
    co-final-product-334-r3-C1-2), open no opener the rule of the typed
    text alone pairs and are refused by the here-document's own code
    (r3 (T6))."""
    project = make(tmp_path)
    if shown is None:
        # Levelled, tests alone, by the rule of the typed text alone
        # (r3 (T6)): the `<<\EOF` and `<<E'OF'` spellings open no opener
        # the closed grammar pairs, and the rule refuses them by the
        # here-document's own code — the read walls' own answer never
        # stands beside it here; the quoted spelling, the allowed one, is
        # each cell's twin, asserted allowed by the first three cells.
        code, _out, err = fire(
            project,
            tool_payload("Bash", {"command": _heredoc(opener, body, closer)}),
            entries=None,
        )
        assert code == 10, err
        assert "merge-guard/opaque_heredoc" in err, err
        return
    err = blocks(
        project,
        tool_payload("Bash", {"command": _heredoc(opener, body, closer)}),
        "class_denied",
        entries=None,
    )
    assert shown in err, err
    if absent is not None:
        assert absent not in err, err
    if twin is not None:
        allowed(
            project,
            tool_payload("Bash", {"command": _heredoc(twin[0], body, twin[1])}),
            entries=None,
        )


def test_a_body_cut_under_an_unquoted_delimiter_names_the_class_the_argument_names(
    tmp_path,
):
    """ORCH-2117: where the delimiter is unquoted the joined body is
    searched first, so a path the backslash-newline cut splits is refused
    for the class its argument spelling answers for, with that class's own
    remedy, where the typed body alone named the outer class."""
    project = make(tmp_path)
    body = ".factory/local/index.j\\\nson"
    command = "cat <<EOF\n%s\nEOF" % body
    code, _out, err = fire(
        project,
        tool_payload("Bash", {"command": command}, agent="vsdd-factory:code-reviewer"),
        entries=None,
    )
    assert code != 0, err
    assert "is in the cache class" in err, err[-400:]


def test_a_typed_mention_a_join_hides_is_found_behind_the_joined_search():
    """co-final-product-440-C1-3: under an unquoted delimiter the joined
    body is searched first and the body as typed behind it — a mention the
    join itself unhides (the seam's letters glued together) is found by that
    second search, with the body's own typed line. The pairings are built
    from a class table of the test's own, as _mention_pairings builds
    them."""
    from vsdd.rules import read_walls

    table = {"store": ("down/file.md",)}
    pairings = [(name, prefix.lower(), ())
                for name, prefixes in table.items() for prefix in prefixes]
    body = ".factory/up\\\ndown/file.md"
    text = "cat <<EOF\n%s\nEOF" % body
    hit = read_walls._body_hit(text, pairings)
    assert hit is not None
    index, delimiter, name, line = hit
    assert (index, delimiter, name) == (0, "EOF", "store")
    assert line == "down/file.md"
