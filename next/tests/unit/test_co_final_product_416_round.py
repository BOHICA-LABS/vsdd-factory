"""The round's own tests (findings co-final-product-334-C2-3,
co-final-product-416-C1-1, co-final-product-416-C1-2 and the pass's
co-final-product-416-C2-1 with ORCH-2118): the read walls' mention scan
compares as the base compares — the text and every prefix lowered whole by
``str.lower()`` — and reads the character before a match and the character
behind it at the typed characters the match's first and last lowered
characters came from. On the base a character whose whole-string lowering
holds two characters — U+0130, a capital I with a dot — typed before the
path shifted every index behind it, the boundary test read the wrong
characters and the mention passed unseen; and a lowering that folds that
character into one makes a dotted capital I inside a denied class's path
fabricate a match the base never made. The cells here are the findings'
own, through the real hook entry with the whole registry
(``entries=None``)."""

import pytest

from tests.hooks import test_spike_walled_worktree as wt
from tests.hooks.test_walls_read_rule import (
    CODE_REVIEWER,
    IMPLEMENTER,
    allowed,
    blocks,
    make,
    tool_payload,
)
from vsdd.rules import read_walls

PATH = ".factory/holdout/HS-001.md"
READ_LINE = "print(open('%s').read())" % PATH

DOTTED_CAPITAL_I = "İ"  # U+0130: its lower holds two characters
SHARP_S = "ß"  # U+00DF: its casefold holds two characters


def _walked_code_points():
    """Every alphabetic character whose ``lower`` or ``casefold`` holds more
    than one character, save the few whose products would unbalance the
    cell's own quoting. 104 on 2026-12-09, Python 3.14.10, commit
    30bb4747."""
    walked = []
    for code_point in range(0x110000):
        char = chr(code_point)
        if not char.isalpha():
            continue
        lowered = char.lower() + char.casefold()
        if len(char.lower()) != 1 or len(char.casefold()) != 1:
            balanced = all(
                token not in lowered
                for token in ('"', "\\", "$", "`", "\n", "\r")
            )
            if balanced:
                walked.append(code_point)
    return walked


_EXPANDER_CODE_POINTS = _walked_code_points()


def _dash_c(character: str) -> str:
    """The finding's -c cell: the character typed before the path, the read
    of the denied class behind it on the next line."""
    return 'python3 -c "# %s\n%s"' % (character, READ_LINE)


def _heredoc(character: str) -> str:
    """The finding's body cell: the same character and the same read in a
    here-document's body."""
    return "python3 - <<'EOF'\n# %s\n%s\nEOF" % (character, READ_LINE)


def _refused(project, command: str) -> None:
    blocks(
        project,
        tool_payload("Bash", {"command": command}),
        "class_denied",
        entries=None,
    )


def test_a_dotted_capital_i_before_the_path_hides_no_mention(tmp_path):
    """The finding's own two cells — the body cell and its -c twin — are
    refused read-walls/class_denied. Red on the base: the report of
    co-final-product-334 measured both exit 0 there."""
    project = make(tmp_path)
    _refused(project, _heredoc(DOTTED_CAPITAL_I))
    _refused(project, _dash_c(DOTTED_CAPITAL_I))


def test_a_dotted_capital_i_inside_a_class_path_matches_nothing(tmp_path):
    """A dotted capital I typed inside a denied class's own path is no
    spelling of that path (finding co-final-product-416-C1-1): the cell
    answers as on the base, exit 0, where the first-character lowering
    fabricated a read-walls/class_denied match for the cache and the ideas
    classes."""
    project = make(tmp_path)
    allowed(
        project,
        tool_payload(
            "Bash",
            {"command": "python3 -c \"print(open('.factory/local/İndex.json').read())\""},
            agent=IMPLEMENTER,
        ),
        entries=None,
    )
    allowed(
        project,
        tool_payload(
            "Bash",
            {"command": "python3 -c \"print(open('.factory/İdeas/x.md').read())\""},
            agent=CODE_REVIEWER,
        ),
        entries=None,
    )


def test_an_upper_case_spelling_with_a_non_ascii_tail_is_refused(tmp_path):
    """An upper-case spelling of a denied class's path in a command that
    holds a non-ASCII character besides (finding co-final-product-416-C1-2):
    refused read-walls/class_denied — the scan really lowers, it does not
    hand every character through."""
    project = make(tmp_path)
    _refused(
        project,
        "python3 -c \"print(open('.FACTORY/HOLDOUT/HS-001.md').read()) # é\"",
    )


def test_the_plain_cells_stay_refused(tmp_path):
    """The same cells without the character: refused on the base and refused
    with the cure — no cell moves from refused to passed."""
    project = make(tmp_path)
    _refused(project, _heredoc("w"))
    _refused(project, _dash_c("w"))


@pytest.mark.parametrize("shape", [_heredoc, _dash_c], ids=["heredoc", "dash-c"])
@pytest.mark.parametrize(
    "code_point", _EXPANDER_CODE_POINTS, ids=[hex(cp) for cp in _EXPANDER_CODE_POINTS]
)
def test_every_length_changing_character_is_walked(code_point, shape, tmp_path):
    """Every character whose lowering or casefold holds more than one
    character is walked through both cells and each is refused: the cells
    that move are those the character carries, from passed to
    read-walls/class_denied. Of the walked characters one alone — U+0130,
    the dotted capital I — is red on the base (there the wall misses its
    mention); the others are controls that answer as the base does."""
    _refused(make(tmp_path), shape(chr(code_point)))


def test_the_walk_carries_the_named_characters_and_is_not_empty():
    """ORCH-69: the walk holds by name and not by a count — the dotted
    capital I (its lower holds two characters) and the sharp s (its casefold
    does) are walked."""
    codes = set(_EXPANDER_CODE_POINTS)
    assert ord(DOTTED_CAPITAL_I) in codes
    assert ord(SHARP_S) in codes


def test_the_comparison_lowers_both_sides_as_str_lower_does():
    """Old test_the_lowering_of_the_plain_text_is_str_lower_itself, turned
    onto what stands: the helper it read is taken out again and the scan
    lowers the text whole by ``str.lower()``, the same lowering every
    prefix meets. Each cell here holds the scan's answer against the
    whole-string lowering's own: an upper-case spelling of a denied class's
    path is refused, a word character at either boundary is no mention, and
    a dotted capital I inside a class's path matches nothing
    (finding co-final-product-416-C1-1), as on the base."""
    pairings = [
        ("holdout", ".factory/holdout/hs-001.md", ()),
        ("holdout", ".factory/holdout", ()),
        ("cache", ".factory/local/index.json", ()),
        ("ideas", ".factory/ideas", ()),
    ]
    answers = [
        ("cat .FACTORY/HOLDOUT/HS-001.MD", "holdout"),
        ("ÉCHO .Factory/Holdout/HS-001.md", "holdout"),
        # the long prefix's boundary skips past the trailing word character,
        # and the shorter shipped prefix then names the class, as on the base
        ("cat .factory/holdout/HS-001.mdX", "holdout"),
        ("cat X.factory/holdout/HS-001.md", None),
        ("cat .factory/holdout/HS-001.md # é", "holdout"),
        ("print(open('.factory/local/İndex.json').read())", None),
        ("print(open('.factory/İdeas/x.md').read())", None),
        ("kept İnceleme over .factory/holdout/HS-001.md", "holdout"),
        ("", None),
    ]
    for text, expected in answers:
        assert read_walls._mention_hit(text, pairings) == expected, text


def _walled_cells(rel: str, worktree):
    """The pass's carriers for one walled worktree, keyed by spelling: the
    read of the worktree's own file spelled relative to the project, in
    absolute form and in upper case, each through ``open``, through
    ``os.listdir`` and in a here-document's body; the same with a dotted
    capital I on a comment line before the path; the word character directly
    behind the name."""
    cells = {}
    for sname, base in (("rel", rel), ("abs", str(worktree)), ("upper", rel.upper())):
        cells["open|" + sname] = "python3 -c \"print(open('%s/secret.md').read())\"" % base
        cells["listdir|" + sname] = "python3 -c \"import os; print(os.listdir('%s'))\"" % base
        cells["heredoc|" + sname] = (
            "python3 - <<'EOF'\nprint(open('%s/secret.md').read())\nEOF" % base
        )
    for sname, base in (("rel", rel), ("abs", str(worktree))):
        cells["dotted-open|" + sname] = (
            "python3 -c \"# İ\nprint(open('%s/secret.md').read())\"" % base
        )
        cells["dotted-heredoc|" + sname] = (
            "python3 - <<'EOF'\n# İ\nprint(open('%s/secret.md').read())\nEOF" % base
        )
    cells["adjacent-open|rel"] = "python3 -c \"print(open('%sa/secret.md').read())\"" % rel
    return cells


SIGMA_NAME = "kept ΑΡΧΕΙΟΣ"  # a capital sigma at the word's end
DOTTED_NAME = "kept İnceleme"  # the dotted capital I inside the name


def test_a_walled_worktree_whose_name_ends_in_sigma_is_refused(tmp_path):
    """A walled worktree whose own name holds a capital sigma at a word's
    end, spelled as on disk, absolute and in upper case (the pass's ruling
    (T1) (i); finding co-final-product-416-C2-1): refused
    read-walls/class_denied. Red on the pass's own start: there the scan
    lowered the text character by character while every prefix was lowered
    whole, the word-final sigma answered another letter and the reads
    passed."""
    root, worktree, _ident = wt.walled_project(tmp_path, SIGMA_NAME)
    rel = ".claude/worktrees/" + SIGMA_NAME
    for key, command in _walled_cells(rel, worktree).items():
        if key.startswith("adjacent"):
            continue
        blocks(
            root,
            wt.payload_for(root, "Bash", {"command": command}, agent_type=wt.IMPL),
            "class_denied",
            entries=None,
        )


def test_a_walled_worktree_whose_name_holds_the_dotted_i_is_refused(tmp_path):
    """A walled worktree whose own name holds the dotted capital I, spelled
    as on disk, absolute and in upper case (the pass's ruling (T1) (ii);
    finding ORCH-2118), and the same names with a dotted capital I on a
    comment line before the path ((T1) (iii)): refused
    read-walls/class_denied. Red on the base and on the pass's own start:
    there the scan read the character behind a match one place past the
    character, and the reads passed."""
    root, worktree, _ident = wt.walled_project(tmp_path, DOTTED_NAME)
    rel = ".claude/worktrees/" + DOTTED_NAME
    for key, command in _walled_cells(rel, worktree).items():
        if key.startswith("adjacent"):
            continue
        blocks(
            root,
            wt.payload_for(root, "Bash", {"command": command}, agent_type=wt.IMPL),
            "class_denied",
            entries=None,
        )


def test_a_word_character_directly_behind_the_dotted_name_passes(tmp_path):
    """The kind the pass's ruling (N3) rules as passing, held in both
    directions in the same world (ruling (T2)): a word character standing
    directly behind a walled worktree's name that holds the dotted capital I
    names another, longer folder — the cell answers as the same text does
    for a name without that character (no read-walls block), and the same
    text without the word character is refused."""
    root, _worktree, _ident = wt.walled_project(tmp_path, DOTTED_NAME)
    rel = ".claude/worktrees/" + DOTTED_NAME
    other_root, _other_wt, _other_id = wt.walled_project(tmp_path / "other", "kept x é")
    other_rel = ".claude/worktrees/kept x é"
    command = "python3 -c \"print(open('%sa/secret.md').read())\""
    allowed(
        root,
        wt.payload_for(root, "Bash", {"command": command % rel}, agent_type=wt.IMPL),
        entries=None,
    )
    allowed(
        other_root,
        wt.payload_for(
            other_root, "Bash", {"command": command % other_rel}, agent_type=wt.IMPL
        ),
        entries=None,
    )
    blocks(
        root,
        wt.payload_for(
            root,
            "Bash",
            {"command": "python3 -c \"print(open('%s/secret.md').read())\"" % rel},
            agent_type=wt.IMPL,
        ),
        "class_denied",
        entries=None,
    )
    blocks(
        other_root,
        wt.payload_for(
            other_root,
            "Bash",
            {"command": "python3 -c \"print(open('%s/secret.md').read())\"" % other_rel},
            agent_type=wt.IMPL,
        ),
        "class_denied",
        entries=None,
    )


LONGER_DOTTED_NAME = "kept x" + DOTTED_CAPITAL_I  # a longer name over the plain one
PLAIN_NAME = "kept xi"


def test_a_match_whose_end_lies_inside_one_typed_character_is_no_mention():
    """The direct cell of the boundary condition's begin half (finding
    co-final-product-416-r2-C1-1): the only occurrence of the pairing's
    prefix in the lowered text begins inside the two-character lowering of
    the dotted capital I, so the match begins inside one typed character and
    is no mention — the scan answers None. Measured: 'holdout' once the
    begin half is taken out."""
    pairings = [("holdout", "̇x", ())]
    assert read_walls._mention_hit(DOTTED_CAPITAL_I + "x", pairings) is None


def test_a_longer_dotted_name_over_a_plain_walled_worktree_passes(tmp_path):
    """A command that names the longer folder `kept xİ` over a walled
    worktree named `kept xi` (the plain i) is no mention of the walled one:
    the match of the walled prefix ends inside the two-character lowering of
    the dotted capital I, so the cat, the python3 -c open, the os.listdir
    and the here-document carriers take no read-walls block, while the same
    texts with the plain i are refused read-walls/class_denied (finding
    co-final-product-416-r2-C1-1; a kind beside the one the pass's ruling
    (N3) names, ruled as passing by the orchestrating session's word of
    17:03 on 2026-12-09 on the stop ORCH-2180: the base refused it by its
    boundary read alone). Red while the boundary condition is taken out."""
    root, _worktree, _ident = wt.walled_project(tmp_path, PLAIN_NAME)
    longer = ".claude/worktrees/" + LONGER_DOTTED_NAME
    plain = ".claude/worktrees/" + PLAIN_NAME
    longer_cells = [
        "cat '%s/secret.md'" % longer,
        "python3 -c \"print(open('%s/secret.md').read())\"" % longer,
        "python3 -c \"import os; print(os.listdir('%s'))\"" % longer,
        "python3 - <<'EOF'\nprint(open('%s/secret.md').read())\nEOF" % longer,
    ]
    plain_cells = [
        "cat '%s/secret.md'" % plain,
        "python3 -c \"print(open('%s/secret.md').read())\"" % plain,
        "python3 -c \"import os; print(os.listdir('%s'))\"" % plain,
        "python3 - <<'EOF'\nprint(open('%s/secret.md').read())\nEOF" % plain,
    ]
    for command in longer_cells:
        allowed(
            root,
            wt.payload_for(root, "Bash", {"command": command}, agent_type=wt.IMPL),
            entries=None,
        )
    for command in plain_cells:
        blocks(
            root,
            wt.payload_for(root, "Bash", {"command": command}, agent_type=wt.IMPL),
            "class_denied",
            entries=None,
        )
