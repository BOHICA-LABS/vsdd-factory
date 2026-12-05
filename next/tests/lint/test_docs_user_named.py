"""dn: the page facts a named tree thing holds (docs-user-2 plan 1.4, 5.1,
7; OR-5; RESOLUTIONS-docs R7).

``origin_headings``: under ``## Refused runs`` of ``docs/troubleshooting.md``
one ``### origin/<code>`` heading for each code of
``vsdd.state.origin_refusal.ALL_CODES``, none more — the heading a refusal's
pointer names (W4). ``origin_plain``: no entry holds a state that is no code,
a path or a digest, measured as the header of the codes table measures the
message; the codes that are not the person's doing are marked as such, and
no entry leans on the start-line placeholder the messages fill. ``scripts``:
one ``### /vsdd-factory:<stem>`` subsection under "The commands" of
``docs/running-the-pipeline.md`` for each workflow script the generator's
``workflows`` gives, none more. ``rules``: the closed list of rule ids under
"Tuning a rule" of ``docs/configuration.md`` is ``vsdd.hooks.registry.RULES``
(read here), so a rule the registry gains or loses turns the list false
loudly. Two named page facts: the migration link under "Old state found",
and the refused-at-its-first-step pointer under "Where a run stops".

Everything read here is code on the base: nothing skips. Each test judges
the page first, then shows the same judgement biting on a copy. The
``origin_refusal`` import is the interface: a tree where it cannot be
imported fails loudly, and an empty ``ALL_CODES`` is never a pass.
"""

from __future__ import annotations

import importlib.util
import re
import sys
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
DOC = NEXT / "docs"

#: A suite that arrives without ``-B`` still leaves no bytecode in the
#: plugin's package (the lint tier's own rule).
sys.dont_write_bytecode = True

_spec = importlib.util.spec_from_file_location("vsdd_gr_dn", NEXT / "tools" / "gen_reference.py")
GR = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(GR)


def _rf():
    """The refusals module, imported through the plugin's package: the
    import error is the test's failure, never a pass (5.1)."""
    package = str(PLUGIN / "py")
    if package not in sys.path:
        sys.path.insert(0, package)
    from vsdd.state import origin_refusal as rf

    return rf


def _registry():
    """The rule registry, imported the same way: the closed list the
    configuration page states is the registry's, read here and never
    spelled again (a rule a later wave adds must be joined by the page)."""
    package = str(PLUGIN / "py")
    if package not in sys.path:
        sys.path.insert(0, package)
    from vsdd.hooks import registry

    return registry


def _page(name: str) -> str:
    return (DOC / name).read_text(encoding="utf-8")


def _section(text: str, title: str) -> str:
    """The text under ``## <title>`` to the next ``## `` heading or the
    end of the page."""
    head = text.split(f"## {title}\n", 1)
    assert len(head) == 2, f"no section ## {title}"
    body = head[1]
    following = re.search(r"(?m)^## ", body)
    if following:
        body = body[: following.start()]
    return body


_ORIGIN_HEAD = re.compile(r"(?m)^### origin/([A-Za-z0-9_-]+)\s*$")
_ANY_ORIGIN_HEAD = re.compile(r"(?m)^### (.+)$")
_ORIGIN_TAG = re.compile(r"origin/[A-Za-z0-9_-]+")
_HEX_RUN = re.compile(r"[0-9a-fA-F]{16,}")

_POINTER_PAGE = "docs/troubleshooting.md"

#: The mark OD asks of the codes that are not the person's doing, the codes
#: that carry it, and the placeholder the messages fill away from the page.
_NOT_YOURS = "not caused by anything you did"
_MARKED = ("not_shipped", "no_reference", "records_disagree", "launch_not_seen")
_START_LINE = "the start line"

#: OD marks ``records_disagree`` and ``launch_not_seen`` only "met again by
#: a run started by its command": their mark stands in that sentence, not
#: beside it. And the phrase of session_cleared the page owes the person.
_MET_AGAIN = "refused with this code too"
_MET_AGAIN_ONLY = ("records_disagree", "launch_not_seen")
_REQUIRED_PHRASES = {"session_cleared": ("clear command",)}

#: The migration link under "Old state found", and the pointer to "Your own
#: workflows" that stands the refused-at-its-first-step sentence alone.
_MIGRATION_LINK = "[docs/migrating-from-rc.md](migrating-from-rc.md)"
_FIRST_STEP = "refused at its first step; see Your own workflows"

#: The intro of ## Refused runs: where refusals are listed, how a refusal
#: begins, and the aside that keeps the order of cause and remedy free —
#: dp::mentions only catches a wrong command, never a missing one.
_INTRO_FACTS = (
    "vsdd events recent --type origin.refused",
    "starts with the tag",
    "remedy first",
)

#: What the intro must not hold (WR-docs-user-2-C2-1): the old-order
#: sentence the fix of WR-docs-user-2-4 removed said the order of cause and
#: remedy is fixed everywhere, which the remedy-first aside denies. Neither
#: phrase of it may come back beside the intro.
_INTRO_ABSENT = ("reads the same everywhere", "the cause, then the remedy")

#: What the maintain subsection says about its delivered fixes (the spec's
#: routing of a maintenance fix story), and the facts ## On a schedule says
#: the scheduled line rests on (ORCH-282): the plugin installed and
#: enabled, with its link, and each scheduler's bare PATH beside its name —
#: cron's judged beside cron, launchd's beside launchd, never one inside
#: the other (WR-docs-user-2-1) — with the instruction that puts the
#: person's PATH into both schedulers.
_MAINTAIN_VERIFY = "go on through `/vsdd-factory:verify`"
_INSTALL_CLAIM = "installed and enabled for the project"
_SCHEDULER_FACTS = (
    "cron with `PATH=/usr/bin:/bin`",
    "launchd with `PATH=/usr/bin:/bin:/usr/sbin:/sbin`",
    'echo "$PATH"',
)


def _subsection(section: str, stem: str) -> str:
    """The body of one ``### /vsdd-factory:<stem>`` subsection, to the next
    ``### `` heading."""
    body = section.split(f"### /vsdd-factory:{stem}\n", 1)
    assert len(body) == 2, f"no subsection ### /vsdd-factory:{stem}"
    body = body[1]
    following = re.search(r"(?m)^### ", body)
    if following:
        body = body[: following.start()]
    return body


def _schedule_problems(flat: str) -> list[str]:
    """The facts ## On a schedule owes: the install claim with its link in
    the sentence that holds it, and each scheduler's bare PATH beside its
    name with the instruction to copy the terminal's PATH."""
    problems: list[str] = []
    if _INSTALL_CLAIM not in flat:
        problems.append(
            "the section does not say the plugin is installed and enabled for the project")
        return problems
    sentences = re.split(r"(?<=\.)\s+", flat)
    install = [s for s in sentences if _INSTALL_CLAIM in s]
    if not any("getting-started.md" in s for s in install):
        problems.append("the install sentence does not link getting-started.md")
    for fact in _SCHEDULER_FACTS:
        if fact not in flat:
            problems.append(f"the section does not hold {fact!r}")
    return problems


def _entries(section: str) -> dict[str, str]:
    """The entries under ``## Refused runs``, each code's heading stripped:
    a heading a line that begins ``### origin/``, to the line's end (5.4)."""
    found: dict[str, str] = {}
    code = None
    body: list[str] = []
    for line in section.splitlines():
        head = _ANY_ORIGIN_HEAD.match(line)
        if head:
            if code is not None:
                found[code] = "\n".join(body)
            name = head.group(1)
            code = name[len("origin/"):] if name.startswith("origin/") else name
            body = []
        elif code is not None and not line.startswith(("## ", "### ")):
            body.append(line)
    if code is not None:
        found[code] = "\n".join(body)
    return found


def _heading_problems(section: str, codes: list[str]) -> list[str]:
    problems: list[str] = []
    found = _ORIGIN_HEAD.findall(section)
    wanted = sorted(codes)
    if sorted(found) != wanted:
        missing = sorted(set(wanted) - set(found))
        strange = sorted(set(found) - set(wanted))
        doubled = sorted({c for c in found if found.count(c) > 1})
        if missing:
            problems.append(f"the entries miss the codes {missing}")
        if strange:
            problems.append(f"the entries hold headings that are no code: {strange}")
        if doubled:
            problems.append(f"the entries hold a code twice: {doubled}")
    return problems


def _plain_problems(entries: dict[str, str], states_no_code: set[str]) -> list[str]:
    """The entries speak in plain words: no state that is no code, no path
    (a slash outside the ``origin/<code>`` tag) and no digest, the last two
    as the codes table's header measures them for the message (R7)."""
    problems: list[str] = []
    for code in sorted(entries):
        body = entries[code]
        for state in sorted(states_no_code):
            if re.search(r"\b%s\b" % re.escape(state), body):
                problems.append(
                    f"origin/{code}: names the state {state}, which is no code")
        without_tags = _ORIGIN_TAG.sub("", body)
        if "/" in without_tags:
            hit = without_tags.strip()[without_tags.strip().find("/"):]
            problems.append(f"origin/{code}: holds a path ({hit[:40]!r})")
        digest = _HEX_RUN.search(body)
        if digest:
            problems.append(f"origin/{code}: holds a digest ({digest.group(0)!r})")
    return problems


def _flat(text: str) -> str:
    """The text as one line, so a judgement does not turn on where the
    page's lines wrap."""
    return " ".join(text.split())


def _mark_problems(entries: dict[str, str]) -> list[str]:
    """OD: the codes that are not the person's doing are marked as such —
    and for the two codes OD marks only "met again by a run started by its
    command", the mark stands in that sentence, not beside it. No entry
    leans on the placeholder the messages fill ('the start line', of any
    case), and the phrases named entries owe the person stand."""
    problems: list[str] = []
    for code in _MARKED:
        body = _flat(entries.get(code, ""))
        if _NOT_YOURS not in body:
            problems.append(
                f"origin/{code}: does not say the cause is not the person's doing")
    for code in _MET_AGAIN_ONLY:
        body = _flat(entries.get(code, ""))
        if not re.search(r"%s[^.]*%s" % (re.escape(_MET_AGAIN), re.escape(_NOT_YOURS)),
                         body):
            problems.append(
                f"origin/{code}: the mark does not stand in the met-again sentence "
                f"(“…{_MET_AGAIN}…, that is {_NOT_YOURS}”)")
        # WR-docs-user-2-C2-1: the mark stands in the met-again sentence and
        # nowhere else of the entry — a sentence beside it that pardons the
        # code outright contradicts the met-again advice again. The walk
        # compares casefolded text (r1-C1-1): a pardon that begins its
        # sentence with a capital — 'Not caused by anything you did…' — is
        # judged like one in mid-sentence, as the placeholder check already
        # reads any case.
        for sentence in re.split(r"(?<=[.:])\s+", body):
            low = sentence.casefold()
            if _NOT_YOURS in low and _MET_AGAIN not in low:
                problems.append(
                    f"origin/{code}: a sentence beside the met-again one says "
                    f"the cause is {_NOT_YOURS}")
    for code, phrases in _REQUIRED_PHRASES.items():
        body = _flat(entries.get(code, ""))
        for phrase in phrases:
            if phrase not in body:
                problems.append(
                    f"origin/{code}: does not say the session was cleared "
                    f"with the {phrase}")
    for code in sorted(entries):
        if _START_LINE in _flat(entries[code]).casefold():
            problems.append(f"origin/{code}: leans on the start-line placeholder")
    return problems


def _presence_problems(section: str, needle: str, label: str) -> list[str]:
    return [] if needle in _flat(section) else [label]


_TUNED_SPAN = re.compile(r"The rules of the table are (.*?);", re.DOTALL)


def _tuned_ids(section: str) -> list[str]:
    """The rule ids of the closed list under Tuning a rule, in the page's
    order."""
    span = _TUNED_SPAN.search(section)
    assert span is not None, "no closed rule list under Tuning a rule"
    return re.findall(r"`([^`]+)`", span.group(1))


def _rule_list_problems(told: list[str], wanted: list[str]) -> list[str]:
    problems: list[str] = []
    if sorted(set(told)) != sorted(wanted):
        missing = sorted(set(wanted) - set(told))
        strange = sorted(set(told) - set(wanted))
        if missing:
            problems.append(f"the list misses the registry's rules {missing}")
        if strange:
            problems.append(f"the list names rules the registry does not hold: {strange}")
    doubled = sorted({name for name in told if told.count(name) > 1})
    if doubled:
        problems.append(f"the list names a rule twice: {doubled}")
    return problems


class TestOriginHeadings(unittest.TestCase):
    """dn::origin_headings: a heading a code, none more (OR-5)."""

    def test_one_heading_a_code(self):
        rf = _rf()
        codes = list(rf.ALL_CODES)
        self.assertTrue(codes,
                        "RF.ALL_CODES is empty: the entries are judged, never passed on none")
        self.assertEqual(
            (DOC / "troubleshooting.md").relative_to(NEXT).as_posix(), _POINTER_PAGE,
            "the entries stand on the page the refusal's pointer names")
        section = _section(_page("troubleshooting.md"), "Refused runs")
        problems = _heading_problems(section, codes)
        self.assertEqual(problems, [])
        # The same judgement bites on a copy: a code dropped, a state that is
        # no code, a code twice.
        first = rf.ALL_CODES[0]
        dropped = section.replace(f"### origin/{first}\n", "", 1)
        self.assertNotEqual(dropped, section, "the heading to drop stands")
        self.assertTrue(_heading_problems(dropped, codes),
                        f"the entries of a copy without origin/{first} are judged")
        added = section + "\n### origin/several_ties\n\nA state that is no code.\n"
        self.assertTrue(_heading_problems(added, codes),
                        "the entries of a copy with a strange heading are judged")
        doubled = section.replace(f"### origin/{first}\n", f"### origin/{first}\n### origin/{first}\n", 1)
        self.assertTrue(_heading_problems(doubled, codes),
                        "the entries of a copy with a code twice are judged")


class TestOriginPlain(unittest.TestCase):
    """dn::origin_plain: the entries' words are plain (R7)."""

    def test_the_entries_hold_plain_words(self):
        rf = _rf()
        states_no_code = set(rf.STATE_CODES) - set(rf.ALL_CODES)
        self.assertTrue(states_no_code, "the codes table holds states that are no code")
        section = _section(_page("troubleshooting.md"), "Refused runs")
        entries = _entries(section)
        self.assertEqual(sorted(entries), sorted(rf.ALL_CODES),
                         "an entry a code: the entries and the codes answer to each other")
        problems = _plain_problems(entries, states_no_code)
        self.assertEqual(problems, [])
        # A copy whose records entry names a state that is no code is judged.
        poisoned = dict(entries)
        poisoned["records_disagree"] = poisoned["records_disagree"] + \
            "\nThe missed state behind it here is no_saved_copy.\n"
        bitten = _plain_problems(poisoned, states_no_code)
        self.assertTrue(any("no_saved_copy" in problem for problem in bitten),
                        "an entry with a state that is no code is judged")

    def test_an_entry_with_a_path_or_digest_is_judged(self):
        rf = _rf()
        states_no_code = set(rf.STATE_CODES) - set(rf.ALL_CODES)
        section = _section(_page("troubleshooting.md"), "Refused runs")
        entries = _entries(section)
        for injection, label in (
            ("\nRead the record at .factory/records/one.json.\n", "path"),
            ("\nThe verdict digest is 0f1e2d3c4b5a6978deadbeefcafe0123.\n", "digest"),
        ):
            wounded = dict(entries)
            wounded["unreadable"] = wounded["unreadable"] + injection
            bitten = _plain_problems(wounded, states_no_code)
            self.assertTrue(any(label in problem for problem in bitten),
                            f"an entry with a {label} is judged")

    def test_the_codes_that_are_no_ones_doing_are_marked(self):
        """OD: not_shipped, no_reference, records_disagree and
        launch_not_seen say the cause is not the person's, and no entry
        leans on the start-line placeholder."""
        rf = _rf()
        for code in _MARKED:
            self.assertIn(code, rf.ALL_CODES, f"origin/{code} is a code of the table")
        section = _section(_page("troubleshooting.md"), "Refused runs")
        entries = _entries(section)
        problems = _mark_problems(entries)
        self.assertEqual(problems, [])
        # The same judgement bites on a copy whose no_reference lost the
        # mark, and on one that leans on the placeholder again.
        wounded = dict(entries)
        wounded["no_reference"] = "Something is wrong with the install. Run vsdd doctor."
        self.assertTrue(any("no_reference" in problem
                            for problem in _mark_problems(wounded)),
                        "an entry without the mark is judged")
        wounded = dict(entries)
        wounded["not_shipped"] = wounded["not_shipped"] + \
            " The way back is the start line, in a new session."
        self.assertTrue(any("placeholder" in problem
                            for problem in _mark_problems(wounded)),
                        "an entry that leans on the placeholder is judged")

    def test_the_marks_of_records_and_launch_stand_in_the_met_again_sentence(self):
        """OD marks records_disagree and launch_not_seen only "met again by
        a run started by its command": each mark stands in the sentence
        that holds 'refused with this code too', and the entry keeps a
        sentence besides it that says what to do without the mark."""
        section = _section(_page("troubleshooting.md"), "Refused runs")
        entries = _entries(section)
        for code in _MET_AGAIN_ONLY:
            self.assertIn(code, _rf().ALL_CODES,
                          f"origin/{code} is a code of the table")
            body = _flat(entries[code])
            self.assertIn(_MET_AGAIN, body, f"origin/{code} holds the met-again sentence")
        problems = _mark_problems(entries)
        self.assertEqual(problems, [])
        # The same judgement bites on a copy whose mark was moved before
        # the met-again sentence — the entry contradicts itself: an
        # unconditional pardon, then advice that reads of a rule switched
        # off.
        for code in _MET_AGAIN_ONLY:
            wounded = dict(entries)
            wounded[code] = (f"{_NOT_YOURS.capitalize()} whatsoever. Start the run "
                             "again by its command. If a run started that way is "
                             "refused with this code too, `vsdd doctor` shows "
                             "what is wrong.")
            self.assertTrue(any(code in problem
                                for problem in _mark_problems(wounded)),
                            f"a copy of origin/{code} with the mark beside the "
                            "met-again sentence is judged")
        # The same judgement reaches the two shapes an unconditional pardon
        # beside the kept met-again sentence takes in the wild: the phrase
        # in mid-sentence, and the phrase capitalised at the start of its
        # sentence — the walk casefolds, so both are judged (r1-C1-1; the
        # in-file copies once saw only the mid-sentence one).
        for code in _MET_AGAIN_ONLY:
            wounded = dict(entries)
            wounded[code] = entries[code] + \
                " The miss beside it is not caused by anything you did."
            self.assertTrue(any(code in problem
                                for problem in _mark_problems(wounded)),
                            f"a copy of origin/{code} with a lowercase pardon "
                            "beside the met-again sentence is judged")
            wounded = dict(entries)
            wounded[code] = (f"{_NOT_YOURS.capitalize()}, whatever the run's "
                             "history says. " + entries[code])
            self.assertTrue(any(code in problem
                                for problem in _mark_problems(wounded)),
                            f"a copy of origin/{code} with a capitalised pardon "
                            "beside the met-again sentence is judged")

    def test_the_session_cleared_entry_says_how(self):
        """session_cleared tells the person how the session came to be
        cleared: with the clear command."""
        section = _section(_page("troubleshooting.md"), "Refused runs")
        entries = _entries(section)
        problems = _mark_problems(entries)
        self.assertEqual(problems, [])
        # The same judgement bites on a copy with the how struck.
        wounded = dict(entries)
        wounded["session_cleared"] = \
            wounded["session_cleared"].replace("with the clear command", "")
        self.assertTrue(_mark_problems(wounded),
                        "a copy without the clear-command how is judged")


class TestScripts(unittest.TestCase):
    """dn::scripts: a subsection a workflow script, none more."""

    def test_one_subsection_a_workflow(self):
        stems = [entry["name"] for entry in GR.workflows(PLUGIN)]
        self.assertTrue(stems, "the generator reads no workflow script: its exit is the failure")
        section = _section(_page("running-the-pipeline.md"), "The commands")
        for stem in stems:
            found = len(re.findall(
                r"(?m)^### /vsdd-factory:%s\s*$" % re.escape(stem), section))
            self.assertEqual(
                found, 1,
                f"the commands hold {found} subsections ### /vsdd-factory:{stem}, one wanted")
        every = re.findall(r"(?m)^### /vsdd-factory:([A-Za-z0-9_-]+)\s*$", section)
        self.assertEqual(sorted(every), sorted(stems),
                         "the commands hold a subsection for no script the tree does not ship")
        # The same judgement bites on a copy with a subsection removed.
        dropped = section.replace(f"### /vsdd-factory:{stems[0]}\n", "", 1)
        bitten = re.findall(r"(?m)^### /vsdd-factory:([A-Za-z0-9_-]+)\s*$", dropped)
        self.assertNotEqual(sorted(bitten), sorted(stems),
                            f"the copy without /vsdd-factory:{stems[0]} is judged")


class TestTunedRules(unittest.TestCase):
    """dn::rules: the closed list of rule ids under Tuning a rule is the
    registry's own (plan 1.1) — a rule the registry gains or loses turns
    the list false loudly, not silently."""

    def test_the_tuning_list_is_the_registry_s(self):
        rules = _registry()
        wanted = sorted(rule.id for rule in rules.RULES)
        self.assertTrue(wanted, "the registry holds no rule")
        section = _section(_page("configuration.md"), "Tuning a rule")
        problems = _rule_list_problems(_tuned_ids(section), wanted)
        self.assertEqual(problems, [])
        self.assertIn("reference/rules.md", section,
                      "the list hands each rule's reading to the generated page")
        # The same judgement bites on a copy with one id gone from the list.
        told = _tuned_ids(section)
        self.assertTrue(_rule_list_problems(told[:-1], wanted),
                        "a copy with a rule dropped from the list is judged")


class TestNamedPages(unittest.TestCase):
    """dn: the named page facts of plan 1.1 that a test has to hold."""

    def test_old_state_found_links_the_migration_page(self):
        section = _section(_page("troubleshooting.md"), "Old state found")
        problems = _presence_problems(
            section, _MIGRATION_LINK, "Old state found does not link the migration page")
        self.assertEqual(problems, [])
        # The same judgement bites on a copy with the link gone.
        bitten = _presence_problems(section.replace(_MIGRATION_LINK, " ", 1),
                                    _MIGRATION_LINK, "unused")
        self.assertTrue(bitten, "a copy without the link is judged")

    def test_where_a_run_stops_points_at_your_own_workflows(self):
        section = _flat(_section(_page("running-the-pipeline.md"), "Where a run stops"))
        problems = _presence_problems(
            section, _FIRST_STEP,
            "Where a run stops does not point the improvised run at Your own workflows")
        self.assertEqual(problems, [])
        # The same judgement bites on a copy with the pointer gone.
        bitten = _presence_problems(section.replace(_FIRST_STEP, " ", 1),
                                    _FIRST_STEP, "unused")
        self.assertTrue(bitten, "a copy without the pointer is judged")

    def test_the_refused_runs_intro_says_where_refusals_are_listed(self):
        """The intro holds the event-log command, says how a refusal begins
        (the tag), and keeps the remedy-first aside — no entry claims the
        cause always comes before the remedy."""
        section = _section(_page("troubleshooting.md"), "Refused runs")
        intro = _flat(section.split("### ", 1)[0])
        problems = _presence_problems(
            intro, _INTRO_FACTS[0],
            "the refused-runs intro does not say refusals are listed with "
            "vsdd events recent --type origin.refused")
        for fact in _INTRO_FACTS[1:]:
            problems.extend(_presence_problems(
                intro, fact,
                f"the refused-runs intro does not say a refusal {fact}"))
        self.assertEqual(problems, [])
        # The same judgement bites on copies with a fact gone.
        for fact in _INTRO_FACTS:
            bitten = _presence_problems(_flat(intro.replace(fact, " ", 1)),
                                        fact, "unused")
            self.assertTrue(bitten, f"a copy without {fact!r} is judged")
        # And the old-order sentence must not come back beside the intro:
        # neither phrase of it is the intro's (WR-docs-user-2-C2-1).
        absence = [f"the intro says a refusal {phrase!r}"
                   for phrase in _INTRO_ABSENT if phrase in intro]
        self.assertEqual(absence, [])
        restored = _flat(intro + " A refusal reads the same everywhere: "
                                 "the tag with the cause, then the remedy.")
        bitten_absence = [phrase for phrase in _INTRO_ABSENT
                          if phrase in restored]
        self.assertEqual(
            bitten_absence, list(_INTRO_ABSENT),
            "a copy with the old-order sentence beside the intro is judged")

    def test_maintains_delivered_fixes_go_on_through_verify(self):
        """The maintain subsection says where its delivered fixes go:
        through /vsdd-factory:verify to the release decision."""
        section = _section(_page("running-the-pipeline.md"), "The commands")
        body = _flat(_subsection(section, "maintain"))
        problems = _presence_problems(
            body, _MAINTAIN_VERIFY,
            "the maintain subsection does not say its fixes go on through "
            "/vsdd-factory:verify")
        self.assertEqual(problems, [])
        # The same judgement bites on a copy with the routing gone.
        bitten = _presence_problems(body.replace(_MAINTAIN_VERIFY, " ", 1),
                                    _MAINTAIN_VERIFY, "unused")
        self.assertTrue(bitten, "a copy without the routing is judged")

    def test_on_a_schedule_names_what_the_line_rests_on(self):
        """ORCH-282 (a), held: the section says the line rests on the
        plugin being installed and enabled for the project, with the link
        to getting-started.md in that sentence; and the bare-PATH
        paragraph names both schedulers' bare PATH and puts the person's
        own PATH (echo "$PATH") into them."""
        flat = _flat(_section(_page("running-the-pipeline.md"), "On a schedule"))
        problems = _schedule_problems(flat)
        self.assertEqual(problems, [])
        # The same judgement bites on a copy without the install sentence…
        sentences = re.split(r"(?<=\.)\s+", flat)
        dropped_install = " ".join(
            s for s in sentences if _INSTALL_CLAIM not in s)
        self.assertTrue(_schedule_problems(dropped_install),
                        "a copy without the install sentence is judged")
        # …and on a copy with any one scheduler fact gone, its own copy a
        # fact: cron's bare PATH beside cron, launchd's beside launchd,
        # echo "$PATH" beside the instruction (WR-docs-user-2-1).
        for fact in _SCHEDULER_FACTS:
            self.assertTrue(_schedule_problems(flat.replace(fact, " ", 1)),
                            f"a copy without {fact!r} is judged")


if __name__ == "__main__":
    unittest.main()
