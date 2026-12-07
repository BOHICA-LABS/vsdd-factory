"""The close-out's last product pass of this round (co-final-product-80):
the specification packet of a project whose toolchain records no flag
system (ORCH-709), and the wave checkpoint's sentence for a member the
configuration lost (ORCH-851). The confirmation's C1-1 holds the new
``except`` clause's other half: every refusal that is not the lost
member's is re-raised, not swallowed.

ORCH-709, measured on the base 5ab7e497 before the change (2026-12-06): a
toolchain file holding ``[flags] detected = false`` alone — the table
every ingested project without a flag system carries — made
``packet_spec`` print ``- the flag system: source , standard , removal
answered by `` and ``- the record `` beside the no-system sentence. The
same play after the change holds the one sentence alone.

The doubled line ``- topology: single`` of the ingest leg's packet is
traced, with the play, and stands outside this round's lines: the second
line comes from ``run_findings``
(``next/plugins/vsdd-factory/py/vsdd/state/surveys/steps.py``, the close
detail's ``recommended``), which sums ``data.recommended`` over every step
record of the run without dedup — the play on the base held two
architecture records (an attempt and its retry, each carrying
``["topology: single"]``) and answered the list twice — and
``state/surveys/packet.py`` prints the list as it stands. No line of
``flags/lifecycle.py`` or of any packet row prints a topology line, so the
cause is not this round's to repair (the rider of ORCH-709: named and
left).
"""

from __future__ import annotations

import pytest

from . import flags_lifecycle_project as FL

_HEAD_COMMANDS = "[commands]\n"
_SYSTEM_SENTENCE = ("- This approval confirms no flag system: a plain "
                    "approve; flags= is refused.")


def _toolchain(flags_table: str) -> str:
    return (_HEAD_COMMANDS
            + 'test = "pytest -q"\n'
            + "\n"
            + "[paths]\n"
            + 'source = ["src/**/*.py"]\n'
            + "\n"
            + flags_table)


def test_spec_packet_of_a_project_without_a_flag_system(tmp_path):
    """ORCH-709: ``[flags] detected = false`` alone — the packet holds the
    no-system sentence alone, neither ``source ,`` nor ``- the record ``
    followed by nothing."""
    from vsdd.flags.lifecycle import packet_spec

    root = FL.project(tmp_path)
    FL.write_toolchain(root, _toolchain("[flags]\ndetected = false\n"))
    lines = packet_spec(root, "c-1", {"_kind": "spec", "accepted": []})
    assert lines == [_SYSTEM_SENTENCE]


def test_spec_packet_of_a_detected_system_without_a_proposal(tmp_path):
    """ORCH-709's boundary: a system detected with no proposal yet keeps
    the base's two lines byte for byte."""
    from vsdd.flags.lifecycle import packet_spec

    root = FL.project(tmp_path)
    FL.write_toolchain(root, _toolchain("[flags]\ndetected = true\n"))
    lines = packet_spec(root, "c-1", {"_kind": "spec", "accepted": []})
    assert lines == [
        "- the flag system: source , standard , removal answered by ",
        "- the record ",
        _SYSTEM_SENTENCE,
    ]


def test_spec_packet_with_a_flag_system_is_the_bases(tmp_path):
    """A project that has a flag system: the base's packet, byte for
    byte (the landed tests of flags-approve hold beside this)."""
    from vsdd.flags.lifecycle import packet_spec

    root = FL.project(tmp_path)
    lines = packet_spec(root, "c-1", {"_kind": "spec",
                                      "accepted": ["ADR-007"]})
    assert lines == [
        "- the flag system: source named, standard openfeature, "
        "removal answered by human",
        "- the record ADR-007",
        "- spec confirms the flag system of ADR-007: "
        "`spec approve flags=named`",
    ]


def test_the_lost_members_sentence_names_the_subject_and_the_member():
    """ORCH-851: the wave checkpoint's refusal of a member the
    configuration lost names the run's subject and the member and says
    what to do — not ``--repo``, an option the call never typed. The door
    test through the real checkpoint is
    ``test_fix_hub_wave_close.py::test_checkpoint_of_a_member_the_
    configuration_lost``; this holds the sentence itself and the leaves
    every other refusal alone."""
    from vsdd.state.surveys.wave import _lost_member_words

    refusal = "--repo api is no [[repo]] entry"
    assert _lost_member_words(refusal, "api", "W-01.api") == (
        "the member api of this run's subject W-01.api is no [[repo]] entry"
        " of the hub's factory.toml: put its entry back and run the wave"
        " again")
    # a member that rode no subject (a survey's site set it) names the run
    assert _lost_member_words(refusal, "api", "") == (
        "the member api of this run is no [[repo]] entry of the hub's"
        " factory.toml: put its entry back and run the wave again")
    # every other refusal stands as it stood
    hub_sentence = ("the integration worktree of a hub names a member: "
                    "integration_path takes the member's repo")
    assert _lost_member_words(hub_sentence, "", "W-01") is None
    assert _lost_member_words(refusal, "", "W-01.api") is None
    # the member of the run's subject carries the subject it came from
    from vsdd.state.surveys.wave import _member_of_subject

    member = _member_of_subject("W-01.api")
    assert member == "api" and member.subject == "W-01.api"
    assert _member_of_subject("W-01") == ""


def test_integration_head_reraises_other_refusals(tmp_path, monkeypatch):
    """The confirmation C1-1: the ``except`` clause of ``_integration_head``
    re-raises every refusal that is not the lost member's — the hub's own
    ``hub`` refusal among them, its code and words unchanged. Measured in
    the confirmation: with the bare ``raise`` replaced by ``return ""``
    every other refusal is swallowed and every test of the round then
    stayed green; this test fails under that break."""
    from vsdd.state import worktrees
    from vsdd.state.surveys import wave

    hub_sentence = ("the integration worktree of a hub names a member: "
                    "integration_path takes the member's repo")

    def hub_refusal(root, repo=""):
        raise worktrees.WorktreeError("hub", hub_sentence)

    monkeypatch.setattr(worktrees, "integration_path", hub_refusal)
    # bare, and through the run's subject: the member rides it (W-01 holds
    # no ``.`` part, so the member is empty and the subject rides it)
    for repo in ("", wave._member_of_subject("W-01")):
        with pytest.raises(worktrees.WorktreeError) as err:
            wave._integration_head(tmp_path, repo)
        assert err.value.code == "hub"
        assert str(err.value) == hub_sentence
