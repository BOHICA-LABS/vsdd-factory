"""ORCH-994's round: the two landed flags-approve test modules read the UTC
day once, at their import (``TODAY = _dt.datetime.now... .date()``), while
the product (``vsdd/flags/lifecycle.py``) reads the store's UTC ``now`` at
the call. A suite collected before 00:00 UTC and judged after it asked a
lagged day: seen at 18:05 on 2026-12-06, ``test_until`` refused
``until_needed`` for a day that was tomorrow when the module was collected
and today when the command ran.

Two kinds of test stand here; each proves what is said of it and no more
(co-final-product-124-C2-1).

THE CROSSING TESTS load a module's code anew under stand-ins for the
``datetime`` module's two classes in which four reads fall one UTC day
early — ``datetime.now``, ``datetime.today``, ``datetime.utcnow`` and
``date.today`` — and nothing else is lagged: not another method of the
two classes (``fromtimestamp`` of a time read elsewhere), not ``time``,
not the store's ``now``. The real classes are put back in the
``datetime`` module and one whole cell of the fresh module
(``test_until`` / ``test_typed``) is played: its judge reads the store's
``now`` at the call, and the fresh module reads the real clock wherever
it reaches the two classes through the ``datetime`` module at the call,
as both modules do (``import datetime as _dt``, ``_dt.datetime.now``). A
day the module froze at its import THROUGH ONE OF THOSE FOUR READS is
yesterday's, whatever name the constant or the default argument carries,
and the cell is refused ``until_needed`` (four rows of
``co_final_product_124_breaks.json``: the name ORCH-994 saw in each
module, a module constant of another name in the decide module, a default
argument of ``day()`` in the typed module). A FALSE ALARM BY AN IMPORTED
NAME: a module that binds one of the two classes by name at its import
(``from datetime import datetime as _D``) keeps the stand-in under that
name after the real classes are put back, and one of the four reads
made through that name at the call still falls a day early; with
``datetime`` so bound and ``_D.now`` read at the call, the cell of
either module is refused ``until_needed`` though no day is frozen and
the scan names none. Neither module binds a class so (each reads
``_dt.datetime`` at the call): neither raises that alarm.

THE SCAN TESTS load a module's code anew on the real clock and look for
the frozen day by its VALUE, whatever clock gave it, in three forms and
two kinds of place (three more rows: the store's ``now`` at module level
in the decide module; ``time.gmtime`` at module level and the store's
``now`` as a default argument of ``day()`` in the typed module, each kept
as a ``date`` or as a text). THE FORMS: a ``date``, a ``datetime`` or a
text that holds an ISO ``yyyy-mm-dd``, within two days of the run's UTC
day. THE PLACES: the value of a module-level name not spelled ``__x__``
(a name spelled so is passed over, with whatever it holds); and, for a
function that the module defines AND that such a name binds directly,
its defaults, its keyword defaults and the contents of its closure cells
— those values themselves, nothing opened further. NOT REACHED: a day in
another form (a ``time.struct_time``, an epoch number), whatever clock
gave it; a day kept inside a container, in a class's or an object's
attributes or in another module's namespace; a day held under a
module-level name spelled ``__x__`` (``__day__``, the module's
``__doc__``), or in the defaults of a function that only such a name
binds; a day in the defaults or the closure of a function that no
module-level name binds directly (the function a decorator's wrapper
wraps, a function nested in another or kept in a closure, a method); a
day more than two days from the run's; a day first read and kept at a
call (a cache). A FALSE ALARM BY THE CALENDAR ALONE: a literal that
spells a day within two days of the run's own reads as frozen where it
is the value of such a name, a default of such a function, or kept in a
closure cell of such a function; the failure names the place. A
function's body is not opened, so a literal that stands there is read
only once it is kept in one of those places (the cell of a closure that
such a name binds). The two modules hold none there: the decide module's
literal dates stand inside the bodies of functions, the typed module
holds no literal date, and no function of theirs that the scan opens has
a closure. THE SCAN ITSELF FAILS, with no day named, where a closure
cell of such a function is still empty when the scan reads it:
``ValueError`` (``Cell is empty``).

Why the day is read at the call and not the store's clock pinned: the
decide module's cell goes through the real ``bin/vsdd`` child process, and
the product reads its day from ``vsdd.state.store.now`` with no environment
reader, so no pin reaches the child; ``_frozen_today``
(``test_flags_lifecycle_rm.py``) pins the store in-process only. A day read
at the call leaves a window where the module's read and the command's read
fall on either side of 00:00:00.000000 UTC. That window is one real
``bin/vsdd`` call — five such calls measured at 0.926, 0.795, 0.822, 0.741
and 0.744 s apiece on the worker at mark 7b8e3ad11 on 2026-12-06, about
6 s a day across ``test_until``'s nine ``day()`` reads — against the former
window of nearly a whole day."""

from __future__ import annotations

import datetime as _dt
import importlib.util
import re
import types

import tests.hooks.test_flags_approve_typed as _typed
from vsdd.state import store

from . import test_flags_approve_decide as _decide

#: The real clock, read before anything here stands in for it.
_REAL_DATETIME = _dt.datetime
_REAL_DATE = _dt.date
_A_DAY = _dt.timedelta(days=1)


class _DayBehindDatetime(_REAL_DATETIME):
    """The real ``datetime`` whose ``now``, ``today`` and ``utcnow`` fall
    one day early; no other method is changed."""

    @classmethod
    def now(cls, tz=None):
        return _REAL_DATETIME.now(tz) - _A_DAY

    @classmethod
    def today(cls):
        return _REAL_DATETIME.today() - _A_DAY

    @classmethod
    def utcnow(cls):
        return (_REAL_DATETIME.now(_dt.timezone.utc).replace(tzinfo=None)
                - _A_DAY)


class _DayBehindDate(_REAL_DATE):
    """The real ``date`` whose ``today`` falls one day early; no other
    method is changed."""

    @classmethod
    def today(cls):
        return _REAL_DATE.today() - _A_DAY


def _loaded_afresh(name, module):
    """The module's code executed anew, under the name ``name``."""
    spec = importlib.util.spec_from_file_location(name, module.__file__)
    fresh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fresh)
    return fresh


def _loaded_one_day_behind(name, module, monkeypatch):
    """The module's code executed anew under the two stand-in classes,
    whose four reads fall one UTC day early.

    A day the module reads at its import through ``datetime.now``,
    ``datetime.today``, ``datetime.utcnow`` or ``date.today`` — under any
    name — is yesterday's in the fresh namespace; a read made any other
    way (another method of the two classes, ``time``, the store's
    ``now``) is not lagged here, and the scan below names it only where
    it is kept in a form and a place the scan reads; a module that reads
    the day at the call freezes nothing. The stand-in classes are undone
    in the ``datetime`` module before the caller plays the fresh module,
    which then reads the real clock wherever it reaches the two classes
    through that module (``_dt.datetime.now``); a name the fresh module
    bound to one of them at its import (``from datetime import datetime
    as _D``) still names the stand-in, and one of the four reads made
    through it at the call stays a day early (the module docstring's
    FALSE ALARM BY AN IMPORTED NAME).
    """
    with monkeypatch.context() as m:
        m.setattr(_dt, "datetime", _DayBehindDatetime)
        m.setattr(_dt, "date", _DayBehindDate)
        lagged = _loaded_afresh(name, module)
    assert _dt.datetime is _REAL_DATETIME
    assert _dt.date is _REAL_DATE
    return lagged


#: An ISO day anywhere in a text.
_ISO_DAY = re.compile(r"(?<![0-9])([0-9]{4})-([0-9]{2})-([0-9]{2})(?![0-9])")


def _frozen_days(module):
    """Where ``module`` keeps a day of the run, one line a place: the
    values and the places the module docstring names, and no other."""
    today = _REAL_DATETIME.now(_dt.timezone.utc).date()

    def near(year, month, dom):
        try:
            return abs((_REAL_DATE(year, month, dom) - today).days) <= 2
        except ValueError:
            return False

    def is_a_day(value):
        if isinstance(value, _REAL_DATETIME) and value.tzinfo is not None:
            value = value.astimezone(_dt.timezone.utc)
        if isinstance(value, _REAL_DATE):
            return near(value.year, value.month, value.day)
        return isinstance(value, str) and any(
            near(*map(int, day)) for day in _ISO_DAY.findall(value))

    found = []
    for name, value in vars(module).items():
        if name.startswith("__") and name.endswith("__"):
            continue
        kept = [(name, value)]
        if (isinstance(value, types.FunctionType)
                and value.__module__ == module.__name__):
            kept += [(f"{name}() keeps", item) for item in (
                *(value.__defaults__ or ()),
                *(value.__kwdefaults__ or {}).values(),
                *(cell.cell_contents for cell in value.__closure__ or ()))]
        found += [f"{where} = {item!r}"
                  for where, item in kept if is_a_day(item)]
    return found


def _store_today() -> str:
    """The UTC day the product itself judges by, one read."""
    return store.now()[:10]


def test_fa_decide_cell_survives_a_turning_utc_day(tmp_path, monkeypatch):
    """fa::until, played from a module loaded under the stand-in classes
    (four reads one day behind at its import) while the command is judged
    on the real now: the whole cell of the landed test (``test_until``)
    must hold, because the day the command asks for is read at the call
    through the ``datetime`` module (``_dt.datetime.now``), which holds
    the real class again by then.
    Under an import-time reading through one of the four lagged reads the
    fresh module's day is yesterday's, the asked day lands on the judge's
    today and the cell is refused ``until_needed``."""
    lagged = _loaded_one_day_behind(
        "tests.unit.test_flags_approve_decide_lagged", _decide, monkeypatch)
    lagged.test_until(tmp_path)
    # the day is read at the call: it agrees with the judge's read made
    # beside it, not with any day an earlier read froze
    assert lagged.day(0) == _store_today()


def test_ft_typed_cell_survives_a_turning_utc_day(tmp_path, monkeypatch):
    """ft::typed, the same crossing for the typed module: the module loaded
    under the stand-in classes, the whole cell (``test_typed``) played on
    the real clock; red while a day is frozen at the import through one of
    the four lagged reads, green when it is read at the call through the
    ``datetime`` module, as the module reads it (``_dt.datetime.now``); a
    module that read it at the call through the class bound by name at
    its import (``_D.now``) is red here with no day frozen (the module
    docstring's FALSE ALARM BY AN IMPORTED NAME)."""
    lagged = _loaded_one_day_behind(
        "tests.hooks.test_flags_approve_typed_lagged", _typed, monkeypatch)
    lagged.test_typed(tmp_path)
    assert lagged.day(0) == _store_today()


def test_fa_decide_module_freezes_no_day():
    """The decide module, loaded anew on the real clock, keeps no day of
    the run in a form and a place the scan reads (the module docstring
    lists both): a day frozen at the import — through the store's ``now``,
    ``time`` or ``datetime`` alike — is named where it is kept there as a
    ``date``, a ``datetime`` or a text holding an ISO day; in another form
    (a ``time.struct_time``, an epoch number) or another place it is not
    named."""
    fresh = _loaded_afresh(
        "tests.unit.test_flags_approve_decide_fresh", _decide)
    assert _frozen_days(fresh) == []


def test_ft_typed_module_freezes_no_day():
    """The same scan of the typed module."""
    fresh = _loaded_afresh(
        "tests.hooks.test_flags_approve_typed_fresh", _typed)
    assert _frozen_days(fresh) == []
