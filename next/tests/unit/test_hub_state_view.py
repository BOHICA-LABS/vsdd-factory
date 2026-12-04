"""The hub's configuration view (plan widen/wave-4/hub-state.md 3.1; the
``v`` rows of section 7): D2 by hand, the names and paths, the tie of
``OVERRIDES`` to the loader's, ``repo_of_tree`` and the subject grammar."""

from __future__ import annotations

import pytest

from vsdd.config import loads
from vsdd.hub import (
    HubError,
    NAME_RE,
    OVERRIDES,
    is_hub,
    member_dir,
    names,
    repo_of_tree,
    split_subject,
    unit_subject,
    view,
)


def _config() -> object:
    return loads(
        'schema = 1\n[project]\nname = "h"\nlayout = "hub"\n'
        '[branches]\nintegration = "trunk"\n\n'
        "[[repo]]\nname = \"api\"\npath = \"repos/api\"\nurl = \"http://x\"\n"
        '[repo.commands]\ntest = "make t"\n\n'
        "[[repo]]\nname = \"web\"\npath = \"repos/web\"\nurl = \"http://y\"\n\n"
        '[commands]\nlint = "make lint"\n'
    )


def test_v_view():
    cfg = _config()
    assert is_hub(cfg)
    assert names(cfg) == ("api", "web")
    one = view(cfg, "api")
    data = one.data
    # D2: the layout reads single and no entry stands in the view
    assert data["project"]["layout"] == "single"
    assert "repo" not in data
    # the override replaces the section whole: the entry's test key stands,
    # the top level's lint does not survive it — the loader's own defaults
    # refill the rest empty (D2, WR-hub-state-13's fixture)
    assert data["commands"]["test"] == "make t"
    assert data["commands"]["lint"] == ""
    # a section the entry does not override keeps the top level's
    assert data["branches"]["integration"] == "trunk"
    # a member with no override table at all sees the top level's whole
    two = view(cfg, "web")
    assert two.data["commands"]["lint"] == "make lint"
    assert two.data["commands"]["test"] == ""


def test_v_overrides_tie():
    """OVERRIDES is the loader's five, tied (one home: the loader's)."""
    from vsdd.config import _REPO_OVERRIDES

    assert OVERRIDES == _REPO_OVERRIDES


def test_v_examples():
    # names: 40 characters fit, 41 do not; the grammar is lowercase
    assert NAME_RE.fullmatch("a" * 40)
    assert not NAME_RE.fullmatch("a" * 41)
    for bad in ("A b", "é", "*", "", "-x"):
        with pytest.raises(HubError) as excinfo:
            member_dir_path_with_name(bad)
        assert excinfo.value.code == "bad_name"
    # paths: relative inside the root only
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "repos/api").mkdir(parents=True)
        entry = {"name": "api", "path": "repos/api"}
        assert member_dir(root, entry) == (root / "repos/api").resolve()
        for path in ("../x", "/etc", "a/../../b", ".factory/x"):
            with pytest.raises(HubError) as excinfo:
                member_dir(root, {"name": "api", "path": path})
            assert excinfo.value.code == "bad_path"


def member_dir_path_with_name(name: str) -> None:
    from vsdd.hub import check_name

    check_name(name)


def test_v_tree():
    import tempfile
    from pathlib import Path

    cfg = _config()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "repos/api/src").mkdir(parents=True)
        (root / "docs").mkdir()
        assert repo_of_tree(root, cfg, root / "repos/api/src/x.py") == "api"
        assert repo_of_tree(root, cfg, root / "docs/a.md") == ""
        assert repo_of_tree(root, cfg, root) == ""
        # a tree outside the root names no entry
        import tempfile as _tf

        with _tf.TemporaryDirectory() as other:
            with pytest.raises(HubError):
                repo_of_tree(root, cfg, Path(other))

        # an entry whose path is not usable is skipped, so the good entries
        # beside it keep classing their trees (WR-hub-state-7): path_class
        # and the hooks' paths rule work with a bad entry in the list. The
        # break: the skip dropped, repo_of_tree raises for the bad entry.
        from vsdd.config import loads as load_text
        from vsdd.project import path_class

        text = (
            'schema = 1\n[project]\nname = "h"\nlayout = "hub"\n'
            '[[repo]]\nname = "bad"\npath = ".."\nurl = "http://x"\n'
            '[[repo]]\nname = "api"\npath = "repos/api"\nurl = "http://y"\n'
            '[paths]\ndocs = ["**/*.md"]\n'
        )
        with_top = load_text(text)
        with_bad = load_text(text)
        assert repo_of_tree(root, with_bad, root / "repos/api/src/x.py") == "api"
        # the hub's own file classes from the top level's configuration, the
        # member's file from the member's view, the bad entry beside them
        (root / "notes").mkdir(exist_ok=True)
        (root / "notes" / "hub.md").write_text("hub\n", encoding="utf-8")
        (root / "repos/api" / "readme.md").write_text("api\n", encoding="utf-8")
        assert path_class(root / "notes" / "hub.md", root=root,
                          config=with_top) == "docs"
        member_cfg = view(with_top, "api")
        assert path_class(root / "repos/api/readme.md", root=root,
                          config=member_cfg) == "docs"
        # and the hub's own tree reads as the hub's, the bad entry beside it
        assert repo_of_tree(root, with_bad, root / "notes" / "hub.md") == ""


def test_v_subjects():
    assert unit_subject("W-01", "api") == "W-01.api"
    assert split_subject("W-01.api") == ("W-01", "api")
    assert split_subject("W-01") == ("W-01", "")
    assert split_subject("S-1.01") == ("S-1.01", "")
    assert split_subject("") == ("", "")
