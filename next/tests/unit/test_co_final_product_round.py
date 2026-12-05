"""The round co-final-product's own tests (the last close-out's product
round): the two ingest methods read the analysis skeleton with the Read
tool (ORCH-372)."""

from __future__ import annotations

from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

#: The skeleton sentence of the two ingest methods (ORCH-372): the words
#: the method lint's own wording holds for a skeleton read, as the other
#: methods carry them (`Read it, then write the report over it`).
READ_SENTENCE = (
    "Read the skeleton `templates/analysis.md` in the plugin directory"
    " (the parent of this file's `methods` folder) with the Read tool"
    " (the shell lists nothing outside the project), then write the"
    " analysis over it"
)


def test_the_ingest_methods_read_the_skeleton_with_the_read_tool():
    """ORCH-372: step 3 of each ingest method says the skeleton
    ``templates/analysis.md`` is read with the Read tool. The analyzer is
    the cheap-tier agent that starts every ingest, and two of three
    analyzers of the measured leg reached into the plugin directory with
    the shell first -- ``ls``, ``cat``, ``git -C <root> ls-files`` -- and
    were refused by the platform's own permission check, three
    ``refused_steps`` of the leg's proof record."""
    for name in ("ingest-broad", "ingest-deepen"):
        text = (PLUGIN / "methods" / f"{name}.md").read_text(encoding="utf-8")
        assert READ_SENTENCE in text, name
        # The step that names the skeleton is the sentence's carrier.
        step = text[text.index(READ_SENTENCE):].split(". ", 1)[0]
        assert "Read the skeleton" in step
