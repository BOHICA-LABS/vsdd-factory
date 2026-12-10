"""The one reader of what a command reads (plan wave-1 walls-read.md 7, T4 to T9)."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from vsdd.hooks import reads
from vsdd.hooks.policy import tables
from vsdd.hooks.shell import parse

_CLASSES = tables().classes


def _ecmascript_whitespace(cp: int) -> bool:
    r"""The ECMAScript WhiteSpace and LineTerminator set (ECMA-262), the
    ``\s`` of the Grep tool's split expression."""
    return cp in (
        0x0009, 0x000A, 0x000B, 0x000C, 0x000D, 0x0020, 0x00A0, 0x1680,
        0x2028, 0x2029, 0x202F, 0x205F, 0x3000, 0xFEFF,
    ) or 0x2000 <= cp <= 0x200A


#: The node program of the tool's split (a code reading of the installed
#: Grep tool, [[topic:hook-platform-facts]]): runs of ``/\s+/``, a piece
#: holding both ``{`` and ``}`` kept whole, every other piece at ``,`,
#: empty pieces dropped. It reads a JSON array of fields and answers a JSON
#: array of splits.
_NODE_TOOL_SPLIT = """
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const split = (field) => {
  const pieces = [];
  for (const chunk of field.split(/\\s+/)) {
    if (!chunk) continue;
    const alts = (chunk.includes('{') && chunk.includes('}'))
      ? [chunk]
      : chunk.split(',');
    for (const piece of alts) if (piece) pieces.push(piece);
  }
  return pieces;
};
process.stdout.write(JSON.stringify(input.map(split)));
"""


def node_glob_field_splits(fields):
    """The splits of ``fields`` by the tool's own expression, run by node
    in one call (finding fix-walls-glob-r2-C1-2): the independent reading
    the differential of the split is measured against, so a defect of the
    production :func:`reads.split_glob_field` cannot hide from it. Callers
    skip loudly where node is not on PATH."""
    out = subprocess.run(
        ["node", "-e", _NODE_TOOL_SPLIT],
        input=json.dumps(fields),
        capture_output=True,
        text=True,
        timeout=120,
        check=True,
    )
    return json.loads(out.stdout)


def node_glob_field_split(field: str) -> list[str]:
    """The split of one field by the tool's own expression."""
    return node_glob_field_splits([field])[0]


def test_split_glob_field_matches_the_tools_expression():
    """The split is the tool's own, a differential against the tool's
    expression run by node (finding fix-walls-glob-r2-C1-2): every code
    point of Python's and of ECMAScript's whitespace sets, placed between
    '*.rs' and '*', and comma and brace combinations, split the same way on
    both sides. Skips loudly where node is not on PATH."""
    if shutil.which("node") is None:
        pytest.skip(
            "node is not on PATH: the differential against the tool's "
            "/\\s+/ expression cannot run, and the rule's hand-held rows "
            "in test_walls_read_rule.py hold the split without it"
        )
    code_points = sorted(
        {
            chr(cp)
            for cp in range(0x11000)
            if chr(cp).isspace() or _ecmascript_whitespace(cp)
        }
    )
    assert "﻿" == chr(0xFEFF) and chr(0xFEFF) in "".join(code_points)
    fields = ["*.rs" + space + "*" for space in code_points]
    fields += [
        "",
        " ",
        "*.rs",
        "*.rs,*.md *",
        "*,*",
        "{*.rs,*}",
        "{*.rs,*},*",
        "*.rs{,}*",
        "{,},x",
        "{a,b",
        "{a,b {c,d}",
        " a ,  b ",
        "*,",
        "*.rs\t,* *.md",
        "﻿*.rs",
        "*.rs﻿",
        "*﻿,﻿*",
        "x﻿*",
        "{*.rs﻿,*.md}",
    ]
    theirs = node_glob_field_splits(fields)
    assert len(theirs) == len(fields)
    for field, pieces in zip(fields, theirs):
        assert reads.split_glob_field(field) == pieces, (field, pieces)


# --- T4: the nesting ---------------------------------------------------------------


def test_contains_is_the_nesting():
    """T4: ``contains`` equals the classes.toml nesting, all pairs; equal
    names are not contained unless the globs say so (break: ``True`` for
    equal names)."""
    names = [name for name, spec in _CLASSES.items() if isinstance(spec, dict)]
    names = [name for name in names if name != "_product"] + ["tmp", "outside"]

    def nested(outer, inner):
        if not _globs(inner) or not _stems(outer):
            return False
        return any(
            all(glob.startswith(stem + "/") for glob in _globs(inner))
            for stem in _stems(outer)
        )

    for outer in names:
        for inner in names:
            assert reads.contains(outer, inner, _CLASSES) == nested(outer, inner), (
                outer,
                inner,
            )
    # the shipped nesting, positively:
    for outer, inner in (
        ("spec-product", "brief"),
        ("spec-arch", "guidance"),
        ("holdout", "holdout-evaluations"),
        ("research", "research-inputs"),
        ("control", "decisions"),
        ("local", "runs"),
        ("local", "evidence"),
    ):
        assert reads.contains(outer, inner, _CLASSES), (outer, inner)
    # and an unrelated pair negatively:
    assert not reads.contains("spec-product", "stories", _CLASSES)


def _globs(name):
    spec = _CLASSES.get(name)
    globs = spec.get("globs") if isinstance(spec, dict) else None
    return [str(glob) for glob in globs] if isinstance(globs, list) else []


def _stems(name):
    return [glob[: -len("/**")] for glob in _globs(name) if glob.endswith("/**")]


# --- T5: recursive readers (D13) ------------------------------------------------------


def test_recursive_roots(tmp_path):
    """T5: D13 form by form; ``grep x f`` and ``ls -l`` are none; a named
    directory is the root when nothing else is (break: miss a cluster)."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "src").mkdir()

    def roots(command, home=None):
        where = str(tmp_path)
        found = []
        for segment in parse(command, where).segments:
            found.extend(reads.recursive_roots(segment, home or ""))
        return tuple(found)

    assert roots("find . -name '*.rs'") == (str(tmp_path),)
    assert roots("du .") == (str(tmp_path),)
    assert roots("tree /opt/x") == (str(tmp_path),)  # /opt/x exists nowhere: where
    assert roots("rg x") == (str(tmp_path),)
    assert roots("grep -r x .") == (str(tmp_path),)
    assert roots("grep -Rn x .") == (str(tmp_path),)
    assert roots("grep --recursive x .") == (str(tmp_path),)
    assert roots("grep --dereference-recursive x .") == (str(tmp_path),)
    assert roots("egrep -r x docs") == (str(tmp_path / "docs"),)
    assert roots("ls -R docs") == (str(tmp_path / "docs"),)
    assert roots("ls --recursive /opt") == ("/opt",)
    # not recursive forms
    assert roots("grep x f") == ()
    assert roots("ls -l") == ()
    # no target is an existing directory: the segment's where is the root
    assert roots("grep -rn x docs/a.md") == (str(tmp_path),)
    # named directories win
    assert roots("find docs src -name x") == (
        str(tmp_path / "docs"),
        str(tmp_path / "src"),
    )
    # unknown where and no directory target: nothing
    assert reads.recursive_roots(parse("rg x", "").segments[0]) == ()
    # '~' takes home
    assert roots("du ~", home=str(tmp_path / "docs")) == (str(tmp_path / "docs"),)


# --- T6: the read grammar (5.4 S1) ------------------------------------------------


def test_read_targets_grammar():
    """T6: a case per form of R1 to R5 and per dropped form (break: drop
    R3)."""
    def targets(command, home=""):
        found = []
        for segment in parse(command, "/proj").segments:
            found.extend(reads.read_targets(segment, home))
        return found

    # R1 plain words, relative resolved against where
    assert targets("cat src/lib.rs notes.md") == [
        "/proj/src/lib.rs",
        "/proj/notes.md",
    ]
    # R2 the value of a long option, and of a leading assignment
    assert targets("mytool --out=docs/x.md") == ["/proj/docs/x.md"]
    assert targets("FOO=docs/y.md mytool") == ["/proj/docs/y.md"]
    # R3 the input redirect, not the output redirect
    assert targets("sort < docs/in.md > docs/out.md") == ["/proj/docs/in.md"]
    # R4 a file: address in a word, read beside the word itself — the
    # address replaces no word's own reading (finding STACK-agents-reviewers-1)
    assert targets("browse file:///proj/docs/z.md") == [
        "/proj/docs/z.md",
        "/proj/file:/proj/docs/z.md",
    ]
    # R5 the one-level command string of a shell, its own targets
    assert targets("sh -c 'cat a.md; cat < b.md'") == [
        "/proj/a.md",
        "/proj/b.md",
    ]
    # dropped forms: expansions, ~user, unknown where; ~ and ~/x take home
    assert targets("cat $VAR/x.md") == []
    assert targets("cat `cmd`.md") == []
    assert targets("cat ~user/x.md", home="/home/u") == []
    assert targets("cat ~/x.md", home="/home/u") == ["/home/u/x.md"]
    assert reads.read_targets(parse("cat a.md", "").segments[0]) == ()
    # a path with a space or a non-ASCII letter is judged like any other
    assert targets("cat 'spécs dir/HS 1 é.md'") == ["/proj/spécs dir/HS 1 é.md"]


# --- T7: the expansion cap -----------------------------------------------------------


def test_expansion_cap(tmp_path):
    """T7: 0 hits; 1; of 201 sorted hits, the 200th is returned and the
    201st is not (break: the cap at 199)."""
    for index in range(201):
        (tmp_path / f"f{index:03d}.md").write_text("x\n", encoding="utf-8")

    def targets(pattern):
        return list(reads.read_targets(parse(f"cat {pattern}", str(tmp_path)).segments[0]))

    assert targets("nomatch-*.md") == []
    assert targets("f000.md") == [str(tmp_path / "f000.md")]
    found = targets("*.md")
    assert len(found) == 200
    assert found[0] == str(tmp_path / "f000.md")
    assert found[199] == str(tmp_path / "f199.md")
    assert str(tmp_path / "f200.md") not in found


# --- T8: file: addresses (D9) -------------------------------------------------------


def test_file_address_forms():
    """T8: the four scheme forms in any case; the escape decoded; the query
    and fragment cut; another host, a relative form and a bad escape raise."""
    assert reads.file_address("file:/etc/hosts") == "/etc/hosts"
    assert reads.file_address("file:///etc/hosts") == "/etc/hosts"
    assert reads.file_address("FILE://localhost/etc/hosts") == "/etc/hosts"
    assert reads.file_address("file:/docs/hs 1 é.md") == "/docs/hs 1 é.md"
    assert reads.file_address("file:///proj/%68oldout/x.md?q=1#top") == "/proj/holdout/x.md"
    assert reads.file_address("no address here") is None
    # a file: fragment inside an http address is no address (finding
    # WR-walls-read-9): the anchoring is what decides the third form, which
    # unanchored would answer /x
    assert reads.file_address("http://localhost:3000/user/profile:edit") is None
    assert reads.file_address("http://localhost:3000/?q=file:x") is None
    assert reads.file_address("http://localhost:3000/profile:///x") is None
    for bad in (
        "file://example.com/x",
        "file:relative/x",
        "file:///a%zz",
    ):
        try:
            reads.file_address(bad)
        except reads.AddressUnreadable:
            pass
        else:  # pragma: no cover - the assertion's else
            raise AssertionError(f"{bad} did not raise")


# --- T9: the search root (D5) -------------------------------------------------------


def test_search_root():
    """T9: E for twenty pattern shapes, in both forms and with the unjoined
    rest beside it. The pattern is split at its first wildcard component and
    the literal prefix is joined to the base as typed; only the pattern's
    own last component is left off when the whole pattern is literal (break:
    the old stem rule, the last literal component dropped — finding
    WR-walls-read-1)."""
    assert reads.search_root("Glob", {"pattern": ".factory/holdout/*.md"}, "/proj") == (
        "/proj/.factory/holdout",
        "/proj/.factory/holdout",
        "*.md",
    )
    assert reads.search_root("Glob", {"pattern": "**/*.rs"}, "/proj") == (
        "/proj",
        "/proj",
        "**/*.rs",
    )
    assert reads.search_root("Glob", {"pattern": "src/**/*.rs"}, "/proj") == (
        "/proj/src",
        "/proj/src",
        "**/*.rs",
    )
    assert reads.search_root("Glob", {"pattern": "docs/*.md"}, "/proj") == (
        "/proj/docs",
        "/proj/docs",
        "*.md",
    )
    assert reads.search_root("Glob", {"pattern": "{.FACTORY,x}/**"}, "/proj") == (
        "/proj",
        "/proj",
        "{.FACTORY,x}/**",
    )
    assert reads.search_root("Glob", {"pattern": "docs/a.md"}, "/proj") == (
        "/proj/docs",
        "/proj/docs",
        "a.md",
    )
    assert reads.search_root("Glob", {"pattern": "docs/**/*.md"}, "/proj") == (
        "/proj/docs",
        "/proj/docs",
        "**/*.md",
    )
    assert reads.search_root("Glob", {"pattern": "a.md"}, "/proj") == (
        "/proj",
        "/proj",
        "a.md",
    )
    assert reads.search_root("Grep", {}, "/proj/src") == ("/proj/src", "/proj/src", "")
    assert reads.search_root("Grep", {"path": "/w", "glob": "x?.md"}, "/proj") == (
        "/w",
        "/w",
        "x?.md",
    )
    # the literal prefix is joined to the base as typed and resolved whole,
    # so a '..' pops the component before it and a '.' component is no
    # obstacle (finding WR-walls-read-C1-3, part a; break: '.' popped as a
    # component)
    assert reads.search_root(
        "Glob", {"pattern": ".factory/stories/../holdout/*.md"}, "/proj"
    ) == (
        "/proj/.factory/holdout",
        "/proj/.factory/holdout",
        "*.md",
    )
    assert reads.search_root(
        "Glob", {"pattern": ".factory/stories/./../holdout/*.md"}, "/proj"
    ) == (
        "/proj/.factory/holdout",
        "/proj/.factory/holdout",
        "*.md",
    )
    # a '..' inside a brace alternative is no component of its own: the
    # split happens at the brace, and the climb stays in the rest (finding
    # WR-walls-read-C1-3, part c; break: the brace component unseen)
    assert reads.search_root("Glob", {"pattern": "{..,x}/holdout/*.md"}, "/proj") == (
        "/proj",
        "/proj",
        "{..,x}/holdout/*.md",
    )
    # a climb after a wildcard component is not resolved: E keeps the literal
    # stem, and the rest — from the first wildcard component on — holds the
    # climb, which the rule refuses (findings WR-walls-read-C1-3 and
    # WR-walls-read-C2-1; break: `**` popped by a `..`, a climb out of a
    # wildcard resolved lexically, the raw pattern returned as the rest)
    assert reads.search_root(
        "Glob", {"pattern": ".factory/stories/*/../../holdout/*.md"}, "/proj"
    ) == (
        "/proj/.factory/stories",
        "/proj/.factory/stories",
        "*/../../holdout/*.md",
    )
    assert reads.search_root(
        "Glob", {"pattern": "src/*/../../.factory/holdout/*.md"}, "/proj"
    ) == (
        "/proj/src",
        "/proj/src",
        "*/../../.factory/holdout/*.md",
    )
    assert reads.search_root(
        "Glob",
        {"path": "/proj/.factory/stories", "pattern": "*/../../holdout/*.md"},
        "/proj",
    ) == (
        "/proj/.factory/stories",
        "/proj/.factory/stories",
        "*/../../holdout/*.md",
    )
    assert reads.search_root(
        "Glob",
        {"path": "/proj/.factory/stories", "pattern": "**/../holdout/*.md"},
        "/proj",
    ) == (
        "/proj/.factory/stories",
        "/proj/.factory/stories",
        "**/../holdout/*.md",
    )
    assert reads.search_root(
        "Glob", {"pattern": ".factory/stories/**/../holdout/*.md"}, "/proj"
    ) == (
        "/proj/.factory/stories",
        "/proj/.factory/stories",
        "**/../holdout/*.md",
    )
    assert reads.search_root("Glob", {"pattern": "**/../holdout/*.md"}, "/proj") == (
        "/proj",
        "/proj",
        "**/../holdout/*.md",
    )
    # a climb out of the pattern's first wildcard component: no literal
    # prefix, E is the base (finding WR-walls-read-C2-1; break: '..' counted
    # as depth)
    assert reads.search_root("Glob", {"pattern": "*/../*.md"}, "/proj") == (
        "/proj",
        "/proj",
        "*/../*.md",
    )
    assert reads.search_root(
        "Glob",
        {"path": "/proj/src", "pattern": "../*/x/../*.md"},
        "/proj",
    ) == ("/proj", "/proj", "*/x/../*.md")
    assert reads.search_root("Glob", {"pattern": "docs/*/../*.md"}, "/proj") == (
        "/proj/docs",
        "/proj/docs",
        "*/../*.md",
    )
    # a backslash escape is a split mark: the component holding it joins the
    # rest, so the escape is never read as path text — and the climb it
    # writes is seen once the escapes are dropped (finding
    # WR-walls-read-C1-3; break: the backslash joined as a literal name)
    assert reads.search_root(
        "Glob", {"pattern": ".factory/stories/\\.\\./holdout/*.md"}, "/proj"
    ) == (
        "/proj/.factory/stories",
        "/proj/.factory/stories",
        "\\.\\./holdout/*.md",
    )
    # a wholly literal pattern whose last component is '.' or '..' joins that
    # component into the prefix and the rest is empty: no wildcard, no climb
    # (finding fix-walls-read-C1-2; break: the trailing '..' left in the rest)
    assert reads.search_root("Glob", {"pattern": "docs/sub/.."}, "/proj") == (
        "/proj/docs",
        "/proj/docs",
        "",
    )
    # the absolute forms (finding fix-walls-read-C2-2; break: the leading '/'
    # dropped, the prefix joined under cwd): an absolute pattern's literal
    # prefix replaces path or cwd, and a path field beside it is judged at
    # that one reading — a join that keeps the text as typed names the same
    # absolute path whichever base it starts from, any block winning
    assert reads.search_root(
        "Glob", {"pattern": "/proj/.factory/holdout/*.md"}, "/elsewhere"
    ) == (
        "/proj/.factory/holdout",
        "/proj/.factory/holdout",
        "*.md",
    )
    assert reads.search_root("Glob", {"pattern": "/proj/docs/a.md"}, "/elsewhere") == (
        "/proj/docs",
        "/proj/docs",
        "a.md",
    )
    assert reads.search_root(
        "Glob", {"pattern": "/proj/**/*.md", "path": "/w"}, "/elsewhere"
    ) == (
        "/proj",
        "/proj",
        "**/*.md",
    )
    # a Grep glob is a gitignore-style filter over the files below path or
    # cwd, not a search root: an absolute glob keeps path or cwd for its
    # base, its leading '/' is dropped (finding fix-walls-read-r2-C1-1), and
    # its literal prefix joins nothing — where ripgrep anchors a glob that
    # holds '/' is its working directory, so the judged root stays path or
    # cwd and the prefix stays out of E (finding fix-walls-read-r2-C1-2;
    # break: the absolute branch taken for Grep, the prefix joined)
    assert reads.search_root("Grep", {"glob": "/proj/src/**/*.rs"}, "/elsewhere") == (
        "/elsewhere",
        "/elsewhere",
        "**/*.rs",
    )
    assert reads.search_root(
        "Grep", {"path": "/proj/.factory/holdout", "glob": "/**/*.md"}, "/elsewhere"
    ) == (
        "/proj/.factory/holdout",
        "/proj/.factory/holdout",
        "**/*.md",
    )
    # a leading './' is no mark: it is kept as typed and resolved whole like
    # any '.' component
    assert reads.search_root("Glob", {"pattern": "./src/*.md"}, "/proj") == (
        "/proj/src",
        "/proj/src",
        "*.md",
    )
    # '~' is no mark either: the tilde joins as the literal name it spells,
    # for only the shell reader expands a home
    assert reads.search_root("Glob", {"pattern": "~/x/*.md"}, "/proj") == (
        "/proj/~/x",
        "/proj/~/x",
        "*.md",
    )


def test_split_glob_field():
    """The stem of a ``Grep`` ``glob`` field comes from a one-piece field
    alone; a multi-piece field has no one stem and is never confined. The
    split itself is held by the differential against the tool's expression,
    ``test_split_glob_field_matches_the_tools_expression`` (finding
    fix-walls-glob-r2-C1-2)."""
    # the stem comes from a one-piece field alone; a multi-piece field has
    # no one stem and is never confined
    assert reads.glob_stem_path("Grep", {"glob": "docs/**/*.md"}, "/proj") == (
        "/proj/docs",
        "/proj/docs",
    )
    assert reads.glob_stem_path("Grep", {"glob": "*.rs,docs/**/*.md"}, "/proj") == (
        "",
        "",
    )
    assert reads.glob_stem_path("Grep", {"glob": "src , docs"}, "/proj") == ("", "")


def test_a_double_quoted_cut_is_read_joined():
    """ORCH-2116: a path cut by a backslash and a newline inside double
    quotes is read joined, as a shell reads it, where the cut without the
    quotes is read joined too and the typed word was always read."""
    segment = parse('cat ".factory/ho\\\nldout/HS-001.md"', "/proj").segments[0]
    found = reads.read_targets(segment, "/proj")
    assert "/proj/.factory/holdout/HS-001.md" in found, found
