"""The round co-final-product-341's own tests (a last round of the close-out).

ORCH-1728: the two bounded children of
``tests/unit/test_co_final_product_35_round.py`` go on under the parent's
time bound alone where the system refuses their 4 GiB address-space limit,
and the peak that then holds is answered by the child itself and asserted by
the one reader of the children's answers, ``_hold_the_child_peak``. Here the
red-first measure of that assertion: under the staged refusal the round-35
file's own test lays, a child made to hold more than the bound passed on the
base f1be0e67 (measured there on 2026-12-08: the child answered no peak and
no test asserted one) and fails on the mark, where the reader holds the
child's own peak against the same 4 GiB. Beside it, the comparison against
the bound itself is held on staged answers alone
(co-final-product-341-C1-1): a peak of exactly 4194304 KiB — the bound — is
held, and one KiB above it fails, so a reader whose bound stands widened is
caught without any real fat child. The fat child keeps the end-to-end
measure and runs where at least 16 GiB is physical; elsewhere the test
skips and names the staged answers as the guard there. The break rows of
``co_final_product_341_breaks.json`` take the peak's assertion out of the
reader (B1) and widen the reader's bound to 8 GiB (B2), each measured
against the test below.
"""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

from tests.unit.test_co_final_product_35_round import (
    _CHILD_BOUND,
    _PEAK_MARK,
    _hold_the_child_peak,
)


# 4352 MiB of touched pages: 256 MiB past the 4 GiB bound the child was to
# be held to, so its peak stands above the bound whatever the interpreter
# itself carries.
_FAT_BYTES = 4352 * 1024 * 1024

# The fat child runs whole only where the machine's physical memory is at
# least this; a smaller machine (the hosted macOS leg holds 7 GB) compresses
# or swaps touched pages while the child writes, and those pages leave the
# resident peak (co-final-product-341-C1-1).
_MIN_PHYSICAL_BYTES = 16 * 1024 * 1024 * 1024

_FAT_CHILD = (
    "import resource, sys\n"
    + _CHILD_BOUND
    + "held = bytearray(%d)\n" % (_FAT_BYTES,)
    + "piece = 64 * 1024 * 1024\n"
    "zeros = b'\\x00' * piece\n"
    "for at in range(0, len(held), piece):\n"
    "    held[at:at + piece] = zeros\n"
    "print('held %d touched bytes' % (len(held),))\n"
)


def _refusal_standing(tmp_path):
    """The staged refusal the round-35 file's own test lays: a stand-in on
    the child's path makes ``resource.setrlimit`` raise the error the
    hosted macOS legs answer, so the child is bounded in memory by
    nothing."""
    stand_in = tmp_path / "refuses"
    stand_in.mkdir()
    (stand_in / "sitecustomize.py").write_text(
        "import resource\n\n\ndef _refused(*args, **kwargs):\n"
        "    raise ValueError('current limit exceeds maximum limit')\n\n\n"
        "resource.setrlimit = _refused\n",
        encoding="utf-8",
    )
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["TMPDIR"] = str(tmp_path)
    environment["PYTHONPATH"] = str(stand_in)
    return environment


def test_a_child_that_holds_more_than_the_bound_fails_through_its_peak(
    tmp_path,
):
    """ORCH-1728, red first: under the staged refusal, a child made to hold
    more than the 4 GiB bound is caught by its own answer — the child goes
    on (the refusal sentence stands on standard error word for word),
    answers its peak in kib, and the reader fails loudly because the peak
    stands above the bound it was to be held to."""
    physical_bytes = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    if physical_bytes < _MIN_PHYSICAL_BYTES:
        pytest.skip(
            "this machine holds less than 16 GiB of physical memory, where"
            " the compressor or swap can keep a real child's touched pages"
            " out of its resident peak; the staged answers of"
            " test_the_reader_holds_a_peak_that_stands_under_the_bound"
            " (4194304 KiB held, 4194305 KiB refused) are the guard of the"
            " 4 GiB comparison here (co-final-product-341-C1-1)"
        )
    environment = _refusal_standing(tmp_path)
    run = subprocess.run(
        [sys.executable, "-B", "-c", _FAT_CHILD],
        capture_output=True,
        text=True,
        timeout=120,
        env=environment,
        cwd=str(tmp_path),
    )
    assert run.returncode == 0, (run.returncode, run.stderr[-2000:])
    assert "held %d touched bytes" % (_FAT_BYTES,) in run.stdout, run.stdout
    assert (
        "the 4 GiB bound is refused on this system" in run.stderr
    ), run.stderr
    spoken = [one for one in run.stderr.splitlines() if one.startswith(_PEAK_MARK)]
    assert len(spoken) == 1, (spoken, run.stderr)
    with pytest.raises(AssertionError) as caught:
        _hold_the_child_peak("the fat child", run.stderr)
    assert "above the 4 GiB" in str(caught.value), str(caught.value)


def test_the_reader_holds_a_peak_that_stands_under_the_bound():
    """The reader's welcome path beside the landed tests: a child whose
    system refused the limit and whose peak stands under the bound is
    held — nothing raises — while the same answer without its peak fails
    loudly, a child bounded in neither way. The comparison against the
    4 GiB bound is held here on staged answers alone
    (co-final-product-341-C1-1): the bound exactly, 4194304 KiB, is held,
    and one KiB above it fails, so a reader whose bound stands widened is
    caught without any real fat child."""
    refusal = (
        "the 4 GiB bound is refused on this system"
        " (current limit exceeds maximum limit): the time bound alone holds"
    )
    _hold_the_child_peak("the lean child", refusal + "\nPEAK_RSS_KIB 45056\n")
    _hold_the_child_peak(
        "the child at the bound", refusal + "\nPEAK_RSS_KIB 4194304\n"
    )
    with pytest.raises(AssertionError) as caught:
        _hold_the_child_peak(
            "the child over the bound", refusal + "\nPEAK_RSS_KIB 4194305\n"
        )
    assert "above the 4 GiB" in str(caught.value), str(caught.value)
    with pytest.raises(AssertionError) as caught:
        _hold_the_child_peak("the unbounded child", refusal + "\n")
    assert "bounded in neither way" in str(caught.value), str(caught.value)
