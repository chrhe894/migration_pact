"""Counters: time added up over several periods.

Used for maximum times that are added up instead of starting again, for example detention of a
child in a security case (Swedish Aliens Act 10:13 second para.: "total time") or regulation
2026/2280 art. 30.4. Time between the periods is not counted, but time already used remains.

The texts do not say how a cap in months is counted across breaks. The counter uses a virtual
continuous timeline: used time is placed before the current period, and the cap is counted in
calendar months from the virtual start. The choice is an open question in docs/krav.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .duration import Duration, Unit
from .rules import add_months


def _cap_delta(anchor: datetime, cap: Duration) -> timedelta:
    if cap.unit is Unit.HOURS:
        return timedelta(hours=cap.value)
    if cap.unit is Unit.DAYS:
        return timedelta(days=cap.value)
    if cap.unit is Unit.WEEKS:
        return timedelta(weeks=cap.value)
    if cap.unit in (Unit.MONTHS, Unit.YEARS):
        months = cap.value * (12 if cap.unit is Unit.YEARS else 1)
        end = datetime.combine(add_months(anchor.date(), months), anchor.time())
        return end - anchor
    raise ValueError("working days cannot be used as a counter cap")


@dataclass
class Counter:
    id: str
    case_id: str
    name: str
    cap: Duration
    source: str = ""
    category: str = "PROHIBITION"
    consequence: object = ""
    periods: list[list] = field(default_factory=list)   # [start, end or None]
    resets: list[datetime] = field(default_factory=list)
    reported: bool = False

    @property
    def is_open(self) -> bool:
        return bool(self.periods) and self.periods[-1][1] is None

    def open(self, at: datetime) -> None:
        if not self.is_open:
            self.periods.append([at, None])

    def close(self, at: datetime) -> None:
        if self.is_open:
            self.periods[-1][1] = at

    def reset(self, at: datetime) -> None:
        """New period, for example regulation 2026/2280 art. 30.3 second para."""
        was_open = self.is_open
        self.close(at)
        self.resets.append(at)
        self.periods = []
        self.reported = False
        if was_open:
            self.open(at)

    def extend_cap(self, cap: Duration) -> None:
        self.cap = cap
        self.reported = False

    def consumed(self, now: datetime) -> timedelta:
        total = timedelta()
        for start, end in self.periods:
            stop = min(end if end is not None else now, now)
            if stop > start:
                total += stop - start
        return total

    def cap_end(self, now: datetime | None = None) -> datetime | None:
        """When the cap is reached if the current period continues. None if no period is open."""
        if not self.is_open:
            return None
        current_start = self.periods[-1][0]
        before = timedelta()
        for start, end in self.periods[:-1]:
            before += end - start
        anchor = current_start - before
        return current_start + (_cap_delta(anchor, self.cap) - before)

    def remaining(self, now: datetime) -> timedelta:
        used = self.consumed(now)
        anchor = now - used
        return _cap_delta(anchor, self.cap) - used
