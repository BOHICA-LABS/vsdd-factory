"""The rule of WB-wf-spec-1 as a property: a pass's review records are counted
by reviewer, not by method (``state/verdicts.py::_classify``).

Drawn passes of k reviewers of one method, under distinct names, drawn
findings and drawn coverage rows. A reviewer's records come as the prelude
writes them: the first under its own name, a later return under the prelude's
``<name>-retry<n>`` name, the attempt restarted at 1 under every name. The
winners are one a reviewer at its highest rank — the last retry at its highest
attempt, a retry ranking above the bare name — no reviewer's findings or
coverage rows are lost, a record is skipped with ``attempt`` only when a
record of the same reviewer with a higher rank stands, and the pass's coverage
is the winners' rows united. For k = 1, over a reviewer whose records share
one name, the classification is the old keying's — the key by
``(run, loop, pass, method)`` — kept here as a reference function, not in the
product."""

from __future__ import annotations

import random

from vsdd.state import verdicts

RUN = "r1"
SUBJECT = "S-9.01"
METHOD = "review-specs"
OWNER = "vsdd-factory:adversary"
ROW = verdicts.PERIMETERS["spec"]
ITEMS = [f".factory/specs/product/i{n}.md" for n in range(6)]
FINDING_KEYS = [f"code:k{n}" for n in range(8)]
#: Draws of the property: each seed draws the reviewers, their attempt chains,
#: their findings and their coverage rows.
SEEDS = range(40)


def _finding(rng, key: str) -> dict:
    return {
        "key": key,
        "title": "A defect",
        "severity": rng.choice(["high", "medium", "low"]),
        "category": "code",
        "scope": "spec",
        "owner": "product-owner",
        "location": {"path": ".factory/specs/product/i0.md", "line_start": 1, "line_end": 2},
        "spec_ref": "BC-1",
        "repro": "read it",
        "observed": "wrong",
        "expected": "right",
    }


def _record(name: str, attempt: int, pass_no: int, findings: list, coverage: list) -> dict:
    return {
        "step": {
            "run": RUN, "workflow": "spec", "name": name, "subject": SUBJECT,
            "attempt": attempt, "method": METHOD, "loop": 1, "pass": pass_no,
        },
        "status": "done",
        "summary": "s",
        "head": f"h{pass_no}",
        "agent_type": OWNER,
        "data": {
            "reviewed_sha": f"h{pass_no}",
            "findings": findings,
            "claim_checks": [],
            "coverage": coverage,
        },
    }


def _draw_coverage(rng, share: list[str]) -> list[dict]:
    """The reviewer's coverage rows over its disjoint share of the items: every
    entry answers, the answer drawn from the three the schema holds."""
    return [
        {"item": item, "state": rng.choice(["checked", "checked", "checked", "not_checkable", "skipped"]), "note": "n"}
        for item in share
    ]


def _draw_pass(rng, k: int, pass_no: int, links: int | None = None) -> tuple[list[dict], dict]:
    """One drawn pass: k reviewers of the one method, the items dealt out in
    disjoint shares. A reviewer's records come as the prelude writes them —
    the first under its own name, a later one under ``<name>-retry<n>`` — and
    the attempt restarts at 1 under every name, re-runs of one name climbing
    from there. Answers ``(records, expected)`` with ``expected`` each
    reviewer's drawn records in rank order ``(retry, attempt)``:
    ``base -> [(name, attempt, findings, coverage), ...]``, the last the
    winner by construction. ``links`` pins the count of names; drawn, it is
    one to three."""
    order = ITEMS[:]
    rng.shuffle(order)
    share_size = len(ITEMS) // k
    bases = [f"review-part{i}-l1-p{pass_no}" for i in range(k)]
    records: list[dict] = []
    expected: dict = {}
    for index, base in enumerate(bases):
        low = index * share_size
        high = low + share_size if index < k - 1 else len(ITEMS)
        share = order[low:high]
        chain = rng.randint(1, 3) if links is None else links
        drawn: list = []
        for link in range(chain):
            name = base if link == 0 else f"{base}-retry{link}"
            for attempt in range(1, rng.randint(1, 2) + 1):
                findings = [_finding(rng, key) for key in rng.sample(
                    FINDING_KEYS, rng.randint(0, 3))]
                coverage = _draw_coverage(rng, share)
                records.append(_record(name, attempt, pass_no, findings, coverage))
                drawn.append((name, attempt, findings, coverage))
        expected[base] = drawn
    rng.shuffle(records)
    return records, expected


def _classify_drawn(records: list[dict]) -> dict:
    return verdicts._classify(
        records, SUBJECT, workflows=ROW.workflows, fix_mode=ROW.fix, scores=(), arbiter=ROW.arbiter,
    )


def test_pass_reviews_are_counted_by_reviewer() -> None:
    """Over drawn passes: one winner a reviewer at its highest attempt, no
    reviewer's findings or coverage rows lost, ``attempt`` the only why and
    only behind a higher attempt of the same reviewer, and the pass's coverage
    the winners' rows united."""
    for seed in SEEDS:
        rng = random.Random(20261130 + seed)
        k = rng.randint(2, 4)
        pass_count = rng.randint(1, 3)
        all_records: list[dict] = []
        passes_expected: dict = {}
        for pass_no in range(1, pass_count + 1):
            records, expected = _draw_pass(rng, k, pass_no)
            all_records.extend(records)
            passes_expected[pass_no] = expected
        classified = _classify_drawn(all_records)

        # One winner a reviewer, at its highest rank — the last retry at its
        # highest attempt — and the losers skipped with 'attempt' — never a
        # winner, never a stranger.
        winners = classified["reviews"]
        skipped = {(entry["step"], entry["why"]) for entry in classified["skipped"]}
        want_skipped: set = set()
        for pass_no, expected in passes_expected.items():
            for base, drawn in expected.items():
                name, attempt, _findings, _coverage = drawn[-1]
                assert (RUN, 1, pass_no, METHOD, base) in winners, (
                    f"seed {seed} pass {pass_no}: the reviewer {base} stands in no winner"
                )
                winner = winners[(RUN, 1, pass_no, METHOD, base)]
                assert winner["step"] == f"{name}.{attempt}", (
                    f"seed {seed} pass {pass_no}: {base} won at "
                    f"{winner['step']}, drew {name}.{attempt}"
                )
                assert winner["state"] == "ok"
                for lesser_name, lesser_attempt, _lf, _lc in drawn[:-1]:
                    want_skipped.add((f"{lesser_name}.{lesser_attempt}", "attempt"))
        for key, winner in winners.items():
            assert key[:4][3] == METHOD, f"seed {seed}: a winner of another method: {key}"
            assert key[4], f"seed {seed}: a winner with no reviewer: {key}"
        assert skipped == want_skipped, (
            f"seed {seed}: the skipped records are not the losers of their "
            f"own reviewers: {sorted(skipped)} != {sorted(want_skipped)}"
        )

        # The rebuild joins the winners' findings and unites their coverage:
        # the loop's last pass answers its winners' rows and nothing else.
        rebuilt = verdicts.rebuild(
            all_records, subject=SUBJECT, cap=3, waived=[], acs=list(ITEMS),
            changed=lambda _since, _head: [], perimeter="spec", workflow="spec",
        )
        assert rebuilt["loops"], f"seed {seed}: the rebuild read no loop"
        review = rebuilt["loops"][-1]["input"]["passes"][-1]["review"]
        assert review["ok"], f"seed {seed}: the drawn pass is not ok"
        last = pass_count
        want_findings = [
            f["key"]
            for drawn in passes_expected[last].values()
            for f in drawn[-1][2]
        ]
        assert sorted(entry["key"] for entry in review["findings"]) == sorted(want_findings), (
            f"seed {seed}: a winner's finding was lost"
        )
        want_accounted = {
            entry["item"]
            for drawn in passes_expected[last].values()
            for entry in drawn[-1][3]
            if entry["state"] in ("checked", "not_checkable")
        }
        want_missing = [item for item in ITEMS if item not in want_accounted]
        assert review["coverage_missing"] == want_missing, (
            f"seed {seed}: the coverage is not the winners' rows united: "
            f"{review['coverage_missing']} != {want_missing}"
        )
        # The losing attempts weigh nothing: the winners' records alone give
        # the pass's review. (The findings' order follows the winners' first
        # appearance, which dropping the losers may shift — the keys decide.)
        def _normalised(entry: dict) -> dict:
            return dict(
                entry,
                findings=sorted(entry["findings"], key=lambda f: (f["key"], f["severity"])),
            )

        lone: list[dict] = []
        for pass_no, expected in passes_expected.items():
            for drawn in expected.values():
                name, _attempt, findings, coverage = drawn[-1]
                lone.append(_record(name, 1, pass_no, findings, coverage))
        review_again = verdicts.rebuild(
            lone, subject=SUBJECT, cap=3, waived=[], acs=list(ITEMS),
            changed=lambda _since, _head: [], perimeter="spec", workflow="spec",
        )["loops"][-1]["input"]["passes"][-1]["review"]
        assert _normalised(review_again) == _normalised(review), (
            f"seed {seed}: the losers weighed on the pass's review"
        )


def test_one_reviewer_matches_the_method_keying() -> None:
    """For k = 1, over a reviewer whose records share one name, the
    classification is the old keying's: the winner of one
    ``(run, loop, pass, method)`` is its highest attempt, the first among
    ties, and the skipped list reads the same. (The draw pins one link: under
    retry links the old keying sees an attempt tie where the rule ranks the
    retry above the bare name — that difference is the property above's.)
    The reference function below holds the old keying, out of the product."""
    for seed in SEEDS:
        rng = random.Random(20261130 + seed)
        records, _expected = _draw_pass(rng, 1, 1, links=1)
        classified = _classify_drawn(records)
        old_reviews, old_skipped = _classify_by_method(records)

        got = {
            key[:4]: (winner["attempt"], winner["step"], winner["state"], winner["data"])
            for key, winner in classified["reviews"].items()
        }
        want = {
            key: (winner["attempt"], winner["step"], winner["state"], winner["data"])
            for key, winner in old_reviews.items()
        }
        assert got == want, f"seed {seed}: a single reviewer's winners moved"
        got_skipped = [(entry["run"], entry["step"], entry["why"]) for entry in classified["skipped"]]
        want_skipped = [(entry["run"], entry["step"], entry["why"]) for entry in old_skipped]
        assert got_skipped == want_skipped, f"seed {seed}: a single reviewer's skips moved"


def _classify_by_method(records: list[dict]) -> tuple[dict, list]:
    """The keying the verdict tool held before WB-wf-spec-1: the winner of one
    ``(run, loop, pass, method)`` is its highest attempt, the first among
    ties; the loser is skipped with ``attempt``. Reference for the k = 1 case:
    the tool's rebuild is a pure function of what ``_classify`` answers, so
    equal winners and skips here are an equal rebuild."""
    reviews: dict = {}
    skipped: list = []
    for index, record in enumerate(records):
        step = record["step"]
        run = str(step["run"])
        attempt = step["attempt"]
        step_key = "{}.{}".format(step["name"], attempt)
        key = (run, step["loop"], step["pass"], step["method"])
        candidate = {
            "attempt": attempt, "index": index, "step": step_key, "state": "ok",
            "data": record["data"], "method": step["method"],
        }
        prior = reviews.get(key)
        if prior is None or attempt > prior["attempt"]:
            if prior is not None:
                skipped.append(
                    {"index": prior["index"], "run": run, "step": prior["step"], "why": "attempt"}
                )
            reviews[key] = candidate
        else:
            skipped.append({"index": index, "run": run, "step": step_key, "why": "attempt"})
    skipped.sort(key=lambda entry: entry["index"])
    return reviews, skipped
