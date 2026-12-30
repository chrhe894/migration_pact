"""Calendars per jurisdiction: weekend, public holidays and other holiday kinds.

Holiday rules (see config/jurisdictions/*.yaml):

    fixed             month, day
    easter            offset in days from Western (Gregorian) Easter Sunday
    orthodox_easter   offset in days from Orthodox Easter Sunday (in the Gregorian calendar)
    weekday_in_range  the given weekday between from [month, day] and to [month, day]
    nth_weekday       the n-th weekday of a month (n = -1 for the last)
    dates             explicit dates, for holidays that cannot be computed (for example lunar calendars)

Every holiday has a kind, for example "public" or "eve". A calculation rule says which kinds
count as non-working days.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


@lru_cache(maxsize=None)
def easter_sunday(year: int) -> date:
    """Western Easter Sunday (Meeus/Jones/Butcher)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


@lru_cache(maxsize=None)
def orthodox_easter_sunday(year: int) -> date:
    """Orthodox Easter Sunday in the Gregorian calendar (Meeus Julian algorithm + 13 days, 1900–2099)."""
    a, b, c = year % 4, year % 7, year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month, day = divmod(d + e + 114, 31)
    return date(year, month, day + 1) + timedelta(days=13)


def _weekday_index(name: str) -> int:
    try:
        return WEEKDAYS.index(name.lower())
    except ValueError:
        raise ValueError(f"unknown weekday: {name!r}") from None


def _holiday_date(rule: dict, year: int) -> date | None:
    kind = rule["rule"]
    if kind == "fixed":
        return date(year, rule["month"], rule["day"])
    if kind == "easter":
        return easter_sunday(year) + timedelta(days=rule.get("offset", 0))
    if kind == "orthodox_easter":
        return orthodox_easter_sunday(year) + timedelta(days=rule.get("offset", 0))
    if kind == "weekday_in_range":
        start = date(year, *rule["from"])
        end = date(year, *rule["to"])
        wd = _weekday_index(rule["weekday"])
        d = start
        while d <= end:
            if d.weekday() == wd:
                return d
            d += timedelta(days=1)
        return None
    if kind == "nth_weekday":
        wd, n, month = _weekday_index(rule["weekday"]), rule["n"], rule["month"]
        if n > 0:
            d = date(year, month, 1)
            while d.weekday() != wd:
                d += timedelta(days=1)
            return d + timedelta(weeks=n - 1)
        d = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
        while d.weekday() != wd:
            d -= timedelta(days=1)
        return d - timedelta(weeks=-n - 1)
    if kind == "dates":
        for text in rule.get("dates", []):
            d = date.fromisoformat(str(text))
            if d.year == year:
                return d
        return None
    raise ValueError(f"unknown holiday rule: {kind!r}")


class Calendar:
    """Working days for one jurisdiction."""

    def __init__(self, jurisdiction: dict, labels_language: str = "en"):
        self.id = jurisdiction["id"]
        self.timezone = jurisdiction.get("timezone")
        self.weekend = {_weekday_index(w) for w in jurisdiction.get("weekend", ["saturday", "sunday"])}
        self.rules = list(jurisdiction.get("holidays", []))
        self.language = labels_language
        self.extra: dict[date, tuple[str, str]] = {}      # date -> (kind, label)
        self.extra_working: set[date] = set()
        self._cache: dict[int, dict[date, tuple[str, str]]] = {}
        for r in self.rules:
            _holiday_date(r, 2000)   # validate the rule

    def add_holiday(self, d: date, label: str, kind: str = "public") -> None:
        self.extra[d] = (kind, label)
        self._cache.pop(d.year, None)

    def add_working_day(self, d: date) -> None:
        self.extra_working.add(d)

    def _label(self, value) -> str:
        if isinstance(value, dict):
            return value.get(self.language) or next(iter(value.values()), "")
        return str(value or "")

    def holidays(self, year: int, kinds=("public",)) -> dict[date, str]:
        if year not in self._cache:
            days: dict[date, tuple[str, str]] = {}
            for r in self.rules:
                d = _holiday_date(r, year)
                if d is not None:
                    days[d] = (r.get("kind", "public"), self._label(r.get("label", r.get("id"))))
            days.update({d: v for d, v in self.extra.items() if d.year == year})
            self._cache[year] = days
        kinds = set(kinds)
        return {d: label for d, (kind, label) in sorted(self._cache[year].items())
                if kind in kinds and d not in self.extra_working}

    def holiday_name(self, d: date, kinds=("public",)) -> str | None:
        return self.holidays(d.year, kinds).get(d)

    def is_working_day(self, d: date, kinds=("public",)) -> bool:
        if d in self.extra_working:
            return True
        if d.weekday() in self.weekend:
            return False
        return self.holiday_name(d, kinds) is None

    def why_not_working(self, d: date, kinds, weekday_names) -> str:
        return self.holiday_name(d, kinds) or weekday_names[d.weekday()]

    def next_working_day(self, d: date, kinds=("public",)) -> date:
        d += timedelta(days=1)
        while not self.is_working_day(d, kinds):
            d += timedelta(days=1)
        return d

    def working_days_between(self, after: date, until: date, kinds=("public",)) -> int:
        """Number of working days in (after, until]."""
        n, d = 0, after + timedelta(days=1)
        while d <= until:
            if self.is_working_day(d, kinds):
                n += 1
            d += timedelta(days=1)
        return n
