"""The round fix-green-judge-request-effect's tests: the greenfield judge
reads the request's effect (ORCH-798) and the script the record names
(ORCH-751).

`feature_effect` is measured over the unit's world builder
(``tests/unit/test_proof_green_checks.py::world``), which gives the feature
cycle a released tag whose tree holds the request's effect; the red shapes
of the script itself are laid by monkeypatching ``GC.PROOFS`` at a folder
of the test's own -- the tree's script is never edited, and no real claude
is ever started (ORCH-417, ORCH-420). ``record``'s new rule is measured on
the proof.json of the world, rewritten as a test rewrites a record: read,
changed, written back."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tests.e2e.proofs import green_checks as GC
from tests.unit.test_proof_green_checks import (
    EFFECT_URL,
    FEATURE_VERSION,
    by_name,
    failed,
    judged,
    not_measurable,
    ok_report,
    world,
)

#: The descope script's path and digest, in the shape the scout leg's
#: record held them (ORCH-751's measure of rehearse-h-brown-bare-1): a file
#: outside the tree, with a digest that is not the judge's.
DESCOPE_SCRIPT = {"path": "U/.orch/green-leg/z-green-1-descope/green.toml",
                  "sha256": "291191d39806068960a9efc530b51cb0620f381085750d1f"
                            "32986ecc6dc2308e"}

#: The request row's text line, as SCRIPT_WITHOUT_EFFECT holds it, and an
#: effect line of the file form: a house script composes the two when its
#: feature row must load (the loader refuses a feature row with no effect).
ROW_TEXT = ('  text = "/vsdd-factory:feature Set the project homepage '
            'in pyproject.toml to https://example.org/tally intent=enhancement"')
EFFECT_LINE = ('  effect = { file = "pyproject.toml", table = "project.urls", '
               'value = "https://example.org/tally" }')

#: A script of the test's own: the shape of green.toml's feature phase with
#: the row the loader refuses, a feature request that names no effect
#: (ORCH-784's who-must rule is the loader's; the judge answers its refusal).
SCRIPT_WITHOUT_EFFECT = """
proof = "green"
recipe = "empty"

[total]
cheap = 60
"*" = 250

[caps.drive]
usd = { cheap = 2.0, "*" = 5.0 }
minutes = { cheap = 20, "*" = 20 }

[[phase]]
name = "feature"
goal = ["next=done"]
caps = "drive"

  [[phase.open]]
  id = "feature"
  act = "session"
""" + ROW_TEXT + """
  caps = "drive"
"""

#: The same shape, the request's effect of the TEST form: not the file form
#: this round's judge reads, so the check fails with a sentence that says so.
SCRIPT_TEST_FORM = SCRIPT_WITHOUT_EFFECT.replace(
    '  caps = "drive"\n',
    '  caps = "drive"\n'
    '  effect = { module = "tally", call = "tally.offers()", equals = 1 }\n')


def _rewrite_record(run: Path, change) -> None:
    """One change of the record's own keys, as a test rewrites a record."""
    path = run / "proof.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    change(record)
    path.write_text(json.dumps(record), encoding="utf-8")


def _script_of_the_tree_bytes() -> bytes:
    return (Path(GC.PROOFS) / "scripts" / GC.SCRIPT_NAME).read_bytes()


# --------------------------------------------------------------------------
# ORCH-751: the record's script is the tree's own, with the judge's digest.


def test_the_scripts_digest_is_the_judges_constant():
    """The tie's unit half: the tree's own script is the file the judge's
    constant was read from, the effect line -- one sentence the early cut
    of the script lacks -- standing in it. A round that changes a script
    moves the constant; until it does, this holds."""
    data = _script_of_the_tree_bytes()
    assert hashlib.sha256(data).hexdigest() == GC.SCRIPT_SHA256
    assert "effect = { file = " in data.decode("utf-8")


def test_feature_effect_sits_directly_after_feature_delta():
    """ORCH-798: a check of its own name beside feature_delta, in CHECKS
    directly after it; the names the report prints, no count of the table."""
    names = [check.name for check in GC.CHECKS]
    assert names[names.index("feature_delta") + 1] == "feature_effect"


def test_record_carries_the_trees_own_script(tmp_path):
    """The control: the world's record names the tree's own script as the
    driver writes it, and `record` passes. A record that names no entry, a
    text in place of the mapping, a script of another place (the descope
    script's path and digest), and the tree's script edited by one row
    (its digest computed here) each fail `record`, both digests named."""
    ok_report(tmp_path)
    run = world(tmp_path / "no-script")
    _rewrite_record(run, lambda record: record.pop("script", None))
    text = by_name(GC.judge(run))["record"]["text"]
    assert "not a mapping of path and sha256" in text
    assert GC.SCRIPT_SHA256 in text
    run = world(tmp_path / "text-script")
    _rewrite_record(run, lambda record: record.update(script="green.toml"))
    assert "not a mapping of path and sha256" in \
        by_name(GC.judge(run))["record"]["text"]
    run = world(tmp_path / "other-place")
    _rewrite_record(run, lambda record: record.update(script=dict(DESCOPE_SCRIPT)))
    text = by_name(GC.judge(run))["record"]["text"]
    assert "not the tree's own tests/e2e/proofs/scripts/green.toml" in text
    assert DESCOPE_SCRIPT["sha256"] in text and GC.SCRIPT_SHA256 in text
    run = world(tmp_path / "edited-script")
    played = None

    def keep_played(record):
        nonlocal played
        played = record["script"]
        return record

    _rewrite_record(run, keep_played)
    edited = _script_of_the_tree_bytes() + b"\n# one row of a person's hands\n"
    edited_digest = hashlib.sha256(edited).hexdigest()
    _rewrite_record(run, lambda record: record.update(
        script={"path": played["path"], "sha256": edited_digest}))
    text = by_name(GC.judge(run))["record"]["text"]
    assert "the record's script digest is" in text
    assert edited_digest in text and GC.SCRIPT_SHA256 in text


# --------------------------------------------------------------------------
# ORCH-798: feature_effect, the effect the request names, in the released
# tree.


def test_feature_effect_green(tmp_path):
    """Green on the released tree: the value under project.urls, whatever
    the key is called -- two key names -- read from the script named by
    path and digest."""
    report = ok_report(tmp_path)
    row = by_name(report)["feature_effect"]
    assert "the effect stands" in row["text"]
    assert f"'{EFFECT_URL}'" in row["text"]
    assert "project.urls" in row["text"] and "pyproject.toml" in row["text"]
    assert f"at the tag v{FEATURE_VERSION}" in row["text"]
    assert "tests/e2e/proofs/scripts/green.toml" in row["text"]
    assert GC.SCRIPT_SHA256 in row["text"]
    report = ok_report(tmp_path, effect_key="Site")
    assert "the effect stands" in by_name(report)["feature_effect"]["text"]


@pytest.mark.parametrize("fault,sentence,tag_phrase", [
    ({"effect_no_urls_table": True}, "the table project.urls does not stand",
     f"at the tag v{FEATURE_VERSION}"),
    ({"effect_other_table": True}, "the table project.urls does not stand",
     f"at the tag v{FEATURE_VERSION}"),
    ({"effect_other_address": True}, "the values that stand there are ",
     f"at the tag v{FEATURE_VERSION}"),
    ({"effect_no_file": True}, "no such file at the tag",
     f"at the tag v{FEATURE_VERSION}"),
    ({"effect_bad_toml": True}, "does not parse as TOML",
     f"at the tag v{FEATURE_VERSION}"),
    ({"effect_not_utf8": True}, "is not UTF-8",
     f"at the tag v{FEATURE_VERSION}"),
    ({"effect_wrong_version": True}, "does not resolve", "v9.9.9"),
])
def test_feature_effect_red_trees(tmp_path, fault, sentence, tag_phrase):
    """Term (1) in every failing sentence: the file, the table and the
    value it looked for, what it found, and the tag it read -- the whole
    tag phrase, and the script that was read, named."""
    report = failed(tmp_path, "feature_effect", **fault)
    text = by_name(report)["feature_effect"]["text"]
    assert sentence in text
    for word in ("pyproject.toml", "project.urls", f"'{EFFECT_URL}'",
                 tag_phrase, "tests/e2e/proofs/scripts/green.toml",
                 GC.SCRIPT_SHA256):
        assert word in text, f"the sentence names not {word!r}: {text}"


def test_feature_effect_tag_holds_head_drops(tmp_path):
    """The tag and the head are different trees (ORCH-798 r2): the world's
    tree is the tag's own -- the path's tree entry in the commit the tag
    names, read by the object's id -- and a commit after the tag that
    drops the address from the head's tree leaves the check green -- the
    released tree is the tag's."""
    report = ok_report(tmp_path, effect_head_without=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "the effect stands" in text
    assert f"at the tag v{FEATURE_VERSION}" in text


def test_feature_effect_head_holds_tag_drops(tmp_path):
    """The head holds the address and the tag does not (a file on disk but
    not at the tag, r2): red, with the tag it read named."""
    report = failed(tmp_path, "feature_effect", effect_tag_without=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "no such file at the tag v0.1.1" in text
    assert "pyproject.toml" in text and "project.urls" in text
    assert f"'{EFFECT_URL}'" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_git_child_past_the_bound(tmp_path, monkeypatch):
    """A git child of the effect reader that runs past GIT_BOUND_SECONDS:
    the check fails with one sentence that names the child, the value and
    the table, and the script read -- never a pass, never an exception
    (ORCH-838's ruling; the script named, fix-green-judge-request-effect-C1-4)."""
    import subprocess as sp

    run = world(tmp_path / "bound")
    real = sp.run

    def slow(argv, **kw):
        if "cat-file" in argv and kw.get("timeout") is not None:
            raise sp.TimeoutExpired(cmd=argv, timeout=kw["timeout"])
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", slow)
    text = by_name(GC.judge(run))["feature_effect"]["text"]
    assert "ran past the bound" in text and "cat-file" in text
    assert f"the value '{EFFECT_URL}'" in text and "project.urls" in text
    assert "tests/e2e/proofs/scripts/green.toml" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_git_child_exits_otherwise(tmp_path, monkeypatch):
    """A git child that exits otherwise than for a path absent at the tag
    (returncode 128, git's stderr): the check fails with the child named
    and what it printed, never a pass."""
    import subprocess as sp

    run = world(tmp_path / "otherwise")
    real = sp.run

    def bad(argv, **kw):
        if "cat-file" in argv and "-t" not in argv:
            return sp.CompletedProcess(
                argv, 128, stdout=b"", stderr=b"fatal: the pack is bad\n")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", bad)
    text = by_name(GC.judge(run))["feature_effect"]["text"]
    assert "git cat-file blob" in text and "failed" in text
    assert "fatal: the pack is bad" in text
    assert f"the value '{EFFECT_URL}'" in text


def test_feature_effect_no_release(tmp_path):
    """Where the feature cycle released no version: not measurable, with
    the reason and the script read named, and the check fails (the world's
    fault no_feature_release, reached)."""
    report = not_measurable(tmp_path, "feature_effect",
                            no_feature_release=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "the feature cycle released no version" in text
    assert "tests/e2e/proofs/scripts/green.toml" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_two_feature_cycles(tmp_path):
    """Two feature cycles: not measurable, with the count and the script
    read named, and the check fails."""
    report = not_measurable(tmp_path, "feature_effect", two_features=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "2 feature cycles" in text
    assert "tests/e2e/proofs/scripts/green.toml" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_urls_holds_a_string(tmp_path):
    """A urls key that holds a string and no table: the check fails with
    what stands there, never a pass (the world's tree never edited by
    hand -- the fault builds it)."""
    report = failed(tmp_path, "feature_effect", effect_urls_string=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "the table project.urls is " in text
    assert "not a table holding the value" in text
    assert f"at the tag v{FEATURE_VERSION}" in text


def test_feature_effect_folder_at_the_tag(tmp_path):
    """A folder named pyproject.toml at the tag: git's tree listing is not
    read as the file's text -- red with the kind named (C1-1)."""
    report = failed(tmp_path, "feature_effect", effect_folder=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "is a folder at the tag" in text
    assert "pyproject.toml" in text and "project.urls" in text
    assert f"at the tag v{FEATURE_VERSION}" in text


def test_feature_effect_submodule_at_the_tag(tmp_path):
    """A gitlink named pyproject.toml at the tag: red with the kind named
    (C1-1), the kind asked of the object and not of git's English."""
    report = failed(tmp_path, "feature_effect", effect_submodule=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "is a submodule at the tag" in text
    assert f"at the tag v{FEATURE_VERSION}" in text


@pytest.mark.parametrize("table,value,found", [
    ("tool.tally", "true", "the values that stand there are 1"),
    ("tool.tally", "1", "the values that stand there are 1.0"),
])
def test_feature_effect_value_kind(tmp_path, tmp_path_factory, monkeypatch,
                                   table, value, found):
    """C1-2: the kind as well as the value -- a TOML 1 is no effect value
    true, and 1.0 is no 1. Measured over a script row of the test's own,
    the tree's script never edited."""
    house = tmp_path_factory.mktemp("kind-house")
    (house / "scripts").mkdir()
    row_effect = (f"  effect = {{ file = \"pyproject.toml\", "
                  f"table = \"{table}\", value = {value} }}")
    (house / "scripts" / GC.SCRIPT_NAME).write_text(
        SCRIPT_WITHOUT_EFFECT.replace(
            ROW_TEXT, ROW_TEXT + "\n" + row_effect),
        encoding="utf-8")
    monkeypatch.setattr(GC, "PROOFS", house)
    fault = {"effect_kind_int": value == "true",
             "effect_kind_float": value == "1"}
    report = failed(tmp_path, "feature_effect", **fault)
    text = by_name(report)["feature_effect"]["text"]
    assert found in text
    assert GC.SCRIPT_SHA256 not in text  # the digest named is the house's
    assert "tests/e2e/proofs/scripts/green.toml" in text


def test_feature_effect_two_phases(tmp_path, monkeypatch):
    """Two phases named feature: the check fails with the count (the
    script of the test's own; the tree's script is never edited)."""
    house = tmp_path / "two-phase-house"
    (house / "scripts").mkdir(parents=True)
    (house / "scripts" / GC.SCRIPT_NAME).write_text(
        SCRIPT_WITHOUT_EFFECT.replace(
            ROW_TEXT, ROW_TEXT + "\n" + EFFECT_LINE) + f"""
[[phase]]
name = "feature"
goal = ["next=done"]
caps = "drive"

  [[phase.open]]
  id = "feature-two"
  act = "session"
  text = "/vsdd-factory:feature Another homepage pass intent=enhancement"
  caps = "drive"
{EFFECT_LINE}
""", encoding="utf-8")
    monkeypatch.setattr(GC, "PROOFS", house)
    report = failed(tmp_path, "feature_effect")
    text = by_name(report)["feature_effect"]["text"]
    assert "2 phases named feature in the script" in text


def test_feature_effect_no_feature_request(tmp_path, monkeypatch):
    """A feature phase whose rows type no feature request: the check fails
    with the sentence, never a pass in silence."""
    house = tmp_path / "no-request-house"
    (house / "scripts").mkdir(parents=True)
    (house / "scripts" / GC.SCRIPT_NAME).write_text(
        SCRIPT_WITHOUT_EFFECT.replace(
            'text = "/vsdd-factory:feature Set',
            'text = "/vsdd-factory:setup Set'),
        encoding="utf-8")
    monkeypatch.setattr(GC, "PROOFS", house)
    report = failed(tmp_path, "feature_effect")
    text = by_name(report)["feature_effect"]["text"]
    assert "the phase feature types no feature request" in text


def test_feature_effect_no_feature_cycle(tmp_path):
    """Where no feature cycle released anything: not measurable, with the
    reason and the script read named, and the check fails."""
    report = failed(tmp_path, "feature_effect", no_feature=True)
    row = by_name(report)["feature_effect"]
    assert row["text"].startswith("not measurable")
    assert "no feature cycle" in row["text"]
    assert "tests/e2e/proofs/scripts/green.toml" in row["text"]
    assert GC.SCRIPT_SHA256 in row["text"]


def test_feature_effect_script_without_effect(tmp_path, monkeypatch):
    """A script of the test's own whose feature request names no effect:
    the loader refuses it and the check fails with the loader's sentence --
    nothing passes in silence (the director's term (2))."""
    house = tmp_path / "script-house"
    (house / "scripts").mkdir(parents=True)
    (house / "scripts" / GC.SCRIPT_NAME).write_text(
        SCRIPT_WITHOUT_EFFECT, encoding="utf-8")
    monkeypatch.setattr(GC, "PROOFS", house)
    report = failed(tmp_path, "feature_effect")
    text = by_name(report)["feature_effect"]["text"]
    assert "does not load" in text
    assert "names no effect" in text


def test_feature_effect_row_without_effect_on_an_old_loader(tmp_path, monkeypatch):
    """The other term (2) path, the one a tree of an older loader takes:
    the loader that knows the effect key but does not refuse a request
    without one loads the script, and the check itself answers the row
    without an effect, failed, word for word."""
    from types import SimpleNamespace

    from tests.e2e.proofs import script as SC

    row = SimpleNamespace(
        text="/vsdd-factory:feature Do the thing intent=enhancement",
        effect=None)
    monkeypatch.setattr(SC, "load", lambda path: SimpleNamespace(
        phases=[SimpleNamespace(name="feature", open=[row])]))
    report = failed(tmp_path, "feature_effect")
    text = by_name(report)["feature_effect"]["text"]
    assert text.startswith("the feature request names no effect")
    # ORCH-751's last rule: the script it read is named in the answer
    assert "tests/e2e/proofs/scripts/green.toml" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_script_the_loader_refuses(tmp_path, monkeypatch):
    """A script the loader refuses (not TOML): the check fails with the
    loader's refusal, never an exception out of the judge."""
    house = tmp_path / "script-house-bad"
    (house / "scripts").mkdir(parents=True)
    (house / "scripts" / GC.SCRIPT_NAME).write_text("{ not toml", encoding="utf-8")
    monkeypatch.setattr(GC, "PROOFS", house)
    report = failed(tmp_path, "feature_effect")
    text = by_name(report)["feature_effect"]["text"]
    assert "does not load" in text and "not TOML" in text


def test_feature_effect_script_of_the_test_form(tmp_path, monkeypatch):
    """The effect's form here is the file form and no other: a script whose
    request names a test-form effect fails with a sentence that says so."""
    house = tmp_path / "script-house-test-form"
    (house / "scripts").mkdir(parents=True)
    (house / "scripts" / GC.SCRIPT_NAME).write_text(
        SCRIPT_TEST_FORM, encoding="utf-8")
    monkeypatch.setattr(GC, "PROOFS", house)
    report = failed(tmp_path, "feature_effect")
    text = by_name(report)["feature_effect"]["text"]
    assert "not the file form" in text


# --------------------------------------------------------------------------
# The further pass r2: the read at the tag's own tree (C2-1, ORCH-1006),
# the script named in every sentence after the load (C1-4), the untested
# paths (C2-2 with ORCH-798's remainder), the loader's own predicate (C2-3),
# the three reads under the judge's one bound (ORCH-1007).


def test_feature_effect_symlink_whose_target_is_toml(tmp_path):
    """A symbolic link at the tag whose target text is TOML that holds the
    address: the link is not read -- the released tree holds no such file
    -- red with the kind named (C2-1 part (1), the report's s11)."""
    report = failed(tmp_path, "feature_effect", effect_symlink_toml=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "is a symbolic link at the tag" in text
    assert f"at the tag v{FEATURE_VERSION}" in text
    assert "pyproject.toml" in text and "project.urls" in text
    assert f"'{EFFECT_URL}'" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_symlink_to_a_good_file(tmp_path):
    """A symbolic link at the tag to a file beside it that holds the
    address: red with the kind named, never under the TOML parser's name
    (C2-1 part (2), the report's s12)."""
    report = failed(tmp_path, "feature_effect", effect_symlink=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "is a symbolic link" in text
    assert "does not parse as TOML" not in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_ref_outside_refs_tags_does_not_read(tmp_path):
    """A ref named as the tag, outside refs/tags, that names a commit
    holding the address: the tag's own tree decides -- red (ORCH-1006, the
    report's s13)."""
    report = failed(tmp_path, "feature_effect", effect_ref_shadow=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "the table project.urls does not stand" in text
    assert f"at the tag v{FEATURE_VERSION}" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_gitdir_file_does_not_read(tmp_path):
    """A file named as the tag in the project's git directory, holding a
    commit that holds the address: the tag's own tree decides -- red
    (ORCH-1006, the report's s13b)."""
    report = failed(tmp_path, "feature_effect", effect_gitdir_file=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "the table project.urls does not stand" in text
    assert f"at the tag v{FEATURE_VERSION}" in text


def test_feature_effect_replace_ref_does_not_read(tmp_path):
    """A replace ref that puts a blob holding the address in place of the
    tagged blob: the tagged blob is read as the tag's tree holds it -- red
    (ORCH-1006 way (a), the report's s16)."""
    report = failed(tmp_path, "feature_effect", effect_replace_ref=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "the table project.urls does not stand" in text
    assert f"at the tag v{FEATURE_VERSION}" in text


def test_feature_effect_rev_parse_exits_otherwise(tmp_path, monkeypatch):
    """The rev-parse exiting otherwise than 0 and 1 (rc 128, git's stderr):
    red with the child, its exit and git's stderr named -- never 'does not
    resolve' (C2-1 part (3))."""
    import subprocess as sp

    run = world(tmp_path / "rev-parse-bad")
    real = sp.run

    def bad(argv, **kw):
        if "rev-parse" in argv:
            return sp.CompletedProcess(
                argv, 128, stdout=b"", stderr=b"fatal: the ref is bad\n")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", bad)
    text = by_name(GC.judge(run))["feature_effect"]["text"]
    assert "git rev-parse for the tag v0.1.1 failed (exit 128)" in text
    assert "fatal: the ref is bad" in text
    assert "does not resolve" not in text


def test_feature_effect_rev_parse_counts_as_forty_hex(tmp_path, monkeypatch):
    """The rev-parse's answer counts only as forty hex: exit 0 with another
    word is the otherwise-exit, red (the further pass's (P2))."""
    import subprocess as sp

    run = world(tmp_path / "rev-parse-word")
    real = sp.run

    def bad(argv, **kw):
        if "rev-parse" in argv:
            return sp.CompletedProcess(argv, 0, stdout=b"v0.1.1\n", stderr=b"")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", bad)
    text = by_name(GC.judge(run))["feature_effect"]["text"]
    assert "git rev-parse for the tag v0.1.1 failed (exit 0)" in text


def test_feature_effect_rev_parse_past_the_bound(tmp_path, monkeypatch):
    """The rev-parse running past GIT_BOUND_SECONDS: red with the child,
    the value, the table and the script named (C2-2; the script named by
    fix-green-judge-request-effect-C1-4)."""
    import subprocess as sp

    run = world(tmp_path / "rev-parse-bound")
    real = sp.run

    def slow(argv, **kw):
        if "rev-parse" in argv:
            raise sp.TimeoutExpired(cmd=argv, timeout=kw["timeout"])
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", slow)
    report = GC.judge(run)
    row = by_name(report)["feature_effect"]
    assert not row["ok"], row["text"]
    text = row["text"]
    assert "git rev-parse for the tag v0.1.1 ran past the bound" in text
    assert f"the value '{EFFECT_URL}'" in text and "project.urls" in text
    assert "tests/e2e/proofs/scripts/green.toml" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_ls_tree_past_the_bound(tmp_path, monkeypatch):
    """The ls-tree running past GIT_BOUND_SECONDS: red with the child, the
    value, the table and the script named."""
    import subprocess as sp

    run = world(tmp_path / "ls-tree-bound")
    real = sp.run

    def slow(argv, **kw):
        if "ls-tree" in argv:
            raise sp.TimeoutExpired(cmd=argv, timeout=kw["timeout"])
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", slow)
    text = by_name(GC.judge(run))["feature_effect"]["text"]
    assert "git ls-tree v0.1.1 -- pyproject.toml ran past the bound" in text
    assert f"the value '{EFFECT_URL}'" in text and "project.urls" in text
    assert "tests/e2e/proofs/scripts/green.toml" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_ls_tree_exits_otherwise(tmp_path, monkeypatch):
    """The ls-tree exiting otherwise (rc 128, git's stderr): red with the
    child, its exit and git's stderr named, never a pass (C2-1 part (3))."""
    import subprocess as sp

    run = world(tmp_path / "ls-tree-bad")
    real = sp.run

    def bad(argv, **kw):
        if "ls-tree" in argv:
            return sp.CompletedProcess(argv, 128, stdout=b"",
                                       stderr=b"fatal: the tree is bad\n")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", bad)
    text = by_name(GC.judge(run))["feature_effect"]["text"]
    assert "git ls-tree v0.1.1 -- pyproject.toml failed (exit 128)" in text
    assert "fatal: the tree is bad" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_unknown_mode_and_kind(tmp_path, monkeypatch):
    """The ls-tree answering an entry whose mode is no file's, no folder's,
    no submodule's and no link's: red with the unknown-kind sentence
    (C2-2, the branch no test reached)."""
    import subprocess as sp

    run = world(tmp_path / "unknown-kind")
    real = sp.run

    def odd(argv, **kw):
        if "ls-tree" in argv:
            return sp.CompletedProcess(
                argv, 0,
                stdout=b"100664 blob 45b983be3b673c0788dc9cbc6cb7f05a3093f6fd"
                       b"\tpyproject.toml\0",
                stderr=b"")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", odd)
    report = GC.judge(run)
    row = by_name(report)["feature_effect"]
    assert not row["ok"], row["text"]
    assert "answers mode '100664' and kind 'blob' for the path, not a " \
           "file's" in row["text"]


def test_feature_effect_two_feature_requests(tmp_path, monkeypatch):
    """Two request rows in the one feature phase, each with an effect: red
    with the count (C2-2, the branch no test reached)."""
    house = tmp_path / "two-requests-house"
    (house / "scripts").mkdir(parents=True)
    (house / "scripts" / GC.SCRIPT_NAME).write_text(
        SCRIPT_WITHOUT_EFFECT.replace(ROW_TEXT, ROW_TEXT + "\n" + EFFECT_LINE)
        + """
  [[phase.open]]
  id = "feature-second"
  act = "session"
  text = "/vsdd-factory:feature Second homepage pass intent=enhancement"
  caps = "drive"
""" + EFFECT_LINE, encoding="utf-8")
    monkeypatch.setattr(GC, "PROOFS", house)
    report = failed(tmp_path, "feature_effect")
    text = by_name(report)["feature_effect"]["text"]
    assert "2 feature requests in the phase feature" in text


def test_feature_effect_factory_does_not_read(tmp_path):
    """A factory.toml that does not read: not measurable with the loader's
    reason and the script named, and the check fails (C2-2, the path no
    test asserted; the script named by fix-green-judge-request-effect-C1-4)."""
    report = not_measurable(tmp_path, "feature_effect", bad_factory=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "unknown section" in text
    assert "tests/e2e/proofs/scripts/green.toml" in text
    assert GC.SCRIPT_SHA256 in text


@pytest.mark.parametrize("child,marker", [
    ("rev-parse", "git rev-parse for the tag v0.1.1 does not run"),
    ("ls-tree", "git ls-tree v0.1.1 -- pyproject.toml does not run"),
    ("cat-file", "git cat-file blob v0.1.1:pyproject.toml does not run"),
], ids=["rev-parse", "ls-tree", "cat-file"])
def test_feature_effect_git_child_does_not_run(tmp_path, monkeypatch,
                                               child, marker):
    """A git child that does not run (OSError out of subprocess.run), once
    per child of the read: red with the child, the value and the table
    named, and the script (ORCH-798's remainder; the script named by
    fix-green-judge-request-effect-C1-4)."""
    import subprocess as sp

    run = world(tmp_path / f"not-run-{child}")
    real = sp.run

    def dead(argv, **kw):
        if child in argv:
            raise FileNotFoundError(2, "No such file or directory", "git")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", dead)
    text = by_name(GC.judge(run))["feature_effect"]["text"]
    assert marker in text, text
    assert f"the value '{EFFECT_URL}'" in text and "project.urls" in text
    assert "tests/e2e/proofs/scripts/green.toml" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_request_row_with_leading_blanks(tmp_path, monkeypatch):
    """A request row whose text begins with blanks: counted a request by
    the loader's own rule (fix-green-judge-request-effect-C2-3) -- green
    over the world, never 'types no feature request'."""
    house = tmp_path / "blank-row-house"
    (house / "scripts").mkdir(parents=True)
    blank_row = ROW_TEXT.replace('text = "', 'text = "  ')
    (house / "scripts" / GC.SCRIPT_NAME).write_text(
        SCRIPT_WITHOUT_EFFECT.replace(
            ROW_TEXT, blank_row + "\n" + EFFECT_LINE),
        encoding="utf-8")
    monkeypatch.setattr(GC, "PROOFS", house)
    report = judged(tmp_path)
    row = by_name(report)["feature_effect"]
    assert row["ok"], row["text"]
    assert "the effect stands" in row["text"]
    assert f"at the tag v{FEATURE_VERSION}" in row["text"]


def test_config_by_code_rev_list_past_the_bound(tmp_path, monkeypatch):
    """ORCH-1007: the judge's git reads run under the one bound. The
    rev-list running past it: config_by_code is not measurable with the
    child named."""
    import subprocess as sp

    run = world(tmp_path / "rev-list-bound")
    real = sp.run

    def slow(argv, **kw):
        if "rev-list" in argv and kw.get("timeout") is not None:
            raise sp.TimeoutExpired(cmd=argv, timeout=kw["timeout"])
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", slow)
    text = by_name(GC.judge(run))["config_by_code"]["text"]
    assert text.startswith("not measurable")
    assert "git rev-list for the state branch's first commit ran past " \
           "the bound" in text
    # the child of config_by_code names no value and table of its own
    # (r2-C1-5, the confirmer's K25): no 'unread' tail in its sentence
    assert "unread" not in text


def test_config_by_code_show_does_not_run(tmp_path, monkeypatch):
    """ORCH-1007: the show of the first commit's factory.toml not running:
    config_by_code is not measurable with the child named. The stub raises
    only when a bound was given, so a read whose bound is taken off fails
    its test (r2-C1-5)."""
    import subprocess as sp

    run = world(tmp_path / "show-dead")
    real = sp.run

    def dead(argv, **kw):
        if "show" in argv and any("factory.toml" in str(one) for one in argv) \
                and kw.get("timeout") is not None:
            raise FileNotFoundError(2, "No such file or directory", "git")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", dead)
    text = by_name(GC.judge(run))["config_by_code"]["text"]
    assert text.startswith("not measurable")
    assert "git show for the first commit's factory.toml does not run" in text
    assert "unread" not in text


def test_config_by_code_show_past_the_bound(tmp_path, monkeypatch):
    """ORCH-1007: the show of the first commit's factory.toml running past
    the bound: config_by_code is not measurable with the child named. The
    stub raises only when a bound was given, so a read whose bound is taken
    off fails its test (r2-C1-5)."""
    import subprocess as sp

    run = world(tmp_path / "show-bound")
    real = sp.run

    def slow(argv, **kw):
        if "show" in argv and any("factory.toml" in str(one) for one in argv) \
                and kw.get("timeout") is not None:
            raise sp.TimeoutExpired(cmd=argv, timeout=kw["timeout"])
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", slow)
    text = by_name(GC.judge(run))["config_by_code"]["text"]
    assert text.startswith("not measurable")
    assert "git show for the first commit's factory.toml ran past " \
           "the bound" in text
    assert "unread" not in text


def test_feature_delta_rev_parse_past_the_bound(tmp_path, monkeypatch):
    """ORCH-1007: feature_delta's tag read running past the bound: the
    check fails with the child named. The stub raises only when a bound was
    given, so a read whose bound is taken off fails its test (r2-C1-5).
    ORCH-1087: the read's children are the tag reader's -- show-ref asks
    the standing first, so the stub trips on show-ref."""
    import subprocess as sp

    run = world(tmp_path / "delta-bound")
    real = sp.run

    def slow(argv, **kw):
        if "show-ref" in argv and kw.get("timeout") is not None:
            raise sp.TimeoutExpired(cmd=argv, timeout=kw["timeout"])
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", slow)
    text = by_name(GC.judge(run))["feature_delta"]["text"]
    assert "git show-ref for the tag v0.1.0 ran past the bound" in text
    assert "unread" not in text


# --------------------------------------------------------------------------
# The further pass r2-2: replace refs set aside on every child of the read
# (r2-C1-1), the entry taken by its path (r2-C1-2), the strict decode of
# the first commit's file (r2-C1-3), the caller's git environment dropped
# from the children (r2-C1-4), and the conditions no test guarded (r2-C1-5).


def _house(monkeypatch, tmp_path, effect_line):
    """A house script of the test's own whose request row carries
    `effect_line` (an effect of the file form): the tree's script is never
    edited."""
    house = tmp_path / "house"
    (house / "scripts").mkdir(parents=True)
    (house / "scripts" / GC.SCRIPT_NAME).write_text(
        SCRIPT_WITHOUT_EFFECT.replace(ROW_TEXT, ROW_TEXT + "\n" + effect_line),
        encoding="utf-8")
    monkeypatch.setattr(GC, "PROOFS", house)


def test_feature_effect_replaced_tag_object_does_not_read(tmp_path):
    """An annotated tag whose tag object is replaced by one naming the
    commit that holds the address: the rev-parse answers the tag's own
    commit -- replace refs are set aside on every child of the read
    (fix-green-judge-request-effect-r2-C1-1, part (1); red first, the
    check passes the shape while the tag object is read replaced)."""
    report = failed(tmp_path, "feature_effect",
                    effect_replace_tag_object=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "the table project.urls does not stand" in text
    assert f"at the tag v{FEATURE_VERSION}" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_replaced_tag_object_under_ref_base(tmp_path, monkeypatch):
    """The same replacement standing under GIT_REPLACE_REF_BASE: the
    variable names the replace refs' home; the test holds the two guards
    together, the variable dropped from the judge's git children and the
    peel's --no-replace-objects -- the tag's own commit decides
    (fix-green-judge-request-effect-r2-C1-1, part (2); the two guards
    together by r3's (Q4); red first)."""
    monkeypatch.setenv("GIT_REPLACE_REF_BASE", "refs/other-replace/")
    report = failed(tmp_path, "feature_effect",
                    effect_replace_tag_object_base=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "the table project.urls does not stand" in text
    assert f"at the tag v{FEATURE_VERSION}" in text
    assert GC.SCRIPT_SHA256 in text


def test_feature_effect_replaced_commit_does_not_read(tmp_path):
    """A replace ref putting the commit that holds the address in place of
    the tagged commit: the ls-tree reads the tree the tag's own commit
    recorded (fix-green-judge-request-effect-r2-C1-1, part (3))."""
    report = failed(tmp_path, "feature_effect", effect_replace_commit=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "the table project.urls does not stand" in text
    assert f"at the tag v{FEATURE_VERSION}" in text


def test_feature_effect_replaced_tree_does_not_read(tmp_path):
    """A replace ref putting a tree that holds the address in place of the
    tagged commit's tree: the tree entry is the tag's own
    (fix-green-judge-request-effect-r2-C1-1, part (3))."""
    report = failed(tmp_path, "feature_effect", effect_replace_tree=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "the table project.urls does not stand" in text
    assert f"at the tag v{FEATURE_VERSION}" in text


def test_feature_effect_replaced_tag_object_still_stands(tmp_path):
    """The ruling's narrowing direction, held by no test before (the
    report of fix-green-judge-request-effect-r3, its (3)): the tag's own
    tree holds the effect and a replacement ref shows the annotated tag
    object one naming a commit whose tree does not hold it -- the check
    passes on the tag's own objects, where a read that follows the
    replacement answers a tree without the value
    (fix-green-judge-request-effect-r3-C2-2)."""
    import subprocess as sp

    def git(root, *args):
        return sp.run(["git", "-C", str(root), *args], capture_output=True,
                      text=True, check=True).stdout.strip()

    run = world(tmp_path / "effect-replaced-away")
    root = run / "project"
    commit = git(root, "rev-parse", "refs/tags/v0.1.1^{commit}")
    # a commit beside the tagged one, whose tree holds no urls table
    (root / "pyproject.toml").write_text(NO_URLS_PROJECT, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "feature: a tree without the address")
    sans = git(root, "rev-parse", "HEAD")
    # the release tag remade annotated, its tag object replaced by one
    # naming the sans commit
    git(root, "tag", "-d", "v0.1.1")
    git(root, "tag", "-a", "v0.1.1", "-m", "the release", commit)
    own = git(root, "rev-parse", "refs/tags/v0.1.1")
    git(root, "tag", "-a", "sans-holder", "-m", "no address", sans)
    twin = git(root, "rev-parse", "refs/tags/sans-holder")
    git(root, "tag", "-d", "sans-holder")  # the object stays; the ref goes
    git(root, "replace", "-f", own, twin)
    # the world's own controls: git, asked with replacement honoured, peels
    # the replaced tag object to the sans commit; the judge's own reads
    # peel the same tag object to the tagged commit
    assert git(root, "rev-parse", "refs/tags/v0.1.1^{commit}") == sans
    assert git(root, "rev-parse", f"{own}^{{commit}}") == sans
    assert git(root, "--no-replace-objects", "rev-parse",
               "refs/tags/v0.1.1^{commit}") == commit
    row = by_name(GC.judge(run))["feature_effect"]
    assert row["ok"], row["text"]
    assert "the effect stands" in row["text"]
    assert f"at the tag v{FEATURE_VERSION}" in row["text"]


def test_feature_effect_trailing_slash_names_the_folder(tmp_path, monkeypatch):
    """An effect spelled `conf/` over a conf folder whose single file holds
    the address: the folder is named -- red with the folder sentence, the
    file never read (fix-green-judge-request-effect-r2-C1-2)."""
    _house(monkeypatch, tmp_path,
           EFFECT_LINE.replace('file = "pyproject.toml"', 'file = "conf/"'))
    report = failed(tmp_path, "feature_effect", effect_conf_folder=True)
    text = by_name(report)["feature_effect"]["text"]
    assert "the path conf/ is a folder at the tag v0.1.1" in text
    assert "the effect stands" not in text


def test_feature_effect_dot_slash_path_is_the_file(tmp_path, monkeypatch):
    """A path spelled `./pyproject.toml` asks for pyproject.toml as the
    tree spells it: green over the honest world
    (fix-green-judge-request-effect-r2-C1-2)."""
    _house(monkeypatch, tmp_path,
           EFFECT_LINE.replace('file = "pyproject.toml"',
                               'file = "./pyproject.toml"'))
    report = judged(tmp_path)
    row = by_name(report)["feature_effect"]
    assert row["ok"], row["text"]
    assert "the effect stands" in row["text"]
    assert f"at the tag v{FEATURE_VERSION}" in row["text"]


def test_feature_effect_magic_pathspec_is_literal(tmp_path, monkeypatch):
    """A path spelled `:/pyproject.toml` under --literal-pathspecs names a
    file the tree does not carry: red 'no such file at the tag v0.1.1' --
    the root-relative reading is not taken (fix-green-judge-request-
    effect-r2-C1-5)."""
    _house(monkeypatch, tmp_path,
           EFFECT_LINE.replace('file = "pyproject.toml"',
                               'file = ":/pyproject.toml"'))
    report = failed(tmp_path, "feature_effect")
    text = by_name(report)["feature_effect"]["text"]
    assert "no such file at the tag v0.1.1" in text


def test_feature_effect_ls_tree_answers_another_path(tmp_path, monkeypatch):
    """The ls-tree answering an entry that carries another path: the entry
    is never read -- red with the path named
    (fix-green-judge-request-effect-r2-C1-2)."""
    import subprocess as sp

    run = world(tmp_path / "wrong-path")
    real = sp.run
    oid = sp.run(["git", "-C", str(run / "project"), "rev-parse",
                  "v0.1.1:pyproject.toml"],
                 capture_output=True, text=True, check=True).stdout.strip()

    def other(argv, **kw):
        if "ls-tree" in argv:
            return sp.CompletedProcess(
                argv, 0,
                stdout=f"100644 blob {oid}\tconftest.toml\0".encode("ascii"),
                stderr=b"")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", other)
    row = by_name(GC.judge(run))["feature_effect"]
    assert not row["ok"], row["text"]
    assert "answers the path 'conftest.toml', not the effect's file" \
        in row["text"]


def test_feature_effect_rev_parse_exit_counts_beyond_the_hex(
        tmp_path, monkeypatch):
    """The rev-parse exiting 128 while printing forty hex: the exit counts
    -- red 'failed (exit 128)', never the tree read at the printed hex
    (fix-green-judge-request-effect-r2-C1-5)."""
    import subprocess as sp

    run = world(tmp_path / "rev-parse-hex")
    real = sp.run
    commit = sp.run(["git", "-C", str(run / "project"), "rev-parse",
                     "v0.1.1^{commit}"],
                    capture_output=True, text=True, check=True).stdout.strip()

    def bad(argv, **kw):
        if "rev-parse" in argv:
            return sp.CompletedProcess(argv, 128, stdout=f"{commit}\n".encode(),
                                       stderr=b"")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", bad)
    row = by_name(GC.judge(run))["feature_effect"]
    assert not row["ok"], row["text"]
    assert "git rev-parse for the tag v0.1.1 failed (exit 128)" in row["text"]


def test_feature_effect_ls_tree_lists_two_entries(tmp_path, monkeypatch):
    """The ls-tree answering two entries: red with the count
    (fix-green-judge-request-effect-r2-C1-5)."""
    import subprocess as sp

    run = world(tmp_path / "two-entries")
    real = sp.run
    oid = sp.run(["git", "-C", str(run / "project"), "rev-parse",
                  "v0.1.1:pyproject.toml"],
                 capture_output=True, text=True, check=True).stdout.strip()
    listing = (f"100644 blob {oid}\tpyproject.toml\0"
               f"100644 blob {oid}\tconftest.toml\0").encode("ascii")

    def twice(argv, **kw):
        if "ls-tree" in argv:
            return sp.CompletedProcess(argv, 0, stdout=listing, stderr=b"")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", twice)
    row = by_name(GC.judge(run))["feature_effect"]
    assert not row["ok"], row["text"]
    assert "lists 2 entries" in row["text"]


def test_feature_effect_tree_kind_is_no_file(tmp_path, monkeypatch):
    """The ls-tree answering a file's mode with a tree's kind: red with the
    unknown-kind sentence (fix-green-judge-request-effect-r2-C1-5). The
    entry's object is the released blob, so the break that drops the kind's
    test reads it green and the test turns."""
    import subprocess as sp

    run = world(tmp_path / "tree-kind")
    real = sp.run
    oid = sp.run(["git", "-C", str(run / "project"), "rev-parse",
                  "v0.1.1:pyproject.toml"],
                 capture_output=True, text=True, check=True).stdout.strip()

    def odd(argv, **kw):
        if "ls-tree" in argv:
            return sp.CompletedProcess(
                argv, 0,
                stdout=f"100644 tree {oid}\tpyproject.toml\0".encode("ascii"),
                stderr=b"")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", odd)
    row = by_name(GC.judge(run))["feature_effect"]
    assert not row["ok"], row["text"]
    assert "answers mode '100644' and kind 'tree' for the path, not a " \
           "file's" in row["text"]


def test_config_by_code_first_commit_not_utf8(tmp_path):
    """The first commit's factory.toml holding a byte no UTF-8 reads: not
    measurable with the parser's reason, failed -- never a value read
    through U+FFFD (fix-green-judge-request-effect-r2-C1-3; red first, the
    replaced byte is read as U+FFFD and the check passes)."""
    report = not_measurable(tmp_path, "config_by_code",
                            root_factory_not_utf8=True)
    text = by_name(report)["config_by_code"]["text"]
    assert text.startswith("not measurable: UnicodeDecodeError")


def test_feature_effect_ignores_the_callers_git_dir(tmp_path, monkeypatch):
    """The judge's git children read the project the check named, not the
    repository the caller's GIT_DIR names: the environment of a child is
    built without the variables that choose the repository or its objects
    (fix-green-judge-request-effect-r2-C1-4; red first, a GIT_DIR that
    names a clone whose tag was moved meets the check)."""
    import subprocess as sp

    run = world(tmp_path / "gitdir", effect_ref_shadow=True)
    project = run / "project"
    good = sp.run(["git", "-C", str(project), "rev-parse", "refs/v0.1.1"],
                  capture_output=True, text=True, check=True).stdout.strip()
    bare = tmp_path / "shadow.git"
    sp.run(["git", "clone", "--bare", "--no-hardlinks", str(project), str(bare)],
           check=True, capture_output=True, text=True)
    # the clone's tag moved onto the commit that holds the address: what
    # the caller's GIT_DIR reads is green, what the project reads is red
    sp.run(["git", "-C", str(bare), "update-ref", "refs/tags/v0.1.1", good],
           check=True, capture_output=True)
    monkeypatch.setenv("GIT_DIR", str(bare))
    row = by_name(GC.judge(run))["feature_effect"]
    assert not row["ok"], row["text"]
    assert "the table project.urls does not stand" in row["text"]
    assert f"at the tag v{FEATURE_VERSION}" in row["text"]
    assert GC.SCRIPT_SHA256 in row["text"]


# --------------------------------------------------------------------------
# The third pass r3: the effect's file spelling answers as on the tree the
# second pass started from, by a grammar and not by a normalisation
# (fix-green-judge-request-effect-r2-C2-1); the tag is a ref's exact name,
# never a revision (ORCH-1087); the caller's git variables held by tests
# (fix-green-judge-request-effect-r2-C2-2).

NO_URLS_PROJECT = '[project]\nname = "scratch"\nversion = "0.1.1"\n'

#: `since`'s answers (the tree the second pass started from, ef50e8e8),
#: kept: the check's ok and the head of the sentence, per spelling of the
#' effect's file. The conf spellings play over the world's conf folder
#: (the fault `effect_conf_folder`), the plain ones over the honest world.
SPELLING_ANSWERS = (
    ("pyproject.toml", (), True, "the effect stands"),
    ("./pyproject.toml", (), True, "the effect stands"),
    ("./././pyproject.toml", (), True, "the effect stands"),
    ("conf/x.toml", ("effect_conf_folder",), True, "the effect stands"),
    ("./conf/x.toml", ("effect_conf_folder",), True, "the effect stands"),
    ("conf/", ("effect_conf_folder",), False,
     "the path conf/ is a folder at the tag v0.1.1"),
    ("conf", ("effect_conf_folder",), False,
     "the path conf is a folder at the tag v0.1.1"),
    ("conf/.", ("effect_conf_folder",), False, "no such file at the tag v0.1.1"),
    (".//pyproject.toml", (), False, "no such file at the tag v0.1.1"),
    ("pyproject.toml/", (), False, "no such file at the tag v0.1.1"),
    ("pyproject.toml/.", (), False, "no such file at the tag v0.1.1"),
    ("pyproject.toml//", (), False, "no such file at the tag v0.1.1"),
    ("pyproject.toml/./", (), False, "no such file at the tag v0.1.1"),
    ("./pyproject.toml/", (), False, "no such file at the tag v0.1.1"),
    ("conf//x.toml", ("effect_conf_folder",), False, "no such file at the tag v0.1.1"),
    ("conf/./x.toml", ("effect_conf_folder",), False, "no such file at the tag v0.1.1"),
    ("conf/x.toml/", ("effect_conf_folder",), False, "no such file at the tag v0.1.1"),
    ("conf/x.toml/.", ("effect_conf_folder",), False, "no such file at the tag v0.1.1"),
    (":/pyproject.toml", (), False, "no such file at the tag v0.1.1"),
    ("pyproject.tom*", (), False, "no such file at the tag v0.1.1"),
    (":(glob)pyproject.tom*", (), False, "no such file at the tag v0.1.1"),
    ("PYPROJECT.TOML", (), False, "no such file at the tag v0.1.1"),
    ("pyproject.toml\n", (), False, "no such file at the tag v0.1.1"),
    (" pyproject.toml", (), False, "no such file at the tag v0.1.1"),
    ("pyproject.toml ", (), False, "no such file at the tag v0.1.1"),
    ("conf/*", ("effect_conf_folder",), False, "no such file at the tag v0.1.1"),
    ("conf/x.tom?", ("effect_conf_folder",), False, "no such file at the tag v0.1.1"),
)


@pytest.mark.parametrize("spelling,faults,stands,head",
                         [pytest.param(spelling, faults, stands, head,
                                       id=json.dumps(spelling))
                          for spelling, faults, stands, head
                          in SPELLING_ANSWERS])
def test_feature_effect_path_spelling_answers_as_since(
        tmp_path, monkeypatch, spelling, faults, stands, head):
    """One differential table over `since`'s answers, kept above: the
    effect's file spelled each way answers as `since` answered, the nine
    spellings that name no regular file red where the second pass read
    them (fix-green-judge-request-effect-r2-C2-1, the grammar's (Q1))."""
    line = EFFECT_LINE.replace('file = "pyproject.toml"',
                               "file = " + json.dumps(spelling))
    _house(monkeypatch, tmp_path / "house", line)
    report = judged(tmp_path / "world", **dict.fromkeys(faults, True))
    row = by_name(report)["feature_effect"]
    assert row["ok"] is stands, row["text"]
    assert head in row["text"], row["text"]


def _drop_homepage_from_tag(root) -> None:
    """One more commit whose pyproject.toml holds no urls table, the tag
    moved onto it: the released tree lacks the value, the tag's parent
    holds it (the r2 report's surgery, played in the test's own world)."""
    import subprocess as sp

    def git(*args):
        return sp.run(["git", "-C", str(root), *args], capture_output=True,
                      text=True, check=True).stdout.strip()

    head = git("rev-parse", "HEAD")
    git("checkout", "-q", "--detach", "refs/tags/v0.1.1^{commit}")
    (root / "pyproject.toml").write_text(NO_URLS_PROJECT, encoding="utf-8")
    git("add", "pyproject.toml")
    git("commit", "-q", "-m", "feature: the released tree holds no urls table")
    git("tag", "-f", "v0.1.1")
    git("checkout", "-q", "--detach", head)


@pytest.mark.parametrize("word", ["0.1.1~1", "0.1.1^", None])
def test_feature_effect_tag_name_is_no_revision(tmp_path, monkeypatch, word):
    """The feature cycle's version spelled with revision syntax, or as a
    describe name no tag bears: the released tree holds no urls table and
    its parent holds it -- the judge once resolved the name as a revision
    and read the parent's tree, and the whole report stood OK; the tag's
    reader answers 'does not resolve' (ORCH-1087; red first)."""
    import subprocess as sp

    from vsdd.state import cycles as CY

    run = world(tmp_path / "no-revision")
    root = run / "project"
    _drop_homepage_from_tag(root)
    parent = sp.run(["git", "-C", str(root), "rev-parse",
                     "refs/tags/v0.1.1^{commit}~1"],
                    capture_output=True, text=True, check=True).stdout.strip()
    record = dict(GC._one_feature_cycle(root))
    record["version"] = word or f"0.1.1-1-g{parent[:12]}"
    CY.cycle_write(root, record)
    report = GC.judge(run)
    rows = by_name(report)
    row = rows["feature_effect"]
    assert not row["ok"], row["text"]
    assert f"the release tag v{record['version']} does not resolve" in row["text"]
    assert "the effect stands" not in row["text"]
    assert GC.SCRIPT_SHA256 in row["text"]
    # feature_delta's read is the product cycle's release tag, as on
    # `since` (fix-green-judge-request-effect-r3-C1-1): the revision-spelled
    # feature version is no part of it, and the check passes where the mark
    # read the feature's own tag and failed
    delta = rows["feature_delta"]
    assert delta["ok"], delta["text"]
    assert delta["text"] == "the feature runs in delta scope on '0.1.0'"
    assert "the feature runs in delta scope" in delta["text"]


def test_feature_effect_show_ref_dies_answer_unresolved(tmp_path, monkeypatch):
    """show-ref --verify dying for a name that yields no usable ref --
    exit 128, 'not a valid ref' or 'bad ref' -- answers 'does not resolve',
    as the read by revision answered: the exit code decides, never a word
    git printed, and the peel's every otherwise-exit stays named (ORCH-1087;
    the bound's alternates cells)."""
    import subprocess as sp

    run = world(tmp_path / "show-ref-bad")
    real = sp.run

    def bad(argv, **kw):
        if "show-ref" in argv:
            return sp.CompletedProcess(
                argv, 128, stdout=b"",
                stderr=b"fatal: git show-ref: bad ref refs/tags/v0.1.1\n")
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", bad)
    text = by_name(GC.judge(run))["feature_effect"]["text"]
    assert "the release tag v0.1.1 does not resolve" in text
    assert "failed (exit 128)" not in text


def test_feature_delta_tag_name_is_no_revision(tmp_path, monkeypatch):
    """The tag format spelled with revision syntax: the release tag of
    either check is no ref's exact name. feature_effect reads the feature
    cycle's tag and answers 'does not resolve'; feature_delta's read is
    the product cycle's version through the same format
    (fix-green-judge-request-effect-r3-C1-1), so its tag is no ref's exact
    name either, and the check answers 'does not resolve' where `since`'s
    read by revision resolved the name and failed on the baseline
    (ORCH-1087)."""
    from tests.unit._repo import set_keys

    run = world(tmp_path / "format")
    root = run / "project"
    _drop_homepage_from_tag(root)
    set_keys(root, "release", tag_format="v{version}~1")
    rows = by_name(GC.judge(run))
    effect, delta = rows["feature_effect"], rows["feature_delta"]
    assert not effect["ok"], effect["text"]
    assert "the release tag v0.1.1~1 does not resolve" in effect["text"]
    assert not delta["ok"], delta["text"]
    assert "the release tag v0.1.0~1 does not resolve" in delta["text"]


def test_version_words_are_said_through_one_helper(tmp_path):
    """ORCH-1424: a tag, a version and a baseline are said through one
    helper of the greenfield judge's own (as the brownfield judge's
    ::_spoken since co-final-product-231): every character that cannot be
    printed stands in repr's marked form, a word past the bound is cut
    with its length said, and the check's sentence stays one line. A
    cycle whose version holds a line feed, an escape sequence and three
    hundred characters is red first through the judge -- the product's
    version in feature_delta's sentence, the feature's in feature_effect's
    -- and a baseline of the same word in feature_delta's baseline
    sentence; each world is played twice and both plays answer the same
    lines. The marked forms are held LITERALLY, never through GC._spoken
    (the round's confirm: a test that computes its expectation through the
    helper stays green under a helper with no cut at all), the raw escape
    and the whole word stand nowhere in a sentence, and every sentence
    that names the tag goes through the helper: the tag's reader's child
    names and failures (a NUL in the version walks out of the argv as a
    ValueError whose sentence would hold the raw word), ::_at_tag's words,
    and a resolvable tag past the cut."""
    from vsdd.state import cycles as CY

    word = "0.1.0\n\x1b" + "w" * 300
    # the marked forms, held literally: repr marks the line feed and the
    # escape, the cut is 96 characters and the mark says the word's whole
    # length -- 308 for the tag ('v' before the version), 307 for the
    # version and the baseline themselves
    tag_marked = "v0.1.0\\n\\x1b" + "w" * 88 + " [... 308 characters]"
    version_marked = "0.1.0\\n\\x1b" + "w" * 89 + " [... 307 characters]"

    run = world(tmp_path / "versions")
    root = run / "project"
    product = dict(GC._product_cycle(root))
    product["version"] = word
    CY.cycle_write(root, product)
    feature = dict(GC._one_feature_cycle(root))
    feature["version"] = word
    CY.cycle_write(root, feature)
    for _play in range(2):
        rows = by_name(GC.judge(run))
        delta, effect = rows["feature_delta"], rows["feature_effect"]
        assert not delta["ok"], delta["text"]
        assert f"the release tag {tag_marked} does not resolve" \
            in delta["text"], delta["text"]
        assert "\n" not in delta["text"], delta["text"]
        assert "\x1b" not in delta["text"], delta["text"]
        assert word not in delta["text"], delta["text"]
        assert not effect["ok"], effect["text"]
        assert f"the release tag {tag_marked} does not resolve, so the value" \
            in effect["text"], effect["text"]
        assert "\n" not in effect["text"], effect["text"]
        assert "\x1b" not in effect["text"], effect["text"]
        assert word not in effect["text"], effect["text"]

    run = world(tmp_path / "baseline")
    root = run / "project"
    feature = dict(GC._one_feature_cycle(root))
    feature["baseline"] = word
    CY.cycle_write(root, feature)
    for _play in range(2):
        rows = by_name(GC.judge(run))
        delta = rows["feature_delta"]
        assert not delta["ok"], delta["text"]
        assert f"the baseline {version_marked} is neither 0.1.0 nor v0.1.0" \
            in delta["text"], delta["text"]
        assert "\n" not in delta["text"], delta["text"]
        assert "\x1b" not in delta["text"], delta["text"]
        assert word not in delta["text"], delta["text"]

    # a product version that holds a NUL byte: the show-ref child does not
    # run, and the child's own sentence names the tag through the helper --
    # a raw NUL or a raw line feed there would break the check's one line
    run = world(tmp_path / "nul-version")
    root = run / "project"
    product = dict(GC._product_cycle(root))
    product["version"] = "0.1.0\x00\nx"
    CY.cycle_write(root, product)
    for _play in range(2):
        delta = by_name(GC.judge(run))["feature_delta"]
        assert not delta["ok"], delta["text"]
        assert "git show-ref for the tag v0.1.0\\x00\\nx does not run" \
            in delta["text"], delta["text"]
        assert "\n" not in delta["text"], delta["text"]
        assert "\x00" not in delta["text"], delta["text"]

    # a resolvable feature tag of 247 characters: the effect check's
    # sentence says it cut, with its length said, never whole
    import subprocess as sp

    from tests.unit._repo import set_keys

    run = world(tmp_path / "long-tag")
    root = run / "project"
    _drop_homepage_from_tag(root)
    set_keys(root, "release", tag_format="v{version}-" + "x" * 240)
    longtag = "v0.1.1-" + "x" * 240
    sp.run(["git", "-C", str(root), "tag", longtag, "refs/tags/v0.1.1"],
           capture_output=True, text=True, check=True)
    for _play in range(2):
        effect = by_name(GC.judge(run))["feature_effect"]
        assert not effect["ok"], effect["text"]
        assert "at the tag v0.1.1-" + "x" * 89 + " [... 247 characters]" \
            in effect["text"], effect["text"]
        assert longtag not in effect["text"], effect["text"]

    # a long product tag that resolves, with a baseline that differs from
    # the version and the tag: the baseline sentence's words are cut
    run = world(tmp_path / "long-baseline")
    root = run / "project"
    longword = "0.1.0" + "y" * 240
    product = dict(GC._product_cycle(root))
    product["version"] = longword
    CY.cycle_write(root, product)
    feature = dict(GC._one_feature_cycle(root))
    feature["baseline"] = "0.1.0-rel"
    CY.cycle_write(root, feature)
    sp.run(["git", "-C", str(root), "tag", "v" + longword, "HEAD"],
           capture_output=True, text=True, check=True)
    for _play in range(2):
        delta = by_name(GC.judge(run))["feature_delta"]
        assert not delta["ok"], delta["text"]
        assert ("the baseline 0.1.0-rel is neither 0.1.0" + "y" * 91
                + " [... 245 characters] nor v0.1.0" + "y" * 90
                + " [... 246 characters]") in delta["text"], delta["text"]
        assert longword not in delta["text"], delta["text"]
        assert ("v" + longword) not in delta["text"], delta["text"]

    # a product version whose release tag resolves under its long name,
    # the feature baselined on the version and, again, on the tag itself:
    # feature_delta is ok and its passing sentence says the baseline cut
    # with its length said, the stored sentence's own form kept byte for
    # byte (ORCH-1424, the second confirmer's (1)); the marked forms are
    # held literally
    def baseline_world(name, baseline):
        run_delta = world(tmp_path / name)
        root_delta = run_delta / "project"
        product = dict(GC._product_cycle(root_delta))
        product["version"] = longword
        CY.cycle_write(root_delta, product)
        feature = dict(GC._one_feature_cycle(root_delta))
        feature["baseline"] = baseline
        CY.cycle_write(root_delta, feature)
        sp.run(["git", "-C", str(root_delta), "tag", "v" + longword,
                "refs/tags/v0.1.0"], capture_output=True, text=True,
               check=True)
        return run_delta

    for name, baseline, expected in (
        ("delta-baseline-longword", longword,
         "the feature runs in delta scope on '0.1.0" + "y" * 91
         + " [... 245 characters]'"),
        ("delta-baseline-longword-tag", "v" + longword,
         "the feature runs in delta scope on 'v0.1.0" + "y" * 90
         + " [... 246 characters]'"),
    ):
        run_delta = baseline_world(name, baseline)
        for _play in range(2):
            delta = by_name(GC.judge(run_delta))["feature_delta"]
            assert delta["ok"], delta["text"]
            assert delta["text"] == expected, delta["text"]
            assert longword not in delta["text"], delta["text"]
            assert ("v" + longword) not in delta["text"], delta["text"]


def test_feature_effect_tag_reader_controls(tmp_path, monkeypatch):
    """The tag reader's answers where the tag's name is a ref's exact name:
    an annotated tag and a tag of a tag read where the tree holds the
    effect; a packed ref of the tag with a loose ref of the same name over
    it reads the loose one; a tag that names a tree answers 'does not
    resolve', as the read by revision did (ORCH-1087)."""
    import subprocess as sp

    def git(root, *args, check=True):
        answer = sp.run(["git", "-C", str(root), *args], capture_output=True,
                        text=True, check=check)
        return answer.stdout.strip()

    run = world(tmp_path / "annotated")
    root = run / "project"
    commit = git(root, "rev-parse", "v0.1.1^{commit}")
    git(root, "tag", "-f", "-a", "-m", "annotated", "v0.1.1", commit)
    row = by_name(GC.judge(run))["feature_effect"]
    assert row["ok"], row["text"]
    assert "the effect stands" in row["text"]

    run = world(tmp_path / "tag-of-tag")
    root = run / "project"
    commit = git(root, "rev-parse", "v0.1.1^{commit}")
    git(root, "tag", "-f", "-a", "-m", "inner", "inner-tag", commit)
    inner = git(root, "rev-parse", "inner-tag")
    git(root, "update-ref", "refs/tags/v0.1.1", inner)
    row = by_name(GC.judge(run))["feature_effect"]
    assert row["ok"], row["text"]
    assert "the effect stands" in row["text"]

    run = world(tmp_path / "packed-loose")
    root = run / "project"
    parent = git(root, "rev-parse", "v0.1.1^{commit}~1")
    git(root, "pack-refs", "--all")
    gitdir = Path(git(root, "rev-parse", "--absolute-git-dir"))
    gitdir.joinpath("refs", "tags").mkdir(parents=True, exist_ok=True)
    gitdir.joinpath("refs", "tags", "v0.1.1").write_text(parent + "\n",
                                                         encoding="utf-8")
    row = by_name(GC.judge(run))["feature_effect"]
    assert not row["ok"], row["text"]
    assert "the release tag v0.1.1 does not resolve" not in row["text"]

    run = world(tmp_path / "tree-tag")
    root = run / "project"
    tree = git(root, "rev-parse", "v0.1.1^{tree}")
    git(root, "update-ref", "refs/tags/v0.1.1", tree)
    row = by_name(GC.judge(run))["feature_effect"]
    assert not row["ok"], row["text"]
    assert "the release tag v0.1.1 does not resolve" in row["text"]


def test_git_children_carry_none_of_the_dropped_variables(tmp_path, monkeypatch):
    """Every child of `_git_child` runs without the caller's eight
    repository-choosing git variables, each set here after the world was
    built, GIT_REPLACE_REF_BASE with its trailing slash: the environment
    of the judge's reads holds none of the eight
    (fix-green-judge-request-effect-r2-C2-2; the ruling's (Q4))."""
    import subprocess as sp

    run = world(tmp_path / "all-eight")
    # the eight names stand here literally, not read from the judge's
    # constant: the break row FER45 narrows that constant, and a test that
    # set only what the narrowed constant names would hold itself
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR",
                 "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                 "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE",
                 "GIT_REPLACE_REF_BASE"):
        monkeypatch.setenv(name, "refs/other-replace/"
                           if name == "GIT_REPLACE_REF_BASE"
                           else str(tmp_path / f"env-{name.lower()}"))
    real = sp.run
    reads, others = [], []

    def spy(argv, **kw):
        if Path(str(argv[0])).name == "git":
            if any(word in argv for word in ("show-ref", "rev-parse",
                                             "ls-tree", "cat-file",
                                             "rev-list", "show")):
                reads.append((tuple(argv), kw.get("env")))
            elif "status" in argv:
                others.append(tuple(argv))
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", spy)
    report = GC.judge(run)
    assert report["ok"], report
    kinds = {word for word in ("show-ref", "rev-parse", "ls-tree",
                               "cat-file", "rev-list", "show")
             if any(word in argv for argv, _ in reads)}
    assert kinds == {"show-ref", "rev-parse", "ls-tree", "cat-file",
                     "rev-list", "show"}
    assert others, "the product's own git child was not seen"
    for argv, env in reads:
        assert env is not None, argv
        held = ({name for name in
                 ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR",
                  "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                  "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE",
                  "GIT_REPLACE_REF_BASE")} & set(env))
        assert not held, f"{' '.join(argv)} holds {sorted(held)}"


def test_replace_ref_base_drop_is_the_only_guard(tmp_path, monkeypatch):
    """The drop of GIT_REPLACE_REF_BASE is the only guard of config_by_code,
    which reads with replace refs honoured: replacements parked where the
    variable names stand behind the drop, and the check reads its own
    object (fix-green-judge-request-effect-r2-C2-2, the ruling's (Q4);
    under the leak it reads the replacement). feature_delta's assertion
    below is a named control and holds no part of the drop: since the tag's
    reader every child of the delta's read runs with replace refs set
    aside, and no replacement the test parks can reach it
    (fix-green-judge-request-effect-r3-C1-2)."""
    import subprocess as sp

    run = world(tmp_path / "base-guard")
    junk = tmp_path / "junk.bin"
    junk.write_bytes(b"a blob is no commit\n")

    def git(root, *args):
        return sp.run(["git", "-C", str(root), *args], capture_output=True,
                      text=True, check=True).stdout.strip()

    project = run / "project"
    blob = git(project, "hash-object", "-w", str(junk))
    git(project, "update-ref",
        "refs/other-replace/" + git(project, "rev-parse", "v0.1.0"), blob)
    state = project / ".factory"
    git(state, "update-ref",
        "refs/other-replace/" + git(state, "rev-list", "--max-parents=0",
                                    "HEAD"), blob)
    monkeypatch.setenv("GIT_REPLACE_REF_BASE", "refs/other-replace/")
    rows = by_name(GC.judge(run))
    assert rows["config_by_code"]["ok"], rows["config_by_code"]["text"]
    # a named control, no holder of the drop: the delta's read sets replace
    # refs aside on every child of the tag's reader (r3-C1-2)
    assert rows["feature_delta"]["ok"], rows["feature_delta"]["text"]
    assert rows["feature_delta"]["text"] == "the feature runs in delta scope on '0.1.0'"


# --------------------------------------------------------------------------
# The third pass's second pass: feature_delta reads the product cycle's tag
# again, as on `since` (fix-green-judge-request-effect-r3-C1-1), the tag
# reader's otherwise-exits name no blank value (ORCH-1087's (a)) and every
# guard of the reader is held by a test (ORCH-1087's (b)).


def test_feature_delta_reads_the_product_cycles_tag(tmp_path, monkeypatch):
    """feature_delta's read is the product cycle's release tag, as on
    `since` (fix-green-judge-request-effect-r3-C1-1): the tag deleted
    answers 'does not resolve' where the mark read the feature's own tag;
    a tag whose object is a tree answers 'does not resolve', which the
    peel asks; the feature cycle's own tag is no part of the baseline's
    acceptance, and the baseline sentence is `since`'s, word for word."""
    import subprocess as sp

    def git(root, *args):
        return sp.run(["git", "-C", str(root), *args], capture_output=True,
                      text=True, check=True).stdout.strip()

    run = world(tmp_path / "delta-no-tag")
    git(run / "project", "tag", "-d", "v0.1.0")
    row = by_name(GC.judge(run))["feature_delta"]
    assert not row["ok"], row["text"]
    assert "the release tag v0.1.0 does not resolve" in row["text"]

    run = world(tmp_path / "delta-tree-tag")
    root = run / "project"
    tree = git(root, "rev-parse", "v0.1.0^{tree}")
    git(root, "update-ref", "refs/tags/v0.1.0", tree)
    row = by_name(GC.judge(run))["feature_delta"]
    assert not row["ok"], row["text"]
    assert "the release tag v0.1.0 does not resolve" in row["text"]

    run = world(tmp_path / "delta-feature-baseline", baseline="v0.1.1")
    row = by_name(GC.judge(run))["feature_delta"]
    assert not row["ok"], row["text"]
    assert "the baseline v0.1.1 is neither 0.1.0 nor v0.1.0" in row["text"]

    run = world(tmp_path / "delta-format-baseline", tag_format=True,
                baseline="v0.1.0")
    row = by_name(GC.judge(run))["feature_delta"]
    assert not row["ok"], row["text"]
    assert "the baseline v0.1.0 is neither 0.1.0 nor rel-0.1.0" in row["text"]


def test_feature_delta_reads_the_tag_as_an_exact_ref(tmp_path, monkeypatch):
    """The reader's show-ref asks the tag by --verify, an exact ref path:
    with the tag deleted and a branch whose full name ends in the tag's
    name standing beside the empty tags namespace, the read answers 'does
    not resolve' and no child failed (ORCH-1087, the guard of the
    standing's --verify)."""
    import subprocess as sp

    def git(root, *args):
        return sp.run(["git", "-C", str(root), *args], capture_output=True,
                      text=True, check=True).stdout.strip()

    run = world(tmp_path / "exact-ref")
    root = run / "project"
    git(root, "tag", "-d", "v0.1.0")
    git(root, "branch", "refs/tags/v0.1.0", "HEAD")
    row = by_name(GC.judge(run))["feature_delta"]
    assert not row["ok"], row["text"]
    assert "the release tag v0.1.0 does not resolve" in row["text"]
    assert "failed (exit" not in row["text"]


def test_feature_delta_hash_reads_one_exact_value(tmp_path, monkeypatch):
    """The hash's show-ref asks --verify too: a branch whose full name ends
    in the tag's name stands beside the tag, and the read answers once,
    with the tag's own value (ORCH-1087, the guard of the hash's
    --verify)."""
    import subprocess as sp

    def git(root, *args):
        return sp.run(["git", "-C", str(root), *args], capture_output=True,
                      text=True, check=True).stdout.strip()

    run = world(tmp_path / "hash-exact-ref")
    root = run / "project"
    git(root, "branch", "refs/tags/v0.1.0", "v0.1.0")
    row = by_name(GC.judge(run))["feature_delta"]
    assert row["ok"], row["text"]
    assert row["text"] == "the feature runs in delta scope on '0.1.0'"


def _stub_out(argv, rc, stdout, stderr, **kw):
    """A CompletedProcess in the mode the caller asked: the judge's reads
    take bytes, the product's own text calls take str -- a stub that
    answers bytes to a text call breaks the caller, not the judge."""
    import subprocess as sp

    if kw.get("text") or kw.get("encoding"):
        return sp.CompletedProcess(
            argv, rc,
            stdout=stdout.decode("utf-8", "replace"),
            stderr=stderr.decode("utf-8", "replace"))
    return sp.CompletedProcess(argv, rc, stdout=stdout, stderr=stderr)


def _reader_child(argv):
    """True when the argv is the tag reader's own child: every child of
    `_tag_commit` runs `--no-replace-objects`, which the product's own git
    calls never carry -- a stub of the reader leaves every other git call
    of the test alone."""
    return "--no-replace-objects" in argv and "show-ref" in argv


def test_feature_delta_otherwise_exits_name_no_value(tmp_path, monkeypatch):
    """feature_delta reads with no value and no table of its own, and its
    otherwise-exits name the child, its exit and what git printed alone:
    'unread' and 'None' stand in no sentence of its reads (ORCH-1087's
    (a), ORCH-1007's rule; the standing's exit 2 and the hash's exit 0
    with a hash that is not forty hex)."""
    import subprocess as sp

    run = world(tmp_path / "delta-exit-two")
    real = sp.run

    def two(argv, **kw):
        if _reader_child(argv):
            return _stub_out(argv, 2, b"", b"fatal: stub two", **kw)
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", two)
    text = by_name(GC.judge(run))["feature_delta"]["text"]
    assert "git show-ref for the tag v0.1.0 failed (exit 2)" in text
    assert "unread" not in text
    assert "None" not in text

    run = world(tmp_path / "delta-short-hash")

    def shorthash(argv, **kw):
        if _reader_child(argv) and "--hash" in argv:
            return _stub_out(argv, 0, b"deadbeef\n", b"", **kw)
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", shorthash)
    text = by_name(GC.judge(run))["feature_delta"]["text"]
    assert "git show-ref for the tag v0.1.0 failed (exit 0)" in text
    assert "unread" not in text
    assert "None" not in text


def test_feature_delta_hash_die_answers_unresolved(tmp_path, monkeypatch):
    """The hash's show-ref dying (exit 128, a ref whose object cannot be
    read) after a standing of 0 answers 'does not resolve', as the read by
    revision answered: the exit code decides, never a word git printed
    (ORCH-1087, the guard of the hash's exit-128 branch). The hash's every
    exit but 0 and 128 is named, hash or no hash on its stdout: an exit 2
    with a forty-hex hash ready fails the check with the child named
    (ORCH-1087, the guard of the hash's exit test)."""
    import subprocess as sp

    run = world(tmp_path / "delta-hash-die")
    real = sp.run

    def die128(argv, **kw):
        if _reader_child(argv) and "--hash" in argv:
            return _stub_out(
                argv, 128, b"",
                b"fatal: git show-ref: bad ref refs/tags/v0.1.0\n", **kw)
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", die128)
    text = by_name(GC.judge(run))["feature_delta"]["text"]
    assert "the release tag v0.1.0 does not resolve" in text
    assert "failed (exit" not in text

    run = world(tmp_path / "delta-hash-exit-two")
    root = run / "project"
    commit = sp.run(["git", "-C", str(root), "rev-parse", "v0.1.0^{commit}"],
                    capture_output=True, text=True, check=True).stdout

    def exittwo(argv, **kw):
        if _reader_child(argv) and "--hash" in argv:
            return _stub_out(argv, 2, commit.encode(), b"fatal: stub two",
                             **kw)
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", exittwo)
    text = by_name(GC.judge(run))["feature_delta"]["text"]
    assert "git show-ref for the tag v0.1.0 failed (exit 2)" in text
    assert "does not resolve" not in text


def test_feature_delta_standing_otherwise_exit_is_named(tmp_path, monkeypatch):
    """The standing's every exit but 1 and 128 is named: a show-ref that
    exits 2 with a hash ready behind it fails the check with the child
    named, and does not pass for a standing (ORCH-1087, the guard of the
    standing's otherwise-exit)."""
    import subprocess as sp

    run = world(tmp_path / "delta-standing-two")
    real = sp.run

    def two(argv, **kw):
        if _reader_child(argv) and "--hash" not in argv:
            return _stub_out(argv, 2, b"", b"fatal: stub two", **kw)
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", two)
    text = by_name(GC.judge(run))["feature_delta"]["text"]
    assert "git show-ref for the tag v0.1.0 failed (exit 2)" in text
    assert "does not resolve" not in text


def test_tag_reader_peel_hands_the_hex_alone(tmp_path, monkeypatch):
    """After the hash no name is handed to git again: every peel of the
    tag's reader carries the forty hex and the peel, and no 'refs/'
    (ORCH-1087)."""
    import subprocess as sp

    run = world(tmp_path / "peel-argv")
    real = sp.run
    peels = []

    def spy(argv, **kw):
        if "rev-parse" in argv:
            peels.append(list(argv))
        return real(argv, **kw)

    monkeypatch.setattr(sp, "run", spy)
    report = GC.judge(run)
    assert report["ok"], report
    assert peels, "the peel was not seen"
    for argv in peels:
        assert "--no-replace-objects" in argv, argv
        arg = argv[-1]
        assert arg.endswith("^{commit}"), argv
        head = arg[:-len("^{commit}")]
        assert len(head) == 40, argv
        assert all(one in "0123456789abcdef" for one in head), argv
        assert "refs/" not in arg, argv


# --------------------------------------------------------------------------
# The report's repair of fix-green-judge-request-effect-r3-C2-1 (tests
# alone): the delta's read follows no replacement ref, in both directions.


def test_feature_delta_follows_no_replacement_ref(tmp_path):
    """The orchestrating session's ruling of 14:53 on 2026-12-07: the judge
    reads the released tree as the objects themselves hold it and follows
    no replacement ref (fix-green-judge-request-effect-r3-C2-1), held here
    in both directions on feature_delta's read of the product cycle's tag.
    (1) The tag's own object is a commit and a replacement shows its tree
    in its place: the tag resolves and the check passes, where the read by
    revision answered 'does not resolve'. (2) THE MIRROR: the tag's own
    object is a tag object that names a tree, and a replacement shows one
    that names the commit: the tag does not resolve, where a read that
    follows the replacement passes."""
    import subprocess as sp

    def git(root, *args):
        return sp.run(["git", "-C", str(root), *args], capture_output=True,
                      text=True, check=True).stdout.strip()

    run = world(tmp_path / "delta-replaced-commit")
    root = run / "project"
    commit = git(root, "rev-parse", "refs/tags/v0.1.0^{commit}")
    git(root, "replace", "-f", commit, git(root, "rev-parse", commit + "^{tree}"))
    row = by_name(GC.judge(run))["feature_delta"]
    assert row["ok"], row["text"]

    run = world(tmp_path / "delta-replaced-tag-object")
    root = run / "project"
    commit = git(root, "rev-parse", "refs/tags/v0.1.0^{commit}")
    git(root, "tag", "-f", "-a", "-m", "names the commit", "r3-other", commit)
    other = git(root, "rev-parse", "refs/tags/r3-other")
    git(root, "tag", "-f", "-a", "-m", "names a tree", "v0.1.0",
        git(root, "rev-parse", commit + "^{tree}"))
    git(root, "replace", git(root, "rev-parse", "refs/tags/v0.1.0"), other)
    # the world's own control: git, asked with replacement honoured, peels
    # the tag to the commit, so a read that follows the replacement passes
    assert git(root, "rev-parse", "refs/tags/v0.1.0^{commit}") == commit
    row = by_name(GC.judge(run))["feature_delta"]
    assert not row["ok"], row["text"]
    assert "the release tag v0.1.0 does not resolve" in row["text"]


def test_formatted_version_words_stand_said_or_in_argv():
    """ORCH-1424 (r2, the second confirmer's guarantee in place of chosen
    cases): every formatted `tag`, `version` or `baseline` of the
    greenfield judge's own text -- as the name itself or wrapped in any
    expression of a formatted value, {str(tag)} and {tag.strip()} alike --
    has a ::_spoken call on the path between the name and the formatted
    value, directly or through the one composing helper ::_at_tag, whose
    own sentence says the word through ::_spoken, or its formatted string
    stands in a list literal whose first element is the constant 'git'
    (an argv). The walk is held by name: it is not empty, it finds the
    argv f'refs/tags/{tag}', and it finds at least one ::_spoken
    argument."""
    import ast

    tree = ast.parse(Path(GC.__file__).read_text(encoding="utf-8"))
    parents = {child: node for node in ast.walk(tree)
               for child in ast.iter_child_nodes(node)}
    words = {"tag", "version", "baseline"}
    helpers = {"_spoken", "_at_tag"}
    spoken_arguments = 0
    argv_members = 0
    strangers = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Name) and node.id in words):
            continue
        # the path between the name and the formatted value that holds it,
        # empty when the name stands in no formatted value at all: a name
        # of the judge's own code
        path = []
        walker = parents.get(node)
        while walker is not None and not isinstance(walker, ast.FormattedValue):
            path.append(walker)
            walker = parents.get(walker)
        if walker is None:
            continue
        if any(isinstance(one, ast.Call)
               and isinstance(one.func, ast.Name)
               and one.func.id in helpers for one in path):
            spoken_arguments += 1
            continue
        joined = parents.get(walker)
        site = parents.get(joined) if isinstance(joined, ast.JoinedStr) else None
        if (isinstance(site, ast.List) and site.elts
                and isinstance(site.elts[0], ast.Constant)
                and site.elts[0].value == "git"):
            argv_members += 1
            continue
        strangers.append(f"{node.id} at line {node.lineno}")
    assert not strangers, strangers
    assert spoken_arguments >= 1, "the walk found no ::_spoken argument"
    assert argv_members >= 1, "the walk found no git argv member"
    found = any(
        isinstance(one, ast.List) and one.elts
        and isinstance(one.elts[0], ast.Constant)
        and one.elts[0].value == "git"
        and any(
            isinstance(elt, ast.JoinedStr) and any(
                isinstance(part, ast.Constant)
                and "refs/tags/" in str(part.value)
                for part in elt.values)
            for elt in one.elts)
        for one in ast.walk(tree))
    assert found, "the argv f'refs/tags/{tag}' was not found"
