"""The dependency readers, the approved list and the limits (plan
widen/wave-3/delivery-governed.md 3.4, 5.4, D4 to D6; tests ``gd``).
"""

from __future__ import annotations


from tests.unit import delivery_governed_fixtures as gf
from tests.unit import delivery_governed_oracle as oracle_module
from tests.unit import delivery_fixtures as fx
from tests.unit import story_progress

STORY = fx.STORY


def _tree(tmp_path, **kw):
    ns = fx.deliverable(tmp_path, **kw)
    return ns


# -------------------------------------------------------------------- readers ---


def test_readers_the_five_forms(tmp_path):
    """5.4 (1): each reader's entries, by basename."""
    from vsdd.delivery import dependencies

    made = dependencies.read(
        "package.json",
        '{"dependencies": {"react": "18.2.0"}, "devDependencies": {"x": {"version": "1"}}}',
    )
    assert ("npm", "react", "18.2.0") in made.entries
    assert ("npm", "x", '{"version":"1"}') in made.entries

    made = dependencies.read(
        "pyproject.toml",
        '[project]\nname="p"\ndependencies=["requests>=2.31", "Flask_Uptime~=1.0"]\n',
    )
    assert ("pypi", "requests", ">=2.31") in made.entries
    assert ("pypi", "flask-uptime", "~=1.0") in made.entries

    made = dependencies.read(
        "requirements.txt", "requests>=2.31 # pinned\n\nflask==3.0\n-u x\n")
    assert made is None  # a line that begins "-": the file is not read

    # the spec is the rest of the line, every run of white space removed
    # (5.4 (1), WR-delivery-governed-10): "requests >= 2.31" and
    # "requests>=2.31" carry one spec
    made = dependencies.read("requirements.txt", "requests >= 2.31\n")
    assert ("pypi", "requests", ">=2.31") in made.entries
    made = dependencies.read(
        "pyproject.toml", '[project]\nname="p"\ndependencies=["requests >= 2.31"]\n')
    assert ("pypi", "requests", ">=2.31") in made.entries

    made = dependencies.read("Cargo.toml", '[dependencies]\nserde = "1.0"\n')
    assert ("cargo", "serde", "1.0") in made.entries

    made = dependencies.read(
        "go.mod", "module x\n\ngo 1.21\n\nrequire github.com/rs/xid v1.5.0\n")
    assert ("go", "github.com/rs/xid", "v1.5.0") in made.entries


def test_readers_one_item_outside_the_grammar_leaves_the_file_unread():
    """5.4 (1), WR-delivery-governed-2: an item of an entry table outside the
    grammar leaves the whole file unread — the story waits, never a partial
    reading that passes the grant."""
    from vsdd.delivery import dependencies

    # package.json: a null value, and a non-table dependencies
    assert dependencies.read("package.json", '{"dependencies": {"react": null}}') is None
    assert dependencies.read("package.json", '{"dependencies": "react@18"}') is None
    # pyproject: a non-name string, a non-string item, a non-list dependencies
    assert dependencies.read(
        "pyproject.toml", '[project]\ndependencies=["?nope"]\n') is None
    assert dependencies.read("pyproject.toml", "[project]\ndependencies=[1]\n") is None
    assert dependencies.read(
        "pyproject.toml", '[project]\ndependencies="abc"\n') is None
    assert dependencies.read(
        "pyproject.toml", '[project]\noptional-dependencies="dev"\n') is None
    # requirements: a wheel, an absolute path, a home-relative path
    assert dependencies.read(
        "requirements.txt", "requests==2.31\n./vendor/evil-1.0.whl\n") is None
    assert dependencies.read("requirements.txt", "/opt/x.whl\n") is None
    assert dependencies.read("requirements.txt", "~/x.tar.gz\n") is None
    # Cargo: a non-table entry table
    assert dependencies.read("Cargo.toml", 'dependencies = "serde"\n') is None
    # go.mod: a line inside the require block outside '<path> <version>'
    assert dependencies.read(
        "go.mod", "require (\n\tgithub.com/rs/xid\n)\n") is None
    assert dependencies.read(
        "go.mod", "require (\n\tgithub.com/rs/xid v1.5.0\n\tbad line here\n)\n") is None
    assert dependencies.read("go.mod", "require lonely\n") is None


def test_rest_the_document_without_the_entries(tmp_path):
    """5.4 (1): a change to a pass-through key is no change; a change to the
    rest is."""
    from vsdd.delivery import dependencies

    base = dependencies.read("package.json", '{"name": "x", "dependencies": {}}')
    assert base.rest == ""  # the keys that pass unread are no rest
    same = dependencies.read("package.json", '{"dependencies": {}, "name": "x"}')
    assert base.rest == same.rest  # keys that pass unread: no rest
    entry = dependencies.read("package.json", '{"name": "x", "dependencies": {"r": "1"}}')
    assert entry.rest == base.rest and entry.entries != base.entries
    changed = dependencies.read(
        "package.json", '{"name": "x", "dependencies": {}, "contributors": ["ada"]}')
    assert changed.rest != base.rest  # contributors is not read: it is rest


def test_unread_a_manifest_outside_the_grammar_waits(tmp_path):
    """5.4 (1): over 1 MB, not UTF-8 and unparsable are unread; a story
    waits for each (5.1, gd::unread)."""
    from vsdd.delivery import dependencies

    assert dependencies.read("package.json", "{oops") is None
    assert dependencies.read("requirements.txt", "reqests a:b\\") is None
    big = '{"dependencies": {"x": "' + "a" * (dependencies.SHOW_BYTES + 10) + '"}}'
    assert dependencies.read("package.json", big) is not None  # the reader reads it
    # the size cap bites at ``git show``: changes() marks the file unread
    ns = fx.deliverable(tmp_path)
    tree = fx.story_tree(ns.root, STORY)
    big = '{"dependencies": {"x%s": "1"}}' % ("".join(
        f', "dep{i}": "1"' for i in range(60000)))
    (tree / "package.json").write_text(big, encoding="utf-8")
    fx._git(tree, "add", "-A")
    fx._git(tree, "commit", "-qm", "a huge manifest")
    head = fx._git(tree, "rev-parse", "HEAD").strip()
    change = dependencies.changes(
        tree, fx.base_of(ns.root, STORY), head, ["package.json"], [],
    )
    whys = dict(change.unread)
    assert whys.get("package.json") == "over 1 MB"


def test_unread_not_utf_8(tmp_path):
    """5.1 (gd::unread, WR-delivery-governed-5): a manifest of bytes no
    UTF-8 reads is unread — the story waits, never a latin-1 reading."""
    from vsdd.delivery import dependencies

    ns = fx.deliverable(tmp_path)
    tree = fx.story_tree(ns.root, STORY)
    (tree / "requirements.txt").write_bytes(b"caf\xe9==1.0\n")
    fx._git(tree, "add", "-A")
    fx._git(tree, "commit", "-qm", "a latin-1 manifest")
    head = fx._git(tree, "rev-parse", "HEAD").strip()
    change = dependencies.changes(
        tree, fx.base_of(ns.root, STORY), head, ["requirements.txt"], [])
    assert change.new == ()
    assert change.unread == (("requirements.txt", "not UTF-8"),)


def test_odd_names_spaces_accents_glob_characters(tmp_path):
    """5.1 (gd::odd_names): a path with a space, ``é``, ``[`` and ``*`` is
    read by ``-z``; the name ``@a/b`` is a name like any other."""
    from vsdd.delivery import dependencies

    ns = fx.deliverable(tmp_path)
    tree = fx.story_tree(ns.root, STORY)
    odd = "pkg é/package.json"
    (tree / "pkg é").mkdir()
    (tree / "pkg é" / "package.json").write_text(
        '{"dependencies": {"@a/b": "1.0"}}', encoding="utf-8")
    bracket = "weird [x]/package.json"
    (tree / "weird [x]").mkdir()
    (tree / "weird [x]" / "package.json").write_text(
        '{"dependencies": {"bracket": "1.0"}}', encoding="utf-8")
    starred = "a*b/package.json"
    (tree / "a*b").mkdir()
    (tree / "a*b" / "package.json").write_text(
        '{"dependencies": {"starred": "1.0"}}', encoding="utf-8")
    fx._git(tree, "add", "-A")
    fx._git(tree, "commit", "-qm", "the odd paths")
    head = fx._git(tree, "rev-parse", "HEAD").strip()
    change = dependencies.changes(
        tree, fx.base_of(ns.root, STORY), head, [odd, bracket, starred], [])
    assert ("npm", "@a/b", "1.0") in change.new
    assert ("npm", "bracket", "1.0") in change.new
    assert ("npm", "starred", "1.0") in change.new
    assert not change.unread


def test_limits_twenty_entries_one_sixty_bytes(tmp_path):
    """5.1 (gd::limits): 21 entries and one entry text of 161 bytes are
    bound."""
    from vsdd.delivery import dependencies

    ns = fx.deliverable(tmp_path)
    tree = fx.story_tree(ns.root, STORY)
    entries = {f"dep{i}": "1.0" for i in range(21)}
    import json

    (tree / "package.json").write_text(json.dumps({"dependencies": entries}), encoding="utf-8")
    fx._git(tree, "add", "-A")
    fx._git(tree, "commit", "-qm", "twenty one entries")
    head = fx._git(tree, "rev-parse", "HEAD").strip()
    change = dependencies.changes(tree, fx.base_of(ns.root, STORY), head,
                                  ["package.json"], [])
    assert len(change.new) == 21
    texts = [dependencies.entry_text(one) for one in change.new]
    assert all(len(text) <= dependencies.ENTRY_BYTES for text in texts)
    long_name = "d" * 150
    (tree / "package.json").write_text(
        '{"dependencies": {"' + long_name + '": "1.0.0-build.x+yy"}}', encoding="utf-8")
    fx._git(tree, "add", "-A")
    fx._git(tree, "commit", "-qm", "one long entry")
    head = fx._git(tree, "rev-parse", "HEAD").strip()
    change = dependencies.changes(tree, fx.base_of(ns.root, STORY), head, ["package.json"], [])
    assert len(dependencies.entry_text(change.new[0])) > dependencies.ENTRY_BYTES


# ------------------------------------------------------------------ approved ---


def test_approved_the_rows_and_the_decisions(tmp_path):
    """5.4 (2), D4: the rows of ``dependencies.toml`` and the ``dependencies``
    of approved ``merge`` decisions, the newest approved ``spec`` stamp the
    line; a file outside its grammar approves nothing (gd::approved)."""
    from vsdd.delivery import dependencies
    from vsdd.state.decisions import decision_open, settle_decision

    ns = fx.deliverable(tmp_path)
    # the approved spec decision first: dependencies.toml is part of the spec
    # file set, and writing it stales a decision opened before it
    decision_open(ns.root, cycle=fx.CYCLE, kind="spec", packet="# spec")
    # the merge settled before the approval is opened before it: the spec
    # then in force is the empty link (T-ORDER), which the reader skips
    decision_open(ns.root, cycle=fx.CYCLE, kind="merge", subject="S-9.99",
                  dependencies=["pypi:older ==1.0"], packet="# m2")
    settle_decision(ns.root, f"spec@{fx.CYCLE}", "approve", [], "", story_progress.SESSION,
                    now="2000-01-01T00:00:00Z")
    path = gf.dependencies_toml(ns.root, [
        {"ecosystem": "pypi", "name": "requests", "version": ">=2.30"},
        {"ecosystem": "npm", "name": "react", "version": "*"},
    ])
    approved = dependencies.approved(ns.root)
    assert (dependencies.matches(approved, dependencies.Entry("pypi", "requests", ">=2.31"))
            is False)  # equality of text: >=2.30 is not >=2.31
    assert dependencies.matches(approved, dependencies.Entry("pypi", "requests", ">=2.30"))
    assert dependencies.matches(approved, dependencies.Entry("npm", "react", "9.9"))

    # an approved merge decision after an approved spec decision feeds the list
    decision_open(ns.root, cycle=fx.CYCLE, kind="merge", subject=STORY,
                  dependencies=["pypi:celery >=5.0"], packet="# m")
    settle_decision(ns.root, f"merge.{STORY}@{fx.CYCLE}", "approve", [], "",
                    story_progress.SESSION, now="2000-01-01T00:00:05Z")
    approved = dependencies.approved(ns.root)
    assert dependencies.matches(approved, dependencies.Entry("pypi", "celery", ">=5.0"))

    # a merge record settled rejected after the newest approved spec
    # contributes nothing (WR-delivery-governed-9): the status is read,
    # not only the stamp
    decision_open(ns.root, cycle=fx.CYCLE, kind="merge", subject="S-9.97",
                  dependencies=["pypi:late-reject >=1.0"], packet="# m4")
    settle_decision(ns.root, f"merge.S-9.97@{fx.CYCLE}", "reject", [], "",
                    story_progress.SESSION, now="2000-01-01T00:00:05Z")
    approved = dependencies.approved(ns.root)
    assert not any(one.name == "late-reject" for one in approved.entries)

    # a merge opened before the approval (empty link), settled the same
    # second: not read
    settle_decision(ns.root, f"merge.S-9.99@{fx.CYCLE}", "approve", [], "",
                    story_progress.SESSION, now="2000-01-01T00:00:00Z")
    approved = dependencies.approved(ns.root)
    assert dependencies.matches(approved, dependencies.Entry("pypi", "celery", ">=5.0"))
    assert not dependencies.matches(approved, dependencies.Entry("pypi", "older", "==1.0"))

    # a merge settled after the spec's stamp is read: the S-9.99 one above,
    # settled in the spec's own second, is the equal-is-not-later case
    decision_open(ns.root, cycle=fx.CYCLE, kind="merge", subject="S-9.98",
                  dependencies=["pypi:same ==1.0"], packet="# m3")
    settle_decision(ns.root, f"merge.S-9.98@{fx.CYCLE}", "approve", [], "",
                    story_progress.SESSION, now="2000-01-01T00:00:05Z")
    approved = dependencies.approved(ns.root)
    assert dependencies.matches(approved, dependencies.Entry("pypi", "same", "==1.0"))

    # a row outside the grammar: the whole file approves nothing (5.4 (2),
    # WR-delivery-governed-4): the rows read before the bad one approve not
    path.write_text(
        "[[dependency]]\necosystem = \"pypi\"\nname = \"goodone\"\nversion = \"1.0\"\n\n"
        "[[dependency]]\necosystem = \"pypi\"\nname = \"x\"\n", encoding="utf-8")
    approved = dependencies.approved(ns.root)
    assert not any(one.name in ("goodone", "x") for one in approved.entries)
    assert "grammar" in approved.note

    # another top-level key: the file is outside its grammar outright
    path.write_text(
        "[[dependency]]\necosystem = \"pypi\"\nname = \"goodone\"\nversion = \"1.0\"\n\n"
        "[other]\nkey = 1\n", encoding="utf-8")
    approved = dependencies.approved(ns.root)
    assert not any(one.name in ("goodone", "x") for one in approved.entries)
    assert "grammar" in approved.note


# ---------------------------------------------------------------- differential ---


def test_differential_four_hundred_documents(tmp_path):
    """5.4 (gd::differential): the oracle, a second reader written from the
    sentences, against ``read`` — entries and rest — over 400 generated
    documents a form produces (2000 seeds in all), forms outside the grammar
    among them; and against ``approved`` over generated ``dependencies.toml``
    rows inside and outside the grammar, comparing the entries and
    ``any_version`` (WR-delivery-governed-9, -10)."""
    bad = []
    for seed in range(5 * 400):  # 400 documents a form
        basename, text = oracle_module.generate(seed)
        oracle = oracle_module.Oracle()
        if not oracle.read(basename, text):
            bad.append((seed, oracle.mismatch))
    assert not bad, bad[:3]

    oracle = oracle_module.Oracle()
    gf.dependencies_toml(tmp_path, [
        {"ecosystem": "pypi", "name": "requests", "version": ">=2.30"},
        {"ecosystem": "npm", "name": "react", "version": "*"},
    ])
    assert oracle.approved(tmp_path), oracle.mismatch

    # the generated rows, inside and outside the grammar, over 400 documents;
    # some ride with a top-level key of another name (WR-delivery-governed-C2-2)
    rode_along = 0
    for seed in range(400):
        oracle = oracle_module.Oracle()
        path = gf.dependencies_toml(tmp_path, [])
        rows, other = oracle_module.generated_rows(seed)
        rode_along += bool(other)
        path.write_text(oracle_module.rows_toml(rows, other), encoding="utf-8")
        assert oracle.approved(tmp_path), (seed, oracle.mismatch)
    assert rode_along, "no generated document holds a top-level key other than dependency"

    # a row missing its version: the file approves nothing on both sides
    path = gf.dependencies_toml(tmp_path, [
        {"ecosystem": "pypi", "name": "requests", "version": ">=2.30"}])
    path.write_text(
        "[[dependency]]\necosystem = \"pypi\"\nname = \"requests\"\nversion = \">=2.30\"\n\n"
        "[[dependency]]\necosystem = \"npm\"\nname = \"half\"\n", encoding="utf-8")
    assert oracle.approved(tmp_path), oracle.mismatch

    # another top-level key: outside the grammar outright
    path = gf.dependencies_toml(tmp_path, [
        {"ecosystem": "pypi", "name": "requests", "version": ">=2.30"}])
    path.write_text(
        "[[dependency]]\necosystem = \"pypi\"\nname = \"x\"\nversion = \"1\"\n\n"
        "[other]\nk = 1\n", encoding="utf-8")
    assert oracle.approved(tmp_path), oracle.mismatch

    # the file absent: both sides approve nothing, the note says so
    path.unlink()
    assert oracle.approved(tmp_path), oracle.mismatch


def test_a_show_timeout_is_an_unread_manifest(tmp_path, monkeypatch):
    """5.1 (WR-delivery-governed-C1-1): a ``git show`` that hangs past its
    bound leaves ``changes`` as an unread manifest — the story waits, never
    a stray TimeoutExpired out of the delivery."""
    import subprocess

    from vsdd.delivery import dependencies

    real_run = subprocess.run

    def hanging(argv, **kw):
        if list(argv[:2]) == ["git", "show"]:
            raise subprocess.TimeoutExpired(cmd=argv, timeout=60)
        return real_run(argv, **kw)

    monkeypatch.setattr(subprocess, "run", hanging)
    ns = fx.deliverable(tmp_path)
    tree = fx.story_tree(ns.root, STORY)
    (tree / "requirements.txt").write_text("requests>=2.31\n", encoding="utf-8")
    fx._git(tree, "add", "-A")
    fx._git(tree, "commit", "-qm", "a manifest")
    head = fx._git(tree, "rev-parse", "HEAD").strip()
    change = dependencies.changes(
        tree, fx.base_of(ns.root, STORY), head, ["requirements.txt"], [])
    assert change.new == ()
    assert change.unread == (("requirements.txt", "git show failed"),)


def test_a_git_that_cannot_start_is_an_unread_manifest(tmp_path, monkeypatch):
    """5.1 (WR-delivery-governed-C1-1): a ``git`` that cannot start — an
    :class:`OSError` (:class:`FileNotFoundError`) out of ``subprocess.run``
    for ``['git', 'show', ...]`` — leaves ``changes`` as an unread manifest,
    the same wait the timeout answers, never a stray FileNotFoundError out
    of the delivery."""
    import subprocess

    from vsdd.delivery import dependencies

    real_run = subprocess.run

    def missing(argv, **kw):
        if list(argv[:2]) == ["git", "show"]:
            raise FileNotFoundError("git")
        return real_run(argv, **kw)

    monkeypatch.setattr(subprocess, "run", missing)
    ns = fx.deliverable(tmp_path)
    tree = fx.story_tree(ns.root, STORY)
    (tree / "requirements.txt").write_text("requests>=2.31\n", encoding="utf-8")
    fx._git(tree, "add", "-A")
    fx._git(tree, "commit", "-qm", "a manifest")
    head = fx._git(tree, "rev-parse", "HEAD").strip()
    change = dependencies.changes(
        tree, fx.base_of(ns.root, STORY), head, ["requirements.txt"], [])
    assert change.new == ()
    assert change.unread == (("requirements.txt", "git show failed"),)


def test_entry_texts_round_trip():
    """5.4 (3): ``entry_text`` and ``parse_entry`` are one grammar."""
    from vsdd.delivery import dependencies

    entry = dependencies.Entry("pypi", "requests", ">=2.31")
    text = dependencies.entry_text(entry)
    assert text == "pypi:requests >=2.31"
    assert dependencies.parse_entry(text) == entry
    assert dependencies.parse_entry("nope") is None
    assert dependencies.parse_entry("ntp:requests") is None
    assert dependencies.parse_entry("pypi:requests") is None
