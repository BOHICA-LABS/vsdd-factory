"""The git facts in every suite (plan team-sync, section 2): the facts
live in ``tests/gitfloor/`` — outside ``testpaths`` — and this module
imports them, so the unit line and the whole suite run them on the git at
hand. The CI job ``git-floor`` runs the same tests under
``VSDD_GIT_FLOOR=1``, where a skip or another git version fails.
"""

from tests.gitfloor.test_git_facts import (  # noqa: F401 - re-exported tests
    test_fact_1_refused_push_says_little,
    test_fact_2_one_winner,
    test_fact_3_lost_answer_still_accepted,
    test_fact_4_upstreams,
    test_fact_5_commit_without_worktree,
    test_fact_6_merge_file_and_listing,
    test_fact_7_fast_forward_over_uncommitted,
    test_fact_8_ancestry_exits,
    test_fact_9_rewound_branch_needs_plus,
    test_fact_11_identity,
    test_fact_12_force_with_lease_stale_info,
    test_fact_13_which_commits_arrived,
    test_fact_14_two_repositories_accept_one_claim,
    test_fact_15_fetch_into_tracking_ref_alone,
    test_fact_16_leased_push_matrix,
    test_fact_19_listing_matches_at_end_of_name,
    test_fact_20_arrivals_listed_from_the_push_base,
    test_fact_21_story_branch_pushed_without_network,
    test_git_version_at_least_measured,
)


def test_spec_table_carries_the_decided_sentences():
    """WR-17 — the spec table holds ORDER.md 9's decided T-PUSH sentence,
    the base's 'rewound or deleted', and the two topic links of the header
    (the build and fix-1 marks held them; plan section 2 asks for them)."""
    import re

    table = Path(__file__).resolve().parents[3] / "rewrite" / "spec" / "tables" / "sync-checks.toml"
    text = table.read_text(encoding="utf-8")
    assert "What that fetch may write is T-HISTORY's to say;" in text
    assert "That fetch changes nothing in the mount or the clone record" not in text
    assert re.search(r"^# rewound or deleted,", text, flags=re.M), text[:400]
    assert "[[topic:team-use]]" in text
    assert "[[topic:team-git-facts]]" in text


from pathlib import Path  # noqa: E402 - the spec table's path above
