"""The one reader of what a command reads (plan wave-1 walls-read.md 7, T4 to T9)."""

from __future__ import annotations

from vsdd.hooks import reads
from vsdd.hooks.policy import tables
from vsdd.hooks.shell import parse

_CLASSES = tables().classes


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
    # R4 a file: address in a word, the address read instead of the word
    assert targets("browse file:///proj/docs/z.md") == ["/proj/docs/z.md"]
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
    """T9: E for twenty pattern shapes, the unjoined rest beside it. Only the
    pattern's own last component is left off: a trailing literal is the file
    beside the searched directory, a trailing wildcard is not (break: the
    old stem rule, the last literal component dropped — finding
    WR-walls-read-1)."""
    assert reads.search_root("Glob", {"pattern": ".factory/holdout/*.md"}, "/proj") == (
        "/proj/.factory/holdout",
        "*.md",
    )
    assert reads.search_root("Glob", {"pattern": "**/*.rs"}, "/proj") == ("/proj", "**/*.rs")
    assert reads.search_root("Glob", {"pattern": "src/**/*.rs"}, "/proj") == (
        "/proj/src",
        "**/*.rs",
    )
    assert reads.search_root("Glob", {"pattern": "docs/*.md"}, "/proj") == (
        "/proj/docs",
        "*.md",
    )
    assert reads.search_root("Glob", {"pattern": "{.FACTORY,x}/**"}, "/proj") == (
        "/proj",
        "{.FACTORY,x}/**",
    )
    assert reads.search_root("Glob", {"pattern": "docs/a.md"}, "/proj") == (
        "/proj/docs",
        "a.md",
    )
    assert reads.search_root("Glob", {"pattern": "docs/**/*.md"}, "/proj") == (
        "/proj/docs",
        "**/*.md",
    )
    assert reads.search_root("Glob", {"pattern": "a.md"}, "/proj") == ("/proj", "a.md")
    assert reads.search_root("Grep", {}, "/proj/src") == ("/proj/src", "")
    assert reads.search_root("Grep", {"path": "/w", "glob": "x?.md"}, "/proj") == (
        "/w",
        "x?.md",
    )
    # a climb resolves only where every component before it is literal, and
    # then E is where the pattern leads (finding WR-walls-read-C1-3; break:
    # the '..' kept in the rest)
    assert reads.search_root(
        "Glob", {"pattern": ".factory/stories/../holdout/*.md"}, "/proj"
    ) == ("/proj/.factory/holdout", "*.md")
    # a climb out of a wildcard component — `*` or `**`, which matches zero
    # components too — is not resolved: E keeps the literal stem and the rest
    # holds the climb, which the rule refuses (findings WR-walls-read-C1-3
    # and WR-walls-read-C2-1; break: `**` popped by a `..`, a climb out of a
    # wildcard resolved lexically, the raw pattern returned as the rest)
    assert reads.search_root(
        "Glob", {"pattern": ".factory/stories/*/../../holdout/*.md"}, "/proj"
    ) == ("/proj/.factory/stories", "../../holdout/*.md")
    assert reads.search_root(
        "Glob", {"pattern": "src/*/../../.factory/holdout/*.md"}, "/proj"
    ) == ("/proj/src", "../../.factory/holdout/*.md")
    assert reads.search_root(
        "Glob",
        {"path": "/proj/.factory/stories", "pattern": "*/../../holdout/*.md"},
        "/proj",
    ) == ("/proj/.factory/stories", "../../holdout/*.md")
    assert reads.search_root(
        "Glob",
        {"path": "/proj/.factory/stories", "pattern": "**/../holdout/*.md"},
        "/proj",
    ) == ("/proj/.factory/stories", "../holdout/*.md")
    assert reads.search_root(
        "Glob", {"pattern": ".factory/stories/**/../holdout/*.md"}, "/proj"
    ) == ("/proj/.factory/stories", "../holdout/*.md")
    assert reads.search_root("Glob", {"pattern": "**/../holdout/*.md"}, "/proj") == (
        "/proj",
        "../holdout/*.md",
    )
    # a climb out of the pattern's first wildcard component: no literal stem,
    # E is the base, and the rest is the tail from the climb, not the raw
    # pattern (finding WR-walls-read-C2-1; break: '..' counted as depth)
    assert reads.search_root("Glob", {"pattern": "*/../*.md"}, "/proj") == (
        "/proj",
        "../*.md",
    )
    assert reads.search_root(
        "Glob",
        {"path": "/proj/src", "pattern": "../*/x/../*.md"},
        "/proj",
    ) == ("/proj", "../*.md")
    assert reads.search_root("Glob", {"pattern": "docs/*/../*.md"}, "/proj") == (
        "/proj/docs",
        "../*.md",
    )
