"""The round co-final-product-128, ORCH-711: a hub's configuration refused
a duplicate repo NAME but took a second ``[[repo]]`` entry that names one
path, and every measure of the hub then counted that repository once per
entry (the play's cell h-twice: a twin ``api2`` copied from ``api`` names
``repos/api``; ``vsdd gate spec --json --only flags`` named the members
api, web, api2 and answered the flag choice twice on one head, exit 0).

The loader now refuses the second entry, the sentence of the duplicate
name's refusal and its exit: ``[[repo]][<n>]: the path <p> is the member
<name>'s``. Two spellings of one path are one path as
``vsdd.hub.member_dir`` reads them: measured on the base 930f7645, the
spellings ``./repos/api``, ``repos/api/`` and ``repos//api`` against the
member's ``repos/api`` all loaded as three members, and on this tree each
is refused. The loader reads no disk — ``posixpath.normpath`` folds the
spelling, ``member_dir``'s ``resolve`` reads one — so a path that is
another's ONLY through a symbolic link on disk is not asked by the loader,
and that behaviour is pinned here. A member's path does not take the
leading ``./`` reading co-final-product-71 gave the ``[paths]`` values (the
loaded entry keeps ``./repos/api`` as written); the singleton control below
pins that too, and nothing of it was changed.

The break rows of this round live beside this file, in
``co_final_product_128_breaks.json``.
"""

from __future__ import annotations

import tomllib

import pytest

from tests.unit._repo import _dump
from tests.unit.flags_plan_project import decision_record, proposal
from tests.unit.hub_project import admitted_story, caller, make_hub, vsdd

RUNBOOK = "CLAUDE.md"

#: The twin's path, by the spelling measured against the member's
#: ``repos/api``: the sentence of the refusal names the second entry's own
#: spelling, and the refusal itself is one per spelling.
SPELLINGS = ("repos/api", "./repos/api", "repos/api/", "repos//api")


def _twin_named(hub, spelling: str | None) -> str:
    """Append the twin ``api2`` of the ``api`` entry, its path ``spelling``
    (or the member's own when ``None``), and answer where the file is."""
    path = hub / ".factory" / "factory.toml"
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    twin = dict(next(e for e in data["repo"] if e["name"] == "api"))
    twin["name"] = "api2"
    if spelling is not None:
        twin["path"] = spelling
    data["repo"].append(twin)
    path.write_text("\n".join(_dump(data)) + "\n", encoding="utf-8")
    return str(path)


def _path_of_api_rewritten(hub, spelling: str) -> None:
    """Rewrite the member ``api``'s own path to ``spelling`` — the
    singleton control, no twin at all."""
    path = hub / ".factory" / "factory.toml"
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    for entry in data["repo"]:
        if entry["name"] == "api":
            entry["path"] = spelling
    path.write_text("\n".join(_dump(data)) + "\n", encoding="utf-8")


@pytest.mark.parametrize("spelling", SPELLINGS)
def test_a_second_entry_that_names_one_path_is_refused(tmp_path, spelling):
    """ORCH-711: one path, one member — the loader refuses a second
    ``[[repo]]`` entry whose path is another's, however the second spells
    it: ``./repos/api``, ``repos/api/`` and ``repos//api`` are the member
    ``repos/api``'s one path as ``member_dir`` folds it against the hub
    root. Measured on the base 930f7645 all four spellings loaded as three
    members. The path that is another's only through a symbolic link on
    disk is another test's (the loader reads no disk)."""
    from vsdd.config import ConfigError, load

    hub = make_hub(tmp_path / f"twin-{spelling.replace('/', '_')}")
    factory = _twin_named(hub, spelling)
    with pytest.raises(ConfigError) as exc:
        load(factory)
    assert str(exc.value) == (
        f"[[repo]][2]: the path {spelling} is the member api's"
    ), exc.value


@pytest.mark.parametrize("spelling", SPELLINGS)
def test_a_member_path_of_one_spelling_alone_still_loads(tmp_path, spelling):
    """The bound: nothing refused on the base loads refused here — one
    member whose path is spelled ``./repos/api`` (or with a trailing or a
    doubled slash) loads as before, the entry keeping the value as
    written: the leading ``./`` reading of the ``[paths]`` values
    (co-final-product-71) is not the member path's, and no line of it was
    changed."""
    from vsdd.config import load

    hub = make_hub(tmp_path / f"single-{spelling.replace('/', '_')}")
    _path_of_api_rewritten(hub, spelling)
    cfg = load(hub / ".factory" / "factory.toml")
    member = next(e for e in cfg.data["repo"] if e["name"] == "api")
    assert member["path"] == spelling, member
    assert tuple(str(e["name"]) for e in cfg.data["repo"]) == ("api", "web")


def test_paths_one_directory_only_through_a_link_are_not_asked(tmp_path):
    """The loader reads no disk: two member paths that name one directory
    ONLY through a symbolic link on disk differ as spellings, and the
    loader's refusal is not asked for them — ``member_dir`` would fold
    them at its use, the loader's lexical fold must not read the disk to
    answer one. Measured on the base, where the twin through the link
    loaded, and pinned here so the loader stays disk-free."""
    import os

    from vsdd.config import load

    hub = make_hub(tmp_path / "link")
    os.symlink("api", str(hub / "repos" / "alias"),
               target_is_directory=True)
    _twin_named(hub, "repos/alias")
    cfg = load(hub / ".factory" / "factory.toml")
    assert tuple(str(e["name"]) for e in cfg.data["repo"]) == (
        "api", "web", "api2"), cfg.data["repo"]


def test_the_twin_cell_refused_by_the_real_commands(tmp_path):
    """The play's cell h-twice through the real commands: the twin appended
    to the prepared hub (the proposal taken, the decision recorded, the
    story admitted — the play's own preparation), ``vsdd config --json``
    and ``vsdd gate spec --json --only flags`` each refused, exit 2, the
    refusal's sentence carried whole. Measured on the base 930f7645 with
    the refusal taken out, the gate loads the twin and names THREE
    members, api, web, api2, and answers the flag choice keyed 1 per name
    on the same head, exit 0 — the break row
    ``cofp128-duplicate-path-refusal-out`` beside this file holds the test
    to exactly that flip."""
    hub = make_hub(tmp_path / "hub")
    proposal(hub, detected=True, interface=["interface/i.py"], contracts=None,
             runbook=RUNBOOK)
    decision_record(hub)
    admitted_story(hub, tmp_path, story="S-1.01", repo="web")
    _twin_named(hub, None)
    key = caller(hub)

    code, out, _err = vsdd(hub, "config", "--json", key=key, tmp=tmp_path)
    sentence = "[[repo]][2]: the path repos/api is the member api's"
    assert code == 2, (code, out)
    assert sentence in out, out

    code, out, _err = vsdd(hub, "gate", "spec", "--json", "--only", "flags",
                           key=key, tmp=tmp_path)
    assert code == 2, (code, out)
    assert sentence in out, out
    assert "api2" not in out, out
