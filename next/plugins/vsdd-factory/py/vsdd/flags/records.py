"""The computed state of a flag record (package F1; artifacts/flag.md,
"Computed, not written"; [[topic:computed-status]]).

Nothing writes a flag's state. It is ``planned`` while its owning story is
not delivered; ``live`` once that story's delivery closure exists, and from
the start for an inherited record; and ``removed`` once a delivered story
removes it (``flag_change`` ``remove`` or ``withdraw``).

The key decides the record's path: :func:`rel_of` answers through the
registry's own ``stem`` scheme, so the flag row stays the one home of the
scheme and the directory. A key whose file name passes 255 bytes has no
path (plan D6): :func:`rel_of` answers ``None`` there, and
:data:`TIDY_RE` holds a newly stamped key to the tidy form the plan gate
requires.

``removed``, ``state`` and ``frozen`` raise :class:`StoreCorrupt` when a
record the answer must read does not parse or a story file cannot be read,
never ``False``; the others never raise.
"""

from __future__ import annotations

from pathlib import Path

from ..state.artifacts import TIDY_RE

__all__ = ["TIDY_RE", "behind", "encoded_form", "frozen", "rel_of", "removed", "removes", "state"]


def rel_of(key: str) -> str | None:
    """The project-relative path of the flag record ``key``, through the
    kind's own stem scheme; ``None`` when the encoded name passes 255 bytes
    (plan D6) or the kind has no path for the key. Never raises."""
    from ..state import artifacts as A

    kind = A.registry().kinds.get("flag")
    if kind is None:
        return None
    return kind.expected_rel(key)


def encoded_form(key: str) -> str:
    """A key's encoded form ([[table:flag-checks]], the header): the key in
    lower case, each run of characters outside ``a-z0-9`` written as one
    ``_`` and no ``_`` at its start or end. Test names carry it, so no two
    keys that tests can name may share one."""
    out: list[str] = []
    run = False
    for char in key.lower():
        if char in "0123456789" or "a" <= char <= "z":
            out.append(char)
            run = False
        elif not run:
            out.append("_")
            run = True
    return "".join(out).strip("_")


def behind(frontmatter: dict) -> bool:
    """Whether a story's frontmatter names a flag it ships behind: ``flag``
    set and no ``flag_change`` (artifacts/flag.md, "The story keys")."""
    return bool(frontmatter.get("flag")) and not frontmatter.get("flag_change")


def removes(frontmatter: dict) -> bool:
    """Whether a story's frontmatter removes the flag it names:
    ``flag_change`` ``remove`` or ``withdraw``."""
    return str(frontmatter.get("flag_change", "")) in ("remove", "withdraw")


def removed(project, key: str) -> bool:
    """Whether a delivered story with ``flag`` equal to ``key`` removes it
    (plan D7). A story file that cannot be read, or a closure that does not
    parse, raises :class:`StoreCorrupt`."""
    for story in _stories(project):
        frontmatter = story.frontmatter
        if str(frontmatter.get("flag", "")) != key:
            continue
        if removes(frontmatter) and _story_delivered(project, story.id):
            return True
    return False


def state(project, frontmatter: dict, *, stories=None, story_done=None) -> str:
    """The computed state of one flag record: ``planned``, ``live`` or
    ``removed`` (plan D7). Raises :class:`StoreCorrupt`, never
    anything else. With ``stories`` — the story entries of one catalogue
    :class:`~vsdd.state.catalogue.Context`, taken whole with the unreadable
    among them (an unreadable entry's empty frontmatter matches no key;
    the caller notes those entries it means to report) — and
    ``story_done``, its delivery fact, the answer is computed from what
    the call already read and no store is opened: how a listing of many
    records feeds the one context."""
    key = str(frontmatter.get("id", ""))
    if stories is None:
        stories = _stories(project)
    done = (
        story_done
        if story_done is not None
        else (lambda story_id: _story_delivered(project, story_id))
    )
    for story in stories:
        front = story.frontmatter
        if str(front.get("flag", "")) != key:
            continue
        if removes(front) and done(story.id):
            return "removed"
    if str(frontmatter.get("origin", "")) == "inherited":
        return "live"
    owner = str(frontmatter.get("story", "") or "")
    if owner and done(owner):
        return "live"
    return "planned"


def frozen(project, rel: str) -> bool:
    """Whether the flag record at ``rel`` is frozen: its computed state is
    ``removed`` (the row's ``lock`` cell; plan D8). Raises
    :class:`StoreCorrupt`, never ``False`` unmeasured."""
    from ..state import artifacts as A

    stem = A.key_of_stem(Path(rel).stem)
    if stem is None:
        return False
    return removed(project, stem)


def _stories(project):
    """The story entries of the project, each readable: a story file that
    cannot be read raises :class:`StoreCorrupt` naming it (plan 5.1)."""
    from ..state import catalogue
    from ..state.store import StoreCorrupt, root_of

    entries = [
        entry
        for entry in catalogue.index(root_of(project)).values()
        if entry.kind == "story"
    ]
    for entry in entries:
        if not entry.readable:
            raise StoreCorrupt(f"{entry.rel}: the story file cannot be read")
    return entries


def _story_delivered(project, story: str) -> bool:
    from ..state import decisions

    return decisions.story_done(project, story)
