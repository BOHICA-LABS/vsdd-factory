"""The close-out's last round (co-final-product-414): the closure record's
page and the shipped schema say what the product holds — the amendment's
reopened stage entries (co-final-product-285-C2-1) and the hand-commit
list's outside and unrecorded commits (ORCH-2003). Words alone: no key,
type, enum or required field of the schema moves, and every sentence is
true of the product measured on the base a34a4a0c — the leg's world played
through the real ``vsdd survey feature --amend`` and ``vsdd checkpoint
feature``: every first-run entry reads (stage, 'reopened', old at), an
entry the amendment run does not re-enter stays ``reopened`` after the
closure closes again, and the checkpoint that measures the stage done
writes the entry anew."""

from __future__ import annotations

import json
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
SCHEMA = NEXT / "plugins" / "vsdd-factory" / "schemas" / "closure-record.schema.json"


def test_the_closure_page_says_the_reopened_entry():
    """records/closure.md carries the amendment's reopened-entry sentence
    beside "The stage entries are in the order the stages finished", with
    the product's state named through ``settle.REOPENED``
    (co-final-product-285-C2-1, the confirmer's sentence word for word)."""
    from tests.design import design_path
    from vsdd.state.surveys import settle

    page = design_path("records/closure.md").read_text(encoding="utf-8")
    flat = " ".join(page.split())
    assert "The stage entries are in the order the stages finished" in flat
    assert (
        "An amendment's settle (settle._clear_amendment) rewrites a "
        "feature closure's entry of a stage it reopens to state "
        f"`{settle.REOPENED}`, keeping its `at`."
    ) in flat
    assert (
        "Such an entry is no stage done for the survey, the checkpoint "
        "or the stuck rule's progress, and its `at` still counts in the "
        "runless walk."
    ) in flat
    assert (
        "The next checkpoint that measures the stage done writes it anew."
    ) in flat


def test_the_shipped_schema_mirrors_the_reopened_entry():
    """The shipped schema's ``stages`` description mirrors the page's
    sentence, the state named plainly in the shipped schema's own
    single-quote style; the entry map's shape stands (words alone)."""
    from vsdd.state.surveys import settle

    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    stages = schema["properties"]["stages"]
    assert (
        "An amendment's settle (settle._clear_amendment) rewrites a "
        "feature closure's entry of a stage it reopens to state "
        f"'{settle.REOPENED}', keeping its 'at'."
    ) in stages["description"]
    assert (
        "Such an entry is no stage done for the survey, the checkpoint "
        "or the stuck rule's progress, and its 'at' still counts in the "
        "runless walk."
    ) in stages["description"]
    assert (
        "The next checkpoint that measures the stage done writes it anew."
    ) in stages["description"]
    assert stages["type"] == "object"
    assert "stages" in schema["required"]


def test_the_shipped_schema_names_the_unrecorded_hand_commits():
    """The shipped schema's ``delivery.hand_commits`` description names the
    outside commits and, since ORCH-626, the commits on the story branch
    that no step of the story recorded, written by the survey of the run
    that runs the story (ORCH-2003, part (2) of widen-hand-commits-r1-C2-3):
    words alone, the list's entry shape stands."""
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    hand = schema["properties"]["delivery"]["properties"]["hand_commits"]
    assert hand["description"] == (
        "The commits that reached the story branch from outside this "
        "clone, in the order brought in, and the commits on the story "
        "branch that no step of the story recorded, written by the survey "
        "of the run that runs the story (T-BRANCH, T-ITEMS); each id "
        "once, never cut."
    )
    assert {"commit", "author"} <= set(hand["items"]["properties"])
    assert "commit" in hand["items"]["required"]
