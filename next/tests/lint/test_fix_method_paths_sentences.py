"""The two lints of fix-method-paths (ORCH-131 and the rider ORCH-200).

Both lints read the tree: the registry (py/vsdd/policy/artifacts.toml)
compiled by the plugin's own code, the skeletons under templates/, and the
method texts. Nothing is typed: the identifier-less kinds, their closed
frontmatter sets, their skeletons and the methods that cite them are all
derived, so a later kind or method enters the walk as it lands.

- The placement sentence (ORCH-131). A method whose numbered steps cite the
  skeleton of a kind with no ``id`` cell carries, in the very step that
  ends with the common planner sentence, the sentence
  verification-assessment has carried since fix-ingest-verify: its file or
  files go under the directory the task gives, ``vsdd path`` is not asked
  for them and no identifier is made for them. The sentence names the files
  by the names the method's own steps give, and names no file of a kind
  that HAS an identifier (a kind with one keeps the common sentence).
  On the base the walk owed eleven methods: the ten of the round plus
  verification-assessment, which already carried the sentence (measured on
  ae4974cd, 2026-12-03).

- The closed-set words (ORCH-200, the rider). A method that cites the
  skeleton of a kind whose frontmatter key is a closed set the skeleton
  leaves empty names the key: with every word of the set when the method
  carries an ``is one (word) of`` clause, whichever wording of the clause,
  and with at least one word where it fixes the choice. In the fallback,
  each match of the key is judged since co-tests-late-a by its sentence
  AND by the window of the match -- the match and the 140 characters
  after it -- either half enough to refuse, each counted as whole words:
  a zone that holds the key and ``one of``, or two or more words of the
  set -- backticked or bare -- is a list of choices and must hold every
  word; only a ``key: word`` span and a zone with exactly one word of
  the set count as a fixed value. A word of a clause the registry does
  not hold fails, as does an optional key whose clause does not say it
  may stay empty.

Each identifier-less kind's directory is judged too: the word the kind's
glob carries after ``specs/`` (product, architecture, ux) must be the word
of the nearest ``under the <word> directory`` phrase after the kind's file
in the sentence, so a file cannot pass as placed by being listed beside a
true clause (ORCH-131, the round's second finding).

The open list of forms the walks cannot see, said here so the gap is a
fact of the record and not an oversight: a kind named in words only --
``the decision records`` with no ``decisions/`` span beside it -- names no
file span, so nothing classifies it and the sentence stays green whoever
names it that way (ORCH-131's remainder). A set word that stands bare in
prose and names no value -- ``Each property names its `method` in the
frontmatter.`` in verification-properties.md -- was refused on the base
6b39ed74 (``is a closed set the method names no word of``) and is green
since co-tests-late-a, which counts a bare word of the set wherever it
stands: the prose is read as naming the key, a third shape of prose read
as a value. And a choice of the rider's fallback whose words stand
farther out than the 140 characters the window reads after the key -- the
bare next-sentence shape
``such as `property`. The others are unit, fuzz, proof and manual.``
continued by a fourth sentence of choices -- is read only within the
window's reach; the settlement is the canonical clause of the grammar,
not more prose.
"""

from __future__ import annotations

import re
from pathlib import Path

from vsdd.state import artifacts

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
METHODS = PLUGIN / "methods"
TEMPLATES = PLUGIN / "templates"

#: The words of the common planner sentence that give a step its P2b (the
#: sentence stands word for word in every method; its code home is
#: test_agents_product_files.PLANNER_TEXT, which agents-architect reads).
COMMON_SENTENCE = "path <id> --json` prints"

#: The three phrases of the placement sentence, as verification-assessment
#: has carried it since fix-ingest-verify.
SENTENCE_MARKER = re.compile(r"ha(?:s|ve) no identifier:")
NOT_ASKED = "`vsdd path` is not asked for"
NO_IDENTIFIER_MADE = "no identifier is made for"

STEP_LINE = re.compile(r"^\d+\. ")
TEMPLATE_SPAN = re.compile(r"`templates/([A-Za-z0-9._-]+)`")
SPAN = re.compile(r"`([^`]+)`")
#: `(`assessment`, `kind: service-clones`)`: a parenthetical whose first
#: word names the kind the line's files belong to; the backticks around the
#: kind's name are accepted (`(`subsystem``).
KIND_PAREN = re.compile(r"\(`?([a-z][a-z0-9-]*)`?")
#: `method` is one word of: unit, property, ... -- and every other wording
#: of the claim (`method` is one of `unit`, ...; one word of without the
#: colon), which the first round's narrow shape let pass with a word out.
ENUM_CLAUSE = re.compile(r"`([a-z_]+)` is one (?:word )?of:?\s+([^;.]+)")
#: `origin: recovered` -- a fixation of a value, qualified or bare.
KEY_FIXATION = re.compile(r"`([a-z_]+): ([A-Za-z0-9._<-]+)`")
#: ... under the product directory the task gives; ... of the product spec
#: directory ... -- the phrase that says which specification directory a
#: file of the sentence goes under.
DIR_WORD = re.compile(r"(?:under|of) the ([a-z]+)(?: spec)? directory")


def method_texts() -> dict[str, str]:
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(METHODS.glob("*.md"))}


def step_blocks(text: str) -> list[str]:
    """The numbered steps of a method, each as its own text."""
    blocks: list[list[str]] = []
    for line in text.splitlines():
        if STEP_LINE.match(line):
            blocks.append([line])
        elif blocks:
            blocks[-1].append(line)
    return ["\n".join(block) for block in blocks]


def cited_kinds(zone: str, kinds) -> set[str]:
    """The kinds whose skeletons the zone cites."""
    out: set[str] = set()
    for template in TEMPLATE_SPAN.findall(zone):
        for name, kind in kinds.items():
            if kind.template == template:
                out.add(name)
    return out


def _stem_tokens(template_name: str) -> list[str]:
    stem = template_name.rsplit(".", 1)[0]
    return [token for token in stem.split("-") if len(token) >= 3]


def _file_spans(text: str) -> list[str]:
    return [
        span
        for span in SPAN.findall(text)
        if ("." in span or span.endswith("/")) and " " not in span
        and not span.startswith("templates/")
    ]


def _glob_tails(kind) -> list[re.Pattern]:
    """The file-name shapes of the kind's raw glob, each ``<...>`` and
    ``*`` read as any run of non-separator characters."""
    out: list[re.Pattern] = []
    for glob in (kind.raw_glob or "").split(","):
        glob = glob.strip()
        if not glob:
            continue
        tail = glob.rsplit("/", 1)[-1]
        parts = re.split(r"(<[^>]*>|\*)", tail)
        rx = "".join(
            "[^/]+" if part == "*" or part.startswith("<") else re.escape(part)
            for part in parts
        )
        out.append(re.compile(rx))
    return out


def _mint_prefixes(kind) -> list[str]:
    prefix = (kind.mint or "").split("{")[0]
    return [prefix] if prefix else []


def candidates(zone: str, kind_name: str, kind) -> set[str]:
    """The file names the steps give for ``kind_name``: the file-like spans
    bound by a parenthetical that names the kind, and the file-like spans a
    token of the kind's skeleton name is part of. A kind WITH an identifier
    binds also by its glob's file shapes and its mint's prefix, so a
    sentence that names `SS-<NN>.md`, `decisions/ADR-<NNN>.md` or
    `properties/VP-<NNN>.md` is held to speak of a kind that has one."""
    tokens = _stem_tokens(kind.template or "")
    out: set[str] = set()
    for line in zone.splitlines():
        bound = kind_name in KIND_PAREN.findall(line)
        for span in _file_spans(line):
            if bound or any(token in span for token in tokens):
                out.add(span)
    if kind.id_re is not None:
        tails = _glob_tails(kind)
        prefixes = _mint_prefixes(kind)
        for span in _file_spans(zone):
            leaf = span.rsplit("/", 1)[-1]
            if any(rx.search(span) or rx.search(leaf) for rx in tails):
                out.add(span)
            elif any(leaf.startswith(prefix) or span.startswith(prefix) for prefix in prefixes):
                out.add(span)
    return out


def placement(zone: str) -> str:
    """From the placement sentence's first words to the step's end."""
    found = SENTENCE_MARKER.search(zone)
    return zone[found.start():] if found else ""


def owed_kinds(zone: str, kinds) -> set[str]:
    return {name for name in cited_kinds(zone, kinds) if kinds[name].id_re is None}


def _dir_word_of(raw_glob: str) -> str | None:
    """The directory word the kind's glob carries after ``specs/`` --
    product, architecture or ux -- or None where the glob carries no
    concrete one (a wildcard segment, or no ``specs/`` at all)."""
    for glob in (raw_glob or "").split(","):
        parts = glob.strip().split("/")
        if "specs" in parts:
            index = parts.index("specs")
            if index + 1 < len(parts) and parts[index + 1].isalpha():
                return parts[index + 1]
    return None


#: The specification directories a placement sentence's spans live under,
#: the words the kinds' globs carry after ``specs/``.
SPEC_DIRS = ("product", "architecture", "ux")


def _classified(span: str) -> list[str]:
    """The kinds the registry's own classifier answers for a file span of a
    placement sentence, over the specification directories."""
    out: list[str] = []
    for word in SPEC_DIRS:
        kind_name = artifacts.kind_of(f".factory/specs/{word}/{span}")
        if kind_name is not None and kind_name != "_unknown" and kind_name not in out:
            out.append(kind_name)
    return out


def _glob_head(glob: str, word: str) -> str:
    """The glob with a ``*`` directory word read as the word being tried:
    the asset kind's ``.factory/specs/*/assets/...`` is a home of
    ``assets/`` under each specification directory
    (co-tests-late-a-C1-1)."""
    return glob.strip().replace(".factory/specs/*/", f".factory/specs/{word}/")


def _kinds_under(span: str) -> list:
    """The kinds of the registry whose glob begins with the span, over the
    specification directories: the homes of a span that ends in ``/``."""
    out = []
    for word in SPEC_DIRS:
        head = f".factory/specs/{word}/{span}"
        for kind in artifacts.registry().kinds.values():
            if kind in out:
                continue
            if any(_glob_head(glob, word).startswith(head)
                   for glob in (kind.raw_glob or "").split(",")):
                out.append(kind)
    return out


def _zones_with_common_sentence(texts: dict[str, str]) -> dict[str, str]:
    zones = {}
    for name, text in texts.items():
        zone = next((block for block in step_blocks(text) if COMMON_SENTENCE in block), None)
        if zone is not None:
            zones[name] = zone
    return zones


def _skeleton_empty_keys(kind) -> set[str]:
    """The keys the kind's skeleton carries with an empty value."""
    text = (TEMPLATES / kind.template).read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return set()
    empty: set[str] = set()
    for line in lines[1:]:
        if line.strip() == "---":
            break
        match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*$", line)
        if match:
            empty.add(match.group(1))
    return empty


def riders() -> list[tuple[str, str, str, list]]:
    """Every (method, kind, key, cell) the rider's rule puts in: a closed
    frontmatter set the kind's skeleton leaves empty, in a method that
    cites the skeleton."""
    kinds = artifacts.registry().kinds
    rows: list[tuple[str, str, str, list]] = []
    for name, text in method_texts().items():
        for kind_name, kind in kinds.items():
            if not kind.template or f"`templates/{kind.template}`" not in text:
                continue
            empty = _skeleton_empty_keys(kind)
            for key, cell in (kind.fm_spec or {}).items():
                if not isinstance(cell, list) or not cell:
                    continue
                if not all(isinstance(word, str) for word in cell):
                    continue
                if key in empty:
                    rows.append((name, kind_name, key, cell))
    return rows


def _enum_tokens(segment: str) -> list[str]:
    """The words of an ``is one (word) of`` segment: backticks stripped,
    the rest split on the commas and the ``or``s."""
    out: list[str] = []
    for part in segment.replace("`", "").split(","):
        for piece in part.split(" or "):
            piece = piece.strip().rstrip(".")
            if piece and " " not in piece:
                out.append(piece)
    return out


def _word_problems(name: str, kind_name: str, key: str, cell, text: str) -> list[str]:
    required = {word for word in cell if word}
    optional = "" in cell
    enums = [segment for held, segment in ENUM_CLAUSE.findall(text) if held == key]
    enum_words: set[str] = set()
    for segment in enums:
        enum_words.update(_enum_tokens(segment))
    fixed = {word for held, word in KEY_FIXATION.findall(text) if held == key}
    problems: list[str] = []
    outside = (enum_words | fixed) - required
    if outside:
        problems.append(
            f"methods/{name}.md: {kind_name}.{key} holds {sorted(outside)} "
            f"outside the registry's words {sorted(required)}"
        )
    if enums:
        missing = required - enum_words
        if missing:
            problems.append(
                f"methods/{name}.md: {kind_name}.{key} misses "
                f"{sorted(missing)} of the registry's words"
            )
        if optional and "may stay empty" not in " ".join(enums):
            problems.append(
                f"methods/{name}.md: {kind_name}.{key} may stay empty "
                "and the clause does not say so"
            )
        return problems
    mentioned: set[str] = set()
    said: list[str] = []
    # each match of the key is judged by its sentence AND by the base's
    # window -- the match plus the 140 characters after it, past the
    # sentence's end -- so a choice the base refused is refused however it
    # is split over the sentences (ORCH-200's remainder, round 2)
    sentences: list[tuple[int, str]] = []
    at = 0
    for sentence in re.split(r"(?<=\.)\s+", text):
        at = text.find(sentence, at)
        sentences.append((at, sentence))
        at += len(sentence)
    for match in re.finditer(rf"\b{re.escape(key)}\b(?!:)", text):
        home = next(
            sentence for at, sentence in sentences
            if at <= match.start() < at + len(sentence)
        )
        for zone in (home, text[match.start():match.end() + 140]):
            # ORCH-200's remainder: every word of the set counts, backticked
            # or bare, as a whole word -- a list of choices with one
            # backticked word and the rest bare is no fixed value
            words = {
                word for word in required
                if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", zone)
            }
            if "one of" in zone or len(words) >= 2:
                # a zone that claims a list of choices holds every word of
                # the registry's set, not the words it happened to keep
                missing = required - words
                if missing:
                    said.append(
                        f"methods/{name}.md: {kind_name}.{key} offers a choice "
                        f"that misses {sorted(missing)} of the registry's words"
                    )
                mentioned |= words
            elif words:
                # the one word of the set in the zone: a fixed value
                mentioned |= words
    problems.extend(dict.fromkeys(said))
    if not mentioned and not fixed:
        problems.append(
            f"methods/{name}.md: {kind_name}.{key} is a closed set the "
            "method names no word of"
        )
    return problems


def test_every_method_places_a_kind_without_an_identifier_by_its_sentence():
    """ORCH-131 (a) and (b): for every method that places files by the
    common sentence and cites the skeleton of a kind without an ``id``
    cell, the placement sentence stands in the same step and names the
    kind's files; no file of a kind WITH an identifier is named in it."""
    kinds = artifacts.registry().kinds
    problems: list[str] = []
    for name, zone in _zones_with_common_sentence(method_texts()).items():
        owed = owed_kinds(zone, kinds)
        if not owed:
            continue
        sentence = placement(zone)
        if not sentence:
            problems.append(
                f"methods/{name}.md: cites the skeleton of {sorted(owed)}, whose "
                "rows have no identifier, and carries no placement sentence"
            )
            continue
        if NOT_ASKED not in zone or NO_IDENTIFIER_MADE not in zone:
            problems.append(
                f"methods/{name}.md: the placement sentence does not say that "
                "`vsdd path` is not asked for the file and that no identifier "
                "is made for it"
            )
            continue
        for kind_name in sorted(owed):
            named = candidates(zone, kind_name, kinds[kind_name]) & set(_file_spans(sentence))
            if not named:
                problems.append(
                    f"methods/{name}.md: the placement sentence names no file of "
                    f"{kind_name}, whose row has no identifier"
                )
            expected = _dir_word_of(kinds[kind_name].raw_glob)
            if not named or expected is None:
                continue
            for span in sorted(named):
                at = sentence.find(span)
                if at < 0:
                    continue
                said = DIR_WORD.search(sentence, at + len(span))
                if said is None:
                    problems.append(
                        f"methods/{name}.md: the placement sentence says no directory "
                        f"after {span} of {kind_name}, whose files go under the "
                        f"{expected} directory"
                    )
                elif said.group(1) != expected:
                    problems.append(
                        f"methods/{name}.md: the placement sentence puts {span} of "
                        f"{kind_name} under the {said.group(1)} directory, whose glob "
                        f"holds it under the {expected} one"
                    )
        # a kind with an identifier is never named as identifier-less
        cited = cited_kinds(zone, kinds)
        for span in _file_spans(sentence):
            owners = [
                kind_name for kind_name in sorted(cited)
                if span in candidates(zone, kind_name, kinds[kind_name])
            ]
            if owners and all(kinds[kind_name].id_re is not None for kind_name in owners):
                problems.append(
                    f"methods/{name}.md: the placement sentence names {span}, a file "
                    f"of {owners}, whose rows have identifiers"
                )
            # ORCH-131's remainder: the tokens, glob tails and prefixes above
            # miss forms of the same fault, so every span is judged by the
            # registry's own classifier as well. A span that ends in ``/`` is
            # a home: every kind whose glob begins with it must be
            # identifier-less, and one must live there.
            if span.endswith("/"):
                homes = _kinds_under(span)
                if not homes:
                    problems.append(
                        f"methods/{name}.md: the placement sentence sends files "
                        f"under {span}, where no kind of the registry lives"
                    )
                    continue
                minted = sorted(kind.name for kind in homes if kind.id_re is not None)
                if minted:
                    problems.append(
                        f"methods/{name}.md: the placement sentence names {span}, the "
                        f"home of {minted}, whose rows have identifiers"
                    )
                continue
            minted = [
                kind_name for kind_name in _classified(span)
                if kinds[kind_name].id_re is not None
            ]
            if minted:
                problems.append(
                    f"methods/{name}.md: the placement sentence names {span}, a file "
                    f"of {minted}, whose rows have identifiers"
                )
    assert problems == [], problems


def test_the_riders_closed_set_words_against_the_registry():
    """ORCH-200: every closed frontmatter set a cited skeleton leaves empty
    is named in the method that cites it, word for word."""
    texts = method_texts()
    problems: list[str] = []
    rows = riders()
    assert rows, "the walk found no closed set: the derivation is broken"
    for name, kind_name, key, cell in rows:
        problems.extend(_word_problems(name, kind_name, key, cell, texts[name]))
    assert problems == [], problems


def test_the_widened_enum_forms_hold_every_word():
    """ORCH-200's second finding: the clause was judged word-for-word only
    in the one ``is one word of:`` shape, so a list missing a word stayed
    green in the other wordings. Each of them is judged now; the model
    clause of verification-properties, rewritten as the measured clone of
    the mark had it, misses ``model-check``; the full one does not."""
    cell = ["unit", "property", "fuzz", "model-check", "proof", "manual"]
    stale_green = (
        "The frontmatter's `method` is one of `unit`, `property`, `fuzz`, "
        "`proof`, `manual`.",
        "`method` is one word of unit, property, fuzz, proof or `manual`.",
        "`method` is one of unit, property, fuzz, proof, manual.",
        "`method` is one of: `unit`, `property`, `fuzz`, `proof`, `manual`.",
    )
    for clause in stale_green:
        problems = _word_problems("probe", "verification-property", "method", cell, clause)
        assert problems, clause
        assert any("model-check" in problem for problem in problems), problems
    full = "`method` is one of `unit`, `property`, `fuzz`, `model-check`, `proof`, `manual`."
    assert _word_problems("probe", "verification-property", "method", cell, full) == []
    # the fallback's shapes: a single backticked word after the key is a
    # fixed value; a window that claims a choice of two must hold them all
    one = "the assessment's `kind` is `verification`."
    assert _word_problems("probe", "assessment", "kind",
                          ["verification", "service-clones", "clone"], one) == []
    two = "the report's `kind` is `market`, or `competitive`."
    problems = _word_problems(
        "probe", "research-report", "kind",
        ["domain", "technical", "market", "competitive", "feedback",
         "opportunity", "retrospective"], two,
    )
    assert problems and any("misses" in problem for problem in problems), problems


def test_the_fallback_joins_the_sentence_and_the_base_window():
    """ORCH-200's remainder, round 2: a match of the key is judged by its
    sentence AND by the base's window of 140 characters after it, so a
    choice whose words stand in the next sentence is read as the choice it
    is. The base 6b39ed74 refused the cross-sentence backticked shape;
    the round-1 fallback read the sentence alone and passed it."""
    cell = ["unit", "property", "fuzz", "model-check", "proof", "manual"]
    for shape in (
        # a choice listed before the key: only the sentence half of the
        # union reads it -- the window after the key holds the one word
        "Of unit, fuzz, proof and manual, the frontmatter's `method` "
        "is `property`.",
        "The frontmatter's `method` is a word such as `property`. "
        "The others are `unit`, `fuzz`, `proof` and `manual`.",
        # the same shape with the next sentence's words bare is read whole
        # within the window as well (the whole-word count)
        "The frontmatter's `method` is a word such as `property`. "
        "The others are unit, fuzz, proof and manual.",
    ):
        problems = _word_problems(
            "probe", "verification-property", "method", cell, shape)
        assert problems, shape
        assert any("model-check" in problem for problem in problems), problems
        # exactly one problem over the two halves: the sentence and the
        # window raise the same one, or the sentence alone speaks
        assert len(problems) == 1, problems
    one = "The frontmatter's `method` is a word such as `property`."
    assert _word_problems(
        "probe", "verification-property", "method", cell, one) == []


def test_kinds_under_reads_a_star_directory_word():
    """co-tests-late-a-C1-1: a kind whose glob carries ``*`` for the
    directory word is found as a home of its span, beside the kinds whose
    glob names the directory concretely."""
    names = [kind.name for kind in _kinds_under("assets/")]
    assert "asset" in names, names
    names = [kind.name for kind in _kinds_under("design-system/")]
    assert "design-system" in names, names


def test_the_walk_is_not_empty():
    """The two lints walk the tree they judge: the methods and rows they
    walk are named, not counted (ORCH-69)."""
    kinds = artifacts.registry().kinds
    zones = _zones_with_common_sentence(method_texts())
    walking = {name for name, zone in zones.items() if owed_kinds(zone, kinds)}
    assert "architecture" in walking and "intake" in walking
    assert "verification-assessment" in walking
    rows = riders()
    triples = {(name, kind_name, key) for name, kind_name, key, _cell in rows}
    assert ("verification-properties", "verification-property", "method") in triples
    assert ("story", "story", "kind") in triples
    assert ("intake", "contract", "origin") in triples
    texts = method_texts()
    for name, kind_name, key, _cell in rows:
        assert name in texts and kind_name in kinds and key and _cell
