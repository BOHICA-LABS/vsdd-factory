"""The round co-final-product-308's own tests: what has no home in a landed
file. ORCH-1577's order is read here from ``gates.release.hub_members``
alone — the real hub release that shows it is the landed hub file's test
(``test_hub_deliver_release.py``). The rule (ORCH-1577's ruling): a member
waits on another where one of its delivered stories depends on a delivered
story of that other member, and members that wait on each other, directly
or through other members, are one ring; the first member in the closures'
order whose ring waits on no unlaid member outside it is taken and its
whole ring is laid at once, in the closures' order, and the reading starts
again from the front. The bounds are held one world each (a dependency on
a story of the same member, on a story not delivered in the cycle, on a
story whose ``repo`` names no member, or on an unknown id holds nothing
back; every delivered story read for its dependencies), and the order is
held over every graph of one to four members against an oracle that is not
the product's walk."""

from __future__ import annotations


def _retie(hub, api_deps: str, web_deps: str) -> None:
    """Rewrite the two delivered stories' ``depends_on``: api's story takes
    ``api_deps``, web's takes ``web_deps`` (an empty text lifts the line
    altogether). Whatever ``depends_on`` the fixture wrote is lifted first,
    so the frontmatter holds one such line at most."""
    from vsdd.state.artifacts import path_for

    for story, member, deps in (("S-1.01", "api", api_deps),
                                ("S-2.01", "web", web_deps)):
        hit = path_for(story)
        assert hit is not None, story
        path = hub / hit[1]
        text = path.read_text(encoding="utf-8")
        while "depends_on: [" in text:
            start = text.index("depends_on: [")
            end = text.index("]\n", start) + 2
            text = text[:start] + text[end:]
        if deps:
            text = text.replace(f"repo: {member}",
                                f"repo: {member}\n{deps}", 1)
        path.write_text(text, encoding="utf-8")


def _write_story_file(hub, story: str, member: str, cycle: str, *,
                      depends_on: list[str] | None = None,
                      delivered: bool = True) -> None:
    """A second story of the cycle: the artifact file of ``member`` and its
    closure through ``closure_update`` — ``delivered`` closes the record
    with a recorded merge (a ``merged_sha``), an open record stands for a
    story of the cycle that is not delivered."""
    from vsdd.state.artifacts import path_for
    from vsdd.state.cycles import closure_update

    hit = path_for(story)
    assert hit is not None, story
    rel = hub / hit[1]
    rel.parent.mkdir(parents=True, exist_ok=True)
    front = [
        "---",
        f"id: {story}",
        'title: "The delivered story"',
        "status: draft",
        f"cycle: {cycle}",
        "kind: feature",
        f"repo: {member}",
    ]
    if depends_on:
        front.append(f"depends_on: [{', '.join(depends_on)}]")
    front += [
        "priority: P1",
        "criticality: medium",
        "contracts: []",
        f'source: "wb-{story}"',
        "---",
        "",
        "## Acceptance criteria",
        "",
        "- holds.",
        "",
    ]
    rel.write_text("\n".join(front), encoding="utf-8")

    def mutate(record: dict) -> None:
        if not delivered:
            return
        sha = "1" * 40
        delivery = record.setdefault("delivery", {})
        delivery.update({"state": "merged", "merged_sha": sha, "head": sha})
        record["state"] = "closed"

    closure_update(hub, cycle, "story", story, mutate)


def test_hub_members_places_a_member_after_the_member_of_the_story_its_story_depends_on(tmp_path):
    """ORCH-1577: ``hub_members`` maps each delivered story's id to its
    member and holds a member back until the members of the stories its
    delivered stories depend on are placed — the closures' order alone is
    the base's bug. api's delivered story is closed first and is made to
    depend on web's (web's own dependency on api's, the fixture's, is
    lifted): the answer is web first, where the base answers api first."""
    from tests.unit.hub_run_project import release_hub
    from vsdd.gates import release as RL

    hub, cycle = release_hub(tmp_path)
    _retie(hub, "depends_on: [S-2.01]", "")
    assert RL.hub_members(hub, cycle) == ["web", "api"], RL.hub_members(hub, cycle)


def test_dependencies_that_hold_nothing_and_a_cycle_keep_the_file_order(tmp_path):
    """ORCH-1577's cycle alone: the mutual edges of api and web are one ring
    and the closures' order stands within it — the bounds it names are held
    one world each, without a ring, by the tests below (a ring of its own
    gives the closures' order whichever bound holds)."""
    from tests.unit.hub_run_project import release_hub
    from vsdd.gates import release as RL

    hub, cycle = release_hub(tmp_path)
    _retie(hub, "depends_on: [S-2.02, S-1.01, S-2.01, S-9.99]",
           "depends_on: [S-1.01, S-9.99]")
    assert RL.hub_members(hub, cycle) == ["api", "web"], RL.hub_members(hub, cycle)


def test_a_dependency_on_an_unknown_story_holds_no_member_back(tmp_path):
    """ORCH-1577's bound, one world with no cycle: web's delivered story
    depends on the unknown S-9.99 and api's on web's — web is placed all
    the same, first, where a member held back answers api first (the
    closures' order)."""
    from tests.unit.hub_run_project import release_hub
    from vsdd.gates import release as RL

    hub, cycle = release_hub(tmp_path)
    _retie(hub, "depends_on: [S-2.01]", "depends_on: [S-9.99]")
    assert RL.hub_members(hub, cycle) == ["web", "api"], RL.hub_members(hub, cycle)


def test_a_dependency_on_an_undelivered_story_holds_no_member_back(tmp_path):
    """ORCH-1577's bound, one world with no cycle: web's delivered story
    depends on api's second story S-1.02, written with an open closure, and
    api's delivered story on web's — web is placed all the same, first (a
    member held back answers the closures' order, api first)."""
    from tests.unit.hub_run_project import release_hub
    from vsdd.gates import release as RL

    hub, cycle = release_hub(tmp_path)
    _retie(hub, "depends_on: [S-2.01]", "depends_on: [S-1.02]")
    _write_story_file(hub, "S-1.02", "api", cycle, delivered=False)
    assert RL.hub_members(hub, cycle) == ["web", "api"], RL.hub_members(hub, cycle)


def test_a_second_delivered_story_on_the_member_itself_holds_nothing_back(tmp_path):
    """ORCH-1577's bound, one world with no cycle: web's second delivered
    story S-2.02 depends on web's own S-2.01 and api's second delivered
    story S-1.02 on api's own S-1.01 — stories of the member itself — while
    api's first story depends on web's: web first, api second, where a
    member held back answers the closures' order, api first."""
    from tests.unit.hub_run_project import release_hub
    from vsdd.gates import release as RL

    hub, cycle = release_hub(tmp_path)
    _retie(hub, "depends_on: [S-2.01]", "")
    _write_story_file(hub, "S-1.02", "api", cycle, delivered=True,
                      depends_on=["S-1.01"])
    _write_story_file(hub, "S-2.02", "web", cycle, delivered=True,
                      depends_on=["S-2.01"])
    assert RL.hub_members(hub, cycle) == ["web", "api"], RL.hub_members(hub, cycle)


def test_a_dependency_of_a_second_delivered_story_holds_the_member_back(tmp_path):
    """ORCH-1577's bound, one world with no cycle: only api's second
    delivered story S-1.02 depends on web's, while api's first story and
    web's story depend on nothing — api is placed after web all the same,
    where reading the first delivered story of a member alone answers the
    closures' order, api first."""
    from tests.unit.hub_run_project import release_hub
    from vsdd.gates import release as RL

    hub, cycle = release_hub(tmp_path)
    _retie(hub, "", "")
    _write_story_file(hub, "S-1.02", "api", cycle, delivered=True,
                      depends_on=["S-2.01"])
    assert RL.hub_members(hub, cycle) == ["web", "api"], RL.hub_members(hub, cycle)


def test_a_ring_is_laid_whole_in_the_closures_order_and_the_reading_walks_on(monkeypatch, tmp_path):
    """co-final-product-308-C1-1: a dependency cycle of api and web is one
    ring and is laid whole, in the closures' order, and the reading starts
    again from the front — a member outside the ring is not released before
    the member its story depends on. Three members: docs's story depends on
    web's, api's on web's and web's on api's (a ring of api and web): the
    answer is api, web, docs, where the closures' order alone answers docs,
    api, web."""
    import vsdd.config
    import vsdd.hub
    import vsdd.state.artifacts as artifacts
    import vsdd.state.cycles as cycles
    from vsdd.gates import release as RL

    sha = "1" * 40
    closures = [
        {"workflow": "story", "subject": "S-0.01", "state": "closed",
         "delivery": {"merged_sha": sha}},
        {"workflow": "story", "subject": "S-1.01", "state": "closed",
         "delivery": {"merged_sha": sha}},
        {"workflow": "story", "subject": "S-2.01", "state": "closed",
         "delivery": {"merged_sha": sha}},
    ]
    stories = {
        "S-0.01": {"repo": "docs", "depends_on": ["S-2.01"]},
        "S-1.01": {"repo": "api", "depends_on": ["S-2.01"]},
        "S-2.01": {"repo": "web", "depends_on": ["S-1.01"]},
    }

    class _Config:
        pass

    class _Meta:
        def __init__(self, frontmatter):
            self.frontmatter = frontmatter

    monkeypatch.setattr(vsdd.config, "load", lambda path: _Config())
    monkeypatch.setattr(vsdd.hub, "is_hub", lambda config: True)
    monkeypatch.setattr(vsdd.hub, "names",
                        lambda config: ["docs", "api", "web"])
    monkeypatch.setattr(cycles, "closures_list",
                        lambda project, cycle: [dict(one) for one in closures])
    monkeypatch.setattr(artifacts, "load_artifact",
                        lambda project, story: _Meta(stories[story]))
    assert RL.hub_members(tmp_path, "c-1") == ["api", "web", "docs"], \
        RL.hub_members(tmp_path, "c-1")


def _stub_hub(monkeypatch, members, stories, closure_ids):
    """The five readers of ``hub_members`` stood in: the hub's
    configuration, its member names, the cycle's story closures and the
    stories' artifacts, with every closure delivered — the shape the ring
    test above stands them in. ``stories`` maps each story id to a pair of
    its ``repo`` and its ``depends_on``; ``closure_ids`` is the closures'
    order."""
    import vsdd.config
    import vsdd.hub
    import vsdd.state.artifacts as artifacts
    import vsdd.state.cycles as cycles

    sha = "1" * 40
    closures = [{"workflow": "story", "subject": sid, "state": "closed",
                 "delivery": {"merged_sha": sha}} for sid in closure_ids]

    class _Config:
        pass

    class _Meta:
        def __init__(self, frontmatter):
            self.frontmatter = frontmatter

    monkeypatch.setattr(vsdd.config, "load", lambda path: _Config())
    monkeypatch.setattr(vsdd.hub, "is_hub", lambda config: True)
    monkeypatch.setattr(vsdd.hub, "names", lambda config: list(members))
    monkeypatch.setattr(cycles, "closures_list",
                        lambda project, cycle: [dict(one) for one in closures])
    monkeypatch.setattr(artifacts, "load_artifact",
                        lambda project, story: _Meta({
                            "repo": stories[story][0],
                            "depends_on": list(stories[story][1])}))


def test_a_self_edge_is_no_ring_and_the_member_follows_the_ring(monkeypatch, tmp_path):
    """co-final-product-308-C1-1's first world: docs's second delivered
    story stands on docs's own first — a story of the member itself is no
    waiting — while docs's first story depends on web's and api and web
    stand on each other, one ring: api, web, docs, where the mark e3dcfacd
    answers docs, api, web (docs released before the web member whose
    story its own depends on)."""
    from vsdd.gates import release as RL

    _stub_hub(monkeypatch,
              ["docs", "api", "web"],
              {"S-0.01": ("docs", ["S-2.01"]), "S-0.02": ("docs", ["S-0.01"]),
               "S-1.01": ("api", ["S-2.01"]), "S-2.01": ("web", ["S-1.01"])},
              ["S-0.01", "S-0.02", "S-1.01", "S-2.01"])
    assert RL.hub_members(tmp_path, "c-1") == ["api", "web", "docs"], \
        RL.hub_members(tmp_path, "c-1")


def test_a_ring_that_waits_on_a_ring_is_released_behind_it(monkeypatch, tmp_path):
    """co-final-product-308-C1-1's second world: a and b stand on each other
    and a's story depends on c's besides, while c and d stand on each other
    — a's ring waits on an unlaid member outside it, c's waits on no member
    outside it: c, d, a, b, where the mark e3dcfacd answers a, b, c, d (a
    member released before the member of another ring its story depends
    on)."""
    from vsdd.gates import release as RL

    _stub_hub(monkeypatch,
              ["a", "b", "c", "d"],
              {"S-1.01": ("a", ["S-2.01", "S-3.01"]),
               "S-2.01": ("b", ["S-1.01"]),
               "S-3.01": ("c", ["S-4.01"]),
               "S-4.01": ("d", ["S-3.01"])},
              ["S-1.01", "S-2.01", "S-3.01", "S-4.01"])
    assert RL.hub_members(tmp_path, "c-1") == ["c", "d", "a", "b"], \
        RL.hub_members(tmp_path, "c-1")


def test_a_ring_of_three_keeps_the_closures_order(monkeypatch, tmp_path):
    """co-final-product-308-C2-1: a ring of three members stands in the
    closures' order whole — api, web, docs, where the mark e3dcfacd answers
    api, docs, web (the ring's members leave the closures' order)."""
    from vsdd.gates import release as RL

    _stub_hub(monkeypatch,
              ["api", "web", "docs"],
              {"S-1.01": ("api", ["S-2.01"]), "S-2.01": ("web", ["S-0.01"]),
               "S-0.01": ("docs", ["S-1.01"])},
              ["S-1.01", "S-2.01", "S-0.01"])
    assert RL.hub_members(tmp_path, "c-1") == ["api", "web", "docs"], \
        RL.hub_members(tmp_path, "c-1")


def test_a_member_that_waits_on_nothing_does_not_jump_ahead_of_a_ring(monkeypatch, tmp_path):
    """ORCH-1665: the first and second members stand on each other, the
    third on nothing — the ring waits on no member outside it and goes
    first: first, second, third, where the mark e3dcfacd answers third,
    first, second (the lone member jumps ahead of the ring that stands
    before it in the closures' order)."""
    from vsdd.gates import release as RL

    _stub_hub(monkeypatch,
              ["first", "second", "third"],
              {"S-1.01": ("first", ["S-2.01"]), "S-2.01": ("second", ["S-1.01"]),
               "S-3.01": ("third", [])},
              ["S-1.01", "S-2.01", "S-3.01"])
    assert RL.hub_members(tmp_path, "c-1") == ["first", "second", "third"], \
        RL.hub_members(tmp_path, "c-1")


def test_five_members_a_ring_a_chained_member_and_a_free_one(monkeypatch, tmp_path):
    """ORCH-1665's five-member world (w5-first-stories-on-each-other): api
    and web stand on each other, cli's story depends on lib's, docs's on
    nothing — api, web, docs, lib, cli, where the mark e3dcfacd answers
    docs, lib, cli, api, web (the lone member and the chained pair released
    ahead of the ring that stands first in the closures' order, and cli
    ahead of the lib member its story depends on)."""
    from vsdd.gates import release as RL

    _stub_hub(monkeypatch,
              ["api", "web", "docs", "cli", "lib"],
              {"S-1.01": ("api", ["S-2.01"]), "S-2.01": ("web", ["S-1.01"]),
               "S-3.01": ("docs", []), "S-4.01": ("cli", ["S-5.01"]),
               "S-5.01": ("lib", [])},
              ["S-1.01", "S-2.01", "S-3.01", "S-4.01", "S-5.01"])
    assert RL.hub_members(tmp_path, "c-1") == \
        ["api", "web", "docs", "lib", "cli"], RL.hub_members(tmp_path, "c-1")


def test_two_rings_the_ready_one_going_first(monkeypatch, tmp_path):
    """The smallest world of the forbidden direction: the first member's
    story depends on the second's and on the fourth's, the second and third
    stand on each other, the fourth on the first — the ring of the second
    and third waits on no member outside it and goes first: second, third,
    first, fourth, where the mark e3dcfacd answers first, fourth, second,
    third (a member released before the member of another ring its story
    depends on)."""
    from vsdd.gates import release as RL

    _stub_hub(monkeypatch,
              ["first", "second", "third", "fourth"],
              {"S-1.01": ("first", ["S-2.01", "S-4.01"]),
               "S-2.01": ("second", ["S-3.01"]),
               "S-3.01": ("third", ["S-2.01"]),
               "S-4.01": ("fourth", ["S-1.01"])},
              ["S-1.01", "S-2.01", "S-3.01", "S-4.01"])
    assert RL.hub_members(tmp_path, "c-1") == \
        ["second", "third", "first", "fourth"], RL.hub_members(tmp_path, "c-1")


def test_the_reading_starts_again_from_the_front_after_a_ring_is_laid(monkeypatch, tmp_path):
    """The first member's story depends on the third's and nothing else
    stands on anything: the second is laid, the reading starts again from
    the front, and the third — waited on — follows before the first:
    second, third, first, fourth, where the mark e3dcfacd answers second,
    third, fourth, first (the reading walked on instead of starting
    again)."""
    from vsdd.gates import release as RL

    _stub_hub(monkeypatch,
              ["first", "second", "third", "fourth"],
              {"S-1.01": ("first", ["S-3.01"]), "S-2.01": ("second", []),
               "S-3.01": ("third", []), "S-4.01": ("fourth", [])},
              ["S-1.01", "S-2.01", "S-3.01", "S-4.01"])
    assert RL.hub_members(tmp_path, "c-1") == \
        ["second", "third", "first", "fourth"], RL.hub_members(tmp_path, "c-1")


def test_the_reading_keeps_the_closures_order_against_the_manifest(monkeypatch, tmp_path):
    """co-final-product-308-r3-C1-2: the hub's manifest lists web before api
    and the closures' records stand api's story first — with no dependency
    between them the members keep the closures' order: api, web, where a
    reading taken in the manifest's order answers web, api."""
    from vsdd.gates import release as RL

    _stub_hub(monkeypatch,
              ["web", "api"],
              {"S-1.01": ("api", []), "S-2.01": ("web", [])},
              ["S-1.01", "S-2.01"])
    assert RL.hub_members(tmp_path, "c-1") == ["api", "web"], \
        RL.hub_members(tmp_path, "c-1")


def test_a_ring_is_laid_in_the_closures_order_against_the_manifest(monkeypatch, tmp_path):
    """co-final-product-308-r3-C1-2: the manifest against the closures
    again, api and web now on each other — one ring, laid in the closures'
    order: api, web, where the ring's members laid in the manifest's order
    answer web, api."""
    from vsdd.gates import release as RL

    _stub_hub(monkeypatch,
              ["web", "api"],
              {"S-1.01": ("api", ["S-2.01"]), "S-2.01": ("web", ["S-1.01"])},
              ["S-1.01", "S-2.01"])
    assert RL.hub_members(tmp_path, "c-1") == ["api", "web"], \
        RL.hub_members(tmp_path, "c-1")


def test_the_ready_ring_goes_by_its_first_member(monkeypatch, tmp_path):
    """co-final-product-308-r3-C1-2: a and c stand on each other, b on
    nothing — the ring of a and c waits on no member outside it and goes
    first, laid in the closures' order: a, c, b, where the ready ring taken
    by its last member answers b, a, c."""
    from vsdd.gates import release as RL

    _stub_hub(monkeypatch,
              ["a", "b", "c"],
              {"S-1.01": ("a", ["S-3.01"]), "S-2.01": ("b", []),
               "S-3.01": ("c", ["S-1.01"])},
              ["S-1.01", "S-2.01", "S-3.01"])
    assert RL.hub_members(tmp_path, "c-1") == ["a", "c", "b"], \
        RL.hub_members(tmp_path, "c-1")


def test_a_dependency_on_a_second_delivered_story_holds_the_member_back_through_its_member(tmp_path):
    """ORCH-1577's open part: api's delivered story depends on web's SECOND
    delivered story S-2.02, and web's own stories depend on nothing — web
    first, api second, where a map that holds the members' first delivered
    stories alone answers api first (measured under that break)."""
    from tests.unit.hub_run_project import release_hub
    from vsdd.gates import release as RL

    hub, cycle = release_hub(tmp_path)
    _retie(hub, "depends_on: [S-2.02]", "")
    _write_story_file(hub, "S-2.02", "web", cycle, delivered=True)
    assert RL.hub_members(hub, cycle) == ["web", "api"], \
        RL.hub_members(hub, cycle)


def test_a_delivered_story_whose_repo_names_no_member_holds_no_member_back(tmp_path):
    """ORCH-1667: a third delivered story of the cycle whose ``repo`` names
    no member of the hub is passed over — api's story depends on it and api
    is not held back: the answer is api, web and holds no such name, where
    the check taken out names the member the hub does not have and holds
    api behind it."""
    from tests.unit.hub_run_project import release_hub
    from vsdd.gates import release as RL

    hub, cycle = release_hub(tmp_path)
    _retie(hub, "depends_on: [S-3.01]", "")
    _write_story_file(hub, "S-3.01", "ghost", cycle, delivered=True)
    answer = RL.hub_members(hub, cycle)
    assert answer == ["api", "web"], answer
    assert "ghost" not in answer, answer


def _oracle(members, stories, closure_ids):
    """The oracle of the property: the first permutation of the members, in
    the closures' order, in which every member stands behind every member
    of another ring it waits on and every ring stands together in the
    closures' order. The rings are a plain reachability of its own: a
    member waits on another where one of its delivered stories depends on a
    delivered story of that other member."""
    from itertools import permutations

    story_member = {sid: stories[sid][0] for sid in closure_ids
                    if stories[sid][0] in members}
    edges = {m: set() for m in members}
    for sid in closure_ids:
        repo, deps = stories[sid]
        if repo not in edges:
            continue
        for dep in deps:
            other = story_member.get(dep, "")
            if other and other != repo:
                edges[repo].add(other)
    reach = {}
    for m in members:
        seen = set()
        frontier = [m]
        while frontier:
            for nxt in edges[frontier.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    frontier.append(nxt)
        reach[m] = seen
    ring_of = {m: frozenset(x for x in members
                            if x == m or (x in reach[m] and m in reach[x]))
               for m in members}
    index = {m: i for i, m in enumerate(members)}
    for perm in permutations(members):
        pos = {m: i for i, m in enumerate(perm)}
        good = True
        for m in members:
            block = sorted(pos[x] for x in ring_of[m])
            if block != list(range(block[0], block[0] + len(block))):
                good = False
                break
            laid = [perm[p] for p in block]
            if [index[x] for x in laid] != sorted(index[x] for x in laid):
                good = False
                break
        if not good:
            continue
        for m in members:
            for w in edges[m]:
                if ring_of[w] != ring_of[m] and pos[w] > pos[m]:
                    good = False
                    break
            if not good:
                break
        if good:
            return list(perm)
    raise AssertionError("no permutation of the members keeps the rule")


def test_the_order_over_every_graph_of_one_to_four_members(monkeypatch, tmp_path):
    """The property of the order, held over every graph: one to four
    members, every set of edges between members and every set of members
    that hold a second delivered story on their own first one — 2 + 16 +
    512 + 65,536 graphs, each answered by ``hub_members`` and compared with
    the oracle, which is not the product's walk. Every graph is answered
    twice, once with the hub's manifest standing as the closures do and
    once with it reversed against them — the answer reads the closures
    alone and answers the same both times (co-final-product-308-r3-C1-2).
    The test names the first graph that differs, its edges and both
    answers. Measured on the mark e3dcfacd, 2026-12-08: 24,392 of the
    66,066 graphs differed (88 of 512 with three members, 24,304 of 65,536
    with four)."""
    import vsdd.config
    import vsdd.hub
    import vsdd.state.artifacts as artifacts
    import vsdd.state.cycles as cycles
    from vsdd.gates import release as RL

    world: dict = {}

    class _Config:
        pass

    class _Meta:
        def __init__(self, frontmatter):
            self.frontmatter = frontmatter

    monkeypatch.setattr(vsdd.config, "load", lambda path: _Config())
    monkeypatch.setattr(vsdd.hub, "is_hub", lambda config: True)
    monkeypatch.setattr(vsdd.hub, "names",
                        lambda config: list(world["members"]))
    monkeypatch.setattr(cycles, "closures_list",
                        lambda project, cycle:
                        [dict(one) for one in world["closures"]])
    monkeypatch.setattr(artifacts, "load_artifact",
                        lambda project, story: _Meta({
                            "repo": world["stories"][story][0],
                            "depends_on": list(world["stories"][story][1])}))

    def answer(members, stories, closure_ids):
        sha = "1" * 40
        world["members"] = members
        world["stories"] = stories
        world["closures"] = [
            {"workflow": "story", "subject": sid, "state": "closed",
             "delivery": {"merged_sha": sha}} for sid in closure_ids]
        return RL.hub_members(tmp_path, "c-1")

    for n in (1, 2, 3, 4):
        members = [f"m{i}" for i in range(1, n + 1)]
        pairs = [(i, j) for i in range(n) for j in range(n) if i != j]
        for mask in range(1 << len(pairs)):
            edges = [pairs[b] for b in range(len(pairs)) if mask >> b & 1]
            for seconds in range(1 << n):
                stories = {}
                closure_ids = []
                for i, name in enumerate(members):
                    first = f"S-{i + 1}.01"
                    stories[first] = (
                        name, [f"S-{j + 1}.01" for a, j in edges if a == i])
                    closure_ids.append(first)
                for i, name in enumerate(members):
                    if (seconds >> i) & 1:
                        second = f"S-{i + 1}.02"
                        stories[second] = (name, [f"S-{i + 1}.01"])
                        closure_ids.append(second)
                got = answer(members, stories, closure_ids)
                want = _oracle(members, stories, closure_ids)
                assert got == want, (
                    f"the members {members} with the waiting edges {edges} "
                    f"and the second stories {bin(seconds)}: hub_members "
                    f"answers {got}, the oracle answers {want}")
                against = answer(list(reversed(members)), stories,
                                 closure_ids)
                assert against == want, (
                    f"the members {members} with the waiting edges {edges} "
                    f"and the second stories {bin(seconds)}, the hub's "
                    f"manifest reversed against the closures: hub_members "
                    f"answers {against}, the oracle answers {want}")
