"""Calculation rules and computing the end of a time limit.

A rule is configuration (see config/frameworks/*/time_limits.yaml and config/jurisdictions/*.yaml):

    roll              forward: an end on a non-working day moves to the next working day. none: no move
    min_working_days  the period must contain at least this many working days (1182/71 art. 3.5: 2)
    hours_start       exact: hours run from the event. next_full_hour: from the start of the next hour
    holiday_kinds     holiday kinds that are non-working days, for example [public] or [public, eve]

The event day is never counted. Weeks and months end on the same weekday or date, or on the last
day of the month. Time limits in days end at the end of the day (23:59:59).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from .calendar import Calendar
from .duration import Duration, Unit

END_OF_DAY = time(23, 59, 59)


@dataclass(frozen=True)
class CalcRule:
    code: str
    name: object = ""
    source: str = ""
    roll: str = "forward"
    min_working_days: int = 0
    hours_start: str = "exact"
    holiday_kinds: tuple = ("public",)
    verified: bool = True
    note: object = ""

    @classmethod
    def from_config(cls, code: str, raw: dict) -> "CalcRule":
        roll = raw.get("roll", "forward")
        if roll not in ("forward", "none"):
            raise ValueError(f"rule {code}: roll must be forward or none")
        hs = raw.get("hours_start", "exact")
        if hs not in ("exact", "next_full_hour"):
            raise ValueError(f"rule {code}: hours_start must be exact or next_full_hour")
        return cls(code=code, name=raw.get("name", code), source=raw.get("source", ""), roll=roll,
                   min_working_days=int(raw.get("min_working_days", 0)), hours_start=hs,
                   holiday_kinds=tuple(raw.get("holiday_kinds", ["public"])),
                   verified=bool(raw.get("verified", True)), note=raw.get("note", ""))


def add_months(d: date, months: int) -> date:
    """Same date, or the last day of the month if the date does not exist."""
    y, m = divmod(d.month - 1 + months, 12)
    year, month = d.year + y, m + 1
    for day in (d.day, 30, 29, 28):
        try:
            return date(year, month, min(d.day, day))
        except ValueError:
            continue
    raise AssertionError("invalid date")


@dataclass
class EndResult:
    end: datetime
    steps: list[str] = field(default_factory=list)
    nominal: datetime | None = None     # end before moving to a working day (used for additions)


class _Steps:
    """Collects explanation steps, rendered in a language (labels are optional)."""

    def __init__(self, labels=None):
        self.labels = labels
        self.items: list[str] = []

    def add(self, code: str, **p):
        if self.labels is not None:
            self.items.append(self.labels.msg(code, **p))
        else:
            self.items.append(code + " " + ", ".join(f"{k}={v}" for k, v in p.items()))


def _add_hours(start: datetime, hours: int, tz_name: str | None) -> tuple[datetime, bool]:
    """Adds hours as elapsed time. Without time zone data, wall clock time is used."""
    if tz_name:
        try:
            from zoneinfo import ZoneInfo
            tz = ZoneInfo(tz_name)
            aware = start.replace(tzinfo=tz)
            end = (aware.astimezone(ZoneInfo("UTC")) + timedelta(hours=hours)).astimezone(tz)
            return end.replace(tzinfo=None), True
        except Exception:
            pass
    return start + timedelta(hours=hours), False


def compute_end(start: datetime, duration: Duration, rule: CalcRule, cal: Calendar,
                backward: bool = False, labels=None) -> EndResult:
    s = _Steps(labels)
    kinds = rule.holiday_kinds
    n = duration.value
    weekday = (lambda d: labels.weekday(d)) if labels else (lambda d: d.strftime("%A"))

    if duration.unit is Unit.HOURS:
        st = start
        if rule.hours_start == "next_full_hour":
            st = start.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
            s.add("calc.hours_next", at=st)
        if backward:
            end, elapsed = st - timedelta(hours=n), False
        else:
            end, elapsed = _add_hours(st, n, cal.timezone)
        how = (labels.msg("calc.elapsed", tz=cal.timezone) if elapsed else labels.msg("calc.wallclock")) \
            if labels else ("elapsed" if elapsed else "wall clock")
        s.add("calc.hours", sign="−" if backward else "+", n=n, how=how, at=end)
        s.add("calc.hours_no_roll")
        return EndResult(end, s.items, end)

    d0 = start.date()
    s.add("calc.start_day", date=d0)
    sign = -1 if backward else 1

    if duration.unit is Unit.WORKING_DAYS:
        d, count = d0, 0
        while count < n:
            d += timedelta(days=sign)
            if cal.is_working_day(d, kinds):
                count += 1
        s.add("calc.working", n=n, date=d)
        end = datetime.combine(d, END_OF_DAY)
        return EndResult(end, s.items, end)

    if duration.unit is Unit.DAYS:
        nominal = d0 + timedelta(days=sign * n)
    elif duration.unit is Unit.WEEKS:
        nominal = d0 + timedelta(days=sign * 7 * n)
    elif duration.unit is Unit.MONTHS:
        nominal = add_months(d0, sign * n)
    elif duration.unit is Unit.YEARS:
        nominal = add_months(d0, sign * 12 * n)
    else:
        raise AssertionError(duration.unit)
    s.add("calc.add", sign="−" if backward else "+", duration=duration, date=nominal, weekday=weekday(nominal))
    nominal_end = datetime.combine(nominal, END_OF_DAY)

    if backward:
        s.add("calc.backward")
        return EndResult(nominal_end, s.items, nominal_end)

    end_date = nominal
    if rule.roll == "forward" and not cal.is_working_day(end_date, kinds):
        names = labels.data.get("weekdays") if labels else None
        reason = cal.holiday_name(end_date, kinds) or (names[end_date.weekday()] if names else weekday(end_date))
        end_date = cal.next_working_day(end_date, kinds)
        s.add("calc.roll", date=nominal, reason=reason, next=end_date)

    if rule.min_working_days and (nominal - d0).days >= rule.min_working_days:
        while cal.working_days_between(d0, end_date, kinds) < rule.min_working_days:
            prev = end_date
            end_date = cal.next_working_day(end_date, kinds)
            s.add("calc.min_working", date=prev, next=end_date, n=rule.min_working_days)

    return EndResult(datetime.combine(end_date, END_OF_DAY), s.items, nominal_end)
