"""The team clock (plan team-harness 3.4).

With ``TEAM_CLOCK_SKEW`` an integer at or below 0, every Python process of
the clone starts with its wall clock shifted: ``time.time`` and
``time.time_ns``, the readers of the current time among ``time.gmtime``,
``time.localtime``, ``time.ctime``, ``time.asctime`` and
``time.strftime`` (those called without a time), and ``datetime``'s
``now``, ``utcnow`` and ``today`` by a subclass put in the ``datetime``
module. ``date`` itself is not replaced: CPython's ``date.today`` follows
a patched ``time.time``, so every ``date`` and ``datetime`` instance stays
an instance of the classes the module itself ships — ``isinstance`` holds.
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

            class _DateTime(_dt.datetime):
                @classmethod
                def now(cls, tz=None):
                    return _dt.datetime.fromtimestamp(_shifted_time(), tz)

                @classmethod
                def utcnow(cls):
                    moment = _dt.datetime.fromtimestamp(_shifted_time(), _dt.timezone.utc)
                    return moment.replace(tzinfo=None)

                @classmethod
                def today(cls):
                    return cls.now()

            _dt.datetime = _DateTime
