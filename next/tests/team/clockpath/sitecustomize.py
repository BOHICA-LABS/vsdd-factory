"""The team clock (plan team-harness 3.4).

With ``TEAM_CLOCK_SKEW`` an integer at or below 0, every Python process of
the clone starts with its wall clock shifted: ``time.time`` and
``time.time_ns``, the readers of the current time among ``time.gmtime``,
``time.localtime``, ``time.ctime``, ``time.asctime`` and
``time.strftime`` (those called without a time), ``datetime``'s
``now``, ``utcnow`` and ``today`` by a subclass put in the ``datetime``
module, and ``date.today`` by a subclass of the same making — the shim
answers it from the shifted clock itself and rests on no version's way of
reading the clock (up to Python 3.14 CPython's ``date.today`` followed the
patched ``time.time``, from 3.15 it reads the real clock). Every ``date``
and ``datetime`` instance stays an instance of the classes the module
ships: ``_DateTime`` has the module's ``_Date`` among its bases, its
readers build on ``cls``, and ``.date()`` is overridden to build ``_Date``
— so ``isinstance`` holds for every instance the readers make (a date's
repr names ``_Date``); the instances the C types make of themselves are
not of the subclasses, so the class constants ``date.min``, ``date.max``,
``datetime.min`` and ``datetime.max`` are rebuilt on the shim's own
classes below.
Unset or ``0``: this module does nothing. Anything else: exit 97 before
any other import runs.
"""

import os as _os

_raw = _os.environ.get("TEAM_CLOCK_SKEW", "")


def _invalid() -> None:
    _os.write(2, b"team-harness: TEAM_CLOCK_SKEW is not an integer at or below 0\n")
    _os._exit(97)


if _raw not in ("", "0"):
    try:
        _skew = int(_raw)
    except ValueError:
        _invalid()
    else:
        if _skew > 0:
            _invalid()
        elif _skew < 0:
            import time as _time

            _real_time = _time.time
            _real_time_ns = _time.time_ns
            _real_gmtime = _time.gmtime
            _real_localtime = _time.localtime
            _real_ctime = _time.ctime
            _real_asctime = _time.asctime
            _real_strftime = _time.strftime

            def _shifted_time():
                return _real_time() + _skew

            def _time_ns():
                return _real_time_ns() + _skew * 1_000_000_000

            def _gmtime(secs=None):
                return _real_gmtime(_shifted_time() if secs is None else secs)

            def _localtime(secs=None):
                return _real_localtime(_shifted_time() if secs is None else secs)

            def _ctime(secs=None):
                return _real_ctime(_shifted_time() if secs is None else secs)

            def _asctime(t=None):
                return _real_asctime(_localtime() if t is None else t)

            def _strftime(fmt, t=None):
                return _real_strftime(fmt, _localtime() if t is None else t)

            _time.time = _shifted_time
            _time.time_ns = _time_ns
            _time.gmtime = _gmtime
            _time.localtime = _localtime
            _time.ctime = _ctime
            _time.asctime = _asctime
            _time.strftime = _strftime

            import datetime as _dt

            class _Date(_dt.date):
                @classmethod
                def today(cls):
                    # the patched localtime is the shifted clock; the day it
                    # names is date.today's answer, built on cls so a
                    # subclass stays one
                    parts = _time.localtime()
                    return cls(parts.tm_year, parts.tm_mon, parts.tm_mday)

            class _DateTime(_dt.datetime, _Date):
                # _Date among the bases: an instance stays of the module's
                # date, whose today is answered below
                @classmethod
                def now(cls, tz=None):
                    # cls.fromtimestamp, not the base call: every instance
                    # stays of the classes the module ships
                    return cls.fromtimestamp(_shifted_time(), tz)

                @classmethod
                def utcnow(cls):
                    moment = cls.fromtimestamp(_shifted_time(), _dt.timezone.utc)
                    return moment.replace(tzinfo=None)

                @classmethod
                def today(cls):
                    return cls.now()

                def date(self):
                    # the inherited date() builds the base class, whose
                    # today no longer answers; the instance must stay of the
                    # module's own date
                    return _Date(self.year, self.month, self.day)

            _dt.datetime = _DateTime

            # the C types' own min and max are instances of the base
            # classes, not of the shim's, so isinstance against the
            # module's names is false for them (ORCH-211's replacement);
            # rebuilt on the shim's own classes the constants stay
            # instances of everything the module now ships
            _Date.min = _Date(1, 1, 1)
            _Date.max = _Date(9999, 12, 31)
            _DateTime.min = _DateTime(1, 1, 1)
            _DateTime.max = _DateTime(9999, 12, 31, 23, 59, 59, 999999)

            _dt.date = _Date
