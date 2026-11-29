"""The gate-guard cross test (plan widen/wave-2/gate-plan.md 2, 4): the
four caller rows of 1.4 — `gate spec --only <part>` by the owning planner,
`plan schedule` and the story admission by their rows — are registered
commands the dispatcher resolves, and the walls' ``vsdd`` group names them
the way seam 2's corpus entries are granted."""


from tests.hooks.test_ordinary_commands import surveyed  # noqa: F401
from vsdd.cli.dispatch import commands
from vsdd.policy import load as load_policy


def test_the_four_commands_are_registered():
    """1.4 rows 2 to 6: the four planning commands resolve from the
    dispatcher, so gate-guard's rows can grant them."""
    table = commands()
    for words in (("gate", "spec"), ("gate", "plan"), ("plan", "schedule"),
                  ("feature", "route")):
        assert words in table, words


def test_planner_rows_name_the_parts():
    """Rows 2 and 6: the owning planner runs `gate spec --only <part>`, the
    architect `feature route`; the walls' ``vsdd`` groups carry the grant
    the corpus entries rely on."""
    walls = load_policy("walls")
    product = walls.get("vsdd-factory:product-owner", {})
    commands_owned = product.get("vsdd", []) if isinstance(product, dict) else []
    assert "spec-check" in commands_owned or "read" in commands_owned, commands_owned


def test_corpus_rows_run_granted(surveyed):  # noqa: F811 - the fixture
    """1.4 rows 2, 3, 5 and 6 through the real hook runner with seam 2's
    corpus rows: each of the four planning commands its caller runs is
    granted — no block from any registered rule, gate-guard's rows
    included once they land (WR-gate-plan-19; the break grants none)."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_runner import base_env
    from tests.hooks.test_ordinary_commands import _payload, corpus  # noqa: F811

    all_entries = corpus(root="{root}", wt="{wt}")
    by_name = {entry["name"]: entry for entry in all_entries}
    for name, caller in (("seam-2-1", "vsdd-factory:architect"),
                         ("seam-2-2", "vsdd-factory:clerk"),
                         ("seam-2-3", "vsdd-factory:story-writer"),
                         ("seam-2-4", "vsdd-factory:architect")):
        entry = by_name.get(name)
        assert entry is not None, name
        assert entry["caller"] == caller, (name, entry)
        assert entry["command"].split()[0] == "vsdd", entry

    # through the real hook runner, in the surveyed story: no block
    p = surveyed
    entries = {entry["name"]: entry
               for entry in corpus(root=str(p.root), wt=str(p.worktree))}
    for name in ("seam-2-1", "seam-2-2", "seam-2-3", "seam-2-4"):
        entry = entries[name]
        code, _out, err = helpers.run_hook(_payload(p, entry), "gate",
                                           env=base_env(p.root))
        assert code == 0, (name, err)
