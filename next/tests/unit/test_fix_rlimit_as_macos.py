"""ORCH-2216 (fix-rlimit-as-macos): no test file sets the address-space limit by a bare call.

macOS refuses the raising of that limit (``ValueError: current limit exceeds maximum limit``):
three cases of round co-final-product-419's timing test ended there on a hosted macOS leg of
check/20 (run 48455213156) before the redactor ran, as eight hooks tests had on check/12
(ORCH-1717). Linux takes the setting, so a bare call is red only there: every test file's text is
read here and each such call is held to a form that survives the refusal (tests alone)."""
import re
from pathlib import Path

_TESTS = Path(__file__).resolve().parents[1]
#: the call, as a test or a child's text writes it (in two parts: this file's text holds it not)
_CALL = re.compile(r"setrlimit\(\s*resource\.RLIMIT_" + "AS")
#: the one call that is a pin's needle and is never run: round 338's tests replace it by the refusal
_NEEDLE = ("unit/test_co_final_product_338_round.py", "_SETLIMIT = ")


def _form(lines, at, name):
    """``try``: directly under a ``try:`` whose handler takes ValueError and OSError; ``linux``:
    under ``sys.platform.startswith("linux")``; ``needle``: the pin's constant; else ``bare``."""
    above = [ln for ln in lines[max(0, at - 8):at] if ln.strip() and not ln.strip().startswith("#")]
    if above and "try:" in above[-1] and "except (ValueError, OSError)" in " ".join(lines[at + 1:at + 4]):
        return "try"
    if any('sys.platform.startswith("linux")' in ln for ln in above):
        return "linux"
    return "needle" if (name, lines[at][:len(_NEEDLE[1])]) == _NEEDLE else "bare"


def test_no_test_file_sets_the_address_space_limit_bare():
    found = {}
    for path in sorted(_TESTS.rglob("*.py")):
        lines = path.read_text(encoding="utf-8").splitlines()
        name = path.relative_to(_TESTS).as_posix()
        found.update({(name, at + 1): _form(lines, at, name)
                      for at, line in enumerate(lines) if _CALL.search(line)})
    bare = sorted(key for key, form in found.items() if form == "bare")
    assert not bare, bare
    forms = sorted(found.values())  # not vacuous: the landed uses are found, each as its form
    assert forms.count("try") >= 5 and "linux" in forms and forms.count("needle") == 1, found
    assert "unit/test_co_final_product_419_round.py" in {name for name, _ in found}, found
