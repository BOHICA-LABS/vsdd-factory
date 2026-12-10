"""ORCH-2182 (fix-orch-2182-measure-mark, brought level by ORCH-2255's round):
the measure's two cells read the walls' own refusal under the stand-in for a
folding disk, the controls are never covered, and another answer fails the
cell at its assertion.

The hosted macOS leg of check/21 (run 48478930774, unit (macos-latest,
py3.11, unit-8): 2 failed, 3611 passed) read the finding itself: the disk
opens the walled file of ``kept maß`` under ``KEPT MASS`` and of ``kept ﬁle``
under ``KEPT FILE`` and the hook answers code 0 for the read through the open
carrier. ORCH-2255's round cured it -- the read walls compare a walled
worktree's path by its lower and by the walls' own fold beside it
(``hooks/paths.py::_folded``, NFC then casefold), and the command's text by
its lower and, where that decides nothing, by the same fold one character at
a time -- and the strict
expected failure the unit set on the two cells left with the cure, so
``tests/unit/test_co_final_product_431_round.py`` carries plain assertions
again. This file keeps the stand-in the mark was played with, and pins the
brought-level answers on a disk that keeps the names apart (this worker, the
ubuntu legs), where the stand-in answers for the disk's question alone -- the
test's own ``os`` -- and, in three plays, for its ``fire_command`` -- nothing
of the product patched (the hook runs in the child's process and sees the
disk as it is); every spelling is one of the file's CASES:

* ``disk``: the disk answers as the macOS leg's did -- the two measured
  spellings are refused by the real walls (the fold takes them for the
  walled name), the three dotted capital I spellings hold the base's answer,
  the run is green: 5 passed, no expected failure anywhere;
* ``disk+walls``: and the hook's answer for the two spelled reads is stood in
  as the read walls' refusal -- the same green: the cells take the walls'
  own answer and the stand-in's alike;
* ``disk+control``: and the plain upper-case control of the two walled names
  answers 0 -- the two cells read FAILED by the control's own assertion: a
  red control is never covered;
* ``disk+other``: and the hook's answer for the two spelled reads is code 10
  under another id than the walls' own -- the two cells read FAILED by the
  refusal-id assertion: the cells take the walls' own id and no other;
* ``dotted``: the disk serves the three dotted capital I spellings instead --
  those three cells read FAILED plainly (a spelling the fold keeps apart
  that a disk serves is the finding's shape), no expected failure: the two
  measured kinds are the only ones whose refusal the fold grounds.

The child is bounded as the hooks tests' helper bounds a child (ORCH-1717):
the 4 GiB limit where the platform takes the setting, the child's own peak
answered and held here against the same 4 GiB, and the parent's time bound.
THE REAL MEASURE IS THE macOS LEG OF THE NEXT CHECK BRANCH."""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

_NEXT = Path(__file__).resolve().parents[2]
_MEASURE = "tests/unit/test_co_final_product_431_round.py"

#: the child's plugin: the bound, the stand-ins of the measure test's own names, the peak answered
_STANDIN = '''
import os, resource, sys, types
import pytest
bound_taken = True
try:
    resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))
except (ValueError, OSError):
    # macOS refuses the raising of RLIMIT_AS (ORCH-1717): the child goes on
    # under the parent's time bound alone
    bound_taken = False
MODE = os.environ["ORCH_2182_STANDIN"]

def _kinds(module, words):
    return [case for case in module.CASES if any(word in case[0] for word in words)]

def _disk(served):
    def twin(path):
        parts = str(path).split(os.sep)
        for at, part in enumerate(parts):
            if part in served and at >= 2 and parts[at - 2:at] == [".claude", "worktrees"]:
                return os.sep.join(parts[:at] + [served[part]] + parts[at + 1:])
        return path
    return types.SimpleNamespace(path=types.SimpleNamespace(
        exists=lambda path: os.path.exists(twin(path)),
        samefile=lambda one, other: os.path.samefile(twin(one), twin(other))))

@pytest.fixture(autouse=True)
def _orch_2182_standin(request, monkeypatch):
    module = request.module
    two = _kinds(module, ("sharp s", "ligature"))
    served = _kinds(module, ("dotted capital I",)) if MODE == "dotted" else two
    monkeypatch.setattr(module, "os", _disk({spelled: walled for _kind, walled, spelled in served}))
    spelled = [name for _kind, _walled, name in two]
    controls = [module.plain_upper(walled) for _kind, walled, _spelled in two]
    real = module.fire_command
    answer = {"disk+walls": (10, "stand-in: read-walls/class_denied"),
              "disk+other": (10, "stand-in: read-walls/rule_error")}.get(MODE)
    if answer is not None:
        monkeypatch.setattr(module, "fire_command", lambda root, command: (
            answer if any(name in command for name in spelled) else real(root, command)))
    if MODE == "disk+control":
        monkeypatch.setattr(module, "fire_command", lambda root, command: (
            (0, "") if any(name in command for name in controls) else real(root, command)))
    yield

def pytest_sessionfinish(session, exitstatus):
    # the child's own peak, in KiB (VmHWM of the status file where it exists,
    # else the child's own ru_maxrss, divided on macOS where the figure is bytes)
    peak = 0
    try:
        lines = open("/proc/self/status").readlines()
    except FileNotFoundError:
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if sys.platform == 'darwin': peak //= 1024
    else:
        for line in lines:
            if line.startswith('VmHWM'): peak = int(line.split()[1])
    with open(os.environ["ORCH_2182_PEAK"], "w", encoding="ascii") as handle:
        handle.write("%d %d" % (int(bound_taken), peak))
'''

_COUNT = re.compile(r"(\d+) (passed|failed|xfailed|xpassed|skipped|errors?)\b")


def _play(folder: Path, mode: str):
    """One child ``pytest`` over the measure file under the stand-ins of ``mode``. Answers the
    child's exit code, the counts of its last line, and its output."""
    plugin = folder / "plugin"
    plugin.mkdir()
    (plugin / "orch_2182_standin.py").write_text(_STANDIN, encoding="utf-8")
    home = folder / "home"
    home.mkdir()
    peak = folder / "peak.txt"
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "-p", "orch_2182_standin", "--tb=short", "-rxXf",
         "--basetemp", str(folder / "child"), _MEASURE],
        cwd=_NEXT, capture_output=True, encoding="utf-8", errors="replace", timeout=600,
        env={"HOME": str(home), "PATH": os.environ["PATH"], "PYTHONDONTWRITEBYTECODE": "1",
             "PYTHONUTF8": "1", "PYTHONPATH": str(plugin),
             "ORCH_2182_STANDIN": mode, "ORCH_2182_PEAK": str(peak)})
    out = proc.stdout[-6000:]
    assert peak.exists(), "the child answered no peak: " + out + proc.stderr[-2000:]
    bound_taken, peak_kib = (int(word) for word in peak.read_text(encoding="ascii").split())
    assert bound_taken or peak_kib > 0, "no bound taken and no peak read: the child was not held"
    assert peak_kib <= 4 << 20, "the child's own peak, %d KiB, is over 4 GiB" % peak_kib
    last = [line for line in proc.stdout.splitlines() if _COUNT.search(line)][-1:]
    counts = {name.rstrip("s") if name.startswith("error") else name: int(number)
              for number, name in _COUNT.findall(last[0])} if last else {}
    return proc.returncode, counts, out


@pytest.mark.parametrize("mode", ["disk", "disk+walls", "disk+control", "disk+other", "dotted"])
def test_the_two_cells_read_the_walls_own_refusal_under_the_stand_in(tmp_path, mode):
    code, counts, out = _play(tmp_path, mode)
    lines = out.splitlines()
    xfail = [line for line in lines if line.startswith("XFAIL ")]
    failed = [line for line in lines if line.startswith("FAILED ")]
    if mode == "disk":
        # the cure shown under the stand-in for the disk: the real walls refuse the
        # two measured spellings, every cell passes, no mark anywhere
        assert (code, counts) == (0, {"passed": 5}), out
        assert not xfail and not failed and "[XPASS(strict)]" not in out, out
    elif mode == "disk+walls":
        # the walls' own refusal stood in: the cells take it exactly as they took
        # the real walls' answer, the same green
        assert (code, counts) == (0, {"passed": 5}), out
        assert not xfail and not failed and "XPASS" not in out, out
    elif mode == "disk+control":
        # a red control beside the cure: failed by the control's own assertion, not covered
        assert (code, counts) == (1, {"passed": 3, "failed": 2}), out
        assert len(failed) == 2 and not xfail and "XPASS" not in out, out
        assert out.count("the plain upper-case spelling of") >= 2, out
    elif mode == "disk+other":
        # code 10 under another id than the walls' own: failed by the refusal-id
        # assertion, the cells take the walls' own id and no other
        assert (code, counts) == (1, {"passed": 3, "failed": 2}), out
        assert len(failed) == 2 and not xfail and "XPASS" not in out, out
        assert out.count("yet the hook answers code 10") >= 2 and "Orch2182Shown" not in out, out
    else:
        # a dotted capital I that a disk serves: three plain failures, the finding's
        # shape for a spelling the fold keeps apart, no mark anywhere
        assert (code, counts) == (1, {"passed": 2, "failed": 3}), out
        assert len(failed) == 3 and all("dotted capital I" in line for line in failed), out
        assert not xfail and "XPASS" not in out and "Orch2182Shown" not in out, out
